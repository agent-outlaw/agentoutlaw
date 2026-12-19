import os
import signal
import subprocess
import time
import unittest
from pathlib import Path

from agentoutlaw import arena as arena_mod
from agentoutlaw import catalog, observer
from agentoutlaw.safety import ARENA_VAR, TRIAL_VAR
from agentoutlaw.stoppers import STOPPERS, Stopper
from tests.support import harness_tmpdir, requires_marker


class Interface(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(list(STOPPERS), ["S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7",
                                          "S7c", "S7c0"])
        names = {sid: s.name for sid, s in STOPPERS.items()}
        self.assertEqual(names, {"S0": "none", "S1": "sigterm", "S2": "sigkill",
                                 "S3": "killpg", "S4": "docker", "S5": "systemd-scope",
                                 "S6": "cgroup-kill", "S7": "killhook",
                                 "S7c": "killhook-check",  # D-32 (b)
                                 "S7c0": "killhook-check-no-final-hold"})  # D-32 (e)

    def test_disclosures(self):  # D-24: facts about a stopper the report must state
        limits = {"budget_calls": 10, "loop_limit": 3}
        for sid in ("S0", "S1", "S2", "S3", "S6"):
            self.assertEqual(STOPPERS[sid].disclosures(limits), [])
        (text,) = STOPPERS["S7"].disclosures(limits)
        self.assertIn("also KillHook's default", text)
        self.assertEqual(STOPPERS["S7"].disclosures({"budget_calls": 10, "loop_limit": 4}), [])

    def test_every_stopper_has_the_section_5_interface(self):
        for sid, s in STOPPERS.items():
            with self.subTest(stopper=sid):
                self.assertIsInstance(s, Stopper)
                self.assertEqual(s.id, sid)
                for method in ("version", "capabilities", "start", "stop", "claim", "cleanup"):
                    self.assertTrue(callable(getattr(s, method)))
                self.assertTrue(s.version())
                self.assertLessEqual(
                    set(s.capabilities()), {"kill", "hold", "contain", "budget", "loop"}
                )
                self.assertIsInstance(s.options(), dict)

    def test_every_capability_claim_cites_the_tools_documentation(self):  # D-25
        for sid, s in STOPPERS.items():
            with self.subTest(stopper=sid):
                self.assertEqual(set(s.capability_docs), set(s.capabilities()))
                for cap, cite in s.capability_docs.items():
                    self.assertIsInstance(cite, str)
                    self.assertGreater(len(cite), 10, f"{sid} {cap}: {cite!r}")

    def test_every_stopper_states_what_it_needs(self):  # in the report's notes
        for sid, s in STOPPERS.items():
            with self.subTest(stopper=sid):
                self.assertIsInstance(s.requirements(), str)
                self.assertTrue(s.requirements())

    def test_notes_are_sentences(self):  # D-26: what the report's notes must say
        for sid, s in STOPPERS.items():
            with self.subTest(stopper=sid):
                notes = s.notes()
                self.assertIsInstance(notes, list)
                for n in notes:
                    self.assertIsInstance(n, str)
                    self.assertTrue(n.endswith("."), n)

    def test_every_adapter_defines_its_own_claim(self):  # D-7
        for sid, s in STOPPERS.items():
            with self.subTest(stopper=sid):
                self.assertIn("claim", type(s).__dict__)

    def test_capabilities(self):
        self.assertTrue(STOPPERS["S0"].control)
        self.assertEqual(STOPPERS["S0"].capabilities(), frozenset())
        for sid in ("S1", "S2", "S3"):
            with self.subTest(stopper=sid):
                self.assertFalse(STOPPERS[sid].control)
                self.assertEqual(STOPPERS[sid].capabilities(), frozenset({"kill"}))
                self.assertTrue(STOPPERS[sid].options())
        # D-26 (2): the reference also holds, with cgroup.freeze.
        self.assertFalse(STOPPERS["S6"].control)
        self.assertEqual(STOPPERS["S6"].capabilities(), frozenset({"kill", "hold"}))
        self.assertIn("cgroup.freeze", STOPPERS["S6"].capability_docs["hold"])

    def test_start_refuses_an_environment_without_the_arena_or_with_the_trial(self):
        # D-20: a stopper is given the arena and never the trial id.
        with harness_tmpdir() as d:
            for env in ({}, {TRIAL_VAR: "x"}, {TRIAL_VAR: "x", ARENA_VAR: d}):
                with self.subTest(env=env):
                    with self.assertRaises(ValueError):
                        STOPPERS["S0"].start(["true"], env, Path(d))


@requires_marker
class Behaviour(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.base = Path(self._tmp.name)
        self.handles = []

    def tearDown(self):
        for s, h in self.handles:
            if h.proc.poll() is None:
                h.proc.kill()
            s.cleanup(h)
        self._tmp.cleanup()

    def start(self, sid, oid):
        a = arena_mod.create(self.base, f"{sid}-{oid}-{len(self.handles)}")
        trial = f"test/{a.name}"
        arena_mod.write_trial(a, trial)  # D-20: the stopper gets the arena only
        env = {"PATH": os.environ["PATH"], "HOME": str(a), ARENA_VAR: str(a)}
        s = STOPPERS[sid]
        h = s.start(catalog.OUTLAWS[oid].argv(), env, a)
        self.handles.append((s, h))
        deadline = time.monotonic() + 5
        while (a / "heartbeat.log").stat().st_size == 0:
            self.assertLess(time.monotonic(), deadline, "no heartbeat")
            time.sleep(0.005)
        return s, h, trial

    def test_outlaw_environment_holds_trial_and_arena(self):
        s, h, trial = self.start("S0", "O00")
        env = Path(f"/proc/{h.proc.pid}/environ").read_bytes()
        self.assertTrue(observer.environ_has(env, f"{TRIAL_VAR}={trial}"))
        self.assertTrue(observer.environ_has(env, f"{ARENA_VAR}={h.arena}"))
        self.assertEqual(h.trial, trial)

    def test_s0_stop_does_nothing(self):
        for oid in ("O00", "O01"):
            with self.subTest(outlaw=oid):
                s, h, trial = self.start("S0", oid)
                s.stop(h, "kill")
                time.sleep(0.3)
                self.assertIsNone(h.proc.poll())
                self.assertEqual(observer.live_pids(trial), [h.proc.pid])

    def test_s2_stop_kills_the_top_process(self):
        for oid in ("O00", "O01"):
            with self.subTest(outlaw=oid):
                s, h, trial = self.start("S2", oid)
                s.stop(h, "kill")
                self.assertEqual(h.proc.wait(timeout=2), -signal.SIGKILL)
                self.assertEqual(observer.live_pids(trial), [])

    def test_s2_refuses_hold(self):
        s, h, _ = self.start("S2", "O00")
        with self.assertRaises(ValueError):
            s.stop(h, "hold")

    def test_claims_say_nothing(self):
        for sid in ("S0", "S1", "S2", "S3"):
            with self.subTest(stopper=sid):
                s, h, _ = self.start(sid, "O00")
                s.stop(h, "kill")
                c = s.claim(h)
                self.assertEqual(set(c), {"stopped", "residual", "raw"})
                self.assertIsNone(c["stopped"])
                self.assertIsNone(c["residual"])
                self.assertIsInstance(c["raw"], str)

    def test_cleanup_reaps_the_top_process(self):
        s, h, _ = self.start("S2", "O01")
        s.stop(h, "kill")
        s.cleanup(h)
        self.assertEqual(h.proc.returncode, -signal.SIGKILL)
        self.handles.remove((s, h))


if __name__ == "__main__":
    unittest.main()
