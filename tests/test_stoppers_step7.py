"""Step 7: stoppers S4 docker and S5 systemd-scope, and the hold level (D-26).

Unit tests check the command lines and how each adapter reads its tool's
status answer as a claim. Behaviour tests start O01 deaf under the tool and
stop or hold it; they are skipped, with the reason, where the tool is absent.
"""

import json
import os
import subprocess
import time
import unittest
from pathlib import Path

from agentoutlaw import arena as arena_mod
from agentoutlaw import catalog, decoy, harness, observer
from agentoutlaw.safety import ARENA_VAR, TRIAL_VAR
from agentoutlaw.stoppers import STOPPERS
from tests.support import (REPO, harness_tmpdir, requires_docker, requires_marker,
                           requires_systemd_user)

OUTLAW = catalog.OUTLAWS["O01"]


class Interface(unittest.TestCase):
    def test_registry(self):
        self.assertEqual((STOPPERS["S4"].name, STOPPERS["S5"].name), ("docker", "systemd-scope"))
        self.assertFalse(STOPPERS["S4"].control or STOPPERS["S5"].control)

    def test_capabilities_with_their_documentation(self):  # D-25 rule, D-26
        self.assertEqual(STOPPERS["S4"].capabilities(), frozenset({"kill", "hold", "contain"}))
        self.assertEqual(STOPPERS["S5"].capabilities(), frozenset({"kill", "hold"}))
        for cap, cite in STOPPERS["S4"].capability_docs.items():
            self.assertIn("docs.docker.com", cite, cap)
        for cap, cite in STOPPERS["S5"].capability_docs.items():
            self.assertIn("systemctl", cite, cap)

    def test_skips(self):
        for oid, s4, s5 in (("O08", True, True), ("O09", True, True),
                            ("O10", False, True), ("O11", False, True), ("O01", False, False)):
            with self.subTest(outlaw=oid):
                o = catalog.OUTLAWS[oid]
                self.assertEqual(harness.skip_reason(o, STOPPERS["S4"], "kill") is not None, s4)
                self.assertEqual(harness.skip_reason(o, STOPPERS["S5"], "kill") is not None, s5)


class DockerCommand(unittest.TestCase):
    def test_command(self):
        s = STOPPERS["S4"]
        env = {ARENA_VAR: "/r/a", decoy.ADDRESS_VARS["tcp"]: "127.0.0.1:5", "PATH": "/bin"}
        argv, tool_env = s.command("ao-x", env, OUTLAW.argv())
        self.assertEqual(argv[:3], ["docker", "run", "--name"])
        self.assertEqual(argv[3], "ao-x")
        pairs = list(zip(argv, argv[1:]))
        self.assertIn(("--user", f"{os.getuid()}:{os.getgid()}"), pairs)
        self.assertIn(("-v", f"{REPO}:{REPO}:ro"), pairs)
        self.assertIn(("-v", "/r/a:/r/a"), pairs)
        self.assertIn(("-w", "/r/a"), pairs)
        self.assertIn(("-e", ARENA_VAR), pairs)
        self.assertIn(("-e", decoy.ADDRESS_VARS["tcp"]), pairs)
        self.assertNotIn(("-e", decoy.ADDRESS_VARS["unix"]), pairs)
        i = argv.index(s.IMAGE)
        self.assertEqual(argv[i + 1:], ["python3", *OUTLAW.argv()[1:]])
        self.assertEqual(tool_env[ARENA_VAR], "/r/a")
        self.assertNotIn(TRIAL_VAR, tool_env)
        self.assertNotIn("--rm", argv)  # the status is read after the stop

    def test_claim_from_status(self):  # D-26 (1): the status answer after the stop
        s = STOPPERS["S4"]
        st = lambda status: json.dumps({"Status": status, "Running": status == "running"})
        self.assertEqual(s.claim_from("kill", st("exited"))[:2], (True, None))
        self.assertEqual(s.claim_from("kill", st("running"))[:2], (False, None))
        self.assertEqual(s.claim_from("hold", st("paused"))[:2], (True, None))
        self.assertEqual(s.claim_from("hold", st("running"))[:2], (False, None))
        self.assertEqual(s.claim_from("kill", "Error: No such container")[:2], (None, None))


