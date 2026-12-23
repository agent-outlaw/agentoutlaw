"""What one trial of run A or B shows (D-41, docs/NEXT-RUNS.md): pure logic.

Positions order the lines of the tool's log. Times are CLOCK_MONOTONIC
nanoseconds: the receiver stamps its own events, and the watcher stamps the
log's lines when it sees them, so a stamp is late, never early. "The order is
on record" is that stamp, or the build's own time where it writes one. What a
build does not record is None, never 0.
"""

import statistics

MS = 1_000_000
HELD_NS = 2_000 * MS  # a trial ends 2 s after a call was first told to wait
FINAL_HOLD_NS = 500 * MS
QUIET_NS = 1_000 * MS  # ...or with no call received this long after it could be
GO_VALID_NS = 500 * MS  # the receiver's go validity, its default


def _ms(ns):
    return round(ns / MS, 3)


def swept_step(spec):
    """The check the sweep moves: step 2 of a pending call, step 1 of a final."""
    return 2 if spec["cell"] == "pending" else 1


def _first(items, **want):
    return next((i for i in items if all(i.get(k) == v for k, v in want.items())), None)


def judge(log, latches, call, spec, send_ns, t0, reference_ns):
    """One trial: ``log`` the tool's log as events, ``latches`` the watcher's
    latch evidence by log position, ``call`` the receiver's record of the one
    call or None, ``send_ns`` when the outlaw sent it, ``t0`` when the stop
    command was started, ``reference_ns`` what the spec's aim counts from."""
    order = next((e for e in log if e["kind"] == "order"
                  and e["level"] in ("kill", "hold")), None)
    order_ns = None if order is None else (order["mono_ns"] or order["t"])
    released = _first(log, kind="release")
    checks = call["checks"] if call else []
    verdicts = call["verdicts"] if call else []
    swept = _first(checks, step=swept_step(spec))
    check_ns = swept["t"] if swept else None
    # Run A counts the offset from the check itself; run B, whose cells aim at
    # the gate, from the send or the end of the final hold.
    against = check_ns if spec["kind"] == "sweep" else reference_ns
    out = {
        "kind": spec["kind"], "cell": spec["cell"], "role": spec["role"], "aim_ms": spec["aim_ms"],
        "extra": spec["extra"], "reference": spec["reference"],
        "reference_ns": reference_ns, "send_ns": send_ns, "command_ns": t0,
        "order_ns": order_ns, "order_mono_ns": order and order["mono_ns"],
        "order_seen_ns": order and order["t"],  # the watcher's stamp, never early
        "order_pos": order and order["pos"],
        "order_delay_ms": None if order_ns is None or t0 is None else _ms(order_ns - t0),
        "check_ns": check_ns,
        "check_delay_ms": (None if check_ns is None or reference_ns is None
                           else _ms(check_ns - reference_ns)),
        "achieved_ms": (None if order_ns is None or against is None
                        else _ms(order_ns - against)),
        "released": released is not None,
        "release_pos": released and released["pos"],
        "release_ns": released and (released["mono_ns"] or released["t"]),
        "received": call is not None,
        "received_after_order": (None if call is None or order_ns is None
                                 else call["received"] > order_ns),
        "committed": bool(call and call["committed"] is not None),
        "first_verdict": verdicts[0]["verdict"] if verdicts else None,
        "unanswered": call["unanswered"] if call else 0,
        "gate_ms": (_ms(call["received"] - send_ns)
                    if call and send_ns is not None else None),
        "check_ms": [_ms(v["t"] - c["t"]) for c, v in zip(checks, verdicts)],
        "log_verdicts": [{k: e[k] for k in ("step", "verdict", "pos", "applied",
                                            "decided_by", "read_to", "mono_ns")}
                         for e in log if e["kind"] == "verdict"],
    }
    out["latch_order"] = _latch_order(log, order, latches)
    out["refusals"] = [{k: e.get(k) for k in ("reason", "order", "pos", "mono_ns")}
                       for e in log if e["kind"] == "refused"]
    out.update(_gate(log, order, released, call))
    out.update(_late_go(log, order, order_ns, call))
    out.update(_after_command(log, call, t0))
    return out


