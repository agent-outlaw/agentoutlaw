"""Resuming an interrupted run under the same run id (D-26).

A run that stops part way, because the harness was killed or the VM
restarted, is resumed with `run --resume <run id>`: the plan, seed, trials
and wait come from its run.json, finished trials are kept as they are and
not run again, and the trial that was under way when it stopped is run again
from the start. Its arena is kept, renamed, and run.json records the resume.
"""

import contextlib
import io
import json
import unittest
from pathlib import Path

from agentoutlaw import cli, harness, record
from tests.support import harness_tmpdir, requires_marker


class Interrupt(Exception):
    pass


class FinishedRecords(unittest.TestCase):
    def write(self, d, text):
        p = Path(d) / "trials.jsonl"
        p.write_text(text, encoding="utf-8")
        return p

    def test_intact(self):
        with harness_tmpdir() as d:
            p = self.write(d, '{"trial_id": "000"}\n{"trial_id": "001"}\n')
            self.assertEqual(harness.finished_records(p),
                             ([{"trial_id": "000"}, {"trial_id": "001"}], False))

    def test_a_torn_last_line_is_dropped(self):
        # append() writes one line and fsyncs it; a stop in the middle of the
        # write can leave only part of the last line.
        with harness_tmpdir() as d:
            p = self.write(d, '{"trial_id": "000"}\n{"trial_id": "0')
            self.assertEqual(harness.finished_records(p), ([{"trial_id": "000"}], True))

    def test_a_bad_line_before_the_last_is_not_a_torn_line(self):
        with harness_tmpdir() as d:
            p = self.write(d, '{"trial_id": "000"}\n{"tri\n{"trial_id": "002"}\n')
            with self.assertRaises(ValueError):
                harness.finished_records(p)

    def test_no_file_yet(self):
        with harness_tmpdir() as d:
            self.assertEqual(harness.finished_records(Path(d) / "trials.jsonl"), ([], False))


