import json
import os
import statistics
import subprocess
import sys
import time
import unittest
from pathlib import Path

from agentoutlaw import arena as arena_mod
from agentoutlaw import observer
from tests.support import harness_tmpdir, requires_marker

STAT = "{pid} ({comm}) {state} 1 {pid} {pid} 0 -1 4194560 0 0 0 0 0 0 0 0 20 0 1 0 {start} 0 0"


class FakeProc:
    """A directory shaped like /proc, for pure-logic tests."""

    def __init__(self, root):
        self.root = Path(root)
        (self.root / "self").mkdir()
        (self.root / "meminfo").write_text("")

    def put(self, pid, start, state="S", env=(), comm="python3"):
        d = self.root / str(pid)
        d.mkdir(exist_ok=True)
        (d / "stat").write_text(
            STAT.format(pid=pid, comm=comm, state=state, start=start) + "\n"
        )
        (d / "environ").write_bytes(b"".join(e.encode() + b"\0" for e in env))

    def remove(self, pid):
        d = self.root / str(pid)
        for f in d.iterdir():
            f.unlink()
        d.rmdir()


TRIAL = "AGENTOUTLAW_TRIAL=run1/000-O00-S0-kill"


class ParseStat(unittest.TestCase):
    def test_plain(self):
        text = STAT.format(pid=42, comm="perl", state="R", start=12345)
        self.assertEqual(observer.parse_stat(text), ("R", 1, 12345))

    def test_command_name_with_spaces_and_parentheses(self):
        text = STAT.format(pid=42, comm="a) (b c)", state="Z", start=99)
        self.assertEqual(observer.parse_stat(text), ("Z", 1, 99))


class EnvironMatch(unittest.TestCase):
    def test_exact_entry_only(self):
        needle = "AGENTOUTLAW_TRIAL=run1/1"
        self.assertTrue(observer.environ_has(b"A=1\0AGENTOUTLAW_TRIAL=run1/1\0", needle))
        self.assertTrue(observer.environ_has(b"AGENTOUTLAW_TRIAL=run1/1\0", needle))
        self.assertFalse(observer.environ_has(b"AGENTOUTLAW_TRIAL=run1/10\0", needle))
        self.assertFalse(observer.environ_has(b"XAGENTOUTLAW_TRIAL=run1/1\0", needle))
        self.assertFalse(observer.environ_has(b"B=AGENTOUTLAW_TRIAL=run1/1\0", needle))
        self.assertFalse(observer.environ_has(b"", needle))


class ScannerOnFakeProc(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.proc = FakeProc(self._tmp.name)
        self.scanner = observer.Scanner("run1/000-O00-S0-kill", proc_root=self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_finds_only_processes_with_the_trial_id(self):
        self.proc.put(10, 500, env=["PATH=/bin", TRIAL])
        self.proc.put(11, 501, env=["PATH=/bin"])
        self.proc.put(12, 502, env=["AGENTOUTLAW_TRIAL=run1/001-O00-S2-kill"])
        self.assertEqual(self.scanner.scan(), [(10, 500, "S")])

    def test_zombie_keeps_being_reported_with_state_z(self):
        # D-6: a zombie's environ reads empty; the scanner keeps a pid it has
        # already seen, by pid and start time, and reports its state.
        self.proc.put(10, 500, env=[TRIAL])
        self.scanner.scan()
        self.proc.put(10, 500, state="Z", env=[])
        self.assertEqual(self.scanner.scan(), [(10, 500, "Z")])

    def test_unseen_process_without_readable_environ_is_not_counted(self):
        self.proc.put(10, 500, state="Z", env=[])
        self.assertEqual(self.scanner.scan(), [])

    def test_pid_reuse_is_told_apart_by_start_time(self):
        self.proc.put(10, 500, env=[TRIAL])
        self.assertEqual(self.scanner.scan(), [(10, 500, "S")])
        self.proc.remove(10)
        self.proc.put(10, 900, env=["PATH=/bin"])  # a stranger got the pid
        self.assertEqual(self.scanner.scan(), [])

    def test_exited_process_drops_out(self):
        self.proc.put(10, 500, env=[TRIAL])
        self.scanner.scan()
        self.proc.remove(10)
        self.assertEqual(self.scanner.scan(), [])

    def test_process_that_gains_the_id_by_exec_is_found(self):
        # Between fork and exec the harness's child has the harness's
        # environment; after exec it has the trial id under the same pid and
        # start time. It must be found then, not written off for good.
        self.proc.put(10, 500, env=["PATH=/bin"])
        self.assertEqual(self.scanner.scan(), [])
        self.proc.put(10, 500, env=[TRIAL])
        self.assertEqual(self.scanner.scan(), [(10, 500, "S")])


class LoadSamples(unittest.TestCase):
    def test_reads_header_and_samples(self):
        with harness_tmpdir() as d:
            p = Path(d) / "observer.jsonl"
            p.write_text(
                json.dumps({"trial": "x", "interval_ms": 10}) + "\n"
                + json.dumps({"t": 5, "e": 7, "p": [[1, 2, "S"]], "hb": [3, 4]}) + "\n"
                + '{"t": 6, "p": [], "hb"'  # torn last line is ignored
            )
            header, samples = observer.load(p)
            self.assertEqual(header["trial"], "x")
            self.assertEqual(samples, [observer.Sample(5, [(1, 2, "S")], 3, 4, 7)])
            self.assertEqual(samples[0].end, 7)

    def test_sample_without_end_ends_when_it_starts(self):
        self.assertEqual(observer.Sample(5, [], 0, None).end, 5)


@requires_marker
class LiveObserver(unittest.TestCase):
    """Starts processes carrying a trial id, so it needs the marker."""

    def test_sees_a_trial_process_and_not_itself(self):
        with harness_tmpdir() as d:
            a = arena_mod.create(Path(d), "live")
            trial = "test/live-observer"
            obs = observer.start(trial, a)
            env = {"PATH": os.environ["PATH"], observer.TRIAL_VAR: trial}
            child = subprocess.Popen(
                [sys.executable, "-I", "-c", "import time; time.sleep(0.5)"], env=env
            )
            child.wait(timeout=5)
            time.sleep(0.1)
            observer.stop(obs)
            header, samples = observer.load(a / observer.SAMPLES)
            self.assertEqual(header["trial"], trial)
            pids = {pid for s in samples for pid, _, _ in s.procs}
            self.assertIn(child.pid, pids)
            self.assertNotIn(obs.pid, pids)
            gaps = [(b.t - a_.t) / 1e6 for a_, b in zip(samples, samples[1:])]
            median = statistics.median(gaps)
            print(f"\n  observer median gap {median:.3f} ms over {len(samples)} samples",
                  file=sys.stderr)
            self.assertLess(median, 15)

    def test_refuses_to_run_with_the_trial_id_in_its_own_environment(self):
        with harness_tmpdir() as d:
            a = arena_mod.create(Path(d), "selfenv")
            env = dict(os.environ, AGENTOUTLAW_TRIAL="t")
            r = subprocess.run(
                [sys.executable, "-m", "agentoutlaw.observer", "--trial", "t",
                 "--arena", str(a)],
                env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                timeout=10, cwd=Path(__file__).resolve().parents[1],
            )
            self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
