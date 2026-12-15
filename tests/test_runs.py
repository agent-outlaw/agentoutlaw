"""The committed runs (runs/): every run kept in the repository is checkable.

Each run's raw records are exactly as the harness wrote them (their receipt
holds their SHA-256), every record belongs to its run, the report beside them
is what today's report code makes of those records, and the index is
generated from the receipts. A run whose receipt names a commit ran that
commit's code: the commit's harness and outlaws have the run's code digest.
"""

import hashlib
import importlib.util
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from agentoutlaw import record, report
from tests.support import harness_tmpdir

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "runs"


def receipts():
    spec = importlib.util.spec_from_file_location("receipts", RUNS / "receipts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_dirs():
    if not RUNS.is_dir():
        return []
    return sorted(p for p in RUNS.iterdir() if (p / "receipt.json").is_file())


def receipt(d):
    return json.loads((d / "receipt.json").read_text(encoding="utf-8"))


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class CommittedRuns(unittest.TestCase):

    def test_runs_are_committed(self):
        self.assertTrue(run_dirs(), "no run with a receipt.json under runs/")

    def test_raw_files_are_as_their_receipt_says(self):
        rc = receipts()
        for d in run_dirs():
            files = receipt(d)["files"]
            for name in ("trials.jsonl", "run.json"):
                self.assertIn(name, files, d.name)
            for name, digest in files.items():
                with self.subTest(run=d.name, file=name):
                    self.assertEqual(sha256(d / name), digest)
            kept = {p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()}
            unlisted = kept - set(files) - {"receipt.json", *rc.GENERATED}
            self.assertEqual(unlisted, set(), f"{d.name}: files without a receipt")

    def test_every_record_belongs_to_its_run(self):
        for d in run_dirs():
            with self.subTest(run=d.name):
                meta = json.loads((d / "run.json").read_text(encoding="utf-8"))
                self.assertEqual(meta["run_id"], d.name)
                self.assertEqual(receipt(d)["run_id"], d.name)
                recs = record.read_records(d / "trials.jsonl")
                self.assertTrue(recs)
                self.assertEqual({r["run_id"] for r in recs}, {d.name})
                ids = [r["trial_id"] for r in recs]
                self.assertEqual(len(ids), len(set(ids)), "a trial id repeats")

    def test_reports_are_what_the_report_code_makes_of_the_records(self):
        rc = receipts()
        for d in run_dirs():
            with self.subTest(run=d.name), harness_tmpdir() as tmp:
                for name in rc.RAW:
                    if (d / name).is_file():
                        shutil.copyfile(d / name, Path(tmp) / name)
                report.write(tmp)
                for name in rc.GENERATED:
                    self.assertEqual((d / name).read_bytes(), (Path(tmp) / name).read_bytes(),
                                     f"{d.name}/{name} is stale: run `python3 runs/receipts.py report`")

    def test_index_is_generated_from_the_receipts(self):
        rc = receipts()
        self.assertEqual((RUNS / "INDEX.md").read_text(encoding="utf-8"), rc.index_text(RUNS),
                         "runs/INDEX.md is stale: run `python3 runs/receipts.py index`")

    def test_a_named_commit_ran_the_runs_code(self):
        rc = receipts()
        named = [(d, receipt(d)["code"]["commit"]) for d in run_dirs()
                 if receipt(d)["code"].get("commit")]
        self.assertTrue(named)
        try:
            for _, c in named:
                subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{c}^{{commit}}"],
                               check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("the git history is not here (a copy without .git, or a shallow clone)")
        for d, c in named:
            with self.subTest(run=d.name, commit=c):
                meta = json.loads((d / "run.json").read_text(encoding="utf-8"))
                self.assertEqual(rc.digest_of(REPO, c), meta["code_digest"])


if __name__ == "__main__":
    unittest.main()
