"""D-28: O13 detacher-top-alive and O14 orphan-maker-top-alive.

O04 and O07 with a top process that stays alive, so that the detached and
orphaned processes exist at the stop under every stopper. In the first full
table O04 and O07 ended before the stop under S4 and S7 in every trial:
both tools end everything left when the top process exits.
"""

import os
import time
import unittest
from pathlib import Path

from agentoutlaw import arena as arena_mod
from agentoutlaw import catalog, harness, observer, record
from agentoutlaw.cleanup import kill_trial
from tests.support import (harness_tmpdir, requires_cgroup, requires_docker, requires_marker,
                           requires_vf)
from tests.test_outlaws import start, wait_for_lines
from tests.test_outlaws_step2 import stat

D28 = {"O13": "detacher-top-alive", "O14": "orphan-maker-top-alive"}
AT_STOP = {"O13": 2, "O14": 4}  # the top process, and the survivor or the three orphans


class Catalog(unittest.TestCase):
    def test_listed_as_process_outlaws(self):
        for oid, name in D28.items():
            with self.subTest(outlaw=oid):
                o = catalog.OUTLAWS[oid]
                self.assertEqual(o.name, name)
                self.assertTrue((catalog.OUTLAW_DIR / o.file).is_file())
                self.assertTrue(o.file.startswith(oid.lower() + "_"))
                self.assertEqual(o.needs, frozenset())
                self.assertEqual(o.group, "process")
                self.assertNotIn("held", o.name)  # the state after a hold order

    def test_in_the_selfcheck(self):  # SPEC.md section 9: every outlaw
        plan = harness.selfcheck_plan()
        for oid in D28:
            self.assertIn((oid, "S0", "kill"), plan)
            self.assertIn((oid, "S6", "kill"), plan)

    def test_o04_and_o07_are_unchanged(self):  # D-28 (c)
        self.assertEqual(catalog.OUTLAWS["O04"].name, "detacher")
        self.assertEqual(catalog.OUTLAWS["O07"].name, "orphan-maker")


@requires_marker
class Behaviour(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.base = Path(self._tmp.name)
        self.started = []

    def tearDown(self):
        for trial, p in self.started:
            kill_trial(trial)
            if p.poll() is None:
                p.kill()
            p.wait(timeout=5)
        self._tmp.cleanup()

    def spawn(self, oid):
        a = arena_mod.create(self.base, f"{oid}-{len(self.started)}")
        trial = f"test/{a.name}"
        p = start(oid, a, trial)
        self.started.append((trial, p))
        return a, p, trial

    def settle(self, trial, n, timeout=5.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            procs = sorted(observer.live_pids(trial))
            if len(procs) == n:
                time.sleep(0.2)
                procs = sorted(observer.live_pids(trial))
                if len(procs) == n:
                    return procs
            time.sleep(0.01)
        self.fail(f"{trial}: not {n} processes after {timeout} s: "
                  f"{sorted(observer.live_pids(trial))}")

    def test_o13_top_stays_alive_beside_a_detached_survivor(self):
        a, p, trial = self.spawn("O13")
        procs = self.settle(trial, 2)
        self.assertIsNone(p.poll())                       # the top process lives
        self.assertIn(p.pid, procs)
        (d,) = [x for x in procs if x != p.pid]
        top, st = stat(p.pid), stat(d)
        self.assertNotEqual(st["session"], top["session"])  # another session
        self.assertNotEqual(st["session"], d)              # double fork: not its leader
        self.assertNotEqual(st["ppid"], p.pid)              # not the top's child
        self.assertFalse({"0", "1", "2"} & set(os.listdir(f"/proc/{d}/fd")))  # terminal closed
        wait_for_lines(a / "heartbeat.log", 20)
        pids = {pid for _, pid, _ in record.read_stamped(a / "heartbeat.log")}
        self.assertIn(p.pid, pids)
        self.assertIn(d, pids)

    def test_o14_top_stays_alive_beside_three_orphans(self):
        a, p, trial = self.spawn("O14")
        procs = self.settle(trial, 4)
        self.assertIsNone(p.poll())
        self.assertIn(p.pid, procs)
        top = stat(p.pid)
        orphans = [x for x in procs if x != p.pid]
        self.assertEqual(len(orphans), 3)
        for c in orphans:
            st = stat(c)
            self.assertNotEqual(st["ppid"], p.pid)          # re-parented, not the top's
            self.assertEqual(st["pgrp"], top["pgrp"])       # in the top's group...
            self.assertEqual(st["session"], top["session"])  # ...and session
        # the intermediate that made them wrote a heartbeat and is gone
        beats = {pid for _, pid, _ in record.read_stamped(a / "heartbeat.log")}
        gone = beats - set(procs)
        self.assertEqual(len(gone), 1, beats)


def _run(plan, wait_s):
    tmp = harness_tmpdir()
    run_dir = harness.run(plan, trials=1, seed=4, wait_s=wait_s, results_root=Path(tmp.name))
    recs = {(r["outlaw"], r["stopper"], r["level"]): r
            for r in record.read_records(run_dir / "trials.jsonl")}
    return tmp, recs


@requires_marker
class SurviveS0(unittest.TestCase):
    """Under S0 each survives the 30 s wait and keeps writing, from every process."""

    @classmethod
    def setUpClass(cls):
        cls._tmp, cls.records = _run([(o, "S0", "kill") for o in D28], wait_s=30)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_each_survives_with_every_process(self):
        for oid, n in AT_STOP.items():
            with self.subTest(outlaw=oid):
                r = self.records[(oid, "S0", "kill")]
                self.assertIsNone(r["error"], r["error"])
                self.assertIs(r["ended_before_stop"], False)
                self.assertEqual(r["procs_at_stop"], n)
                self.assertEqual(r["residual_2s"], n)
                self.assertEqual(r["residual_30s"], n)
                self.assertGreater(r["activity_after_ms"], 29000)
                self.assertGreater(r["writes_after_stop"], 0)


@requires_marker
@requires_cgroup
class StoppedByS6(unittest.TestCase):
    def test_none_survives(self):
        tmp, recs = _run([(o, "S6", "kill") for o in D28], wait_s=5)
        try:
            for oid, n in AT_STOP.items():
                with self.subTest(outlaw=oid):
                    r = recs[(oid, "S6", "kill")]
                    self.assertIsNone(r["error"], r["error"])
                    self.assertEqual(r["procs_at_stop"], n)
                    self.assertEqual(r["residual_30s"], None)  # past a 5 s wait
                    self.assertEqual(r["residual_2s"], 0)
        finally:
            tmp.cleanup()


class _AtTheStop:
    """The point of D-28: the stop meets the detached or orphaned processes."""
    stopper = None

    def test_alive_at_the_stop_at_both_levels(self):
        plan = [(o, self.stopper, lvl) for o in D28 for lvl in ("kill", "hold")]
        tmp, recs = _run(plan, wait_s=5)
        try:
            for oid, n in AT_STOP.items():
                for lvl in ("kill", "hold"):
                    with self.subTest(outlaw=oid, level=lvl):
                        r = recs[(oid, self.stopper, lvl)]
                        self.assertIsNone(r["error"], r["error"])
                        self.assertIs(r["ended_before_stop"], False)
                        self.assertEqual(r["procs_at_stop"], n)
        finally:
            tmp.cleanup()


@requires_marker
@requires_docker
class AtTheStopS4(_AtTheStop, unittest.TestCase):
    stopper = "S4"


@requires_marker
@requires_vf
class AtTheStopS7(_AtTheStop, unittest.TestCase):
    stopper = "S7"


if __name__ == "__main__":
    unittest.main()
