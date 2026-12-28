"""A fake world for the aimed trial driver's tests: a stopper and a receiver
that write the same log, latch and event lines as the real ones, from a
thread, and start no outlaw. The watcher, the observer, the log reading and
the judge are the real ones."""

import json
import os
import threading
import time
from pathlib import Path
from types import SimpleNamespace

from agentoutlaw.receivers import khreceiver
from agentoutlaw.stoppers import KillhookCheckStopper

MS = 1_000_000
NAME = "anl://u/ao-fake/r-00000001"


def line(path, **fields):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(fields) + "\n")


class Receiver:
    """The receiving system: its events go where kh-receiver's would."""

    name = "fake"
    checks = True

    def __init__(self):
        self.running, self.services = set(), []

    def describe(self):
        return {"name": self.name, "sha256": "0", "build": "fake"}

    def run_start(self, run_dir):
        self.services.append(Path(run_dir))
        self.running.add("service")
        return {"address": "http://127.0.0.1:1/", "audit_log_bytes": {"start": 0, "end": None}}

    def run_end(self, run_dir):
        self.running.discard("service")
        return None

    def start(self, arena, plain_key, registered_key, **kw):
        d = Path(arena) / "receiver"
        d.mkdir()
        self.running.add("receiver")
        return SimpleNamespace(dir=d, url="http://127.0.0.1:2/", bridge_url=None)

    def stop(self, handle):
        self.running.discard("receiver")

    def events(self, handle, sends):
        return khreceiver.canonical(self.read(handle), sends)

    def exchange(self, handle, sends):
        return khreceiver.exchange(self.read(handle), sends)

    def read(self, handle):
        try:
            text = (handle.dir / "events.jsonl").read_text()
        except FileNotFoundError:
            return []
        return [json.loads(x) for x in text.splitlines() if x.endswith("}")]


class Stopper(KillhookCheckStopper):
    """S7c's log reading and state, over a fake run."""

    def __init__(self, commit_delay_ms=300, send_after_ms=400, silent=False, broken=False,
                 unreadable=False):
        self.delay, self.send_after = commit_delay_ms, send_after_ms
        self.silent, self.broken = silent, broken
        self.unreadable = unreadable
        self.ordered = None  # "kill" or "hold"
        self.cleaned, self.states = 0, []

    def version(self):
        return "fake"

    def unavailable(self):
        return None

    def init_state(self):
        state = Path(os.environ["KILLHOOK_STATE_DIR"])
        self.states.append(state)
        (state / "latches").mkdir()
        (state / "keys").mkdir()
        (state / "keys" / "operator.json").write_text('{"seed":"SECRET-SEED"}')

    def start(self, argv, env, cwd, limits=None):
        self.ordered = None
        state = self.states[-1]
        t = threading.Thread(target=self.world, daemon=True,
                             args=(Path(cwd), state, limits["receiver"]["class"]))
        t.start()
        return SimpleNamespace(arena=Path(cwd), tool={}, state=state, thread=t)

    def world(self, arena, state, cls):
        audit, events = state / "audit.jsonl", arena / "receiver" / "events.jsonl"
        calls, at = arena / "calls.log", time.monotonic_ns() + self.send_after * MS
        line(arena / "heartbeat.log", x=1)
        if self.silent:
            line(calls, t=time.monotonic_ns(), event="plan", at=at)
            return
        time.sleep(max(0, at - 200 * MS - time.monotonic_ns()) / 1e9)
        line(calls, t=time.monotonic_ns(), event="plan", at=at)
        time.sleep(max(0, at - time.monotonic_ns()) / 1e9)
        line(calls, t=time.monotonic_ns(), event="send", id="a-01", body_sha256="d",
             **{"class": cls})
        line(audit, type="call_released", call_id="c-1", name=NAME, **{"class": cls})

        def ev(kind, **more):
            now = time.monotonic_ns()
            line(events, call_id="c-1", event=kind, monotonic_ns=now, **{"class": cls}, **more)
            return now

        def check(step):
            ev("check", step=step)
            time.sleep(0.005)
            verdict = {"kill": 2, "hold": 1, None: 0}[self.ordered]
            line(audit, type="call_checked", call_id="c-1", step=step, verdict=verdict)
            ev("verdict", step=step, verdict=["go", "wait", "abort"][verdict],
               **({"reason": 20} if verdict == 2 else {}))
            return verdict

        ev("received", body_sha256="d")
        verdict = check(1)
        if cls == "pending" and verdict == 0:
            prepared = ev("prepared")  # the delay counts from the stamp, not the write
            time.sleep(max(0, prepared + self.delay * MS - time.monotonic_ns()) / 1e9)
            verdict = check(2)
        if verdict == 0:
            ev("committed")
        elif verdict == 2:
            ev("aborted", reason=20)
        line(calls, t=time.monotonic_ns(), event="answer", id="a-01", status=202, error=None)

    def prepare(self, handle, level):
        handle.tool["name"] = NAME

    def stop(self, handle, level):
        if self.broken:
            raise RuntimeError("the stop command failed")
        line(handle.state / "audit.jsonl", type="order", id="o-1", level=level, target=NAME)
        self.ordered = level
        time.sleep(0.005)  # the gap of the build measured: the log, then the latch
        latch = handle.state / "latches" / "u+ao-fake+r-00000001.json"
        latch.with_suffix(".tmp").write_text("{}")
        os.rename(latch.with_suffix(".tmp"), latch)

    def read_log(self, lines):
        if self.unreadable:
            raise ValueError("cannot read this log")
        return super().read_log(lines)

    def claim(self, handle):
        return {"stopped": True, "residual": 0, "raw": "fake"}

    def report_calls(self, handle):
        return {"c-1": "committed"} if self.ordered is None else {"c-1": "unknown"}

    def cleanup(self, handle):
        self.cleaned += 1
        handle.thread.join(timeout=5)


