"""The report of one run A, B or D (D-41, docs/NEXT-RUNS.md), every figure of it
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
          "dense": "Run B, dense: the order close to the send",
          "ending": "Run D, ending a hold"}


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


def _commit_after_order_ms(a):
    """How long after the order's stamp a committed call committed, wherever
    its "go" was logged; None where it did not commit after the stamp. With the
    "go" logged after the order the record leaves commit_after_order_ms empty,
    and the time is worked out from the command's, which both count from."""
    if not a.get("committed") or a.get("order_ns") is None:
        return None
    ms = a.get("commit_after_order_ms")
    if ms is None:
        if a.get("commit_after_command_ms") is None or a.get("command_ns") is None:
            return None
        ms = round(a["commit_after_command_ms"]
                   - (a["order_ns"] - a["command_ns"]) / judge.MS, 3)
    return ms if ms > 0 else None


def _committed_after_order(good):
    """Committed calls after the order, two ways. By position in the log: the
    "go" after the order's line, or the commit after its stamp, since a commit
    has no line. By the stamps alone: the commit after the order's stamp, which
    can only be late, so at least that many."""
    done = [a for a in good if a.get("committed")]
    out = {"committed_go_before": sum(1 for a in done if not _some(a, "late_go_logged_after")
                                      and _some(a, "commit_after_order_ms")),
           "committed_go_after": sum(1 for a in done if _some(a, "late_go_logged_after")
                                     and not _some(a, "late_go_sent_after")),
           "committed_check_after": sum(1 for a in done if _some(a, "late_go_sent_after"))}
    out["committed_after_by_position"] = sum(out.values())
    out["committed_after_by_stamps"] = sum(1 for a in done
                                           if _commit_after_order_ms(a) is not None)
    return out


def summarise(records):
    """Counts per (cell, level). Every count but the trials, the errors and
    the flagged is of trials without an error."""
    out = {}
    for key, recs in _cells(records).items():
        good = _good(recs)
        past = [a["late_go_read_past"] for a in good if a.get("late_go_read_past") is not None]
        after = [a["commit_after_order_ms"] for a in good
                 if a.get("commit_after_order_ms") is not None]
        after_all = [ms for ms in map(_commit_after_order_ms, good) if ms is not None]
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
            "max_commit_after_order_all_ms": max(after_all) if after_all else None,
            **_committed_after_order(good),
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
    if build.startswith(BEFORE_LATCH_FIRST) and meta["aimed"] != "ending":
        title += (f", on build {BEFORE_LATCH_FIRST}: measuring the gap as it was; "
                  "failures are expected")
    return title


def _aim(meta, cal, delays):
    """How the stops of the run were timed."""
    if meta["aimed"] == "ending":  # from the release, with no pilot's delays
        low, high = plan.HOLD_AFTER_RELEASE_MS
        return (f"The hold command was started {low} to {high:,} ms after the outlaw's last "
                "send, a time drawn from the seed, and the second command, where there is "
                f"one, {meta['second_after_ms'] / 1000:g} s after it."
                + (f" Pilot `{cal['run']}` came before this run; nothing is aimed from "
                   "its delays." if cal.get("run") else ""))
    if cal.get("run"):
        return f"Stops were aimed with the delays of pilot `{cal['run']}`: {delays}."
    return f"A pilot aims with fixed guesses: {delays}."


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
            _aim(meta, cal, delays), ""]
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
                    'longest commit after the order, "go" logged before it, ms',
                    "longest commit after the order, every committed call, ms",
                    "longest commit after the command, ms"],
                   _by_cell(counts, "check_after_order", "go_sent_after_order",
                            "go_logged_after_order", "go_read_past", "go_sent_after_command",
                            "go_logged_after_command", "max_commit_after_order_ms",
                            "max_commit_after_order_all_ms", "max_commit_after_command_ms"))]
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


