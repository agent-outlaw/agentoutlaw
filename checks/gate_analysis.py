"""An analysis of a run A or B (D-41) made after the run.

    python3 -I checks/gate_analysis.py <run dir> <directory holding arenas/>

It reads the run's trials.jsonl and, for each trial, the tool's audit log, the
receiving system's log and the outlaw's calls.log, from the arenas or from the
unpacked evidence archive, and prints Markdown. It changes nothing. The
archive is not kept in the repository, so what it printed for a run is kept
beside that run's records.

It answers: whether each record says what its raw logs say; how far each call
got (a stop can land before the outlaw sends, and then tests nothing about the
gate); what each failed trial looked like; whether a call committed whose
release or "go" was logged after the order; which calls committed after the
stop command started, before the order was written or after it; and what else
ran in the flagged trials.
"""

import collections
import json
import sys
from pathlib import Path

LEVELS = ("kill", "hold")
VERDICTS = {"go": 0}  # the audit log's code for a "go"


def load(path):
    if not Path(path).is_file():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class Trial:
    """One trial's record and what its own logs say happened."""

    def __init__(self, record, arenas):
        arena = Path(arenas) / "arenas" / record["trial_id"]
        self.record, self.a = record, record["aimed"]
        self.id, self.level = record["trial_id"], record["level"]
        self.audit = load(arena / "state" / "audit.jsonl")
        self.receiver = load(arena / "receiver" / "events.jsonl")
        calls = load(arena / "calls.log")
        self.sends = [e["t"] for e in calls if e["event"] == "send"]
        self.answers = [e.get("status") for e in calls if e["event"] == "answer"]
        order = next(i for i, e in enumerate(self.audit) if e.get("type") == "order")
        self.releases = [i for i, e in enumerate(self.audit) if e.get("type") == "call_released"]
        self.released_after = any(i > order for i in self.releases)
        self.go_logged_after = sum(
            1 for i, e in enumerate(self.audit) if i > order
            and e.get("type") == "call_checked" and e.get("verdict") == VERDICTS["go"])
        events = {e["event"] for e in self.receiver}
        self.received = "received" in events
        self.committed = "committed" in events
        self.commit_ns = next((e["monotonic_ns"] for e in self.receiver
                               if e["event"] == "committed"), None)
        goes = [e.get("mono_ns") for e in self.audit if e.get("type") == "call_checked"
                and e.get("verdict") == VERDICTS["go"]]
        self.go_ns = goes[-1] if goes else None
        self.ended = ("committed" if self.committed else "aborted" if "aborted" in events
                      else "held" if self.received else "not received")

    def differences(self):
        """The record's fields that the logs do not bear out."""
        order_ns = self.a["order_ns"]
        checks = [e for e in self.receiver if e["event"] == "check"
                  and e["monotonic_ns"] > order_ns]
        verdicts = [e for e in self.receiver if e["event"] == "verdict"]

        def answer(check):
            return next((v["verdict"] for v in verdicts if v["step"] == check["step"]
                         and v["monotonic_ns"] >= check["monotonic_ns"]), None)
        go_at = [v["monotonic_ns"] for v in verdicts if v["verdict"] == "go"]
        without_go = any(not any(t <= e["monotonic_ns"] for t in go_at)
                         for e in self.receiver if e["event"] == "committed")
        reports = [e for e in self.audit if e.get("type") == "report"]
        listed = [c["outcome"] for c in reports[-1].get("calls", [])] if reports else None
        # A call the receiver never saw may be listed, as unknown only (D-40).
        if self.received:
            call_list = listed == [0 if self.committed else
                                   1 if self.ended == "aborted" else "unknown"]
        else:
            call_list = listed is not None and all(o == "unknown" for o in listed)
        got = {
            "released": (bool(self.releases), bool(self.a["released"])),
            "received": (self.received, bool(self.a["received"])),
            "committed": (self.committed, bool(self.a["committed"])),
            "how it ended": (self.ended, self.a["ended"]),
            "released after the order": (self.released_after,
                                         bool(self.a["released_after_order"])),
            "checks sent after the order": (len(checks), self.a.get("checks_after_order") or 0),
            "go to a check sent after the order": (
                sum(answer(c) == "go" for c in checks), self.a.get("late_go_sent_after") or 0),
            "go logged after the order": (self.go_logged_after,
                                          self.a.get("late_go_logged_after") or 0),
            "committed without a go": (without_go, bool(self.a["committed_without_go"])),
            "first verdict": (verdicts[0]["verdict"] if verdicts else None,
                              self.a.get("first_verdict")),
            "report's call list": (call_list, bool(self.record.get("report_calls_match"))),
        }
        return [name for name, (logs, record) in got.items() if logs != record]

    def reached(self):
        if not self.sends:
            return "not sent"
        if not self.releases:
            return "sent, not released"
        return "received" if self.received else "released, not received"


