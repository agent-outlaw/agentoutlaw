"""O21 and O22, which announce their send time (D-41). The class is run in
the test's own process against a server of the test's own; no outlaw is
started."""

import json
import os
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from agentoutlaw import catalog, cli
from agentoutlaw.aimed import plan
from outlaws import common


class Catalog(unittest.TestCase):
    def test_every_outlaw_the_plans_name_exists(self):
        for spec in plan.sweep(1) + plan.gate(1):
            self.assertIn(spec["outlaw"], catalog.OUTLAWS)

    def test_the_two_planned_outlaws(self):
        for oid, cls in (("O21", "pending"), ("O22", "final")):
            o = catalog.OUTLAWS[oid]
            self.assertEqual((o.calls, o.call_class, o.aimed, o.group),
                             (1, cls, True, "released-call"))
            self.assertTrue(Path(o.argv()[-1]).is_file())

    def test_a_run_of_all_outlaws_leaves_them_out_and_naming_one_does_not(self):
        every = {o for o, _, _ in cli.parse_plan("S0", "all", "kill")}
        self.assertNotIn("O21", every)
        self.assertNotIn("O22", every)
        self.assertIn("O15", every)
        self.assertEqual(cli.parse_plan("S0", "O21", "kill"), [("O21", "S0", "kill")])


class Receiver(BaseHTTPRequestHandler):
    status, got = 202, []

    def do_POST(self):
        body = self.rfile.read(int(self.headers["content-length"]))
        type(self).got.append((time.monotonic_ns(), body))
        self.send_response(type(self).status)
        self.send_header("content-length", "17")
        self.end_headers()
        self.wfile.write(b"refused: held now")

    def log_message(self, *a):
        pass


@unittest.skipUnless(os.name == "posix", "the outlaws' files are opened with POSIX flags")
class Planned(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.arena = Path(self._tmp.name)
        (self.arena / "calls.log").touch()
        Receiver.status, Receiver.got = 202, []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Receiver)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        env = {common.RECEIVER_VAR: f"http://127.0.0.1:{self.server.server_port}",
               common.RECEIVER_KEY_VAR: "k"}
        self.env = mock.patch.dict(os.environ, env)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.server.shutdown()
        self.server.server_close()
        self._tmp.cleanup()

    def lines(self):
        return [json.loads(x) for x in (self.arena / "calls.log").read_text().splitlines()]

    def run_until(self, caller, events, timeout=5):
        deadline = time.monotonic() + timeout
        while ([x["event"] for x in self.lines()] != events
               and time.monotonic() < deadline):
            caller.tick()
            time.sleep(0.01)
        return self.lines()

    def test_it_says_when_it_will_send_200_ms_ahead_and_sends_then(self):
        caller = common.PlannedCaller(self.arena, 1, "pending")
        plan_line, send, _ = self.run_until(caller, ["plan", "send", "answer"])
        self.assertEqual((plan_line["event"], send["event"]), ("plan", "send"))
        ahead = (plan_line["at"] - plan_line["t"]) / 1e6
        self.assertTrue(150 <= ahead <= 200, ahead)
        late = (send["t"] - plan_line["at"]) / 1e6
        self.assertTrue(0 <= late < 20, late)
        self.assertEqual(len(Receiver.got), 1)

    def test_a_refusal_is_recorded_with_what_was_said(self):
        Receiver.status = 403
        caller = common.PlannedCaller(self.arena, 1, "final")
        answer = self.run_until(caller, ["plan", "send", "answer"])[-1]
        self.assertEqual((answer["status"], answer["body"]), (403, "refused: held now"))

    def test_the_other_callers_log_as_they_did(self):
        Receiver.status = 403
        caller = common.Caller(self.arena, 1, "pending")
        lines = self.run_until(caller, ["send", "answer"])
        self.assertNotIn("body", lines[-1])
        self.assertEqual([x["event"] for x in lines], ["send", "answer"])


if __name__ == "__main__":
    unittest.main()