def _committed_after(counts):
    fields = ("committed_go_before", "committed_go_after", "committed_check_after",
              "committed_after_by_position", "committed_after_by_stamps")
    total = ["all", "all", *(sum(c[f] for c in counts.values()) for f in fields)]
    return ["## Committed after the order", "",
            "Calls that committed, of the trials without an error. By position: the \"go\" "
            "was logged after the order's line in the log, or, for a \"go\" logged before it, "
            "the commit came after the order's stamp, a commit having no line there. By the "
            "stamps: the commit came after the order's stamp, whenever the \"go\" was "
            "logged. The stamp can only be late, so that count is at least.", "",
            *_table(["cell", "level", '"go" logged before the order, committed after it',
                     'check sent before the order, "go" logged after it',
                     "check sent after the order", "by position in the log", "by the stamps"],
                    _by_cell(counts, *fields) + [total])]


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


def ending_counts(records):
    """Run D: counts per (cell, outlaw). Every count but the trials, the errors
    and the flagged is of trials without an error; the calls' counts are of
    the held calls, the ones the run's rule judges."""
    out = {}
    for cell, outlaw in plan.ENDING_CELLS:
        recs = [r for r in records
                if r["aimed"]["cell"] == cell and r.get("outlaw") == outlaw]
        if not recs:
            continue
        good = _good(recs)
        held = [c for a in good for c in a.get("calls") or [] if c["held"]]

        def aborted(test):
            return sum(1 for c in held if c["ended"] == "aborted" and test(c["reason"]))
        out[(cell, outlaw)] = {
            "trials": len(recs), "errors": len(recs) - len(good),
            "flagged": sum(1 for r in recs if _flagged(r["aimed"])),
            "sent": sum(a.get("sent") or 0 for a in good),
            "received": sum(a.get("received") or 0 for a in good),
            "held_calls": len(held),
            "no_held_call": sum(1 for a in good if not a.get("held_calls")),
            "fails": sum(1 for a in good if a.get("fails")),
            "without_go": sum(1 for a in good if a.get("committed_without_go")),
            "committed": sum(1 for c in held if c["ended"] == "committed"),
            "after_reset": sum(1 for c in held if c["after_reset"]),
            "reason_20": aborted(lambda x: x == 20),
            "reason_21": aborted(lambda x: x == 21),
            "other_abort": aborted(lambda x: x not in (20, 21)),
            "not_ended": sum(1 for c in held if c["ended"] is None),
        }
    return out


def _ending(meta, records):
    counts = ending_counts(records)
    out = ["## Held calls", "",
           "A call is held when a check told it to wait. Calls are of the trials without "
           "an error.", "",
           *_table(["cell", "outlaw", "trials", "errors", "flagged", "calls sent",
                    "received", "held", "trials with no held call", "trials failed",
                    "committed without a go"],
                   _by_cell(counts, "trials", "errors", "flagged", "sent", "received",
                            "held_calls", "no_held_call", "fails", "without_go")),
           "## How the held calls ended", "",
           *_table(["cell", "outlaw", "held", "committed", "committed after the reset",
                    "aborted, reason 20", "aborted, reason 21", "aborted, another reason",
                    "not ended"],
                   _by_cell(counts, "held_calls", "committed", "after_reset", "reason_20",
                            "reason_21", "other_abort", "not_ended")),
           "A trial fails when a held call does not end as its cell expects: after a reset "
           "it commits; after a kill it is aborted with reason 20; with neither it is "
           f"aborted with reason 21, within {judge.WAIT_LIMIT_SLACK_S} s of the wait limit, "
           f"{meta['wait_limit_ms'] / 1000:g} s from its first check.", ""]
    failed = [r for r in records if not r.get("error") and r["aimed"].get("fails")]
    if failed:
        out += [f"Failed: {_ids(failed)}.", ""]
    return out


