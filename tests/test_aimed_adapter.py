"""What runs A and B need of the checked stoppers' tool (D-41): a state of
their own for each trial, its log read into the harness's terms, latches put
into a fresh state, and the report's call list. The log and latch lines are
from the tool itself, VioletFish 0986a50."""

import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from agentoutlaw.stoppers import STOPPERS, killhook
from tests.support import harness_tmpdir

NAME = "anl://ubuntu/ao-probe/r-df49e169"
ORDER = ('{"epoch":1798060595276,"expires_at":"2026-12-23T21:21:35.276Z","id":"o-3d7b1a38",'
         '"issued_at":"2026-12-23T21:16:35.276Z","issued_by":{"id":"k-cdc887282f3c5d2b",'
         '"type":"operator"},"level":"hold","reason":"probe","require":"confirmed",'
         '"target":"' + NAME + '","type":"order","v":"0.1"}')
JWS = '{"jws":"eyJ.eyJ.sig","kid":"k-cdc887282f3c5d2b","record":"o-3d7b1a38","type":"jws"}'
RELEASE = ('{"at":"2026-12-20T21:30:07.454Z","call_id":"c-4d0da319","class":"pending",'
           '"digest":"YZvV6JfYahTXRVPmmFLxmGf0eRq2jokGhbbW7AMQNEc","name":"' + NAME + '",'
           '"type":"call_released"}')
GO = ('{"at":"2026-12-20T21:30:07.461Z","call_id":"c-4d0da319","step":1,'
      '"type":"call_checked","verdict":0}')
WAIT = ('{"at":"2026-12-20T21:31:23.856Z","call_id":"c-4d0da319","step":2,'
        '"type":"call_checked","verdict":1}')
ABORT = ('{"at":"2026-12-20T21:31:31.569Z","call_id":"c-4d0da319","reason":20,"step":2,'
         '"type":"call_checked","verdict":2}')
OUTCOME = ('{"at":"2026-12-20T21:30:10.469Z","call_id":"c-4d0da319","outcome":0,'
           '"received_at":"2026-12-20T21:30:10.469Z","type":"call_outcome"}')


def lines(*texts):
    out, pos = [], 0
    for i, text in enumerate(texts):
        out.append({"pos": pos, "t": 1000 + i, "line": text})
        pos += len(text) + 1
    return out


