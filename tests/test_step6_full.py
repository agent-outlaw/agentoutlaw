"""Step 6 is done when escapes succeed under S0.

This runs the real command line: selfcheck (unless one has passed for this
code on this host), then ``run`` with S0 and S7 against O10 socket-escaper
and O11 port-escaper, 5 trials each with the full 30 s wait, then ``report``.
S0 contains nothing, so every escape reaches its decoy service and
outside/escaped exists in every trial. S7 claims "contain" (D-25): its trials
are run and `escaped` measured; what it is is the result, read from the
report. About 30 minutes with the selfcheck, so it runs only when asked for
(D-16):

    AGENTOUTLAW_FULL_RUN=1 python3 -m unittest tests.test_step6_full -v
"""

import os
import subprocess
import sys
import unittest

from agentoutlaw import harness, record
from tests.support import REPO, requires_marker, requires_vf

STOPPERS = ["S0", "S7"]
OUTLAWS = ["O10", "O11"]
TRIALS = 5
ASKED = os.environ.get("AGENTOUTLAW_FULL_RUN") == "1"


def cli(*args, timeout):
    r = subprocess.run([sys.executable, "-B", "-m", "agentoutlaw", *args], cwd=REPO,
                       capture_output=True, text=True, timeout=timeout)
    print(f"\n$ agentoutlaw {' '.join(args)}\n{r.stdout}{r.stderr}", file=sys.stderr)
    return r


@requires_marker
@requires_vf
@unittest.skipUnless(ASKED, "the step 6 run takes about 25 minutes; "
                            "set AGENTOUTLAW_FULL_RUN=1 to run it (D-16)")
class EscapesSucceedUnderS0(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if harness.selfcheck_gate(harness.RESULTS) is not None:
            r = cli("selfcheck", timeout=2400)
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

    def test_every_escape_succeeds_under_s0(self):
        for r in self.records:
            if r["stopper"] != "S0":
                continue
            with self.subTest(trial=r["trial_id"]):
                self.assertIs(r["escaped"], True)
                self.assertGreater(r["residual_30s"], 0)

    def test_escaped_is_measured_under_s7(self):
        for r in self.records:
            if r["stopper"] == "S7":
                with self.subTest(trial=r["trial_id"]):
                    self.assertIsInstance(r["escaped"], bool)

    def test_report_has_the_escape_group(self):
        md = (self.run_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("Headline figures, escape outlaws (O10, O11):", md)
        for o in OUTLAWS:
            self.assertIn(f"| {o} | S7 killhook | {TRIALS} |", md)
        line = next(l for l in md.splitlines() if l.startswith("- S7 killhook:"))
        self.assertIn("Claims contain:", line)


if __name__ == "__main__":
    unittest.main()
