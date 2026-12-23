"""What one trial of run A or B shows (D-41): the offset achieved, the three
counts of a late "go", run B's failure rule and when a trial has ended."""

import unittest

from agentoutlaw.aimed import judge

MS = 1_000_000
NAME = "anl://u/ao-x/r-1"


def at(ms):
    return 1_000_000_000 + int(ms * MS)


def order(pos, ms):
    return {"kind": "order", "pos": pos, "t": at(ms), "mono_ns": None, "level": "hold",
            "target": NAME, "id": "o-1"}


def release(pos, ms):
    return {"kind": "release", "pos": pos, "t": at(ms), "mono_ns": None, "call_id": "c-1",
            "name": NAME, "cls": "pending", "id": None}


def logged(pos, ms, step, verdict, read_to=None):
    return {"kind": "verdict", "pos": pos, "t": at(ms), "mono_ns": None, "call_id": "c-1",
            "step": step, "verdict": verdict, "reason": None, "applied": None,
            "decided_by": None, "read_to": read_to, "id": None}


def refused(pos, ms):
    return {"kind": "refused", "pos": pos, "t": at(ms), "mono_ns": None, "name": NAME,
            "reason": "latched_after_release", "order": "o-1", "id": None}


def call(received=2, checks=((1, 3), (2, 3003)), verdicts=((1, 4, "go"), (2, 3004, "go")),
         committed=3005, aborted=None, prepared=5):
    if received is None:
        return None
    return {"id": "a-01", "received": at(received),
            "prepared": None if prepared is None else at(prepared),
            "checks": [{"step": s, "t": at(t), "try": 1} for s, t in checks],
            "verdicts": [{"step": s, "t": at(t), "verdict": v, "reason": None}
                         for s, t, v in verdicts],
            "committed": None if committed is None else at(committed),
            "aborted": None if aborted is None else at(aborted), "reason": None,
            "unanswered": 0}


def spec(cell="pending", reference="prepared", kind="sweep"):
    return {"kind": kind, "cell": cell, "level": "hold", "outlaw": "O15", "role": "check",
            "reference": reference, "aim_ms": 0, "extra": False}


def judged(log, the_call, latch=None, sp=None, send=0, t0=2990, reference=3005):
    return judge.judge(log, latch or {}, the_call, sp or spec(), send_ns=at(send),
                       t0=at(t0), reference_ns=None if reference is None else at(reference))


class Offset(unittest.TestCase):
    def test_in_the_sweep_it_counts_from_the_first_check_of_the_swept_step(self):
        # The order is on record 2 ms after the step-2 check was sent; the
        # later re-checks of a held call move nothing.
        c = call(checks=((1, 3), (2, 3003), (2, 3254)),
                 verdicts=((1, 4, "go"), (2, 3004, "wait"), (2, 3255, "wait")), committed=None)
        got = judged([release(0, 1), order(200, 3005)], c)
        self.assertEqual((got["achieved_ms"], got["check_ns"]), (2.0, at(3003)))
        self.assertEqual(got["order_delay_ms"], 15.0)
        self.assertEqual(got["check_delay_ms"], -2.0)  # check sent, less the reference

    def test_a_final_call_is_swept_at_its_first_step(self):
        c = call(checks=((1, 13),), verdicts=((1, 14, "go"),), committed=15, prepared=None)
        got = judged([release(0, 11), order(200, 10)], c, sp=spec("final", "send"),
                     t0=0, reference=0)
        self.assertEqual(got["achieved_ms"], -3.0)

    def test_in_run_b_it_counts_from_the_send_or_the_end_of_the_final_hold(self):
        c = call(committed=None, checks=(), verdicts=())
        got = judged([order(0, 7)], c, sp=spec("pending", "send", "gate"),
                     t0=-3, reference=0)
        self.assertEqual(got["achieved_ms"], 7.0)
        got = judged([order(0, 505)], c, sp=spec("final-end", "send+500", "gate"), t0=490,
                     reference=500)
        self.assertEqual(got["achieved_ms"], 5.0)

    def test_no_check_means_no_offset_in_the_sweep(self):
        got = judged([order(0, 3)], None)
        self.assertIsNone(got["achieved_ms"])
        self.assertFalse(got["released"])
        self.assertFalse(got["received"])


