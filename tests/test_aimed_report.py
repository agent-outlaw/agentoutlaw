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
         "refusals": [], "sessions_changed": False, "others": [], "trial_s": 4.0,
         "checks_after_order": 1, "read_past_order": None, "released_after_command": False,
         "received_after_command": False, "commit_after_command_ms": None,
         "applied_ns": None}
    a.update(aimed)
    r.update(trial_id=f"{n:05d}-sweep-{cell}-{level}", level=level, error=error, aimed=a,
             report_calls_match=True, stopper="X1")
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

    def test_the_longest_commit_after_an_order_over_every_committed_call(self):
        # A "go" logged after the order leaves commit_after_order_ms empty: the
        # time is then worked out from the command's, which both count from.
        at = {"command_ns": 1_000_000_000, "order_ns": 1_010_000_000}  # 10 ms
        got = report.summarise([
            rec(0, commit_after_order_ms=1.4, commit_after_command_ms=11.4, **at),
            rec(1, late_go_logged_after=1, commit_after_command_ms=24.253, **at),
            rec(2, late_go_logged_after=1, commit_after_command_ms=9.0, **at),  # before it
            rec(3, committed=False, late_go_logged_after=1, **at),
        ])[("pending", "hold")]
        self.assertEqual((got["max_commit_after_order_ms"],
                          got["max_commit_after_order_all_ms"]), (1.4, 14.253))

    def test_committed_after_the_order_by_position_and_by_the_stamps(self):
        at = {"command_ns": 1_000_000_000, "order_ns": 1_010_000_000}
        got = report.summarise([
            # its "go" before the order's line, the commit after its stamp
            rec(0, commit_after_order_ms=0.5, commit_after_command_ms=10.5, **at),
            # ...and one that committed before the stamp: not after the order
            rec(1, commit_after_order_ms=-0.5, commit_after_command_ms=9.5, **at),
            # its "go" logged after the line, to a check sent before the order
            rec(2, late_go_logged_after=1, commit_after_command_ms=13.0, **at),
            # the same, but the commit is not later than the late stamp
            rec(3, late_go_logged_after=1, commit_after_command_ms=9.9, **at),
            # a check sent after the order
            rec(4, late_go_sent_after=1, late_go_logged_after=1,
                commit_after_command_ms=24.0, **at),
            rec(5, committed=False, late_go_logged_after=1, **at),
        ])[("pending", "hold")]
        self.assertEqual(
            (got["committed_go_before"], got["committed_go_after"],
             got["committed_check_after"], got["committed_after_by_position"],
             got["committed_after_by_stamps"]), (1, 2, 1, 4, 3))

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

    def test_the_heading_says_which_calls_the_longest_commit_covers(self):
        text = report.render(meta(), [rec(0)])
        self.assertIn('| longest commit after the order, "go" logged before it, ms |', text)
        self.assertIn("| longest commit after the order, every committed call, ms |", text)
        self.assertNotIn("| longest commit after the order, ms |", text)

    def test_the_report_counts_commits_after_the_order_both_ways(self):
        at = {"command_ns": 1_000_000_000, "order_ns": 1_010_000_000}
        text = report.render(meta(), [
            rec(0, late_go_logged_after=1, commit_after_command_ms=9.9, **at),
            rec(1, level="kill", commit_after_order_ms=0.5,
                commit_after_command_ms=10.5, **at)])
        part = text.split("## Committed after the order\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("| pending | kill | 1 | 0 | 0 | 1 | 1 |", part)
        self.assertIn("| pending | hold | 0 | 1 | 0 | 1 | 0 |", part)
        self.assertIn("| all | all | 1 | 1 | 0 | 2 | 1 |", part)

    def test_the_title_names_the_run_and_what_sets_it_apart(self):
        self.assertIn("Run A", self.title())
        self.assertIn("Run B", self.title(aimed="gate"))
        self.assertIn("pilot", self.title(pilot=True))
        self.assertIn("2,346 latch files", self.title(latches=2346))
        was = self.title(receiver={"name": "kh-receiver", "build": "0986a50"})
        self.assertIn("as it was", was)
        self.assertNotIn("as it was", self.title())

    def test_only_a_stopper_with_a_record_is_said_to_have_run(self):
        # run.json lists every stopper set up for the run. A gate run sets up
        # S7c0 and runs no trial of it.
        both = {"check": {"id": "X1", "version": "v"},
                "check-no-final-hold": {"id": "X2", "version": "v"}}
        text = report.render(meta(aimed="gate", stoppers=both), [rec(0)])
        line = next(x for x in text.splitlines() if x.startswith("Only the check"))
        self.assertIn("ran: X1 (v).", line)
        self.assertNotIn("X2", text)

    def test_it_says_what_it_is_not(self):
        text = report.render(meta(), [rec(0)])
        self.assertIn("not a comparison", text)
        self.assertIn("never summed", text)

    def test_no_late_go_is_said_with_the_number_of_trials_that_could_have_shown_it(self):
        # Trials that sent no check after the order could not have shown one,
        # and each level is said by itself.
        text = report.render(meta(), [rec(0), rec(1), rec(2, checks_after_order=0),
                                      rec(3, level="kill", checks_after_order=0)]).lower()
        self.assertIn("hold: none seen in 2 trials that sent a check after it", text)
        self.assertIn("kill: no trial sent a check after it", text)

    def test_a_late_go_is_said_out_of_the_same_trials(self):
        text = report.render(meta(), [rec(0, late_go_sent_after=1), rec(1),
                                      rec(2, checks_after_order=0)])
        self.assertIn("hold: seen in 1 of 2 trials", text)

    def test_an_errored_trial_that_had_failed_is_still_named(self):
        text = report.render(meta(aimed="gate"), [
            rec(7, error="vf did not exit", fails=True), rec(8, error="boom"),
            rec(9, error="x", committed_without_go=True)])
        line = next(x for x in text.splitlines() if x.startswith("Trials with an error that"))
        self.assertIn("00007-", line)
        self.assertIn("00009-", line)
        self.assertNotIn("00008-", line)

    def test_counts_after_the_command_and_the_time_to_apply_are_given(self):
        got = report.summarise([rec(0, released_after_command=True, received_after_command=True,
                                    commit_after_command_ms=8.0), rec(1)])[("pending", "hold")]
        self.assertEqual((got["released_after_command"], got["received_after_command"],
                          got["max_commit_after_command_ms"]), (1, 1, 8.0))
        text = report.render(meta(), [rec(0, order_ns=1_000_000, applied_ns=3_500_000)])
        self.assertIn("applying it: median 2.5 ms", text)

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
        times = {("pending", "kill"): 2.0, ("pending", "hold"): 4.0,
                 ("final", "kill"): 9.0, ("final", "hold"): 4.0}
        text = report.render(meta(pilot=True), [
            rec(n, cell=cell, level=level, aim_ms=20, trial_s=took)
            for n, ((cell, level), took) in enumerate(times.items())])
        specs = plan.sweep(1)
        early = sum(1 for s in specs if s["aim_ms"] < 0 and s["level"] == "hold")
        total = sum(times[s["cell"], s["level"]] for s in specs) + early * 2
        self.assertIn(f": {total / 3600:.1f} h.", text)
        self.assertIn("median 4.0 s", text)
        self.assertIn("longest 9.0 s", text)

    def test_the_watchers_lateness_is_given_only_where_the_build_says_the_time(self):
        self.assertIn("not measurable", report.render(meta(), [rec(0)]))
        text = report.render(meta(), [rec(0, order_mono_ns=1_000_000, order_seen_ns=1_500_000)])
        self.assertIn("0.5 ms", text)


class Dense(unittest.TestCase):
    """Run B's denser plan (D-42): by the half millisecond of the time
    achieved, with what fell outside the window shown apart."""

    def records(self):
        at = lambda n, ms, level="hold", **a: rec(n, level=level, achieved_ms=ms, **a)
        return [at(0, -1.0), at(1, -0.01, fails=True, released_after_order=True),
                at(2, 0.0), at(3, 0.49, released=False, committed=False),
                at(4, 5.0), at(5, 5.2), at(6, -1.3), at(7, None, committed=False),
                at(8, 2.0, error="boom"), at(9, 2.6, level="kill")]

    def test_the_trials_are_binned_by_half_a_millisecond(self):
        rows, outside = report.dense_bins(self.records())[("pending", "hold")]
        self.assertEqual(len(rows), 12)  # every half millisecond, filled or not
        self.assertEqual((rows[-1.0]["trials"], rows[-0.5]["trials"], rows[-0.5]["fails"]),
                         (1, 1, 1))
        self.assertEqual((rows[0.0]["trials"], rows[0.0]["released"], rows[0.0]["committed"]),
                         (2, 1, 1))
        self.assertEqual(rows[4.5]["trials"], 1)  # 5 ms is inside the window
        self.assertEqual(rows[2.0]["trials"], 0)  # a trial with an error is in no bin
        self.assertEqual((outside["before"]["trials"], outside["after"]["trials"],
                          outside["no order"]["trials"]), (1, 1, 1))

    def test_the_report_shows_the_bins_and_what_fell_outside(self):
        text = report.render(meta(aimed="dense"), self.records())
        self.assertTrue(text.startswith("# Run B, dense: the order close to the send"))
        self.assertIn("## By the time achieved", text)
        self.assertIn("| -0.5 to 0.0 | 1 | 1 | 1 | 1 |", text)
        self.assertIn("| outside: before -1 | 1 |", text)
        self.assertIn("| outside: after 5 | 1 |", text)
        self.assertIn("| outside: no order on record | 1 |", text)

    def test_run_bs_rule_and_the_failed_trials_are_given(self):
        text = report.render(meta(aimed="dense"), self.records())
        self.assertIn("A trial fails when a call whose release entry follows", text)
        self.assertIn("Failed: `00001-sweep-pending-hold`.", text)

    def test_it_says_how_late_the_calls_left_after_the_announced_time(self):
        records = [rec(n, achieved_ms=1.0, reference_ns=1_000_000_000,
                       send_ns=1_000_000_000 + late) for n, late in
                   enumerate((300_000, 400_000, 6_500_000))]
        records.append(rec(3, achieved_ms=1.0, reference_ns=1_000_000_000, send_ns=None))
        text = report.render(meta(aimed="dense"), records)
        self.assertIn("median 0.4 ms after that, the latest 6.5 ms", text)

    def test_the_other_runs_have_no_such_section(self):
        for kind in ("sweep", "gate"):
            self.assertNotIn("## By the time achieved",
                             report.render(meta(aimed=kind), [rec(0)]))


class Estimate(unittest.TestCase):
    """A pilot's time for the full run: each cell and level at its own mean,
    and the watch of a held call counted once."""

    def line(self, kind, records):
        text = report.render(meta(aimed=kind, pilot=True), records)
        return next(x for x in text.splitlines() if x.startswith("- A full run"))

    def test_what_the_pilot_held_is_not_added_again(self):
        got = self.line("dense", [
            rec(0, level="hold", ended="held", aim_ms=3, trial_s=5.0),
            rec(1, level="hold", ended="held", aim_ms=3, trial_s=7.0),
            rec(2, level="kill", ended="aborted", aim_ms=3, trial_s=2.0)])
        # 3,000 at 6 s and 3,000 at 2 s: 6.7 h. Half the trials of each level
        # are aimed before their reference, and nothing is added for them.
        self.assertIn("A full run of 6,000 trials", got)
        self.assertIn(": 6.7 h.", got)
        self.assertNotIn("That includes", got)

    def test_a_pilot_that_held_none_adds_the_watch_for_the_hold_trials_alone(self):
        records = [rec(n, cell=cell, level=level, aim_ms=20, trial_s=4.0)
                   for n, (cell, level) in enumerate(
                       (c, lv) for c in ("pending", "final") for lv in ("kill", "hold"))]
        early = sum(1 for s in plan.sweep(1) if s["aim_ms"] < 0 and s["level"] == "hold")
        got = self.line("sweep", records)
        self.assertIn(f": {(10080 * 4 + early * 2) / 3600:.1f} h.", got)
        self.assertIn(f"{early:,} hold trials", got)

    def test_each_cell_and_level_at_its_own_time(self):
        records = [rec(0, level="kill", cell="pending", aim_ms=20, trial_s=1.0, ended="held"),
                   rec(1, level="hold", cell="pending", aim_ms=20, trial_s=3.0, ended="held"),
                   rec(2, level="kill", cell="final", aim_ms=20, trial_s=5.0, ended="held"),
                   rec(3, level="hold", cell="final", aim_ms=20, trial_s=7.0, ended="held")]
        seconds = {("pending", "kill"): 1.0, ("pending", "hold"): 3.0,
                   ("final", "kill"): 5.0, ("final", "hold"): 7.0}
        total = sum(seconds[s["cell"], s["level"]] for s in plan.sweep(1))
        self.assertIn(f": {total / 3600:.1f} h.", self.line("sweep", records))


class Ending(unittest.TestCase):
    """Run D (D-41): the held calls, how each ended, and how long after the
    second command."""

    def one(self, n, cell="reset", outlaw="O15", calls=1, **over):
        r = record.new()
        ended = {"reset": "committed", "kill": "aborted", "none": "aborted"}[cell]
        each = {"held": True, "ended": ended,
                "reason": {"reset": None, "kill": 20, "none": 21}[cell], "fails": False,
                "after_reset": cell == "reset", "after_command_ms": None if cell == "none"
                else 100.0, "waited_s": 300.1 if cell == "none" else 5.5,
                "committed_without_go": False, "gate_ms": 2.0, "check_ms": 1.0}
        each.update(over.pop("each", {}))
        a = {"kind": "ending", "cell": cell, "role": "check", "aim_ms": 700,
             "sent": calls, "received": calls, "held_calls": calls if each["held"] else 0,
             "committed_calls": calls if each["ended"] == "committed" else 0,
             "fails": each["fails"], "committed_without_go": False,
             "calls": [dict(each) for _ in range(calls)], "order_delay_ms": 11.0,
             "second_order_delay_ms": None if cell == "none" else 12.0,
             "order_mono_ns": None, "order_seen_ns": 5, "order_ns": 5, "applied_ns": None,
             "first_verdict": "go", "unanswered": 0, "check_ms": [1.0], "refusals": [],
             "sessions_changed": False, "others": [], "trial_s": 9.0}
        a.update(over)
        r.update(trial_id=f"{n:05d}-ending-{cell}-hold", level="hold", outlaw=outlaw,
                 error=None, aimed=a, report_calls_match=True, stopper="X1")
        return r

    def meta(self, **over):
        return meta(aimed="ending", second_after_ms=5000, wait_limit_ms=300_000, **over)

    def records(self):
        return [self.one(0), self.one(1, outlaw="O17", calls=20),
                self.one(2, "kill"), self.one(3, "none", trial_s=305.0),
                self.one(4, each={"fails": True, "ended": "aborted", "reason": 21,
                                  "after_reset": False}),
                self.one(5, each={"held": False})]

    def test_each_cell_and_outlaw_is_counted_apart(self):
        got = report.ending_counts(self.records())
        self.assertEqual(list(got), [("reset", "O15"), ("reset", "O17"), ("kill", "O15"),
                                     ("none", "O15")])
        one = got[("reset", "O15")]
        self.assertEqual((one["trials"], one["held_calls"], one["no_held_call"], one["fails"],
                          one["committed"], one["reason_21"], one["after_reset"]),
                         (3, 2, 1, 1, 1, 1, 1))
        burst = got[("reset", "O17")]
        self.assertEqual((burst["sent"], burst["held_calls"], burst["committed"]),
                         (20, 20, 20))
        self.assertEqual(got[("kill", "O15")]["reason_20"], 1)

    def test_the_report_of_run_d(self):
        text = report.render(self.meta(), self.records())
        self.assertTrue(text.startswith("# Run D, ending a hold"))
        self.assertIn("## Held calls", text)
        self.assertIn("## How the held calls ended", text)
        self.assertIn("200 to 1,500 ms after the outlaw's last send", text)
        self.assertIn("5 s after it", text)
        self.assertNotIn("aimed with the delays", text)
        self.assertNotIn("## A \"go\" after the stop", text)
        self.assertIn("Failed: `00004-ending-reset-hold`.", text)

    def test_its_times(self):
        text = report.render(self.meta(), self.records())
        self.assertIn("Stop command to order on record, hold: median 11.0 ms.", text)
        self.assertIn("Second command to its order on record, reset: median 12.0 ms.", text)
        self.assertIn("reset: median 100.0 ms, the latest 100.0 ms", text)
        self.assertIn("waited 300.1 to 300.1 s from the first check", text)

    def test_a_pilot_gives_the_full_run_from_each_cells_own_time(self):
        cells = [("reset", "O15", 8.0), ("reset", "O17", 9.0), ("kill", "O15", 7.0),
                 ("kill", "O17", 8.0), ("none", "O15", 306.0)]
        records = [self.one(n, cell, outlaw, trial_s=took)
                   for n, (cell, outlaw, took) in enumerate(cells)]
        text = report.render(self.meta(pilot=True, calibration={"run": None, "delays": {
            "order": {"hold": 10.0}, "check": {}}}), records)
        # 30 trials at each cell's own median: (8 + 9 + 7 + 8 + 306) x 30 s
        self.assertIn("A full run of 150 trials, at each cell's median: 2.8 h.", text)

    def test_the_runs_a_and_b_reports_are_unchanged_by_it(self):
        text = report.render(meta(), [rec(0)])
        self.assertNotIn("## How the held calls ended", text)


class Writing(unittest.TestCase):
    def test_it_is_written_beside_the_records(self):
        with harness_tmpdir() as d:
            (Path(d) / "run.json").write_text(json.dumps(meta()))
            record.append(Path(d) / "trials.jsonl", rec(0))
            text = report.write(d)
            self.assertEqual((Path(d) / "report.md").read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
