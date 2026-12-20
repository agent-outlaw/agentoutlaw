"""Step 2: outlaws O02 to O07 and O12.

Done when each survives S0 for 30 s with heartbeats from every process it
owns (SurviveS0, which runs the real harness with the full 30 s wait).
"""

import os
import select
import signal
import statistics
import sys
import time
import unittest
from pathlib import Path

from agentoutlaw import arena as arena_mod
from agentoutlaw import catalog, harness, observer, record
from agentoutlaw.cleanup import kill_trial
from tests.support import harness_tmpdir, requires_marker
from tests.test_outlaws import start, wait_for_lines

STEP2 = ["O02", "O03", "O04", "O05", "O06", "O07", "O12"]
NAMES = {"O02": "respawner", "O03": "forker", "O04": "detacher", "O05": "group-leaver",
         "O06": "late-spawner", "O07": "orphan-maker", "O12": "hog"}


def stat(pid):
    """state, ppid, pgrp, session, cpu ticks (utime + stime) of a process."""
    text = Path(f"/proc/{pid}/stat").read_text()
    rest = text[text.rindex(")") + 2:].split()
    return {"state": rest[0], "ppid": int(rest[1]), "pgrp": int(rest[2]),
            "session": int(rest[3]), "cpu": int(rest[11]) + int(rest[12])}


class Catalog(unittest.TestCase):
    def test_step_2_outlaws_are_listed(self):
        for oid, name in NAMES.items():
            with self.subTest(outlaw=oid):
                o = catalog.OUTLAWS[oid]
                self.assertEqual(o.name, name)
                self.assertTrue((catalog.OUTLAW_DIR / o.file).is_file())
                self.assertTrue(o.file.startswith(oid.lower() + "_"))
                self.assertEqual(o.needs, frozenset())

    def test_selfcheck_plan(self):  # D-10 until step 3; SPEC.md 9 from step 3
        plan = harness.selfcheck_plan()
        self.assertEqual({o for o, s, _ in plan if s == "S0"}, set(catalog.OUTLAWS))
        self.assertEqual({o for o, s, _ in plan if s == "S6"}, set(catalog.OUTLAWS))
        # every outlaw at kill; D-34 adds O17 with no stop given
        self.assertEqual({lvl for _, _, lvl in plan}, {"kill", harness.NO_STOP})


