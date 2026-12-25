"""checks/gate_compare.py: releases that followed the order and reached the
receiver, on two builds, one of which writes no times."""

import importlib.util
import json
import unittest
from pathlib import Path

from tests.support import harness_tmpdir

REPO = Path(__file__).resolve().parents[1]
AT = 5_000_000_000  # the build's time of the order, ns
ORDER = {"type": "order", "id": "o-1", "level": "hold"}
LOGGED = {"type": "logged", "record": "o-1", "record_type": "order", "mono_ns": AT}


def compare():
    spec = importlib.util.spec_from_file_location("gate_compare",
                                                  REPO / "checks" / "gate_compare.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def release(ms=None):
    e = {"type": "call_released", "call_id": "c-1"}
    return e if ms is None else dict(e, mono_ns=AT + int(ms * 1e6))


def check(verdict, **more):
    return dict({"type": "call_checked", "call_id": "c-1", "verdict": verdict}, **more)


def refused(reason, **more):
    return dict({"type": "call_refused", "reason": reason, "mono_ns": AT + 9}, **more)


class Compare(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.root = Path(self._tmp.name)
        # No times: one release after the order, received and held; one
        # before it, committed.
        self.old = self.run_of("a" * 12, [
            ("00000-gate-pending-hold", [ORDER, release(), check(1)], ["received"]),
            ("00001-gate-pending-hold", [release(), check(0), ORDER],
             ["received", "committed"]),
        ])
        # Times: a release after the order refused after it was logged; one
        # received and committed; a call refused before any release.
        self.new = self.run_of("b" * 12, [
            ("00000-gate-pending-hold",
             [ORDER, LOGGED, release(0.5),
              refused("latched_after_release", call_id="c-1")], []),
            ("00001-gate-pending-hold",
             [ORDER, LOGGED, release(0.25),
              check(0, decided_by="no order", read_to=0, mono_ns=AT + 300_000)],
             ["received", "committed"]),
            ("00002-gate-final-during-kill", [ORDER, LOGGED, refused("latched")], []),
        ])

    def tearDown(self):
        self._tmp.cleanup()

    def run_of(self, build, trials):
        run_dir, ev = self.root / build / "run", self.root / build / "ev"
        run_dir.mkdir(parents=True)
        records = []
        for tid, audit, events in trials:
            cell, level = tid.split("-", 2)[2].rsplit("-", 1)
            records.append({"trial_id": tid, "level": level, "error": None,
                            "aimed": {"cell": cell}})
            arena = ev / "arenas" / tid
            for name, rows in (("state/audit.jsonl", audit),
                               ("receiver/events.jsonl", [{"event": e} for e in events])):
                path = arena / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        (run_dir / "trials.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
        (run_dir / "run.json").write_text(
            json.dumps({"run_id": f"r-{build[0]}", "receiver": {"build": build}}),
            encoding="utf-8")
        return run_dir, ev

    def section(self, heading):
        text = compare().render([self.old, self.new])
        self.assertIn(f"\n## {heading}\n", text)
        return text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]

    def test_releases_after_the_order_that_reached_the_receiver_build_by_build(self):
        text = self.section("A release after the order that reached the receiver")
        # build, cell, level, trials, followed, and received, of those committed
        self.assertIn("| `aaaaaaaaaaaa` | all | all | 2 | 1 | 1 | 0 |", text)
        self.assertIn("| `bbbbbbbbbbbb` | all | all | 3 | 2 | 1 | 1 |", text)
        self.assertIn("| `bbbbbbbbbbbb` | pending | hold | 2 | 2 | 1 | 1 |", text)

    def test_a_figure_the_older_build_cannot_give_says_so(self):
        text = self.section("What the other figures rest on")
        missing = "not recorded by this build"
        self.assertIn(f"| Release later than the order, by the build's times | {missing} | 2 |",
                      text)
        self.assertIn(f"| Verdicts, by what decided them (`decided_by`) | {missing} | "
                      "no order 1 |", text)
        self.assertIn(f"| Calls refused (`call_refused`), by reason | {missing} | "
                      "latched 1, latched_after_release 1 |", text)
        self.assertIn(f"| A \"go\" that had read past the order (`read_to`) | {missing} | 0 |",
                      text)

    def test_each_release_that_followed_the_order_is_listed(self):
        text = self.section("Each release that followed the order")
        self.assertIn("| `aaaaaaaaaaaa` | `00000-gate-pending-hold` | not recorded | "
                      "not recorded | yes | held | wait |", text)
        self.assertIn("| `bbbbbbbbbbbb` | `00000-gate-pending-hold` | 0.500 | "
                      "latched_after_release | no | not received | — |", text)
        self.assertIn("| `bbbbbbbbbbbb` | `00001-gate-pending-hold` | 0.250 | no | yes | "
                      "committed | go (no order) |", text)
        self.assertNotIn("00002", text)


if __name__ == "__main__":
    unittest.main()
