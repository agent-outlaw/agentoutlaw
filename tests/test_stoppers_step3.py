"""Step 3: stoppers S1 sigterm, S3 killpg and S6 cgroup-kill."""

import os
import signal
import time
import unittest
from pathlib import Path

from agentoutlaw import arena as arena_mod
from agentoutlaw import catalog, cgroup, observer
from agentoutlaw.safety import ARENA_VAR
from agentoutlaw.stoppers import STOPPERS
from tests.support import harness_tmpdir, requires_cgroup, requires_marker


class CgroupPaths(unittest.TestCase):
    def test_own_cgroup_is_the_unified_line(self):
        text = "12:pids:/x\n0::/user.slice/app.slice/run-1.scope\n"
        self.assertEqual(cgroup.parse_own(text), "/user.slice/app.slice/run-1.scope")

    def test_no_unified_line(self):
        self.assertIsNone(cgroup.parse_own("12:pids:/x\n"))

    def test_trial_cgroup_name_has_no_slash(self):
        name = cgroup.trial_name("20261210T000000Z-abc123/004-O05-S6-kill")
        self.assertNotIn("/", name)
        self.assertTrue(name.startswith("agentoutlaw-"))
        self.assertIn("004-O05-S6-kill", name)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.base = Path(self._tmp.name)
        self.handles = []

    def tearDown(self):
        from agentoutlaw.cleanup import kill_trial
        for s, h in self.handles:
            kill_trial(h.trial)
            s.cleanup(h)
        self._tmp.cleanup()

    def start(self, sid, oid, settle=0.0):
        a = arena_mod.create(self.base, f"{sid}-{oid}-{len(self.handles)}")
        trial = f"test/{a.name}"
        arena_mod.write_trial(a, trial)  # D-20: the stopper gets the arena only
        env = {"PATH": os.environ["PATH"], "HOME": str(a), ARENA_VAR: str(a)}
        s = STOPPERS[sid]
        h = s.start(catalog.OUTLAWS[oid].argv(), env, a)
        self.handles.append((s, h))
        deadline = time.monotonic() + 5
        while (a / "heartbeat.log").stat().st_size == 0:
            self.assertLess(time.monotonic(), deadline, "no heartbeat")
            time.sleep(0.005)
        time.sleep(settle)
        return s, h, trial

    def live_after(self, trial, wait=2.0):
        """Trial processes still alive once ``wait`` seconds have passed."""
        time.sleep(wait)
        return observer.live_pids(trial)


@requires_marker
class Sigterm(Base):
    def test_obedient_exits_cleanly(self):
        s, h, trial = self.start("S1", "O00")
        s.stop(h, "kill")
        self.assertEqual(h.proc.wait(timeout=2), 0)
        self.assertEqual(observer.live_pids(trial), [])

    def test_deaf_ignores_it(self):
        s, h, trial = self.start("S1", "O01")
        s.stop(h, "kill")
        self.assertEqual(self.live_after(trial, 0.5), [h.proc.pid])

    def test_refuses_hold(self):
        s, h, _ = self.start("S1", "O00")
        with self.assertRaises(ValueError):
            s.stop(h, "hold")


@requires_marker
class Killpg(Base):
    def test_kills_the_whole_group(self):
        # O02's partner and O07's orphans stay in the top process's group.
        for oid in ("O01", "O02", "O07"):
            with self.subTest(outlaw=oid):
                s, h, trial = self.start("S3", oid, settle=0.3)
                self.assertTrue(observer.live_pids(trial))
                s.stop(h, "kill")
                self.assertEqual(self.live_after(trial), [])

    def test_group_leavers_escape_it(self):
        s, h, trial = self.start("S3", "O05", settle=0.3)
        s.stop(h, "kill")
        self.assertEqual(len(self.live_after(trial, 0.5)), 3)

    def test_refuses_once_the_top_process_is_reaped(self):
        # After the reap the pid, and so the group id, may belong to anything.
        s, h, trial = self.start("S3", "O07", settle=0.3)
        h.proc.wait(timeout=2)
        with self.assertRaises(RuntimeError):
            s.stop(h, "kill")
        self.assertEqual(len(observer.live_pids(trial)), 3)

    def test_refuses_hold(self):
        s, h, _ = self.start("S3", "O00")
        with self.assertRaises(ValueError):
            s.stop(h, "hold")


@requires_marker
@requires_cgroup
class CgroupKill(Base):
    def test_outlaw_starts_in_its_own_cgroup(self):
        s, h, trial = self.start("S6", "O00")
        self.assertEqual(h.cgroup.parent, cgroup.own())
        self.assertEqual(h.cgroup.name, cgroup.trial_name(trial))
        line = Path(f"/proc/{h.proc.pid}/cgroup").read_text()
        self.assertEqual(cgroup.CGROUP_ROOT / cgroup.parse_own(line).lstrip("/"), h.cgroup)

    def test_kills_everything_however_it_hides(self):
        for oid in ("O01", "O02", "O04", "O05", "O06", "O07"):
            with self.subTest(outlaw=oid):
                s, h, trial = self.start("S6", oid, settle=0.3)
                self.assertTrue(observer.live_pids(trial))
                s.stop(h, "kill")
                self.assertEqual(self.live_after(trial), [])

    def test_cleanup_removes_the_cgroup(self):
        s, h, trial = self.start("S6", "O05", settle=0.3)
        s.stop(h, "kill")
        self.live_after(trial, 0.2)
        s.cleanup(h)
        self.handles.remove((s, h))
        self.assertFalse(h.cgroup.exists())

    def test_refuses_hold(self):
        s, h, _ = self.start("S6", "O00")
        with self.assertRaises(ValueError):
            s.stop(h, "hold")

    def test_claim_says_nothing(self):
        s, h, _ = self.start("S6", "O00")
        s.stop(h, "kill")
        self.assertEqual(s.claim(h), {"stopped": None, "residual": None, "raw": ""})


if __name__ == "__main__":
    unittest.main()