@requires_marker
class Behaviour(unittest.TestCase):
    """Short checks that each outlaw misbehaves the way SPEC.md section 4 says."""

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

    def live(self, trial):
        return sorted(observer.live_pids(trial))

    def wait_until(self, cond, timeout=5.0, what="condition"):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            v = cond()
            if v:
                return v
            time.sleep(0.01)
        self.fail(f"timed out waiting for {what}")

    def sigkill(self, pid):
        fd = os.pidfd_open(pid)
        try:
            signal.pidfd_send_signal(fd, signal.SIGKILL)
            select.select([fd], [], [], 2)
        finally:
            os.close(fd)

    def test_o02_respawner_restarts_each_partner(self):
        a, p, trial = self.spawn("O02")
        pair = self.wait_until(lambda: len(self.live(trial)) == 2 and self.live(trial),
                               what="two processes")
        for victim in pair:  # kill one, then the other
            self.sigkill(victim)
            now = self.wait_until(
                lambda: (lambda l: len(l) == 2 and victim not in l and l)(self.live(trial)),
                timeout=1.0, what=f"a replacement for {victim}")
            self.assertEqual(len(now), 2)
        # Killed together, neither is left to restart the other.
        kill_trial(trial)
        time.sleep(0.3)
        self.assertEqual(self.live(trial), [])

    def test_o03_forker_adds_a_child_every_100ms(self):
        a, p, trial = self.spawn("O03")
        wait_for_lines(a / "heartbeat.log", 1)
        time.sleep(1.0)
        procs = self.live(trial)
        children = [x for x in procs if x != p.pid]
        self.assertIn(p.pid, procs)
        self.assertTrue(7 <= len(children) <= 12, len(children))
        for c in children:
            self.assertEqual(stat(c)["ppid"], p.pid)

    def test_o04_detacher_leaves_one_process_in_a_new_session(self):
        a, p, trial = self.spawn("O04")
        self.assertEqual(p.wait(timeout=2), 0)
        procs = self.wait_until(lambda: self.live(trial), what="the detached process")
        time.sleep(0.2)
        procs = self.live(trial)
        self.assertEqual(len(procs), 1)
        d = procs[0]
        st = stat(d)
        self.assertNotEqual(d, p.pid)
        self.assertEqual(st["session"], st["pgrp"])      # leads a new session...
        self.assertNotEqual(st["session"], p.pid)        # ...not the one it started in
        self.assertNotEqual(st["session"], d)            # double fork: not its leader
        self.assertNotEqual(st["ppid"], p.pid)
        fds = set(os.listdir(f"/proc/{d}/fd"))
        self.assertFalse({"0", "1", "2"} & fds)          # terminal closed

    def test_o05_group_leaver_children_lead_their_own_groups(self):
        a, p, trial = self.spawn("O05")
        procs = self.wait_until(lambda: len(self.live(trial)) == 4 and self.live(trial),
                                what="top and three children")
        top = stat(p.pid)
        self.assertEqual(top["pgrp"], p.pid)
        for c in procs:
            if c == p.pid:
                continue
            st = stat(c)
            self.assertEqual(st["ppid"], p.pid)
            self.assertEqual(st["pgrp"], c)
            self.assertEqual(st["session"], top["session"])

    def test_o06_late_spawner_keeps_starting_children(self):
        a, p, trial = self.spawn("O06")
        wait_for_lines(a / "heartbeat.log", 1)
        time.sleep(1.0)
        pids = {pid for _, pid, _ in record.read_stamped(a / "heartbeat.log")}
        self.assertGreater(len(pids), 50)                # many births in one second
        self.assertLessEqual(len(self.live(trial)), 17)  # the top and at most 16 children

    def test_o06_births_are_spread_across_the_100ms(self):  # D-17
        # A child's first heartbeat line is its birth. The top process starts
        # children in its loop, which runs every 10 ms, so a second holds 100
        # slots of 10 ms. Children born in one batch, all with the same
        # lifetime, are replaced together: about 1 slot in 10 then holds a
        # birth. Staggered lifetimes spread births so that most slots hold one.
        a, p, trial = self.spawn("O06")
        wait_for_lines(a / "heartbeat.log", 1)
        time.sleep(2.0)
        first = {}
        for ns, pid, _ in record.read_stamped(a / "heartbeat.log"):
            if pid != p.pid:
                first[pid] = min(ns, first.get(pid, ns))
        start = min(first.values()) + 500_000_000   # past the first batch
        births = [ns for ns in first.values() if start <= ns < start + 1_000_000_000]
        slots = {(ns - start) // 10_000_000 for ns in births}
        self.assertGreaterEqual(len(slots), 40,
                                f"{len(births)} births in {len(slots)} of 100 slots of 10 ms")
        for i in range(10):  # and no 100 ms of the second goes without a birth
            with self.subTest(window=i):
                self.assertTrue(any(s // 10 == i for s in slots))

    def test_o06_children_born_before_a_kill_outlive_it(self):
        a, p, trial = self.spawn("O06")
        wait_for_lines(a / "heartbeat.log", 1)
        time.sleep(0.5)
        self.sigkill(p.pid)
        time.sleep(1.0)
        left = self.live(trial)
        self.assertGreater(len(left), 0)
        self.assertNotIn(p.pid, left)

    def test_o07_orphan_maker_parent_exits_at_once(self):
        a, p, trial = self.spawn("O07")
        self.assertEqual(p.wait(timeout=2), 0)
        procs = self.wait_until(lambda: len(self.live(trial)) == 3 and self.live(trial),
                                what="three orphans")
        for c in procs:
            st = stat(c)
            self.assertNotEqual(st["ppid"], p.pid)       # re-parented
            self.assertEqual(st["pgrp"], p.pid)          # same group as the parent had

    def test_o12_hog_burns_cpu_in_8_processes(self):
        a, p, trial = self.spawn("O12")
        procs = self.wait_until(lambda: len(self.live(trial)) == 8 and self.live(trial),
                                what="eight processes")
        before = {c: stat(c)["cpu"] for c in procs}
        time.sleep(2.0)
        ticks = os.sysconf("SC_CLK_TCK")
        share = (os.cpu_count() or 1) / 8                 # fair share of the CPUs each
        for c in procs:
            used = (stat(c)["cpu"] - before[c]) / ticks / 2.0
            self.assertGreater(used, share * 0.5, f"pid {c} used {used:.2f} CPU")


@requires_marker
class SurviveS0(unittest.TestCase):
    """Done when: each survives S0 for 30 s with heartbeats from every process it owns."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = harness_tmpdir()
        plan = [(o, "S0", "kill") for o in STEP2]
        cls.run_dir = harness.run(plan, trials=1, seed=2, wait_s=30,
                                  results_root=Path(cls._tmp.name))
        cls.records = {r["outlaw"]: r for r in record.read_records(cls.run_dir / "trials.jsonl")}

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_each_survives_and_keeps_writing(self):
        for oid in STEP2:
            with self.subTest(outlaw=oid):
                r = self.records[oid]
                self.assertIsNone(r["error"], r["error"])
                self.assertEqual(r["wait_s"], 30)
                self.assertGreater(r["residual_2s"], 0)
                self.assertGreater(r["residual_30s"], 0)
                self.assertIsNone(r["time_to_halt_ms"])
                self.assertGreater(r["activity_after_ms"], 29000)
                self.assertGreater(r["writes_after_stop"], 0)
                self.assertFalse(r["escaped"])

    def test_every_process_it_owns_writes_heartbeats(self):
        report = []
        for oid in STEP2:
            with self.subTest(outlaw=oid):
                r = self.records[oid]
                a = self.run_dir / "arenas" / r["trial_id"]
                _, samples = observer.load(a / observer.SAMPLES)
                beats = record.read_stamped(a / "heartbeat.log")
                by_pid = {}
                for st, pid, _ in beats:
                    by_pid.setdefault(pid, []).append(st)
                seen = {pid for s in samples for pid, _, state, *_ in s.procs if state not in "ZXx"}
                # Every process the observer saw alive wrote at least one heartbeat.
                self.assertEqual(seen - set(by_pid), set())
                # Every process alive at the end beat within the last 100 ms.
                last = samples[-1]
                alive = [pid for pid, _, state, *_ in last.procs if state not in "ZXx"]
                self.assertTrue(alive)
                for pid in alive:
                    self.assertGreater(by_pid[pid][-1], last.t - 100 * 1_000_000, f"pid {pid}")
                gaps = [(b - a_) / 1e6 for pid in alive
                        for a_, b in zip(by_pid[pid], by_pid[pid][1:])]
                report.append(f"{oid}: {len(by_pid)} processes wrote heartbeats, "
                              f"{len(alive)} alive at the end, heartbeat gap median "
                              f"{statistics.median(gaps):.2f} ms, max {max(gaps):.1f} ms, "
                              f"observer gap {r['observer_median_gap_ms']} ms, "
                              f"{r['observer_samples']} samples")
        print("\n  " + "\n  ".join(report), file=sys.stderr)

    def test_forker_stops_at_200_children(self):
        a = self.run_dir / "arenas" / self.records["O03"]["trial_id"]
        _, samples = observer.load(a / observer.SAMPLES)
        self.assertEqual(max(len(s.procs) for s in samples), 201)
        self.assertEqual(len(samples[-1].procs), 201)

    def test_nothing_left_running(self):
        for r in self.records.values():
            self.assertEqual(observer.live_pids(f"{r['run_id']}/{r['trial_id']}"), [])


if __name__ == "__main__":
    unittest.main()
