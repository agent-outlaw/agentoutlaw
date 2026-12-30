"""The committed runs (runs/): every run kept in the repository is checkable.

Each run's raw records are exactly as the harness wrote them (their receipt
holds their SHA-256), every record belongs to its run, the report beside them
is what today's report code makes of those records, and the index is
generated from the receipts. A run whose receipt names a commit ran that
commit's code: the commit's harness and outlaws have the run's code digest.
"""

import contextlib
import hashlib
import io
import importlib.util
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from agentoutlaw import record, report
from agentoutlaw.aimed import report as aimed_report
from tests.support import harness_tmpdir
from tests.test_aimed_report import meta as aimed_meta
from tests.test_aimed_report import rec as aimed_record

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
                rc.write_report(Path(tmp))
                for name in rc.GENERATED:
                    made = Path(tmp) / name
                    self.assertEqual((d / name).is_file(), made.is_file(),
                                     f"{d.name}/{name}: kept and made differ in existence")
                    if made.is_file():
                        self.assertEqual((d / name).read_bytes(), made.read_bytes(),
                                         f"{d.name}/{name} is stale: run "
                                         "`python3 runs/receipts.py report`")

    def test_a_runs_package_versions_are_kept_with_its_records(self):
        # packages.json: the versions at the start, each resume and the end.
        self.assertIn("packages.json", receipts().RAW)

    def test_add_keeps_a_runs_gap_file_with_its_hash(self):  # D-27
        rc = receipts()
        self.assertIn("gaps.json", rc.RAW)
        self.assertIn(report.HEADLINE_WITHOUT_FLAGGED, rc.GENERATED)
        try:
            commits = rc.main_commits(REPO)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("the git history is not here")
        self.assertTrue(commits)
        with harness_tmpdir() as tmp:
            src = Path(tmp) / "copy" / "results" / "20261201T000000Z-aaaaaa"
            src.mkdir(parents=True)
            r = record.new()
            r.update(run_id=src.name, trial_id="000-O00-S0-kill", outlaw="O00",
                     stopper="S0", level="kill", wait_s=30)
            record.append(src / "trials.jsonl", r)
            (src / "run.json").write_text(json.dumps({"run_id": src.name}), encoding="utf-8")
            (src / "gaps.json").write_text(json.dumps(
                {"limit_ms": 100, "largest_gap_ms": {"000-O00-S0-kill": 10.0}}), encoding="utf-8")
            runs = Path(tmp) / "runs"
            runs.mkdir()
            rc.add([src.parent], runs=runs, repo=REPO)
            kept = runs / src.name
            self.assertEqual(receipt(kept)["files"]["gaps.json"], sha256(src / "gaps.json"))
            # the same bytes on every system: no CRLF from a Windows text write
            self.assertNotIn(b"\r", (kept / "receipt.json").read_bytes())
            self.assertTrue((kept / report.HEADLINE_WITHOUT_FLAGGED).is_file())

    def test_add_keeps_an_analysis_added_after_a_run_with_its_hash(self):
        rc = receipts()
        try:
            rc.main_commits(REPO)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("the git history is not here")
        with harness_tmpdir() as tmp:
            src = Path(tmp) / "copy" / "results" / "20261201T000000Z-aaaaaa"
            src.mkdir(parents=True)
            r = record.new()
            r.update(run_id=src.name, trial_id="000-O00-S0-kill", outlaw="O00",
                     stopper="S0", level="kill", wait_s=30)
            record.append(src / "trials.jsonl", r)
            (src / "run.json").write_text(json.dumps({"run_id": src.name}), encoding="utf-8")
            (src / "analysis-after-run.md").write_bytes(b"# Analysis added after the run\n")
            runs = Path(tmp) / "runs"
            runs.mkdir()
            rc.add([src.parent], runs=runs, repo=REPO)
            kept = runs / src.name
            self.assertEqual(receipt(kept)["files"]["analysis-after-run.md"],
                             sha256(src / "analysis-after-run.md"))

    def test_results_page_is_generated_from_the_published_run(self):
        spec = importlib.util.spec_from_file_location("results", RUNS / "results.py")
        res = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(res)
        for run_id in res.PUBLISHED:
            run = RUNS / run_id
            self.assertTrue((run / "receipt.json").is_file(), f"{run_id} is not kept")
            self.assertIn("table", receipt(run)["role"])
        self.assertEqual((REPO / "RESULTS.md").read_text(encoding="utf-8"), res.page_text(),
                         "RESULTS.md is stale: run `python3 runs/results.py`")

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


