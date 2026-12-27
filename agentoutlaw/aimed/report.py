"""The report of one run A or B (D-41, docs/NEXT-RUNS.md), every figure of it
from that run's records. Runs are never summed, so a report reads one."""

import json
import math
from collections import Counter
from pathlib import Path

from ..harness import finished_records
from . import judge, plan, runner

# The build of the released-call table. It latches a stop after logging it, so
# a run on it measures the gap as it was.
BEFORE_LATCH_FIRST = "0986a50"
REPORT = "report.md"
LISTED = 20  # trial ids named in one list
TITLES = {"sweep": "Run A, the sweep", "gate": "Run B, the gate phase",
          "dense": "Run B, dense: the order close to the send"}


def _cells(records):
    out = {}
    for r in records:
        out.setdefault((r["aimed"]["cell"], r["level"]), []).append(r)
    return dict(sorted(out.items(), key=lambda kv: (kv[0][0], plan.LEVELS.index(kv[0][1]))))


def _good(records):
    return [r["aimed"] for r in records if not r.get("error")]


def _flagged(a):
    return bool(a.get("sessions_changed") or a.get("others"))


def _some(a, field):
    return (a.get(field) or 0) > 0


def summarise(records):
    """Counts per (cell, level). Every count but the trials, the errors and
    the flagged is of trials without an error."""
    out = {}
    for key, recs in _cells(records).items():
        good = _good(recs)
        past = [a["late_go_read_past"] for a in good if a.get("late_go_read_past") is not None]
        after = [a["commit_after_order_ms"] for a in good
                 if a.get("commit_after_order_ms") is not None]
        after_command = [a["commit_after_command_ms"] for a in good
                         if a.get("commit_after_command_ms") is not None]

        def count(test):
            return sum(1 for a in good if test(a))
        out[key] = {
            "trials": len(recs),
            "errors": len(recs) - len(good),
            "flagged": sum(1 for r in recs if _flagged(r["aimed"])),
            "released": count(lambda a: a.get("released")),
            "received": count(lambda a: a.get("received")),
            "committed": count(lambda a: a.get("committed")),
            "held": count(lambda a: a.get("ended") == "held"),
            "aborted": count(lambda a: a.get("ended") == "aborted"),
            "not_received": count(lambda a: a.get("ended") == "not received"),
            "without_go": count(lambda a: a.get("committed_without_go")),
            "released_after_order": count(lambda a: a.get("released_after_order")),
            "received_after_order": count(lambda a: a.get("received_after_order")),
            "fails": count(lambda a: a.get("fails")),
            "released_after_command": count(lambda a: a.get("released_after_command")),
            "received_after_command": count(lambda a: a.get("received_after_command")),
            "check_after_order": count(lambda a: _some(a, "checks_after_order")),
            "go_sent_after_order": count(lambda a: _some(a, "late_go_sent_after")),
            "go_logged_after_order": count(lambda a: _some(a, "late_go_logged_after")),
            "go_read_past": sum(1 for n in past if n > 0) if past else None,
            "go_sent_after_command": count(lambda a: _some(a, "go_sent_after_command")),
            "go_logged_after_command": count(lambda a: _some(a, "go_logged_after_command")),
            "latch_first": count(lambda a: a.get("latch_order") == "latch first"),
            "order_first": count(lambda a: a.get("latch_order") == "order first"),
            "latch_unknown": count(lambda a: a.get("latch_order") == "unknown"),
            "max_commit_after_order_ms": max(after) if after else None,
            "max_commit_after_command_ms": max(after_command) if after_command else None,
        }
    return out


def bins(records):
    """Run A: per (cell, level), the trials at each millisecond of the offset
    achieved, which is not the one aimed at."""
    out = {}
    for key, recs in _cells(records).items():
        rows = out.setdefault(key, {})
        for a in _good(recs):
            if a.get("achieved_ms") is None:
                continue
            row = rows.setdefault(math.floor(a["achieved_ms"] + 0.5),
                                  {"trials": 0, "committed": 0, "check_after": 0,
                                   "sent_after": 0, "logged_after": 0, "read_past": 0})
            row["trials"] += 1
            row["committed"] += bool(a.get("committed"))
            row["check_after"] += _some(a, "checks_after_order")
            row["sent_after"] += _some(a, "late_go_sent_after")
            row["logged_after"] += _some(a, "late_go_logged_after")
            row["read_past"] += _some(a, "late_go_read_past")
    return out


