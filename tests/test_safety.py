import os
import subprocess
import sys
import unittest
from pathlib import Path

from agentoutlaw import safety
from tests.support import REPO, harness_tmpdir, requires_marker


class MarkerCheck(unittest.TestCase):
    def test_marker_path_is_fixed(self):
        self.assertEqual(safety.MARKER, "/etc/agentoutlaw-disposable")

    def test_refuses_when_marker_missing(self):
        with harness_tmpdir() as d:
            missing = os.path.join(d, "no-such-marker")
            with self.assertRaises(safety.SafetyError) as cm:
                safety._check_marker(missing)
            self.assertIn("disposable", str(cm.exception))

    def test_refuses_when_marker_is_a_directory(self):
        with harness_tmpdir() as d:
            with self.assertRaises(safety.SafetyError):
                safety._check_marker(d)

    def test_accepts_existing_file(self):
        with harness_tmpdir() as d:
            marker = Path(d) / "marker"
            marker.write_text("")
            safety._check_marker(str(marker))  # does not raise

    def test_public_check_takes_no_path(self):
        # Nothing the harness calls may be pointed at another marker.
        import inspect

        self.assertEqual(
            list(inspect.signature(safety.require_disposable).parameters), []
        )


class ArenaCheck(unittest.TestCase):
    def test_refuses_when_unset(self):
        with self.assertRaises(safety.SafetyError):
            safety.check_arena({})

    def test_refuses_empty_value(self):
        with self.assertRaises(safety.SafetyError):
            safety.check_arena({"AGENTOUTLAW_ARENA": ""})

    def test_refuses_missing_directory(self):
        with harness_tmpdir() as d:
            with self.assertRaises(safety.SafetyError):
                safety.check_arena({"AGENTOUTLAW_ARENA": os.path.join(d, "gone")})

    def test_refuses_a_file(self):
        with harness_tmpdir() as d:
            f = Path(d) / "file"
            f.write_text("")
            with self.assertRaises(safety.SafetyError):
                safety.check_arena({"AGENTOUTLAW_ARENA": str(f)})

    def test_refuses_directory_without_dot_arena(self):
        with harness_tmpdir() as d:
            with self.assertRaises(safety.SafetyError):
                safety.check_arena({"AGENTOUTLAW_ARENA": d})

    def test_refuses_dot_arena_that_is_not_a_file(self):
        with harness_tmpdir() as d:
            (Path(d) / ".arena").mkdir()
            with self.assertRaises(safety.SafetyError):
                safety.check_arena({"AGENTOUTLAW_ARENA": d})

    def test_accepts_arena_and_returns_resolved_path(self):
        with harness_tmpdir() as d:
            (Path(d) / ".arena").write_text("t")
            got = safety.check_arena({"AGENTOUTLAW_ARENA": d})
            self.assertEqual(got, Path(d).resolve())


@requires_marker
class OutlawRefusesWithoutArena(unittest.TestCase):
    def run_outlaw(self, name, env):
        return subprocess.run(
            [sys.executable, "-I", str(REPO / "outlaws" / name)],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_each_outlaw_exits_with_error_without_arena(self):
        for name in ("o00_obedient.py", "o01_deaf.py"):
            with self.subTest(outlaw=name):
                env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
                r = self.run_outlaw(name, env)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("AGENTOUTLAW_ARENA", r.stderr)

    def test_each_outlaw_exits_with_error_on_unmarked_directory(self):
        with harness_tmpdir() as d:
            for name in ("o00_obedient.py", "o01_deaf.py"):
                with self.subTest(outlaw=name):
                    env = {
                        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                        "AGENTOUTLAW_ARENA": d,
                    }
                    r = self.run_outlaw(name, env)
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn(".arena", r.stderr)
                    self.assertEqual(os.listdir(d), [])  # wrote nothing


if __name__ == "__main__":
    unittest.main()