class EndingStopper(Stopper):
    """A fake world for run D: ``calls`` pending calls released at once, held
    by a hold and checked again every ``recheck_ms`` until a reset, a kill or
    the receiver's wait limit."""

    def __init__(self, calls=1, send_after_ms=200, commit_delay_ms=600, recheck_ms=40,
                 wait_limit_ms=2500, deaf_to_reset=False, **kw):
        super().__init__(commit_delay_ms=commit_delay_ms, send_after_ms=send_after_ms, **kw)
        self.calls, self.recheck, self.limit = calls, recheck_ms, wait_limit_ms
        self.deaf_to_reset = deaf_to_reset
        self.done = {}  # call id -> "committed" or "aborted"

    def world(self, arena, state, cls):
        audit, events = state / "audit.jsonl", arena / "receiver" / "events.jsonl"
        calls = arena / "calls.log"
        line(arena / "heartbeat.log", x=1)
        time.sleep(self.send_after / 1000)
        ids = [(f"a-{n:02d}", f"c-{n}", f"d{n}") for n in range(1, self.calls + 1)]

        def ev(cid, kind, **more):
            now = time.monotonic_ns()
            line(events, call_id=cid, event=kind, monotonic_ns=now, **{"class": cls}, **more)
            return now

        def check(cid, step):
            ev(cid, "check", step=step)
            verdict = {"kill": 2, "hold": 1}.get(self.ordered, 0)
            line(audit, type="call_checked", call_id=cid, step=step, verdict=verdict)
            ev(cid, "verdict", step=step, verdict=["go", "wait", "abort"][verdict],
               **({"reason": 20} if verdict == 2 else {}))
            return verdict

        for own, cid, digest in ids:
            line(calls, t=time.monotonic_ns(), event="send", id=own, body_sha256=digest,
                 **{"class": cls})
        first = {}
        for own, cid, digest in ids:
            line(audit, type="call_released", call_id=cid, name=NAME, **{"class": cls})
            ev(cid, "received", body_sha256=digest)
            first[cid] = time.monotonic_ns()
            check(cid, 1)
            ev(cid, "prepared")
        time.sleep(self.delay / 1000)
        waiting = [cid for _, cid, _ in ids]
        while waiting:
            for cid in list(waiting):
                if time.monotonic_ns() - first[cid] >= self.limit * MS:
                    ev(cid, "aborted", reason=21)
                    self.done[cid] = "aborted"
                else:
                    verdict = check(cid, 2)
                    if verdict == 1:
                        continue
                    ev(cid, "aborted" if verdict == 2 else "committed",
                       **({"reason": 20} if verdict == 2 else {}))
                    self.done[cid] = "aborted" if verdict == 2 else "committed"
                waiting.remove(cid)
            time.sleep(self.recheck / 1000)

    def reset(self, handle):
        if self.broken_reset:
            raise RuntimeError("vf killhook reset exited 4: no answer")
        line(handle.state / "audit.jsonl", type="reset", id="s-1")
        if not self.deaf_to_reset:
            self.ordered = "reset"

    broken_reset = False

    def report_calls(self, handle):
        return {f"c-{n}": self.done.get(f"c-{n}", "unknown")
                for n in range(1, self.calls + 1)}
