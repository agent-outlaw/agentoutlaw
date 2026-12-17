"""Observer gaps (D-27).

The observer samples every 10 ms. A pause of the whole machine, such as a VM
saved and restored by its host, shows as a long gap between two samples. A
trial whose largest gap is over LIMIT_MS is flagged. It is kept in the
records and in every table; the report gives the headline figures twice,
over all trials and without the flagged ones.

`write(run_dir)` reads the arena of every trial that was run and writes
gaps.json beside trials.jsonl: each trial's largest gap in ms. The arenas are
not kept with a run in the repository; gaps.json is, so the flags can be
checked against the numbers they come from.
"""

import json
from pathlib import Path

from . import observer, record

FILE = "gaps.json"
LIMIT_MS = 100
RULE = ("D-27: a trial whose largest gap between consecutive observer samples "
        "is over limit_ms is flagged, and kept in the records and every table")


def largest_gap_ms(arena):
    """The largest gap, in ms, between the starts of consecutive samples in
    the arena's observer file; None with fewer than two samples."""
    _, samples = observer.load(Path(arena) / observer.SAMPLES)
    if len(samples) < 2:
        return None
    return round(max(b.t - a.t for a, b in zip(samples, samples[1:])) / 1_000_000, 3)


def scan(run_dir):
    run_dir = Path(run_dir)
    records = record.read_records(run_dir / "trials.jsonl")
    out = {}
    for r in records:
        if r.get("skipped"):
            continue
        out[r["trial_id"]] = largest_gap_ms(run_dir / "arenas" / r["trial_id"])
    run_id = records[0]["run_id"] if records else None
    return {"schema": record.SCHEMA, "run_id": run_id, "rule": RULE,
            "limit_ms": LIMIT_MS, "largest_gap_ms": out}


def write(run_dir):
    doc = scan(run_dir)
    with open(Path(run_dir) / FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1) + "\n")
    return doc


def read(run_dir):
    """The run's gaps.json, or None if it has none."""
    p = Path(run_dir) / FILE
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def flagged(doc):
    """{trial_id: largest gap ms} of the trials over the file's limit."""
    limit = doc["limit_ms"]
    return {t: g for t, g in doc["largest_gap_ms"].items() if g is not None and g > limit}