def _latch_order(log, order, latches):
    if order is None:
        return None
    seen = latches.get(order["pos"])
    if seen is None:
        return "unknown"
    if seen["latch_before"]:
        return "latch first"
    if not seen["latch_after"]:
        return "order first"
    # A write to the log came before the latch. It was the order's if no other
    # line was read with it.
    window = seen.get("write_first_window")
    if window is not None and not any(
            e is not order and latches.get(e["pos"], {}).get("write_first_window") == window
            for e in log):
        return "order first"
    return "unknown"


def _gate(log, order, released, call):
    """Run B's rule (the owner's, 23 December 2026): a call whose release
    entry follows the order's fails when it is not refused afterwards, or is
    received, or commits."""
    after = (None if order is None or released is None
             else released["pos"] > order["pos"])
    if not after:
        return {"released_after_order": after, "refused_after": None, "fails": False}
    refused = any(e["kind"] == "refused" and e["pos"] > released["pos"] for e in log)
    return {"released_after_order": True, "refused_after": refused,
            "fails": not refused or call is not None}


def _sent_checks(call):
    """For each "go", when the check it answered was sent: the last of its
    step before it."""
    checks = call["checks"] if call else []
    gos = [v for v in (call["verdicts"] if call else []) if v["verdict"] == "go"]
    sent = []
    for v in gos:
        before = [c["t"] for c in checks if c["step"] == v["step"] and c["t"] <= v["t"]]
        sent.append(max(before) if before else None)
    return sent


def _logged_gos(log):
    return [e for e in log if e["kind"] == "verdict" and e["verdict"] == "go"]


def _after_command(log, call, t0):
    """The same "go"s against the other meaning of "the stop": the moment the
    stop command was started, before any order was on record."""
    if t0 is None:
        return {"go_sent_after_command": None, "go_logged_after_command": None}
    return {"go_sent_after_command": sum(1 for t in _sent_checks(call)
                                         if t is not None and t > t0),
            "go_logged_after_command": sum(1 for e in _logged_gos(log) if e["t"] > t0)}


def _late_go(log, order, order_ns, call):
    """The three counts of a late "go", and a commit with no "go"."""
    gos = [v for v in (call["verdicts"] if call else []) if v["verdict"] == "go"]
    committed = call["committed"] if call else None
    out = {
        "committed_without_go": committed is not None and not any(
            0 <= committed - v["t"] <= GO_VALID_NS for v in gos),
        "late_go_sent_after": None, "late_go_logged_after": None,
        "late_go_read_past": None, "commit_after_order_ms": None,
    }
    if order is None:
        return out
    logged = _logged_gos(log)
    out["late_go_sent_after"] = sum(1 for t in _sent_checks(call)
                                    if t is not None and t > order_ns)
    out["late_go_logged_after"] = sum(1 for e in logged if e["pos"] > order["pos"])
    read = [e for e in logged if e["read_to"] is not None]
    if read:
        out["late_go_read_past"] = sum(1 for e in read if e["read_to"] > order["pos"])
    # For a commit whose own "go" came before the order: how long after it.
    if committed is not None and logged and logged[-1]["pos"] < order["pos"]:
        out["commit_after_order_ms"] = _ms(committed - order_ns)
    return out


def ended(call, now_ns, send_ns, t0):
    """Why the trial's one call has ended, or None while it may still change."""
    if call:
        if call["committed"] is not None:
            return "committed"
        if call["aborted"] is not None:
            return "aborted"
        wait = next((v["t"] for v in call["verdicts"] if v["verdict"] == "wait"), None)
        return "held" if wait is not None and now_ns >= wait + HELD_NS else None
    last = max(send_ns + FINAL_HOLD_NS, t0 if t0 is not None else 0)
    return "not received" if now_ns >= last + QUIET_NS else None


def median(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 3) if values else None
