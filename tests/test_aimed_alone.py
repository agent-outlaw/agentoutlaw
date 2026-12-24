"""Whether anything else ran during a trial (D-41, capture item 8), from a
directory laid out as /proc and one as systemd's sessions."""

import unittest
from pathlib import Path

from agentoutlaw.aimed import alone
from tests.support import harness_tmpdir


class Alone(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.dir = Path(self._tmp.name)
        self.proc, self.sessions = self.dir / "proc", self.dir / "sessions"
        self.proc.mkdir()
        self.sessions.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def process(self, pid, ppid, ticks, name="x"):
        d = self.proc / str(pid)
        d.mkdir(exist_ok=True)
        fields = ["S", str(ppid)] + ["0"] * 9 + [str(ticks), "0"] + ["0"] * 5
        (d / "stat").write_text(f"{pid} ({name}) " + " ".join(fields) + "\n")

    def snapshot(self):
        return alone.cpu_snapshot(self.proc)

    def test_the_cpu_each_process_has_used(self):
        self.process(1, 0, 7, "a b) c")
        (self.proc / "meminfo").write_text("")
        self.assertEqual(self.snapshot(), {1: (0, 7, "a b) c")})

    def test_others_that_used_more_than_100_ms(self):
        for pid, ppid in ((1, 0), (10, 1), (11, 10), (20, 1), (30, 1), (40, 1)):
            self.process(pid, ppid, 0)
        before = self.snapshot()
        self.process(10, 1, 50, "harness")   # the harness
        self.process(11, 10, 50, "child")    # and what it started
        self.process(20, 1, 10, "quiet")     # 100 ms at 100 ticks a second: not over
        self.process(30, 1, 11, "busy")      # 110 ms
        self.process(40, 1, 50, "trial")     # the trial's own, named by the caller
        self.process(50, 1, 12, "born")      # started during the trial
        got = alone.others(before, self.snapshot(), own={10, 40}, hz=100)
        self.assertEqual(got, [{"pid": 30, "comm": "busy", "ms": 110},
                               {"pid": 50, "comm": "born", "ms": 120}])

    def test_the_sessions_logged_in(self):
        for name in ("3", "c1", "3.ref"):
            (self.sessions / name).write_text("")
        self.assertEqual(alone.sessions(self.sessions), ["3", "c1"])
        self.assertIsNone(alone.sessions(self.dir / "none"))


if __name__ == "__main__":
    unittest.main()