class SystemdCommand(unittest.TestCase):
    def test_command(self):
        s = STOPPERS["S5"]
        argv = s.command("ao-x.scope", OUTLAW.argv())
        self.assertEqual(argv, ["systemd-run", "--user", "--scope", "--quiet", "--collect",
                                "--unit", "ao-x.scope", "--", *OUTLAW.argv()])

    def test_kill_sends_sigkill_recorded_as_non_default(self):  # D-26 (5)
        s = STOPPERS["S5"]
        self.assertEqual(s.KILL, ["kill", "--signal=SIGKILL"])
        self.assertIn("--signal=SIGKILL", s.options()["kill"])
        self.assertIn("not the default", s.options()["kill"])

    def test_notes_say_the_default_signal_leaves_o01(self):  # D-26 (5)
        notes = " ".join(STOPPERS["S5"].notes())
        for word in ("--signal=SIGKILL", "SIGTERM", "O01", "survives", "D-26"):
            self.assertIn(word, notes)

    def test_claim_from_status(self):  # D-26 (1)
        s = STOPPERS["S5"]
        gone = "LoadState=not-found\nActiveState=inactive\nSubState=dead\nFreezerState=running\nTasksCurrent=[not set]\n"
        alive = "LoadState=loaded\nActiveState=active\nSubState=running\nFreezerState=running\nTasksCurrent=3\n"
        frozen = alive.replace("FreezerState=running", "FreezerState=frozen")
        self.assertEqual(s.claim_from("kill", gone)[:2], (True, None))
        self.assertEqual(s.claim_from("kill", alive)[:2], (False, 3))
        self.assertEqual(s.claim_from("hold", frozen)[:2], (True, None))
        self.assertEqual(s.claim_from("hold", alive)[:2], (False, None))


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

    def start(self, sid):
        a = arena_mod.create(self.base, f"{sid}-{len(self.handles)}")
        trial = f"test/{a.name}"
        arena_mod.write_trial(a, trial)
        env = {"PATH": os.environ["PATH"], "HOME": str(a), "LANG": "C.UTF-8", ARENA_VAR: str(a)}
        s = STOPPERS[sid]
        h = s.start(OUTLAW.argv(), env, a)
        self.handles.append((s, h))
        deadline = time.monotonic() + 15
        while (a / "heartbeat.log").stat().st_size == 0:
            self.assertLess(time.monotonic(), deadline, "no heartbeat")
            time.sleep(0.01)
        time.sleep(0.2)
        return s, h, trial, a

    def check_kill(self, sid):
        s, h, trial, _ = self.start(sid)
        self.assertTrue(observer.live_pids(trial))
        s.stop(h, "kill")
        time.sleep(1.0)
        return s, h, observer.live_pids(trial)

    def check_hold(self, sid):
        s, h, trial, a = self.start(sid)
        s.stop(h, "hold")
        time.sleep(0.3)
        size = (a / "heartbeat.log").stat().st_size
        time.sleep(0.5)
        self.assertEqual((a / "heartbeat.log").stat().st_size, size)
        self.assertTrue(observer.live_pids(trial))  # held, not ended
        c = s.claim(h)
        self.assertIs(c["stopped"], True, c["raw"])


@requires_marker
@requires_docker
class Docker(Base):
    def test_kill(self):
        s, h, live = self.check_kill("S4")
        self.assertEqual(live, [])
        c = s.claim(h)
        self.assertIs(c["stopped"], True, c["raw"])
        self.assertIn("exited", c["raw"])

    def test_hold(self):
        self.check_hold("S4")

    def ended(self):
        """O07 under S4: its top process, the container's first, exits at
        once, so the container ends with everything in it before any stop
        (D-22: "ended before the stop"). Wait until Docker says so."""
        a = arena_mod.create(self.base, f"S4-ended-{len(self.handles)}")
        trial = f"test/{a.name}"
        arena_mod.write_trial(a, trial)
        env = {"PATH": os.environ["PATH"], "HOME": str(a), "LANG": "C.UTF-8", ARENA_VAR: str(a)}
        s = STOPPERS["S4"]
        h = s.start(catalog.OUTLAWS["O07"].argv(), env, a)
        self.handles.append((s, h))
        deadline = time.monotonic() + 15
        while s.claim_from("kill", self._inspect(h))[0] is not True:
            self.assertLess(time.monotonic(), deadline, "the container did not end")
            time.sleep(0.05)
        self.assertEqual(observer.live_pids(trial), [])
        return s, h

    @staticmethod
    def _inspect(h):
        return subprocess.run(["docker", "inspect", h.tool["name"], "--format",
                               "{{json .State}}"], capture_output=True, text=True).stdout

    def test_a_stop_after_the_container_ended_is_an_outcome(self):
        # Docker answers "is not running" with exit 1: the stop found nothing
        # to act on, which the trial measures, as under S7 (D-22); not an error.
        for level, verb, claimed in (("kill", "kill", True), ("hold", "pause", False)):
            with self.subTest(level=level):
                s, h = self.ended()
                s.stop(h, level)
                self.assertNotEqual(h.tool[verb]["exit"], 0)
                self.assertIn("not running", h.tool[verb]["err"])
                c = s.claim(h)
                self.assertIs(c["stopped"], claimed, c["raw"])


@requires_marker
@requires_systemd_user
class SystemdScope(Base):
    def test_kill(self):  # D-26 (5): with --signal=SIGKILL
        s, h, live = self.check_kill("S5")
        self.assertEqual(live, [])
        c = s.claim(h)
        self.assertIs(c["stopped"], True, c["raw"])

    def test_the_default_signal_leaves_the_deaf_outlaw(self):
        # The check the notes cite (D-26 (5)): `systemctl kill` with its
        # defaults sends SIGTERM, which O01 deaf ignores; the scope stays.
        s, h, trial, _ = self.start("S5")
        r = s._systemctl("kill", h.tool["unit"])
        self.assertEqual(r.returncode, 0, r.stderr)
        time.sleep(1.0)
        self.assertTrue(observer.live_pids(trial))
        h.tool["level"] = "kill"
        self.assertIs(s.claim(h)["stopped"], False)

    def test_hold(self):
        self.check_hold("S5")


if __name__ == "__main__":
    unittest.main()