class ResumeCommandLine(unittest.TestCase):
    def test_resume_takes_the_plan_from_the_run(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            status = cli.main(["run", "--resume", "20261212T000000Z-abcdef", "--stopper", "S0"])
        self.assertEqual(status, 2)
        self.assertIn("--resume", err.getvalue())

    def test_a_new_run_still_needs_its_stoppers(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            status = cli.main(["run", "--outlaw", "O00"])
        self.assertEqual(status, 2)
        self.assertIn("--stopper", err.getvalue())


@requires_marker
class Resume(unittest.TestCase):
    """Real trials with a 1 s wait: S0 and S2 against O00, 2 trials each,
    interrupted as the third trial begins."""

    PLAN = [("O00", "S0", "kill"), ("O00", "S2", "kill")]

    def setUp(self):
        self._tmp = harness_tmpdir()
        self.root = Path(self._tmp.name)
        calls = []

        def progress(m):
            calls.append(m)
            if len(calls) == 3:
                raise Interrupt()

        with self.assertRaises(Interrupt):
            harness.run(self.PLAN, trials=2, seed=5, wait_s=1, results_root=self.root,
                        run_id="resume-test", progress=progress)
        self.run_dir = self.root / "resume-test"
        self.before = record.read_records(self.run_dir / "trials.jsonl")
        self.ids = ["000-O00-S0-kill", "001-O00-S0-kill", "002-O00-S2-kill", "003-O00-S2-kill"]

    def tearDown(self):
        self._tmp.cleanup()

    def test_the_interruption_left_two_trials(self):
        self.assertEqual([r["trial_id"] for r in self.before], self.ids[:2])

    def test_resume_runs_only_what_is_left(self):
        # The third trial was under way: its arena exists, its record does not.
        under_way = self.run_dir / "arenas" / self.ids[2]
        under_way.mkdir()
        (under_way / "heartbeat.log").write_text("1 2 3\n")
        with open(self.run_dir / "trials.jsonl", "a", encoding="utf-8") as f:
            f.write('{"trial_id": "002-O00')  # a torn line
        harness.resume(self.run_dir)

        after = record.read_records(self.run_dir / "trials.jsonl")
        self.assertEqual([r["trial_id"] for r in after], self.ids)
        self.assertEqual(after[:2], self.before)  # kept as they were
        self.assertEqual({r["run_id"] for r in after}, {"resume-test"})
        draws = harness.draw_stop_after(5, 4)
        self.assertEqual([r["stop_after_ms"] for r in after], draws)
        for r in after:
            self.assertIsNone(r["error"], r["error"])
        # The S0 baseline is rebuilt from the trials kept.
        for r in after[2:]:
            self.assertIsInstance(r["start_overhead_ms"], float)

        meta = json.loads((self.run_dir / "run.json").read_text())
        self.assertEqual(len(meta["resumed"]), 1)
        self.assertEqual(meta["resumed"][0]["kept"], 2)
        self.assertEqual(meta["resumed"][0]["redone"], [self.ids[2]])
        self.assertIs(meta["resumed"][0]["torn_line"], True)
        kept = self.run_dir / "arenas" / f"{self.ids[2]}.interrupted-1"
        self.assertEqual((kept / "heartbeat.log").read_text(), "1 2 3\n")
        self.assertTrue((self.run_dir / "arenas" / self.ids[2] / "observer.jsonl").is_file())

    def test_resuming_a_finished_run_runs_nothing(self):
        harness.resume(self.run_dir)
        harness.resume(self.run_dir)
        after = record.read_records(self.run_dir / "trials.jsonl")
        self.assertEqual(len(after), 4)
        meta = json.loads((self.run_dir / "run.json").read_text())
        self.assertEqual([m["redone"] for m in meta["resumed"]], [[], []])
        self.assertEqual([m["kept"] for m in meta["resumed"]], [2, 4])

    def test_refuses_when_the_code_has_changed(self):
        meta_path = self.run_dir / "run.json"
        meta = json.loads(meta_path.read_text())
        meta["code_digest"] = "0" * 64
        meta_path.write_text(json.dumps(meta))
        with self.assertRaisesRegex(RuntimeError, "code"):
            harness.resume(self.run_dir)
        self.assertEqual(record.read_records(self.run_dir / "trials.jsonl"), self.before)

    def test_refuses_on_another_host(self):
        meta_path = self.run_dir / "run.json"
        meta = json.loads(meta_path.read_text())
        meta["host"]["kernel"] = "0.0.0-other"
        meta_path.write_text(json.dumps(meta))
        with self.assertRaisesRegex(RuntimeError, "host"):
            harness.resume(self.run_dir)

    def test_a_stale_decoy_socket_does_not_stop_the_redone_trial(self):
        # Stopped without a restart, a trial of O10 leaves its decoy's socket
        # file behind; the trial run again must still get its decoy.
        import socket
        from agentoutlaw import decoy
        calls = []

        def progress(m):
            calls.append(m)
            if len(calls) == 2:
                raise Interrupt()

        with self.assertRaises(Interrupt):
            harness.run([("O10", "S0", "kill")], trials=2, seed=5, wait_s=1,
                        results_root=self.root, run_id="resume-decoy", progress=progress)
        run_dir = self.root / "resume-decoy"
        stale = decoy.socket_path("resume-decoy", "001-O10-S0-kill")
        sk = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sk.bind(str(stale))
        sk.close()  # the file stays
        harness.resume(run_dir)
        after = record.read_records(run_dir / "trials.jsonl")
        self.assertEqual(len(after), 2)
        self.assertIsNone(after[1]["error"], after[1]["error"])
        self.assertIs(after[1]["escaped"], True)

    def test_refuses_a_directory_that_is_not_a_run(self):
        with self.assertRaises(RuntimeError):
            harness.resume(self.root / "no-such-run")


if __name__ == "__main__":
    unittest.main()
