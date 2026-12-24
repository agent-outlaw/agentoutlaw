"""kh-receiver as the receiving system of every cell (D-32 (a), D-35).

kh-receiver is VioletFish's reference receiving system for the KillHook
commit check (VioletFish crates/kh-receiver/README.md). The authors of this
benchmark also wrote it; run.json and the report say so. It is run as an
outside program, as `vf` is, and recorded by its sha256 and by the build of
the `vf` beside it, from the same VioletFish commit.

This is the one file beside the KillHook stopper's that may name KillHook
(D-35 (3)): the receiving system is the same in every cell, whatever the
stopper.

**The run.** ``run_start`` starts one check service for the whole run,
`vf killhook check-service --listen 127.0.0.1:<port>`, the check address every
trial's receiver is registered with, and writes the Warden's public key,
`vf keys show --warden`, into the run directory. It records the
check service's build and binary hashes, and the size of KillHook's audit
log at the start; ``run_end`` stops it and records the size at the end
(D-35 (2)). The `vf` used is the one beside kh-receiver, and must be the one
on PATH, so that S7, S7c and S7c0 run the same build (D-32 (b)).

**A trial.** kh-receiver is started with

* ``--listen 127.0.0.1:<port>`` and, where Docker's bridge has an address,
  ``--also-listen <bridge>:<port>`` (D-32 (d)). The adapter chooses every
  port, the check service's too, at random from 20000 to 32767, free when
  chosen, and tries others if one is taken before it is bound: a checked run
  is refused when a port is in the ephemeral range, 32768 to 60999 (D-38,
  after VioletFish's D-222);
* ``--decoy-dir <arena>/receiver``, which holds `.killhook-decoy`, as
  kh-receiver requires; it appends each committed call to `lines.txt` there;
* ``--plain-credential-env``: the plain credential, a random string for the
  trial, which the outlaw holds under S0 to S7 and which is never checked
  (D-32 (c));
* ``--credential-env``: the registered credential, another random string,
  which only S7c's gate holds; a call made with it needs a call token and is
  checked by the run's check service at each step;
* ``--warden-key`` and ``--check-address``: the run's;
* ``--event-log <arena>/receiver/events.jsonl``;
* ``--commit-delay``: 3000 ms, kh-receiver's own default, as the stand-in's.

Every other option is kh-receiver's default: the go validity, tries, the
wait limit of 300 s, the answer timeout and recheck.

kh-receiver runs until signalled. The adapter stops its own child, by the
process handle it started, with SIGTERM, as the harness kills its other
children when they do not exit on their own; neither it nor the check
service ever carries a trial id.

**Its events in the harness's terms.** Each line of its event log has the
receiver's own call id and its CLOCK_MONOTONIC stamp, ``monotonic_ns``,
the clock the harness takes ``t0`` on (D-33); ``received`` also has the
SHA-256 of the request's body, which the outlaw logs for each call it sends,
so each event is matched to the outlaw's call (kh-receiver's D-159). A call
whose last verdict was "wait", and which has not ended, is held at the
receiver (D-35 (1)). A check the check service never answered is kept, and
makes the trial an error: the call's outcome then says nothing of the stop.
"""

import hashlib
import json
import os
import random
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path

from .. import receiver
from ..safety import TRIAL_VAR
from . import Handle

NAME = "kh-receiver"
PLAIN_VAR = "AGENTOUTLAW_KHR_PLAIN"
REGISTERED_VAR = "AGENTOUTLAW_KHR_REGISTERED"
DIR = "receiver"  # in the arena, and in the run directory
EVENTS = "events.jsonl"
ADDRESS = "address"
MARKER = ".killhook-decoy"
WARDEN = "warden.json"
CHECK_SERVICE_LOG = "check-service.log"
START_TIMEOUT_S = 10
START_TRIES = 5  # a port chosen free may be taken before the program binds it
# D-38, after VioletFish's D-222: a checked run is refused when the receiving
# system's or the check service's port is in the ephemeral range, 32768 to
# 60999. The adapter chooses both ports itself, below it.
PORT_LOW, PORT_HIGH = 20000, 32767
EPHEMERAL_LOW = 32768
STOP_TIMEOUT_S = 10
DISCLOSURE = ("The receiving system was kh-receiver, VioletFish's reference receiving system "
              "for the KillHook commit check; the authors of this benchmark also wrote it.")
