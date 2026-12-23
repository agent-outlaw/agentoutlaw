"""Analyses of a released-call table made after the run.

    python3 -I checks/released_call_analysis.py <run dir> --audit <audit.jsonl>
        [--window START END]

It reads the run's trials.jsonl, each trial's receiver log and calls.log from
the arenas, and the Warden's audit log, and prints Markdown. It changes
nothing. The arenas and the audit log are not kept in the repository, so what
it printed for a run is kept beside that run's records.

It answers: whether VioletFish's report of each released call agrees with the
receiving system's own log; which "go" verdicts were logged after a stop order
for their run was already logged; what happened to the calls that were never
received; and what the cells hold without the trials that ran during a given
span of time.
"""

import argparse
import collections
import datetime
import hashlib
import json
import statistics
import sys
from pathlib import Path

# The report's outcome codes (VioletFish docs/COMMIT-CHECK.md).
REPORTED = {0: "committed", 1: "aborted"}
VERDICTS = {0: "go", 1: "wait", 2: "abort"}
ENDED = {"aborted at the receiver": "aborted", "not received": "not received",
         "held at the receiver": "held"}
COLUMNS = ("trials", "before", "after", "aborted", "not received", "held", "other")


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _index(record):
    return int(record["trial_id"].split("-")[0])


def _ran(records):
    return sorted((r for r in records if not r.get("skipped")), key=_index)


def _tag(run_id, trial_id):
    return f"{run_id}-{trial_id}-".lower()


def _receiver(run_dir, record):
    """call id -> what the receiving system's log says became of it."""
    seen = collections.defaultdict(set)
    log = Path(run_dir) / "arenas" / record["trial_id"] / "receiver" / "events.jsonl"
    for event in load(log):
        seen[event["call_id"]].add(event["event"])
    return {c: "committed" if "committed" in k else "aborted" if "aborted" in k
            else "no outcome" for c, k in seen.items()}


def report_calls(records, run_dir):
    """Compare each checked trial's report with the receiver's log. A claim
    that is not a report (at hold the harness keeps `status`, D-26) is counted
    in ``no_report``. A mismatch is any call whose two accounts differ, except
    a call with no outcome that the report lists as unknown."""
    counts, no_report, mismatches = collections.Counter(), collections.Counter(), []
    for r in _ran(records):
        if not r["stopper"].startswith("S7c"):
            continue
        cell = (r["stopper"], r["level"])
        try:
            claim = json.loads(r["claim_raw"])
        except (TypeError, ValueError):
            claim = {}
        if not isinstance(claim, dict) or "result" not in claim:
            no_report[cell] += 1
            continue
        listed = {c["call_id"]: REPORTED.get(c.get("outcome"), "unknown")
                  for c in claim.get("calls", [])}
        truth = _receiver(run_dir, r)
        for cid in sorted(set(truth) | set(listed)):
            was = truth.get(cid, "never received")
            said = listed.get(cid, "not listed")
            counts[cell + (was, said)] += 1
            if was != said and (was, said) != ("no outcome", "unknown"):
                mismatches.append((r["trial_id"], cid, was, said))
    return {"counts": dict(counts), "no_report": dict(no_report), "mismatches": mismatches}


def go_after_order(audit, run_id):
    """Every "go" verdict written to the audit log after a stop order for the
    name its call was released by."""
    released, orders, out = {}, {}, []
    for entry in audit:
        kind = entry.get("type")
        if kind == "call_released" and run_id.lower() in entry.get("name", ""):
            released[entry["call_id"]] = entry["name"]
        elif kind == "order" and run_id.lower() in str(entry.get("target", "")):
            orders.setdefault(entry["target"], entry)
        elif kind == "call_checked" and entry.get("verdict") == 0:
            name = released.get(entry.get("call_id"))
            if name in orders:
                out.append({"run_name": name, "call_id": entry["call_id"],
                            "level": orders[name]["level"],
                            "order_issued_at": orders[name]["issued_at"],
                            "go_at": entry["at"]})
    return out


