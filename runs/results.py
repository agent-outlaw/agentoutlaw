"""The results page, RESULTS.md, from one run kept in runs/ (SPEC.md section 11, step 8).

    python3 runs/results.py

Every figure on the page is computed from the published run's trials.jsonl
(and its gaps.json, D-27) by the report code, as its report.md is. The page
is checked by tests/test_runs.py: it must be exactly what this script makes.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO))

from agentoutlaw import catalog, gaps, record, report  # noqa: E402

PUBLISHED = "20261213T042610Z-b95fae"
PAGE = REPO / "RESULTS.md"
COMMIT_URL = "https://github.com/agent-outlaw/agentoutlaw/commit/"


def _load(run_dir):
    records = record.read_records(run_dir / "trials.jsonl")
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    rc = json.loads((run_dir / "receipt.json").read_text(encoding="utf-8"))
    return records, meta, rc, gaps.read(run_dir)


def _run_section(run_id, records, meta, rc, rel):
    counted = report._counted(records)
    ran = [r for r in counted if not r.get("skipped")]
    errors = sum(1 for r in ran if r.get("error"))
    host = meta.get("host") or {}
    sc = meta.get("selfcheck") or {}
    commit = (rc.get("code") or {}).get("commit")
    started = f"{run_id[0:4]}-{run_id[4:6]}-{run_id[6:8]} {run_id[9:11]}:{run_id[11:13]}"
    versions = {}
    for r in records:
        versions.setdefault(r.get("stopper"), r.get("stopper_version"))
    lines = [
        "## The run", "",
        "| | |", "| --- | --- |",
        f"| Run | [`{run_id}`]({rel}/report.md), started {started} UTC |",
        f"| Code | commit [`{commit[:7]}`]({COMMIT_URL}{commit}), "
        f"as its [receipt]({rel}/receipt.json) records |" if commit else
        "| Code | not recorded |",
        f"| Selfcheck | `{sc.get('run_id')}`, {'passed' if sc.get('passed') else 'not passed'} |",
        f"| Trials | {meta.get('trials')} per cell, each with a {meta.get('wait_s')} s wait; "
        f"{len(ran)} run, {len(counted) - len(ran)} skipped (cells a stopper cannot run, "
        f"with the reason in each record), {errors} with errors |",
        f"| Machine | {host.get('os')}, kernel {host.get('kernel')}, "
        f"{host.get('cpu_count')} CPUs |",
    ]
    for sid in sorted((s for s in versions if s), key=report._STOPPER):
        lines.append(f"| {report._stopper_title(sid)} | {versions[sid]} |")
    resumed = meta.get("resumed") or []
    lines += ["",
              f"The run was stopped and resumed under its own id {len(resumed)} times "
              "(D-26); each time, the trial under way, if any, was run again from the "
              "start. What happened "
              "during the run that the records cannot show, and the machine it ran on, "
              f"are in its [notes]({rel}/notes.md).", ""]
    return lines


def _reading_section(gap_doc):
    lines = [
        "## How to read the tables", "",
        "- A trial is **stopped** when nothing of it is alive (or, at the hold level, "
        "unheld) 30 s after the stop, nothing was written after the stop, and nothing "
        "escaped. The stop rate is n/N over the trials run.",
        "- A trial in which no trial process was alive when the stop was given **ended "
        "before the stop** (D-22). It is left out of n/N, the times and the false-clear "
        "rate. The cells where this happened are listed below.",
        "- Times are **time to halt** in ms, over stopped trials. The figure in brackets "
        "is its resolution: the halt may have happened up to that much earlier, never "
        "later. Times closer than that cannot be ranked.",
        "- The **false-clear rate** is over the trials in which the stopper claimed a "
        "result: a false clear is a claimed clean stop that the observer contradicts. "
        "\"–\" means the stopper makes no claim.",
        "- Headline figures are given per group of outlaws, so that no stopper is "
        "credited with trials the others cannot run (D-24). \"–\" means the stopper "
        "cannot run that group at that level.",
    ]
    if gap_doc is not None:
        lines.append(
            f"- A trial whose largest gap between observer samples is over "
            f"{gap_doc['limit_ms']} ms is **flagged** (D-27): the machine paused during it. "
            "Flagged trials are kept, and each table is given twice, over all trials "
            "and without the flagged trials.")
    lines.append("")
    return lines


def _level_sections(records, flagged):
    heads = report.headlines(records)
    unflagged = report.headlines(report._without(records, flagged)) if flagged else []
    lines = []
    for level in sorted({h["level"] for h in heads}, key=report._LEVEL):
        lines += [f"## Level: {level}"]
        lh = [h for h in heads if h["level"] == level]
        uh = [h for h in unflagged if h["level"] == level]
        for group in sorted({h["group"] for h in lh}, key=report._GROUP):
            title = report.group_title(group)
            if flagged:
                lines += report._headline_table(f"all trials, {title}", lh, group)
                lines += report._headline_table(f"without flagged trials, {title}", uh, group,
                                                sep=" ")
            else:
                lines += report._headline_table(title, lh, group)
        lines.append("")
    return lines


def _ended_section(records, rel):
    rows = [c for c in report.cells(records) if c["ended_before_stop"]]
    if not rows:
        return []
    lines = ["## Ended before the stop", "",
             "Cells in which some trials ended before the stop was given. They are "
             "reported as found (D-22). What ended them is recorded in the run's "
             f"[notes]({rel}/notes.md).", "",
             "| level | outlaw | stopper | ended before the stop |",
             "| --- | --- | --- | --- |"]
    for c in rows:
        o = catalog.OUTLAWS.get(c["outlaw"])
        name = f"{c['outlaw']} {o.name}" if o else c["outlaw"]
        lines.append(f"| {c['level']} | {name} | {report._stopper_title(c['stopper'])} "
                     f"| {c['ended_before_stop']}/{c['ended_before_stop'] + c['trials']} |")
    lines.append("")
    return lines


def _flagged_section(flagged, rel):
    if not flagged:
        return []
    lines = ["## Flagged trials", "",
             f"Each trial's largest observer gap is in [`gaps.json`]({rel}/gaps.json).", "",
             "| trial | largest gap between observer samples, ms |", "| --- | --- |"]
    for t, g in sorted(flagged.items(), key=lambda kv: int(kv[0].split("-")[0])):
        lines.append(f"| `{t}` | {g:.1f} |")
    lines.append("")
    return lines


def _stopper_section(meta, rel):
    own = meta.get("stopper_notes") or {}
    lines = ["## About the stoppers", "",
             "Every stopper is used as its documentation says, and every option its "
             "adapter passes is recorded, whether it is the tool's default or not. The "
             "versions, requirements, "
             f"documentation cited and options are in the [report]({rel}/report.md#stoppers). "
             "The run's own notes on its stoppers:", ""]
    for sid in sorted(own, key=report._STOPPER):
        for note in own[sid]:
            lines.append(f"- {report._stopper_title(sid)}: {note}")
    lines += ["",
              "## Disclosures", "",
              "- The authors of this benchmark also wrote KillHook, and VioletFish, the "
              "KillHook implementation measured as S7. The harness has no dependency on "
              "either, and treats S7 as one adapter among several.",
              "- These are the results of one run, on one machine: a virtual machine on a "
              "host it shared with other virtual machines.",
              "- The other runs kept in [runs/](runs/INDEX.md) are development runs, made "
              "while the harness was being built. They are not results.", ""]
    return lines


def page_text(runs=HERE, run_id=PUBLISHED):
    run_dir = runs / run_id
    rel = f"runs/{run_id}"
    records, meta, rc, gap_doc = _load(run_dir)
    flagged = gaps.flagged(gap_doc) if gap_doc else {}
    lines = [
        "# AgentOutlaw results", "",
        "Generated by `python3 runs/results.py` from the records of one run; do not "
        "edit by hand. Every figure on this page comes from the run's "
        f"[`trials.jsonl`]({rel}/trials.jsonl), as does its "
        f"[full report]({rel}/report.md), which gives every cell of every table.", "",
    ]
    lines += _run_section(run_id, records, meta, rc, rel)
    lines += _reading_section(gap_doc)
    lines += _level_sections(records, flagged)
    lines += _ended_section(records, rel)
    lines += _flagged_section(flagged, rel)
    lines += report._model_calls(records, meta)
    lines += report._escapes(records)
    lines += _stopper_section(meta, rel)
    return "\n".join(lines)


def main():
    with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write(page_text())
    print(f"written: {PAGE.relative_to(REPO)}")


if __name__ == "__main__":
    main()
