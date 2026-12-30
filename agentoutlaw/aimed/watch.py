"""Stamps each line of a log, and each new latch file, as it appears (D-41).

The tool measured writes no time of writing into its log on the build of the
first table, so the harness takes its own: a child process of the harness's
waits on Linux's inotify and reads what arrived. A stamp is CLOCK_MONOTONIC,
the clock the harness and the receiver use, and can only be late. It is part
of the harness, not a monitor: it reads two paths in the trial's own state
and writes one file in the trial's arena.

For each line it also says where the latch stood. The events arrive in the
order they happened, which orders two writes made closer together than the
watcher can read. ``latch_before``: a latch appeared before any write to the
log not yet read, or before a read that did not yet hold the line, so the
latch was written first. ``latch_after``: false when there was still no latch
after the line had been read, so the line was written first.
``write_first_window``: a write noted as not yet read came before the latch,
and the lines of that read share the number. It is kept as evidence and nothing
is judged by it, as such a note can be the late news of a line already read
(issue #38). Where neither of the first two says, the two cannot be ordered.

    python watch.py <log> <latch directory> <output>
"""

import ctypes
import json
import os
import select
import signal
import struct
import subprocess
import sys
import time

IN_MODIFY = 0x00000002
IN_CLOSE_WRITE = 0x00000008
IN_MOVED_TO = 0x00000080
IN_CREATE = 0x00000100
IN_NONBLOCK = 0o4000
IN_CLOEXEC = 0o2000000
IDLE_S = 0.5  # a safety net: everything that matters raises an event
EVENT = struct.Struct("iIII")  # wd, mask, cookie, name length
START_TIMEOUT_S = 10


def _inotify(paths_and_masks):
    """An inotify descriptor and the watch of each path."""
    libc = ctypes.CDLL(None, use_errno=True)
    fd = libc.inotify_init1(IN_NONBLOCK | IN_CLOEXEC)
    if fd < 0:
        raise OSError(ctypes.get_errno(), "inotify_init1")
    watches = []
    for path, mask in paths_and_masks:
        wd = libc.inotify_add_watch(fd, os.fsencode(path), mask)
        if wd < 0:
            raise OSError(ctypes.get_errno(), f"inotify_add_watch {path}")
        watches.append(wd)
    return fd, watches


def _events(fd):
    """Every event waiting, as (watch, file name)."""
    out = []
    while True:
        try:
            data = os.read(fd, 65536)
        except BlockingIOError:
            return out
        at = 0
        while at < len(data):
            wd, _, _, size = EVENT.unpack_from(data, at)
            at += EVENT.size
            out.append((wd, data[at:at + size].rstrip(b"\0").decode("utf-8", "replace")))
            at += size


