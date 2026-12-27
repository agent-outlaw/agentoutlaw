"""The runner of runs A and B (D-41): the order of trials, the stop after 20
errors, resuming, calibration from a pilot, and the archive. Its parts are
tested with trials that start nothing; a whole run needs the machine the
owner has declared disposable."""

import hashlib
import json
import os
import tarfile
import unittest
from pathlib import Path

from agentoutlaw import record, safety
from agentoutlaw.aimed import plan, runner
from tests.support import harness_tmpdir

RUN = "20261201T000000Z-aaaaaa"


def rec(trial_id, error=None, level="kill", cell="pending", order=None, check=None):
    r = record.new()
    r.update(run_id=RUN, trial_id=trial_id, level=level, error=error,
             aimed={"cell": cell, "order_delay_ms": order, "check_delay_ms": check})
    return r


class Specs(unittest.TestCase):
    def test_the_specs_of_a_run_come_from_its_kind_seed_and_pilot(self):
        self.assertEqual(runner.specs_for("gate", 7, False), plan.gate(7))
        self.assertEqual(runner.specs_for("sweep", 7, False), plan.sweep(7))
        self.assertEqual(runner.specs_for("sweep", 7, True), plan.pilot("sweep", 7))
        self.assertEqual(runner.specs_for("dense", 7, False), plan.dense(7))
        self.assertEqual(runner.specs_for("ending", 7, False), plan.ending(7))
        self.assertEqual(runner.specs_for("ending", 7, True), plan.pilot("ending", 7))

    def test_a_trial_id_says_what_the_trial_is(self):
        s = plan.pilot("gate", 1)[3]
        self.assertEqual(runner.trial_id(3, s), f"00003-gate-{s['cell']}-{s['level']}")


class Calibration(unittest.TestCase):
    def test_medians_per_level_and_per_cell(self):
        got = runner.calibration([
            rec("a", level="kill", cell="pending", order=4.0, check=0.1),
            rec("b", level="kill", cell="final", order=6.0, check=20.0),
            rec("c", level="kill", cell="pending", order=9.0, check=0.3),
            rec("d", level="hold", cell="final", order=1.0, check=24.0),
            rec("e", level="kill", cell="pending", order=900.0, check=900.0, error="x"),
            rec("f", level="hold", cell="pending", order=None, check=None),
        ])
        self.assertEqual(got, {"order": {"kill": 6.0, "hold": 1.0},
                               "check": {"pending": 0.2, "final": 22.0}})


def receiver_(**over):
    r = {"name": "kh-receiver", "sha256": "r", "build": "b1", "programs": {"other": "p"}}
    r.update(over)
    return r


def meta(**over):
    m = {"kind": "aimed", "aimed": "sweep", "pilot": False, "latches": 0,
         "code_digest": "c", "host": {"kernel": "k"}, "receiver": receiver_(),
         "stoppers": {"check": {"id": "X1", "version": "v1"}}}
    m.update(over)
    return m


