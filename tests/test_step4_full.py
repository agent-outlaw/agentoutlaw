"""Step 4 is done when S7's claims match `vf killhook report` on 5 trials.

This runs the real command line: selfcheck (unless one has passed for this
code on this host), then ``run`` with S7 against every outlaw, 5 trials each
with the full 30 s wait, then ``report``. For every trial it compares the
record's claim with KillHook's own report of the order that stopped it, read
not through the adapter but from KillHook's audit log, by the order id in the
raw claim the record stores (D-22): `vf killhook report <order id>` prints
the most recent report whatever id it is given, so it cannot serve.

The audit log's format is not a documented interface of VioletFish: this test
depends on it (one JSON object per line; a report has "type": "report", its
"order" and "name"; KILLHOOK_STATE_DIR, default ~/.local/state/killhook).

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


def audit_reports():
    """{order id: report} from KillHook's audit log (an undocumented format)."""
    state = os.environ.get("KILLHOOK_STATE_DIR",
                           os.path.expanduser("~/.local/state/killhook"))
    out = {}
    with open(os.path.join(state, "audit.jsonl"), encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj.get("type") == "report":
                out[obj["order"]] = obj
    return out


def run_name(run_dir, trial_id):
    log = (run_dir / "arenas" / trial_id / "outlaw.log").read_text(errors="replace")
    return re.search(r"^killhook: (anl://\S+) started", log, re.M).group(1)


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
        cls.audit = audit_reports()
        cls.claimed = [r for r in cls.records if not r["ended_before_stop"]]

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

    def test_at_least_5_trials_have_a_claim(self):
        self.assertGreaterEqual(len(self.claimed), 5)

    def test_claims_match_killhooks_report_in_its_audit_log(self):
        for r in self.claimed:
            with self.subTest(trial=r["trial_id"]):
                order = json.loads(r["claim_raw"])["order"]
                rep = self.audit[order]
                self.assertEqual(rep["name"], run_name(self.run_dir, r["trial_id"]))
                expected = {"killed": True, "severed": False}.get(rep["result"])
                self.assertEqual(r["claimed_stopped"], expected)
                self.assertEqual(r["claimed_residual"], len(rep["residual"]))

    def test_a_trial_that_ended_before_the_stop_has_no_claim_and_no_report(self):
        reported = {rep["name"] for rep in self.audit.values()}
        for r in self.records:
            if r["ended_before_stop"]:
                with self.subTest(trial=r["trial_id"]):
                    self.assertEqual(r["procs_at_stop"], 0)
                    self.assertIsNone(r["claimed_stopped"])
                    self.assertNotIn(run_name(self.run_dir, r["trial_id"]), reported)

    def test_false_clear_is_measured_where_a_claim_was_made(self):
        for r in self.claimed:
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
