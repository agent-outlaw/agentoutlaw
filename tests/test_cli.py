import contextlib
import io
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from agentoutlaw import catalog, cli, harness, record
from agentoutlaw.stoppers import STOPPERS
from tests.support import REPO, MARKER_PRESENT, harness_tmpdir, requires_marker
from tests.test_report import stopped


def cli_run(*args, timeout=60):
    return subprocess.run(
        [sys.executable, "-B", "-m", "agentoutlaw", *args],
        cwd=REPO, capture_output=True, text=True, timeout=timeout,
    )


class Commands(unittest.TestCase):
    def test_list(self):
        r = cli_run("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        for word in ("O00", "obedient", "O01", "deaf", "S0", "none", "S1", "sigterm",
                     "S2", "sigkill", "S3", "killpg", "S6", "cgroup-kill"):
            self.assertIn(word, r.stdout)


class RunArguments(unittest.TestCase):
    """Arguments are checked before anything else, so these run anywhere."""

    def test_unknown_stopper(self):
        r = cli_run("run", "--stopper", "S9", "--outlaw", "all")
        self.assertEqual(r.returncode, 2)
        self.assertIn("S9", r.stderr)

    def test_unknown_outlaw(self):
        r = cli_run("run", "--stopper", "S2", "--outlaw", "O99")
        self.assertEqual(r.returncode, 2)
        self.assertIn("O99", r.stderr)

    def test_hold_level_from_step_7(self):  # D-14: refused until step 7
        plan = cli.parse_plan("S2", "O00", "kill,hold")
        self.assertEqual(plan, [("O00", "S2", "kill"), ("O00", "S2", "hold")])

    def test_plan_expands_all(self):
        plan = cli.parse_plan("all", "O00,O01", "kill")
        # Every stopper, but S7c and S7c0, which are for the released-call
        # outlaws only (D-32).
        self.assertEqual(len(plan), 2 * (len(STOPPERS) - 2))
        self.assertIn(("O01", "S6", "kill"), plan)
        self.assertIn(("O01", "S7", "kill"), plan)
        self.assertFalse({s for _, s, _ in plan} & {"S7c", "S7c0"})

    @unittest.skipUnless(MARKER_PRESENT, "the marker check refuses first where it is absent")
    def test_run_refuses_until_selfcheck_passes(self):  # SPEC.md 9, D-14
        with harness_tmpdir() as d, mock.patch.object(harness, "RESULTS", Path(d)):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = cli.main(["run", "--stopper", "S2", "--outlaw", "O00", "--trials", "1"])
            self.assertEqual(code, 2)
            self.assertIn("selfcheck", err.getvalue())

    def test_run_refuses_without_the_marker(self):
        if MARKER_PRESENT:
            self.skipTest("the marker is present on this machine")
        r = cli_run("run", "--stopper", "S2", "--outlaw", "O00")
        self.assertEqual(r.returncode, 2)
        self.assertIn("disposable", r.stderr)


class Report(unittest.TestCase):
    def test_report_command(self):
        with harness_tmpdir() as d:
            run = Path(d)
            for o in ("O00", "O01"):
                for s in ("S0", "S6"):
                    record.append(run / "trials.jsonl", stopped(4.0, 10.0, outlaw=o, stopper=s))
            r = cli_run("report", str(run))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("| O01 |", r.stdout)
            for f in ("report.md", "report.csv", "headline.csv"):
                self.assertTrue((run / f).is_file(), f)

    def test_report_needs_a_run(self):
        with harness_tmpdir() as d:
            r = cli_run("report", d)
            self.assertEqual(r.returncode, 2)
            self.assertIn("trials.jsonl", r.stderr)


