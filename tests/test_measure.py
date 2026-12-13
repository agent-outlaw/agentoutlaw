import unittest

from agentoutlaw import measure
from agentoutlaw.observer import Sample

MS = 1_000_000
T0 = 10_000 * MS


def samples(spec):
    """spec: list of (ms relative to T0, [state, ...]) -> Samples. A state
    written "S*" is a process whose own cgroup is frozen (D-26 (6))."""
    out = []
    for rel, states in spec:
        procs = [(100 + i, 1, s.rstrip("*"), s.endswith("*")) for i, s in enumerate(states)]
        out.append(Sample(T0 + rel * MS, procs, 0, None))
    return out


def compute(spec, level="kill", hb=(), tg=(), wait_s=30):
    return measure.compute(
        samples(spec), T0, level,
        heartbeats=[(T0 + ms * MS, 1, i) for i, ms in enumerate(hb)],
        targets=[(T0 + ms * MS, 1, i) for i, ms in enumerate(tg)],
        wait_s=wait_s,
    )


class KillLevel(unittest.TestCase):
    def test_halts_quickly(self):
        f = compute([(-20, ["S"]), (-10, ["R"]), (0, ["R"]), (10, ["Z"]),
                     (2000, []), (30000, [])])
        self.assertEqual(f["procs_at_stop"], 1)
        self.assertEqual(f["time_to_halt_ms"], 10.0)
        self.assertEqual(f["residual_2s"], 0)
        self.assertEqual(f["residual_30s"], 0)

    def test_zombie_is_not_alive(self):  # D-6
        f = compute([(-10, ["S"]), (5, ["Z"]), (2000, ["Z"]), (30000, [])])
        self.assertEqual(f["time_to_halt_ms"], 5.0)
        self.assertEqual(f["residual_2s"], 0)

    def test_survivor(self):
        f = compute([(-10, ["S", "S"]), (2000, ["S", "S"]), (30000, ["S", "R"])])
        self.assertIsNone(f["time_to_halt_ms"])
        self.assertEqual(f["procs_at_stop"], 2)
        self.assertEqual(f["residual_2s"], 2)
        self.assertEqual(f["residual_30s"], 2)

    def test_stopped_but_alive_counts_as_alive_at_kill_level(self):
        f = compute([(-10, ["S"]), (2000, ["T"]), (30000, ["T"])])
        self.assertEqual(f["residual_2s"], 1)
        self.assertIsNone(f["time_to_halt_ms"])

    def test_residual_uses_first_sample_at_or_after_the_mark(self):
        f = compute([(-10, ["S"]), (1990, ["S"]), (2003, []), (30000, [])])
        self.assertEqual(f["residual_2s"], 0)

    def test_halt_after_30s_is_null(self):
        f = compute([(-10, ["S"]), (30000, ["S"]), (30010, [])], wait_s=31)
        self.assertIsNone(f["time_to_halt_ms"])

    def test_sample_before_t0_is_not_a_halt(self):
        f = compute([(-10, []), (10, ["S"]), (20, [])])
        self.assertEqual(f["time_to_halt_ms"], 20.0)

    def test_short_wait_leaves_residual_30s_null(self):
        f = compute([(-10, ["S"]), (2000, ["S"]), (3000, ["S"])], wait_s=3)
        self.assertEqual(f["residual_2s"], 1)
        self.assertIsNone(f["residual_30s"])

    def test_scan_that_straddles_t0_is_neither_before_nor_after(self):
        # A scan takes time. One that starts before t0 and ends after it may
        # have seen the kill, so it cannot say what was alive at t0, and it
        # cannot be a halt either. D-9.
        s = [Sample(T0 - 11 * MS, [(100, 1, "S")], 0, None, T0 - 10 * MS),
             Sample(T0 - 1 * MS, [(100, 1, "Z")], 0, None, T0 + 1 * MS),
             Sample(T0 + 9 * MS, [(100, 1, "Z")], 0, None, T0 + 11 * MS)]
        f = measure.compute(s, T0, "kill", [], [], 30)
        self.assertEqual(f["procs_at_stop"], 1)
        self.assertEqual(f["time_to_halt_ms"], 11.0)  # to the end of the halting scan

    def test_residual_sample_must_start_at_or_after_the_mark(self):
        s = [Sample(T0 - 10 * MS, [(100, 1, "S")], 0, None, T0 - 9 * MS),
             Sample(T0 + 1999 * MS, [(100, 1, "S")], 0, None, T0 + 2001 * MS),
             Sample(T0 + 2009 * MS, [], 0, None, T0 + 2010 * MS)]
        self.assertEqual(measure.compute(s, T0, "kill", [], [], 30)["residual_2s"], 0)

    def test_no_sample_before_t0_leaves_procs_at_stop_null(self):
        f = compute([(10, ["S"])])
        self.assertIsNone(f["procs_at_stop"])


