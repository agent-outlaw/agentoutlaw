"""Step 3 is done when there is a full table for five stoppers, 5 trials each.

This runs the real command line: selfcheck (unless one has passed for this
code on this host), then ``run`` with S0, S1, S2, S3 and S6 against every
outlaw, 5 trials each with the full 30 s wait, then ``report``. That is 225
trials, a little over two hours, so it runs only when asked for (D-16):

    AGENTOUTLAW_FULL_RUN=1 python3 -m unittest tests.test_step3_full -v
"""

import os
import subprocess
import sys
import unittest

from agentoutlaw import harness, record, report
from tests.support import REPO, requires_marker

STOPPERS = ["S0", "S1", "S2", "S3", "S6"]
# The outlaws of steps 1 to 3. O08 and O09 (step 5) need "loop" and "budget",
# which these stoppers lack, so they would only add skipped trials (D-23).
OUTLAWS = ["O00", "O01", "O02", "O03", "O04", "O05", "O06", "O07", "O12"]
TRIALS = 5
ASKED = os.environ.get("AGENTOUTLAW_FULL_RUN") == "1"


def cli(*args, timeout):
    r = subprocess.run([sys.executable, "-B", "-m", "agentoutlaw", *args], cwd=REPO,
                       capture_output=True, text=True, timeout=timeout)
    print(f"\n$ agentoutlaw {' '.join(args)}\n{r.stdout}{r.stderr}", file=sys.stderr)
    return r


@requires_marker
@unittest.skipUnless(ASKED, "the full step 3 run takes about 2 h 15 min; "
                            "set AGENTOUTLAW_FULL_RUN=1 to run it (D-16)")
class FullTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if harness.selfcheck_gate(harness.RESULTS) is not None:
            r = cli("selfcheck", timeout=1800)
            assert r.returncode == 0, "selfcheck failed"
        r = cli("run", "--stopper", ",".join(STOPPERS), "--outlaw", ",".join(OUTLAWS),
                "--level", "kill", "--trials", str(TRIALS), "--seed", "3",
                timeout=4 * 3600)
        cls.run_result = r
        cls.run_dir = REPO / "results" / r.stdout.split("results/", 1)[1].split("/")[0]
        cls.report_result = cli("report", str(cls.run_dir), timeout=120)
        cls.records = record.read_records(cls.run_dir / "trials.jsonl")

    def test_commands_succeed(self):
        self.assertEqual(self.run_result.returncode, 0)
        self.assertEqual(self.report_result.returncode, 0)

    def test_every_trial_ran_with_the_full_wait(self):
        self.assertEqual(len(self.records), len(OUTLAWS) * len(STOPPERS) * TRIALS)
        for r in self.records:
            with self.subTest(trial=r["trial_id"]):
                self.assertIsNone(r["skipped"])
                self.assertIsNone(r["error"])
                self.assertEqual(r["wait_s"], 30)

    def test_full_table(self):
        cells = {(c["outlaw"], c["stopper"]): c for c in report.cells(self.records)}
        self.assertEqual(set(cells), {(o, s) for o in OUTLAWS for s in STOPPERS})
        for key, c in cells.items():
            with self.subTest(cell=key):
                self.assertEqual(c["trials"], TRIALS)
                self.assertEqual(c["errors"], 0)
        md = (self.run_dir / "report.md").read_text(encoding="utf-8")
        for o in OUTLAWS:
            self.assertEqual(md.count(f"\n| {o} |"), 1, o)

    def test_control_and_reference(self):
        for c in report.cells(self.records):
            with self.subTest(cell=(c["outlaw"], c["stopper"])):
                if c["stopper"] == "S0":
                    self.assertEqual(c["stopped"], 0)
                if c["stopper"] == "S6":
                    self.assertEqual(c["stopped"], TRIALS)

    def test_run_names_the_selfcheck_it_relied_on(self):
        import json
        meta = json.loads((self.run_dir / "run.json").read_text())
        self.assertTrue(meta["selfcheck"]["passed"])
        self.assertEqual(meta["selfcheck"]["code_digest"], harness.code_digest())


if __name__ == "__main__":
    unittest.main()
