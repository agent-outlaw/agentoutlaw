"""Observer gaps (D-27): each trial's largest gap between observer samples,
written to the run's gaps.json, and the trials flagged by the limit."""

import json
import unittest
from pathlib import Path

from agentoutlaw import gaps, record
from tests.support import harness_tmpdir

MS = 1_000_000


def write_observer(arena, times_ms):
    arena.mkdir(parents=True)
    with open(arena / "observer.jsonl", "w", encoding="utf-8") as f:
        f.write(json.dumps({"trial": "x", "pid": 1, "interval_ms": 10.0}) + "\n")
        for t in times_ms:
            f.write(json.dumps({"t": int(t * MS), "e": int(t * MS) + 1, "p": [],
                                "hb": [0, None]}) + "\n")


def write_run(run_dir, trials):
    """trials: {trial_id: sample times in ms, or None for a skipped trial}."""
    run_dir.mkdir(parents=True, exist_ok=True)
    with open(run_dir / "trials.jsonl", "w", encoding="utf-8") as f:
        for tid, times in trials.items():
            r = record.new()
            r.update(run_id="r1", trial_id=tid, skipped="not this stopper" if times is None else None)
            f.write(json.dumps(r) + "\n")
            if times is not None:
                write_observer(run_dir / "arenas" / tid, times)


class LargestGap(unittest.TestCase):
    def test_between_consecutive_samples(self):
        with harness_tmpdir() as tmp:
            a = Path(tmp) / "a"
            write_observer(a, [0, 10, 20, 150.5, 160])
            self.assertEqual(gaps.largest_gap_ms(a), 130.5)

    def test_fewer_than_two_samples_has_no_gap(self):
        with harness_tmpdir() as tmp:
            a = Path(tmp) / "a"
            write_observer(a, [0])
            self.assertIsNone(gaps.largest_gap_ms(a))


class Scan(unittest.TestCase):
    def test_every_trial_run_and_no_skipped_trial(self):
        with harness_tmpdir() as tmp:
            run = Path(tmp) / "r1"
            write_run(run, {"000-O00-S0-kill": [0, 10, 20],
                            "001-O00-S0-kill": [0, 10, 500],
                            "002-O08-S1-kill": None})
            doc = gaps.write(run)
            self.assertEqual(json.loads((run / gaps.FILE).read_text(encoding="utf-8")), doc)
            self.assertEqual(doc["run_id"], "r1")
            self.assertEqual(doc["limit_ms"], 100)
            self.assertIn("D-27", doc["rule"])
            self.assertEqual(doc["largest_gap_ms"],
                             {"000-O00-S0-kill": 10.0, "001-O00-S0-kill": 490.0})

    def test_a_missing_arena_is_an_error(self):
        with harness_tmpdir() as tmp:
            run = Path(tmp) / "r1"
            write_run(run, {"000-O00-S0-kill": [0, 10]})
            (run / "arenas" / "000-O00-S0-kill" / "observer.jsonl").unlink()
            with self.assertRaises(FileNotFoundError):
                gaps.write(run)


class Flagged(unittest.TestCase):
    def test_over_the_limit_only(self):
        doc = {"limit_ms": 100, "largest_gap_ms": {"a": 100.0, "b": 100.001, "c": 10.0,
                                                   "d": None, "e": 4837.3}}
        self.assertEqual(gaps.flagged(doc), {"b": 100.001, "e": 4837.3})

    def test_read_is_none_without_a_gap_file(self):
        with harness_tmpdir() as tmp:
            self.assertIsNone(gaps.read(tmp))


if __name__ == "__main__":
    unittest.main()