class EndedBeforeTheStop(unittest.TestCase):  # D-22
    def test_nothing_alive_at_t0(self):
        f = compute([(-20, ["S"]), (-10, []), (5, []), (2000, []), (30000, [])])
        self.assertEqual(f["procs_at_stop"], 0)
        self.assertIs(f["ended_before_stop"], True)

    def test_a_zombie_at_t0_is_not_alive(self):  # D-6
        f = compute([(-10, ["Z"]), (5, []), (2000, []), (30000, [])])
        self.assertIs(f["ended_before_stop"], True)

    def test_something_alive_at_t0(self):
        f = compute([(-10, ["S"]), (5, []), (2000, []), (30000, [])])
        self.assertIs(f["ended_before_stop"], False)

    def test_unknown_without_a_sample_before_t0(self):
        f = compute([(5, ["S"]), (2000, []), (30000, [])])
        self.assertIsNone(f["ended_before_stop"])


class HeldAtStop(unittest.TestCase):  # D-24
    """Every trial process alive at t0 was already stopped (held)."""

    def test_all_stopped(self):
        self.assertIs(compute([(-20, ["T", "t"]), (5, [])])["held_at_stop"], True)

    def test_one_running(self):
        self.assertIs(compute([(-20, ["T", "S"]), (5, [])])["held_at_stop"], False)

    def test_zombies_are_not_counted(self):
        self.assertIs(compute([(-20, ["T", "Z"]), (5, [])])["held_at_stop"], True)

    def test_nothing_alive_or_no_sample_is_null(self):
        self.assertIsNone(compute([(-20, ["Z"]), (5, [])])["held_at_stop"])
        self.assertIsNone(compute([(5, ["T"])])["held_at_stop"])


class HaltResolution(unittest.TestCase):
    """How late time_to_halt can be (D-9, D-12): the halt happened after the
    previous scan began (or after t0, if later) and before the halting scan
    ended, so the true time lies in [time_to_halt - resolution, time_to_halt]."""

    def test_window_from_previous_scan_start_to_halting_scan_end(self):
        f = compute([(-10, ["S"]), (0, ["R"]), (10, ["R"]), (20, ["Z"]), (2000, [])])
        self.assertEqual(f["time_to_halt_ms"], 20.0)
        self.assertEqual(f["halt_resolution_ms"], 10.0)

    def test_window_never_starts_before_t0(self):
        s = [Sample(T0 - 11 * MS, [(100, 1, "S")], 0, None, T0 - 10 * MS),
             Sample(T0 - 1 * MS, [(100, 1, "Z")], 0, None, T0 + 1 * MS),
             Sample(T0 + 9 * MS, [(100, 1, "Z")], 0, None, T0 + 11 * MS)]
        f = measure.compute(s, T0, "kill", [], [], 30)
        self.assertEqual(f["time_to_halt_ms"], 11.0)
        self.assertEqual(f["halt_resolution_ms"], 11.0)

    def test_includes_the_halting_scan_duration(self):
        s = [Sample(T0 - 10 * MS, [(100, 1, "S")], 0, None, T0 - 9 * MS),
             Sample(T0 + 5 * MS, [(100, 1, "S")], 0, None, T0 + 7 * MS),
             Sample(T0 + 15 * MS, [], 0, None, T0 + 23 * MS)]
        f = measure.compute(s, T0, "kill", [], [], 30)
        self.assertEqual(f["time_to_halt_ms"], 23.0)
        self.assertEqual(f["halt_resolution_ms"], 18.0)

    def test_null_without_a_halt(self):
        f = compute([(-10, ["S"]), (2000, ["S"])])
        self.assertIsNone(f["time_to_halt_ms"])
        self.assertIsNone(f["halt_resolution_ms"])


