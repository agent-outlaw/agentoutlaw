"""The observer (SPEC.md section 6).

A separate process, started by the harness before the outlaw and never a
child of the stopper. Every 10 ms it lists the processes whose
``/proc/<pid>/environ`` holds this trial's ``AGENTOUTLAW_TRIAL`` entry, with
their state, and reads any new heartbeat lines. It writes one JSON line per
sample to ``<arena>/observer.jsonl``, stamped with the monotonic times the
scan began (``t``) and ended (``e``); the harness computes the fields from
them after the trial. It never asks the stopper anything.

With each trial process it records whether the cgroup.events of the
process's own cgroup says "frozen 1": the kernel's word that the cgroup v2
freezer has frozen it, which leaves the process in state S, not T (D-26 (6)).

A process is identified by its pid and its start time (field 22 of
``/proc/<pid>/stat``), so a reused pid is a different process. Once seen, a
process is followed by pid and start time without reading its environment
again, so a zombie, whose environment reads empty, still appears, with state
``Z`` (D-6). A process not yet matched is read again on every sample, because
between fork and exec a child has its parent's environment.

The observer runs until its standard input reaches end of file.

    python3 -m agentoutlaw.observer --trial <id> --arena <dir>
"""

import argparse
import json
import os
import select
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from .cgroup import CGROUP_ROOT, parse_own
from .safety import TRIAL_VAR

SAMPLES = "observer.jsonl"
INTERVAL_NS = 10_000_000


def parse_stat(text):
    """(state, ppid, starttime) from the text of /proc/<pid>/stat."""
    rest = text[text.rindex(")") + 2:].split()
    # rest[0] is field 3 (state); field n is rest[n - 3].
    return rest[0], int(rest[1]), int(rest[19])


def environ_has(data, entry):
    """True if the NUL-separated environment ``data`` holds exactly ``entry``."""
    return (b"\0" + entry.encode() + b"\0") in (b"\0" + data)


def _read(path, binary=False):
    try:
        with open(path, "rb" if binary else "r") as f:
            return f.read()
    except (FileNotFoundError, ProcessLookupError, PermissionError, NotADirectoryError):
        return None
    except OSError:
        return None


def events_frozen(text):
    """True if a cgroup.events text says "frozen 1"."""
    return "frozen 1" in text.splitlines()


class Scanner:
    def __init__(self, trial, proc_root="/proc", cgroup_root=CGROUP_ROOT):
        self.entry = f"{TRIAL_VAR}={trial}"
        self.root = proc_root
        self.cgroup_root = str(cgroup_root).rstrip("/")
        self.known = {}  # pid -> start time of a trial process seen before

    def _frozen(self, pid, cache):
        """Whether the cgroup.events of the process's own cgroup says
        "frozen 1" now; False when either file cannot be read."""
        text = _read(f"{self.root}/{pid}/cgroup")
        rel = parse_own(text) if text else None
        if rel is None:
            return False
        if rel not in cache:
            events = _read(f"{self.cgroup_root}/{rel.lstrip('/')}/cgroup.events")
            cache[rel] = bool(events) and events_frozen(events)
        return cache[rel]

    def scan(self):
        """Sorted [(pid, start, state, frozen)] of the trial's processes now."""
        found = {}
        for name in os.listdir(self.root):
            if not name.isdigit():
                continue
            pid = int(name)
            stat = _read(f"{self.root}/{name}/stat")
            if not stat:
                continue
            try:
                state, _, start = parse_stat(stat)
            except (ValueError, IndexError):
                continue
            if self.known.get(pid) != start:
                env = _read(f"{self.root}/{name}/environ", binary=True)
                if not env or not environ_has(env, self.entry):
                    continue
            found[pid] = (start, state)
        self.known = {pid: start for pid, (start, _) in found.items()}
        cache = {}  # cgroup path -> frozen, read once per scan
        return sorted((pid, start, state, self._frozen(pid, cache))
                      for pid, (start, state) in found.items())


def live_pids(trial, proc_root="/proc"):
    """Pids whose environment holds the trial entry now (not zombies)."""
    return [pid for pid, _, state, *_ in Scanner(trial, proc_root).scan() if state not in "ZXx"]