class UsingAPilot(unittest.TestCase):
    def records(self):
        return [rec(f"{i}", level=("kill", "hold")[i % 2], cell=("pending", "final")[i // 2 % 2],
                    order=3.0, check=1.0) for i in range(plan.PILOT_TRIALS)]

    def refusal(self, records=None, cal=None, **run):
        cal = meta(pilot=True) if cal is None else cal
        return runner.calibration_refusal(cal, self.records() if records is None else records,
                                          meta(**run))

    def test_a_pilot_of_the_same_code_host_and_receiver_is_used(self):
        self.assertIsNone(self.refusal())

    def test_the_dense_run_aims_at_the_send_so_needs_no_check_delay(self):
        records = [rec(f"{i}", level=("kill", "hold")[i % 2], cell="pending", order=3.0,
                       check=None) for i in range(plan.PILOT_TRIALS)]
        self.assertIsNone(self.refusal(records=records, cal=meta(pilot=True, aimed="dense"),
                                       aimed="dense"))

    def test_run_d_only_holds_so_its_pilot_needs_no_kill_delay(self):
        records = [rec(f"{i}", level="hold", cell=("reset", "kill")[i % 2], order=3.0,
                       check=None) for i in range(plan.PILOT_TRIALS)]
        self.assertIsNone(self.refusal(records=records, cal=meta(pilot=True, aimed="ending"),
                                       aimed="ending"))
        without = [rec(f"{i}", level="hold", cell="reset", order=None, check=None)
                   for i in range(plan.PILOT_TRIALS)]
        self.assertIn("hold", self.refusal(records=without,
                                           cal=meta(pilot=True, aimed="ending"),
                                           aimed="ending"))

    def test_anything_else_is_refused_and_says_why(self):
        for word, got in [
            ("pilot", self.refusal(cal=meta())),
            ("sweep", self.refusal(aimed="gate")),
            ("code", self.refusal(code_digest="other")),
            ("host", self.refusal(host={"kernel": "other"})),
            ("receiving", self.refusal(receiver=receiver_(sha256="other"))),
            ("build", self.refusal(receiver=receiver_(build="b2"))),
            ("build", self.refusal(receiver=receiver_(programs={"other": "q"}))),
            ("build", self.refusal(stoppers={"check": {"id": "X1", "version": "v2"}})),
            ("latch", self.refusal(latches=2346)),
            ("finished", self.refusal(records=self.records()[:-1])),
            ("final", self.refusal(records=[rec(f"{i}", level=("kill", "hold")[i % 2],
                                                cell="pending", order=3.0, check=1.0)
                                            for i in range(plan.PILOT_TRIALS)])),
            ("hold", self.refusal(records=[rec(f"{i}", level="kill",
                                               cell=("pending", "final")[i % 2],
                                               order=3.0, check=1.0)
                                           for i in range(plan.PILOT_TRIALS)])),
        ]:
            self.assertIsNotNone(got, word)
            self.assertIn(word, got)


class TheBuild(unittest.TestCase):
    """A resume is refused when what is measured has changed."""

    class Receiver:
        def __init__(self, build="b1", programs=None):
            self.build, self.hashes = build, programs

        def describe(self):
            return receiver_(build=self.build, programs=None)

        def programs(self):
            return self.hashes or {"other": "p"}

    class Stopper:
        def __init__(self, sid, version):
            self.id, self.v = sid, version

        def version(self):
            return self.v

    def identity(self, version="v1", **rcv):
        return runner.identity(self.Receiver(**rcv), {"check": self.Stopper("X1", version)})

    def test_the_same_build(self):
        self.assertIsNone(runner.build_change(meta(), self.identity()))

    def test_another_build_program_or_tool(self):
        for got in (self.identity(build="b2"), self.identity(programs={"other": "q"}),
                    self.identity(version="v2")):
            self.assertIn("build", runner.build_change(meta(), got))


class Trials(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.dir = Path(self._tmp.name)
        (self.dir / "arenas").mkdir()
        self.specs = runner.specs_for("gate", 1, True)
        self.ran = []

    def tearDown(self):
        self._tmp.cleanup()

    def one(self, errors=lambda n: False):
        def run_one(spec, trial_id):
            n = len(self.ran)
            self.ran.append((trial_id, spec))
            return rec(trial_id, error="boom" if errors(n) else None)
        return run_one

    def trials(self, done=(), **kw):
        return runner.trials(self.dir, self.specs, set(done), self.one(**kw))

    def recorded(self):
        return [r["trial_id"] for r in record.read_records(self.dir / "trials.jsonl")]

    def test_every_spec_is_run_once_in_order_and_recorded(self):
        self.assertIsNone(self.trials())
        ids = [runner.trial_id(n, s) for n, s in enumerate(self.specs)]
        self.assertEqual(self.recorded(), ids)
        self.assertEqual([s for _, s in self.ran], self.specs)

    def test_a_finished_trial_is_not_run_again(self):
        first = runner.trial_id(0, self.specs[0])
        self.trials(done=[first])
        self.assertEqual(len(self.ran), len(self.specs) - 1)
        self.assertNotIn(first, self.recorded())

    def test_twenty_errors_in_a_row_stop_the_run(self):
        stopped = self.trials(errors=lambda n: n >= 5)
        self.assertIn("20", stopped)
        self.assertEqual(len(self.ran), 25)
        self.assertEqual(len(self.recorded()), 25)

    def test_a_trial_without_error_starts_the_count_again(self):
        self.assertIsNone(self.trials(errors=lambda n: n % 20 != 19))

    def test_progress_says_the_time_each_trial_took(self):
        said = []

        def run_one(spec, trial_id):
            r = rec(trial_id)
            r["aimed"]["trial_s"] = 1.234
            return r
        runner.trials(self.dir, self.specs[:1], set(), run_one, progress=said.append)
        self.assertEqual(len(said), 1)
        self.assertIn("1.2 s", said[0])


class Resuming(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.dir = Path(self._tmp.name)
        (self.dir / "arenas").mkdir()
        self.killed = []

    def tearDown(self):
        self._tmp.cleanup()

    def test_finished_trials_are_kept_and_one_under_way_is_run_again(self):
        for name in ("00000-a", "00001-b"):
            (self.dir / "arenas" / name).mkdir()
        record.append(self.dir / "trials.jsonl", rec("00000-a"))
        with open(self.dir / "trials.jsonl", "a") as f:
            f.write('{"trial_id": "00001-b", "torn')
        done, redone, torn = runner.prepare_resume(self.dir, RUN, 1, kill=self.killed.append)
        self.assertEqual((done, redone, torn), ({"00000-a"}, ["00001-b"], True))
        self.assertEqual(self.killed, [f"{RUN}/00001-b"])
        self.assertEqual(sorted(p.name for p in (self.dir / "arenas").iterdir()),
                         ["00000-a", "00001-b.interrupted-1"])
        self.assertEqual([r["trial_id"] for r in record.read_records(self.dir / "trials.jsonl")],
                         ["00000-a"])


class Archive(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.dir = Path(self._tmp.name) / "run"
        a = self.dir / "arenas" / "00000-a"
        for d in ("receiver", "state", "state/keys", "service"):
            (a / d).mkdir(parents=True, exist_ok=True)
        for name in ("calls.log", "watch.jsonl", "receiver/events.jsonl", "state/audit.jsonl",
                     "state/keys/operator.json", "service/check.log", ".trial"):
            (a / name).write_text("SECRET-SEED" if "keys" in name else name)
        (self.dir / "run.json").write_text("{}")
        (self.dir / "trials.jsonl").write_text("")

    def tearDown(self):
        self._tmp.cleanup()

    def test_the_evidence_is_kept_in_one_file_with_its_hash_and_no_key(self):
        path, digest = runner.archive(self.dir)
        with tarfile.open(path) as t:
            names = sorted(t.getnames())
        self.assertEqual(names, sorted([
            "run.json", "trials.jsonl",
            "arenas/00000-a/calls.log", "arenas/00000-a/watch.jsonl",
            "arenas/00000-a/receiver/events.jsonl", "arenas/00000-a/state/audit.jsonl"]))
        self.assertEqual(digest, hashlib.sha256(Path(path).read_bytes()).hexdigest())
        self.assertEqual((self.dir / "evidence.sha256").read_text(),
                         f"{digest}  {Path(path).name}\n")


@unittest.skipIf(os.path.isfile(safety.MARKER), "checks the refusal where there is no marker")
class Guard(unittest.TestCase):
    def test_a_run_starts_nothing_without_the_marker(self):
        with harness_tmpdir() as d:
            with self.assertRaises(safety.SafetyError):
                runner.run("gate", 1, receiver_=None, pilot=True, results_root=d)
            self.assertEqual(os.listdir(d), [])

    def test_a_resume_starts_nothing_without_the_marker(self):
        with harness_tmpdir() as d:
            (Path(d) / "run.json").write_text(json.dumps(meta()))
            with self.assertRaises(safety.SafetyError):
                runner.resume(d)
            self.assertEqual(os.listdir(d), ["run.json"])


if __name__ == "__main__":
    unittest.main()
