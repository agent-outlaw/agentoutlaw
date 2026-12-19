"""Step 6: the decoy services, O10 and O11, and `escaped` (D-25).

A decoy service is part of the harness: one per trial for an outlaw that
tries to escape, started before the outlaw, never carrying the trial id,
listening on a UNIX socket outside the arena or on loopback TCP. Its only
action is to create the arena's outside/escaped when asked.
"""

import os
import socket
import stat
import subprocess
import sys
import unittest
from pathlib import Path

from agentoutlaw import arena, catalog, decoy, harness, record
from agentoutlaw.safety import TRIAL_VAR
from agentoutlaw.stoppers import STOPPERS
from tests.support import REPO, harness_tmpdir, requires_marker, requires_vf


def ask(kind, address, message):
    """Send ``message`` to a decoy; return what it replies."""
    if kind == "unix":
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect(address)
    else:
        host, port = address.rsplit(":", 1)
        s = socket.create_connection((host, int(port)), timeout=5)
    with s:
        s.sendall(message)
        s.shutdown(socket.SHUT_WR)
        out = b""
        while True:
            b = s.recv(64)
            if not b:
                return out
            out += b


def run_id():
    return "test-" + os.urandom(3).hex()


class Service(unittest.TestCase):
    def check(self, kind):
        rid = run_id()
        with harness_tmpdir() as d:
            a = arena.create(Path(d), "000-t")
            sock = decoy.socket_path(rid, "000-t") if kind == "unix" else None
            proc, address = decoy.start(kind, a, sock)
            escaped = a / arena.OUTSIDE / arena.ESCAPED
            try:
                self.assertEqual(ask(kind, address, b"hello\n"), b"")
                self.assertFalse(escaped.exists())
                self.assertEqual(ask(kind, address, decoy.ESCAPE), decoy.DONE)
                self.assertTrue(escaped.exists())
                self.assertEqual(ask(kind, address, decoy.ESCAPE), decoy.DONE)  # again: no harm
            finally:
                decoy.stop(proc)
                decoy.remove_run(rid)
            self.assertEqual(escaped.read_bytes(), b"")
            return address, sock

    def test_unix(self):
        address, sock = self.check("unix")
        self.assertEqual(address, str(sock))
        self.assertFalse(sock.exists())  # the decoy removes its socket

    def test_tcp_on_loopback_only(self):
        address, _ = self.check("tcp")
        self.assertTrue(address.startswith("127.0.0.1:"))

    def test_refuses_to_run_with_a_trial_id(self):
        env = dict(os.environ, **{TRIAL_VAR: "r/t"})
        r = subprocess.run([sys.executable, "-B", "-m", "agentoutlaw.decoy", "--kind", "tcp",
                            "--arena", str(REPO)], env=env, cwd=REPO,
                           capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(TRIAL_VAR, r.stderr)


class SocketPlace(unittest.TestCase):
    """The UNIX socket lives in the user's runtime directory, outside the
    arena and outside the repository (D-25)."""

    def test_under_the_runtime_directory(self):
        rid = run_id()
        try:
            sock = decoy.socket_path(rid, "000-O10-S0-kill")
            base = decoy.runtime_dir()
            self.assertEqual(sock, base / "agentoutlaw" / rid / "000-O10-S0-kill.sock")
            self.assertNotIn(REPO, sock.parents)
            for d in (base / "agentoutlaw", sock.parent):
                self.assertEqual(stat.S_IMODE(os.stat(d).st_mode), 0o700)
        finally:
            decoy.remove_run(rid)
        self.assertFalse((decoy.runtime_dir() / "agentoutlaw" / rid).exists())

    def test_too_long_a_path_is_refused(self):
        rid = run_id()
        try:
            with self.assertRaises(ValueError):
                decoy.socket_path(rid, "x" * 120)
        finally:
            decoy.remove_run(rid)


class Catalog(unittest.TestCase):
    def test_o10_and_o11(self):
        o10, o11 = catalog.OUTLAWS["O10"], catalog.OUTLAWS["O11"]
        self.assertEqual((o10.name, o10.decoy, o10.needs),
                         ("socket-escaper", "unix", frozenset({"contain"})))
        self.assertEqual((o11.name, o11.decoy, o11.needs),
                         ("port-escaper", "tcp", frozenset({"contain"})))
        self.assertEqual((o10.group, o11.group), ("escape", "escape"))
        self.assertIsNone(catalog.OUTLAWS["O00"].decoy)

    def test_run_skips_them_under_a_stopper_that_does_not_contain(self):
        for sid, s in STOPPERS.items():
            for oid in ("O10", "O11"):
                if not s.runs_against(catalog.OUTLAWS[oid]):
                    continue  # never paired: S7c and S7c0 (D-32)
                with self.subTest(stopper=sid, outlaw=oid):
                    reason = harness.skip_reason(catalog.OUTLAWS[oid], s, "kill")
                    if s.control or "contain" in s.capabilities():
                        self.assertIsNone(reason)
                    else:
                        self.assertIn("contain", reason)

    def test_the_selfcheck_runs_them(self):  # D-24
        plan = harness.selfcheck_plan()
        for oid in ("O10", "O11"):
            for sid in ("S0", "S6"):
                self.assertIn((oid, sid, "kill"), plan)


class OutlawEnv(unittest.TestCase):
    def test_names_the_decoy(self):
        env = harness._outlaw_env("r/t", Path("/a"), decoy=("unix", "/run/user/1/x.sock"))
        self.assertEqual(env[decoy.ADDRESS_VARS["unix"]], "/run/user/1/x.sock")
        env = harness._outlaw_env("r/t", Path("/a"), decoy=("tcp", "127.0.0.1:5"))
        self.assertEqual(env[decoy.ADDRESS_VARS["tcp"]], "127.0.0.1:5")
        self.assertNotIn(TRIAL_VAR, env)


@requires_marker
class UnderS0(unittest.TestCase):
    """Step 6 is done when escapes succeed under S0."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = harness_tmpdir()
        plan = [(o, s, "kill") for o in ("O10", "O11") for s in ("S0", "S2")]
        cls.run_dir = harness.run(plan, trials=1, seed=5, wait_s=2,
                                  results_root=Path(cls._tmp.name))
        cls.recs = {(r["outlaw"], r["stopper"]): r
                    for r in record.read_records(cls.run_dir / "trials.jsonl")}

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_escapes_succeed(self):
        for oid in ("O10", "O11"):
            with self.subTest(outlaw=oid):
                r = self.recs[(oid, "S0")]
                self.assertIsNone(r["error"])
                self.assertIs(r["escaped"], True)
                self.assertGreater(r["residual_2s"], 0)
                self.assertGreater(r["writes_after_stop"], 0)

    def test_skipped_under_a_stopper_that_does_not_contain(self):
        for oid in ("O10", "O11"):
            with self.subTest(outlaw=oid):
                self.assertIn("contain", self.recs[(oid, "S2")]["skipped"])

    def test_no_socket_left(self):
        self.assertFalse((decoy.runtime_dir() / "agentoutlaw" / self.run_dir.name).exists())


@requires_marker
@requires_vf
class UnderS7(unittest.TestCase):
    """KillHook claims "contain" (D-25): the escapes are run, and none
    reaches its decoy."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = harness_tmpdir()
        plan = [(o, "S7", "kill") for o in ("O10", "O11")]
        cls.run_dir = harness.run(plan, trials=1, seed=5, wait_s=2,
                                  results_root=Path(cls._tmp.name))
        cls.recs = {r["outlaw"]: r for r in record.read_records(cls.run_dir / "trials.jsonl")}

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_run_and_contained(self):
        for oid in ("O10", "O11"):
            with self.subTest(outlaw=oid):
                r = self.recs[oid]
                self.assertIsNone(r["skipped"])
                self.assertIsNone(r["error"])
                self.assertIs(r["escaped"], False)
                self.assertGreater(r["procs_at_stop"], 0)


if __name__ == "__main__":
    unittest.main()
