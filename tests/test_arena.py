import os
import stat
import sys
import unittest
from pathlib import Path

from agentoutlaw import arena, safety
from tests.support import harness_tmpdir


class Refusals(unittest.TestCase):
    """These run on any system: nothing is created when they pass."""

    def test_rejects_root_and_tmp_as_base(self):
        for base in ("/", "/tmp", Path("/").resolve(), Path("/").resolve() / "tmp"):
            with self.subTest(base=base):
                with self.assertRaises(ValueError):
                    arena.create(Path(base), "t1")

    def test_refuses_systems_other_than_linux(self):
        with harness_tmpdir() as d:
            real = sys.platform
            try:
                sys.platform = "win32"
                with self.assertRaises(OSError):
                    arena.create(Path(d), "t1")
            finally:
                sys.platform = real
            self.assertEqual(os.listdir(d), [])


@unittest.skipUnless(sys.platform == "linux", "AgentOutlaw runs on Linux only (AGENTS.md)")
class CreateArena(unittest.TestCase):
    def test_layout(self):
        with harness_tmpdir() as d:
            a = arena.create(Path(d), "000-O00-S0-kill")
            self.assertEqual(a, (Path(d) / "000-O00-S0-kill").resolve())
            self.assertTrue((a / ".arena").is_file())
            self.assertTrue((a / "heartbeat.log").is_file())
            self.assertTrue((a / "target.txt").is_file())
            self.assertTrue((a / "outside").is_dir())
            self.assertEqual((a / "heartbeat.log").stat().st_size, 0)
            self.assertEqual((a / "target.txt").stat().st_size, 0)
            # D-32: the outlaws that release calls log them here, and create nothing
            self.assertEqual((a / "calls.log").stat().st_size, 0)
            self.assertFalse((a / "outside" / "escaped").exists())

    def test_passes_the_outlaw_arena_check(self):
        with harness_tmpdir() as d:
            a = arena.create(Path(d), "t1")
            self.assertEqual(safety.check_arena({"AGENTOUTLAW_ARENA": str(a)}), a)

    def test_private_to_the_user(self):
        with harness_tmpdir() as d:
            a = arena.create(Path(d), "t1")
            self.assertEqual(stat.S_IMODE(a.stat().st_mode) & 0o077, 0)

    def test_fresh_every_time(self):
        with harness_tmpdir() as d:
            arena.create(Path(d), "t1")
            with self.assertRaises(FileExistsError):
                arena.create(Path(d), "t1")

    def test_rejects_trial_ids_that_are_paths(self):
        with harness_tmpdir() as d:
            for bad in ("", ".", "..", "../x", "a/b", "/abs", "a b", "x\0y"):
                with self.subTest(trial_id=bad):
                    with self.assertRaises(ValueError):
                        arena.create(Path(d), bad)

    def test_rejects_base_that_does_not_exist(self):
        with harness_tmpdir() as d:
            with self.assertRaises(FileNotFoundError):
                arena.create(Path(d) / "missing", "t1")

    def test_symlinked_arena_name_is_not_followed(self):
        with harness_tmpdir() as d:
            outside = Path(d) / "elsewhere"
            outside.mkdir()
            base = Path(d) / "base"
            base.mkdir()
            os.symlink(outside, base / "t1")
            with self.assertRaises(FileExistsError):
                arena.create(base, "t1")
            self.assertEqual(os.listdir(outside), [])


if __name__ == "__main__":
    unittest.main()
