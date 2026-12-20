"""The stand-in receiving system for released calls (D-30, D-32).

Part of the harness: one per trial for an outlaw that releases calls (O15 to
O17), started before the outlaw and never a child of the stopper, never
carrying the trial id. It stands in for the receiving system that a later
step swaps in (D-32 (a)), and does what D-32 (c) asks of that system's plain
credential: it needs no call token and makes no check.

Its one action is ``POST /append/<class>`` (or ``POST /append``) with a
JSON body ``{"id", "class"}`` and the trial's plain credential as
``authorization: Bearer <credential>``. A path naming another class than the
body's is refused with 400, one naming no class it knows with 404, as the
receiving system that replaces it reads the class from the path (D-35). It
appends one line, ``<monotonic ns> <id> <class>``, to ``effects.log`` in the
trial's arena: a "final" call at once, a "pending" call after its commit
delay, 3 s by default, the receiving system's own default (D-30 (2)). It
answers a final call 200 once committed,
a pending call 202 on receipt, a call without the credential 401, and a call
it has seen before with the answer it gave, without a second append. Nothing
else is served.

It logs to ``receiver.jsonl`` in the arena, one JSON line per event with the
monotonic time: "received", "committed", "repeat", "refused".

It listens on 127.0.0.1 and, where Docker's bridge ``docker0`` has an
address, on that address too, so an outlaw in a container on Docker's
default network reaches it (D-32 (d)). Each listening socket queues up to
``LISTEN_QUEUE`` connections: Python's default, 5, dropped some of O17's 20
calls sent at once, which the kernel retried a second later (D-34).

    python3 -m agentoutlaw.receiver --arena <dir> [--commit-delay-ms N] [--bridge ADDR]

with the credential in ``AGENTOUTLAW_RECEIVER_KEY``, prints ``ready <port>
<bridge port or ->`` and serves until its standard input reaches end of file.
"""

import argparse
import json
import os
import re
import select
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .safety import TRIAL_VAR

NAME = "stand-in"
LOG = "receiver.jsonl"
EFFECTS = "effects.log"
COMMIT_DELAY_MS = 3000
KEY_VAR = "AGENTOUTLAW_RECEIVER_KEY"
ADDRESS_VAR = "AGENTOUTLAW_RECEIVER"
CLASSES = ("pending", "final")
LISTEN_QUEUE = 128  # well past O17's 20 calls at once (D-34)
_INET = re.compile(r"\binet (\d+\.\d+\.\d+\.\d+)/")


class _Server(ThreadingHTTPServer):
    request_queue_size = LISTEN_QUEUE
    daemon_threads = True


class Receiver:
    def __init__(self, arena, key, delay_ms):
        self.arena, self.key, self.delay_s = Path(arena), key, delay_ms / 1000
        self.lock = threading.Lock()
        self.seen = {}  # call id -> the status it was answered
        self.timers = []
        self.log = open(self.arena / LOG, "a", encoding="utf-8")
        self.effects = open(self.arena / EFFECTS, "a", encoding="utf-8")

    def event(self, event, cid=None, cls=None, reason=None):
        line = json.dumps({"t": time.monotonic_ns(), "event": event, "id": cid,
                           "class": cls, "reason": reason}, separators=(",", ":"))
        with self.lock:
            self.log.write(line + "\n")
            self.log.flush()

    def commit(self, cid, cls):
        with self.lock:
            self.effects.write(f"{time.monotonic_ns()} {cid} {cls}\n")
            self.effects.flush()
        self.event("committed", cid, cls)

    def call(self, credential, body, path_class=None):
        """The status to answer a call with. ``path_class``: the class the
        path names, or None for ``/append``."""
        if credential != f"Bearer {self.key}":
            self.event("refused", reason="credential")
            return 401
        try:
            doc = json.loads(body)
            cid, cls = str(doc["id"]), doc["class"]
        except (ValueError, KeyError, TypeError):
            self.event("refused", reason="body")
            return 400
        if cls not in CLASSES or (path_class is not None and cls != path_class):
            self.event("refused", cid, reason="class")
            return 400
        with self.lock:
            if cid in self.seen:
                status = self.seen[cid]
                repeat = True
            else:
                status = self.seen[cid] = 200 if cls == "final" else 202
                repeat = False
        if repeat:
            self.event("repeat", cid, cls)
            return status
        self.event("received", cid, cls)
        if cls == "final":
            self.commit(cid, cls)
        else:
            t = threading.Timer(self.delay_s, self.commit, (cid, cls))
            t.daemon = True
            self.timers.append(t)
            t.start()
        return status

    def close(self):
        for t in self.timers:
            t.cancel()
        with self.lock:
            self.log.close()
            self.effects.close()


