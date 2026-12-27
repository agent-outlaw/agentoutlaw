"""`agentoutlaw aimed` and the report of an aimed run (D-41)."""

import contextlib
import io
import json
import tarfile
import unittest
from pathlib import Path
from unittest import mock

from agentoutlaw import cli, record
from agentoutlaw.aimed import runner
from tests.support import MARKER_PRESENT, harness_tmpdir
from tests.test_aimed_report import meta, rec


def call(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(list(argv))
        except SystemExit as e:  # argparse
            code = e.code
    return code, out.getvalue(), err.getvalue()


class Arguments(unittest.TestCase):
    def test_a_run_is_a_pilot_or_takes_its_delays_from_one(self):
        for argv in (("aimed", "gate", "--receiver", "x"),
                     ("aimed", "gate", "--receiver", "x", "--pilot", "--calibration", "r")):
            code, _, err = call(*argv)
            self.assertEqual(code, 2, argv)
            self.assertIn("--pilot", err)

    def test_the_dense_run_takes_the_same_arguments(self):
        code, _, err = call("aimed", "dense", "--receiver", "x")
        self.assertEqual(code, 2)
        self.assertIn("--pilot", err)

    def test_run_d_takes_the_same_arguments(self):
        code, _, err = call("aimed", "ending", "--receiver", "x")
        self.assertEqual(code, 2)
        self.assertIn("--pilot", err)

    def test_a_run_needs_a_receiving_system_that_checks(self):
        code, _, err = call("aimed", "sweep", "--pilot")
        self.assertEqual(code, 2)
        self.assertIn("--receiver", err)

    @unittest.skipIf(MARKER_PRESENT, "checks the refusal where there is no marker")
    def test_a_run_and_a_resume_refuse_without_the_marker(self):
        with mock.patch.object(runner, "run") as run:
            for argv in (("aimed", "sweep", "--receiver", "x", "--pilot"),
                         ("aimed", "resume", "20261201T000000Z-aaaaaa")):
                code, _, err = call(*argv)
                self.assertEqual(code, 2, argv)
                self.assertIn("disposable", err)
        run.assert_not_called()


class Outputs(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.dir = Path(self._tmp.name)
        (self.dir / "arenas" / "00000-a").mkdir(parents=True)
        (self.dir / "arenas" / "00000-a" / "calls.log").write_text("{}\n")
        (self.dir / "run.json").write_text(json.dumps(meta()))
        record.append(self.dir / "trials.jsonl", rec(0))

    def tearDown(self):
        self._tmp.cleanup()

    def test_report_knows_an_aimed_run_from_a_table_run(self):
        code, out, err = call("report", str(self.dir))
        self.assertEqual(code, 0, err)
        self.assertTrue((self.dir / "report.md").read_text(encoding="utf-8")
                        .startswith("# Run A"))
        self.assertIn("# Run A", out)

    def test_the_aimed_report_command_is_the_same_report(self):
        code, out, err = call("aimed", "report", str(self.dir))
        self.assertEqual(code, 0, err)
        self.assertIn("# Run A", out)

    def test_archive_writes_the_evidence_and_says_its_hash(self):
        code, out, err = call("aimed", "archive", str(self.dir))
        self.assertEqual(code, 0, err)
        with tarfile.open(self.dir / "evidence.tar.gz") as t:
            self.assertIn("arenas/00000-a/calls.log", t.getnames())
        self.assertIn((self.dir / "evidence.sha256").read_text().split()[0], out)

    def test_a_folder_that_is_no_aimed_run_is_refused(self):
        (self.dir / "run.json").write_text("{}")
        for what in ("report", "archive"):
            code, _, err = call("aimed", what, str(self.dir))
            self.assertEqual(code, 2, what)


if __name__ == "__main__":
    unittest.main()