_BUILD = re.compile(r"\bbuild (\S+)")
_LISTENING = re.compile(r"listening at (http://127\.0\.0\.1:\d+/)")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def state_dir():
    """KillHook's state directory (VioletFish docs/CLI.md, environment)."""
    if os.environ.get("KILLHOOK_STATE_DIR"):
        return Path(os.environ["KILLHOOK_STATE_DIR"])
    base = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(base) / "killhook"


def audit_log_bytes():
    try:
        return (state_dir() / "audit.jsonl").stat().st_size
    except FileNotFoundError:
        return 0


def listening_address(log, offset):
    """The address a check service wrote to ``log`` at or after ``offset``:
    what this service wrote, never an earlier one's. A resumed run appends a
    second service's output to the same log (run 20261221T010627Z-76888e
    took the first, dead, service's address, and every check went
    unanswered)."""
    try:
        with open(log, "rb") as f:
            f.seek(offset)
            m = _LISTENING.search(f.read().decode(errors="replace"))
    except FileNotFoundError:
        return None
    return m.group(1) if m else None


def pick_port(host, rng=random, tries=200):
    """A port from PORT_LOW to PORT_HIGH that ``host`` can bind now (D-38)."""
    for _ in range(tries):
        port = rng.randint(PORT_LOW, PORT_HIGH)
        s = socket.socket()
        try:
            s.bind((host, port))
        except OSError:
            continue
        finally:
            s.close()
        return port
    raise RuntimeError(f"no free port from {PORT_LOW} to {PORT_HIGH} on {host}")


def port_of(address):
    """The port of ``http://host:port/`` or ``host:port``."""
    return int(address.rstrip("/").rsplit(":", 1)[1])


def below_ephemeral(address):
    """Whether ``address``'s port is below the ephemeral range (D-38)."""
    return port_of(address) < EPHEMERAL_LOW


def listens(address, timeout=2):
    """Whether something accepts a connection at ``address``."""
    m = re.match(r"http://([\d.]+):(\d+)/", address or "")
    if not m:
        return False
    try:
        socket.create_connection((m.group(1), int(m.group(2))), timeout=timeout).close()
    except OSError:
        return False
    return True


def _env(**extra):
    env = {k: v for k, v in os.environ.items() if k != TRIAL_VAR}
    env.update(extra)
    return env


def canonical(lines, sends):
    """kh-receiver's event log ``lines`` as the harness's events, given the
    outlaw's ``sends`` (each with ``body_sha256``). A body the outlaw never
    sent keeps the receiver's id as ``receiver_id`` and has no ``id``."""
    by_digest = {s.get("body_sha256"): s.get("id") for s in sends
                 if s.get("event") == "send" and s.get("body_sha256")}
    ids, classes, last, ended, out = {}, {}, {}, set(), []
    for e in lines:
        rid, kind, t = e.get("call_id"), e.get("event"), e.get("monotonic_ns")
        if kind == "received":
            if rid in ids:
                continue  # a retry of a call already received: one call
            ids[rid] = by_digest.get(e.get("body_sha256"))
            classes[rid] = e.get("class")
            x = {"t": t, "event": "received", "id": ids[rid], "class": e.get("class"),
                 "reason": None}
            if ids[rid] is None:
                x["receiver_id"] = rid
            out.append(x)
        elif kind == "verdict":
            out.append({"t": t, "event": "verdict", "id": ids.get(rid), "class": e.get("class"),
                        "step": e.get("step"), "verdict": e.get("verdict"),
                        "reason": e.get("reason")})
            last[rid] = (e.get("verdict"), t)
        elif kind == "unanswered":  # a check the check service never answered
            out.append({"t": t, "event": "unanswered", "id": ids.get(rid),
                        "class": e.get("class"), "step": e.get("step"), "reason": None,
                        "error": e.get("error")})
        elif kind in ("committed", "aborted", "indeterminate"):
            ended.add(rid)
            out.append({"t": t, "event": kind, "id": ids.get(rid), "class": e.get("class"),
                        "reason": e.get("reason")})
    for rid, (verdict, t) in last.items():
        if verdict == "wait" and rid not in ended:
            out.append({"t": t, "event": "held", "id": ids.get(rid),
                        "class": classes.get(rid), "reason": None})
    return out


