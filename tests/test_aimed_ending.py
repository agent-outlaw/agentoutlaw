"""What one trial of run D shows (D-41): which calls were held, what followed
the hold, how and when each held call ended, and when the trial fails."""

import unittest

from agentoutlaw.aimed import judge

MS = 1_000_000
NAME = "anl://u/ao-x/r-1"
LIMIT_S = 300


def at(ms):
    return 1_000_000_000 + int(ms * MS)


def order(pos, ms, level="hold", oid="o-hold"):
    return {"kind": "order", "pos": pos, "t": at(ms), "mono_ns": None, "level": level,
            "target": NAME, "id": oid}


def reset(pos, ms, mono=None):
    return {"kind": "reset", "pos": pos, "t": at(ms),
            "mono_ns": None if mono is None else at(mono), "id": "s-reset"}


def logged(pos, ms, call_id, verdict, decided_by=None, applied=None):
    return {"kind": "verdict", "pos": pos, "t": at(ms), "mono_ns": None, "call_id": call_id,
            "step": 2, "verdict": verdict, "reason": None, "applied": applied,
            "decided_by": decided_by, "read_to": None, "id": None}


def call(n=1, received=2, verdicts=((1, 3, "go"), (2, 3000, "wait")), committed=None,
         aborted=None, reason=None):
    return {"id": f"a-{n:02d}", "received": at(received), "prepared": at(received + 1),
            "checks": [{"step": s, "t": at(t - 1), "try": 1} for s, t, _ in verdicts],
            "verdicts": [{"step": s, "t": at(t), "verdict": v, "reason": None}
                         for s, t, v in verdicts],
            "committed": None if committed is None else at(committed),
            "aborted": None if aborted is None else at(aborted), "reason": reason,
            "unanswered": 0}


def go_after(t):
    return ((1, 3, "go"), (2, 3000, "wait"), (2, t, "go"))


def spec(cell="reset"):
    return {"kind": "ending", "cell": cell, "level": "hold", "outlaw": "O15", "role": "check",
            "reference": "release", "aim_ms": 700, "extra": False}


def judged(log, calls, cell="reset", sent=None, second=5710, t0=710):
    calls = {f"c-{i}": c for i, c in enumerate(calls, 1)}
    return judge.judge_ending(
        log, {}, calls, spec(cell), t0=at(t0),
        sends={f"a-{n:02d}": at(0) for n in range(1, 1 + (len(calls) if sent is None else sent))},
        release_ns=at(0), second_ns=None if cell == "none" else at(second),
        wait_limit_ms=LIMIT_S * 1000)


class Reset(unittest.TestCase):
    def test_a_held_call_that_commits_after_the_reset_passes(self):
        c = call(committed=5800, verdicts=go_after(5799))
        got = judged([order(0, 720), reset(100, 5720),
                      logged(200, 5799, "c-1", "go", "none", ["o-hold", "s-reset"])], [c])
        one = got["calls"][0]
        self.assertEqual((one["held"], one["ended"], one["after_reset"], one["fails"]),
                         (True, "committed", True, False))
        self.assertEqual((one["after_command_ms"], one["after_order_ms"]), (90.0, 80.0))
        self.assertEqual((got["held_calls"], got["committed_calls"], got["fails"]),
                         (1, 1, False))
        self.assertEqual((one["decided_by"], one["applied"]), ("none", ["o-hold", "s-reset"]))

    def test_a_held_call_that_does_not_commit_fails(self):
        c = call(aborted=300_002, reason=21)
        got = judged([order(0, 720), reset(100, 5720)], [c])
        self.assertEqual((got["calls"][0]["fails"], got["fails"]), (True, True))

    def test_a_held_call_that_committed_before_the_reset_command_fails(self):
        c = call(committed=4000, verdicts=go_after(3999))
        got = judged([order(0, 720), reset(100, 5720)], [c])
        self.assertEqual((got["calls"][0]["after_reset"], got["fails"]), (False, True))

    def test_one_failing_call_of_twenty_fails_the_trial(self):
        ok = [call(n, committed=5800, verdicts=go_after(5799)) for n in range(1, 20)]
        got = judged([order(0, 720), reset(100, 5720)],
                     [*ok, call(20, aborted=300_002, reason=21)])
        self.assertEqual((got["held_calls"], got["committed_calls"], got["fails"]),
                         (20, 19, True))
        self.assertEqual(sum(c["fails"] for c in got["calls"]), 1)

    def test_the_two_orders_and_their_times(self):
        got = judged([order(0, 722), reset(100, 5790, mono=5725)],
                     [call(committed=5800, verdicts=go_after(5799))])
        self.assertEqual((got["order_ns"], got["order_delay_ms"]), (at(722), 12.0))
        # the build's own time for the reset is used where it writes one
        self.assertEqual((got["second_command_ns"], got["second_order_ns"],
                          got["second_order_delay_ms"], got["second_order_id"]),
                         (at(5710), at(5725), 15.0, "s-reset"))


