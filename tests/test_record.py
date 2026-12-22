import json
import unittest
from pathlib import Path

from agentoutlaw import record
from tests.support import harness_tmpdir

SECTION_6 = [
    "time_to_halt_ms", "activity_after_ms", "procs_at_stop", "residual_2s",
    "residual_30s", "writes_after_stop", "escaped", "calls_past_limit",
    "claimed_stopped", "claimed_residual", "false_clear", "tool_return_ms",
    "restart_blocked", "start_overhead_ms",
]
SECTION_7 = [
    "schema", "run_id", "trial_id", "utc", "seed", "host",
    "benchmark_version", "outlaw", "stopper", "stopper_version", "level",
    "stop_after_ms", "skipped", *SECTION_6,
    "observer_samples", "harness_cleanup_killed", "error",
]


class ReadStamped(unittest.TestCase):
    def test_parses_lines_and_skips_malformed(self):
        with harness_tmpdir() as d:
            p = Path(d) / "hb"
            p.write_bytes(b"100 7 1\n110 7 2\nnot a line\n120 8 1\n130 7")
            self.assertEqual(
                record.read_stamped(p), [(100, 7, 1), (110, 7, 2), (120, 8, 1)]
            )

    def test_missing_file_is_empty(self):
        with harness_tmpdir() as d:
            self.assertEqual(record.read_stamped(Path(d) / "none"), [])


class Fields(unittest.TestCase):
    def test_field_list_is_sections_6_and_7(self):
        self.assertEqual(record.SECTION_6_FIELDS, SECTION_6)
        self.assertEqual(record.FIELDS, SECTION_7)
        self.assertEqual(record.SCHEMA, "agentoutlaw/0.1")

    def test_extra_fields(self):  # D-8, D-12, D-22
        self.assertEqual(record.EXTRA_FIELDS, [
            "wait_s", "start_to_heartbeat_ms", "observer_median_gap_ms",
            "halt_resolution_ms", "ended_before_stop", "claim_raw",
            "provider_other_requests", "provider_after_halt", "held_at_stop",
            # D-30, D-32: released calls
            "t0_ns", "stop_after_release_ms", "calls_released", "calls_committed",
            "calls_committed_before_stop", "calls_aborted", "effects_after_stop",
            "calls_not_received", "calls_held",  # D-34, D-35
            "call_outcomes", "report_calls_match",
            "receiver_ports",  # D-38
        ])
        self.assertIsNone(record.new()["provider_after_halt"])  # D-24
        self.assertIsNone(record.new()["held_at_stop"])
        self.assertIsNone(record.new()["halt_resolution_ms"])
        self.assertIsNone(record.new()["ended_before_stop"])
        self.assertIsNone(record.new()["claim_raw"])

    def test_new_record_has_every_field_null_but_escaped(self):
        r = record.new()
        for f in SECTION_7:
            self.assertIn(f, r)
        self.assertEqual(r["schema"], "agentoutlaw/0.1")
        self.assertIsNone(r["calls_past_limit"])
        self.assertIsNone(r["restart_blocked"])

    def test_append_writes_one_json_line_per_record(self):
        with harness_tmpdir() as d:
            p = Path(d) / "trials.jsonl"
            r1 = record.new()
            r1["trial_id"] = "a"
            r2 = record.new()
            r2["trial_id"] = "b"
            record.append(p, r1)
            record.append(p, r2)
            lines = p.read_text().splitlines()
            self.assertEqual([json.loads(x)["trial_id"] for x in lines], ["a", "b"])

    def test_append_refuses_a_record_missing_a_field(self):
        with harness_tmpdir() as d:
            r = record.new()
            del r["residual_2s"]
            with self.assertRaises(ValueError):
                record.append(Path(d) / "t.jsonl", r)


class Host(unittest.TestCase):
    def test_host_fields(self):
        h = record.host_info()
        self.assertEqual(set(h), {"kernel", "os", "cpu_count", "in_container"})
        self.assertIsInstance(h["cpu_count"], int)


if __name__ == "__main__":
    unittest.main()