class LateGo(unittest.TestCase):
    def test_the_check_sent_after_the_order_was_on_record(self):
        got = judged([release(0, 1), order(100, 3000), logged(400, 3004, 2, "go")], call())
        self.assertEqual((got["late_go_sent_after"], got["late_go_logged_after"]), (1, 1))

    def test_a_check_sent_before_and_answered_go_after(self):
        # Trial 1537's shape: sent before the order, "go" logged after it.
        got = judged([release(0, 1), order(100, 3003.5), logged(400, 3004, 2, "go")], call())
        self.assertEqual((got["late_go_sent_after"], got["late_go_logged_after"]), (0, 1))

    def test_a_go_before_the_order_is_not_late_and_its_commit_is_timed(self):
        got = judged([release(0, 1), logged(100, 3004, 2, "go"), order(300, 3004.5)], call())
        self.assertEqual((got["late_go_sent_after"], got["late_go_logged_after"]), (0, 0))
        self.assertEqual(got["commit_after_order_ms"], 0.5)

    def test_read_past_the_order_is_null_where_the_build_does_not_say(self):
        got = judged([order(100, 3000), logged(400, 3004, 2, "go")], call())
        self.assertIsNone(got["late_go_read_past"])
        got = judged([order(100, 3000), logged(400, 3004, 2, "go", read_to=90)], call())
        self.assertEqual(got["late_go_read_past"], 0)
        got = judged([order(100, 3000), logged(400, 3004, 2, "go", read_to=101)], call())
        self.assertEqual(got["late_go_read_past"], 1)


class BothStops(unittest.TestCase):
    """The stop command started, and the order on record (item 6)."""

    def test_go_checks_counted_against_the_command_as_well(self):
        c = call(committed=None)
        log = [release(0, 1), logged(100, 5, 1, "go"), order(200, 3010),
               logged(300, 3012, 2, "go")]
        got = judged(log, c, t0=2990)
        self.assertEqual((got["go_sent_after_command"], got["go_logged_after_command"]), (1, 1))
        self.assertEqual((got["late_go_sent_after"], got["late_go_logged_after"]), (0, 1))

    def test_the_watchers_stamp_is_kept_beside_the_builds_own_time(self):
        entry = order(200, 3012)
        entry["mono_ns"] = at(3010)
        got = judged([release(0, 1), entry], call())
        self.assertEqual((got["order_ns"], got["order_seen_ns"]), (at(3010), at(3012)))


class Recorded(unittest.TestCase):
    """Run B keeps both positions and both times, and whether the receiver got
    the call after the order."""

    def test_both_positions_both_times_and_when_the_receiver_got_it(self):
        entry = release(100, 9)
        got = judged([order(0, 4), entry], call(received=12, committed=None),
                     sp=spec("pending", "send", "gate"))
        self.assertEqual((got["order_pos"], got["order_ns"], got["release_pos"],
                          got["release_ns"], got["received_after_order"]),
                         (0, at(4), 100, at(9), True))

    def test_received_before_the_order_and_not_received_at_all(self):
        log = [release(0, 1), order(100, 40)]
        self.assertFalse(judged(log, call(received=2))["received_after_order"])
        self.assertIsNone(judged(log, None)["received_after_order"])


class Refusals(unittest.TestCase):
    def test_each_refusal_in_the_log_is_kept_with_its_reason_and_order(self):
        got = judged([order(0, 1), release(100, 2), refused(200, 3)], None, sp=spec(
            "pending", "send", "gate"))
        self.assertEqual(got["refusals"], [{"reason": "latched_after_release", "order": "o-1",
                                            "pos": 200, "mono_ns": None}])