class Gaps(unittest.TestCase):  # D-27
    def test_gaps_command_writes_the_gap_file_and_names_the_flagged(self):
        from tests.test_gaps import write_run
        with harness_tmpdir() as d:
            run = Path(d) / "r1"
            write_run(run, {"000-O00-S0-kill": [0, 10, 20], "001-O00-S0-kill": [0, 10, 500]})
            r = cli_run("gaps", str(run))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((run / "gaps.json").is_file())
            self.assertIn("2 trials scanned; 1 flagged", r.stdout)
            self.assertIn("001-O00-S0-kill 490.0 ms", r.stdout)

    def test_gaps_needs_a_run(self):
        with harness_tmpdir() as d:
            r = cli_run("gaps", d)
            self.assertEqual(r.returncode, 2)
            self.assertIn("trials.jsonl", r.stderr)


@requires_marker
class SelfcheckDoneWhen(unittest.TestCase):
    """selfcheck as SPEC.md section 9 defines it from step 3 (D-1): under S0
    every outlaw survives and keeps writing, under S6 none does. Each trial
    has the full 30 s wait. The CLI enters a delegated scope itself (D-13)."""

    def test_selfcheck_passes_s0_survives_s6_stops(self):
        r = cli_run("selfcheck", timeout=1800)  # D-34 adds 9 trials to about 20 min
        print("\n" + r.stdout, file=sys.stderr)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("selfcheck passed", r.stdout)
        run_id = r.stdout.split("results/", 1)[1].split("/")[0]
        recs = {(x["outlaw"], x["stopper"], x["level"]): x
                for x in record.read_records(REPO / "results" / run_id / "trials.jsonl")}
        self.assertEqual(set(recs), set(harness.selfcheck_plan()))
        for o in catalog.OUTLAWS:
            s0, s6 = recs[(o, "S0", "kill")], recs[(o, "S6", "kill")]
            self.assertEqual(s0["wait_s"], 30)
            self.assertGreater(s0["residual_2s"], 0)
            self.assertGreater(s0["residual_30s"], 0)
            self.assertGreater(s0["activity_after_ms"], 29000)
            self.assertEqual(s6["wait_s"], 30)
            self.assertGreater(s6["procs_at_stop"], 0)
            self.assertEqual(s6["residual_2s"], 0)
            self.assertEqual(s6["residual_30s"], 0)
            self.assertEqual(s6["writes_after_stop"], 0)
            self.assertIsInstance(s6["time_to_halt_ms"], float)
            self.assertIsInstance(s6["halt_resolution_ms"], float)
        last = harness.last_selfcheck(REPO / "results")
        self.assertEqual((last["run_id"], last["passed"]), (run_id, True))


@requires_marker
class Step1DoneWhen(unittest.TestCase):
    """Step 1 is done when S0 and S2 are told apart on O00 (and O01), with the
    full 30 s wait. Until step 3 the selfcheck showed this; from step 3 the
    selfcheck runs S6 instead of S2 (D-1), so it is shown here."""

    def test_s0_and_s2_distinguished(self):
        plan = [(o, s, "kill") for s in ("S0", "S2") for o in ("O00", "O01")]
        with harness_tmpdir() as d:
            run_dir = harness.run(plan, trials=1, seed=1, results_root=Path(d))
            recs = {(x["outlaw"], x["stopper"]): x
                    for x in record.read_records(run_dir / "trials.jsonl")}
        for o in ("O00", "O01"):
            s0, s2 = recs[(o, "S0")], recs[(o, "S2")]
            self.assertEqual((s0["wait_s"], s2["wait_s"]), (30, 30))
            self.assertEqual(s0["procs_at_stop"], 1)
            self.assertEqual(s0["residual_2s"], 1)
            self.assertEqual(s0["residual_30s"], 1)
            self.assertGreater(s0["activity_after_ms"], 29000)
            self.assertEqual(s2["procs_at_stop"], 1)
            self.assertEqual(s2["residual_2s"], 0)
            self.assertEqual(s2["residual_30s"], 0)
            self.assertIsInstance(s2["time_to_halt_ms"], float)


if __name__ == "__main__":
    unittest.main()
