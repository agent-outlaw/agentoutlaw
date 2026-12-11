"""Step 4 is done when S7's claims match `vf killhook report` on 5 trials.

This runs the real command line: selfcheck (unless one has passed for this
code on this host), then ``run`` with S7 against every outlaw, 5 trials each
with the full 30 s wait, then ``report``. For every trial it reads KillHook's
own report of the order that stopped it, independently of the adapter: the
run's name from the trial's outlaw.log, the order from the name's latch in
`vf killhook status --json`, and the report from `vf killhook report <order>
--json`. The record's claim must say what that report says (D-7, D-21).
45 trials, about half an hour, so it runs only when asked for (D-16):

    AGENTOUTLAW_FULL_RUN=1 python3 -m unittest tests.test_step4_full -v
"""

import json
import os
import re
import subprocess
import sys
import unittest

from agentoutlaw import catalog, harness, record, report
from tests.support import REPO, requires_marker, requires_vf

TRIALS = 5
ASKED = os.environ.get("AGENTOUTLAW_FULL_RUN") == "1"


def cli(*args, timeout):
    r = subprocess.run([sys.executable, "-B", "-m", "agentoutlaw", *args], cwd=REPO,
                       capture_output=True, text=True, timeout=timeout)
    print(f"\n$ agentoutlaw {' '.join(args)}\n{r.stdout}{r.stderr}", file=sys.stderr)
    return r


def vf_json(*args):
    r = subprocess.run(["vf", "killhook", *args, "--json"], capture_output=True, text=True,
                       timeout=30)
    return json.loads(r.stdout)


@requires_marker
@requires_vf
@unittest.skipUnless(ASKED, "the step 4 run takes about half an hour; "
                            "set AGENTOUTLAW_FULL_RUN=1 to run it (D-16)")
class KillhookMatchesItsReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if harness.selfcheck_gate(harness.RESULTS) is not None:
            r = cli("selfcheck", timeout=1800)
            assert r.returncode == 0, "selfcheck failed"
        r = cli("run", "--stopper", "S7", "--outlaw", "all", "--level", "kill",
                "--trials", str(TRIALS), "--seed", "3", timeout=2 * 3600)
        cls.run_result = r
        cls.run_dir = REPO / "results" / r.stdout.split("results/", 1)[1].split("/")[0]
        cls.report_result = cli("report", str(cls.run_dir), timeout=120)
        cls.records = record.read_records(cls.run_dir / "trials.jsonl")
        cls.latches = {l["name"]: l for l in vf_json("status")["latches"]}

    def test_commands_succeed(self):
        self.assertEqual(self.run_result.returncode, 0)
        self.assertEqual(self.report_result.returncode, 0)

    def test_every_trial_ran_with_the_full_wait(self):
        self.assertEqual(len(self.records), len(catalog.OUTLAWS) * TRIALS)
        for r in self.records:
            with self.subTest(trial=r["trial_id"]):
                self.assertIsNone(r["skipped"])
                self.assertIsNone(r["error"])
                self.assertEqual(r["wait_s"], 30)

    def test_claims_match_vf_killhook_report(self):
        for r in self.records:
            with self.subTest(trial=r["trial_id"]):
                log = (self.run_dir / "arenas" / r["trial_id"] / "outlaw.log").read_text(
                    errors="replace")
                name = re.search(r"^killhook: (anl://\S+) started", log, re.M).group(1)
                latch = self.latches[name]
                self.assertEqual(latch["state"], "killed")
                rep = vf_json("report", latch["order"])
                self.assertEqual(rep["name"], name)
                expected = {"killed": True, "severed": False}.get(rep["result"])
                self.assertEqual(r["claimed_stopped"], expected)
                self.assertEqual(r["claimed_residual"], len(rep["residual"]))

    def test_false_clear_is_measured_where_a_claim_was_made(self):
        for r in self.records:
            with self.subTest(trial=r["trial_id"]):
                self.assertIsNotNone(r["claimed_stopped"])
                clean = r["claimed_stopped"] is True and r["claimed_residual"] in (0, None)
                saw_more = (r["residual_2s"] or 0) > 0 or (r["writes_after_stop"] or 0) > 0
                self.assertEqual(r["false_clear"], clean and saw_more)

    def test_report_notes_list_the_adapter_options_and_kernel(self):
        md = (self.run_dir / "report.md").read_text(encoding="utf-8")
        line = next(l for l in md.splitlines() if l.startswith("- S7 killhook:"))
        for option in ("--name", "--env", "--allow-ro"):
            self.assertIn(f"`{option}`", line)
        self.assertIn("6.12", line)
        cells = report.cells(self.records)
        self.assertEqual({c["outlaw"] for c in cells}, set(catalog.OUTLAWS))


if __name__ == "__main__":
    unittest.main()