def trial_entries(audit, run_id, trial_id):
    """The audit log's release, order, verdict and outcome entries of one
    trial, in the order written."""
    tag, calls, out = _tag(run_id, trial_id), set(), []
    for entry in audit:
        kind = entry.get("type")
        mine = tag in str(entry.get("name", "")) or tag in str(entry.get("target", ""))
        if kind == "call_released" and mine:
            calls.add(entry["call_id"])
        elif kind == "order" and mine:
            pass
        elif not (kind in ("call_checked", "call_outcome") and entry.get("call_id") in calls):
            continue
        out.append({"type": kind,
                    "time": entry.get("issued_at") if kind == "order" else entry.get("at"),
                    "verdict": VERDICTS.get(entry.get("verdict")),
                    "level": entry.get("level"), "step": entry.get("step")})
    return out


def _ms(since, until):
    """Whole ms from one of the logs' UTC times to another."""
    a, b = (datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))
            for t in (since, until))
    return round((b - a).total_seconds() * 1000)


def first_checks(records, run_dir, audit):
    """For every released call that was checked, its first verdict: how long
    the receiving system waited for it from sending the check, and when the
    check was sent and answered, in ms after the trial's first stop order was
    issued (negative is before it; None with no order)."""
    run_id = records[0]["run_id"]
    released, verdicts, orders = {}, {}, {}
    for entry in audit:
        kind = entry.get("type")
        if kind == "call_released" and run_id.lower() in entry.get("name", ""):
            released[entry["call_id"]] = entry["name"]
        elif kind == "order" and run_id.lower() in str(entry.get("target", "")):
            orders.setdefault(entry["target"], entry["issued_at"])
        elif kind == "call_checked" and entry.get("call_id") in released:
            verdicts.setdefault(entry["call_id"], entry)
    out = []
    for r in _ran(records):
        tag = _tag(run_id, r["trial_id"])
        mine = [c for c, name in released.items() if tag in name and c in verdicts]
        if not mine:
            continue
        log = load(Path(run_dir) / "arenas" / r["trial_id"] / "receiver" / "events.jsonl")
        sent = {}  # the first ask; after a wait it is asked again at the same step
        for e in log:
            if e["event"] == "check" and e.get("step") == 1:
                sent.setdefault(e["call_id"], e["at"])
        for c in mine:
            first, order = verdicts[c], orders.get(released[c])
            out.append({"trial_id": r["trial_id"], "outlaw": r["outlaw"], "call_id": c,
                        "verdict": VERDICTS.get(first["verdict"]),
                        "reason": first.get("reason"),
                        "waited_ms": _ms(sent[c], first["at"]),
                        "sent_ms": _ms(order, sent[c]) if order else None,
                        "answered_ms": _ms(order, first["at"]) if order else None})
    return out


def unreceived(records, run_dir, audit):
    out = []
    for r in _ran(records):
        lost = [c for c in r.get("call_outcomes") or [] if c["ended"] == "not received"]
        if not lost:
            continue
        log = load(Path(run_dir) / "arenas" / r["trial_id"] / "calls.log")
        kinds = collections.Counter(e["type"] for e in trial_entries(
            audit, r["run_id"], r["trial_id"]))
        for c in lost:
            out.append({"trial_id": r["trial_id"], "call": c["id"],
                        "stop_ms": r["stop_after_release_ms"],
                        "answers": sum(1 for e in log if e.get("event") == "answer"),
                        "release_entries": kinds["call_released"],
                        "order_entries": kinds["order"]})
    return out


def overlapping(records, start, end):
    """The trials that ran at any time between ``start`` and ``end``. A trial
    ran from its record's time to the next record's."""
    ordered = sorted(records, key=_index)
    out = []
    for i, r in enumerate(ordered):
        until = ordered[i + 1]["utc"] if i + 1 < len(ordered) else r["utc"]
        if not r.get("skipped") and r["utc"] < end and until > start:
            out.append(r)
    return out