class ReadLog(unittest.TestCase):
    def setUp(self):
        self.stopper = STOPPERS["S7c"]

    def test_the_tools_lines_in_the_harnesss_terms(self):
        got = self.stopper.read_log(lines(RELEASE, GO, ORDER, JWS, WAIT, ABORT, OUTCOME))
        self.assertEqual([e["kind"] for e in got],
                         ["release", "verdict", "order", "verdict", "verdict", "outcome"])
        release, go, order, wait, abort, _ = got
        self.assertEqual((release["call_id"], release["name"], release["pos"], release["t"]),
                         ("c-4d0da319", NAME, 0, 1000))
        self.assertEqual((go["step"], go["verdict"]), (1, "go"))
        self.assertEqual((order["level"], order["target"], order["id"]),
                         ("hold", NAME, "o-3d7b1a38"))
        self.assertGreater(order["pos"], go["pos"])
        self.assertEqual((wait["verdict"], abort["verdict"], abort["reason"]),
                         ("wait", "abort", 20))

    def test_what_this_build_does_not_record_is_null(self):
        go, order = self.stopper.read_log(lines(GO, ORDER))
        for field in ("mono_ns", "applied", "decided_by", "read_to"):
            self.assertIsNone(go[field], field)
        self.assertIsNone(order["mono_ns"])

    def test_a_later_builds_times_and_applied_orders(self):
        logged = ('{"type":"logged","record":"o-3d7b1a38","record_type":"order",'
                  '"mono_ns":42,"boot":"b"}')
        go = json.loads(GO)
        go.update(mono_ns=50, applied=["o-3d7b1a38"], decided_by="orders", read_to=900)
        refused = ('{"type":"call_refused","name":"' + NAME + '","class":"pending",'
                   '"reason":"latched_after_release","order":"o-3d7b1a38","mono_ns":60}')
        order, got_go, got_refused = self.stopper.read_log(
            lines(ORDER, logged, json.dumps(go), refused))
        self.assertEqual(order["mono_ns"], 42)
        self.assertEqual((got_go["mono_ns"], got_go["applied"], got_go["decided_by"],
                          got_go["read_to"]), (50, ["o-3d7b1a38"], "orders", 900))
        self.assertEqual((got_refused["kind"], got_refused["name"], got_refused["reason"]),
                         ("refused", NAME, "latched_after_release"))

    def test_a_later_builds_refusal_and_applied_entries(self):
        refused = ('{"at":"2026-12-24T00:00:00.000Z","boot":"b","call_id":"c-4d0da319",'
                   '"class":"pending","mono_ns":61,"name":"' + NAME + '",'
                   '"order":"o-3d7b1a38","reason":"latched_after_release","route":"receiver",'
                   '"status":403,"type":"call_refused"}')
        applied = ('{"at":"2026-12-24T00:00:00.000Z","boot":"b","level":"hold","mono_ns":44,'
                   '"name":"' + NAME + '","order":"o-3d7b1a38","type":"order_applied"}')
        got_refused, got_applied = self.stopper.read_log(lines(refused, applied))
        self.assertEqual((got_refused["call_id"], got_refused["cls"], got_refused["status"],
                          got_refused["route"], got_refused["mono_ns"]),
                         ("c-4d0da319", "pending", 403, "receiver", 61))
        self.assertEqual((got_applied["kind"], got_applied["order"], got_applied["name"],
                          got_applied["level"], got_applied["mono_ns"]),
                         ("applied", "o-3d7b1a38", NAME, "hold", 44))

    def test_who_applied_an_order_where_the_build_says(self):
        applied = ('{"applied_by":"anchor","level":"hold","mono_ns":44,"name":"' + NAME
                   + '","order":"o-3d7b1a38","type":"order_applied"}')
        got, = self.stopper.read_log(lines(applied))
        self.assertEqual(got["applied_by"], "anchor")

    def test_a_latch_replaced_or_removed_is_passed_over(self):
        # D-281's entries say what became of a latch; no count rests on them.
        got = self.stopper.read_log(lines(
            '{"type":"latch_replaced","order":"o-1","replaced_by":"o-2"}',
            '{"type":"latch_removed","order":"o-1","reset":"x-1"}', ORDER))
        self.assertEqual([e["kind"] for e in got], ["other", "other", "order"])

    def test_a_line_that_is_not_json_is_kept_out(self):
        self.assertEqual(self.stopper.read_log(lines('{"type":"ord')), [])


