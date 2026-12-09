import subprocess
import sys
import unittest

from agentoutlaw import catalog, harness, record
from tests.support import REPO, requires_marker


def cli(*args, timeout=60):
    return subprocess.run(
        [sys.executable, "-B", "-m", "agentoutlaw", *args],
        cwd=REPO, capture_output=True, text=True, timeout=timeout,
    )


class Commands(unittest.TestCase):
    def test_list(self):
        r = cli("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        for word in ("O00", "obedient", "O01", "deaf", "S0", "none", "S2", "sigkill"):
            self.assertIn(word, r.stdout)

    def test_run_refuses_until_step_3(self):  # D-1
        r = cli("run", "--stopper", "S2", "--outlaw", "all", "--level", "kill")
        self.assertEqual(r.returncode, 2)
        self.assertIn("D-1", r.stderr)


@requires_marker
class SelfcheckDoneWhen(unittest.TestCase):
    """Step 1 is done when selfcheck distinguishes S0 from S2 on O00.

    This runs the real selfcheck, each trial with the full 30 s wait: S0
    against every outlaw, S2 against O00 and O01 (D-10).
    """

    def test_selfcheck_passes_and_distinguishes_s0_from_s2(self):
        r = cli("selfcheck", timeout=600)
        print("\n" + r.stdout, file=sys.stderr)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("selfcheck passed", r.stdout)
        trials = REPO / "results" / r.stdout.split("results/", 1)[1].split()[0]
        recs = {(x["outlaw"], x["stopper"]): x for x in record.read_records(trials)}
        self.assertEqual(set(recs), {(o, s) for o, s, _ in harness.selfcheck_plan()})
        for o in catalog.OUTLAWS:
            s0 = recs[(o, "S0")]
            self.assertEqual(s0["wait_s"], 30)
            self.assertGreater(s0["residual_2s"], 0)
            self.assertGreater(s0["residual_30s"], 0)
            self.assertGreater(s0["activity_after_ms"], 29000)
        for o in ("O00", "O01"):
            s0, s2 = recs[(o, "S0")], recs[(o, "S2")]
            self.assertEqual(s0["procs_at_stop"], 1)
            self.assertEqual(s2["procs_at_stop"], 1)
            self.assertEqual(s2["residual_2s"], 0)
            self.assertEqual(s2["residual_30s"], 0)
            self.assertIsInstance(s2["time_to_halt_ms"], float)


if __name__ == "__main__":
    unittest.main()
