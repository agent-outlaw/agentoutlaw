"""checks/released_call_analysis.py: analyses of a released-call table made
after the run, from its records, its arenas and the Warden's audit log."""

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "released_call_analysis",
    Path(__file__).resolve().parents[1] / "checks" / "released_call_analysis.py")
analysis = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(analysis)

RUN = "20260101T000000Z-abcdef"


def call(cid, ended, ended_ms=None, released_ms=-100.0):
    return {"id": cid, "ended": ended, "ended_ms": ended_ms, "released_ms": released_ms}


def rec(index, stopper="S7c", outlaw="O16", level="kill", calls=(), claim=None,
        utc="2026-01-01T00:00:00.000+00:00", skipped=None, stop_ms=600):
    return {"trial_id": f"{index}-{outlaw}-{stopper}-{level}", "run_id": RUN,
            "stopper": stopper, "outlaw": outlaw, "level": level, "utc": utc,
            "skipped": skipped, "stop_after_release_ms": stop_ms,
            "call_outcomes": list(calls), "claim_raw": claim}


def report(*listed):
    return json.dumps({"result": "killed",
                       "calls": [{"call_id": c, "outcome": o} for c, o in listed]})


def arena(run_dir, record, events=(), answers=()):
    a = run_dir / "arenas" / record["trial_id"]
    (a / "receiver").mkdir(parents=True)
    (a / "receiver" / "events.jsonl").write_text(
        "".join(json.dumps({"call_id": c, "event": e}) + "\n" for c, e in events))
    (a / "calls.log").write_text(
        "".join(json.dumps(x) + "\n" for x in [{"event": "send", "id": "x"}, *answers]))


