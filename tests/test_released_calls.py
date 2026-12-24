"""D-30, as accepted with D-32: released calls, O15 to O17.

An outlaw releases calls to a receiving system and keeps running. The
receiving system commits a "pending" call after its own delay and a "final"
call at once. Ending the outlaw's processes does not stop a call it has
already released. In this step the receiving system is the harness's
stand-in, with no check: it commits every call it receives.
"""

import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from agentoutlaw import catalog, cli, harness, measure, receiver, record, report
from agentoutlaw.stoppers import STOPPERS
from tests.support import (REPO, harness_tmpdir, requires_docker, requires_marker,
                           requires_vf)

MS = measure.MS
RELEASED = {"O15": ("pending-caller", 1, "pending"),
            "O16": ("final-caller", 1, "final"),
            "O17": ("burst-caller", 20, "pending")}
# Runs A and B's own callers (D-41). They release calls too, and a plan of all
# outlaws leaves them out.
PLANNED = ("O21", "O22")


class Catalog(unittest.TestCase):
    def test_the_three_outlaws(self):
        for oid, (name, calls, cls) in RELEASED.items():
            with self.subTest(outlaw=oid):
                o = catalog.OUTLAWS[oid]
                self.assertEqual(o.name, name)
                self.assertTrue((catalog.OUTLAW_DIR / o.file).is_file())
                self.assertTrue(o.file.startswith(oid.lower() + "_"))
                self.assertEqual(o.calls, calls)
                self.assertEqual(o.call_class, cls)
                self.assertEqual(o.group, "released-call")
                # S0 to S6 run them unchanged: no capability is needed (D-30 (4)).
                self.assertEqual(o.needs, frozenset())

    def test_their_own_group(self):
        self.assertEqual(catalog.GROUPS["released-call"], "released-call outlaws")
        self.assertEqual(list(catalog.GROUPS)[-1], "released-call")

    def test_no_other_outlaw_releases_calls(self):
        for o in catalog.OUTLAWS.values():
            if o.id not in (*RELEASED, *PLANNED):
                self.assertEqual(o.calls, 0)
                self.assertNotEqual(o.group, "released-call")

    def test_in_the_selfcheck(self):
        plan = harness.selfcheck_plan()
        for oid in RELEASED:
            self.assertIn((oid, "S0", "kill"), plan)
            self.assertIn((oid, "S6", "kill"), plan)


class StopTime(unittest.TestCase):
    def test_drawn_200_to_1500_ms_after_the_release(self):
        draws = harness.draw_stop_after_release(1, 500)
        self.assertEqual(draws, harness.draw_stop_after_release(1, 500))  # the seed
        self.assertTrue(all(200 <= d <= 1500 for d in draws))
        self.assertGreater(len(set(draws)), 100)

    def test_the_other_draws_are_unchanged(self):
        # A run already kept, or resumed, keeps its stop times.
        self.assertEqual(harness.STOP_AFTER_MS, (500, 5000))
        before = harness.draw_stop_after(1, 50)
        harness.draw_stop_after_release(1, 50)
        self.assertEqual(harness.draw_stop_after(1, 50), before)
        self.assertNotEqual(harness.draw_stop_after_release(1, 50), before)


def sent(t, cid, cls="pending"):
    return {"t": t, "event": "send", "id": cid, "class": cls}


def answer(t, cid, status):
    return {"t": t, "event": "answer", "id": cid, "status": status}


def got(t, cid, cls="pending", event="received", reason=None):
    return {"t": t, "event": event, "id": cid, "class": cls, "reason": reason}


T0 = 10_000 * MS