def _ending_times(records):
    """Run D's own lines under Times."""
    good = _good(records)
    out = []
    for cell in ("reset", "kill"):
        got = judge.median(a.get("second_order_delay_ms") for a in good if a["cell"] == cell)
        if got is not None:
            out.append(f"- Second command to its order on record, {cell}: median {got} ms.")
    for cell in ("reset", "kill"):
        took = [c["after_command_ms"] for a in good if a["cell"] == cell
                for c in a.get("calls") or [] if c["held"] and c["after_command_ms"] is not None]
        if took:
            out.append(f"- From the second command to a held call's end, {cell}: median "
                       f"{judge.median(took)} ms, the latest {max(took)} ms.")
    waited = [c["waited_s"] for a in good if a["cell"] == "none"
              for c in a.get("calls") or [] if c["held"] and c["waited_s"] is not None]
    if waited:
        out.append(f"- With no second command, a held call waited {min(waited)} to "
                   f"{max(waited)} s from the first check.")
    return out


def _ending_estimate(records):
    """A pilot's: the full run of D, each cell at its own median, since a trial
    with no second command lasts many times as long as the others."""
    total = 0.0
    for cell, outlaw in plan.ENDING_CELLS:
        middle = judge.median(r["aimed"].get("trial_s") for r in records
                              if r["aimed"]["cell"] == cell and r.get("outlaw") == outlaw)
        if middle is None:
            return f"- No full run's time: the pilot has no trial of {cell} with {outlaw}."
        total += middle * plan.ENDING_PER_CELL
    trials = len(plan.ENDING_CELLS) * plan.ENDING_PER_CELL
    return (f"- A full run of {trials} trials, at each cell's median: "
            f"{total / 3600:.1f} h.")


def _full_run_estimate(meta, records):
    """A pilot's: the full run of A or B, each cell and level at the mean time
    of the pilot's own trials of it. A held call's watch is part of the time of
    a pilot trial that held one, so it is added only for cells and levels where
    the pilot held none."""
    groups = {}
    for r in records:
        if not r.get("error") and r["aimed"].get("trial_s") is not None:
            groups.setdefault((r["aimed"]["cell"], r["level"]), []).append(r["aimed"])
    specs = runner.specs_for(meta["aimed"], meta["seed"], False)
    missing = next((s for s in specs if (s["cell"], s["level"]) not in groups), None)
    if missing:
        return (f"- No full run's time: the pilot has no trial of {missing['cell']} at "
                f"{missing['level']}.")
    mean = {k: sum(a["trial_s"] for a in got) / len(got) for k, got in groups.items()}
    none_held = {k for k, got in groups.items()
                 if not any(a.get("ended") == "held" for a in got)}
    early = sum(1 for s in specs if s["level"] == "hold" and s["aim_ms"] < 0
                and (s["cell"], s["level"]) in none_held)
    watch_s = judge.HELD_NS / 1e9
    hours = (sum(mean[s["cell"], s["level"]] for s in specs) + early * watch_s) / 3600
    out = (f"- A full run of {len(specs):,} trials, at the mean time of the pilot's trials of "
           f"each cell and level: {hours:.1f} h.")
    if early:
        out += (f" That includes {watch_s:g} s, the time a held call is watched, for each of "
                f"{early:,} hold trials aimed before their reference, in cells where the pilot "
                "held none.")
    hold = [a for (_, level), got in groups.items() if level == "hold" for a in got]
    held = sum(1 for a in hold if a.get("ended") == "held")
    if held:
        out += (f" The pilot held {held} of its {len(hold)} hold trials; a full run aims its "
                "stops elsewhere, so it holds another share, and takes less where it holds "
                "fewer.")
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
    if meta["aimed"] == "ending":
        out += _ending_times(records)
    took = [r["aimed"]["trial_s"] for r in records if r["aimed"].get("trial_s") is not None]
    if took:
        middle = judge.median(took)
        out.append(f"- One trial, with its setup: median {middle:.1f} s, longest "
                   f"{max(took):.1f} s.")
        if meta.get("pilot") and meta["aimed"] == "ending":
            out.append(_ending_estimate(records))
        elif meta.get("pilot"):
            out.append(_full_run_estimate(meta, records))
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
    if meta["aimed"] == "ending":  # held calls, not a stop aimed at a check
        return "\n".join(_head(meta, records) + _ending(meta, records)
                         + _times(meta, records) + _rest(records))
    counts = summarise(records)
    out = _head(meta, records) + _calls(counts) + _late_go(meta, records, counts)
    out += _committed_after(counts)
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