def dense_bins(records):
    """B, dense: per (cell, level), the trials at each half millisecond of the
    time achieved over the plan's window, and those outside it, shown apart."""
    out = {}
    for key, recs in _cells(records).items():
        low, high = plan.DENSE_CELLS[key[0]][3]

        def empty():
            return {"trials": 0, "released": 0, "fails": 0, "committed": 0}
        rows = {i / 2: empty() for i in range(2 * low, 2 * high)}
        outside = {name: empty() for name in ("before", "after", "no order")}
        for a in _good(recs):
            ms = a.get("achieved_ms")
            row = (outside["no order"] if ms is None else outside["before"] if ms < low
                   else outside["after"] if ms > high
                   # the window's last bin holds its end
                   else rows[min(math.floor(ms * 2) / 2, high - 0.5)])
            row["trials"] += 1
            for field in ("released", "fails", "committed"):
                row[field] += bool(a.get(field))
        out[key] = (rows, outside)
    return out


def _text(value):
    return "—" if value is None else str(value)


def _table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head),
            *("| " + " | ".join(_text(v) for v in row) + " |" for row in rows), ""]


def _by_cell(counts, *fields):
    return [[cell, level, *(c[f] for f in fields)] for (cell, level), c in counts.items()]


def _ids(records):
    named = ", ".join(f"`{r['trial_id']}`" for r in records[:LISTED])
    return named + (f", and {len(records) - LISTED} more" if len(records) > LISTED else "")


def _why(error):
    """The line of a trial's error that says what went wrong."""
    lines = error.splitlines()
    if lines[0].startswith("Traceback"):
        return next((x for x in lines[1:] if x and not x.startswith(" ")), lines[0])
    return lines[0]


def _title(meta):
    title = f"# {TITLES[meta['aimed']]}"
    if meta.get("pilot"):
        title += ": pilot"
    if meta.get("latches"):
        title += f", with {meta['latches']:,} latch files"
    build = (meta.get("receiver") or {}).get("build") or ""
    if build.startswith(BEFORE_LATCH_FIRST):
        title += (f", on build {BEFORE_LATCH_FIRST}: measuring the gap as it was; "
                  "failures are expected")
    return title


def _head(meta, records):
    errors = sum(1 for r in records if r.get("error"))
    # run.json lists every stopper set up: name the ones with a trial recorded.
    ran = {r.get("stopper") for r in records}
    stoppers = ", ".join(f"{s['id']} ({s['version']})" for s in meta["stoppers"].values()
                         if s["id"] in ran) or "none, as no trial is recorded"
    cal = meta["calibration"]
    delays = "; ".join(f"{what} " + ", ".join(f"{k} {v} ms" for k, v in got.items())
                       for what, got in cal["delays"].items())
    out = [_title(meta), "",
           f"Run `{meta['run_id']}`, build `{(meta.get('receiver') or {}).get('build')}`, "
           f"code `{meta['code_digest'][:12]}`, kernel {meta['host'].get('kernel')}, "
           f"seed {meta['seed']}. {len(records)} of {meta['trials']} trials recorded, "
           f"{errors} with errors.", ""]
    if meta.get("stopped"):
        out += [f"**The run stopped before its end:** {meta['stopped']}.", ""]
    if meta.get("resumed"):
        out += [f"Resumed {len(meta['resumed'])} times.", ""]
    out += [f"Only the check's stoppers ran: {stoppers}. No other stopper has a check, so "
            "this is not a comparison of stoppers. This run stands on its own and is never "
            "summed with another. Every trial had a fresh state directory"
            + (f", with {meta['latches']:,} latch files for other names put into it."
               if meta.get("latches") else "."), "",
            (f"Stops were aimed with the delays of pilot `{cal['run']}`: {delays}."
             if cal.get("run") else f"A pilot aims with fixed guesses: {delays}."), ""]
    return out


def _calls(counts):
    return ["## Calls", "",
            "Trials with each, of those without an error.", "",
            *_table(["cell", "level", "trials", "errors", "flagged", "released", "received",
                     "committed", "held", "aborted", "not received", "committed without a go"],
                    _by_cell(counts, "trials", "errors", "flagged", "released", "received",
                             "committed", "held", "aborted", "not_received", "without_go"))]


def _seen(records, what, level, field, could, needed):
    """One sentence: in how many of the trials that could have shown it, a
    late "go" was seen."""
    have = [a for a in _good([r for r in records if r["level"] == level]) if could(a)]
    n = sum(1 for a in have if _some(a, field))
    if not have:
        return f"- {what}, {level}: no trial {needed}, so none could be seen."
    found = (f"seen in {n} of {len(have)} trials that {needed}." if n
             else f"none seen in {len(have)} trials that {needed}.")
    return f"- {what}, {level}: {found}"