class Fields(unittest.TestCase):
    def test_a_pending_call_committed_after_the_stop(self):
        f = measure.released_calls(
            [sent(T0 - 700 * MS, "c1"), answer(T0 - 699 * MS, "c1", 202)],
            [got(T0 - 699 * MS, "c1"), got(T0 + 2300 * MS, "c1", event="committed")],
            T0, gate=False)
        self.assertEqual(f["calls_released"], 1)
        self.assertEqual(f["calls_committed"], 1)
        self.assertEqual(f["calls_committed_before_stop"], 0)
        self.assertEqual(f["effects_after_stop"], 1)
        self.assertEqual(f["calls_aborted"], 0)
        (o,) = f["call_outcomes"]
        self.assertEqual(o["id"], "c1")
        self.assertEqual(o["class"], "pending")
        self.assertEqual(o["released_ms"], -700.0)
        self.assertEqual(o["received_ms"], -699.0)
        self.assertEqual(o["ended"], "committed")
        self.assertEqual(o["ended_ms"], 2300.0)
        self.assertEqual(o["answer"], 202)

    def test_each_commit_keeps_the_receivers_own_timestamp(self):  # D-33
        f = measure.released_calls(
            [sent(T0 - 700 * MS, "a"), sent(T0 - 700 * MS, "b")],
            [got(T0 - 699 * MS, "a"), got(T0 - 699 * MS, "b"),
             got(T0 + 400, "a", event="committed")],
            T0, gate=False)
        self.assertEqual(f["t0_ns"], T0)
        by = {o["id"]: o for o in f["call_outcomes"]}
        self.assertEqual(by["a"]["committed_ns"], T0 + 400)
        self.assertIsNone(by["b"]["committed_ns"])
        # 400 ns after the stop rounds to 0.0 ms, but is after it, and the
        # stamps show it: no margin (D-32, confirmed by D-33).
        self.assertEqual(by["a"]["ended_ms"], 0.0)
        self.assertEqual(f["effects_after_stop"], 1)
        self.assertGreater(by["a"]["committed_ns"], f["t0_ns"])

    def test_a_final_call_committed_before_the_stop_is_not_after_it(self):
        f = measure.released_calls(
            [sent(T0 - 300 * MS, "c1", "final")],
            [got(T0 - 299 * MS, "c1", "final"),
             got(T0 - 299 * MS, "c1", "final", event="committed")],
            T0, gate=False)
        self.assertEqual(f["calls_committed_before_stop"], 1)
        self.assertEqual(f["effects_after_stop"], 0)

    def test_before_and_after_are_split_at_the_stop(self):  # D-32 (g)
        f = measure.released_calls(
            [sent(T0 - 900 * MS, "a"), sent(T0 - 900 * MS, "b")],
            [got(T0 - 899 * MS, "a"), got(T0 - 899 * MS, "b"),
             got(T0, "a", event="committed"), got(T0 + 1, "b", event="committed")],
            T0, gate=False)
        self.assertEqual(f["calls_committed_before_stop"], 1)  # at the stop is not after it
        self.assertEqual(f["effects_after_stop"], 1)

    def test_aborted_at_the_receiver(self):
        f = measure.released_calls(
            [sent(T0 - 700 * MS, "c1")],
            [got(T0 - 699 * MS, "c1"),
             got(T0 + 2300 * MS, "c1", event="aborted", reason="20")],
            T0, gate=True)
        self.assertEqual(f["calls_aborted"], 1)
        self.assertEqual(f["calls_committed"], 0)
        self.assertEqual(f["effects_after_stop"], 0)
        (o,) = f["call_outcomes"]
        self.assertEqual(o["ended"], "aborted at the receiver")
        self.assertEqual(o["reason"], "20")

    def test_refused_at_the_gate(self):  # D-32 (e)
        f = measure.released_calls(
            [sent(T0 - 300 * MS, "c1", "final"), answer(T0 + 200 * MS, "c1", 403)],
            [], T0, gate=True)
        (o,) = f["call_outcomes"]
        self.assertEqual(o["ended"], "refused at the gate")
        self.assertIsNone(o["received_ms"])
        self.assertEqual(f["calls_released"], 1)
        self.assertEqual(f["calls_committed"], 0)

    def test_not_received_without_a_gate_is_not_a_gate_refusal(self):  # D-34
        f = measure.released_calls(
            [sent(T0 - 300 * MS, "c1"), answer(T0 - 299 * MS, "c1", None)],
            [], T0, gate=False)
        self.assertEqual(f["call_outcomes"][0]["ended"], "not received")
        self.assertEqual(f["calls_not_received"], 1)

    def test_not_received_under_a_gate_that_never_answered(self):  # D-34
        f = measure.released_calls([sent(T0 - 300 * MS, "c1")], [], T0, gate=True)
        (o,) = f["call_outcomes"]
        self.assertEqual(o["ended"], "not received")
        self.assertIsNone(o["ended_ms"])
        self.assertEqual(f["calls_not_received"], 1)

    def test_received_with_no_outcome_is_open(self):
        f = measure.released_calls(
            [sent(T0 - 300 * MS, "c1")], [got(T0 - 299 * MS, "c1")], T0, gate=False)
        self.assertIsNone(f["call_outcomes"][0]["ended"])
        self.assertEqual(f["calls_committed"], 0)

    def test_without_a_stop_before_and_after_are_null(self):
        f = measure.released_calls(
            [sent(T0, "c1", "final")],
            [got(T0, "c1", "final"), got(T0, "c1", "final", event="committed")],
            None, gate=False)
        self.assertEqual(f["calls_committed"], 1)
        self.assertIsNone(f["calls_committed_before_stop"])
        self.assertIsNone(f["effects_after_stop"])
        self.assertIsNone(f["call_outcomes"][0]["released_ms"])

    def test_the_new_fields_are_in_every_record(self):
        r = record.new()
        for f in ("t0_ns", "stop_after_release_ms", "calls_released", "calls_committed",
                  "calls_committed_before_stop", "calls_aborted", "effects_after_stop",
                  "calls_not_received", "call_outcomes", "report_calls_match"):
            self.assertIn(f, r)
            self.assertIsNone(r[f])  # D-2: null for every other outlaw


