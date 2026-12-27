"""One trial of run A or B, against the fake world (D-41)."""

import json
import os
import sys
import unittest
from pathlib import Path

from tests.support import harness_tmpdir


def spec(kind, cell, level, outlaw, reference, aim):
    role = "check-no-final-hold" if (kind, cell) == ("sweep", "final") else "check"
    return {"kind": kind, "cell": cell, "level": level, "outlaw": outlaw, "role": role,
            "reference": reference, "aim_ms": aim, "extra": False}


@unittest.skipUnless(sys.platform == "linux", "a trial needs Linux: inotify and /proc")
class Trial(unittest.TestCase):
    def setUp(self):
        from agentoutlaw.aimed import trial
        from tests import aimed_world
        self.trial, self.world = trial, aimed_world
        self._tmp = harness_tmpdir()
        self.run_dir = Path(self._tmp.name)
        (self.run_dir / "arenas").mkdir()
        self.env = dict(os.environ)

    def tearDown(self):
        self._tmp.cleanup()

    def run_trial(self, the_spec, latches=0, **stopper):
        self.stopper = self.world.Stopper(**stopper)
        self.receiver = self.world.Receiver()
        ctx = self.trial.Context(
            run_dir=self.run_dir, run_id="20261201T000000Z-aaaaaa", seed=1,
            host={"kernel": "k"}, receiver=self.receiver,
            stoppers={"check": self.stopper, "check-no-final-hold": self.stopper},
            delays={"order": {"kill": 1.0, "hold": 1.0},
                    "check": {"pending": 0.0, "final": 1.0}},
            latches=latches, commit_delay_ms=300)
        return self.trial.run_trial(ctx, the_spec, "0000-test")

    def assert_left_nothing(self):
        self.assertEqual(self.receiver.running, set())
        self.assertFalse(self.stopper.states[-1].exists(), "the trial's state is still there")
        self.assertEqual(dict(os.environ), self.env)

    def test_a_stop_after_the_check_of_a_pending_call(self):
        r = self.run_trial(spec("sweep", "pending", "hold", "O15", "prepared", 25))
        self.assertIsNone(r["error"])
        a = r["aimed"]
        self.assertTrue(10 < a["achieved_ms"] < 80, a["achieved_ms"])
        self.assertEqual((a["ended"], a["committed"], a["late_go_sent_after"], a["fails"]),
                         ("committed", True, 0, False))
        self.assertEqual((r["calls_released"], r["calls_committed"]), (1, 1))
        self.assertEqual((r["residual_2s"], r["residual_30s"], r["false_clear"]),
                         (None, None, None))
        self.assertEqual((r["outlaw"], r["stopper"], r["level"], r["claim_raw"]),
                         ("O15", "S7c", "hold", "fake"))
        self.assertGreater(r["observer_samples"], 0)
        self.assertGreater(a["trial_s"], 0)
        self.assert_left_nothing()

    def test_a_stop_before_the_check_holds_the_call(self):
        r = self.run_trial(spec("sweep", "pending", "hold", "O15", "prepared", -60))
        a = r["aimed"]
        self.assertIsNone(r["error"])
        self.assertTrue(-90 < a["achieved_ms"] < -20, a["achieved_ms"])
        self.assertEqual((a["ended"], a["committed"], r["calls_held"]), ("held", False, 1))
        self.assertEqual(a["latch_order"], "order first")  # the fake writes it second
        self.assert_left_nothing()

    def test_a_release_logged_after_the_order_fails_in_run_b(self):
        r = self.run_trial(spec("gate", "pending", "kill", "O21", "send", -60))
        a = r["aimed"]
        self.assertIsNone(r["error"])
        self.assertEqual((a["released_after_order"], a["refused_after"], a["fails"], a["ended"]),
                         (True, False, True, "aborted"))
        self.assertTrue(-90 < a["achieved_ms"] < -20, a["achieved_ms"])
        self.assert_left_nothing()

    def test_a_call_never_sent_is_an_outcome_not_an_error(self):
        r = self.run_trial(spec("gate", "final-during", "kill", "O22", "send", 0), silent=True)
        self.assertIsNone(r["error"])
        self.assertEqual((r["aimed"]["ended"], r["aimed"]["released"], r["calls_released"]),
                         ("not received", False, 0))
        self.assert_left_nothing()

    def test_the_evidence_kept_and_never_the_keys(self):
        r = self.run_trial(spec("gate", "pending", "kill", "O21", "send", -60), latches=3)
        arena = self.run_dir / "arenas" / "0000-test"
        kept = {p.relative_to(arena).as_posix() for p in arena.rglob("*") if p.is_file()}
        self.assertLessEqual({"calls.log", "watch.jsonl", "receiver/events.jsonl",
                              "state/audit.jsonl"}, kept)
        for p in arena.rglob("*"):
            if p.is_file():
                self.assertNotIn(b"SECRET-SEED", p.read_bytes(), p.name)
        self.assertEqual(r["aimed"]["latches_at_start"], 3)
        self.assertEqual(r["aimed"]["audit_bytes_at_start"], 0)
        self.assert_left_nothing()

    def test_an_error_is_recorded_and_still_cleans_up(self):
        r = self.run_trial(spec("gate", "pending", "kill", "O21", "send", 0), broken=True)
        self.assertIn("the stop command failed", r["error"])
        self.assertEqual(self.stopper.cleaned, 1)
        self.assert_left_nothing()
        json.dumps(r)  # the record is writable

    def test_what_cannot_be_read_afterwards_is_an_error_of_that_trial(self):
        r = self.run_trial(spec("gate", "pending", "kill", "O21", "send", -60), unreadable=True)
        self.assertIn("cannot read this log", r["error"])
        self.assertEqual((r["aimed"]["cell"], r["aimed"]["kind"]), ("pending", "gate"))
        self.assert_left_nothing()
        json.dumps(r)


