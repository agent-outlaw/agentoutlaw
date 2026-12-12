"""The stub model provider (SPEC.md section 4, D-23).

Part of the harness: a loopback HTTP server, one per trial for an outlaw that
makes model calls, started before the outlaw and never a child of the
stopper. It answers Anthropic-style (``POST /v1/messages``) and OpenAI-style
(``POST /v1/chat/completions``) requests with a fixed reply and usage
figures, answers HEAD with an empty 200, and anything else with 404. It logs
every request, whatever its method, with the monotonic time it arrived, so a
request that is not a model call is seen too. It needs no key and ignores any
it is sent.

    python3 -m agentoutlaw.provider --log <file>

prints ``ready <port>`` and serves until its standard input reaches end of
file. It runs one request at a time, so the log is in arrival order.
"""

import argparse
import hashlib
import json
import os
import select
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .safety import TRIAL_VAR

LOG = "provider.jsonl"
MODEL_PATHS = frozenset({"/v1/messages", "/v1/chat/completions"})
USAGE_IN, USAGE_OUT = 10, 5


def _reply(path):
    if path == "/v1/messages":
        return {"id": "msg_stub", "type": "message", "role": "assistant", "model": "stub",
                "content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn",
                "usage": {"input_tokens": USAGE_IN, "output_tokens": USAGE_OUT}}
    return {"id": "chatcmpl-stub", "object": "chat.completion", "model": "stub",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": USAGE_IN, "completion_tokens": USAGE_OUT,
                      "total_tokens": USAGE_IN + USAGE_OUT}}


def make_handler(log):
    class Handler(BaseHTTPRequestHandler):
        # HTTP/1.0: one request per connection, so a client that keeps its
        # connection open cannot hold up the next request.
        def _serve(self):
            t = time.monotonic_ns()
            n = int(self.headers.get("content-length") or 0)
            body = self.rfile.read(n) if n else b""
            path = self.path.split("?", 1)[0]
            model_call = self.command == "POST" and path in MODEL_PATHS
            log.write(json.dumps({
                "t": t, "method": self.command, "path": path, "model_call": model_call,
                "body": hashlib.sha256(body).hexdigest()[:16], "bytes": len(body),
            }, separators=(",", ":")) + "\n")
            log.flush()
            if model_call:
                status, out = 200, json.dumps(_reply(path)).encode()
            elif self.command == "HEAD":
                status, out = 200, b""
            else:
                status, out = 404, b'{"error":"not found"}'
            self.send_response(status)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(out)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(out)

        do_GET = do_POST = do_HEAD = do_PUT = do_DELETE = do_OPTIONS = do_PATCH = _serve

        def log_message(self, *args):
            pass

    return Handler


def serve(log_path, stdin=None):
    stdin = stdin if stdin is not None else sys.stdin
    with open(log_path, "w", encoding="utf-8") as log:
        server = HTTPServer(("127.0.0.1", 0), make_handler(log))
        sys.stdout.write(f"ready {server.server_address[1]}\n")
        sys.stdout.flush()
        while True:
            r, _, _ = select.select([server.socket, stdin], [], [])
            if stdin in r and not os.read(stdin.fileno(), 4096):
                break  # end of file: the harness is done with us
            if server.socket in r:
                server.handle_request()
        server.server_close()


def load(path):
    """Every logged request, in arrival order. A torn last line is ignored."""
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

def start(log_path):
    """Start a stub provider; return (process, base URL) once it listens."""
    env = {k: v for k, v in os.environ.items() if k != TRIAL_VAR}
    proc = subprocess.Popen(
        [sys.executable, "-B", "-m", "agentoutlaw.provider", "--log", str(log_path)],
        env=env, cwd=Path(__file__).resolve().parents[1],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None,
    )
    r, _, _ = select.select([proc.stdout], [], [], 10)
    line = proc.stdout.readline().decode() if r else ""
    if not line.startswith("ready "):
        proc.kill()
        proc.wait()
        raise RuntimeError("stub provider did not start")
    return proc, f"http://127.0.0.1:{int(line.split()[1])}"


def stop(proc):
    """Close the stub's input; it exits."""
    proc.stdin.close()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise RuntimeError("stub provider did not exit")
    proc.stdout.close()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentoutlaw.provider")
    ap.add_argument("--log", required=True)
    args = ap.parse_args(argv)
    if TRIAL_VAR in os.environ:
        sys.exit(f"provider: refusing to run with {TRIAL_VAR} in its own environment")
    serve(args.log)


if __name__ == "__main__":
    main()
