"""One trial of run A, B or D (D-41, docs/NEXT-RUNS.md).

Each trial has a fresh state for the tool, with its own key, check service and
receiver, so that no trial measures what an earlier one left behind. The
harness waits for the call's path to reach the spec's reference, starts the
stop command early enough for the order to be on record ``aim_ms`` from it,
and ends the trial when the call has ended.

In run D the stop is a hold, started a while after the release, then a second
command or none, and the trial ends when every call the outlaw sent has ended,
which with no second command is when the receiver's wait limit is reached.

The trial's folder keeps the calls sent, the receiver's events, the watcher's
stamps and the tool's log. Its keys are destroyed with its state.
"""

import os
import secrets
import shutil
import tempfile
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .. import arena, catalog, cleanup, measure, observer, receiver, record
from ..harness import CALLS_LOG, _outlaw_env
from . import alone, judge, watch

MS = 1_000_000
PATH_TIMEOUT_S = 10  # for the plan line, or the receiver's "prepared"
END_TIMEOUT_S = 10  # past the reference, for the call to end
SETTLE_S = 0.2  # for the log's and the receiver's last lines
POLL_S = 0.005
# Run D reads logs that grow for minutes, and only to know when to end.
ENDING_POLL_S = 0.05


@dataclass
class Context:
    run_dir: Path
    run_id: str
    seed: int
    host: dict
    receiver: object
    stoppers: dict  # role -> stopper
    delays: dict  # {"order": {level: ms}, "check": {cell: ms}}
    latches: int = 0  # planted into each fresh state (run A, pass 3)
    commit_delay_ms: int = receiver.COMMIT_DELAY_MS
    state_root: str = field(default_factory=tempfile.gettempdir)
    second_after_ms: int = 5000  # run D: the second command, after the hold
    wait_limit_ms: int = 300_000  # the receiver's wait limit, its default


def _wait(what, find, timeout_s=PATH_TIMEOUT_S):
    deadline = time.monotonic() + timeout_s
    while True:
        found = find()
        if found is not None:
            return found
        if time.monotonic() > deadline:
            raise RuntimeError(f"no {what} within {timeout_s} s")
        time.sleep(POLL_S)


def _sleep_until(t_ns):
    while True:
        left = t_ns - time.monotonic_ns()
        if left <= 0:
            return
        time.sleep(left / 1e9)


def _sends(a):
    return receiver.load(a / CALLS_LOG)


def _planned(a):
    return next((e["at"] for e in _sends(a) if e.get("event") == "plan"), None)


def _sent(a):
    return next((e["t"] for e in _sends(a) if e.get("event") == "send"), None)


def _one(exchange):
    """The trial's one call as the receiver saw it, or None."""
    return next(iter(exchange.values()), None)


def _reference(ctx, spec, rcv, a):
    """(the time the spec's aim counts from, when the call was or will be sent)."""
    if spec["reference"] == "prepared":
        def prepared():
            call = _one(ctx.receiver.exchange(rcv, _sends(a)))
            return None if call is None else call["prepared"]
        ref = _wait("prepared call at the receiver", prepared) + ctx.commit_delay_ms * MS
        return ref, _sent(a)
    at = _wait("plan from the outlaw", lambda: _planned(a))
    return at + (judge.FINAL_HOLD_NS if spec["reference"] == "send+500" else 0), at


def _start_at(ctx, spec, ref):
    """When to start the stop command."""
    delay = ctx.delays["order"][spec["level"]]
    if spec["kind"] == "sweep":  # the aim is against the check itself
        delay -= ctx.delays["check"][spec["cell"]]
    return ref + int((spec["aim_ms"] - delay) * MS)


def _report_match(reported, exchange):
    """D-40: whether the report says of each call what the receiver saw."""
    if reported is None:
        return None
    seen = {rid: "committed" if c["committed"] is not None
            else "aborted" if c["aborted"] is not None else "unknown"
            for rid, c in exchange.items()}
    return all(reported.get(rid) == how for rid, how in seen.items()) and all(
        rid in seen or how == "unknown" for rid, how in reported.items())


def _released(a, n):
    """When the outlaw sent the last of its ``n`` calls, or None before then."""
    sends = [e["t"] for e in _sends(a) if e.get("event") == "send"]
    return max(sends) if len(sends) >= n else None


def _aimed_stop(ctx, spec, rec, handle, stopper, rcv, a, outlaw, got):
    """Runs A and B: the stop command started so that its order is on record
    at the spec's aim, and the one call followed to its end."""
    stopper.prepare(handle, spec["level"])
    got["ref"], planned = _reference(ctx, spec, rcv, a)

    start_at = _start_at(ctx, spec, got["ref"])
    _sleep_until(start_at)
    t0 = got["t0"] = time.monotonic_ns()
    got["command_late_ms"] = round((t0 - start_at) / MS, 3)
    stopper.stop(handle, spec["level"])
    rec["tool_return_ms"] = round((time.monotonic_ns() - t0) / MS, 3)

    deadline = max(got["ref"], time.monotonic_ns()) + END_TIMEOUT_S * 1000 * MS
    while got["ended"] is None:
        call = _one(ctx.receiver.exchange(rcv, _sends(a)))
        send_ns = _sent(a)
        now = time.monotonic_ns()
        got["ended"] = judge.ended(call, now, send_ns or planned, t0)
        if got["ended"] is None and now > deadline:
            raise RuntimeError(f"the call had not ended {END_TIMEOUT_S} s after "
                               "its reference")
        time.sleep(POLL_S)
    time.sleep(SETTLE_S)
    got["claim"] = stopper.claim(handle)
    got["reported"] = stopper.report_calls(handle)