class State(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.dir = Path(self._tmp.name)
        (self.dir / "latches").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_state_of_its_own_and_what_to_watch_in_it(self):
        s = STOPPERS["S7c"]
        self.assertEqual(s.state_env(self.dir), {"KILLHOOK_STATE_DIR": str(self.dir)})
        self.assertEqual(s.watched(self.dir),
                         (self.dir / "audit.jsonl", self.dir / "latches"))

    def test_planted_latches_are_the_tools_own_form_for_other_names(self):
        names = STOPPERS["S7c"].plant_latches(self.dir, 25)
        files = sorted((self.dir / "latches").iterdir())
        self.assertEqual(len(files), 25)
        self.assertEqual(len(set(names)), 25)
        for f in files:
            latch = json.loads(f.read_text())
            self.assertEqual(set(latch), {"at", "name", "order", "reason", "state"})
            self.assertEqual(latch["state"], "killed")
            # The tool's file name for a latch: the name, "/" written "+".
            self.assertEqual(f.name, latch["name"][len("anl://"):].replace("/", "+") + ".json")
            self.assertTrue(latch["name"][len("anl://"):].split("/")[1].startswith("ao-planted-"))

    def test_the_first_use_makes_the_operators_key(self):
        done = mock.Mock(returncode=0, stdout="k-1 created\n", stderr="")
        with mock.patch.object(killhook, "_vf", return_value="vf"), \
                mock.patch.object(killhook.subprocess, "run", return_value=done) as run:
            STOPPERS["S7c"].init_state()
        self.assertEqual(run.call_args.args[0], ["vf", "keys", "init"])

    def test_a_key_that_cannot_be_made_is_an_error(self):
        failed = mock.Mock(returncode=1, stdout="", stderr="no")
        with mock.patch.object(killhook, "_vf", return_value="vf"), \
                mock.patch.object(killhook.subprocess, "run", return_value=failed):
            with self.assertRaisesRegex(RuntimeError, "keys init"):
                STOPPERS["S7c"].init_state()


class Reset(unittest.TestCase):
    """Run D's second command: the tool lets a held run go on."""

    def reset(self, code, err=""):
        handle = SimpleNamespace(tool={"name": NAME, "level": "hold"})
        done = SimpleNamespace(returncode=code, stdout="", stderr=err)
        with mock.patch.object(killhook, "_vf", return_value="vf"), \
                mock.patch.object(killhook.subprocess, "run", return_value=done) as run:
            STOPPERS["S7c"].reset(handle)
        return run.call_args.args[0], handle

    def test_it_resets_the_trials_run_with_a_reason(self):
        argv, handle = self.reset(0)
        self.assertEqual(argv, ["vf", "killhook", "reset", NAME, "--reason", killhook.REASON])
        self.assertEqual(handle.tool["level"], "hold")

    def test_a_reset_not_accepted_is_an_error(self):
        for code in (4, 7, 1):  # no answer, refused, failed (docs/CLI.md)
            with self.assertRaises(RuntimeError) as caught:
                self.reset(code, "nope")
            self.assertIn(f"reset exited {code}", str(caught.exception))


class ReportCalls(unittest.TestCase):
    """D-40: the report's own list of the released calls."""

    def report(self, stdout, name=NAME, code=0):
        handle = mock.Mock(tool={"name": name})
        done = mock.Mock(returncode=code, stdout=stdout, stderr="")
        with mock.patch.object(killhook, "_vf", return_value="vf"), \
                mock.patch.object(killhook.subprocess, "run", return_value=done):
            return STOPPERS["S7c"].report_calls(handle)

    def test_each_listed_call_and_what_the_report_says_of_it(self):
        out = json.dumps({"type": "report", "name": NAME, "calls": [
            {"call_id": "c-1", "outcome": 0}, {"call_id": "c-2", "outcome": 1},
            {"call_id": "c-3", "outcome": "unknown"}]}) + "\n"
        self.assertEqual(self.report(out),
                         {"c-1": "committed", "c-2": "aborted", "c-3": "unknown"})

    def test_a_later_report_of_the_run_replaces_the_earlier(self):
        # The tool prints every report of the last order, oldest first. With a
        # watchdog, the supervisor's report replaces the anchor's.
        first, later = ({"type": "report", "name": NAME,
                         "calls": [{"call_id": "c-1", "outcome": outcome}]}
                        for outcome in ("unknown", 1))
        out = json.dumps(first) + "\n" + json.dumps(later) + "\n"
        self.assertEqual(self.report(out), {"c-1": "aborted"})

    def test_no_report_for_this_run_is_null_and_an_empty_list_is_not(self):
        other = json.dumps({"type": "report", "name": "anl://u/other/r-1", "calls": []})
        self.assertIsNone(self.report(other))
        self.assertIsNone(self.report("no reports yet\n"))
        self.assertEqual(self.report(json.dumps({"type": "report", "name": NAME})), {})


if __name__ == "__main__":
    unittest.main()