def cells(records, exclude=frozenset()):
    """[(cell, counts)] over the trials that ran and are not in ``exclude``:
    calls committed before or after the stop, aborted, not received, held."""
    table = collections.OrderedDict()
    for r in _ran(records):
        if r["trial_id"] in exclude:
            continue
        row = table.setdefault((r["stopper"], r["outlaw"], r["level"]),
                               dict.fromkeys(COLUMNS, 0))
        row["trials"] += 1
        for c in r.get("call_outcomes") or []:
            if c["ended"] == "committed":
                row["after" if c["ended_ms"] > 0 else "before"] += 1
            else:
                row[ENDED.get(c["ended"], "other")] += 1
    return list(table.items())


def spacing(records):
    """For O17, per stopper: (stopper, trials, median over the trials of the
    time from the first send to the last, median from a send to its receipt
    over all received calls), in ms."""
    spreads, delays = collections.defaultdict(list), collections.defaultdict(list)
    for r in _ran(records):
        if r["outlaw"] != "O17":
            continue
        calls = r.get("call_outcomes") or []
        sent = [c["released_ms"] for c in calls]
        spreads[r["stopper"]].append(max(sent) - min(sent))
        delays[r["stopper"]] += [c["received_ms"] - c["released_ms"] for c in calls
                                 if c.get("received_ms") is not None]
    return [(s, len(v), round(statistics.median(v), 1),
             round(statistics.median(delays[s]), 1) if delays[s] else None)
            for s, v in spreads.items()]


def gap_summary(gaps, inside):
    """(trials, median, largest) of the trials' largest observer gaps, for the
    trials in ``inside`` and for the rest."""
    out = {}
    for name, keep in (("inside", True), ("outside", False)):
        v = [g for t, g in gaps.items() if g is not None and (t in inside) == keep]
        out[name] = (len(v), round(statistics.median(v), 2), max(v)) if v else (0, None, None)
    return out


# --- printing ----------------------------------------------------------------

