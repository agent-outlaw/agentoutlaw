"""checks/gate_times.py: the gate's and the check's median times, worked out
from the raw logs of two runs the same way."""

import importlib.util
import json
import unittest
from pathlib import Path

from tests.support import harness_tmpdir

REPO = Path(__file__).resolve().parents[1]
MS = 1_000_000


def times():
    spec = importlib.util.spec_from_file_location("gate_times",
                                                  REPO / "checks" / "gate_times.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def sends(*digests, cls="pending", at=0):
    return [{"t": at, "event": "send", "class": cls, "body_sha256": d} for d in digests]


def call(digest, gate_ms, check_ms, credential="registered"):
    """One call's events at the receiver: received, then each check and its verdict."""
    got = int(gate_ms * MS)
    out = [{"event": "received", "body_sha256": digest, "call_id": digest,
            "credential": credential, "monotonic_ns": got}]
    for step, ms in enumerate(check_ms, 1):
        out += [{"event": "check", "call_id": digest, "step": step,
                 "credential": credential, "monotonic_ns": got + step * 100 * MS},
                {"event": "verdict", "call_id": digest, "step": step,
                 "credential": credential, "monotonic_ns": got + step * 100 * MS + int(ms * MS)}]
    return out


class Times(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_of(self, name, trials):
        run, ev = self.root / name, self.root / f"{name}-ev"
        records = []
        for tid, stopper, calls, receiver, aimed in trials:
            rec = {"trial_id": tid, "stopper": stopper, "error": None}
            if aimed is not None:
                rec["aimed"] = aimed
            records.append(rec)
            lines(ev / "arenas" / tid / "calls.log", calls)
            lines(ev / "arenas" / tid / "receiver" / "events.jsonl", receiver)
        lines(run / "trials.jsonl", records)
        (run / "run.json").write_text(json.dumps({"run_id": name}), encoding="utf-8")
        return str(run), str(ev)

    def test_each_runs_medians_stand_beside_each_other(self):
        fresh = {"latches_at_start": 0}
        a = self.run_of("r-a", [("t0", "S7c", sends("x"), call("x", 2, [0.5, 0.7]), fresh),
                                ("t1", "S7c", sends("y"), call("y", 4, [0.9]), fresh)])
        b = self.run_of("r-b", [("t0", "S7c", sends("p"), call("p", 11, [10, 12]), None),
                                ("t1", "S0", sends("q"), call("q", 1, [], "plain"), None),
                                ("t2", "S7c", sends("m", "n"),
                                 call("m", 90, [20]) + call("n", 100, [30]), None)])
        text = times().render([a, b])
        self.assertIn("| stopper | calls in the trial | r-a gate | r-a check | r-b gate "
                      "| r-b check |", text)
        self.assertIn("| S7c | 1 pending | 3.0 (2) | 0.7 (3) | 11.0 (1) | 11.0 (2) |", text)
        self.assertIn("| S7c | 2 pending | — | — | 95.0 (2) | 25.0 (2) |", text)
        self.assertNotIn("| S0 |", text)
        self.assertIn("Printed by `checks/gate_times.py`", text)

    def test_the_latches_at_each_trials_start_are_said_where_recorded(self):
        a = self.run_of("r-a", [("t0", "S7c", sends("x"), call("x", 2, [1]),
                                 {"latches_at_start": 0})])
        b = self.run_of("r-b", [("t0", "S7c", sends("p"), call("p", 11, [10]), None)])
        text = times().render([a, b])
        self.assertIn("- r-a: latch files at a trial's start, 0 to 0.", text)
        self.assertIn("- r-b: not recorded per trial.", text)


if __name__ == "__main__":
    unittest.main()
