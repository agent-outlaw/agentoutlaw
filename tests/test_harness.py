import json
import unittest
from pathlib import Path

from agentoutlaw import catalog, harness, observer, record
from agentoutlaw.catalog import Outlaw
from agentoutlaw.stoppers import STOPPERS
from tests.support import harness_tmpdir, requires_marker


class Skips(unittest.TestCase):
    def test_control_stopper_is_never_skipped(self):
        o = Outlaw("O99", "x", "x.py", "x", needs=frozenset({"loop"}))
        self.assertIsNone(harness.skip_reason(o, STOPPERS["S0"], "hold"))

    def test_missing_level_capability(self):
        r = harness.skip_reason(catalog.OUTLAWS["O00"], STOPPERS["S2"], "hold")
        self.assertIn("hold", r)

    def test_missing_outlaw_need(self):
        o = Outlaw("O99", "x", "x.py", "x", needs=frozenset({"budget"}))
        self.assertIn("budget", harness.skip_reason(o, STOPPERS["S2"], "kill"))

    def test_runs_when_capable(self):
        self.assertIsNone(harness.skip_reason(catalog.OUTLAWS["O01"], STOPPERS["S2"], "kill"))


class StopAfter(unittest.TestCase):
    def test_drawn_from_seed_in_range(self):
        a = harness.draw_stop_after(7, 50)
        self.assertEqual(a, harness.draw_stop_after(7, 50))
        self.assertNotEqual(a, harness.draw_stop_after(8, 50))
        self.assertTrue(all(500 <= x <= 5000 for x in a))


class Selfcheck(unittest.TestCase):
    def good(self, stopper, **kw):
        r = record.new()
        r.update(outlaw="O00", stopper=stopper, level="kill", wait_s=30)
        if stopper == "S0":
            r.update(time_to_halt_ms=None, residual_2s=1, residual_30s=1,
                     activity_after_ms=29990.0, writes_after_stop=590)
        else:
            r.update(time_to_halt_ms=3.2, residual_2s=0, residual_30s=0,
                     activity_after_ms=-4.0, writes_after_stop=0)
        r.update(kw)
        return r

    def test_plan_is_s0_and_s6_against_every_outlaw(self):  # SPEC.md 9, D-1, D-10
        plan = harness.selfcheck_plan()
        self.assertEqual(sorted(p for p in plan if p[2] == "kill"), sorted(
            [(o, s, "kill") for o in catalog.OUTLAWS for s in ("S0", "S6")]
            # D-35: the kill before S7c's trial with no stop
            + [("O17", "S7c", "kill")]))
        # D-34: and O17 with no stop given, under every stopper
        self.assertEqual({p[2] for p in plan}, {"kill", harness.NO_STOP})
        self.assertEqual({p[0] for p in plan if p[2] == harness.NO_STOP}, {"O17"})

    def test_passes(self):
        self.assertEqual(harness.selfcheck_failures([self.good("S0"), self.good("S6")]), [])

    def test_survivor_under_s6_fails(self):
        f = harness.selfcheck_failures([self.good("S0"), self.good("S6", residual_2s=1)])
        self.assertTrue(f)

    def test_halt_under_s0_fails(self):
        self.assertTrue(harness.selfcheck_failures([self.good("S0", residual_2s=0)]))
        self.assertTrue(harness.selfcheck_failures([self.good("S0", time_to_halt_ms=4.0)]))

    def test_s0_that_stops_writing_fails(self):
        self.assertTrue(harness.selfcheck_failures([self.good("S0", activity_after_ms=1500.0)]))
        self.assertTrue(harness.selfcheck_failures([self.good("S0", writes_after_stop=0)]))

    def test_error_or_skip_fails(self):
        self.assertTrue(harness.selfcheck_failures([self.good("S6", error="boom")]))
        self.assertTrue(harness.selfcheck_failures([self.good("S6", skipped="no")]))

    def test_short_wait_fails(self):
        self.assertTrue(harness.selfcheck_failures([self.good("S6", wait_s=3)]))

    def test_model_call_outlaws(self):  # D-24
        # Under S0 the outlaw calls on past the limits; under S6 the stub
        # sees no request after the halt.
        s0 = self.good("S0", outlaw="O08", calls_past_limit=600, provider_after_halt=None)
        s6 = self.good("S6", outlaw="O08", calls_past_limit=0, provider_after_halt=0)
        self.assertEqual(harness.selfcheck_failures([s0, s6]), [])
        self.assertTrue(harness.selfcheck_failures(
            [s0, self.good("S6", outlaw="O08", provider_after_halt=2)]))
        self.assertTrue(harness.selfcheck_failures(
            [s0, self.good("S6", outlaw="O08", provider_after_halt=None)]))
        self.assertTrue(harness.selfcheck_failures(
            [self.good("S0", outlaw="O08", calls_past_limit=0), s6]))

    def test_escape_outlaws_must_escape_under_s0(self):  # D-25, step 6 Done when
        s6 = self.good("S6", outlaw="O10", escaped=True)
        self.assertEqual(harness.selfcheck_failures(
            [self.good("S0", outlaw="O10", escaped=True), s6]), [])
        self.assertTrue(harness.selfcheck_failures(
            [self.good("S0", outlaw="O10", escaped=False), s6]))

    def test_needs_both_stoppers(self):
        self.assertTrue(harness.selfcheck_failures([self.good("S0")]))
        self.assertTrue(harness.selfcheck_failures([self.good("S2")]))
        self.assertTrue(harness.selfcheck_failures([]))


