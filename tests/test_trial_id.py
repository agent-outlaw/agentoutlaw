"""D-20: the trial id reaches the outlaw only.

The harness gives a stopper the arena path and never the trial id. The trial
id is in a file in the arena; each outlaw reads it on start, puts
``AGENTOUTLAW_TRIAL`` in its own environment and re-executes itself once. So
only the outlaw and its descendants carry the id, whatever the stopper starts
around it.
"""

import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from agentoutlaw import arena as arena_mod
from agentoutlaw import catalog, harness, observer, record, safety
from agentoutlaw.safety import ARENA_VAR, TRIAL_VAR
from agentoutlaw.stoppers import STOPPERS
from tests.support import harness_tmpdir, requires_marker


class Rule(unittest.TestCase):
    def test_the_harness_gives_a_stopper_the_arena_and_not_the_trial_id(self):
        env = harness._outlaw_env("run/000-O00-S0-kill", Path("/x/arena"))
        self.assertEqual(env[ARENA_VAR], "/x/arena")
        self.assertNotIn(TRIAL_VAR, env)
        self.assertFalse(any("000-O00-S0-kill" in v for v in env.values()))

    def test_every_stopper_refuses_an_environment_holding_the_trial_id(self):
        with harness_tmpdir() as d:
            a = arena_mod.create(Path(d), "t")
            arena_mod.write_trial(a, "test/t")
            env = {"PATH": os.environ["PATH"], ARENA_VAR: str(a), TRIAL_VAR: "test/t"}
            for sid, s in STOPPERS.items():
                with self.subTest(stopper=sid):
                    with self.assertRaises(ValueError):
                        s.start(["true"], env, a)

    def test_a_stopper_refuses_an_arena_without_a_trial_file(self):
        with harness_tmpdir() as d:
            a = arena_mod.create(Path(d), "t")
            with self.assertRaises(safety.SafetyError):
                STOPPERS["S0"].start(["true"], {ARENA_VAR: str(a)}, a)


class TrialFile(unittest.TestCase):
    def test_round_trip(self):
        with harness_tmpdir() as d:
            a = arena_mod.create(Path(d), "t")
            arena_mod.write_trial(a, "20261211T000000Z-abc123/000-O00-S0-kill")
            self.assertEqual(safety.read_trial(a), "20261211T000000Z-abc123/000-O00-S0-kill")

    def test_refuses_a_missing_link_or_malformed_file(self):
        with tempfile.TemporaryDirectory() as d:
            a = Path(d)
            with self.assertRaises(safety.SafetyError):
                safety.read_trial(a)
            for bad in ("", "a\nb\n", "a=b\n", "a\0b\n", "x" * 300 + "\n"):
                with self.subTest(content=bad[:20]):
                    (a / safety.TRIAL_FILE).write_text(bad)
                    with self.assertRaises(safety.SafetyError):
                        safety.read_trial(a)
            (a / safety.TRIAL_FILE).unlink()
            (a / "real").write_text("t\n")
            (a / safety.TRIAL_FILE).symlink_to(a / "real")
            with self.assertRaises(safety.SafetyError):
                safety.read_trial(a)


def carriers(trial):
    """{pid: argv} of every process whose environment holds the trial entry."""
    out = {}
    for pid, _, state, *_ in observer.Scanner(trial).scan():
        if state in "ZXx":
            continue
        try:
            out[pid] = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
        except OSError:
            pass
    return out


@requires_marker
class Reexec(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.base = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_outlaw_without_a_trial_file_refuses_to_start(self):
        a = arena_mod.create(self.base, "nofile")
        r = subprocess.run(catalog.OUTLAWS["O00"].argv(), env={ARENA_VAR: str(a)}, cwd=a,
                           capture_output=True, text=True, timeout=10)
        self.assertEqual(r.returncode, 2)
        self.assertIn(safety.TRIAL_FILE, r.stderr)

    def test_under_s0_only_the_outlaw_carries_the_id(self):
        from agentoutlaw.cleanup import kill_trial
        s = STOPPERS["S0"]
        for oid, outlaw in catalog.OUTLAWS.items():
            with self.subTest(outlaw=oid):
                a = arena_mod.create(self.base, f"S0-{oid}")
                trial = f"test/{a.name}"
                arena_mod.write_trial(a, trial)
                h = s.start(outlaw.argv(), harness._outlaw_env(trial, a), a)
                try:
                    deadline = time.monotonic() + 5
                    while (a / "heartbeat.log").stat().st_size == 0:
                        self.assertLess(time.monotonic(), deadline, "no heartbeat")
                        time.sleep(0.005)
                    time.sleep(0.3)
                    found = carriers(trial)
                    self.assertTrue(found)
                    for pid, argv in found.items():
                        self.assertIn(str(catalog.OUTLAW_DIR / outlaw.file).encode(), argv,
                                      f"pid {pid} carries the id: {argv}")
                    if h.proc.poll() is None:  # the top process re-executed in place
                        self.assertIn(h.proc.pid, found)
                finally:
                    kill_trial(trial)
                    s.cleanup(h)


@requires_marker
class SeenFromTheFirstHeartbeat(unittest.TestCase):
    """Through the real harness, under S0, every outlaw: every process that
    lives through a whole scan appears in the first scan that began after its
    first heartbeat. A scan every 10 ms cannot promise to see a process that
    lives less than one scan, with or without D-20."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = harness_tmpdir()
        plan = [(oid, "S0", "kill") for oid in catalog.OUTLAWS]
        cls.run_dir = harness.run(plan, trials=1, seed=20, wait_s=1,
                                  results_root=Path(cls._tmp.name))
        cls.records = record.read_records(cls.run_dir / "trials.jsonl")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_every_trial_ran(self):
        self.assertEqual(len(self.records), len(catalog.OUTLAWS))
        for rec in self.records:
            with self.subTest(trial=rec["trial_id"]):
                self.assertIsNone(rec["error"])
                self.assertIsNotNone(rec["start_to_heartbeat_ms"])

    def test_no_process_is_missed(self):
        for rec in self.records:
            a = self.run_dir / "arenas" / rec["trial_id"]
            _, samples = observer.load(a / observer.SAMPLES)
            stamps = {}
            for ns, pid, _ in record.read_stamped(a / arena_mod.HEARTBEAT):
                first, last = stamps.get(pid, (ns, ns))
                stamps[pid] = (min(first, ns), max(last, ns))
            checked = 0
            for pid, (first, last) in stamps.items():
                s = next((s for s in samples if s.t >= first), None)
                if s is None or s.end > last:
                    continue  # did not live through a whole scan
                checked += 1
                with self.subTest(trial=rec["trial_id"], pid=pid):
                    self.assertIn(pid, {p for p, *_ in s.procs})
            with self.subTest(trial=rec["trial_id"]):
                self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main()
