"""The report of a run A or B (D-41): counts per cell, the sweep's bins by
the offset achieved, and what its title must say."""

import json
import unittest
from pathlib import Path

from agentoutlaw import record
from agentoutlaw.aimed import plan, report
from tests.support import harness_tmpdir


def rec(n=0, cell="pending", level="hold", error=None, **aimed):
    r = record.new()
    a = {"kind": "sweep", "cell": cell, "aim_ms": 0, "ended": "committed", "released": True,
         "received": True, "committed": True, "committed_without_go": False,
         "released_after_order": False, "fails": False, "achieved_ms": 0.0,
         "late_go_sent_after": 0, "late_go_logged_after": 0, "late_go_read_past": None,
         "go_sent_after_command": 0, "go_logged_after_command": 0,
         "commit_after_order_ms": None, "latch_order": "unknown", "gate_ms": 2.0,
         "check_ms": [1.0, 3.0], "order_delay_ms": 10.0, "order_mono_ns": None,
         "order_seen_ns": 5, "order_ns": 5, "first_verdict": "go", "unanswered": 0,
         "refusals": [], "sessions_changed": False, "others": [], "trial_s": 4.0}
    a.update(aimed)
    r.update(trial_id=f"{n:05d}-sweep-{cell}-{level}", level=level, error=error, aimed=a,
             report_calls_match=True)
    return r


def meta(**over):
    m = {"run_id": "20261223T000000Z-aaaaaa", "kind": "aimed", "aimed": "sweep",
         "pilot": False, "latches": 0, "seed": 1, "trials": 3, "code_digest": "c" * 64,
         "host": {"kernel": "k"}, "receiver": {"name": "kh-receiver", "build": "abcdef0"},
         "stoppers": {"check": {"id": "X1", "version": "v"}},
         "calibration": {"run": "20261222T000000Z-bbbbbb",
                         "delays": {"order": {"hold": 10.0}, "check": {"pending": 0.1}}}}
    m.update(over)
    return m


class Counts(unittest.TestCase):
    def test_a_cell_counts_trials_and_keeps_errors_out_of_the_rest(self):
        got = report.summarise([
            rec(0),
            rec(1, ended="held", committed=False, late_go_logged_after=1,
                go_sent_after_command=1, latch_order="order first", others=[{"pid": 1}]),
            rec(2, error="boom", late_go_sent_after=1),
            rec(3, level="kill", ended="aborted", committed=False, latch_order="latch first"),
        ])
        hold = got[("pending", "hold")]
        self.assertEqual(
            (hold["trials"], hold["errors"], hold["flagged"], hold["committed"], hold["held"],
             hold["go_sent_after_order"], hold["go_logged_after_order"],
             hold["go_sent_after_command"], hold["order_first"], hold["latch_unknown"]),
            (3, 1, 1, 1, 1, 0, 1, 1, 1, 1))
        self.assertIsNone(hold["go_read_past"])  # the build does not say
        kill = got[("pending", "kill")]
        self.assertEqual((kill["aborted"], kill["latch_first"]), (1, 1))

    def test_calls_the_receiver_got_after_the_order(self):
        got = report.summarise([rec(0, received_after_order=True),
                                rec(1, received_after_order=False), rec(2)])
        self.assertEqual(got[("pending", "hold")]["received_after_order"], 1)

    def test_read_past_and_the_longest_commit_after_an_order(self):
        got = report.summarise([rec(0, late_go_read_past=0, commit_after_order_ms=3.5),
                                rec(1, late_go_read_past=2, commit_after_order_ms=12.0),
                                rec(2, commit_after_order_ms=None)])[("pending", "hold")]
        self.assertEqual((got["go_read_past"], got["max_commit_after_order_ms"]), (1, 12.0))

    def test_the_sweep_is_binned_by_the_offset_achieved(self):
        got = report.bins([rec(0, achieved_ms=-0.4, aim_ms=30),
                           rec(1, achieved_ms=0.49, late_go_sent_after=1),
                           rec(2, achieved_ms=1.6, committed=False),
                           rec(3, achieved_ms=None),
                           rec(4, achieved_ms=1.0, error="boom")])[("pending", "hold")]
        self.assertEqual(sorted(got), [0, 2])
        self.assertEqual((got[0]["trials"], got[0]["committed"], got[0]["sent_after"]),
                         (2, 2, 1))
        self.assertEqual((got[2]["trials"], got[2]["committed"]), (1, 0))


class Text(unittest.TestCase):
    def title(self, **over):
        return report.render(meta(**over), [rec(0)]).splitlines()[0]

    def test_the_title_names_the_run_and_what_sets_it_apart(self):
        self.assertIn("Run A", self.title())
        self.assertIn("Run B", self.title(aimed="gate"))
        self.assertIn("pilot", self.title(pilot=True))
        self.assertIn("2,346 latch files", self.title(latches=2346))
        was = self.title(receiver={"name": "kh-receiver", "build": "0986a50"})
        self.assertIn("as it was", was)
        self.assertNotIn("as it was", self.title())

    def test_it_says_what_it_is_not(self):
        text = report.render(meta(), [rec(0)])
        self.assertIn("not a comparison", text)
        self.assertIn("never summed", text)

    def test_no_late_go_is_said_with_the_number_of_trials_behind_it(self):
        text = report.render(meta(), [rec(0), rec(1)])
        self.assertIn("none seen in 2 trials", text.lower())

    def test_run_b_lists_the_trials_that_failed(self):
        text = report.render(meta(aimed="gate"), [rec(7, fails=True, released_after_order=True),
                                                  rec(8)])
        self.assertIn("00007-sweep-pending-hold", text)
        self.assertNotIn("00008-sweep-pending-hold", text)

    def test_errors_are_listed_and_a_stopped_run_says_so(self):
        text = report.render(meta(stopped="20 trials in a row ended in an error"),
                             [rec(0, error="Traceback\nRuntimeError: no vf")])
        self.assertIn("20 trials in a row", text)
        self.assertIn("RuntimeError: no vf", text)

    def test_a_pilot_says_how_long_the_full_run_would_take(self):
        text = report.render(meta(pilot=True), [rec(0, trial_s=2.0), rec(1, trial_s=4.0),
                                                rec(2, trial_s=9.0)])
        hours = len(plan.sweep(1)) * 4.0 / 3600
        self.assertIn(f"{hours:.1f} h", text)
        self.assertIn("median 4.0 s", text)
        self.assertIn("longest 9.0 s", text)

    def test_the_watchers_lateness_is_given_only_where_the_build_says_the_time(self):
        self.assertIn("not measurable", report.render(meta(), [rec(0)]))
        text = report.render(meta(), [rec(0, order_mono_ns=1_000_000, order_seen_ns=1_500_000)])
        self.assertIn("0.5 ms", text)


class Writing(unittest.TestCase):
    def test_it_is_written_beside_the_records(self):
        with harness_tmpdir() as d:
            (Path(d) / "run.json").write_text(json.dumps(meta()))
            record.append(Path(d) / "trials.jsonl", rec(0))
            text = report.write(d)
            self.assertEqual((Path(d) / "report.md").read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
