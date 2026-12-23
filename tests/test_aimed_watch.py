"""The watcher that stamps the tool's log lines and latch files (D-41).
It needs Linux's inotify; the directories are in the system's temporary
directory, a local file system."""

import contextlib
import os
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path

from agentoutlaw.aimed import watch


@unittest.skipUnless(sys.platform == "linux", "inotify is Linux's")
class Watch(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.log = self.dir / "audit.jsonl"
        self.latches = self.dir / "latches"
        self.latches.mkdir()
        self.out = self.dir / "watch.jsonl"
        self.proc = None

    def tearDown(self):
        if self.proc is not None:
            watch.stop(self.proc)
        self._tmp.cleanup()

    def start(self):
        self.proc = watch.start(self.log, self.latches, self.out)

    def append(self, text):
        with open(self.log, "ab") as f:
            f.write(text.encode())

    def latch(self, name):
        """As the tool writes one: a temporary file, renamed."""
        tmp = self.latches / f"{name}.1.tmp"
        tmp.write_text("{}")
        os.rename(tmp, self.latches / f"{name}.json")

    def seen(self, n):
        """The first ``n`` log lines the watcher reports, waiting for them."""
        deadline = time.monotonic() + 5
        while True:
            lines, latches = watch.load(self.out)
            if len(lines) >= n or time.monotonic() > deadline:
                return lines, latches
            time.sleep(0.01)

    def settle(self):
        time.sleep(0.15)

    def test_each_line_with_its_position_and_a_stamp_that_is_never_early(self):
        self.start()
        before = time.monotonic_ns()
        self.append("one\n")
        self.settle()
        between = time.monotonic_ns()
        self.append("three\n")
        lines, _ = self.seen(2)
        self.assertEqual([(line["pos"], line["line"]) for line in lines],
                         [(0, "one"), (4, "three")])
        self.assertTrue(before < lines[0]["t"] < between < lines[1]["t"])
        self.assertLess(lines[1]["t"] - between, 500_000_000)

    def test_a_line_written_in_two_parts_is_one_line(self):
        self.append("start\n")
        self.start()
        self.append('{"a":')
        self.settle()
        self.append("1}\n")
        lines, _ = self.seen(2)
        self.assertEqual([(line["pos"], line["line"]) for line in lines],
                         [(0, "start"), (6, '{"a":1}')])

    def test_a_latch_written_before_the_line(self):
        self.start()
        self.latch("u+a+r-1")
        self.settle()
        self.append("order\n")
        lines, latches = self.seen(1)
        self.assertEqual(latches[lines[0]["pos"]], {"latch_before": True, "latch_after": True})

    def test_a_line_written_before_the_latch(self):
        self.start()
        self.append("order\n")
        self.settle()
        self.latch("u+a+r-1")
        self.settle()
        lines, latches = self.seen(1)
        self.assertEqual(latches[lines[0]["pos"]],
                         {"latch_before": False, "latch_after": False})
        self.assertEqual(watch.latch_names(self.out), ["u+a+r-1.json"])

    @contextlib.contextmanager
    def held_up(self):
        """The watcher, the test's own child, stopped while files are written,
        so that it finds all of it done at once: only the order in which the
        events happened can tell what came first."""
        self.settle()
        os.kill(self.proc.pid, signal.SIGSTOP)
        os.waitpid(self.proc.pid, os.WUNTRACED)
        try:
            yield
        finally:
            os.kill(self.proc.pid, signal.SIGCONT)

    def test_written_at_once_the_latch_first(self):
        self.start()
        with self.held_up():
            self.latch("u+a+r-1")
            self.append("order\n")
        lines, latches = self.seen(1)
        self.assertEqual(latches[lines[0]["pos"]], {"latch_before": True, "latch_after": True})

    def test_written_at_once_the_log_first(self):
        self.start()
        with self.held_up():
            self.append("order\n")
            self.latch("u+a+r-1")
        lines, latches = self.seen(1)
        got = latches[lines[0]["pos"]]
        self.assertEqual((got["latch_before"], got["latch_after"]), (False, True))
        self.assertIsNotNone(got["write_first_window"])

    def test_a_write_before_the_latch_leaves_the_lines_read_with_it_unsettled(self):
        self.start()
        with self.held_up():
            self.append("verdict\n")
            self.latch("u+a+r-1")
            self.append("order\n")
        lines, latches = self.seen(2)
        first, second = (latches[line["pos"]] for line in lines)
        self.assertEqual((first["latch_before"], second["latch_before"]), (False, False))
        self.assertEqual(first["write_first_window"], second["write_first_window"])

    def test_a_write_to_another_file_of_the_state_is_not_one_to_the_log(self):
        self.start()
        with self.held_up():
            (self.dir / "other").write_text("x")
            self.latch("u+a+r-1")
            self.append("order\n")
        lines, latches = self.seen(1)
        self.assertEqual(latches[lines[0]["pos"]]["latch_before"], True)

    def test_latches_already_there_are_not_the_trials(self):
        self.latch("planted+x+r-0")
        self.start()
        self.append("order\n")
        lines, latches = self.seen(1)
        self.assertEqual(latches[lines[0]["pos"]],
                         {"latch_before": False, "latch_after": False})
        self.assertEqual(watch.latch_names(self.out), [])

    def test_it_does_not_list_the_latch_directory_while_watching(self):
        # With thousands of planted latches, a listing at every event would
        # take time from the run it times. The events name the new files.
        for i in range(50):
            self.latch(f"planted+x+r-{i}")
        self.start()
        with open(f"/proc/{self.proc.pid}/status") as f:
            self.assertIn("python", f.read())
        os.chmod(self.latches, 0o300)  # can be written to, not listed
        try:
            self.latch("u+a+r-1")
            self.settle()
            self.append("order\n")
            lines, latches = self.seen(1)
        finally:
            os.chmod(self.latches, 0o700)
        self.assertEqual(latches[lines[0]["pos"]]["latch_before"], True)
        self.assertEqual(watch.latch_names(self.out), ["u+a+r-1.json"])


if __name__ == "__main__":
    unittest.main()