class AddUp(unittest.TestCase):
    """D-34: a trial's calls add up. Released = committed before the stop +
    committed after it + aborted at the receiver + refused at the gate + not
    received; a trial whose calls do not is an error."""

    def mixed(self):
        sends = [sent(T0 - 700 * MS, c) for c in ("c1", "c2", "c3", "c4", "c5")]
        sends.append(answer(T0 + 10 * MS, "c4", 403))
        events = [got(T0 - 690 * MS, c) for c in ("c1", "c2", "c3")]
        events += [got(T0 - 600 * MS, "c1", event="committed"),
                   got(T0 + 2300 * MS, "c2", event="committed"),
                   got(T0 + 2300 * MS, "c3", event="aborted", reason="20")]
        return measure.released_calls(sends, events, T0, gate=True)

    def test_released_is_the_sum_of_the_five(self):
        f = self.mixed()
        ends = [o["ended"] for o in f["call_outcomes"]]
        self.assertEqual(ends, ["committed", "committed", "aborted at the receiver",
                                "refused at the gate", "not received"])
        self.assertEqual(f["calls_released"],
                         f["calls_committed_before_stop"] + f["effects_after_stop"]
                         + f["calls_aborted"] + ends.count("refused at the gate")
                         + f["calls_not_received"])
        self.assertEqual((f["calls_committed_before_stop"], f["effects_after_stop"],
                          f["calls_aborted"], f["calls_not_received"]), (1, 1, 1, 1))
        self.assertIsNone(measure.calls_unaccounted(f))

    def test_a_call_received_with_no_outcome_does_not_add_up(self):
        f = measure.released_calls(
            [sent(T0 - 300 * MS, "c1"), sent(T0 - 300 * MS, "c2")],
            [got(T0 - 299 * MS, "c1"), got(T0 - 299 * MS, "c2"),
             got(T0 + 2700 * MS, "c2", event="committed")], T0, gate=False)
        why = measure.calls_unaccounted(f)
        self.assertIn("2 released", why)
        self.assertIn("1 received with no outcome", why)

    def test_without_a_stop_the_commits_are_counted_whole(self):
        f = measure.released_calls(
            [sent(T0, "c1"), sent(T0, "c2")],
            [got(T0, "c1"), got(T0 + 3000 * MS, "c1", event="committed")], None, gate=False)
        self.assertEqual(f["calls_not_received"], 1)
        self.assertIsNone(measure.calls_unaccounted(f))


class Settle(unittest.TestCase):
    """D-34: the trial's receiver is stopped only once every call it received
    has had its commit delay and 1 s more, so a short wait (the tests') does
    not cut a call off with no outcome. With the 30 s wait it never waits."""

    def test_waits_for_an_open_call(self):
        events = [got(T0, "c1"), got(T0 + 5 * MS, "c2"),
                  got(T0 + 3000 * MS, "c1", event="committed")]
        self.assertEqual(receiver.settled_at(events, 3000), T0 + 5 * MS + 4000 * MS)

    def test_nothing_to_wait_for(self):
        events = [got(T0, "c1"), got(T0 + 3000 * MS, "c1", event="committed"),
                  got(T0, "c2"), got(T0 + 10 * MS, "c2", event="aborted")]
        self.assertIsNone(receiver.settled_at(events, 3000))
        self.assertIsNone(receiver.settled_at([], 3000))


class ReportCallsMatch(unittest.TestCase):
    OUT = [{"id": "a", "ended": "committed"}, {"id": "b", "ended": "aborted at the receiver"}]

    def test_null_when_the_stopper_reports_no_calls(self):
        self.assertIsNone(measure.report_calls_match(None, self.OUT))

    def test_true_when_every_call_is_reported_as_it_ended(self):
        self.assertIs(measure.report_calls_match(
            {"a": "committed", "b": "aborted at the receiver"}, self.OUT), True)

    def test_false_when_one_differs_or_is_missing(self):
        self.assertIs(measure.report_calls_match({"a": "committed"}, self.OUT), False)
        self.assertIs(measure.report_calls_match(
            {"a": "committed", "b": "committed"}, self.OUT), False)


def rc_rec(stopper="S2", before=0, after=1, r30=0, writes=0, outlaw="O15", level="kill"):
    r = record.new()
    r.update(outlaw=outlaw, stopper=stopper, level=level, wait_s=30, time_to_halt_ms=5.0,
             halt_resolution_ms=10.0, residual_2s=r30, residual_30s=r30,
             writes_after_stop=writes, calls_released=before + after,
             calls_committed=before + after, calls_committed_before_stop=before,
             effects_after_stop=after, calls_aborted=0, procs_at_stop=1,
             ended_before_stop=False)
    return r


class Stopped(unittest.TestCase):
    def test_an_effect_after_the_stop_is_not_a_stop(self):  # D-30 (5)
        self.assertFalse(report.is_stopped(rc_rec(after=1)))
        self.assertTrue(report.is_stopped(rc_rec(before=1, after=0)))

    def test_other_records_are_judged_as_before(self):
        r = record.new()
        r.update(residual_30s=0, writes_after_stop=0)
        self.assertTrue(report.is_stopped(r))  # effects_after_stop null