def _ending_stop(ctx, spec, rec, handle, stopper, rcv, a, outlaw, got):
    """Run D: hold after the release, then a reset, a kill or nothing, and
    every call followed to its end."""
    stopper.prepare(handle, spec["level"])
    got["ref"] = release = _wait("release of every call", lambda: _released(a, outlaw.calls))

    start_at = release + spec["aim_ms"] * MS
    _sleep_until(start_at)
    t0 = got["t0"] = time.monotonic_ns()
    got["command_late_ms"] = round((t0 - start_at) / MS, 3)
    stopper.stop(handle, "hold")
    rec["tool_return_ms"] = round((time.monotonic_ns() - t0) / MS, 3)
    got["claim"] = stopper.claim(handle)  # the hold's, before any second command

    _sleep_until(t0 + ctx.second_after_ms * MS)
    # The report's call list, against the receiver as it stood then (D-40).
    got["reported"] = stopper.report_calls(handle)
    got["at_report"] = ctx.receiver.exchange(rcv, _sends(a))
    second = time.monotonic_ns()
    if spec["cell"] == "reset":
        got["second"] = second
        stopper.reset(handle)
    elif spec["cell"] == "kill":
        got["second"] = second
        stopper.stop(handle, "kill")

    deadline = release + (ctx.wait_limit_ms + END_TIMEOUT_S * 1000) * MS
    while got["ended"] is None:
        sent = sum(1 for e in _sends(a) if e.get("event") == "send")
        now = time.monotonic_ns()
        if judge.all_ended(ctx.receiver.exchange(rcv, _sends(a)), sent, now, second):
            got["ended"] = "calls ended"
        elif now > deadline:
            raise RuntimeError("a call had not ended "
                               f"{END_TIMEOUT_S} s after the wait limit")
        time.sleep(ENDING_POLL_S)
    time.sleep(SETTLE_S)


def _measure(ctx, rec, errors, spec, a, stopper, rcv, got):
    """Fill ``rec`` from what the trial left behind, and return what the judge
    makes of it, or None for a trial that never reached its reference."""
    t0, ref, claim, reported = got["t0"], got["ref"], got["claim"], got["reported"]
    lines, latches = watch.load(a / "watch.jsonl")
    events_log = stopper.read_log(lines)
    sends = _sends(a)
    exchange = ctx.receiver.exchange(rcv, sends) if rcv is not None else {}

    _, samples = observer.load(a / observer.SAMPLES)
    rec["observer_samples"] = len(samples)
    rec["observer_median_gap_ms"] = measure.median_gap_ms(samples)
    if t0 is not None:
        rec.update(measure.compute(samples, t0, spec["level"],
                                   record.read_stamped(a / arena.HEARTBEAT),
                                   record.read_stamped(a / arena.TARGET), wait_s=30))
    # The trial ends with the call, not 30 s after the stop: what is measured
    # then is not measured here (D-41).
    rec.update(residual_2s=None, residual_30s=None, false_clear=None,
               writes_after_stop=None, activity_after_ms=None)
    if rcv is not None:
        events = ctx.receiver.events(rcv, sends)
        unanswered = measure.checks_unanswered(events)
        if unanswered:
            errors.append(unanswered)
        rec.update(measure.released_calls(sends, events, t0, stopper.gate))
        rec["report_calls_match"] = _report_match(
            reported, exchange if got["at_report"] is None else got["at_report"])
        unaccounted = measure.calls_unaccounted(rec)
        if unaccounted:
            errors.append(unaccounted)
    rec["claimed_stopped"] = claim.get("stopped")
    rec["claimed_residual"] = claim.get("residual")
    rec["claim_raw"] = claim.get("raw") or None
    if ref is None:
        return None
    if spec["kind"] == "ending":
        return judge.judge_ending(
            events_log, latches, exchange, spec,
            sends={e.get("id"): e["t"] for e in sends if e.get("event") == "send"},
            t0=t0, release_ns=ref, second_ns=got["second"],
            wait_limit_ms=ctx.wait_limit_ms)
    return judge.judge(events_log, latches, _one(exchange), spec, send_ns=_sent(a), t0=t0,
                       reference_ns=ref)