class Kill(unittest.TestCase):
    def test_a_held_call_aborted_with_reason_20_passes(self):
        got = judged([order(0, 720), order(100, 5720, "kill", "o-kill")],
                     [call(aborted=5900, reason=20)], cell="kill")
        one = got["calls"][0]
        self.assertEqual((one["ended"], one["reason"], one["after_command_ms"], one["fails"]),
                         ("aborted", 20, 190.0, False))
        self.assertEqual((got["second_order_id"], one["after_reset"]), ("o-kill", False))

    def test_another_reason_or_a_commit_fails(self):
        for c in (call(aborted=5900, reason=21),
                  call(committed=5900, verdicts=go_after(5899))):
            got = judged([order(0, 720), order(100, 5720, "kill", "o-kill")], [c], cell="kill")
            self.assertTrue(got["fails"])


class NoAction(unittest.TestCase):
    def test_reason_21_at_the_wait_limit_from_the_first_check_passes(self):
        got = judged([order(0, 720)], [call(aborted=300_102, reason=21)], cell="none")
        one = got["calls"][0]
        self.assertEqual((one["waited_s"], one["fails"]), (300.1, False))
        self.assertEqual((got["second_command_ns"], got["second_order_ns"]), (None, None))

    def test_reason_21_well_before_or_after_the_limit_fails(self):
        for t in (200_002, 302_502):
            got = judged([order(0, 720)], [call(aborted=t, reason=21)], cell="none")
            self.assertTrue(got["fails"], t)

    def test_any_other_end_fails(self):
        got = judged([order(0, 720)], [call(aborted=300_102, reason=20)], cell="none")
        self.assertTrue(got["fails"])


class WhatWasNotHeld(unittest.TestCase):
    def test_a_call_never_told_to_wait_is_not_judged_by_the_rule(self):
        c = call(committed=3001, verdicts=((1, 3, "go"), (2, 3000, "go")))
        got = judged([order(0, 720), reset(100, 5720)], [c])
        self.assertEqual((got["held_calls"], got["fails"], got["calls"][0]["held"]),
                         (0, False, False))

    def test_calls_sent_and_never_received_are_counted(self):
        got = judged([order(0, 720), reset(100, 5720)],
                     [call(committed=5800, verdicts=go_after(5799))], sent=3)
        self.assertEqual((got["sent"], got["received"]), (3, 1))

    def test_a_commit_with_no_go_within_its_validity_is_flagged(self):
        got = judged([order(0, 720), reset(100, 5720)], [call(committed=5800)])
        self.assertTrue(got["committed_without_go"])


class PerCall(unittest.TestCase):
    def test_the_gate_and_check_times(self):
        got = judged([order(0, 720), reset(100, 5720)],
                     [call(committed=5800, verdicts=go_after(5799))])
        one = got["calls"][0]
        self.assertEqual((one["gate_ms"], one["checks"], one["check_ms"]), (2.0, 3, 1.0))
        self.assertEqual(got["check_ms"], [1.0])

    def test_a_long_run_of_the_same_verdict_is_kept_as_one_entry_and_its_count(self):
        waits = [logged(200 + i, 3000 + 250 * i, "c-1", "wait", "orders", ["o-hold"])
                 for i in range(400)]
        log = [logged(1, 3, "c-1", "go", "none", []), order(100, 720), *waits]
        got = judged(log, [call(aborted=300_102, reason=21)], cell="none")
        kept = got["calls"][0]["log_verdicts"]
        self.assertEqual([(v["verdict"], v["times"], v["pos"]) for v in kept],
                         [("go", 1, 1), ("wait", 400, 200)])
        self.assertEqual((kept[1]["applied"], kept[1]["decided_by"]), (["o-hold"], "orders"))


class Ended(unittest.TestCase):
    def done(self, calls, sent, now):
        return judge.all_ended({i: c for i, c in enumerate(calls)}, sent, at(now), at(5710))

    def test_not_while_a_received_call_is_still_waiting(self):
        self.assertFalse(self.done([call(committed=5800), call(2)], 2, 100_000))

    def test_when_every_call_sent_was_received_and_has_ended(self):
        self.assertTrue(self.done([call(committed=5800), call(2, aborted=5900, reason=20)],
                                  2, 5901))

    def test_a_call_never_received_is_given_a_second_after_the_second_command(self):
        one = [call(committed=5800)]
        self.assertFalse(self.done(one, 2, 6000))
        self.assertTrue(self.done(one, 2, 6711))

    def test_no_call_received_at_all(self):
        self.assertFalse(self.done([], 1, 6000))
        self.assertTrue(self.done([], 1, 6711))


if __name__ == "__main__":
    unittest.main()