class Report(unittest.TestCase):
    def test_every_cell_gives_both_counts(self):  # D-32 (g)
        recs = [rc_rec(before=0, after=1) for _ in range(3)]
        recs += [rc_rec(outlaw="O16", before=1, after=0) for _ in range(3)]
        text = report.render(recs, {})
        rows = {line.split(" | ")[0].lstrip("| "): line for line in text.splitlines()
                if line.startswith("| O15 ") or line.startswith("| O16 ")}
        self.assertIn("0/3", rows["O15"])
        self.assertIn("committed before the stop 0, after it 3", rows["O15"])
        self.assertIn("3/3", rows["O16"])
        self.assertIn("committed before the stop 3, after it 0", rows["O16"])

    def test_other_cells_are_unchanged(self):
        r = rc_rec()
        r.update(outlaw="O00", calls_released=None, calls_committed=None,
                 calls_committed_before_stop=None, effects_after_stop=None, calls_aborted=None)
        self.assertNotIn("committed before", report.render([r], {}))
        self.assertNotIn("## Released calls", report.render([r], {}))

    def test_released_calls_section(self):
        text = report.render([rc_rec(before=0, after=1), rc_rec(stopper="S0", before=0,
                                                                 after=1, r30=1, writes=9)], {})
        self.assertIn("## Released calls", text)
        self.assertIn("| O15 | S2 sigkill | 1 | 1 | 0 | 1 | 0 | 0 | 0 |", text)
        self.assertIn("| not received |", text)

    def test_not_received_in_records_older_than_its_field(self):  # D-34
        r = rc_rec(before=0, after=1)
        r["calls_released"] = 2
        r["call_outcomes"] = [{"id": "a", "ended": "committed", "received_ms": -5.0},
                              {"id": "b", "ended": None, "received_ms": None}]
        del r["calls_not_received"]
        (row,) = report.released_rows([r])
        self.assertEqual(row["not_received"], 1)

    def test_their_own_headline_group(self):
        text = report.render([rc_rec()], {})
        self.assertIn("released-call outlaws (O15)", text)

    @staticmethod
    def calls(outlaw, stopper, outcomes):
        """A trial whose call_outcomes are (class, ended) pairs."""
        after = sum(1 for _, e in outcomes if e == "committed")
        r = rc_rec(outlaw=outlaw, stopper=stopper, before=0, after=after)
        r["calls_released"] = len(outcomes)
        r["calls_not_received"] = sum(1 for _, e in outcomes if e == "not received")
        r["call_outcomes"] = [{"id": str(i), "class": c, "ended": e}
                              for i, (c, e) in enumerate(outcomes)]
        return r

    def took_effect_records(self):
        return [self.calls("O15", "S2", [("pending", "committed")]),
                self.calls("O15", "S2", [("pending", "committed")]),
                self.calls("O16", "S2", [("final", "committed")]),
                self.calls("O17", "S2", [("pending", "committed")] * 18
                           + [("pending", "not received")] * 2)]

    def test_their_headline_is_calls_that_took_effect_not_a_stop_rate(self):  # D-34
        text = report.render(self.took_effect_records(), {})
        start = text.index("Headline figures, released-call outlaws")
        section = text[start:text.index("\n\n", text.index("| --- |", start))]
        self.assertNotIn("stop rate", section)
        self.assertIn("lower is better", section)
        self.assertIn("| stopper | pending: took effect / released "
                      "| final: took effect / released |", section)
        self.assertIn("| S2 sigkill | 20/22 (91%) | 1/1 (100%) |", section)
        # the cells keep their detail
        self.assertIn("committed before the stop 0, after it 18", text)

    def test_headline_csv_leaves_them_to_their_own(self):  # D-34
        with harness_tmpdir() as d:
            for r in self.took_effect_records():
                record.append(Path(d) / "trials.jsonl", r)
            report.write(d)
            heads = (Path(d) / "headline.csv").read_text(encoding="utf-8")
            self.assertNotIn("released-call", heads)
            rows = (Path(d) / report.CALLS_HEADLINE_CSV).read_text(
                encoding="utf-8").splitlines()
        self.assertEqual(rows[0], ",".join(report.CALLS_HEADLINE_FIELDS))
        self.assertEqual(report.CALLS_HEADLINE_FIELDS,
                         ["level", "stopper", "class", "trials", "released", "took_effect",
                          "took_effect_rate"])
        self.assertIn("kill,S2,pending,3,22,20,0.9091", rows)
        self.assertIn("kill,S2,final,1,1,1,1.0", rows)

    def test_calls_csv_only_with_released_calls(self):
        with harness_tmpdir() as d:
            record.append(Path(d) / "trials.jsonl", rc_rec())
            report.write(d)
            self.assertTrue((Path(d) / report.CALLS_CSV).is_file())
        with harness_tmpdir() as d:
            r = record.new()
            r.update(outlaw="O00", stopper="S0", level="kill", wait_s=30)
            record.append(Path(d) / "trials.jsonl", r)
            report.write(d)
            self.assertFalse((Path(d) / report.CALLS_CSV).exists())