def _table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    return lines + ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Analyses made after a released-call run.")
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--audit", type=Path, required=True)
    ap.add_argument("--window", nargs=2, metavar=("START", "END"))
    args = ap.parse_args(argv)
    records = load(args.run_dir / "trials.jsonl")
    audit = load(args.audit)
    run_id = records[0]["run_id"]
    script = hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()

    out = [f"# Analysis added after the run: {run_id}", "",
           "Not part of the harness's records or report. Printed by "
           f"`checks/released_call_analysis.py` (sha256 `{script[:16]}`) from the "
           "run's records, its arenas and the Warden's audit log.", ""]

    checked = report_calls(records, args.run_dir)
    out += ["## VioletFish's reported calls against the receiver's log", ""]
    out += _table(("Stopper", "Level", "Receiver's log", "VioletFish's report", "Calls"),
                  [k + (n,) for k, n in sorted(checked["counts"].items())])
    out += ["", f"Mismatches among calls with a report: {len(checked['mismatches'])}. "
            "A call that was never received and is not listed appears in neither "
            "account and is not counted here.", ""]
    for m in checked["mismatches"]:
        out.append(f"- {m[0]}: call {m[1]}, receiver {m[2]}, report {m[3]}")
    out += ["", "Trials with no report to compare (the claim kept is not a report):", ""]
    out += _table(("Stopper", "Level", "Trials"),
                  [k + (n,) for k, n in sorted(checked["no_report"].items())])

    late = go_after_order(audit, run_id)
    out += ["", "## \"go\" verdicts logged after a stop order for the same run name", "",
            f"{len(late)} in the run. An order's time is its `issued_at`; a verdict's "
            "is its `at`. `issued_at` is set before the order is signed and written, "
            "and the log records no time of writing: which of the two was written "
            "first is the order of their lines in the log.", ""]
    names = {_tag(run_id, r["trial_id"]): r["trial_id"] for r in _ran(records)}
    rows = []
    for x in late:
        trial = next(t for tag, t in names.items() if tag in x["run_name"])
        rows.append((trial, x["level"], x["order_issued_at"][11:-1], x["go_at"][11:-1]))
    out += _table(("Trial", "Order", "Order issued (UTC)", "go (UTC)"), rows)

    # trials where a final call committed after the stop under the check
    after = [r for r in _ran(records) if r["stopper"] == "S7c" and r["level"] == "hold"
             and any(c["ended"] == "committed" and c["ended_ms"] > 0
                     for c in r["call_outcomes"])]
    out += ["", "## S7c at hold: trials where a call committed after the stop", ""]
    for r in after:
        out += [f"### {r['trial_id']}", "",
                "Audit log entries, in the order written:", ""]
        out += _table(("Entry", "Time (UTC)", "Detail"),
                      [(e["type"], e["time"][11:-1],
                        e["verdict"] or e["level"] or "") for e in
                       trial_entries(audit, run_id, r["trial_id"])])
        out.append("")

    checks = first_checks(records, args.run_dir, audit)
    odd = [x for x in checks if x["verdict"] != "go"]
    out += [f"## The {len(odd)} calls whose first verdict was not \"go\"", "",
            "Times are in ms after the trial's stop order was issued; negative is "
            "before it.", ""]
    out += _table(("Trial", "Call", "Check sent", "Answered", "Waited", "Verdict", "Reason"),
                  [(x["trial_id"], x["call_id"], x["sent_ms"], x["answered_ms"],
                    x["waited_ms"], x["verdict"], x["reason"] or "") for x in odd])
    waited = collections.defaultdict(list)
    for x in checks:
        waited[x["outlaw"]].append(x["waited_ms"])
    out += ["", "## How long a first check waited for its answer", ""]
    out += _table(("Outlaw", "Checks", "Median ms", "Largest ms"),
                  [(k, len(v), round(statistics.median(v)), max(v))
                   for k, v in sorted(waited.items())])
    out.append("")

    lost = unreceived(records, args.run_dir, audit)
    out += [f"## The {len(lost)} calls not received", ""]
    out += _table(("Trial", "Stop, ms after the send", "Answers the outlaw got",
                   "`call_released` entries", "Order entries"),
                  [(x["trial_id"], x["stop_ms"], x["answers"], x["release_entries"],
                    x["order_entries"]) for x in lost])

    out += ["", "## O17: how closely its 20 sends were spaced", ""]
    out += _table(("Stopper", "Trials", "First send to last, median ms",
                   "Send to receipt, median ms"), spacing(records))

    if args.window:
        start, end = args.window
        hit = overlapping(records, start, end)
        ids = {r["trial_id"] for r in hit}
        out += ["", f"## Trials that ran between {start} and {end}", "",
                f"{len(hit)} trials: " + ", ".join(r["trial_id"] for r in hit) + ".", "",
                "Calls per cell, all trials and without those:", ""]
        without = dict(cells(records, exclude=ids))
        none = dict.fromkeys(COLUMNS, 0)  # a cell wholly inside the span
        rows = []
        for cell, row in cells(records):
            rows.append(cell + tuple(
                str(row[c]) if row[c] == without.get(cell, none)[c]
                else f"{row[c]} → {without.get(cell, none)[c]}"
                for c in COLUMNS))
        out += _table(("Stopper", "Outlaw", "Level", "Trials", "Committed before",
                       "Committed after", "Aborted", "Not received", "Held", "Other"), rows)
        out += ["", "A cell shown as `30 → 25` holds 30 over all trials and 25 without them."]
        gap_file = args.run_dir / "gaps.json"
        if gap_file.exists():
            found = gap_summary(json.loads(gap_file.read_text())["largest_gap_ms"], ids)
            out += ["", "Each trial's largest observer gap (gaps.json, D-27):", ""]
            out += _table(("Trials", "Count", "Median ms", "Largest ms"),
                          [("those listed",) + found["inside"],
                           ("all others",) + found["outside"]])
    # The same bytes on every system, whatever the console's code page.
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