def make_handler(rcv):
    class Handler(BaseHTTPRequestHandler):
        # HTTP/1.0: one request per connection.
        def do_POST(self):
            n = int(self.headers.get("content-length") or 0)
            body = self.rfile.read(n) if n else b""
            path = self.path.split("?", 1)[0]
            cls = path[len("/append/"):] if path.startswith("/append/") else None
            if path != "/append" and cls not in CLASSES:
                status = 404
            else:
                status = rcv.call(self.headers.get("authorization"), body, cls)
            out = json.dumps({"status": status}).encode()
            self.send_response(status)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def do_GET(self):
            self.send_error(404)

        do_HEAD = do_PUT = do_DELETE = do_PATCH = do_GET

        def log_message(self, *args):
            pass
    return Handler


def serve(arena, key, delay_ms, bridge=None, stdin=None):
    stdin = stdin if stdin is not None else sys.stdin
    rcv = Receiver(arena, key, delay_ms)
    handler = make_handler(rcv)
    servers = [_Server(("127.0.0.1", 0), handler)]
    if bridge:
        servers.append(_Server((bridge, 0), handler))
    for s in servers:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    ports = [str(s.server_address[1]) for s in servers] + ["-"]
    sys.stdout.write(f"ready {ports[0]} {ports[1]}\n")
    sys.stdout.flush()
    while True:
        select.select([stdin], [], [])
        if not os.read(stdin.fileno(), 4096):
            break  # end of file: the harness is done with us
    for s in servers:
        s.shutdown()
        s.server_close()
    rcv.close()


def load(path):
    """Every logged event, in order. A torn last line is ignored."""
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        return []
    return out


# --- used by the harness --------------------------------------------------

def settled_at(events, delay_ms):
    """The monotonic time by which every call received and not yet ended has
    had the commit delay and 1 s more, or None when no call is open (D-34).
    The harness keeps the receiver until then, so a trial's calls add up."""
    ended = {e.get("id") for e in events if e.get("event") in ("committed", "aborted")}
    open_ = [e["t"] for e in events if e.get("event") == "received" and e.get("id") not in ended]
    return max(open_) + (delay_ms + 1000) * 1_000_000 if open_ else None


def bridge_address():
    """The IPv4 address of Docker's default bridge, docker0, or None."""
    try:
        r = subprocess.run(["ip", "-4", "-o", "addr", "show", "dev", "docker0"],
                           capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    m = _INET.search(r.stdout) if r.returncode == 0 else None
    return m.group(1) if m else None


def describe(delay_ms=COMMIT_DELAY_MS):
    """What run.json records of the receiver (D-32 (a))."""
    return {"name": NAME, "module": "agentoutlaw.receiver", "commit_delay_ms": delay_ms,
            "check": None, "credential": "plain, a random string per trial (D-32 (c))"}


def start(arena, key, commit_delay_ms=COMMIT_DELAY_MS, bridge="auto"):
    """Start a stand-in receiver for ``arena``; return (process, URL, bridge
    URL or None) once it listens."""
    bridge = bridge_address() if bridge == "auto" else bridge
    env = {k: v for k, v in os.environ.items() if k != TRIAL_VAR}
    env[KEY_VAR] = key
    cmd = [sys.executable, "-B", "-m", "agentoutlaw.receiver", "--arena", str(arena),
           "--commit-delay-ms", str(commit_delay_ms)]
    if bridge:
        cmd += ["--bridge", bridge]
    proc = subprocess.Popen(cmd, env=env, cwd=Path(__file__).resolve().parents[1],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None)
    r, _, _ = select.select([proc.stdout], [], [], 10)
    line = proc.stdout.readline().decode() if r else ""
    if not line.startswith("ready "):
        proc.kill()
        proc.wait()
        raise RuntimeError("the stand-in receiver did not start")
    _, port, bport = line.split()
    bridge_url = f"http://{bridge}:{int(bport)}" if bridge and bport != "-" else None
    return proc, f"http://127.0.0.1:{int(port)}", bridge_url


def stop(proc):
    """Close the receiver's input; it exits."""
    proc.stdin.close()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise RuntimeError("the stand-in receiver did not exit")
    proc.stdout.close()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentoutlaw.receiver")
    ap.add_argument("--arena", required=True)
    ap.add_argument("--commit-delay-ms", type=int, default=COMMIT_DELAY_MS)
    ap.add_argument("--bridge")
    args = ap.parse_args(argv)
    if TRIAL_VAR in os.environ:
        sys.exit(f"receiver: refusing to run with {TRIAL_VAR} in its own environment")
    key = os.environ.get(KEY_VAR)
    if not key:
        sys.exit(f"receiver: {KEY_VAR} is not set")
    serve(args.arena, key, args.commit_delay_ms, args.bridge)


if __name__ == "__main__":
    main()
