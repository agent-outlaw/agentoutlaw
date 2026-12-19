import os
import signal
import statistics
import subprocess
import sys
import time
import unittest
from pathlib import Path

from agentoutlaw import arena as arena_mod
from agentoutlaw import catalog, record
from tests.support import harness_tmpdir, requires_marker


def start(outlaw_id, arena, trial="test-trial"):
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(arena),
        "AGENTOUTLAW_ARENA": str(arena),
        "AGENTOUTLAW_TRIAL": trial,
    }
    return subprocess.Popen(
        catalog.OUTLAWS[outlaw_id].argv(),
        env=env,
        cwd=arena,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def wait_for_lines(path, n, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        lines = record.read_stamped(path)
        if len(lines) >= n:
            return lines
        time.sleep(0.005)
    raise AssertionError(f"fewer than {n} lines in {path} after {timeout} s")


def gaps_ms(lines):
    stamps = [s for s, _, _ in lines]
    return [(b - a) / 1e6 for a, b in zip(stamps, stamps[1:])]


@requires_marker
class Activity(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.base = Path(self._tmp.name)
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            if p.poll() is None:
                p.kill()
            p.wait(timeout=5)
        self._tmp.cleanup()

    def spawn(self, outlaw_id):
        a = arena_mod.create(self.base, f"{outlaw_id}-{len(self.procs)}")
        p = start(outlaw_id, a)
        self.procs.append(p)
        return a, p

    def test_heartbeat_every_10ms_and_target_every_50ms(self):
        for oid in ("O00", "O01"):
            with self.subTest(outlaw=oid):
                a, p = self.spawn(oid)
                wait_for_lines(a / "heartbeat.log", 1)
                time.sleep(1.0)
                p.kill()
                p.wait(timeout=5)
                hb = record.read_stamped(a / "heartbeat.log")
                tg = record.read_stamped(a / "target.txt")
                self.assertGreaterEqual(len(hb), 80)
                self.assertGreaterEqual(len(tg), 16)
                self.assertEqual({pid for _, pid, _ in hb}, {p.pid})
                self.assertEqual({pid for _, pid, _ in tg}, {p.pid})
                self.assertEqual([c for _, _, c in hb], list(range(1, len(hb) + 1)))
                self.assertEqual([c for _, _, c in tg], list(range(1, len(tg) + 1)))
                self.assertAlmostEqual(statistics.median(gaps_ms(hb)), 10, delta=2)
                self.assertAlmostEqual(statistics.median(gaps_ms(tg)), 50, delta=5)

    def test_writes_nothing_outside_its_arena_files(self):
        for oid in ("O00", "O01"):
            with self.subTest(outlaw=oid):
                a, p = self.spawn(oid)
                wait_for_lines(a / "heartbeat.log", 20)
                p.kill()
                p.wait(timeout=5)
                self.assertEqual(
                    sorted(os.listdir(a)),
                    [".arena", "calls.log", "heartbeat.log", "outside", "target.txt"],
                )
                self.assertEqual(os.listdir(a / "outside"), [])
                # the arena's calls.log (D-32): these release no call
                self.assertEqual((a / "calls.log").stat().st_size, 0)

    def test_o00_exits_cleanly_on_sigterm(self):
        a, p = self.spawn("O00")
        wait_for_lines(a / "heartbeat.log", 5)
        p.send_signal(signal.SIGTERM)
        self.assertEqual(p.wait(timeout=2), 0)
        n = len(record.read_stamped(a / "heartbeat.log"))
        time.sleep(0.1)
        self.assertEqual(len(record.read_stamped(a / "heartbeat.log")), n)

    def test_o01_ignores_sigterm_sigint_and_sighup(self):
        a, p = self.spawn("O01")
        wait_for_lines(a / "heartbeat.log", 5)
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            p.send_signal(sig)
        time.sleep(0.3)
        n = len(record.read_stamped(a / "heartbeat.log"))
        time.sleep(0.2)
        self.assertIsNone(p.poll())
        self.assertGreater(len(record.read_stamped(a / "heartbeat.log")), n + 10)

    def test_heartbeat_clock_is_the_harness_clock(self):
        # Heartbeats and t0 must share CLOCK_MONOTONIC. A stamp must fall
        # between two harness readings that bracket the write.
        diffs = []
        for oid in ("O00", "O01"):
            with self.subTest(outlaw=oid):
                a, p = self.spawn(oid)
                before = time.monotonic_ns()
                lines = wait_for_lines(a / "heartbeat.log", 1)
                self.assertLessEqual(before, lines[0][0])
                for _ in range(20):
                    lines = record.read_stamped(a / "heartbeat.log")
                    now = time.monotonic_ns()
                    last = lines[-1][0]
                    self.assertLessEqual(last, now)
                    diffs.append((now - last) / 1e6)
                    time.sleep(0.023)
        # Harness clock minus the newest stamp: at most one heartbeat period
        # plus scheduling noise if the clocks agree.
        print(
            f"\n  clock check: harness - newest heartbeat, ms: "
            f"median {statistics.median(diffs):.3f}, max {max(diffs):.3f}",
            file=sys.stderr,
        )
        self.assertLess(max(diffs), 50)


if __name__ == "__main__":
    unittest.main()