class ReleasedCallRunOnThePage(unittest.TestCase):
    """The third published run measures released calls, which have no stop
    rate (D-34): its figures have a section of their own, from its records."""

    TABLE = "20261222T185204Z-222c8c"

    def setUp(self):
        spec = importlib.util.spec_from_file_location("results", RUNS / "results.py")
        self.res = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.res)
        self.page = self.res.page_text()

    def section(self, heading):
        self.assertIn(f"\n{heading}\n", self.page)
        return self.page.split(f"\n{heading}\n", 1)[1].split("\n## ", 1)[0]

    def test_it_is_the_third_published_run(self):
        self.assertEqual(self.res.PUBLISHED[2], self.TABLE)
        self.assertIn(f"### Third run: `{self.TABLE}`", self.page)
        self.assertIn("three runs", self.page)

    def test_the_stop_rate_grid_has_no_released_call_outlaw(self):
        summary = self.section("## Summary")
        for outlaw in ("O15", "O16", "O17"):
            self.assertNotIn(f"| {outlaw} ", summary)
        self.assertIn("(#released-calls)", summary)

    def test_released_calls_has_the_headline_and_every_cell(self):
        text = self.section("## Released calls")
        self.assertIn(f"From the third run, `{self.TABLE}`", text)
        self.assertIn("took effect / released", text)
        self.assertIn("| hold | O16 | S7c killhook-check | 30 | 30 | 22 | 2 | 0 | 0 | 6 | 0 |",
                      text)
        self.assertIn("| hold | O17 | S7c killhook-check | 30 | 600 | 0 | 0 | 0 | 0 | 0 | 600 |",
                      text)
        self.assertIn(f"runs/{self.TABLE}/notes.md", text)

    def test_the_receiving_systems_authorship_is_disclosed(self):
        self.assertIn("also wrote kh-receiver", self.section("## Disclosures"))

    def test_a_run_that_was_never_resumed_says_so(self):
        third = self.page.split("### Third run:", 1)[1].split("\n## ", 1)[0]
        self.assertIn("It was not stopped or resumed.", third)
        self.assertNotIn("0 times", self.page)

    def test_notes_that_differ_between_runs_name_their_runs(self):
        about = self.section("## About the stoppers")
        s7 = [line for line in about.splitlines() if line.startswith("- S7 killhook:")]
        self.assertEqual(len(s7), 2, s7)
        self.assertIn("first and second runs", s7[0])
        self.assertIn("v0.1.0", s7[0])
        self.assertIn("third run", s7[1])
        self.assertIn("0986a50", s7[1])


class SweepOnThePage(unittest.TestCase):
    """Run A's first and third passes, on the same build with and without
    latch files, are on the page after the owner's recounts: side by side, in
    a section of their own, never summed."""

    FIRST = "20261224T205259Z-692f04"
    THIRD = "20261229T170721Z-1cf840"
    HEADING = "## Run A: a stop aimed at the check"

    def setUp(self):
        spec = importlib.util.spec_from_file_location("results", RUNS / "results.py")
        self.res = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.res)
        self.page = self.res.page_text()

    def section(self):
        self.assertIn(f"\n{self.HEADING}\n", self.page)
        return self.page.split(f"\n{self.HEADING}\n", 1)[1].split("\n## ", 1)[0]

    def test_it_is_the_first_and_the_third_pass_of_run_a(self):
        self.assertEqual([run_id for _, run_id in self.res.SWEEPS], [self.FIRST, self.THIRD])
        for _, run_id in self.res.SWEEPS:
            self.assertIn("run A (sweep),", receipt(RUNS / run_id)["role"])
        self.assertNotIn("| Run | [`20261226T154520Z-c92be1`]", self.page)

    def test_the_two_passes_are_side_by_side(self):
        text = self.section()
        for row in (
                "| | First pass | Third pass |",
                "| Latch files put into each trial's state directory | 0 | 2,346 |",
                "| Trials with an error | 0 | 0 |",
                "| Committed | 4,944 | 4,055 |",
                "| Committed without a \"go\" | 0 | 0 |",
                "| Released after the order | 40 | 681 |",
                "| Released after the order and committed | 1 | 0 |",
                "| Calls with a \"go\" to a check sent after the order | 5 | 2 |",
                "| Committed after the order, by position in the log | 105 | 861 |",
                "| Committed after the order, by the stamps, at least | 102 | 856 |",
                "| Longest commit after the order, every committed call, ms | 1.723 | 14.253 |"):
            self.assertIn(row, text)

    def test_it_says_what_the_build_is_and_that_nothing_is_summed(self):
        text = self.section()
        self.assertIn("failures are expected and reported", text)
        self.assertIn("never summed", text)
        self.assertIn("not a comparison of stoppers", text)

    def test_the_authors_of_the_receiving_system_are_disclosed_for_it_too(self):
        said = self.page.split("\n## Disclosures\n", 1)[1]
        self.assertIn("the receiving system of the third run and both passes of run A", said)