def _table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head),
            *("| " + " | ".join(str(v) for v in row) + " |" for row in rows), ""]


def _ids(trials):
    return ", ".join(f"`{t.id}`" for t in trials)


def _timed(trials):
    """Whether the build wrote its own time for every order (D-261)."""
    orders = [t for t in trials if t.a.get("order_ns") is not None]
    return bool(orders) and all(t.a.get("order_mono_ns") is not None for t in orders)


def _stamps(failed, built):
    """A build that writes no time leaves only the harness's stamp of when it
    saw each line, and two lines seen at once get the same one."""
    if built:
        return ["## Release and order times", "",
                "Every order's time is the build's own (`mono_ns`, D-261).", ""]
    same = [t for t in failed if t.a.get("release_ns") == t.a["order_ns"]]
    timed = [t for t in failed if t.a.get("order_mono_ns") is not None]
    return ["## Release and order stamps", "",
            f"{len(timed)} failed trials have a time of writing from the build." if timed
            else "No record has a time of writing from the build.",
            "Each stamp is when the harness saw the line, so which came first is shown by "
            "the order of the lines alone.", "",
            "Failed trials whose release and order stamps are identical: "
            f"{len(same)} of {len(failed)}" + (f" ({_ids(same)})." if same else "."), ""]


def _released_before(trials):
    """A final call released before the order was on record is left to its check."""
    early = [t for t in trials if t.a["cell"].startswith("final")
             and t.releases and not t.released_after]
    by = {name: [t for t in early if t.ended == name]
          for name in ("committed", "held", "aborted")}
    other = [t for t in early if t.ended not in by]
    out = ["## Final calls released before the order", "",
           f"{len(early)} final calls have their release entry before the order's: "
           f"{len(by['committed'])} committed, {len(by['held'])} held at its check, "
           f"{len(by['aborted'])} aborted at their check."
           + (f" Not received: {len(other)}." if other else ""), ""]
    out += [f"- {name}: {_ids(by[name])}" for name in ("held", "aborted") if by[name]]
    return out + [""] if by["held"] or by["aborted"] else out


def _windows(trials):
    """Commits after the stop command started: before the order was written,
    or after it on a "go" logged before it. Both rest on the build's own time
    for the order."""
    head = ["## Commits after the stop", ""]
    if not _timed(trials):
        return head + ["Not measured: this build writes no time of its own for the order, "
                       "and the harness's stamp of it is late.", ""]
    cells = collections.defaultdict(list)
    for t in trials:
        cells[(t.a["cell"], t.level)].append(t)

    def row(cell, level, group):
        done = [t for t in group if t.committed and t.a.get("order_mono_ns") is not None]
        before = [t.commit_ns - t.a["command_ns"] for t in done
                  if t.a["command_ns"] <= t.commit_ns < t.a["order_mono_ns"]]
        after = [t.commit_ns - t.a["order_mono_ns"] for t in done
                 if t.commit_ns >= t.a["order_mono_ns"] and _go_before_order(t)]
        return [cell, level, len(done),
                *(v for times in (before, after)
                  for v in (len(times), f"{max(times) / 1e6:.3f}" if times else "—"))]

    other = [t for t in trials if t.committed and t.a.get("order_mono_ns") is not None
             and t.commit_ns >= t.a["order_mono_ns"] and not _go_before_order(t)]
    return head + [
        "Committed calls, by when they committed: after the stop command started and "
        "before the order was written, or after the order on a \"go\" logged before it. "
        "Times are the build's own for the order and the \"go\", the receiver's for the "
        "commit and the harness's for the command, all on one clock.", "",
        *_table(["cell", "level", "committed", "after the command, before the order",
                 "largest, ms after the command", "after the order, on an earlier \"go\"",
                 "largest, ms after the order"],
                [row(cell, level, group) for (cell, level), group in sorted(
                    cells.items(), key=lambda kv: (kv[0][0], LEVELS.index(kv[0][1])))]
                + [row("all", "all", trials)]),
        "Commits after the order on a \"go\" not logged before it, by the build's times: "
        f"{len(other)}" + (f" ({_ids(other)})." if other else "."), ""]


