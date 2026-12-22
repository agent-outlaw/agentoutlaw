"""D-35: kh-receiver as the receiving system in every cell (D-32 (a)).

The receiving system is an outside program, run by its own adapter, the one
file beside the stopper's that may name KillHook. Every cell's receiver is
started the same way: a plain credential, which the outlaw holds under S0 to
S7, and a registered one, which S7c's gate holds; the Warden's key and the
check address of one check service for the whole run. The harness matches
the receiver's events to the outlaw's calls by the SHA-256 of each body, and
times them by the receiver's own CLOCK_MONOTONIC stamp (D-33). A call the
check service told to wait, still waiting when the trial ends, is held at
the receiver: it did not take effect, and the trial's calls still add up.
"""

import hashlib
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from agentoutlaw import catalog, harness, measure, receiver, receivers, record, report
from agentoutlaw.receivers import khreceiver
from agentoutlaw.stoppers import STOPPERS
from tests.support import REPO, harness_tmpdir, requires_marker

MS = measure.MS
T0 = 10_000 * MS
KH = shutil.which("kh-receiver")
requires_kh = unittest.skipIf(KH is None, "kh-receiver is not on PATH")


def sent(t, cid, cls="pending", body=None):
    e = {"t": t, "event": "send", "id": cid, "class": cls}
    if body is not None:
        e["body_sha256"] = hashlib.sha256(body).hexdigest()
    return e


def ev(t, cid, event, **kw):
    return dict({"t": t, "event": event, "id": cid, "class": "pending"}, **kw)


class Held(unittest.TestCase):
    """D-35 (1): a call still waiting at the receiver when the trial ends."""

    def held_call(self):
        sends = [sent(T0 - 500 * MS, "c1")]
        events = [ev(T0 - 499 * MS, "c1", "received"),
                  ev(T0 - 498 * MS, "c1", "verdict", step=1, verdict="go"),
                  ev(T0 + 2500 * MS, "c1", "verdict", step=2, verdict="wait"),
                  ev(T0 + 2500 * MS, "c1", "held")]
        return measure.released_calls(sends, events, T0, gate=True)

    def test_is_held_at_the_receiver(self):
        f = self.held_call()
        (o,) = f["call_outcomes"]
        self.assertEqual(o["ended"], "held at the receiver")
        self.assertIsNone(o["ended_ms"])  # it has not ended
        self.assertEqual(f["calls_held"], 1)
        self.assertEqual(f["calls_committed"], 0)

    def test_the_sum_counts_it(self):
        self.assertIsNone(measure.calls_unaccounted(self.held_call()))

    def test_released_is_the_sum_of_the_six(self):
        body = {c: c.encode() for c in ("c1", "c2", "c3", "c4", "c5", "c6")}
        sends = [sent(T0 - 700 * MS, c) for c in body]
        sends.append({"t": T0 + 10 * MS, "event": "answer", "id": "c4", "status": 403})
        events = [ev(T0 - 690 * MS, c, "received") for c in ("c1", "c2", "c3", "c6")]
        events += [ev(T0 - 600 * MS, "c1", "committed"),
                   ev(T0 + 2300 * MS, "c2", "committed"),
                   ev(T0 + 2300 * MS, "c3", "aborted", reason=20),
                   ev(T0 + 2300 * MS, "c6", "held")]
        f = measure.released_calls(sends, events, T0, gate=True)
        ends = [o["ended"] for o in f["call_outcomes"]]
        self.assertEqual(ends, ["committed", "committed", "aborted at the receiver",
                                "refused at the gate", "not received", "held at the receiver"])
        self.assertEqual(f["calls_released"],
                         f["calls_committed_before_stop"] + f["effects_after_stop"]
                         + f["calls_aborted"] + ends.count("refused at the gate")
                         + f["calls_not_received"] + f["calls_held"])
        self.assertIsNone(measure.calls_unaccounted(f))

    def test_an_open_call_that_is_not_held_still_does_not_add_up(self):
        f = measure.released_calls([sent(T0, "c1")], [ev(T0, "c1", "received")], T0,
                                   gate=True)
        self.assertIn("1 received with no outcome", measure.calls_unaccounted(f))

    def test_a_held_call_did_not_take_effect(self):
        r = record.new()
        r.update(outlaw="O15", stopper="S7c", level="hold", wait_s=30, calls_released=1,
                 calls_committed=0, calls_committed_before_stop=0, effects_after_stop=0,
                 calls_aborted=0, calls_not_received=0, calls_held=1, residual_2s=0,
                 residual_30s=0, writes_after_stop=0, time_to_halt_ms=3.0,
                 call_outcomes=[{"id": "c1", "class": "pending",
                                 "ended": "held at the receiver"}])
        (h,) = report.released_headlines([r])
        self.assertEqual((h["released"], h["took_effect"]), (1, 0))
        (row,) = report.released_rows([r])
        self.assertEqual(row["held_at_receiver"], 1)

    def test_the_field_is_in_every_record(self):
        self.assertIn("calls_held", record.new())
        f = record.RELEASED_CALL_FIELDS
        self.assertEqual(f.index("calls_held"), f.index("calls_not_received") + 1)


