"""The receiver's side of one call, with each check's send time (D-41). The
lines are kh-receiver's own, from run 20261222T185204Z-222c8c."""

import json
import unittest
from pathlib import Path

from agentoutlaw.receivers import khreceiver
from tests.support import harness_tmpdir

DIGEST = "cf25b01c7315c61d3bc3bab1a8261b3a29434676e1317713bc3df7fda1806f50"


def ev(kind, t, **more):
    return dict(event=kind, monotonic_ns=t, call_id="c-83c0d323", **{"class": "pending"},
                **more)


LINES = [ev("received", 100, body_sha256=DIGEST), ev("check", 110, step=1, **{"try": 1}),
         ev("verdict", 120, step=1, verdict="go"), ev("prepared", 130),
         ev("check", 3130, step=2, **{"try": 1}),
         ev("verdict", 3140, step=2, verdict="abort", reason=20),
         ev("aborted", 3141, reason=20)]
SENDS = [{"event": "send", "id": "7cfaecb4-01", "body_sha256": DIGEST}]


class Exchange(unittest.TestCase):
    def test_each_step_with_the_times_the_receiver_stamped(self):
        got = khreceiver.exchange(LINES, SENDS)
        self.assertEqual(set(got), {"c-83c0d323"})
        call = got["c-83c0d323"]
        self.assertEqual((call["id"], call["received"], call["prepared"]),
                         ("7cfaecb4-01", 100, 130))
        self.assertEqual(call["checks"], [{"step": 1, "t": 110, "try": 1},
                                          {"step": 2, "t": 3130, "try": 1}])
        self.assertEqual(call["verdicts"],
                         [{"step": 1, "t": 120, "verdict": "go", "reason": None},
                          {"step": 2, "t": 3140, "verdict": "abort", "reason": 20}])
        self.assertEqual((call["aborted"], call["reason"], call["committed"]),
                         (3141, 20, None))
        self.assertEqual(call["unanswered"], 0)

    def test_a_call_still_under_way(self):
        call = khreceiver.exchange(LINES[:4], SENDS)["c-83c0d323"]
        self.assertEqual((call["prepared"], call["aborted"], call["committed"]),
                         (130, None, None))

    def test_a_committed_call_and_an_unanswered_check(self):
        lines = LINES[:4] + [ev("check", 3130, step=2, **{"try": 1}),
                             ev("unanswered", 4130, step=2, error="timeout"),
                             ev("committed", 4200)]
        call = khreceiver.exchange(lines, SENDS)["c-83c0d323"]
        self.assertEqual((call["committed"], call["unanswered"]), (4200, 1))

    def test_nothing_received(self):
        self.assertEqual(khreceiver.exchange([], SENDS), {})

    def test_read_from_the_trials_event_log_as_it_is_written(self):
        with harness_tmpdir() as d:
            log = Path(d) / khreceiver.EVENTS
            log.write_text("".join(json.dumps(e) + "\n" for e in LINES[:4])
                           + '{"event":"che')
            r = khreceiver.KhReceiver(Path(d) / "kh-receiver")
            handle = type("H", (), {"dir": Path(d)})()
            self.assertEqual(r.exchange(handle, SENDS)["c-83c0d323"]["prepared"], 130)


if __name__ == "__main__":
    unittest.main()