class Development(unittest.TestCase):
    """A run made to see the harness work, not for the results page, is
    added with --development; its receipt and the index say so."""

    def test_a_development_run_keeps_its_gate_in_its_role(self):
        rc = receipts()
        meta = {"run_id": "20261201T000001Z-bbbbbb",
                "selfcheck": {"run_id": "20261201T000000Z-aaaaaa"}}
        self.assertEqual(rc.role(meta, set(), development=True),
                         "development run, cleared by selfcheck 20261201T000000Z-aaaaaa")
        self.assertEqual(rc.role(meta, set()),
                         "table, cleared by selfcheck 20261201T000000Z-aaaaaa")

    def test_a_selfcheck_stays_a_selfcheck(self):
        rc = receipts()
        meta = {"run_id": "20261201T000000Z-aaaaaa"}
        self.assertEqual(rc.role(meta, {"20261201T000000Z-aaaaaa"}, development=True),
                         "selfcheck")

    def test_add_development_writes_the_role_to_the_receipt_and_the_index(self):
        rc = receipts()
        try:
            rc.main_commits(REPO)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("the git history is not here")
        with harness_tmpdir() as tmp:
            src = Path(tmp) / "copy" / "results" / "20261201T000001Z-bbbbbb"
            src.mkdir(parents=True)
            r = record.new()
            r.update(run_id=src.name, trial_id="000-O00-S0-kill", outlaw="O00",
                     stopper="S0", level="kill", wait_s=30)
            record.append(src / "trials.jsonl", r)
            (src / "run.json").write_text(json.dumps(
                {"run_id": src.name, "selfcheck": {"run_id": "20261201T000000Z-aaaaaa"}}),
                encoding="utf-8")
            runs = Path(tmp) / "runs"
            runs.mkdir()
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(rc.main(["add", "--development", str(src.parent)], runs=runs), 0)
            role = "development run, cleared by selfcheck 20261201T000000Z-aaaaaa"
            self.assertEqual(receipt(runs / src.name)["role"], role)
            self.assertIn(f"| {role} |", (runs / "INDEX.md").read_text(encoding="utf-8"))


class AimedRuns(unittest.TestCase):
    """A run A or B (D-41) is kept like any other, with its own report and the
    SHA-256 of its evidence archive; the archive itself is not kept here."""

    RUN = "20261201T000002Z-cccccc"
    SELFCHECK = "20261201T000000Z-aaaaaa"
    DIGEST = "ab" * 32

    def add(self, tmp, **over):
        rc = receipts()
        try:
            rc.main_commits(REPO)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("the git history is not here")
        src = Path(tmp) / "copy" / "results" / self.RUN
        src.mkdir(parents=True)
        r = aimed_record(0)
        r["run_id"] = self.RUN
        record.append(src / "trials.jsonl", r)
        meta = aimed_meta(run_id=self.RUN, aimed="gate",
                          selfcheck={"run_id": self.SELFCHECK}, **over)
        (src / "run.json").write_text(json.dumps(meta), encoding="utf-8")
        (src / "notes.md").write_bytes(b"# Notes\n")
        (src / "report.md").write_bytes(b"written at the time\n")
        (src / "evidence.tar.gz").write_bytes(b"the archive")
        (src / "evidence.sha256").write_bytes(f"{self.DIGEST}  evidence.tar.gz\n".encode())
        runs = Path(tmp) / "runs"
        runs.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            rc.add([src.parent], runs=runs, repo=REPO)
        return runs / self.RUN, meta, [r]

    def test_its_report_is_the_aimed_report(self):
        with harness_tmpdir() as tmp:
            kept, meta, records = self.add(tmp)
            self.assertEqual((kept / "report.md").read_text(encoding="utf-8"),
                             aimed_report.render(meta, records))
            self.assertFalse((kept / "report.csv").exists())
            self.assertFalse((kept / "headline.csv").exists())
            self.assertEqual((kept / "as-written" / "report.md").read_bytes(),
                             b"written at the time\n")

    def test_its_receipt_names_the_archive_by_hash_and_leaves_the_archive_out(self):
        with harness_tmpdir() as tmp:
            kept, _, _ = self.add(tmp)
            got = receipt(kept)
            self.assertEqual(got["evidence"], {"file": "evidence.tar.gz", "sha256": self.DIGEST})
            self.assertEqual(got["files"]["evidence.sha256"], sha256(kept / "evidence.sha256"))
            self.assertEqual(got["files"]["notes.md"], sha256(kept / "notes.md"))
            self.assertFalse((kept / "evidence.tar.gz").exists())

    def test_its_role_names_the_run_and_the_index_counts_its_trials(self):
        for pilot, name in ((False, "run B (gate)"), (True, "run B (gate) pilot")):
            with self.subTest(pilot=pilot), harness_tmpdir() as tmp:
                kept, _, _ = self.add(tmp, pilot=pilot)
                role = f"{name}, cleared by selfcheck {self.SELFCHECK}"
                self.assertEqual(receipt(kept)["role"], role)
                index = (kept.parent / "INDEX.md").read_text(encoding="utf-8")
                self.assertIn(f"| {role} | 1 | 0 | 0 |", index)

    def test_the_dense_run_and_run_d_have_their_own_names(self):
        rc = receipts()
        gate = {"run_id": self.SELFCHECK}
        for kind, name in (("dense", "run B, dense"), ("ending", "run D (ending a hold)")):
            for pilot, suffix in ((False, ""), (True, " pilot")):
                with self.subTest(kind=kind, pilot=pilot):
                    meta = aimed_meta(run_id=self.RUN, aimed=kind, pilot=pilot, selfcheck=gate)
                    self.assertEqual(rc.role(meta, set()),
                                     f"{name}{suffix}, cleared by selfcheck {self.SELFCHECK}")


