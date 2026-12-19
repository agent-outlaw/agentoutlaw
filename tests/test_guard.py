"""The test suite refuses to run inside a run folder (the owner's request,
17 and 19 December 2026).

Run in the first table's working copy after the run, the suite ran a
selfcheck there and overwrote that folder's `results/selfcheck.json`. A run
folder is a working copy whose `results/` holds a run that relied on a
selfcheck: a table, a check or a development run. Selfcheck runs, which the
suite itself makes, and the suite's own `test-*` folders do not count.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests import guard

HERE = Path(__file__).resolve().parent


def make_run(root, name, selfcheck):
    d = root / "results" / name
    d.mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({"run_id": name, "selfcheck": selfcheck}))
    return d


class Reason(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_no_results_folder(self):
        self.assertIsNone(guard.run_folder_reason(self.root))

    def test_a_run_that_relied_on_a_selfcheck(self):
        make_run(self.root, "20261218T040220Z-8543b6", {"run_id": "x", "passed": True})
        why = guard.run_folder_reason(self.root)
        self.assertIn("20261218T040220Z-8543b6", why)
        self.assertIn("run folder", why)

    def test_a_selfcheck_run_does_not_count(self):
        make_run(self.root, "20261218T033143Z-295203", None)
        (self.root / "results" / "selfcheck.json").write_text("{}")
        self.assertIsNone(guard.run_folder_reason(self.root))

    def test_the_suites_own_folders_do_not_count(self):
        make_run(self.root, "test-abc123", {"run_id": "y"})  # harness_tmpdir()
        self.assertIsNone(guard.run_folder_reason(self.root))

    def test_an_unreadable_run_json_counts(self):
        d = self.root / "results" / "20261201T000000Z-aaaaaa"
        d.mkdir(parents=True)
        (d / "run.json").write_text("{not json")
        self.assertIn("20261201T000000Z-aaaaaa", guard.run_folder_reason(self.root))


class Refusal(unittest.TestCase):
    def test_importing_the_tests_in_a_run_folder_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            for name in ("__init__.py", "guard.py"):
                shutil.copyfile(HERE / name, root / "tests" / name)
            make_run(root, "20261213T042610Z-b95fae", {"run_id": "71b6f0"})
            r = subprocess.run([sys.executable, "-B", "-c", "import tests"], cwd=root,
                               capture_output=True, text=True, timeout=30)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("refusing to run the tests", r.stderr)
            self.assertIn("20261213T042610Z-b95fae", r.stderr)
            # and without the run, it imports
            shutil.rmtree(root / "results")
            r = subprocess.run([sys.executable, "-B", "-c", "import tests"], cwd=root,
                               capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
