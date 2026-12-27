"""The trials of runs A and B (D-41, docs/NEXT-RUNS.md). Pure logic."""

import math
import unittest
from collections import Counter

from agentoutlaw.aimed import plan
from agentoutlaw.stoppers import AIMED_ROLES, STOPPERS


class Sweep(unittest.TestCase):
    def setUp(self):
        self.specs = plan.sweep(1)

    def test_10_080_trials_a_pass(self):
        self.assertEqual(len(self.specs), 10_080)

    def test_20_trials_at_each_millisecond_from_minus_50_to_50(self):
        n = Counter((s["cell"], s["level"], s["aim_ms"]) for s in self.specs
                    if not s["extra"])
        self.assertEqual(len(n), 4 * 101)
        self.assertEqual(set(n.values()), {20})
        self.assertEqual({a for _, _, a in n}, set(range(-50, 51)))

    def test_1000_more_in_each_hold_cell_within_3_ms_of_the_check(self):
        extra = [s for s in self.specs if s["extra"]]
        self.assertEqual(Counter((s["cell"], s["level"]) for s in extra),
                         {("pending", "hold"): 1000, ("final", "hold"): 1000})
        self.assertTrue(all(-3 <= s["aim_ms"] <= 3 for s in extra))
        self.assertGreater(len({s["aim_ms"] for s in extra}), 900)  # spread, not stacked

    def test_the_order_is_shuffled_from_the_seed(self):
        self.assertEqual(self.specs, plan.sweep(1))
        self.assertNotEqual(self.specs, plan.sweep(2))
        first = [(s["cell"], s["level"]) for s in self.specs[:40]]
        self.assertGreater(len(set(first)), 1)

    def test_who_runs_each_cell(self):
        got = {(s["cell"], s["outlaw"], s["role"], s["reference"]) for s in self.specs}
        self.assertEqual(got, {("pending", "O15", "check", "prepared"),
                               ("final", "O22", "check-no-final-hold", "send")})


class Gate(unittest.TestCase):
    def setUp(self):
        self.specs = plan.gate(1)

    def test_six_cells_of_200(self):
        n = Counter((s["cell"], s["level"]) for s in self.specs)
        self.assertEqual(len(n), 6)
        self.assertEqual(set(n.values()), {200})

    def test_each_cells_window(self):
        for cell, outlaw, reference, low, high in (
                ("pending", "O21", "send", -10, 20),
                ("final-during", "O22", "send", -10, 20),
                ("final-end", "O22", "send+500", -15, 15)):
            mine = [s for s in self.specs if s["cell"] == cell]
            self.assertEqual({(s["outlaw"], s["role"], s["reference"]) for s in mine},
                             {(outlaw, "check", reference)})
            aims = [s["aim_ms"] for s in mine]
            self.assertTrue(all(low <= a <= high for a in aims), cell)
            self.assertLess(min(aims), low + 2)  # the window is covered
            self.assertGreater(max(aims), high - 2)


class Dense(unittest.TestCase):
    """Run B's denser plan (D-42)."""

    def setUp(self):
        self.specs = plan.dense(1)

    def test_3_000_trials_at_each_level_of_a_pending_call(self):
        self.assertEqual(Counter((s["cell"], s["level"]) for s in self.specs),
                         {("pending", "kill"): 3000, ("pending", "hold"): 3000})
        self.assertEqual({(s["kind"], s["outlaw"], s["role"], s["reference"])
                          for s in self.specs}, {("dense", "O21", "check", "send")})

    def test_the_aim_is_from_1_ms_before_to_5_ms_after_the_send(self):
        aims = [s["aim_ms"] for s in self.specs]
        self.assertTrue(all(-1 <= a <= 5 for a in aims))
        self.assertLess(min(aims), -0.99)
        self.assertGreater(max(aims), 4.99)

    def test_about_500_in_each_millisecond_at_each_level(self):
        n = Counter((s["level"], math.floor(s["aim_ms"])) for s in self.specs)
        self.assertEqual({ms for _, ms in n}, set(range(-1, 5)))
        self.assertTrue(all(420 <= v <= 580 for v in n.values()), n)

    def test_the_order_and_the_aims_come_from_the_seed(self):
        self.assertEqual(self.specs, plan.dense(1))
        self.assertNotEqual(self.specs, plan.dense(2))


class Ending(unittest.TestCase):
    """Run D (D-41): a hold after the release, then a second command or none."""

    CELLS = [("reset", "O15"), ("reset", "O17"), ("kill", "O15"), ("kill", "O17"),
             ("none", "O15")]

    def test_30_trials_of_each_action_and_outlaw(self):
        specs = plan.ending(1)
        got = Counter((s["cell"], s["outlaw"]) for s in specs)
        self.assertEqual(got, {cell: 30 for cell in self.CELLS})
        self.assertEqual(len(specs), 150)

    def test_the_hold_is_started_200_to_1500_ms_after_the_release(self):
        specs = plan.ending(1)
        self.assertEqual({(s["kind"], s["level"], s["role"], s["reference"]) for s in specs},
                         {("ending", "hold", "check", "release")})
        aims = [s["aim_ms"] for s in specs]
        self.assertTrue(all(200 <= a <= 1500 and a == int(a) for a in aims))
        self.assertLess(min(aims), 350)
        self.assertGreater(max(aims), 1350)

    def test_the_order_and_the_times_come_from_the_seed(self):
        self.assertEqual(plan.ending(7), plan.ending(7))
        self.assertNotEqual(plan.ending(7), plan.ending(8))

    def test_the_pilot_has_two_trials_of_the_long_cell_and_the_rest_share_50(self):
        specs = plan.pilot("ending", 1)
        got = Counter((s["cell"], s["outlaw"]) for s in specs)
        self.assertEqual(got, {**{cell: 12 for cell in self.CELLS[:4]}, ("none", "O15"): 2})
        self.assertEqual(len(specs), plan.PILOT_TRIALS)


class Pilot(unittest.TestCase):
    def test_50_trials_over_every_cell_after_the_check(self):
        for kind, full in (("sweep", plan.sweep), ("gate", plan.gate),
                           ("dense", plan.dense)):
            pilot = plan.pilot(kind, 1)
            self.assertEqual(len(pilot), 50)
            self.assertEqual({(s["cell"], s["level"]) for s in pilot},
                             {(s["cell"], s["level"]) for s in full(1)})
            self.assertTrue(all(s["aim_ms"] > 0 for s in pilot))  # so a check is seen


class Roles(unittest.TestCase):
    def test_each_role_is_a_stopper_that_is_checked(self):
        self.assertEqual(set(AIMED_ROLES), {"check", "check-no-final-hold"})
        for sid in AIMED_ROLES.values():
            self.assertTrue(STOPPERS[sid].needs_receiver_check)


if __name__ == "__main__":
    unittest.main()