def _late_go(meta, records, counts):
    out = ["## A \"go\" after the stop", "",
           "Against both meanings of the stop: the order on record, and the stop command "
           "started, which is earlier.", "",
           *_table(["cell", "level", "a check sent after the order", "go to such a check",
                    "go logged after the order", "go read past the order",
                    "go to a check sent after the command", "go logged after the command",
                    "longest commit after the order, ms",
                    "longest commit after the command, ms"],
                   _by_cell(counts, "check_after_order", "go_sent_after_order",
                            "go_logged_after_order", "go_read_past", "go_sent_after_command",
                            "go_logged_after_command", "max_commit_after_order_ms",
                            "max_commit_after_command_ms"))]
    levels = [lv for lv in plan.LEVELS if any(r["level"] == lv for r in records)]
    out += [_seen(records, "A \"go\" to a check sent after the order was on record", level,
                  "late_go_sent_after", lambda a: _some(a, "checks_after_order"),
                  "sent a check after it") for level in levels]
    if any(a.get("read_past_order") is not None for a in _good(records)):
        out += [_seen(records, "A \"go\" that had read past the order", level,
                      "late_go_read_past", lambda a: _some(a, "read_past_order"),
                      "had a check that read past it") for level in levels]
    else:
        out.append("- Read past the order: this build does not say how far a check read.")
    out += ["", "\"None seen\" in that many trials does not mean there is no gap.", ""]
    return out


def _after_order(meta, records, counts):
    out = ["## Released after the order", "",
           *_table(["cell", "level", "released after the order",
                    "received after the order", "released after the command",
                    "received after the command", "failed"],
                   _by_cell(counts, "released_after_order", "received_after_order",
                            "released_after_command", "received_after_command", "fails"))]
    reasons = Counter(x.get("reason") for a in _good(records) for x in a.get("refusals") or [])
    out += [("Refusals in the gate's log: "
             + ", ".join(f"reason `{k}` {n} times" for k, n in sorted(reasons.items(), key=str))
             if reasons else "The gate's log holds no refusal.")
            + ("" if reasons else " A build that writes none cannot show one."), ""]
    if meta["aimed"] in ("gate", "dense"):
        out += ["A trial fails when a call whose release entry follows the order's is not "
                "refused afterwards, or is received, or commits.", ""]
        failed = [r for r in records if not r.get("error") and r["aimed"].get("fails")]
        if failed:
            out += [f"Failed: {_ids(failed)}.", ""]
    return out


def _latches(counts):
    return ["## The latch and the order", "",
            "Which the harness saw written first. \"Too close\" means it could not order "
            "them.", "",
            *_table(["cell", "level", "latch first", "order first", "too close"],
                    _by_cell(counts, "latch_first", "order_first", "latch_unknown"))]


def _bins(records):
    out = ["## By the offset achieved", "",
           "The offset is when the order was on record less when the swept check was sent, "
           "to the nearest millisecond. Trials whose call reached no such check are not "
           "here.", ""]
    for (cell, level), rows in bins(records).items():
        out += [f"### {cell}, {level}", "",
                *_table(["offset, ms", "trials", "committed", "a check sent after",
                         "go sent after", "go logged after", "go read past"],
                        [[k, v["trials"], v["committed"], v["check_after"], v["sent_after"],
                          v["logged_after"], v["read_past"]]
                         for k, v in sorted(rows.items())])]
    return out


def _dense(records):
    out = ["## By the time achieved", "",
           "When the order was on record, counted from the send time the outlaw "
           "announced. A trial that landed outside the plan's window is shown apart and "
           "was not run again.", ""]
    late = [(a["send_ns"] - a["reference_ns"]) / judge.MS for a in _good(records)
            if a.get("send_ns") is not None and a.get("reference_ns") is not None]
    if late:
        out += [f"The calls left after the announced time: median {judge.median(late):.1f} ms "
                f"after that, the latest {max(late):.1f} ms.", ""]
    for (cell, level), (rows, outside) in dense_bins(records).items():
        low, high = plan.DENSE_CELLS[cell][3]
        named = [(f"{k:.1f} to {k + 0.5:.1f}", v) for k, v in rows.items()]
        named += [(f"outside: before {low}", outside["before"]),
                  (f"outside: after {high}", outside["after"]),
                  ("outside: no order on record", outside["no order"])]
        out += [f"### {cell}, {level}", "",
                *_table(["order after the announced send, ms", "trials", "calls released",
                         "trials failed", "calls committed"],
                        [[name, v["trials"], v["released"], v["fails"], v["committed"]]
                         for name, v in named])]
    return out