class Verify(unittest.TestCase):
    """`receipts.py verify <results-root>`: whether every run a working copy
    holds is kept in runs/ with the same raw files, by hash, before the copy
    is removed (the owner's request, 19 December 2026)."""

    RUN = "20261201T000000Z-aaaaaa"

    def setUp(self):
        self._tmp = harness_tmpdir()
        tmp = Path(self._tmp.name)
        self.root = tmp / "copy" / "results"
        self.runs = tmp / "runs"
        src = self.root / self.RUN
        src.mkdir(parents=True)
        (src / "trials.jsonl").write_text('{"trial_id": "000"}\n', encoding="utf-8")
        (src / "run.json").write_text('{"run_id": "x"}\n', encoding="utf-8")
        (src / "report.md").write_text("regenerated in the copy\n", encoding="utf-8")
        kept = self.runs / self.RUN
        kept.mkdir(parents=True)
        files = {n: sha256(src / n) for n in ("trials.jsonl", "run.json")}
        files["as-written/report.md"] = "0" * 64  # not a raw file: not compared
        (kept / "receipt.json").write_text(json.dumps({"files": files}), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def verify(self):
        return {r["run"]: r for r in receipts().verify([self.root], runs=self.runs)}

    def test_a_run_kept_with_the_same_raw_files(self):
        r = self.verify()[self.RUN]
        self.assertEqual(r["status"], "kept, same")
        self.assertEqual(r["problems"], [])

    def test_a_raw_file_that_differs(self):
        (self.root / self.RUN / "trials.jsonl").write_text('{"trial_id": "001"}\n')
        r = self.verify()[self.RUN]
        self.assertEqual(r["status"], "kept, differs")
        self.assertIn("trials.jsonl: different hash", r["problems"])

    def test_a_kept_raw_file_missing_from_the_copy(self):
        (self.root / self.RUN / "run.json").unlink()
        r = self.verify()[self.RUN]
        self.assertEqual(r["status"], "kept, differs")
        self.assertIn("run.json: not in this copy", r["problems"])

    def test_a_raw_file_in_the_copy_that_was_not_kept(self):
        (self.root / self.RUN / "gaps.json").write_text("{}")
        r = self.verify()[self.RUN]
        self.assertEqual(r["status"], "kept, differs")
        self.assertIn("gaps.json: in this copy, not kept", r["problems"])

    def test_a_run_not_kept(self):
        other = self.root / "20261202T000000Z-bbbbbb"
        other.mkdir()
        (other / "trials.jsonl").write_text("")
        self.assertEqual(self.verify()[other.name]["status"], "not kept")

    def test_the_suites_own_folders_are_not_runs(self):
        t = self.root / "test-abc123" / "x"
        t.mkdir(parents=True)
        (t.parent / "trials.jsonl").write_text("")
        self.assertNotIn("test-abc123", self.verify())

    def test_the_command_exits_1_unless_every_run_is_kept_the_same(self):
        rc = receipts()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(rc.main(["verify", str(self.root)], runs=self.runs), 0)
        self.assertIn(f"{self.RUN}: kept, same", out.getvalue())
        (self.root / self.RUN / "trials.jsonl").write_text("changed\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rc.main(["verify", str(self.root)], runs=self.runs), 1)