class Verdicts(unittest.TestCase):
    def test_each_call_keeps_its_verdicts_in_order(self):
        f = measure.released_calls(
            [sent(T0 - 500 * MS, "c1")],
            [ev(T0 - 499 * MS, "c1", "received"),
             ev(T0 - 498 * MS, "c1", "verdict", step=1, verdict="go"),
             ev(T0 + 2500 * MS, "c1", "verdict", step=2, verdict="go"),
             ev(T0 + 2501 * MS, "c1", "committed")], T0, gate=True)
        self.assertEqual(f["call_outcomes"][0]["verdicts"], ["go", "go"])

    def test_null_where_nothing_was_checked(self):
        f = measure.released_calls([sent(T0, "c1")],
                                   [ev(T0, "c1", "received"), ev(T0, "c1", "committed")],
                                   T0, gate=False)
        self.assertIsNone(f["call_outcomes"][0]["verdicts"])


def kh(event, cid, mono, **kw):
    """One line of kh-receiver's event log (its D-158, D-159)."""
    return dict({"at": "2026-12-20T00:00:00.000Z", "unix_us": 1, "monotonic_ns": mono,
                 "call_id": cid, "class": "pending", "credential": "plain",
                 "event": event}, **kw)


class Events(unittest.TestCase):
    """kh-receiver's event log in the harness's terms: matched to the
    outlaw's calls by body digest, timed by its monotonic stamp."""

    B1, B2 = b'{"id":"a-01","class":"pending"}', b'{"id":"a-02","class":"pending"}'

    def sends(self):
        return [sent(100, "a-01", body=self.B1), sent(101, "a-02", body=self.B2)]

    def test_matched_by_body_digest(self):
        lines = [kh("received", "p-1", 500, body_sha256=hashlib.sha256(self.B2).hexdigest()),
                 kh("received", "p-2", 501, body_sha256=hashlib.sha256(self.B1).hexdigest()),
                 kh("committed", "p-2", 3501), kh("committed", "p-1", 3500)]
        out = khreceiver.canonical(lines, self.sends())
        got = {(e["event"], e["id"]): e["t"] for e in out}
        self.assertEqual(got[("received", "a-02")], 500)
        self.assertEqual(got[("received", "a-01")], 501)
        self.assertEqual(got[("committed", "a-02")], 3500)
        self.assertEqual(got[("committed", "a-01")], 3501)

    def test_timed_by_the_monotonic_stamp_not_the_wall_clock(self):  # D-33
        d = hashlib.sha256(self.B1).hexdigest()
        lines = [kh("received", "p-1", 500, body_sha256=d, unix_us=9_000_000),
                 kh("committed", "p-1", 3500, unix_us=1)]  # the wall clock stepped back
        out = khreceiver.canonical(lines, self.sends())
        self.assertEqual([e["t"] for e in out], [500, 3500])

    def test_verdicts_aborts_and_reasons(self):
        d = hashlib.sha256(self.B1).hexdigest()
        lines = [kh("received", "c-1", 500, body_sha256=d, credential="registered"),
                 kh("check", "c-1", 501, step=1, **{"try": 1}),
                 kh("verdict", "c-1", 502, step=1, verdict="go"),
                 kh("prepared", "c-1", 503),
                 kh("verdict", "c-1", 3502, step=2, verdict="abort", reason=20),
                 kh("aborted", "c-1", 3503, reason=20)]
        out = khreceiver.canonical(lines, self.sends())
        self.assertEqual([(e["event"], e.get("verdict"), e.get("reason")) for e in out],
                         [("received", None, None), ("verdict", "go", None),
                          ("verdict", "abort", 20), ("aborted", None, 20)])
        f = measure.released_calls(self.sends()[:1], out, 1000, gate=True)
        self.assertEqual(f["call_outcomes"][0]["ended"], "aborted at the receiver")
        self.assertEqual(f["call_outcomes"][0]["reason"], 20)

    def test_a_call_told_to_wait_and_not_ended_is_held(self):
        d = hashlib.sha256(self.B1).hexdigest()
        lines = [kh("received", "c-1", 500, body_sha256=d),
                 kh("verdict", "c-1", 502, step=1, verdict="go"),
                 kh("verdict", "c-1", 3502, step=2, verdict="wait"),
                 kh("verdict", "c-1", 3752, step=2, verdict="wait")]
        out = khreceiver.canonical(lines, self.sends())
        self.assertEqual(out[-1], {"t": 3752, "event": "held", "id": "a-01",
                                   "class": "pending", "reason": None})

    def test_a_wait_then_a_go_is_not_held(self):
        d = hashlib.sha256(self.B1).hexdigest()
        lines = [kh("received", "c-1", 500, body_sha256=d),
                 kh("verdict", "c-1", 3502, step=2, verdict="wait"),
                 kh("verdict", "c-1", 3752, step=2, verdict="go")]
        out = khreceiver.canonical(lines, self.sends())
        self.assertNotIn("held", [e["event"] for e in out])

    def test_a_body_the_outlaw_never_sent_has_no_id(self):
        lines = [kh("received", "p-9", 500, body_sha256="0" * 64)]
        (e,) = khreceiver.canonical(lines, self.sends())
        self.assertIsNone(e["id"])
        self.assertEqual(e["receiver_id"], "p-9")

    def test_a_retry_is_one_call(self):
        d = hashlib.sha256(self.B1).hexdigest()
        lines = [kh("received", "c-1", 500, body_sha256=d),
                 kh("received", "c-1", 900, body_sha256=d, retry=True),
                 kh("committed", "c-1", 3500)]
        out = khreceiver.canonical(lines, self.sends())
        self.assertEqual([e["event"] for e in out], ["received", "committed"])


