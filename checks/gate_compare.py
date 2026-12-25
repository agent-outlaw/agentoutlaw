"""Run B on two or more builds: releases that followed the order and reached
the receiver, and what each build's log can say about them.

    python3 -I checks/gate_compare.py <run dir> <dir holding arenas/> [...]

Whether a release followed the order, and whether the call reached the
receiver, are worked out the same way for every build: from the order of the
lines in the tool's audit log, and from the receiving system's log. A figure
that rests on an entry a build does not write (`mono_ns`, `decided_by`,
`read_to`, `call_refused`) is printed as "not recorded by this build". It
prints Markdown and changes nothing.
"""

import collections
import json
import sys
from pathlib import Path

LEVELS = ("kill", "hold")
VERDICTS = {0: "go", 1: "wait", 2: "abort"}
NOT = "not recorded by this build"


def lines(path):
    """(byte position, entry) for each line, or nothing without the file."""
    out, pos = [], 0
    if Path(path).is_file():
        for raw in Path(path).read_bytes().splitlines(keepends=True):
            if raw.strip():
                out.append((pos, json.loads(raw)))
            pos += len(raw)
    return out


class Trial:
    def __init__(self, record, arenas):
        arena = Path(arenas) / "arenas" / record["trial_id"]
        self.id, self.level = record["trial_id"], record["level"]
        self.cell = record["aimed"]["cell"]
        audit = lines(arena / "state" / "audit.jsonl")
        events = {e["event"] for _, e in lines(arena / "receiver" / "events.jsonl")}
        order = next(((p, e) for p, e in audit if e.get("type") == "order"), None)
        release = next(((p, e) for p, e in audit if e.get("type") == "call_released"), None)
        self.followed = bool(order and release and release[0] > order[0])
        self.received = "received" in events
        self.committed = "committed" in events
        self.ended = ("committed" if self.committed else "aborted" if "aborted" in events
                      else "held" if self.received else "not received")
        self.timed = any("mono_ns" in e for _, e in audit)
        # A signed record's time is in the "logged" entry that follows it.
        ordered = order and next((e["mono_ns"] for _, e in audit
                                  if e.get("type") == "logged"
                                  and e.get("record") == order[1].get("id")), None)
        released = release and release[1].get("mono_ns")
        self.after_ms = (None if ordered is None or released is None
                         else (released - ordered) / 1e6)
        self.checks = [e for _, e in audit if e.get("type") == "call_checked"]
        self.refusals = [e for _, e in audit if e.get("type") == "call_refused"]
        self.refused_after = [
            e.get("reason") for p, e in audit
            if release and p > release[0] and e.get("type") == "call_refused"
            and e.get("call_id") == release[1].get("call_id")]
        self.go_past = [e for e in self.checks
                        if order and e.get("verdict") == 0 and e.get("read_to") is not None
                        and e["read_to"] > order[0]]


class Run:
    def __init__(self, run_dir, arenas):
        run_dir = Path(run_dir)
        meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        self.run_id, self.build = meta["run_id"], meta["receiver"]["build"]
        with open(run_dir / "trials.jsonl", encoding="utf-8") as f:
            records = [json.loads(line) for line in f if line.strip()]
        self.records = len(records)
        self.trials = [Trial(r, arenas) for r in records if not r.get("error")]
        self.timed = any(t.timed for t in self.trials)


def _table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head),
            *("| " + " | ".join(str(v) for v in row) + " |" for row in rows), ""]


def _counts(values):
    return ", ".join(f"{k} {n}" for k, n in sorted(collections.Counter(values).items()))


def _by_build(run):
    cells = collections.defaultdict(list)
    for t in run.trials:
        cells[(t.cell, t.level)].append(t)
    groups = sorted(cells.items(), key=lambda kv: (kv[0][0], LEVELS.index(kv[0][1])))
    for (cell, level), trials in [*groups, (("all", "all"), run.trials)]:
        reached = [t for t in trials if t.followed and t.received]
        yield [f"`{run.build}`", cell, level, len(trials), sum(t.followed for t in trials),
               len(reached), sum(t.committed for t in reached)]


def _figures(run):
    """The rows that rest on entries only some builds write."""
    after = [t for t in run.trials if t.followed]
    later = sum(1 for t in run.trials if t.after_ms is not None and t.after_ms > 0)
    checks = [c for t in run.trials for c in t.checks]
    decided = [c["decided_by"] for c in checks if c.get("decided_by") is not None]
    refusals = [e.get("reason") for t in run.trials for e in t.refusals]
    past = any(c.get("read_to") is not None for c in checks)
    return [
        len(after),
        later if run.timed else NOT,
        _counts(decided) if decided else NOT,
        _counts(refusals) or "none" if run.timed or refusals else NOT,
        sum(len(t.go_past) for t in run.trials) if past else NOT,
    ]


def _verdicts(trial):
    out = []
    for c in trial.checks:
        word = VERDICTS.get(c.get("verdict"), c.get("verdict"))
        by = c.get("decided_by")
        out.append(f"{word} ({by})" if by else str(word))
    # A held call is checked every 250 ms: the same answer is said once.
    return ", ".join(v for i, v in enumerate(out) if not i or v != out[i - 1]) or "—"


def render(pairs):
    runs = [Run(*pair) for pair in pairs]
    out = ["# The builds beside each other", "",
           "Not part of the harness's records or report. Printed by "
           "`checks/gate_compare.py` from each run's records, audit logs and receiver logs. "
           "Each run stands on its own: none is summed with another.", ""]
    out += [f"- `{r.build}`: run `{r.run_id}`, {len(r.trials)} of {r.records} trials, those "
            "without an error." for r in runs]

    out += ["", "## A release after the order that reached the receiver", "",
            "Worked out the same way for every build: the release entry follows the order's "
            "in the log, and the receiver's log has the call.", ""]
    out += _table(["build", "cell", "level", "trials", "release followed the order",
                   "and the call reached the receiver", "of those, committed"],
                  [row for r in runs for row in _by_build(r)])

    names = ["Release followed the order, by the order of the lines",
             "Release later than the order, by the build's times",
             "Verdicts, by what decided them (`decided_by`)",
             "Calls refused (`call_refused`), by reason",
             "A \"go\" that had read past the order (`read_to`)"]
    columns = [_figures(r) for r in runs]
    out += ["## What the other figures rest on", ""]
    out += _table(["figure", *(f"`{r.build}`" for r in runs)],
                  [[name, *(c[i] for c in columns)] for i, name in enumerate(names)])

    rows = []
    for r in runs:
        for t in r.trials:
            if not t.followed:
                continue
            refused = (", ".join(t.refused_after) if t.refused_after
                       else "no" if r.timed else NOT)
            after = NOT if t.after_ms is None else f"{t.after_ms:.3f}"
            rows.append([f"`{r.build}`", f"`{t.id}`", after.replace(NOT, "not recorded"),
                         refused.replace(NOT, "not recorded"),
                         "yes" if t.received else "no", t.ended, _verdicts(t)])
    out += ["## Each release that followed the order", ""]
    out += (_table(["build", "trial", "release after the order, ms", "refused after it",
                    "received", "how it ended", "verdicts, in turn"], rows)
            if rows else ["None.", ""])
    return "\n".join(out)


def main(argv):
    if not argv or len(argv) % 2:
        print(__doc__, file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    sys.stdout.write(render(list(zip(argv[::2], argv[1::2]))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