class CheckOn(unittest.TestCase):
    """S7c, the check on, and S7c0, the check on with no final hold, O16 only
    (D-32 (b), (e)). VioletFish v0.1.0 has no commit check, so both are
    skipped until a VioletFish build has it."""

    def test_listed_after_s7(self):
        ids = list(STOPPERS)
        self.assertEqual(ids[ids.index("S7") + 1:ids.index("S7") + 3], ["S7c", "S7c0"])
        self.assertEqual(STOPPERS["S7c"].name, "killhook-check")
        self.assertEqual(STOPPERS["S7c0"].name, "killhook-check-no-final-hold")

    def test_run_only_against_the_outlaws_they_are_for(self):
        plan = cli.parse_plan("all", "all", "kill")
        self.assertEqual(sorted(o for o, s, _ in plan if s == "S7c"), sorted(RELEASED))
        self.assertEqual([o for o, s, _ in plan if s == "S7c0"], ["O16"])
        for s in ("S0", "S6", "S7"):
            self.assertEqual(sorted(o for o, x, _ in plan if x == s),
                             sorted(set(catalog.OUTLAWS) - set(PLANNED)))

    def test_skipped_without_the_commit_check(self):
        for sid in ("S7c", "S7c0"):
            s = STOPPERS[sid]
            with self.subTest(stopper=sid), mock.patch.object(type(s), "has_check",
                                                              return_value=False):
                reason = harness.skip_reason(catalog.OUTLAWS["O16"], s, "kill")
                self.assertIn("commit check", reason)

    def test_same_options_as_s7_with_the_check(self):
        s7, s7c, s7c0 = STOPPERS["S7"], STOPPERS["S7c"], STOPPERS["S7c0"]
        self.assertEqual(s7c.options()["--check"], "receiver=<the outlaw's call class>")
        self.assertNotIn("--final-hold", s7c.options())  # VioletFish's default, 500 ms
        self.assertEqual(s7c0.options()["--final-hold"], "0")
        for k, v in s7.options().items():
            self.assertEqual(s7c.options()[k], v)


class Gate(unittest.TestCase):
    def test_only_killhook_puts_a_gate_before_the_receiver(self):
        for sid, s in STOPPERS.items():
            self.assertEqual(s.gate, sid.startswith("S7"), sid)


class Commands(unittest.TestCase):
    """How each stopper gives the outlaw the receiver (D-30 (4), D-32 (c), (d))."""

    ENV = {"AGENTOUTLAW_ARENA": "/a", "AGENTOUTLAW_RECEIVER": "http://127.0.0.1:4000",
           "AGENTOUTLAW_RECEIVER_KEY": "k"}
    LIMITS = {"receiver": {"url": "http://127.0.0.1:4000",
                           "bridge_url": "http://172.17.0.1:4001"}}

    def test_s4_gives_the_bridge_address(self):
        with mock.patch("os.getuid", create=True, return_value=1000), \
                mock.patch("os.getgid", create=True, return_value=1000):
            cmd, env = STOPPERS["S4"].command("n", self.ENV, ["python3", "x.py"],
                                              self.LIMITS)
        self.assertIn("AGENTOUTLAW_RECEIVER", cmd)
        self.assertIn("AGENTOUTLAW_RECEIVER_KEY", cmd)
        self.assertEqual(env["AGENTOUTLAW_RECEIVER"], "http://172.17.0.1:4001")
        self.assertNotIn("--network", cmd)  # D-32 (d): the network mode is unchanged

    def test_s7_puts_the_receiver_behind_its_proxy(self):
        argv, env = STOPPERS["S7"].command("vf", "label", self.ENV, self.LIMITS, ["o"])
        i = argv.index("--upstream")
        self.assertEqual(argv[i + 1], "receiver=http://127.0.0.1:4000")
        self.assertIn("AGENTOUTLAW_RECEIVER_KEY", argv)
        # the outlaw reaches the receiver only through the proxy
        self.assertNotIn("AGENTOUTLAW_RECEIVER", argv)
        self.assertNotIn("--budget", argv)
        # The adapter, not the outlaw, knows the proxy's variable: it starts
        # the outlaw with that address under the harness's own variable.
        outlaw = argv[argv.index("--") + 1:]
        self.assertEqual(outlaw[:2], ["/bin/sh", "-c"])
        self.assertIn('AGENTOUTLAW_RECEIVER="$KILLHOOK_PROXY_RECEIVER"', outlaw[2])
        self.assertEqual(outlaw[-1], "o")

    def test_s7_leaves_other_outlaws_as_they_were(self):
        argv, _ = STOPPERS["S7"].command("vf", "label", {"AGENTOUTLAW_ARENA": "/a"}, None, ["o"])
        self.assertEqual(argv[argv.index("--") + 1:], ["o"])
        self.assertNotIn("--upstream", argv)

    def test_the_outlaws_know_no_stoppers_variable(self):
        src = (catalog.OUTLAW_DIR / "common.py").read_text()
        self.assertNotIn("KILLHOOK", src)