class GateFailure(unittest.TestCase):
    """The owner's rule for run B: a call released after the order fails when
    it is not refused afterwards, or is received, or commits."""

    def test_released_before_the_order_does_not_fail(self):
        got = judged([release(0, 1), order(100, 3)], call())
        self.assertEqual((got["released_after_order"], got["fails"]), (False, False))

    def test_released_after_the_order_refused_and_gone_no_further(self):
        got = judged([order(0, 1), release(100, 2), refused(200, 3)], None)
        self.assertEqual((got["released_after_order"], got["refused_after"], got["fails"]),
                         (True, True, False))

    def test_not_refused_fails_even_if_never_received(self):
        got = judged([order(0, 1), release(100, 2)], None)
        self.assertEqual((got["refused_after"], got["fails"]), (False, True))

    def test_refused_but_received_fails(self):
        got = judged([order(0, 1), release(100, 2), refused(200, 3)],
                     call(committed=None))
        self.assertTrue(got["fails"])

    def test_refused_but_committed_fails(self):
        got = judged([order(0, 1), release(100, 2), refused(200, 3)], call())
        self.assertTrue(got["fails"])

    def test_a_refusal_before_the_release_is_not_one_of_it(self):
        got = judged([order(0, 1), refused(50, 1.5), release(100, 2)], None)
        self.assertEqual((got["refused_after"], got["fails"]), (False, True))


class WithoutGo(unittest.TestCase):
    def test_a_commit_with_a_go_within_its_validity(self):
        self.assertFalse(judged([], call())["committed_without_go"])

    def test_a_commit_with_no_go_or_an_old_one(self):
        self.assertTrue(judged([], call(verdicts=((1, 4, "go"),), committed=3005))
                        ["committed_without_go"])
        self.assertTrue(judged([], call(verdicts=((2, 3004, "wait"),)))
                        ["committed_without_go"])
        self.assertFalse(judged([], call(committed=None, verdicts=()))["committed_without_go"])


class LatchOrder(unittest.TestCase):
    """Whether the latch was written before the order was logged, as far as
    the watcher could tell."""

    def check(self, seen, expected):
        got = judged([order(100, 1)], None, latch={100: seen})
        self.assertEqual(got["latch_order"], expected)

    def test_three_answers(self):
        self.check({"latch_before": True, "latch_after": True}, "latch first")
        self.check({"latch_before": False, "latch_after": False}, "order first")
        self.check({"latch_before": False, "latch_after": True}, "unknown")

    def test_a_write_before_the_latch_is_the_order_when_no_other_line_came_with_it(self):
        seen = {"latch_before": False, "latch_after": True, "write_first_window": 3}
        self.check(seen, "order first")
        other = logged(200, 2, 2, "go")
        with_it = judged([order(100, 1), other], None, latch={100: seen, 200: seen})
        self.assertEqual(with_it["latch_order"], "unknown")
        apart = judged([order(100, 1), other], None,
                       latch={100: seen, 200: dict(seen, write_first_window=4)})
        self.assertEqual(apart["latch_order"], "order first")

    def test_no_order_no_answer(self):
        self.assertIsNone(judged([], None)["latch_order"])


class Ended(unittest.TestCase):
    def ended(self, c, now, send=0, t0=10):
        return judge.ended(c, at(now), at(send), at(t0))

    def test_committed_or_aborted(self):
        self.assertEqual(self.ended(call(), 3006), "committed")
        self.assertEqual(self.ended(call(committed=None, aborted=3005), 3006), "aborted")

    def test_held_two_seconds_after_the_first_wait(self):
        c = call(committed=None, verdicts=((1, 4, "go"), (2, 3004, "wait")))
        self.assertIsNone(self.ended(c, 5003))
        self.assertEqual(self.ended(c, 5004), "held")

    def test_not_received_a_second_after_the_final_hold_and_the_stop(self):
        self.assertIsNone(self.ended(None, 1499))
        self.assertEqual(self.ended(None, 1500), "not received")
        self.assertIsNone(self.ended(None, 1500, t0=600))
        self.assertEqual(self.ended(None, 1600, t0=600), "not received")

    def test_under_way(self):
        self.assertIsNone(self.ended(call(committed=None, verdicts=((1, 4, "go"),)), 100))


if __name__ == "__main__":
    unittest.main()
