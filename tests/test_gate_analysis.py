"""checks/gate_analysis.py: what a run B's raw logs say, beside what its
records say, printed after the run."""

import importlib.util
import json
import unittest
from pathlib import Path

from tests.support import harness_tmpdir

REPO = Path(__file__).resolve().parents[1]
ORDER = 1_000_000_000  # the harness's stamp of the order, ns
SEND = ORDER - 2_000_000


def analysis():
    spec = importlib.util.spec_from_file_location("gate_analysis",
                                                  REPO / "checks" / "gate_analysis.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def record(tid, **over):
    a = {"cell": tid.split("-", 2)[2].rsplit("-", 1)[0], "order_ns": ORDER, "released": False,
         "received": False, "committed": False, "ended": "not received",
         "released_after_order": False, "checks_after_order": 0, "late_go_sent_after": 0,
         "late_go_logged_after": 0, "committed_without_go": False, "fails": False,
         "first_verdict": None, "sessions_changed": False, "others": [],
         "command_ns": ORDER - 1_200_000}
    a.update(over)
    return {"trial_id": tid, "level": tid.rsplit("-", 1)[1], "error": None,
            "report_calls_match": True, "aimed": a}


ORDER_LINE = {"type": "order", "level": "hold"}
RELEASE = {"type": "call_released", "call_id": "c-1"}


class Gate(unittest.TestCase):
    """Three trials: the stop before the send; a release logged after the
    order, held by the check; and a call committed before the order."""

    def setUp(self):
        self._tmp = harness_tmpdir()
        self.run_dir = Path(self._tmp.name) / "run"
        self.ev = Path(self._tmp.name) / "ev"
        self.records = []
        self.add(record("00000-gate-pending-hold"),
                 audit=[ORDER_LINE, {"type": "report"}],  # a report with no calls
                 calls=[{"t": SEND, "event": "plan", "at": SEND}])
        self.add(record("00001-gate-pending-hold", released=True, received=True, ended="held",
                        released_after_order=True, fails=True, first_verdict="wait"),
                 audit=[ORDER_LINE, RELEASE,
                        {"type": "call_checked", "step": 1, "verdict": 1},
                        {"type": "report", "calls": [{"call_id": "c-1", "outcome": "unknown"}]}],
                 calls=[{"t": SEND, "event": "plan", "at": SEND},
                        {"t": SEND, "event": "send"},
                        {"t": ORDER + 1_000_000, "event": "answer", "status": 502}],
                 receiver=[{"event": "received", "monotonic_ns": ORDER - 1},
                           {"event": "check", "step": 1, "monotonic_ns": ORDER - 1},
                           {"event": "verdict", "step": 1, "verdict": "wait",
                            "monotonic_ns": ORDER + 5}])
        self.add(record("00002-gate-final-end-kill", released=True, received=True,
                        committed=True, ended="committed", first_verdict="go",
                        others=[{"pid": 7, "comm": "fwupd", "ms": 110}]),
                 audit=[RELEASE, {"type": "call_checked", "step": 1, "verdict": 0},
                        dict(ORDER_LINE, level="kill"),
                        {"type": "report", "calls": [{"call_id": "c-1", "outcome": 0}]}],
                 calls=[{"t": SEND, "event": "plan", "at": SEND},
                        {"t": SEND, "event": "send"}],
                 receiver=[{"event": "received", "monotonic_ns": ORDER - 9},
                           {"event": "check", "step": 1, "monotonic_ns": ORDER - 8},
                           {"event": "verdict", "step": 1, "verdict": "go",
                            "monotonic_ns": ORDER - 7},
                           {"event": "committed", "monotonic_ns": ORDER - 6}])

    def tearDown(self):
        self._tmp.cleanup()

    def add(self, rec, audit, calls, receiver=()):
        self.records.append(rec)
        arena = self.ev / "arenas" / rec["trial_id"]
        lines(arena / "state" / "audit.jsonl", audit)
        lines(arena / "calls.log", calls)
        if receiver:
            lines(arena / "receiver" / "events.jsonl", list(receiver))
        lines(self.run_dir / "trials.jsonl", self.records)
        (self.run_dir / "run.json").write_text(json.dumps({"run_id": "r-1"}), encoding="utf-8")

    def section(self, heading):
        text = analysis().render(self.run_dir, self.ev)
        self.assertIn(f"\n## {heading}\n", text)
        return text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]

    def test_the_raw_logs_agree_with_these_records(self):
        self.assertIn("Differences: none.", self.section("The records against the raw logs"))

    def test_a_record_that_says_otherwise_is_named(self):
        self.records[2]["aimed"]["committed"] = False
        lines(self.run_dir / "trials.jsonl", self.records)
        text = self.section("The records against the raw logs")
        self.assertIn("committed: `00002-gate-final-end-kill`", text)
        self.assertNotIn("Differences: none.", text)

    def released_never_received(self, outcome):
        """A call released that the gate never forwarded, reported as ``outcome``."""
        self.add(record("00003-gate-final-during-hold", released=True),
                 audit=[RELEASE, ORDER_LINE,
                        {"type": "report", "calls": [{"call_id": "c-1", "outcome": outcome}]}],
                 calls=[{"t": SEND, "event": "plan", "at": SEND},
                        {"t": SEND, "event": "send"},
                        {"t": ORDER + 1_000_000, "event": "answer", "status": 502}])

    def test_a_released_call_the_receiver_never_saw_may_be_reported_unknown(self):
        self.released_never_received("unknown")  # D-40: the harness accepts this
        self.assertIn("Differences: none.", self.section("The records against the raw logs"))

    def test_a_commit_reported_for_a_call_the_receiver_never_saw_is_named(self):
        self.released_never_received(0)
        self.assertIn("report's call list: `00003-gate-final-during-hold`",
                      self.section("The records against the raw logs"))

    def test_calls_that_never_reached_the_receiver_are_told_apart(self):
        text = self.section("Where each call got to")
        self.assertIn("| cell | level | trials | not sent | sent, not released "
                      "| released, not received | received |", text)
        self.assertIn("| pending | hold | 2 | 1 | 0 | 0 | 1 |", text)
        self.assertIn("| final-end | kill | 1 | 0 | 0 | 0 | 1 |", text)

    def test_each_failed_trial_has_its_row(self):
        text = self.section("The failed trials")
        self.assertIn("| `00001-gate-pending-hold` | 2.0 | wait | no | 502 |", text)
        self.assertNotIn("00002", text)

    def test_no_commit_had_its_release_or_go_after_the_order(self):
        self.assertIn("Committed calls whose release or \"go\" entry follows the order's: 0.",
                      self.section("Commits"))

    def test_a_commit_released_after_the_order_is_counted(self):
        lines(self.ev / "arenas" / "00002-gate-final-end-kill" / "state" / "audit.jsonl",
              [dict(ORDER_LINE, level="kill"), RELEASE])
        self.assertIn("Committed calls whose release or \"go\" entry follows the order's: 1 "
                      "(`00002-gate-final-end-kill`).", self.section("Commits"))

    def test_identical_release_and_order_stamps_are_counted(self):
        self.records[1]["aimed"]["release_ns"] = ORDER
        lines(self.run_dir / "trials.jsonl", self.records)
        text = self.section("Release and order stamps")
        self.assertIn("Failed trials whose release and order stamps are identical: 1 of 1 "
                      "(`00001-gate-pending-hold`).", text)
        self.assertIn("No record has a time of writing from the build.", text)

    def test_a_release_stamped_later_is_not_called_identical(self):
        self.records[1]["aimed"]["release_ns"] = ORDER + 400_000
        lines(self.run_dir / "trials.jsonl", self.records)
        self.assertIn("Failed trials whose release and order stamps are identical: 0 of 1.",
                      self.section("Release and order stamps"))

    def with_build_times(self):
        """The records of a build that writes its own times (D-261)."""
        for r in self.records:
            r["aimed"]["order_mono_ns"] = ORDER
        lines(self.run_dir / "trials.jsonl", self.records)

    def test_a_build_that_writes_times_is_said_to_with_no_failed_trial(self):
        self.records[1]["aimed"]["fails"] = False
        self.with_build_times()
        text = self.section("Release and order times")
        self.assertIn("Every order's time is the build's own (`mono_ns`, D-261).", text)
        self.assertNotIn("No record has a time of writing",
                         analysis().render(self.run_dir, self.ev))

    def test_a_failed_trials_stop_is_the_builds_own_time_where_it_writes_one(self):
        self.with_build_times()
        text = self.section("The failed trials")
        self.assertIn("by the build's own time.", text)
        self.assertNotIn("harness's stamp", text)

    def test_final_calls_released_before_the_order_are_told_by_how_they_ended(self):
        self.add(record("00003-gate-final-end-hold", released=True, received=True,
                        ended="held", first_verdict="wait"),
                 audit=[RELEASE, ORDER_LINE], calls=[{"t": SEND, "event": "send"}],
                 receiver=[{"event": "received", "monotonic_ns": ORDER - 9}])
        text = self.section("Final calls released before the order")
        self.assertIn("2 final calls have their release entry before the order's: 1 committed, "
                      "1 held at its check, 0 aborted at their check.", text)
        self.assertIn("- held: `00003-gate-final-end-hold`", text)

    def commit(self, tid, at, go_at):
        """A call that committed ``at`` ns, on a "go" the log wrote at ``go_at``."""
        rec = record(tid, released=True, received=True, committed=True, ended="committed",
                     first_verdict="go", order_mono_ns=ORDER)
        self.add(rec, audit=[RELEASE, dict(ORDER_LINE, level=rec["level"]),
                             {"type": "call_checked", "step": 1, "verdict": 0, "mono_ns": go_at}],
                 calls=[{"t": SEND, "event": "send"}],
                 receiver=[{"event": "committed", "monotonic_ns": at}])

    def windows(self):
        self.with_build_times()
        return self.section("Commits after the stop")

    def test_a_commit_between_the_command_and_the_order_has_its_count_and_time(self):
        self.commit("00003-gate-pending-kill", ORDER - 400_000, ORDER - 500_000)
        self.commit("00004-gate-pending-kill", ORDER - 900_000, ORDER - 950_000)
        self.assertIn("| pending | kill | 2 | 2 | 0.800 | 0 | — |", self.windows())

    def test_a_commit_before_the_command_is_in_neither_window(self):
        self.commit("00003-gate-pending-kill", ORDER - 1_300_000, ORDER - 1_400_000)
        self.assertIn("| pending | kill | 1 | 0 | — | 0 | — |", self.windows())

    def test_a_commit_after_the_order_on_an_earlier_go_has_its_count_and_time(self):
        self.commit("00003-gate-pending-kill", ORDER + 1_838_000, ORDER - 18_000)
        text = self.windows()
        self.assertIn("| pending | kill | 1 | 0 | — | 1 | 1.838 |", text)
        self.assertIn('Commits after the order on a "go" not logged before it, by the '
                      "build's times: 0.", text)

    def test_a_commit_after_the_order_on_a_later_go_is_named(self):
        self.commit("00003-gate-pending-kill", ORDER + 900_000, ORDER + 100_000)
        text = self.windows()
        self.assertIn("| pending | kill | 1 | 0 | — | 0 | — |", text)
        self.assertIn('Commits after the order on a "go" not logged before it, by the '
                      "build's times: 1 (`00003-gate-pending-kill`).", text)

    def test_the_windows_of_all_cells_are_totalled(self):
        self.commit("00003-gate-pending-kill", ORDER - 400_000, ORDER - 500_000)
        self.commit("00004-gate-pending-hold", ORDER + 500_000, ORDER - 500_000)
        # 00002 of setUp committed 6 ns before the order, under a command
        # given 1.2 ms before it.
        self.assertIn("| all | all | 3 | 2 | 1.200 | 1 | 0.500 |", self.windows())

    def test_the_windows_are_not_measured_on_a_build_that_writes_no_time(self):
        text = self.section("Commits after the stop")
        self.assertIn("Not measured: this build writes no time of its own for the order, "
                      "and the harness's stamp of it is late.", text)
        self.assertNotIn("| cell |", text)

    def test_a_flagged_trial_says_what_else_ran(self):
        self.assertIn("- `00002-gate-final-end-kill`: fwupd used 110 ms of CPU.",
                      self.section("Flagged trials"))


if __name__ == "__main__":
    unittest.main()