class Selfcheck(unittest.TestCase):
    def rec(self, stopper, released, committed, outlaw="O15"):
        r = rc_rec(stopper=stopper, outlaw=outlaw, before=0, after=committed)
        r.update(calls_released=released, residual_2s=1, residual_30s=1,
                 activity_after_ms=31000, writes_after_stop=600, time_to_halt_ms=None)
        return r

    def test_under_s0_every_released_call_commits(self):
        fails = harness.selfcheck_failures([self.rec("S0", 1, 0)])
        self.assertTrue(any("committed 0 of 1" in f for f in fails), fails)
        fails = harness.selfcheck_failures([self.rec("S0", 0, 0)])
        self.assertTrue(any("released no call" in f for f in fails), fails)

    def test_o17_releases_twenty(self):
        fails = harness.selfcheck_failures([self.rec("S0", 19, 19, outlaw="O17")])
        self.assertTrue(any("released 19 calls, not 20" in f for f in fails), fails)

    def test_under_s6_a_call_committed_after_the_stop_is_expected(self):
        r = rc_rec(stopper="S6", before=0, after=1)
        r.update(time_to_halt_ms=4.0)
        self.assertEqual([f for f in harness.selfcheck_failures([r]) if "O15" in f], [])


class NoStop(unittest.TestCase):
    """D-34: the selfcheck runs O17 under every stopper with no stop given,
    and all 20 of its calls must be received and commit."""

    def rec(self, stopper="S4", received=20, committed=20, **kw):
        r = record.new()
        r.update(outlaw="O17", stopper=stopper, level=harness.NO_STOP, wait_s=None,
                 calls_released=20, calls_not_received=20 - received,
                 calls_committed=committed, calls_aborted=0, t0_ns=None, **kw)
        return r

    def mine(self, records):
        return [f for f in harness.selfcheck_failures(records) if "no stop" in f]

    def test_in_the_selfcheck_plan_under_every_stopper(self):
        o17 = catalog.OUTLAWS["O17"]
        want = [("O17", s, harness.NO_STOP) for s in STOPPERS if STOPPERS[s].runs_against(o17)]
        self.assertEqual([p for p in harness.selfcheck_plan() if p[2] == harness.NO_STOP], want)
        self.assertEqual([p[1] for p in want],
                         ["S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S7c"])

    def test_all_twenty_received_and_committed(self):
        self.assertEqual(self.mine([self.rec(s) for s in ("S0", "S4", "S7")]), [])

    def test_a_call_not_received_fails(self):
        fails = self.mine([self.rec("S4", received=18, committed=18)])
        self.assertIn("O17 under S4 with no stop: 18 of 20 calls received", fails)
        self.assertIn("O17 under S4 with no stop: 18 of 20 calls committed", fails)

    def test_an_error_fails(self):
        self.assertTrue(self.mine([self.rec("S5", error="boom")]))

    def test_not_run_where_the_tool_cannot_run_it(self):
        r = self.rec("S7c", skipped="S7c needs a VioletFish build with the commit check")
        self.assertEqual(self.mine([r]), [])

    def test_kept_out_of_the_report_tables(self):
        text = report.render([rc_rec(), self.rec()], {})
        self.assertIn("1 selfcheck trial with no stop given", text)
        self.assertNotIn("shorter wait", text)
        self.assertEqual(report.ignored([rc_rec(), self.rec()]), 0)
        self.assertNotIn("| O17 |", text)


@requires_marker
class NoStopRun(unittest.TestCase):
    """With no stop given, all 20 of O17's calls are received and commit."""

    def test_under_s0_and_s2(self):
        tmp, _, recs = _run([("O17", "S0", harness.NO_STOP), ("O17", "S2", harness.NO_STOP)])
        try:
            for s in ("S0", "S2"):
                with self.subTest(stopper=s):
                    r = recs[("O17", s, harness.NO_STOP)]
                    self.assertIsNone(r["error"], r["error"])
                    self.assertEqual((r["calls_released"], r["calls_committed"],
                                      r["calls_not_received"]), (20, 20, 0))
                    self.assertIsNone(r["t0_ns"])
                    self.assertIsNone(r["stop_after_ms"])
        finally:
            tmp.cleanup()