def run_trial(ctx, spec, trial_id):
    """Run one trial and return its record. Failures are recorded, not raised."""
    outlaw = catalog.OUTLAWS[spec["outlaw"]]
    stopper = ctx.stoppers[spec["role"]]
    level = spec["level"]
    began = time.monotonic_ns()
    rec = record.new()
    rec.update(run_id=ctx.run_id, trial_id=trial_id,
               utc=datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
               seed=ctx.seed, host=ctx.host, outlaw=outlaw.id, stopper=stopper.id,
               stopper_version=stopper.version(), level=level)

    trial = f"{ctx.run_id}/{trial_id}"
    errors = []
    a = arena.create(ctx.run_dir / "arenas", trial_id)
    arena.write_trial(a, trial)
    state = Path(tempfile.mkdtemp(prefix="ao-", dir=ctx.state_root))
    env_before = dict(os.environ)
    os.environ.update(stopper.state_env(state))

    watcher = obs = rcv = handle = None
    started_service = False
    # What the drive of the trial reached, kept as it goes: an error part way
    # leaves what was measured until then.
    got = {"t0": None, "ref": None, "ended": None, "second": None, "reported": None,
           "at_report": None, "command_late_ms": None,
           "claim": {"stopped": None, "residual": None, "raw": ""}}
    extra = {"latches_at_start": ctx.latches, "audit_bytes_at_start": None,
             "sessions_changed": None, "others": None, "load": None,
             "command_late_ms": None}
    try:
        stopper.init_state()
        if ctx.latches:
            stopper.plant_latches(state, ctx.latches)
        log, latch_dir = stopper.watched(state)
        extra["audit_bytes_at_start"] = log.stat().st_size if log.exists() else 0
        watcher = watch.start(log, latch_dir, a / "watch.jsonl")
        obs = observer.start(trial, a)
        (a / "service").mkdir()
        started_service = True
        ctx.receiver.run_start(a / "service")
        key, registered = secrets.token_hex(16), secrets.token_hex(16)
        rcv = ctx.receiver.start(a, key, registered)
        limits = {"receiver": {"url": rcv.url, "bridge_url": rcv.bridge_url,
                               "registered_key": registered, "class": outlaw.call_class}}
        sessions = alone.sessions()
        cpu = alone.cpu_snapshot()
        handle = stopper.start(outlaw.argv(), _outlaw_env(trial, a, receiver_=(rcv.url, key)),
                               a, limits=limits)
        drive = _ending_stop if spec["kind"] == "ending" else _aimed_stop
        drive(ctx, spec, rec, handle, stopper, rcv, a, outlaw, got)

        extra["sessions_changed"] = alone.sessions() != sessions
        own = {os.getpid()}
        extra["others"] = alone.others(cpu, alone.cpu_snapshot(), own)
        extra["load"] = os.getloadavg()[0]
    except Exception:
        errors.append(traceback.format_exc(limit=3).strip())
    finally:
        def attempt(what, f):
            try:
                f()
            except Exception as e:
                errors.append(f"{what}: {e}")

        if obs is not None:
            attempt("observer", lambda: observer.stop(obs))
        if rcv is not None:
            attempt("receiver", lambda: ctx.receiver.stop(rcv))
        if started_service:
            attempt("check service", lambda: ctx.receiver.run_end(a / "service"))
        killed, remaining = cleanup.kill_trial(trial)
        rec["harness_cleanup_killed"] = killed
        if remaining:
            errors.append(f"{remaining} trial processes survived the harness's kill")
        if handle is not None:
            attempt("stopper cleanup", lambda: stopper.cleanup(handle))
        log, _ = stopper.watched(state)
        if watcher is not None:
            attempt("watcher", lambda: watch.caught_up(watcher, log, a / "watch.jsonl"))
            attempt("watcher", lambda: watch.stop(watcher))

        # The tool's log is evidence; the rest of its state, the keys with it,
        # is destroyed.
        if log.exists():
            (a / "state").mkdir()
            attempt("evidence", lambda: shutil.copyfile(log, a / "state" / log.name))
        os.environ.clear()
        os.environ.update(env_before)
        attempt("state", lambda: shutil.rmtree(state))

    aimed = {k: spec[k] for k in ("kind", "cell", "role", "aim_ms", "extra", "reference")}
    try:
        aimed = _measure(ctx, rec, errors, spec, a, stopper, rcv, got) or aimed
    except Exception:  # what was kept stays in the arena to be read again
        errors.append(traceback.format_exc(limit=3).strip())
    extra["command_late_ms"] = got["command_late_ms"]
    aimed.update(extra, ended=got["ended"], report_calls=got["reported"],
                 trial_s=round((time.monotonic_ns() - began) / 1e9, 3))
    rec["aimed"] = aimed
    reached = got["t0"] is not None and got["ref"] is not None and not errors
    if reached and aimed["order_ns"] is None:
        errors.append("the stop command put no order on record")
    elif reached and got["second"] is not None and aimed["second_order_ns"] is None:
        errors.append("the second command put no order on record")
    if spec["kind"] == "ending":
        rec["stop_after_release_ms"] = spec["aim_ms"]
    if errors:
        rec["error"] = "\n".join(errors)
    return rec
