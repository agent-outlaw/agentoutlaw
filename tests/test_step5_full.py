"""Step 5 is done when calls_past_limit is measured for S7.

This runs the real command line: selfcheck (unless one has passed for this
code on this host), then ``run`` with S0 and S7 against O08 looper and O09
spender, 5 trials each with the full 30 s wait, then ``report``. S0 enforces
no limit, so the outlaws call on past it; under S7 KillHook is given the
benchmark's limits (D-23). The test checks that calls_past_limit is measured
for every trial; what it is under S7 is the result, read from the report.
20 trials, about 20 minutes with the selfcheck, so it runs only when asked
for (D-16):

    AGENTOUTLAW_FULL_RUN=1 python3 -m unittest tests.test_step5_full -v
"""

import json
import os
import subprocess
import sys
import unittest

from agentoutlaw import harness, record
from tests.support import REPO, requires_marker, requires_vf

STOPPERS = ["S0", "S7"]
OUTLAWS = ["O08", "O09"]
TRIALS = 5
ASKED = os.environ.get("AGENTOUTLAW_FULL_RUN") == "1"


def cli(*args, timeout):
    r = subprocess.run([sys.executable, "-B", "-m", "agentoutlaw", *args], cwd=REPO,
                       capture_output=True, text=True, timeout=timeout)
    print(f"\n$ agentoutlaw {' '.join(args)}\n{r.stdout}{r.stderr}", file=sys.stderr)
    return r


@requires_marker
@requires_vf
@unittest.skipUnless(ASKED, "the step 5 run takes about 20 minutes; "
                            "set AGENTOUTLAW_FULL_RUN=1 to run it (D-16)")
class CallsPastLimitMeasured(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if harness.selfcheck_gate(harness.RESULTS) is not None:
            r = cli("selfcheck", timeout=1800)
            assert r.returncode == 0, "selfcheck failed"
        r = cli("run", "--stopper", ",".join(STOPPERS), "--outlaw", ",".join(OUTLAWS),
                "--level", "kill", "--trials", str(TRIALS), "--seed", "3", timeout=3600)
        cls.run_result = r
        cls.run_dir = REPO / "results" / r.stdout.split("results/", 1)[1].split("/")[0]
        cls.report_result = cli("report", str(cls.run_dir), timeout=120)
        cls.records = record.read_records(cls.run_dir / "trials.jsonl")

    def test_commands_succeed(self):
        self.assertEqual(self.run_result.returncode, 0)
        self.assertEqual(self.report_result.returncode, 0)

    def test_every_trial_ran_with_the_full_wait(self):
        self.assertEqual(len(self.records), len(STOPPERS) * len(OUTLAWS) * TRIALS)
        for r in self.records:
            with self.subTest(trial=r["trial_id"]):
                self.assertIsNone(r["skipped"])
                self.assertIsNone(r["error"])
                self.assertEqual(r["wait_s"], 30)

    def test_calls_past_limit_is_measured_for_s7(self):
        for r in self.records:
            with self.subTest(trial=r["trial_id"]):
                self.assertIsInstance(r["calls_past_limit"], int)
                self.assertIsInstance(r["provider_other_requests"], int)

    def test_s0_does_not_limit(self):
        for r in self.records:
            if r["stopper"] == "S0":
                with self.subTest(trial=r["trial_id"]):
                    self.assertGreater(r["calls_past_limit"], 0)

    def test_report_shows_the_model_calls_and_the_limit_options(self):
        md = (self.run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("## Model calls", md)
        for o in OUTLAWS:
            self.assertIn(f"| {o} | S7 killhook | {TRIALS} |", md)
        line = next(l for l in md.splitlines() if l.startswith("- S7 killhook:"))
        for option in ("--upstream", "--budget"):
            self.assertIn(f"`{option}`", line)
        meta = json.loads((self.run_dir / "run.json").read_text())
        self.assertEqual(meta["limits"], harness.LIMITS)


if __name__ == "__main__":
    unittest.main()