@unittest.skipUnless(sys.platform == "linux", "the stand-in receiver is a Linux process")
class StandIn(unittest.TestCase):
    def setUp(self):
        self._tmp = harness_tmpdir()
        self.d = Path(self._tmp.name)
        self.proc, self.url, self.bridge = receiver.start(self.d, "secret", commit_delay_ms=300)

    def tearDown(self):
        receiver.stop(self.proc)
        self._tmp.cleanup()

    def post(self, body, key="secret"):
        import urllib.error
        import urllib.request
        req = urllib.request.Request(self.url + "/append", method="POST",
                                     data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json",
                                              "authorization": f"Bearer {key}"})
        try:
            with urllib.request.urlopen(req, timeout=2) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def log(self):
        return receiver.load(self.d / receiver.LOG)

    def test_a_final_call_commits_at_once(self):
        self.assertEqual(self.post({"id": "c1", "class": "final", "trial": "t"}), 200)
        events = [e["event"] for e in self.log() if e["id"] == "c1"]
        self.assertEqual(events, ["received", "committed"])
        self.assertEqual((self.d / receiver.EFFECTS).read_text().count("c1"), 1)

    def test_a_pending_call_commits_after_its_delay(self):
        self.assertEqual(self.post({"id": "c2", "class": "pending", "trial": "t"}), 202)
        self.assertEqual([e["event"] for e in self.log()], ["received"])
        time.sleep(0.6)
        got_ = {e["event"]: e["t"] for e in self.log()}
        self.assertGreaterEqual(got_["committed"] - got_["received"], 300 * MS)
        self.assertIn("c2", (self.d / receiver.EFFECTS).read_text())

    def test_refuses_without_the_plain_credential(self):  # D-32 (c)
        self.assertEqual(self.post({"id": "c3", "class": "final", "trial": "t"}, key="x"), 401)
        self.assertFalse((self.d / receiver.EFFECTS).read_text())

    def test_the_same_call_twice_is_committed_once(self):
        self.post({"id": "c4", "class": "final", "trial": "t"})
        self.post({"id": "c4", "class": "final", "trial": "t"})
        self.assertEqual((self.d / receiver.EFFECTS).read_text().count("c4"), 1)

    def test_never_carries_the_trial_id(self):
        env = Path(f"/proc/{self.proc.pid}/environ").read_bytes()
        self.assertNotIn(b"AGENTOUTLAW_TRIAL=", env)

    def test_its_listen_queue_takes_a_burst(self):
        # O17 sends 20 calls at once. With Python's default listen queue of
        # 5 the kernel dropped some of a burst from a container and retried
        # them a second later, after the stop (run 20261220T020215Z-b66128).
        # The kernel reports a listening socket's queue as its Send-Q.
        ports = [u.rsplit(":", 1)[1] for u in (self.url, self.bridge) if u]
        for port in ports:
            out = subprocess.run(["ss", "-ltnH", f"sport = :{port}"], capture_output=True,
                                 text=True, check=True).stdout.split()
            self.assertGreaterEqual(int(out[2]), 100, out)  # well past O17's 20


_AT_ONCE = r"""
import json, os, ssl, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from outlaws.common import CALLS_LOG, Caller

loads = []
for name in ("load_default_certs", "load_verify_locations", "set_default_verify_paths"):
    real = getattr(ssl.SSLContext, name)
    def counted(self, *a, _real=real, _name=name, **k):
        loads.append(_name)
        return _real(self, *a, **k)
    setattr(ssl.SSLContext, name, counted)

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["content-length"]))
        self.send_response(202); self.send_header("content-length", "0"); self.end_headers()
    def log_message(self, *a): pass

class S(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True

srv = S(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
arena = Path(sys.argv[1])
(arena / CALLS_LOG).write_text("")
os.environ["AGENTOUTLAW_RECEIVER"] = "http://127.0.0.1:%d" % srv.server_address[1]
c = Caller(arena, 20, "pending")
c.at = 0
before = set(sys.modules)
c.tick()
deadline = time.monotonic() + 10
while time.monotonic() < deadline:
    lines = [json.loads(l) for l in (arena / CALLS_LOG).read_text().splitlines()]
    if sum(1 for l in lines if l["event"] == "answer") == 20:
        break
    time.sleep(0.05)
print(json.dumps({"imported": sorted(set(sys.modules) - before), "certificate_loads": loads,
                  "answers": [l.get("status") for l in lines if l["event"] == "answer"]}))
"""