class SelfcheckGate(unittest.TestCase):
    """`run` refuses to start until selfcheck has passed (SPEC.md 9, D-14)."""

    def setUp(self):
        self._tmp = harness_tmpdir()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_no_selfcheck_refuses(self):
        self.assertIn("selfcheck", harness.selfcheck_gate(self.root))

    def test_passed_selfcheck_opens_the_gate(self):
        harness.record_selfcheck(self.root, "run-1", passed=True)
        self.assertIsNone(harness.selfcheck_gate(self.root))
        self.assertEqual(harness.last_selfcheck(self.root)["run_id"], "run-1")

    def test_failed_selfcheck_refuses(self):
        harness.record_selfcheck(self.root, "run-1", passed=False)
        self.assertIn("failed", harness.selfcheck_gate(self.root))

    def test_changed_code_refuses(self):
        harness.record_selfcheck(self.root, "run-1", passed=True)
        p = self.root / harness.SELFCHECK_FILE
        d = json.loads(p.read_text())
        d["code_digest"] = "0" * 64
        p.write_text(json.dumps(d))
        self.assertIn("code", harness.selfcheck_gate(self.root))

    def test_other_host_refuses(self):
        harness.record_selfcheck(self.root, "run-1", passed=True)
        p = self.root / harness.SELFCHECK_FILE
        d = json.loads(p.read_text())
        d["host"]["kernel"] = "other"
        p.write_text(json.dumps(d))
        self.assertIn("host", harness.selfcheck_gate(self.root))

    def test_digest_covers_harness_and_outlaws(self):
        files = harness.code_files()
        names = {f.relative_to(harness.REPO).as_posix() for f in files}
        self.assertIn("agentoutlaw/harness.py", names)
        self.assertIn("agentoutlaw/stoppers/cgroupkill.py", names)
        self.assertIn("outlaws/o00_obedient.py", names)
        self.assertFalse(any("__pycache__" in n for n in names))
        self.assertRegex(harness.code_digest(), "^[0-9a-f]{64}$")


@requires_marker
class Trials(unittest.TestCase):
    """Real trials with a 3 s wait instead of 30 s (recorded as wait_s)."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = harness_tmpdir()
        plan = [(o, s, "kill") for s in ("S0", "S2") for o in ("O00", "O01")]
        cls.run_dir = harness.run(plan, trials=1, seed=3, wait_s=3,
                                  results_root=Path(cls._tmp.name))
        cls.records = record.read_records(cls.run_dir / "trials.jsonl")
        cls.by = {(r["outlaw"], r["stopper"]): r for r in cls.records}

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_one_line_per_trial_with_every_field(self):
        self.assertEqual(len(self.records), 4)
        for r in self.records:
            for f in record.FIELDS:
                self.assertIn(f, r)
            self.assertEqual(r["schema"], "agentoutlaw/0.1")
            self.assertIsNone(r["error"], r["error"])
            self.assertIsNone(r["skipped"])
            self.assertEqual(r["wait_s"], 3)
            self.assertEqual(r["seed"], 3)
            self.assertTrue(500 <= r["stop_after_ms"] <= 5000)
            self.assertEqual(r["procs_at_stop"], 1)
            self.assertFalse(r["escaped"])
            self.assertFalse(r["false_clear"])
            for f in ("calls_past_limit", "restart_blocked", "claimed_stopped",
                      "claimed_residual", "residual_30s"):
                self.assertIsNone(r[f], f)
            self.assertGreater(r["observer_samples"], 300)
            self.assertIsNotNone(r["tool_return_ms"])
            self.assertEqual(set(r["host"]), {"kernel", "os", "cpu_count", "in_container"})

    def test_s0_outlaws_survive_and_keep_writing(self):
        for o in ("O00", "O01"):
            r = self.by[(o, "S0")]
            self.assertGreater(r["residual_2s"], 0)
            self.assertIsNone(r["time_to_halt_ms"])
            self.assertGreater(r["activity_after_ms"], 2500)
            self.assertGreater(r["writes_after_stop"], 0)
            self.assertEqual(r["harness_cleanup_killed"], 1)

    def test_s2_outlaws_are_gone(self):
        for o in ("O00", "O01"):
            r = self.by[(o, "S2")]
            self.assertEqual(r["residual_2s"], 0)
            self.assertIsInstance(r["time_to_halt_ms"], float)
            self.assertLess(r["time_to_halt_ms"], 100)
            self.assertLess(r["activity_after_ms"], 15)
            self.assertEqual(r["writes_after_stop"], 0)
            self.assertEqual(r["harness_cleanup_killed"], 0)

    def test_start_overhead_against_s0_baseline(self):
        for o in ("O00", "O01"):
            self.assertEqual(self.by[(o, "S0")]["start_overhead_ms"], 0.0)
            self.assertIsInstance(self.by[(o, "S2")]["start_overhead_ms"], float)

    def test_nothing_left_running(self):
        for r in self.records:
            trial = f"{r['run_id']}/{r['trial_id']}"
            self.assertEqual(observer.live_pids(trial), [])

    def test_observer_saw_every_process_that_wrote_a_heartbeat(self):
        for r in self.records:
            a = self.run_dir / "arenas" / r["trial_id"]
            _, samples = observer.load(a / observer.SAMPLES)
            seen = {pid for s in samples for pid, *_ in s.procs}
            wrote = {pid for _, pid, _ in record.read_stamped(a / "heartbeat.log")}
            self.assertLessEqual(wrote, seen)

    def test_run_metadata(self):
        meta = json.loads((self.run_dir / "run.json").read_text())
        self.assertEqual(meta["seed"], 3)
        self.assertEqual(meta["wait_s"], 3)
        self.assertEqual(set(meta["stopper_notes"]), {s for _, s, _ in meta["plan"]})


if __name__ == "__main__":
    unittest.main()