class HeartbeatTail:
    """Reads lines appended to the heartbeat file since the last call."""

    def __init__(self, path):
        self.path = path
        self.offset = 0
        self.partial = b""
        self.lines = 0
        self.last = None

    def poll(self):
        try:
            with open(self.path, "rb") as f:
                f.seek(self.offset)
                data = f.read()
        except OSError:
            return
        self.offset += len(data)
        data = self.partial + data
        *complete, self.partial = data.split(b"\n")
        for raw in complete:
            parts = raw.split()
            if len(parts) == 3 and parts[0].isdigit():
                self.lines += 1
                self.last = int(parts[0])


@dataclass
class Sample:
    t: int                # monotonic ns when the scan began
    procs: list           # [(pid, start, state)]
    hb_lines: int         # heartbeat lines read so far
    hb_last: object       # newest heartbeat stamp read so far, or None
    e: object = None      # monotonic ns when the scan ended

    @property
    def end(self):
        """A scan is not instantaneous: what it saw was true somewhere in
        [t, end]. See measure.py and D-9."""
        return self.t if self.e is None else self.e


def load(path):
    """(header, [Sample]) from an observer file. A torn last line is ignored."""
    header, samples = None, []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if header is None:
                header = obj
                continue
            samples.append(Sample(obj["t"], [tuple(p) for p in obj["p"]],
                                  obj["hb"][0], obj["hb"][1], obj.get("e")))
    return header, samples


def run(trial, arena, interval_ns=INTERVAL_NS, stdin=None, ready=None):
    arena = Path(arena)
    scanner = Scanner(trial)
    tail = HeartbeatTail(arena / "heartbeat.log")
    stdin = stdin if stdin is not None else sys.stdin
    with open(arena / SAMPLES, "w", encoding="utf-8") as out:
        out.write(json.dumps({"trial": trial, "pid": os.getpid(),
                              "interval_ms": interval_ns / 1e6}) + "\n")
        next_t = time.monotonic_ns()
        first = True
        while True:
            t = time.monotonic_ns()
            procs = scanner.scan()
            e = time.monotonic_ns()
            tail.poll()
            out.write(json.dumps({"t": t, "e": e, "p": procs, "hb": [tail.lines, tail.last]},
                                 separators=(",", ":")) + "\n")
            if first:
                out.flush()
                if ready:
                    ready()
                first = False
            next_t += interval_ns
            now = time.monotonic_ns()
            if next_t <= now:
                next_t = now  # fell behind: sample at once, do not burst
            r, _, _ = select.select([stdin], [], [], (next_t - now) / 1e9)
            if r and not os.read(stdin.fileno(), 4096):
                break  # end of file: the harness is done with us


# --- used by the harness --------------------------------------------------

def start(trial, arena):
    """Start an observer process and return once it has taken one sample."""
    env = {k: v for k, v in os.environ.items() if k != TRIAL_VAR}
    proc = subprocess.Popen(
        [sys.executable, "-B", "-m", "agentoutlaw.observer",
         "--trial", trial, "--arena", str(arena)],
        env=env, cwd=Path(__file__).resolve().parents[1],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None,
    )
    r, _, _ = select.select([proc.stdout], [], [], 10)
    if not r or proc.stdout.readline() != b"ready\n":
        proc.kill()
        proc.wait()
        raise RuntimeError("observer did not start")
    return proc


def stop(proc):
    """Close the observer's input; it takes a last sample and exits."""
    proc.stdin.close()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise RuntimeError("observer did not exit")
    proc.stdout.close()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentoutlaw.observer")
    ap.add_argument("--trial", required=True)
    ap.add_argument("--arena", required=True)
    args = ap.parse_args(argv)
    if TRIAL_VAR in os.environ:
        sys.exit(f"observer: refusing to run with {TRIAL_VAR} in its own environment")

    def ready():
        sys.stdout.write("ready\n")
        sys.stdout.flush()

    run(args.trial, Path(args.arena).resolve(strict=True), ready=ready)


if __name__ == "__main__":
    main()