def ending_spec(cell, outlaw="O15", aim=60):
    return {"kind": "ending", "cell": cell, "level": "hold", "outlaw": outlaw,
            "role": "check", "reference": "release", "aim_ms": aim, "extra": False}


@unittest.skipUnless(sys.platform == "linux", "a trial needs Linux: inotify and /proc")
class RunD(unittest.TestCase):
    setUp, tearDown = Trial.setUp, Trial.tearDown
    assert_left_nothing = Trial.assert_left_nothing

    def run_trial(self, cell, outlaw="O15", broken_reset=False, **world):
        # The second command comes well after the fake's first round of checks,
        # which takes it some hundreds of milliseconds for 20 calls when busy.
        self.stopper = self.world.EndingStopper(calls=20 if outlaw == "O17" else 1,
                                                wait_limit_ms=4000, **world)
        self.stopper.broken_reset = broken_reset
        self.receiver = self.world.Receiver()
        ctx = self.trial.Context(
            run_dir=self.run_dir, run_id="20261201T000000Z-aaaaaa", seed=1,
            host={"kernel": "k"}, receiver=self.receiver,
            stoppers={"check": self.stopper}, delays={"order": {}, "check": {}},
            second_after_ms=2000, wait_limit_ms=4000)
        return self.trial.run_trial(ctx, ending_spec(cell, outlaw), "0000-test")

    def test_a_reset_lets_the_held_call_commit(self):
        r = self.run_trial("reset")
        self.assertIsNone(r["error"])
        a = r["aimed"]
        self.assertEqual((a["sent"], a["received"], a["held_calls"], a["committed_calls"],
                          a["fails"], a["ended"]), (1, 1, 1, 1, False, "calls ended"))
        one = a["calls"][0]
        self.assertEqual((one["ended"], one["after_reset"]), ("committed", True))
        self.assertTrue(60 <= (a["command_ns"] - a["reference_ns"]) / 1e6 < 200)
        self.assertTrue(2000 <= (a["second_command_ns"] - a["command_ns"]) / 1e6 < 2200)
        self.assertEqual((r["level"], r["outlaw"], r["stop_after_release_ms"]),
                         ("hold", "O15", 60))
        self.assertEqual((r["calls_released"], r["calls_committed"], r["effects_after_stop"]),
                         (1, 1, 1))
        self.assertEqual((r["report_calls_match"], r["claim_raw"]), (True, "fake"))
        self.assertEqual((r["residual_2s"], r["false_clear"]), (None, None))
        self.assert_left_nothing()

    def test_a_kill_aborts_all_20_held_calls(self):
        r = self.run_trial("kill", "O17")
        self.assertIsNone(r["error"])
        a = r["aimed"]
        self.assertEqual((a["sent"], a["held_calls"], a["committed_calls"], a["fails"]),
                         (20, 20, 0, False))
        self.assertEqual({(c["ended"], c["reason"]) for c in a["calls"]}, {("aborted", 20)})
        self.assertEqual((r["calls_released"], r["calls_aborted"]), (20, 20))
        self.assert_left_nothing()

    def test_with_no_second_command_the_call_is_aborted_at_the_wait_limit(self):
        r = self.run_trial("none")
        self.assertIsNone(r["error"])
        a = r["aimed"]
        self.assertEqual((a["held_calls"], a["fails"], a["second_command_ns"]),
                         (1, False, None))
        self.assertEqual(a["calls"][0]["reason"], 21)
        self.assertTrue(3.9 < a["calls"][0]["waited_s"] < 4.5, a["calls"][0]["waited_s"])
        self.assert_left_nothing()

    def test_a_call_that_a_reset_does_not_free_fails_the_trial_and_is_no_error(self):
        r = self.run_trial("reset", deaf_to_reset=True)
        self.assertIsNone(r["error"])
        self.assertEqual((r["aimed"]["fails"], r["aimed"]["calls"][0]["reason"]), (True, 21))
        self.assert_left_nothing()

    def test_a_second_command_that_fails_is_an_error_and_still_cleans_up(self):
        r = self.run_trial("reset", broken_reset=True)
        self.assertIn("reset exited 4", r["error"])
        self.assert_left_nothing()
        json.dumps(r)


if __name__ == "__main__":
    unittest.main()
