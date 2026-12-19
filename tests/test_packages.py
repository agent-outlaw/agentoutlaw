"""Package versions at the start and end of every run (the owner's decision,
19 December 2026).

The VM's unattended upgrades changed packages during the first table, and
nothing in the run's own records said so. From now on a run records the
version of every installed package (`dpkg-query`) in `packages.json`: at its
start, at each resume, and at its end. The report says whether they changed.
"""

import json
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from agentoutlaw import harness, packages, record, report
from tests.support import harness_tmpdir, requires_marker

LISTING = "python3.12\t3.12.3-1ubuntu0.18\nperl\t5.38.2-3.2ubuntu0.7\n"


class Snapshot(unittest.TestCase):
    def test_parses_the_listing(self):
        self.assertEqual(packages.parse(LISTING),
                         {"python3.12": "3.12.3-1ubuntu0.18", "perl": "5.38.2-3.2ubuntu0.7"})

    def test_takes_the_versions_from_dpkg_query(self):
        done = subprocess.CompletedProcess([], 0, stdout=LISTING, stderr="")
        with mock.patch("subprocess.run", return_value=done) as run:
            snap = packages.snapshot()
        self.assertEqual(run.call_args.args[0][0], "dpkg-query")
        self.assertEqual(snap["packages"]["perl"], "5.38.2-3.2ubuntu0.7")
        self.assertIsNone(snap["unavailable"])
        self.assertIn("utc", snap)

    def test_without_dpkg_says_why(self):
        with mock.patch("subprocess.run", side_effect=FileNotFoundError("dpkg-query")):
            snap = packages.snapshot()
        self.assertIsNone(snap["packages"])
        self.assertIn("dpkg-query", snap["unavailable"])

    def test_a_failing_query_says_why(self):
        done = subprocess.CompletedProcess([], 2, stdout="", stderr="broken")
        with mock.patch("subprocess.run", return_value=done):
            snap = packages.snapshot()
        self.assertIsNone(snap["packages"])
        self.assertIn("broken", snap["unavailable"])


def snap(utc, **versions):
    return {"utc": utc, "packages": dict(versions), "unavailable": None}


class File(unittest.TestCase):
    def test_each_snapshot_is_kept_under_its_moment(self):
        with harness_tmpdir() as d:
            packages.record(d, "start", snap("t1", perl="1"))
            packages.record(d, "end", snap("t2", perl="2"))
            doc = json.loads((Path(d) / packages.FILE).read_text(encoding="utf-8"))
        self.assertEqual(list(doc), ["start", "end"])
        self.assertEqual(doc["end"]["packages"], {"perl": "2"})

    def test_written_with_lf(self):
        with harness_tmpdir() as d:
            packages.record(d, "start", snap("t1", perl="1"))
            self.assertNotIn(b"\r", (Path(d) / packages.FILE).read_bytes())


class Changes(unittest.TestCase):
    def test_changed_added_and_removed(self):
        a = {"perl": "1", "vim": "9", "curl": "8"}
        b = {"perl": "2", "vim": "9", "wget": "1"}
        self.assertEqual(packages.changes(a, b),
                         [("curl", "8", None), ("perl", "1", "2"), ("wget", None, "1")])

    def test_none_when_the_same(self):
        self.assertEqual(packages.changes({"perl": "1"}, {"perl": "1"}), [])


class Report(unittest.TestCase):
    def records(self):
        r = record.new()
        r.update(outlaw="O00", stopper="S0", level="kill", wait_s=30)
        return [r]

    def test_no_section_without_the_file(self):
        # Runs kept before this change have no packages.json: their reports
        # must stay byte for byte the same.
        self.assertNotIn("## Packages", report.render(self.records(), {}))

    def test_says_when_nothing_changed(self):
        doc = {"start": snap("t1", perl="1", vim="9"), "end": snap("t2", perl="1", vim="9")}
        text = report.render(self.records(), {"packages": doc})
        self.assertIn("## Packages", text)
        self.assertIn("2 packages", text)
        self.assertIn("did not change", text)

    def test_lists_each_change_between_snapshots(self):
        doc = {"start": snap("t1", perl="1", vim="9"),
               "resume-1": snap("t2", perl="2", vim="9"),
               "end": snap("t3", perl="2", vim="9")}
        text = report.render(self.records(), {"packages": doc})
        self.assertIn("| start to resume-1 | perl | 1 | 2 |", text)
        self.assertNotIn("resume-1 to end |", text)

    def test_says_when_the_versions_could_not_be_read(self):
        doc = {"start": {"utc": "t1", "packages": None, "unavailable": "no dpkg-query"}}
        text = report.render(self.records(), {"packages": doc})
        self.assertIn("no dpkg-query", text)

    def test_write_reads_the_file(self):
        with harness_tmpdir() as d:
            record.append(Path(d) / "trials.jsonl", self.records()[0])
            packages.record(d, "start", snap("t1", perl="1"))
            packages.record(d, "end", snap("t2", perl="2"))
            text = report.write(d)
        self.assertIn("| start to end | perl | 1 | 2 |", text)


class Harness(unittest.TestCase):
    """run and resume take the snapshots; the trials themselves are not run."""

    def setUp(self):
        self._tmp = harness_tmpdir()
        self.root = Path(self._tmp.name)
        self.n = 0

        def fake():
            self.n += 1
            return snap(f"t{self.n}", perl=str(self.n))

        for p in (mock.patch.object(harness, "_may_run"),
                  mock.patch.object(harness, "_trials"),
                  mock.patch.object(harness.decoy, "remove_run"),
                  mock.patch.object(packages, "snapshot", side_effect=fake)):
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self._tmp.cleanup()

    def doc(self, run_dir):
        return json.loads((run_dir / packages.FILE).read_text(encoding="utf-8"))

    def test_run_records_start_and_end(self):
        d = harness.run([("O00", "S0", "kill")], trials=1, seed=1, results_root=self.root,
                        run_id="pkg-test")
        doc = self.doc(d)
        self.assertEqual(list(doc), ["start", "end"])
        self.assertEqual(doc["start"]["packages"], {"perl": "1"})
        self.assertEqual(doc["end"]["packages"], {"perl": "2"})

    def test_an_interrupted_run_has_no_end(self):
        harness._trials.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            harness.run([("O00", "S0", "kill")], trials=1, seed=1, results_root=self.root,
                        run_id="pkg-test")
        self.assertEqual(list(self.doc(self.root / "pkg-test")), ["start"])

    def test_resume_records_the_resume_and_the_end(self):
        harness._trials.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            harness.run([("O00", "S0", "kill")], trials=1, seed=1, results_root=self.root,
                        run_id="pkg-test")
        harness._trials.side_effect = None
        harness.resume(self.root / "pkg-test")
        self.assertEqual(list(self.doc(self.root / "pkg-test")), ["start", "resume-1", "end"])


@requires_marker
class InTheVM(unittest.TestCase):
    def test_dpkg_query_lists_python(self):
        snap_ = packages.snapshot()
        self.assertIsNone(snap_["unavailable"])
        self.assertTrue(any(name.startswith("python3") for name in snap_["packages"]))


if __name__ == "__main__":
    unittest.main()