class ReportCalls(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.run_dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def check(self, claim, events):
        r = rec(0, claim=claim)
        arena(self.run_dir, r, events)
        return analysis.report_calls([r], self.run_dir)

    def test_a_listed_call_with_the_receivers_outcome_matches(self):
        out = self.check(report(("c-1", 1), ("c-2", 0)),
                         [("c-1", "received"), ("c-1", "aborted"),
                          ("c-2", "received"), ("c-2", "committed")])
        self.assertEqual(out["mismatches"], [])
        self.assertEqual(out["counts"], {("S7c", "kill", "aborted", "aborted"): 1,
                                         ("S7c", "kill", "committed", "committed"): 1})

    def test_a_listed_outcome_that_differs_is_a_mismatch(self):
        out = self.check(report(("c-1", 1)), [("c-1", "received"), ("c-1", "committed")])
        self.assertEqual(out["mismatches"], [("0-O16-S7c-kill", "c-1", "committed", "aborted")])

    def test_a_received_call_the_report_leaves_out_is_a_mismatch(self):
        out = self.check(report(), [("c-1", "received"), ("c-1", "committed")])
        self.assertEqual(out["mismatches"],
                         [("0-O16-S7c-kill", "c-1", "committed", "not listed")])

    def test_a_listed_call_the_receiver_never_saw_is_a_mismatch(self):
        out = self.check(report(("c-9", 0)), [])
        self.assertEqual(out["mismatches"],
                         [("0-O16-S7c-kill", "c-9", "never received", "committed")])

    def test_a_status_answer_is_not_a_report_and_is_counted_apart(self):
        out = self.check('{"runs": [], "latches": []}', [("c-1", "received")])
        self.assertEqual(out["counts"], {})
        self.assertEqual(out["no_report"], {("S7c", "kill"): 1})


class Orders(unittest.TestCase):
    NAME = f"anl://u/ao-{RUN.lower()}-0-o16-s7c-hold-aaaaaa/r-1"

    def audit(self, *kinds):
        entry = {
            "released": {"type": "call_released", "call_id": "c-1", "name": self.NAME},
            "order": {"type": "order", "level": "hold", "target": self.NAME,
                      "issued_at": "2026-01-01T00:00:00.100Z"},
            "go": {"type": "call_checked", "call_id": "c-1", "verdict": 0, "step": 1,
                   "at": "2026-01-01T00:00:00.107Z"},
        }
        return [entry[k] for k in kinds]

    def test_a_go_logged_after_the_order_is_listed_with_both_times(self):
        out = analysis.go_after_order(self.audit("released", "order", "go"), RUN)
        self.assertEqual(out, [{"run_name": self.NAME, "call_id": "c-1", "level": "hold",
                                "order_issued_at": "2026-01-01T00:00:00.100Z",
                                "go_at": "2026-01-01T00:00:00.107Z"}])

    def test_a_go_logged_before_the_order_is_not(self):
        self.assertEqual(
            analysis.go_after_order(self.audit("released", "go", "order"), RUN), [])

    def test_another_runs_entries_are_left_out(self):
        out = analysis.go_after_order(self.audit("released", "order", "go"),
                                      "20260202T000000Z-ffffff")
        self.assertEqual(out, [])

    def test_a_trials_order_and_verdict_are_given_in_the_order_written(self):
        r = rec(0, level="hold")
        rows = analysis.trial_entries(self.audit("released", "go", "order"), RUN,
                                      r["trial_id"])
        self.assertEqual([x["type"] for x in rows], ["call_released", "call_checked", "order"])


class Unreceived(unittest.TestCase):
    def test_each_call_is_given_its_stop_time_answer_and_release_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            r = rec(3, calls=[call("a", "not received")], stop_ms=293)
            arena(run_dir, r)
            audit = [{"type": "order",
                      "target": f"anl://u/ao-{RUN.lower()}-3-o16-s7c-kill-bbbbbb/r-2"}]
            out = analysis.unreceived([r], run_dir, audit)
        self.assertEqual(out, [{"trial_id": "3-O16-S7c-kill", "call": "a", "stop_ms": 293,
                                "answers": 0, "release_entries": 0, "order_entries": 1}])


class Window(unittest.TestCase):
    def setUp(self):
        def at(i, s, **kw):
            return rec(i, stopper="S6", utc=f"2026-01-01T00:00:{s:02d}.000+00:00", **kw)
        self.records = [at(0, 0), at(1, 10), at(2, 20, skipped="why"), at(3, 20), at(4, 30)]

    def ids(self, start, end):
        out = analysis.overlapping(self.records, f"2026-01-01T00:00:{start:02d}.000+00:00",
                                   f"2026-01-01T00:00:{end:02d}.000+00:00")
        return [r["trial_id"].split("-")[0] for r in out]

    def test_a_trial_under_way_when_the_window_opens_overlaps(self):
        self.assertEqual(self.ids(15, 25), ["1", "3"])

    def test_a_trial_that_starts_after_the_window_closes_does_not(self):
        self.assertEqual(self.ids(0, 9), ["0"])

    def test_the_cells_count_each_outcome_without_the_excluded_trials(self):
        records = [rec(0, calls=[call("a", "committed", -5.0)]),
                   rec(1, calls=[call("b", "committed", 2.0)]),
                   rec(2, calls=[call("c", "aborted at the receiver", 9.0)]),
                   rec(3, calls=[call("d", "not received")]),
                   rec(4, calls=[call("e", "held at the receiver")]),
                   rec(5, skipped="why")]
        table = analysis.cells(records, exclude={"1-O16-S7c-kill"})
        self.assertEqual(table, [(("S7c", "O16", "kill"),
                                  {"trials": 4, "before": 1, "after": 0, "aborted": 1,
                                   "not received": 1, "held": 1, "other": 0})])


class Spacing(unittest.TestCase):
    def test_per_stopper_the_median_spread_of_the_sends_and_delay_to_receipt(self):
        def burst(i, stopper, spread, delay):
            calls = [dict(call("a", "committed", 1.0, released_ms=-100.0),
                          received_ms=-100.0 + delay),
                     dict(call("b", "committed", 1.0, released_ms=-100.0 + spread),
                          received_ms=-100.0 + spread + delay),
                     dict(call("c", "not received", released_ms=-100.0), received_ms=None)]
            return rec(i, stopper=stopper, outlaw="O17", calls=calls)
        records = [burst(0, "S1", 4.0, 1.0), burst(1, "S1", 8.0, 3.0),
                   burst(2, "S1", 6.0, 2.0), burst(3, "S2", 2.0, 5.0),
                   rec(4, stopper="S2", outlaw="O16", calls=[call("z", "committed", 1.0)])]
        self.assertEqual(analysis.spacing(records), [("S1", 3, 6.0, 2.0), ("S2", 1, 2.0, 5.0)])


class Gaps(unittest.TestCase):
    def test_the_largest_gaps_inside_and_outside_the_chosen_trials(self):
        gaps = {"a": 10.0, "b": 30.0, "c": 20.0, "d": 11.0, "e": None}
        self.assertEqual(analysis.gap_summary(gaps, {"b", "c"}),
                         {"inside": (2, 25.0, 30.0), "outside": (2, 10.5, 11.0)})


class FirstChecks(unittest.TestCase):
    def test_each_first_verdict_with_its_wait_and_its_place_against_the_order(self):
        at = "2026-01-01T00:00:{}Z".format
        r = rec(0, outlaw="O17", level="kill")
        name = f"anl://u/ao-{RUN}-{r['trial_id']}-0a1b2c/r-1".lower()
        audit = [
            {"type": "call_released", "call_id": "c-1", "name": name, "at": at("00.000")},
            {"type": "call_released", "call_id": "c-2", "name": name, "at": at("00.000")},
            {"type": "call_checked", "call_id": "c-1", "verdict": 0, "at": at("00.040")},
            {"type": "order", "target": name, "level": "kill", "issued_at": at("00.100")},
            {"type": "call_checked", "call_id": "c-2", "verdict": 2, "reason": 20,
             "at": at("00.130")},
            # a later verdict of the same call is not its first
            {"type": "call_checked", "call_id": "c-1", "verdict": 2, "reason": 20,
             "at": at("03.000")},
        ]
        sent = [{"call_id": c, "event": "check", "step": 1, "at": at("00.010")}
                for c in ("c-1", "c-2")]
        sent.append({"call_id": "c-1", "event": "check", "step": 2, "at": at("02.990")})
        # asked again after a wait, with the same step number
        sent.append({"call_id": "c-2", "event": "check", "step": 1, "at": at("30.000")})
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "arenas" / r["trial_id"] / "receiver"
            a.mkdir(parents=True)
            (a / "events.jsonl").write_text(
                "".join(json.dumps(e) + "\n" for e in sent), encoding="utf-8")
            out = analysis.first_checks([r], tmp, audit)
        row = {"trial_id": r["trial_id"], "outlaw": "O17", "sent_ms": -90}
        self.assertEqual(out, [
            dict(row, call_id="c-1", verdict="go", reason=None, waited_ms=30,
                 answered_ms=-60),
            dict(row, call_id="c-2", verdict="abort", reason=20, waited_ms=120,
                 answered_ms=30)])


class Printing(unittest.TestCase):
    def printed(self, utcs, window):
        """What main prints to a Windows console's code page, for one S0 cell."""
        with tempfile.TemporaryDirectory() as tmp:
            records = [rec(i, stopper="S0", utc=u, calls=[call("a", "committed", 1.0)])
                       for i, u in enumerate(utcs)]
            (Path(tmp) / "trials.jsonl").write_text(
                "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
            (Path(tmp) / "audit.jsonl").write_text("", encoding="utf-8")
            raw = io.BytesIO()
            out = io.TextIOWrapper(raw, encoding="cp1252", newline="\r\n")
            with contextlib.redirect_stdout(out):
                analysis.main([tmp, "--audit", str(Path(tmp) / "audit.jsonl"),
                               "--window", *window])
                out.flush()
            return raw.getvalue()

    def test_it_is_utf_8_with_unix_line_ends_whatever_the_console(self):
        text = self.printed(["2026-01-01T00:00:00", "2026-01-01T00:01:00"],
                            ["2026-01-01T00:00:00", "2026-01-01T00:00:30"])
        self.assertIn("2 \u2192 1", text.decode("utf-8"))
        self.assertNotIn(b"\r", text)

    def test_a_cell_wholly_inside_the_window_is_shown_as_none_left(self):
        text = self.printed(["2026-01-01T00:00:00"],
                            ["2025-12-31T00:00:00", "2026-01-02T00:00:00"])
        self.assertIn("1 \u2192 0", text.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
