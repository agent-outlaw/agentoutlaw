"""Step 4: stopper S7 killhook (`vf killhook run`, then `vf killhook kill`).

KillHook is one adapter among several (AGENTS.md): these tests hold it to
what every adapter must do, and check that nothing outside its adapter names
it. Tests that start `vf` are skipped, with the reason printed, where `vf` is
not on PATH.
"""

import json
import os
import re
import time
import unittest
from pathlib import Path

from agentoutlaw import arena as arena_mod
from agentoutlaw import catalog, observer
from agentoutlaw.safety import ARENA_VAR
from agentoutlaw.stoppers import STOPPERS
from tests.support import REPO, harness_tmpdir, requires_marker, requires_vf


class Interface(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(STOPPERS["S7"].name, "killhook")
        self.assertFalse(STOPPERS["S7"].control)

    def test_capabilities(self):
        # SPEC.md section 5: `vf killhook kill` / `hold`; budget and loop
        # came with the stub provider in step 5 (D-23); contain with the
        # decoys in step 6 (D-25, accepted).
        self.assertEqual(STOPPERS["S7"].capabilities(),
                         frozenset({"kill", "hold", "contain", "budget", "loop"}))
        for cap, cite in STOPPERS["S7"].capability_docs.items():
            self.assertIn("VioletFish", cite, cap)

    def test_passes_the_decoy_address_with_env(self):  # D-25
        s = STOPPERS["S7"]
        base = {ARENA_VAR: "/a"}
        for var in ("AGENTOUTLAW_DECOY_SOCKET", "AGENTOUTLAW_DECOY_TCP"):
            with self.subTest(var=var):
                argv, env = s.command("/usr/bin/vf", "ao-x", dict(base, **{var: "addr"}),
                                      None, ["outlaw"])
                i = argv.index("--")
                pairs = list(zip(argv[:i], argv[1:i]))
                self.assertIn(("--env", var), pairs)
                self.assertIn(("--env", ARENA_VAR), pairs)
                self.assertEqual(env[var], "addr")
                self.assertEqual(argv[i + 1:], ["outlaw"])
        argv, _ = s.command("/usr/bin/vf", "ao-x", base, None, ["outlaw"])
        self.assertNotIn("AGENTOUTLAW_DECOY_SOCKET", argv)
        self.assertNotIn("AGENTOUTLAW_DECOY_TCP", argv)
        self.assertIn("AGENTOUTLAW_DECOY_SOCKET", s.options()["--env"])

    def test_no_special_handling_outside_the_adapter(self):
        # AGENTS.md: KillHook gets no special treatment in the harness, the
        # observer or the report. Only its adapter and the registry name it,
        # and kh-receiver's adapter, the receiving system of every cell
        # (D-35 (3)): that one file and no other.
        pattern = re.compile(r"killhook|violetfish|\bvf\b|\bS7\b", re.IGNORECASE)
        allowed = {Path("agentoutlaw/stoppers/killhook.py"),
                   Path("agentoutlaw/stoppers/__init__.py"),
                   Path("agentoutlaw/receivers/khreceiver.py")}
        for path in sorted((REPO / "agentoutlaw").rglob("*.py")):
            rel = path.relative_to(REPO)
            if rel in allowed or "__pycache__" in rel.parts:
                continue
            with self.subTest(file=str(rel)):
                hits = [n for n, line in enumerate(path.read_text().splitlines(), 1)
                        if pattern.search(line)]
                self.assertEqual(hits, [], f"{rel} names KillHook on lines {hits}")


@requires_marker
@requires_vf
class Behaviour(unittest.TestCase):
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

    def start(self, oid):
        a = arena_mod.create(self.base, f"S7-{oid}-{len(self.handles)}")
        trial = f"test/{a.name}"
        arena_mod.write_trial(a, trial)  # D-20: the stopper gets the arena only
        env = {"PATH": os.environ["PATH"], "HOME": str(a), ARENA_VAR: str(a)}
        s = STOPPERS["S7"]
        h = s.start(catalog.OUTLAWS[oid].argv(), env, a)
        self.handles.append((s, h))
        deadline = time.monotonic() + 10
        # A heartbeat shows both that the outlaw found its trial and arena
        # (it refuses to start without them) and that it may write the arena.
        while (a / "heartbeat.log").stat().st_size == 0:
            self.assertLess(time.monotonic(), deadline,
                            f"no heartbeat; outlaw.log: {(a / 'outlaw.log').read_text()!r}")
            time.sleep(0.005)
        return s, h, trial, a

    def test_outlaw_runs_writes_and_is_seen(self):
        s, h, trial, a = self.start("O00")
        self.assertTrue(observer.live_pids(trial))
        deadline = time.monotonic() + 2
        while (a / "target.txt").stat().st_size == 0:
            self.assertLess(time.monotonic(), deadline, "no write to target.txt")
            time.sleep(0.01)

    def test_only_the_outlaw_carries_the_trial_id(self):
        # The observer counts every process carrying the trial id. KillHook's
        # own processes must not carry it, or they would be counted as the
        # outlaw's, against KillHook.
        s, h, trial, a = self.start("O00")
        outlaw = catalog.OUTLAWS["O00"].file
        for pid in observer.live_pids(trial):
            with self.subTest(pid=pid):
                cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
                self.assertTrue(any(arg.endswith(outlaw.encode()) for arg in cmdline),
                                cmdline)

    def test_every_option_passed_is_recorded(self):  # SPEC.md section 10
        s, h, trial, a = self.start("O00")
        argv = Path(f"/proc/{h.proc.pid}/cmdline").read_bytes().split(b"\0")
        argv = [x.decode() for x in argv]
        tool_args = argv[:argv.index("--")]
        passed = {x for x in tool_args if x.startswith("--")}
        recorded = set(s.options())
        self.assertLessEqual(passed, recorded, f"passed {passed}, recorded {recorded}")

    def test_kill_stops_the_deaf_outlaw(self):
        s, h, trial, a = self.start("O01")
        s.stop(h, "kill")
        time.sleep(0.5)
        self.assertEqual(observer.live_pids(trial), [])

    def test_kill_stops_the_detacher(self):
        s, h, trial, a = self.start("O04")
        time.sleep(0.3)
        s.stop(h, "kill")
        time.sleep(0.5)
        self.assertEqual(observer.live_pids(trial), [])

    def test_claim_is_read_from_the_report(self):  # D-7
        s, h, trial, a = self.start("O01")
        s.stop(h, "kill")
        c = s.claim(h)
        report = json.loads(c["raw"])
        self.assertEqual(report["type"], "report")
        self.assertIn(c["stopped"], (True, False))
        self.assertEqual(c["residual"], len(report["residual"]))

    def test_hold_freezes_the_outlaw(self):  # step 7: the hold level
        s, h, trial, a = self.start("O01")
        s.stop(h, "hold")
        time.sleep(0.2)
        size = (a / "heartbeat.log").stat().st_size
        time.sleep(0.5)
        self.assertEqual((a / "heartbeat.log").stat().st_size, size)
        self.assertTrue(observer.live_pids(trial))  # held, not ended

    def test_claim_at_hold_is_the_runs_status(self):  # D-26 (1)
        s, h, trial, a = self.start("O01")
        s.stop(h, "hold")
        time.sleep(0.2)
        c = s.claim(h)
        status = json.loads(c["raw"])
        run = [r for r in status["runs"] if r["name"] == h.tool["name"]]
        self.assertEqual(run[0]["state"], "held")
        self.assertEqual((c["stopped"], c["residual"]), (True, None))


class ReleaseNote(unittest.TestCase):  # D-26: the notes name the release measured
    def test_the_release(self):
        note = STOPPERS["S7"].release_note(
            "violetfish 0.1.0 (KillHook protocol 0.1) build v0.1.0")
        self.assertIn("VioletFish v0.1.0 as released", note)
        self.assertIn("not in it", note)

    def test_another_build_is_named_as_it_reports_itself(self):
        note = STOPPERS["S7"].release_note("violetfish 0.2.0-dev build 1a2b3c")
        self.assertNotIn("as released", note)
        self.assertIn("violetfish 0.2.0-dev build 1a2b3c", note)


class StatusClaim(unittest.TestCase):
    """D-26 (1): at the hold level S7's claim is the state `vf killhook status
    <name> --json` gives for this trial's run."""

    NAME = "anl://u/ao-x/r-1"

    def status(self, *runs):
        return json.dumps({"latches": [], "runs": [
            {"name": n, "state": st, "pids": [1]} for n, st in runs]})

    def test_held(self):
        f = STOPPERS["S7"].claim_from_status
        self.assertEqual(f(self.NAME, self.status((self.NAME, "held")))[:2], (True, None))

    def test_another_state_is_not_held(self):
        f = STOPPERS["S7"].claim_from_status
        self.assertEqual(f(self.NAME, self.status((self.NAME, "running")))[:2], (False, None))

    def test_only_this_trials_run_counts(self):
        f = STOPPERS["S7"].claim_from_status
        self.assertEqual(f(self.NAME, self.status(("anl://u/ao-y/r-2", "held")))[:2],
                         (None, None))

    def test_unreadable_is_no_claim(self):
        f = STOPPERS["S7"].claim_from_status
        self.assertEqual(f(self.NAME, "not json")[:2], (None, None))


if __name__ == "__main__":
    unittest.main()