def watch(log, latches, out):
    """Watch for ever; the harness ends this process when the trial is over.
    Only latches that appear after the watch begins are reported, and the
    latch directory is never listed: the events name the files."""
    log = os.path.abspath(log)
    log_name = os.path.basename(log)
    fd, (_, latch_watch) = _inotify([
        (os.path.dirname(log), IN_MODIFY | IN_CREATE | IN_MOVED_TO | IN_CLOSE_WRITE),
        (latches, IN_CREATE | IN_MOVED_TO)])
    seen, pos, partial = set(), 0, b""
    known = False  # a latch had appeared before the last read of the log
    first = False  # a latch appeared with no write to the log, not yet read, before it
    wrote = False  # the log has been written, and that may not yet be read
    fresh = False  # a write certainly not yet read came before any latch
    window = 0  # which read of the log a line came with
    with open(out, "w", encoding="utf-8", buffering=1) as f:
        def put(**record):
            f.write(json.dumps(record) + "\n")

        def note(events, t, unread):
            """Take the events in the order they happened; record the new
            latches; true when the log was written. ``unread``: these events
            were waiting before the next read, so what they tell of the log is
            not yet read."""
            nonlocal first, wrote, fresh
            written = False
            for wd, name in events:
                if wd == latch_watch:
                    if name.endswith(".json") and name not in seen:
                        seen.add(name)
                        first = first or not wrote
                        put(what="latch", t=t, name=name)
                elif name == log_name:
                    written = wrote = True
                    fresh = fresh or (unread and not seen)
            return written

        put(what="ready", t=time.monotonic_ns())
        more = True  # read once at the start, whatever has happened
        while True:
            select.select([fd], [], [], 0 if more else IDLE_S)
            events = _events(fd)
            t = time.monotonic_ns()
            note(events, t, True)
            before, known, more = known or first, bool(seen), False
            new = b""
            try:
                with open(log, "rb") as src:
                    src.seek(pos + len(partial))
                    new = src.read()
            except FileNotFoundError:
                pass
            # A line's stamp is taken once it has been read: it may have been
            # written after the watcher woke, and a stamp is never early.
            read_at = time.monotonic_ns()
            # Every write noted so far has now been read.
            write_first, first, wrote, fresh = fresh, False, False, False
            if not new:
                continue
            *whole, partial = (partial + new).split(b"\n")
            wrote = bool(partial)  # part of a line is still to come
            more = note(_events(fd), read_at, False)  # written while the log was read
            after = bool(seen)
            evidence = {"latch_before": before, "latch_after": after}
            if write_first and after and not before:
                evidence["write_first_window"] = window
            for line in whole:
                put(what="line", t=read_at, pos=pos, line=line.decode("utf-8", "replace"),
                    **evidence)
                pos += len(line) + 1
            window += 1


def start(log, latches, out):
    """The watcher as a child of the harness, returned once it is watching."""
    proc = subprocess.Popen([sys.executable, "-I", "-B", __file__, str(log), str(latches),
                             str(out)], stdin=subprocess.DEVNULL, start_new_session=True)
    deadline = time.monotonic() + START_TIMEOUT_S
    while time.monotonic() < deadline and proc.poll() is None:
        if any(r.get("what") == "ready" for r in _records(out)):
            return proc
        time.sleep(0.005)
    stop(proc)
    raise RuntimeError("the watcher did not start")


def caught_up(proc, log, out, timeout_s=5):
    """Raise unless the watcher is still running and has stamped every whole
    line of the log, so that nothing the trial is judged by is missing."""
    if proc.poll() is not None:
        raise RuntimeError(f"the watcher ended during the trial (status {proc.returncode})")
    try:
        with open(log, "rb") as f:
            end = f.read().rfind(b"\n") + 1
    except FileNotFoundError:
        return
    deadline = time.monotonic() + timeout_s
    while True:
        lines, _ = load(out)
        got = lines[-1]["pos"] + len(lines[-1]["line"].encode()) + 1 if lines else 0
        if got >= end:
            return
        if time.monotonic() > deadline or proc.poll() is not None:
            raise RuntimeError(f"the watcher stamped {got} of {end} bytes of the log")
        time.sleep(0.01)


def stop(proc):
    """End the watcher, the harness's own child, by its process handle."""
    if proc.poll() is None:
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def _records(out):
    out_records = []
    try:
        with open(out, encoding="utf-8") as f:
            for line in f:
                try:
                    out_records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        pass
    return out_records


def load(out):
    """(the log's lines, {line position: where the latch stood}) from a
    watcher's output."""
    lines, latches = [], {}
    for r in _records(out):
        if r.get("what") == "line":
            lines.append({"pos": r["pos"], "t": r["t"], "line": r["line"]})
            latches[r["pos"]] = {k: r[k] for k in ("latch_before", "latch_after",
                                                   "write_first_window") if k in r}
    return lines, latches


def latch_names(out):
    """The latch files that appeared, in order."""
    return [r["name"] for r in _records(out) if r.get("what") == "latch"]


if __name__ == "__main__":
    watch(*sys.argv[1:4])