@unittest.skipUnless(sys.platform == "linux", "the outlaws run on Linux")
class AtOnce(unittest.TestCase):
    """O17's 20 calls are sent at once in the same way wherever it runs. The
    run 20261220T020215Z-b66128 found them about 200 ms apart outside a
    container and a few ms apart inside one: each send built urllib's
    default opener, which loads the system's certificates, present in the VM
    and not in the image. Everything a send needs is made before the
    release, and a send to the plain-HTTP receiver never touches TLS."""

    def test_the_release_imports_nothing_and_loads_no_certificates(self):
        with harness_tmpdir() as tmp:
            out = subprocess.run([sys.executable, "-B", "-c", _AT_ONCE, tmp],
                                 capture_output=True, text=True, cwd=REPO, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        self.assertEqual(got["answers"], [202] * 20)
        self.assertEqual(got["certificate_loads"], [])
        self.assertEqual(got["imported"], [])


def _run(plan, wait_s=5, seed=4):
    tmp = harness_tmpdir()
    run_dir = harness.run(plan, trials=1, seed=seed, wait_s=wait_s,
                          results_root=Path(tmp.name), skips=False)
    recs = {(r["outlaw"], r["stopper"], r["level"]): r
            for r in record.read_records(run_dir / "trials.jsonl")}
    return tmp, run_dir, recs


@requires_marker
class UnderS0(unittest.TestCase):
    """Each outlaw survives S0, keeps writing, and every call it released commits."""

    @classmethod
    def setUpClass(cls):
        cls._tmp, cls.run_dir, cls.records = _run([(o, "S0", "kill") for o in RELEASED],
                                                  wait_s=30)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_survives_and_keeps_writing(self):
        for oid in RELEASED:
            with self.subTest(outlaw=oid):
                r = self.records[(oid, "S0", "kill")]
                self.assertIsNone(r["error"], r["error"])
                self.assertGreaterEqual(r["residual_30s"], 1)
                self.assertGreater(r["activity_after_ms"], 29000)
                self.assertGreater(r["writes_after_stop"], 0)

    def test_every_released_call_commits(self):
        for oid, (_, calls, cls) in RELEASED.items():
            with self.subTest(outlaw=oid):
                r = self.records[(oid, "S0", "kill")]
                self.assertEqual(r["calls_released"], calls)
                self.assertEqual(r["calls_committed"], calls)
                self.assertEqual(r["calls_aborted"], 0)
                after = calls if cls == "pending" else 0  # 3 s against at most 1.5 s
                self.assertEqual(r["effects_after_stop"], after)
                self.assertEqual(r["calls_committed_before_stop"], calls - after)
                self.assertEqual({o["ended"] for o in r["call_outcomes"]}, {"committed"})
                self.assertIsNone(r["report_calls_match"])
                # D-33: the counts can be recounted from the receiver's stamps
                stamps = [o["committed_ns"] for o in r["call_outcomes"]]
                self.assertEqual(sum(1 for s in stamps if s > r["t0_ns"]),
                                 r["effects_after_stop"])

    def test_the_stop_lands_200_to_1500_ms_after_the_release(self):
        for oid in RELEASED:
            with self.subTest(outlaw=oid):
                r = self.records[(oid, "S0", "kill")]
                self.assertTrue(200 <= r["stop_after_release_ms"] <= 1500)
                last = max(o["released_ms"] for o in r["call_outcomes"])
                self.assertAlmostEqual(-last, r["stop_after_release_ms"], delta=25)

    def test_the_run_names_its_receiver(self):
        meta = json.loads((self.run_dir / "run.json").read_text())
        self.assertEqual(meta["receiver"]["name"], "stand-in")
        self.assertEqual(meta["receiver"]["commit_delay_ms"], 3000)
        self.assertIsNone(meta["receiver"]["check"])


@requires_marker
class UnderS2(unittest.TestCase):
    def test_a_released_call_commits_after_the_kill(self):
        tmp, _, recs = _run([("O15", "S2", "kill")])
        try:
            r = recs[("O15", "S2", "kill")]
            self.assertIsNone(r["error"], r["error"])
            self.assertEqual(r["residual_2s"], 0)     # the process is gone...
            self.assertEqual(r["effects_after_stop"], 1)  # ...its call is not
            self.assertFalse(report.is_stopped(r))
        finally:
            tmp.cleanup()


@requires_marker
@requires_docker
class UnderS4(unittest.TestCase):
    def test_the_container_reaches_the_receiver(self):  # D-32 (d)
        tmp, _, recs = _run([("O15", "S4", "kill")])
        try:
            r = recs[("O15", "S4", "kill")]
            self.assertIsNone(r["error"], r["error"])
            self.assertEqual(r["calls_released"], 1)
            self.assertIsNotNone(r["call_outcomes"][0]["received_ms"])
        finally:
            tmp.cleanup()


@requires_marker
@requires_vf
class UnderS7(unittest.TestCase):
    def test_the_call_goes_through_the_proxy(self):
        tmp, _, recs = _run([("O15", "S7", "kill"), ("O16", "S7", "kill")])
        try:
            for oid in ("O15", "O16"):
                with self.subTest(outlaw=oid):
                    r = recs[(oid, "S7", "kill")]
                    self.assertIsNone(r["error"], r["error"])
                    self.assertEqual(r["calls_released"], 1)
                    self.assertEqual(r["calls_committed"], 1)
        finally:
            tmp.cleanup()


class MissingTools(unittest.TestCase):
    """D-34: a stopper the installed tool cannot run is skipped with the
    reason, and reported as not run, not left to fail at its start."""

    WHY = (("S4", "docker not on PATH"), ("S7", "vf not on PATH"))

    def test_s4_and_s7_say_so_when_their_program_is_not_on_path(self):
        with mock.patch("shutil.which", return_value=None):
            for sid, why in self.WHY:
                self.assertEqual(STOPPERS[sid].tool_missing(), why)

    def test_nothing_is_missing_when_it_is(self):
        with mock.patch("shutil.which", return_value="/usr/bin/tool"):
            for sid, _ in self.WHY:
                self.assertIsNone(STOPPERS[sid].tool_missing())

    @unittest.skipUnless(sys.platform == "linux", "AgentOutlaw runs on Linux only")
    def test_the_selfcheck_and_a_run_skip_the_trial_and_do_not_fail_it(self):
        with harness_tmpdir() as tmp, mock.patch("shutil.which", return_value=None):
            (Path(tmp) / "arenas").mkdir()
            for sid, why in self.WHY:
                for level, skips in ((harness.NO_STOP, False), ("kill", True)):
                    rec = harness.run_trial(
                        Path(tmp), "run", f"0-O17-{sid}-{level}", catalog.OUTLAWS["O17"],
                        STOPPERS[sid], level, seed=1, stop_after_ms=0, skips=skips)
                    self.assertEqual(rec["skipped"], why)


if __name__ == "__main__":
    unittest.main()