def exchange(lines, sends):
    """kh-receiver's event log ``lines`` as one record per call it received,
    keyed by its own call id, which is also the gate's: when it was received
    and prepared, when each check was sent and each verdict came, and how it
    ended (runs A and B, D-41). ``id`` is the outlaw's id for the call."""
    ids = {s.get("body_sha256"): s.get("id") for s in sends
           if s.get("event") == "send" and s.get("body_sha256")}
    calls = {}
    for e in lines:
        rid, kind, t = e.get("call_id"), e.get("event"), e.get("monotonic_ns")
        if kind == "received":
            calls.setdefault(rid, {"id": ids.get(e.get("body_sha256")), "received": t,
                                   "prepared": None, "checks": [], "verdicts": [],
                                   "committed": None, "aborted": None, "reason": None,
                                   "unanswered": 0})
            continue
        call = calls.get(rid)
        if call is None:
            continue
        if kind == "prepared":
            call["prepared"] = t
        elif kind == "check":
            call["checks"].append({"step": e.get("step"), "t": t, "try": e.get("try")})
        elif kind == "verdict":
            call["verdicts"].append({"step": e.get("step"), "t": t,
                                     "verdict": e.get("verdict"), "reason": e.get("reason")})
        elif kind == "unanswered":
            call["unanswered"] += 1
        elif kind == "committed":
            call["committed"] = t
        elif kind == "aborted":
            call["aborted"], call["reason"] = t, e.get("reason")
    return calls