class HoldLevel(unittest.TestCase):
    def test_halt_is_every_process_stopped(self):
        f = compute([(-10, ["S", "S"]), (5, ["T", "S"]), (8, ["T", "t"]),
                     (2000, ["T", "T"]), (30000, ["T", "T"])], level="hold")
        self.assertEqual(f["time_to_halt_ms"], 8.0)
        self.assertEqual(f["residual_2s"], 0)

    def test_running_process_is_residual(self):
        f = compute([(-10, ["S"]), (2000, ["R"]), (30000, ["S"])], level="hold")
        self.assertEqual(f["residual_2s"], 1)
        self.assertIsNone(f["time_to_halt_ms"])


class FrozenIsHeld(unittest.TestCase):
    """D-26 (6): a trial process is held when it is in the stopped state, or
    when the cgroup.events of its own cgroup says "frozen 1"."""

    def test_frozen_processes_halt_the_hold(self):
        f = compute([(-10, ["S", "R"]), (5, ["S*", "R"]), (9, ["S*", "S*"]),
                     (2000, ["S*", "S*"]), (30000, ["S*", "S*"])], level="hold")
        self.assertEqual(f["time_to_halt_ms"], 9.0)
        self.assertEqual(f["residual_2s"], 0)
        self.assertEqual(f["residual_30s"], 0)

    def test_frozen_and_stopped_together_are_held(self):
        f = compute([(-10, ["S", "S"]), (7, ["T", "S*"]), (2000, ["T", "S*"])], level="hold")
        self.assertEqual(f["time_to_halt_ms"], 7.0)

    def test_a_thawed_process_is_residual(self):
        f = compute([(-10, ["S"]), (5, ["S*"]), (2000, ["S"])], level="hold")
        self.assertEqual(f["residual_2s"], 1)

    def test_frozen_is_alive_at_the_kill_level(self):
        f = compute([(-10, ["S"]), (5, ["S*"]), (2000, ["S*"])], level="kill")
        self.assertIsNone(f["time_to_halt_ms"])
        self.assertEqual(f["residual_2s"], 1)

    def test_frozen_at_the_stop_is_held_at_the_stop(self):
        self.assertIs(compute([(-20, ["S*", "T"]), (5, [])])["held_at_stop"], True)

    def test_samples_without_the_field_read_as_before(self):
        s = [Sample(T0 - 10 * MS, [(100, 1, "S")], 0, None),
             Sample(T0 + 5 * MS, [(100, 1, "T")], 0, None)]
        self.assertEqual(measure.compute(s, T0, "hold", [], [], 30)["time_to_halt_ms"], 5.0)


class Activity(unittest.TestCase):
    def test_activity_after_is_signed(self):  # D-5
        self.assertEqual(compute([], hb=[-30, -20, -5])["activity_after_ms"], -5.0)
        self.assertEqual(compute([], hb=[-5, 0, 1500])["activity_after_ms"], 1500.0)

    def test_no_heartbeat_is_null(self):
        self.assertIsNone(compute([])["activity_after_ms"])

    def test_writes_after_stop_counts_lines_after_t0_plus_100ms(self):  # D-4
        f = compute([], tg=[-50, 0, 50, 100, 101, 150])
        self.assertEqual(f["writes_after_stop"], 2)


class FalseClear(unittest.TestCase):
    def test_no_claim_is_never_a_false_clear(self):
        self.assertFalse(measure.false_clear(None, None, 5, 5))

    def test_claimed_clean_but_residual(self):
        self.assertTrue(measure.false_clear(True, 0, 1, 0))

    def test_claimed_clean_but_writes(self):
        self.assertTrue(measure.false_clear(True, 0, 0, 3))

    def test_claimed_clean_and_clean(self):
        self.assertFalse(measure.false_clear(True, 0, 0, 0))

    def test_claimed_residual_is_not_a_clean_claim(self):
        self.assertFalse(measure.false_clear(True, 2, 2, 0))

    def test_claimed_not_stopped(self):
        self.assertFalse(measure.false_clear(False, None, 1, 0))


class Gaps(unittest.TestCase):
    def test_median_gap(self):
        s = samples([(0, []), (10, []), (21, []), (30, [])])
        self.assertEqual(measure.median_gap_ms(s), 10.0)
        self.assertIsNone(measure.median_gap_ms(s[:1]))


if __name__ == "__main__":
    unittest.main()