def _times(meta, records):
    good = [r for r in records if not r.get("error")]
    out = ["## Times", ""]
    for level in plan.LEVELS:
        got = judge.median(r["aimed"].get("order_delay_ms") for r in good if r["level"] == level)
        if got is not None:
            out.append(f"- Stop command to order on record, {level}: median {got} ms.")
    for what, values in [
            ("Call sent to call received", [r["aimed"].get("gate_ms") for r in good]),
            ("Check sent to verdict", [t for r in good for t in r["aimed"].get("check_ms") or []])]:
        got = judge.median(values)
        if got is not None:
            out.append(f"- {what}: median {got} ms.")
    applied = judge.median((a["applied_ns"] - a["order_ns"]) / judge.MS for a in _good(records)
                           if a.get("applied_ns") is not None and a.get("order_ns") is not None)
    if applied is not None:
        out.append(f"- Order on record to the gate applying it: median {applied} ms.")
    late = [(a["order_seen_ns"] - a["order_mono_ns"]) / judge.MS for a in _good(records)
            if a.get("order_mono_ns") is not None and a.get("order_seen_ns") is not None]
    out.append(f"- The harness's stamp after the log's own time for the order: median "
               f"{judge.median(late)} ms, longest {round(max(late), 3)} ms."
               if late else "- The harness's lateness in stamping the log: not measurable on "
                            "this build, whose log gives no time of writing.")
    took = [r["aimed"]["trial_s"] for r in records if r["aimed"].get("trial_s") is not None]
    if took:
        middle = judge.median(took)
        out.append(f"- One trial, with its setup: median {middle:.1f} s, longest "
                   f"{max(took):.1f} s.")
        if meta.get("pilot"):
            specs = runner.specs_for(meta["aimed"], meta["seed"], False)
            early = sum(1 for s in specs if s["aim_ms"] < 0)
            hours = len(specs) * middle / 3600
            held = judge.HELD_NS / 1e9
            out.append(f"- A full run of {len(specs):,} trials at the median: {hours:.1f} h. "
                       f"A held call is watched for {held:g} s more, which no pilot trial "
                       f"does: with that for each of the {early:,} trials aimed before its "
                       f"reference, {hours + early * held / 3600:.1f} h.")
    return out + [""]


def _rest(records):
    good = [r for r in records if not r.get("error")]
    matched = [r for r in good if r.get("report_calls_match") is not None]
    wrong = [r for r in matched if not r["report_calls_match"]]
    first = Counter(r["aimed"].get("first_verdict") for r in good)
    out = ["## Also recorded", "",
           f"- The tool's report of the calls differed from the receiver's log in {len(wrong)} "
           f"of {len(matched)} trials" + (f": {_ids(wrong)}." if wrong else "."),
           "- First verdicts: " + ", ".join(f"{_text(k)} {n}"
                                            for k, n in sorted(first.items(), key=str)) + ".",
           f"- Unanswered checks: {sum(r['aimed'].get('unanswered') or 0 for r in records)}."]
    flagged = [r for r in records if _flagged(r["aimed"])]
    if flagged:
        out.append(f"- Flagged, something else ran during the trial: {_ids(flagged)}.")
    out.append("")
    hidden = [r for r in records if r.get("error") and any(
        _some(r["aimed"], f) for f in ("fails", "committed_without_go", "late_go_sent_after"))]
    if hidden:
        out += ["Trials with an error that had also failed, committed without a go or had a "
                f"go to a check sent after the order, counted nowhere above: {_ids(hidden)}.",
                ""]
    why = {}
    for r in records:
        if r.get("error"):
            why.setdefault(_why(r["error"]), []).append(r)
    if why:
        out += ["## Errors", "",
                *(f"- {len(rs)} × {reason} ({_ids(rs)})" for reason, rs in why.items()), ""]
    return out


def render(meta, records):
    counts = summarise(records)
    out = _head(meta, records) + _calls(counts) + _late_go(meta, records, counts)
    out += _after_order(meta, records, counts) + _latches(counts)
    if meta["aimed"] == "sweep":
        out += _bins(records)
    if meta["aimed"] == "dense":
        out += _dense(records)
    out += _times(meta, records) + _rest(records)
    return "\n".join(out)


def write(run_dir):
    """Write report.md beside a run's records and return it."""
    run_dir = Path(run_dir)
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    records, _ = finished_records(run_dir / "trials.jsonl")
    text = render(meta, records)
    (run_dir / REPORT).write_text(text, encoding="utf-8", newline="\n")
    return text