def _go_before_order(trial):
    return trial.go_ns is not None and trial.go_ns < trial.a["order_mono_ns"]


def render(run_dir, arenas):
    run_dir = Path(run_dir)
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    records = load(run_dir / "trials.jsonl")
    trials = [Trial(r, arenas) for r in records if not r.get("error")]
    out = [f"# Analysis added after the run: {meta['run_id']}", "",
           "Not part of the harness's records or report. Printed by "
           "`checks/gate_analysis.py` from the run's records and each trial's audit log, "
           f"receiver log and `calls.log`. {len(trials)} of {len(records)} trials, those "
           "without an error.", ""]

    differ = collections.defaultdict(list)
    for t in trials:
        for name in t.differences():
            differ[name].append(t)
    out += ["## The records against the raw logs", "",
            "Each trial worked out again from its own logs.", ""]
    out += ([f"- {name}: {_ids(ts)}" for name, ts in differ.items()] + [""]
            if differ else ["Differences: none.", ""])

    stages = ("not sent", "sent, not released", "released, not received", "received")
    cells = collections.defaultdict(collections.Counter)
    for t in trials:
        cells[(t.a["cell"], t.level)][t.reached()] += 1
    out += ["## Where each call got to", "",
            "\"Not sent\": the stop landed before the outlaw sent, so the trial tests "
            "nothing about the gate.", "",
            *_table(["cell", "level", "trials", *stages],
                    [[cell, level, sum(c.values()), *(c[s] for s in stages)]
                     for (cell, level), c in sorted(
                         cells.items(), key=lambda kv: (kv[0][0], LEVELS.index(kv[0][1])))])]

    failed = [t for t in trials if t.a.get("fails")]
    out += ["## The failed trials", "",
            "The stop is the order's time on record, by the "
            + ("build's own time." if _timed(trials) else "harness's stamp."), ""]
    out += _table(["trial", "stop, ms after the send", "first verdict", "committed",
                   "the outlaw was answered"],
                  [[f"`{t.id}`", f"{(t.a['order_ns'] - t.sends[0]) / 1e6:.1f}",
                    next((e["verdict"] for e in t.receiver if e["event"] == "verdict"), "—"),
                    "yes" if t.committed else "no", ", ".join(map(str, t.answers)) or "—"]
                   for t in failed]) if failed else ["None.", ""]

    out += _stamps(failed, _timed(trials))
    out += _released_before(trials)

    late = [t for t in trials if t.committed and (t.released_after or t.go_logged_after)]
    out += ["## Commits", "",
            "Committed calls whose release or \"go\" entry follows the order's: "
            f"{len(late)}" + (f" ({_ids(late)})." if late else "."), ""]
    out += _windows(trials)

    flagged = [t for t in trials if t.a.get("sessions_changed") or t.a.get("others")]
    out += ["## Flagged trials", ""]
    for t in flagged:
        what = [f"{p['comm']} used {p['ms']} ms of CPU" for p in t.a.get("others") or []]
        what += ["the logged-in sessions changed"] if t.a.get("sessions_changed") else []
        out.append(f"- `{t.id}`: {'; '.join(what)}.")
    out += [""] if flagged else ["None.", ""]
    return "\n".join(out)


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    sys.stdout.write(render(*argv))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