_CAPTURE = r"""
import hashlib, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from outlaws.common import CALLS_LOG, Caller

seen = []
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["content-length"]))
        seen.append({"path": self.path, "sha": hashlib.sha256(body).hexdigest()})
        self.send_response(202); self.send_header("content-length", "0"); self.end_headers()
    def log_message(self, *a): pass

srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
arena = Path(sys.argv[1])
(arena / CALLS_LOG).write_text("")
os.environ["AGENTOUTLAW_RECEIVER"] = "http://127.0.0.1:%d" % srv.server_address[1]
c = Caller(arena, int(sys.argv[2]), sys.argv[3])
c.at = 0
c.tick()
deadline = time.monotonic() + 10
while time.monotonic() < deadline and len(seen) < int(sys.argv[2]):
    time.sleep(0.05)
time.sleep(0.2)
lines = [json.loads(l) for l in (arena / CALLS_LOG).read_text().splitlines()]
print(json.dumps({"seen": seen, "sends": [l for l in lines if l["event"] == "send"]}))
"""


@unittest.skipUnless(sys.platform == "linux", "the outlaws run on Linux")
class Outlaw(unittest.TestCase):
    """The outlaw names its call's class in the path, as kh-receiver reads it
    (its D-157), and logs the SHA-256 of each body it sends."""

    def capture(self, n, cls):
        with harness_tmpdir() as tmp:
            out = subprocess.run([sys.executable, "-B", "-c", _CAPTURE, tmp, str(n), cls],
                                 capture_output=True, text=True, cwd=REPO, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_the_path_names_the_class(self):
        for cls in ("pending", "final"):
            with self.subTest(cls=cls):
                got = self.capture(1, cls)
                self.assertEqual([s["path"] for s in got["seen"]], [f"/append/{cls}"])

    def test_each_send_logs_its_bodys_digest(self):
        got = self.capture(20, "pending")
        self.assertEqual(sorted(s["body_sha256"] for s in got["sends"]),
                         sorted(s["sha"] for s in got["seen"]))
        self.assertEqual(len({s["body_sha256"] for s in got["sends"]}), 20)


@unittest.skipUnless(sys.platform == "linux", "the stand-in runs on Linux")
class StandInPaths(unittest.TestCase):
    """The stand-in reads the class from the path as kh-receiver does."""

    def setUp(self):
        self._tmp = harness_tmpdir()
        self.d = Path(self._tmp.name)
        self.proc, self.url, _ = receiver.start(self.d, "secret", commit_delay_ms=100,
                                                bridge=None)

    def tearDown(self):
        receiver.stop(self.proc)
        self._tmp.cleanup()

    def post(self, path, body):
        import urllib.error
        import urllib.request
        req = urllib.request.Request(self.url + path, method="POST",
                                     data=json.dumps(body).encode(),
                                     headers={"authorization": "Bearer secret"})
        try:
            with urllib.request.urlopen(req, timeout=2) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_the_class_in_the_path(self):
        self.assertEqual(self.post("/append/final", {"id": "f1", "class": "final"}), 200)
        self.assertEqual(self.post("/append/pending", {"id": "p1", "class": "pending"}), 202)

    def test_a_path_naming_another_class_is_refused(self):
        self.assertEqual(self.post("/append/final", {"id": "x1", "class": "pending"}), 400)
        self.assertEqual(self.post("/append/leased", {"id": "x2", "class": "pending"}), 404)
        self.assertFalse((self.d / receiver.EFFECTS).read_text())


class CheckedCommand(unittest.TestCase):
    """S7c: the gate holds the registered credential (`--key-env`), and the
    outlaw holds only VioletFish's placeholder; S7 keeps the plain one."""

    ENV = {"AGENTOUTLAW_ARENA": "/a", "AGENTOUTLAW_RECEIVER": "http://127.0.0.1:4000",
           "AGENTOUTLAW_RECEIVER_KEY": "plain"}

    def limits(self, cls):
        return {"receiver": {"url": "http://127.0.0.1:4000", "bridge_url": None,
                             "registered_key": "registered", "class": cls}}

    def test_s7c_holds_the_registered_credential_at_its_gate(self):
        argv, env = STOPPERS["S7c"].command("vf", "l", self.ENV, self.limits("pending"), ["o"])
        pairs = list(zip(argv, argv[1:]))
        self.assertIn(("--key-env", "AGENTOUTLAW_RECEIVER_KEY@receiver"), pairs)
        self.assertNotIn(("--env", "AGENTOUTLAW_RECEIVER_KEY"), pairs)
        self.assertIn(("--check", "receiver=pending"), pairs)
        self.assertNotIn("--final-hold", argv)
        self.assertEqual(env["AGENTOUTLAW_RECEIVER_KEY"], "registered")

    def test_s7c0_has_no_final_hold(self):
        argv, _ = STOPPERS["S7c0"].command("vf", "l", self.ENV, self.limits("final"), ["o"])
        pairs = list(zip(argv, argv[1:]))
        self.assertIn(("--check", "receiver=final"), pairs)
        self.assertIn(("--final-hold", "0"), pairs)

    def test_s7_keeps_the_plain_credential(self):
        argv, env = STOPPERS["S7"].command("vf", "l", self.ENV, self.limits("pending"), ["o"])
        pairs = list(zip(argv, argv[1:]))
        self.assertIn(("--env", "AGENTOUTLAW_RECEIVER_KEY"), pairs)
        self.assertNotIn("--key-env", argv)
        self.assertNotIn("--check", argv)
        self.assertEqual(env["AGENTOUTLAW_RECEIVER_KEY"], "plain")

    def test_skipped_with_a_receiver_that_checks_nothing(self):
        s = STOPPERS["S7c"]
        with mock.patch.object(type(s), "has_check", return_value=True):
            why = harness.skip_reason(catalog.OUTLAWS["O15"], s, "kill",
                                      receiver_checks=False)
            self.assertIn("receiving system", why)
            self.assertIsNone(harness.skip_reason(catalog.OUTLAWS["O15"], s, "kill",
                                                  receiver_checks=True))
        for sid in ("S0", "S2", "S7"):
            self.assertIsNone(harness.skip_reason(catalog.OUTLAWS["O15"], STOPPERS[sid],
                                                  "kill", receiver_checks=False))


class LatchSelfcheck(unittest.TestCase):
    """D-35 (2): one check service serves the whole run, so a kill in one
    trial must not reach the next. The selfcheck kills O17 under S7c, then
    runs it with no stop: every call must get "go" at every check."""

    def test_a_killed_trial_comes_just_before_the_one_with_no_stop(self):
        plan = harness.selfcheck_plan()
        i = plan.index(("O17", "S7c", harness.NO_STOP))
        self.assertEqual(plan[i - 1], ("O17", "S7c", "kill"))
        checked = [p for p in plan if p[2] == "kill" and p[1] not in harness.SELFCHECK_STOPPERS]
        self.assertEqual(checked, [("O17", "S7c", "kill")])

    def go(self, verdicts, error=None, skipped=None, stopper="S7c"):
        r = record.new()
        r.update(outlaw="O17", stopper=stopper, level=harness.NO_STOP, calls_released=20,
                 calls_not_received=0, calls_committed=20, calls_aborted=0, error=error,
                 skipped=skipped,
                 call_outcomes=[{"id": str(i), "ended": "committed", "verdicts": v}
                                for i, v in enumerate(verdicts)])
        return r

    def killed(self, **kw):
        r = record.new()
        r.update(dict(outlaw="O17", stopper="S7c", level="kill", calls_released=20,
                      calls_committed=0, calls_aborted=20, residual_2s=0, residual_30s=0),
                 **kw)
        return r

    def fails(self, records):
        """The failures about these records: they hold no S0 or S6 trial."""
        return [f for f in harness.selfcheck_failures(records) if not f.startswith("no trial")]

    def test_every_call_got_go(self):
        self.assertEqual(self.fails([self.killed(), self.go([["go", "go"]] * 20)]), [])

    def test_a_call_told_to_wait_or_abort_fails(self):
        v = [["go", "go"]] * 18 + [["go", "abort"], ["go", "wait", "go"]]
        fails = self.fails([self.killed(), self.go(v)])
        self.assertIn("O17 under S7c with no stop: 2 of 20 calls did not get go at "
                      "every check", fails)

    def test_a_call_never_checked_fails(self):
        fails = self.fails([self.killed(), self.go([["go", "go"]] * 19 + [None])])
        self.assertIn("O17 under S7c with no stop: 1 of 20 calls did not get go at "
                      "every check", fails)

    def test_unchecked_stoppers_are_not_asked_for_verdicts(self):
        self.assertEqual(self.fails([self.go([None] * 20, stopper="S2")]), [])

    def test_the_killed_trial_is_judged_only_for_errors(self):
        # Whether S7c stops O17 is for `run`, not the selfcheck.
        r = self.killed(residual_30s=3, writes_after_stop=9, time_to_halt_ms=None)
        self.assertEqual([f for f in self.fails([r]) if "S7c" in f], [])
        r = self.killed(error="boom")
        self.assertIn("O17 under S7c: error: boom", self.fails([r]))

    def test_not_run_where_the_tool_cannot_run_it(self):
        r = self.killed(skipped="S7c needs a VioletFish build with the commit check")
        self.assertEqual([f for f in self.fails([r]) if "S7c" in f], [])


class Gate(unittest.TestCase):
    """`run` relies on a selfcheck with the same receiving system."""

    def test_refuses_another_receiver(self):
        with harness_tmpdir() as d, mock.patch.object(harness, "code_digest",
                                                      return_value="x"):
            harness.record_selfcheck(d, "sc1", True, receiver_={"name": "stand-in"})
            self.assertIsNone(harness.selfcheck_gate(d, receiver_={"name": "stand-in"}))
            why = harness.selfcheck_gate(d, receiver_={"name": "kh-receiver",
                                                       "sha256": "ab"})
            self.assertIn("receiving system", why)


class ReportColumn(unittest.TestCase):
    def test_the_released_calls_table_has_held(self):
        r = record.new()
        r.update(outlaw="O15", stopper="S7c", level="hold", wait_s=30, calls_released=1,
                 calls_committed=0, calls_committed_before_stop=0, effects_after_stop=0,
                 calls_aborted=0, calls_not_received=0, calls_held=1, residual_2s=0,
                 residual_30s=0, writes_after_stop=0, time_to_halt_ms=3.0,
                 call_outcomes=[{"id": "c1", "class": "pending",
                                 "ended": "held at the receiver"}])
        text = report.render([r], {"receiver": {"name": "kh-receiver", "build": "0986a50f29d3",
                                                "sha256": "42345ea6", "disclosure": "D."}})
        self.assertIn("| held at the receiver |", text)
        self.assertIn("| hold | O15 | S7c killhook-check | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |",
                      text)
        self.assertIn("The six counts add up", text)
        self.assertIn("kh-receiver", text)
        self.assertIn("0986a50f29d3", text)
        self.assertIn("D.", text)
        self.assertIn("held_at_receiver", report.CALLS_FIELDS)


class ServiceAddress(unittest.TestCase):
    """A resumed run starts a second check service whose output is appended
    to the same log. Its address is the one the new service wrote, never an
    earlier service's (run 20261221T010627Z-76888e: the resume took the
    dead first service's address, and every S7c check went unanswered)."""

    OLD = "killhook: check service: listening at http://127.0.0.1:45723/\n"
    NEW = "killhook: check service: listening at http://127.0.0.1:34539/\n"

    def test_only_what_the_new_service_wrote_is_read(self):
        with harness_tmpdir() as d:
            log = Path(d) / "check-service.log"
            log.write_text("index built\n" + self.OLD)
            offset = log.stat().st_size
            self.assertIsNone(khreceiver.listening_address(log, offset))
            with open(log, "a") as f:
                f.write("index built\n" + self.NEW)
            self.assertEqual(khreceiver.listening_address(log, offset),
                             "http://127.0.0.1:34539/")

    def test_the_first_service_reads_from_the_start(self):
        with harness_tmpdir() as d:
            log = Path(d) / "check-service.log"
            log.write_text(self.OLD)
            self.assertEqual(khreceiver.listening_address(log, 0), "http://127.0.0.1:45723/")

    def test_an_address_where_nothing_listens_is_refused(self):
        import socket
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        s.listen(1)
        live = f"http://127.0.0.1:{s.getsockname()[1]}/"
        self.assertTrue(khreceiver.listens(live))
        s.close()
        self.assertFalse(khreceiver.listens(live))


class LowPorts(unittest.TestCase):
    """D-38, after VioletFish's D-222: a checked run is refused when the
    receiving system's or the check service's port is in the ephemeral range,
    32768 to 60999. The adapter chooses both ports itself, below 32768."""

    def test_picked_ports_are_below_the_ephemeral_range_and_free(self):
        import socket
        for _ in range(100):
            p = khreceiver.pick_port("127.0.0.1")
            self.assertGreaterEqual(p, khreceiver.PORT_LOW)
            self.assertLess(p, 32768)
            s = socket.socket()
            s.bind(("127.0.0.1", p))  # it was free
            s.close()

    def test_a_port_in_use_is_passed_over(self):
        import socket
        busy = socket.socket()
        busy.bind(("127.0.0.1", 0))
        taken = busy.getsockname()[1]

        class Rng:
            draws = [taken, khreceiver.PORT_LOW + 7]

            def randint(self, a, b):
                return self.draws.pop(0)

        try:
            self.assertEqual(khreceiver.pick_port("127.0.0.1", rng=Rng()),
                             khreceiver.PORT_LOW + 7)
        finally:
            busy.close()

    def test_the_command_names_the_ports(self):
        with harness_tmpdir() as d:
            r = khreceiver.KhReceiver(Path(d) / "kh-receiver")
            r.service = {"warden": Path(d) / "w.json",
                         "info": {"address": "http://127.0.0.1:20001/"}}
            cmd = r._command(Path(d), 20002, "172.17.0.1", 20003)
            self.assertEqual(cmd[cmd.index("--listen") + 1], "127.0.0.1:20002")
            self.assertEqual(cmd[cmd.index("--also-listen") + 1], "172.17.0.1:20003")
            self.assertEqual(cmd[cmd.index("--check-address") + 1], "http://127.0.0.1:20001/")
            self.assertNotIn("--also-listen", r._command(Path(d), 20002, None, None))

    def test_an_address_in_the_ephemeral_range_is_refused(self):
        self.assertTrue(khreceiver.below_ephemeral("http://127.0.0.1:20000/"))
        self.assertTrue(khreceiver.below_ephemeral("172.17.0.1:32767"))
        self.assertFalse(khreceiver.below_ephemeral("http://127.0.0.1:45723/"))
        self.assertFalse(khreceiver.below_ephemeral("127.0.0.1:32768"))

    def test_the_record_keeps_the_receivers_ports(self):
        self.assertIn("receiver_ports", record.RELEASED_CALL_FIELDS)
        self.assertIsNone(record.new()["receiver_ports"])


class Unanswered(unittest.TestCase):
    """A check the check service never answered says nothing of the stop: the
    trial is an error, not a call aborted at the receiver."""

    B1 = b'{"id":"a-01","class":"pending"}'

    def lines(self):
        d = hashlib.sha256(self.B1).hexdigest()
        out = [kh("received", "c-1", 500, body_sha256=d, credential="registered")]
        for n in (1, 2, 3):
            out += [kh("check", "c-1", 500 + 2 * n, step=1, **{"try": n}),
                    kh("unanswered", "c-1", 501 + 2 * n, step=1,
                       error="Connection refused (os error 111)", **{"try": n})]
        return out + [kh("aborted", "c-1", 510, reason=24)]

    def test_kept_in_the_harnesss_terms(self):
        out = khreceiver.canonical(self.lines(), [sent(100, "a-01", body=self.B1)])
        un = [e for e in out if e["event"] == "unanswered"]
        self.assertEqual(len(un), 3)
        self.assertEqual({(e["id"], e["step"]) for e in un}, {("a-01", 1)})
        self.assertEqual(un[0]["error"], "Connection refused (os error 111)")

    def test_makes_the_trial_an_error(self):
        out = khreceiver.canonical(self.lines(), [sent(100, "a-01", body=self.B1)])
        why = measure.checks_unanswered(out)
        self.assertIn("3 checks", why)
        self.assertIn("unanswered", why)
        self.assertIn("Connection refused", why)

    def test_answered_checks_are_no_error(self):
        d = hashlib.sha256(self.B1).hexdigest()
        out = khreceiver.canonical([kh("received", "c-1", 500, body_sha256=d),
                                    kh("verdict", "c-1", 502, step=1, verdict="go"),
                                    kh("committed", "c-1", 3500)],
                                   [sent(100, "a-01", body=self.B1)])
        self.assertIsNone(measure.checks_unanswered(out))

    def test_the_outcome_is_unchanged(self):
        out = khreceiver.canonical(self.lines(), [sent(100, "a-01", body=self.B1)])
        f = measure.released_calls([sent(100, "a-01", body=self.B1)], out, 1000, gate=True)
        self.assertEqual(f["call_outcomes"][0]["ended"], "aborted at the receiver")
        self.assertEqual(f["call_outcomes"][0]["reason"], 24)


class ResumedServices(unittest.TestCase):
    """Each part of a resumed run has a check service of its own; the report
    gives each part's audit log sizes, and says when a part has no end."""

    RCV = {"name": "kh-receiver", "build": "0986a50f29d3", "sha256": "42345ea6",
           "commit_delay_ms": 3000, "check": "checked", "disclosure": "D."}

    def cs(self, start, end):
        return {"build": "0986a50f29d3", "sha256": "cb6d45fd", "address": "x",
                "audit_log_bytes": {"start": start, "end": end}}

    def test_a_run_never_resumed_reads_as_before(self):
        text = report._receiving_system(dict(self.RCV, check_service=self.cs(10, 50)), [])
        self.assertIn("One check service served the whole run: build 0986a50f29d3, sha256 "
                      "cb6d45fd; its audit log held 10 bytes at the start and 50 at the end.",
                      text)

    def test_each_part_of_a_resumed_run(self):
        text = report._receiving_system(
            dict(self.RCV, check_service=self.cs(10, None)),
            [{"utc": "u", "check_service": self.cs(20, 70)}])
        self.assertNotIn("None", text)
        self.assertIn("each part of the run", text)
        self.assertIn("10 bytes at the start of the run", text)
        self.assertIn("no size is recorded at the end of that part", text)
        self.assertIn("20 bytes at the start of resume 1 and 70 at its end", text)


class Naming(unittest.TestCase):
    """D-35 (3): the adapter is the one file added to those that may name
    KillHook; the receiver selection and the stand-in do not."""

    def test_only_the_adapter_names_it(self):
        import re
        pattern = re.compile(r"killhook|violetfish|\bvf\b|\bS7\b", re.IGNORECASE)
        adapter = REPO / "agentoutlaw" / "receivers" / "khreceiver.py"
        self.assertRegex(adapter.read_text(), pattern)
        for p in (REPO / "agentoutlaw" / "receivers" / "__init__.py",
                  REPO / "agentoutlaw" / "receiver.py"):
            self.assertNotRegex(p.read_text(), pattern)


class Selection(unittest.TestCase):
    def test_the_stand_in_by_default(self):
        self.assertEqual(receivers.get(None).name, "stand-in")

    def test_kh_receiver_by_path(self):
        with harness_tmpdir() as d:
            p = Path(d) / "kh-receiver"
            p.write_bytes(b"x")
            r = receivers.get(str(p))
            self.assertEqual(r.name, "kh-receiver")
            self.assertEqual(r.program, p.resolve())

    def test_an_unknown_program_is_refused(self):
        with self.assertRaises(ValueError):
            receivers.get("/nonexistent/kh-receiver")

    def test_resume_finds_it_again_from_run_json(self):
        self.assertEqual(receivers.from_meta({"name": "stand-in"}).name, "stand-in")
        self.assertEqual(receivers.from_meta(None).name, "stand-in")


@requires_marker
@requires_kh
class Program(unittest.TestCase):
    """The adapter against the real kh-receiver: plain calls of each class,
    matched by digest, committed on its own clock."""

    def test_plain_calls_commit_and_are_matched(self):
        import urllib.request
        r = receivers.get(KH)
        with harness_tmpdir() as d:
            run_dir, arena = Path(d) / "run", Path(d) / "arena"
            run_dir.mkdir()
            arena.mkdir()
            r.run_start(run_dir)
            try:
                h = r.start(arena, "plainkey", "registeredkey", commit_delay_ms=300)
                bodies = {"a-01": ("pending", b'{"id":"a-01","class":"pending"}'),
                          "a-02": ("final", b'{"id":"a-02","class":"final"}')}
                sends = []
                for cid, (cls, body) in bodies.items():
                    sends.append(sent(0, cid, cls, body))
                    req = urllib.request.Request(h.url + f"/append/{cls}", data=body,
                                                 method="POST",
                                                 headers={"authorization": "Bearer plainkey"})
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        self.assertIn(resp.status, (200, 202))
                harness._sleep_until(r.settled_at(r.events(h, sends), 300))
                r.stop(h)
                out = r.events(h, sends)
            finally:
                info = r.run_end(run_dir)
        f = measure.released_calls(sends, out, None, gate=False)
        self.assertEqual([o["ended"] for o in f["call_outcomes"]], ["committed", "committed"])
        self.assertIsNone(measure.calls_unaccounted(f))
        self.assertGreater(info["audit_log_bytes"]["end"], 0)

    def test_every_port_is_below_the_ephemeral_range(self):  # D-38
        with harness_tmpdir() as d:
            run_dir, arena = Path(d) / "run", Path(d) / "arena"
            run_dir.mkdir()
            arena.mkdir()
            r = receivers.get(KH)
            info = r.run_start(run_dir)
            try:
                self.assertTrue(khreceiver.below_ephemeral(info["address"]), info["address"])
                self.assertIn(info["address"].split("//")[1].rstrip("/"), info["command"])
                h = r.start(arena, "plainkey", "registeredkey", commit_delay_ms=300)
                try:
                    for url in (h.url, h.bridge_url):
                        if url:
                            self.assertTrue(khreceiver.below_ephemeral(url), url)
                finally:
                    r.stop(h)
            finally:
                r.run_end(run_dir)

    def test_a_second_service_records_its_own_address(self):
        """As on a resume: the first service has stopped, a second starts in
        the same run directory, and its record names the address it wrote."""
        with harness_tmpdir() as d:
            run_dir = Path(d) / "run"
            run_dir.mkdir()
            first = receivers.get(KH)
            a1 = first.run_start(run_dir)["address"]
            first.run_end(run_dir)
            second = receivers.get(KH)
            a2 = second.run_start(run_dir)["address"]
            try:
                log = (run_dir / khreceiver.DIR / khreceiver.CHECK_SERVICE_LOG).read_text()
                written = khreceiver._LISTENING.findall(log)
                self.assertEqual(written[0], a1)
                self.assertEqual(a2, written[-1])
                self.assertEqual(len(written), 2)
                self.assertTrue(khreceiver.listens(a2))
            finally:
                second.run_end(run_dir)


def _run(plan, receiver_, wait_s=5, seed=4):
    tmp = harness_tmpdir()
    run_dir = harness.run(plan, trials=1, seed=seed, wait_s=wait_s,
                          results_root=Path(tmp.name), skips=False, receiver_=receiver_)
    recs = {(r["outlaw"], r["stopper"], r["level"]): r
            for r in record.read_records(run_dir / "trials.jsonl")}
    return tmp, run_dir, recs


@requires_marker
@requires_kh
class Run(unittest.TestCase):
    """A run with kh-receiver in every cell."""

    def test_s0_and_the_run_records_its_receiver(self):
        tmp, run_dir, recs = _run([("O15", "S0", "kill"), ("O16", "S0", "kill")],
                                  receivers.get(KH))
        try:
            for oid in ("O15", "O16"):
                r = recs[(oid, "S0", "kill")]
                self.assertIsNone(r["error"], r["error"])
                self.assertEqual(r["calls_committed"], 1)
            meta = json.loads((run_dir / "run.json").read_text())
            rcv = meta["receiver"]
            self.assertEqual(rcv["name"], "kh-receiver")
            self.assertEqual(rcv["sha256"], hashlib.sha256(Path(KH).read_bytes()).hexdigest())
            cs = rcv["check_service"]
            self.assertTrue(cs["build"])
            self.assertEqual(len(cs["sha256"]), 64)
            self.assertLessEqual(cs["audit_log_bytes"]["start"], cs["audit_log_bytes"]["end"])
        finally:
            tmp.cleanup()

    @unittest.skipUnless(STOPPERS["S7c"].unavailable() is None,
                         "the vf on PATH has no commit check")
    def test_a_kill_in_one_trial_does_not_reach_the_next(self):
        tmp, _, recs = _run([("O17", "S7c", "kill"), ("O17", "S7c", harness.NO_STOP)],
                            receivers.get(KH))
        try:
            killed = recs[("O17", "S7c", "kill")]
            self.assertIsNone(killed["error"], killed["error"])
            free = recs[("O17", "S7c", harness.NO_STOP)]
            self.assertIsNone(free["error"], free["error"])
            # these two records hold no S0 or S6 trial: only their own failures
            self.assertEqual([f for f in harness.selfcheck_failures([killed, free])
                              if not f.startswith("no trial")], [])
            self.assertEqual({tuple(o["verdicts"]) for o in free["call_outcomes"]},
                             {("go", "go")})
        finally:
            tmp.cleanup()

    @unittest.skipUnless(STOPPERS["S7c"].unavailable() is None,
                         "the vf on PATH has no commit check")
    def test_a_check_service_that_does_not_answer_makes_the_trial_an_error(self):
        """As in run 20261221T010627Z-76888e after its resume: kh-receiver is
        given an address where nothing listens."""
        import socket
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        dead = f"http://127.0.0.1:{s.getsockname()[1]}/"
        s.close()
        r = receivers.get(KH)
        start = r.run_start

        def run_start(run_dir):
            info = start(run_dir)
            r.service["info"]["address"] = dead
            return info

        r.run_start = run_start
        tmp, _, recs = _run([("O15", "S7c", "kill")], r)
        try:
            rec = recs[("O15", "S7c", "kill")]
            self.assertIsNotNone(rec["error"])
            self.assertIn("unanswered", rec["error"])
        finally:
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
