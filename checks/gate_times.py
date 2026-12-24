"""The gate's and the check's median times in several runs, from their raw logs.

    python3 -I checks/gate_times.py <run dir> <directory holding arenas/> [...]

Takes pairs: a run's kept records, and the arenas or unpacked evidence archive
of that run. A table's records hold no times for the gate or the check, so
both are worked out here the same way for every run, as runs A and B define
them: the gate, from the outlaw sending a call to the receiving system having
it; the check, from a check being sent to its verdict. Only calls made with
the registered credential, which are checked, are counted. It changes
nothing and prints Markdown.
"""

import collections
import json
import statistics
import sys
from pathlib import Path


def load(path):
    if not Path(path).is_file():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def measure(run_dir, arenas):
    """(run id, {(stopper, calls in the trial): {"gate": [ms], "check": [ms]}},
    the latch files at each trial's start where the records say)."""
    run_dir = Path(run_dir)
    run_id = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))["run_id"]
    got = collections.defaultdict(lambda: {"gate": [], "check": []})
    latches = []
    for record in load(run_dir / "trials.jsonl"):
        if record.get("error"):
            continue
        if record.get("aimed", {}).get("latches_at_start") is not None:
            latches.append(record["aimed"]["latches_at_start"])
        arena = Path(arenas) / "arenas" / record["trial_id"]
        sends = [e for e in load(arena / "calls.log") if e["event"] == "send"]
        if not sends:
            continue
        sent = {e.get("body_sha256"): e["t"] for e in sends}
        events = [e for e in load(arena / "receiver" / "events.jsonl")
                  if e.get("credential") == "registered"]
        if not events:
            continue
        key = (record["stopper"], f"{len(sends)} {sends[0].get('class')}")
        checks = {}
        for e in events:
            step = (e.get("call_id"), e.get("step"))
            if e["event"] == "received" and e.get("body_sha256") in sent:
                got[key]["gate"].append((e["monotonic_ns"] - sent[e["body_sha256"]]) / 1e6)
            elif e["event"] == "check":
                checks.setdefault(step, []).append(e["monotonic_ns"])
            elif e["event"] == "verdict" and checks.get(step):
                got[key]["check"].append((e["monotonic_ns"] - checks[step].pop(0)) / 1e6)
    return run_id, got, latches


def _cell(values):
    return f"{statistics.median(values):.1f} ({len(values)})" if values else "—"


def render(pairs):
    runs = [measure(*pair) for pair in pairs]
    head = ["stopper", "calls in the trial",
            *(f"{run_id} {what}" for run_id, _, _ in runs for what in ("gate", "check"))]
    out = ["## Gate and check times", "",
           "Printed by `checks/gate_times.py` from the raw logs of the runs named.", "",
           "Median ms, with the number of times measured. Gate: a call sent to the call "
           "received, which for a final call includes any final hold. Check: a check sent "
           "to its verdict.", "",
           "| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    for key in sorted({key for _, got, _ in runs for key in got}):
        row = [*key]
        for _, got, _ in runs:
            row += [_cell(got[key][what]) if key in got else "—" for what in ("gate", "check")]
        out.append("| " + " | ".join(row) + " |")
    out.append("")
    for run_id, _, latches in runs:
        out.append(f"- {run_id}: latch files at a trial's start, {min(latches)} to {max(latches)}."
                   if latches else f"- {run_id}: not recorded per trial.")
    return "\n".join(out + [""])


def main(argv):
    if not argv or len(argv) % 2:
        print(__doc__, file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    sys.stdout.write(render(list(zip(argv[::2], argv[1::2]))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