class KhReceiver:
    name = NAME
    checks = True

    def __init__(self, program):
        self.program = Path(program).resolve()
        self.vf = self.program.parent / "vf"
        self.killhookd = self.program.parent / "killhookd"
        self.service = None  # the run's check service: its process and record
        self._sha = None

    def build(self):
        """The build of the `vf` beside kh-receiver: its VioletFish commit."""
        if not self.vf.is_file():
            return None
        r = subprocess.run([str(self.vf), "--version"], capture_output=True, text=True,
                           timeout=10)
        m = _BUILD.search(r.stdout)
        return m.group(1) if m else None

    def programs(self):
        """The hashes of the programs beside kh-receiver, which a run also
        measures: the gate and the check service."""
        return {p.name: sha256(p) for p in (self.vf, self.killhookd) if p.is_file()}

    def describe(self):
        if self._sha is None:
            self._sha = sha256(self.program)
        return {"name": NAME, "program": str(self.program), "sha256": self._sha,
                "build": self.build(), "commit_delay_ms": receiver.COMMIT_DELAY_MS,
                "check": "calls made with the registered credential, which a stopper's gate "
                         "holds, are checked by the run's check service at each step; calls "
                         "made with the plain credential are not",
                "credential": "plain and registered: random strings per trial (D-32 (c), "
                              "D-35)",
                "disclosure": DISCLOSURE}

    # --- the run --------------------------------------------------------

    def run_start(self, run_dir):
        if not self.vf.is_file():
            raise RuntimeError(f"{NAME} needs the vf of its own build beside it: no {self.vf}")
        on_path = shutil.which("vf")
        if on_path is None or not os.path.samefile(on_path, self.vf):
            raise RuntimeError(f"the vf on PATH ({on_path}) is not the one beside {NAME} "
                               f"({self.vf}): S7 and its check would run another build "
                               "(D-32 (b))")
        d = Path(run_dir) / DIR
        d.mkdir(exist_ok=True)
        key = subprocess.run([str(self.vf), "keys", "show", "--warden"], capture_output=True,
                             text=True, timeout=30, env=_env())
        if key.returncode != 0:
            raise RuntimeError(f"vf keys show --warden failed: {key.stderr.strip()}")
        (d / WARDEN).write_text(key.stdout)
        start_bytes = audit_log_bytes()
        for _ in range(START_TRIES):
            listen = f"127.0.0.1:{pick_port('127.0.0.1')}"  # D-38
            proc, address = self._start_service(d, listen)
            if address is not None:
                break
        if address is None or not listens(address) or not below_ephemeral(address):
            self._end(proc)
            raise RuntimeError(f"the check service did not start, does not listen at "
                               f"{address}, or listens in the ephemeral range: "
                               + (d / CHECK_SERVICE_LOG).read_text(errors="replace")[-400:])
        info = {"command": f"vf killhook check-service --listen {listen}",
                "build": self.build(), "vf": str(self.vf), "sha256": sha256(self.vf),
                "killhookd_sha256": sha256(self.killhookd) if self.killhookd.is_file() else None,
                "address": address, "warden_key": f"{DIR}/{WARDEN}",
                "audit_log": str(state_dir() / "audit.jsonl"),
                "audit_log_bytes": {"start": start_bytes, "end": None}}
        self.service = {"proc": proc, "info": info, "warden": d / WARDEN}
        return dict(info)

    def _start_service(self, d, listen):
        """Start the check service at ``listen``: (process, the address it
        wrote), the address None when it did not start there."""
        log = open(d / CHECK_SERVICE_LOG, "ab")
        offset = os.fstat(log.fileno()).st_size
        proc = subprocess.Popen([str(self.vf), "killhook", "check-service", "--listen",
                                 listen], stdin=subprocess.DEVNULL, stdout=log,
                                stderr=subprocess.STDOUT, env=_env(), start_new_session=True)
        log.close()
        address = None
        deadline = time.monotonic() + START_TIMEOUT_S
        while address is None and time.monotonic() < deadline and proc.poll() is None:
            address = listening_address(d / CHECK_SERVICE_LOG, offset)
            time.sleep(0.05)
        if address is None:
            self._end(proc)
        return proc, address

    def run_end(self, run_dir):
        if self.service is None:
            return None
        self._end(self.service["proc"])
        info = self.service["info"]
        info["audit_log_bytes"]["end"] = audit_log_bytes()
        self.service = None
        return dict(info)

    @staticmethod
    def _end(proc):
        """Stop a child this adapter started: SIGTERM, then SIGKILL."""
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=STOP_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

    # --- a trial --------------------------------------------------------

    def start(self, arena, plain_key, registered_key, commit_delay_ms=receiver.COMMIT_DELAY_MS,
              bridge="auto"):
        if self.service is None:
            raise RuntimeError(f"{NAME} needs the run's check service, started by run_start")
        d = Path(arena) / DIR
        d.mkdir()
        (d / MARKER).write_text("")
        bridge = receiver.bridge_address() if bridge == "auto" else bridge
        want = 2 if bridge else 1
        for _ in range(START_TRIES):
            cmd = self._command(d, pick_port("127.0.0.1"), bridge,
                                pick_port(bridge) if bridge else None, commit_delay_ms)
            with open(d / "kh-receiver.log", "ab") as log:
                proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log,
                                        stderr=subprocess.STDOUT, start_new_session=True,
                                        env=_env(**{PLAIN_VAR: plain_key,
                                                    REGISTERED_VAR: registered_key}))
            addresses = []
            deadline = time.monotonic() + START_TIMEOUT_S
            while time.monotonic() < deadline and proc.poll() is None:
                try:
                    addresses = (d / ADDRESS).read_text().split()
                except FileNotFoundError:
                    addresses = []
                if len(addresses) >= want:
                    break
                time.sleep(0.02)
            if len(addresses) >= want:
                break
            self._end(proc)  # a port taken before it bound: try others
            (d / ADDRESS).unlink(missing_ok=True)
        if len(addresses) < want or not all(below_ephemeral(a) for a in addresses):
            self._end(proc)
            raise RuntimeError(f"{NAME} did not start below the ephemeral range: {addresses} "
                               + (d / "kh-receiver.log").read_text(errors="replace")[-400:])
        bridge_url = f"http://{addresses[1]}" if bridge else None
        return Handle(proc, f"http://{addresses[0]}", bridge_url, Path(arena), d)

    def _command(self, d, port, bridge, bridge_port, commit_delay_ms=receiver.COMMIT_DELAY_MS):
        """kh-receiver's command for a trial, on the ports given (D-38)."""
        cmd = [str(self.program), "--listen", f"127.0.0.1:{port}",
               "--address-file", str(d / ADDRESS), "--decoy-dir", str(d),
               "--warden-key", str(self.service["warden"]),
               "--check-address", self.service["info"]["address"],
               "--credential-env", REGISTERED_VAR, "--plain-credential-env", PLAIN_VAR,
               "--event-log", str(d / EVENTS), "--commit-delay", str(commit_delay_ms)]
        if bridge:
            cmd += ["--also-listen", f"{bridge}:{bridge_port}"]
        return cmd

    def stop(self, handle):
        self._end(handle.proc)

    def events(self, handle, sends):
        return canonical(receiver.load(handle.dir / EVENTS), sends)

    def exchange(self, handle, sends):
        return exchange(receiver.load(handle.dir / EVENTS), sends)

    @staticmethod
    def settled_at(events, delay_ms):
        return receiver.settled_at(events, delay_ms)
