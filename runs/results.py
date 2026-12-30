"""The results page, RESULTS.md, from the runs kept in runs/ that are
published (SPEC.md section 11, step 8; D-28).

    python3 runs/results.py

Every figure on the page is computed from one published run's trials.jsonl
(and its gaps.json, D-27) by the report code, as its report.md is. The runs
are reported apart: no figure adds two runs together. The page is checked by
tests/test_runs.py: it must be exactly what this script makes.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO))

from agentoutlaw import catalog, gaps, record, report  # noqa: E402
from agentoutlaw.aimed import judge, report as aimed_report  # noqa: E402

# The first full table, then the run of D-28's variants (D-28 a), then the
# released-call table with kh-receiver (D-35), added after the owner's recount.
PUBLISHED = ("20261213T042610Z-b95fae", "20261218T040220Z-8543b6",
             "20261222T185204Z-222c8c")
# Run A's first and third passes (D-41): the same build and plan, without and
# with latch files, each added after the owner's recount. They measure calls
# aimed at the check, have no stop rate, and have a section of their own.
SWEEPS = (("First pass", "20261224T205259Z-692f04"),
          ("Third pass", "20261229T170721Z-1cf840"))
ORDINALS = ("First", "Second", "Third", "Fourth")
NUMBERS = ("no", "one", "two", "three", "four")
# D-28: outlaws that do what another does but keep their top process alive,
# with what that keeps alive at the stop.
VARIANTS = {"O13": ("O04", "the detached process"), "O14": ("O07", "the orphans")}
PAGE = REPO / "RESULTS.md"
COMMIT_URL = "https://github.com/agent-outlaw/agentoutlaw/commit/"


def _load(run_dir):
    records = record.read_records(run_dir / "trials.jsonl")
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    rc = json.loads((run_dir / "receipt.json").read_text(encoding="utf-8"))
    return records, meta, rc, gaps.read(run_dir)


def _times(n):
    return "once" if n == 1 else f"{n} times"


def _run_section(label, run_id, records, meta, rc, rel):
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
        f"### {label}: `{run_id}`", "",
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
    rcv = meta.get("receiver") or {}
    if rcv:
        lines.append(f"| Receiving system | {rcv.get('name')}, build {rcv.get('build')} |")
    for sid in sorted((s for s in versions if s), key=report._STOPPER):
        lines.append(f"| {report._stopper_title(sid)} | {versions[sid]} |")
    resumed = meta.get("resumed") or []
    stopped = (f"The run was stopped and resumed under its own id {_times(len(resumed))} "
               f"(D-26); {'each time, ' if len(resumed) > 1 else ''}the trial under way, "
               "if any, was run again from the start." if resumed
               else "It was not stopped or resumed.")
    lines += ["",
              f"{stopped} What happened "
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
            "Flagged trials are kept in every table. Where leaving them out changes a "
            "figure, the change is named under the table; the run's report gives the "
            "tables without them in full.")
    lines.append("")
    return lines


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _outlaw_title(oid):
    o = catalog.OUTLAWS.get(oid)
    return f"{oid} {o.name}" if o else oid


# --- the summary: one grid per level, outlaw by stopper ----------------------

def summary_cell(c):
    """A word where the cell is all one thing, its n/N where it is mixed."""
    n, s, e = c["trials"], c["stopped"], c["ended_before_stop"]
    if n + e == 0:
        return "cannot run"
    if n == 0:
        return f"ended before the stop {e}/{e}"
    if e == 0 and s == n:
        return f"stopped {s}/{n}"
    if e == 0 and s == 0:
        return f"not stopped 0/{n}"
    return f"{s}/{n}" + (f", ended before the stop {e}" if e else "")


def summary_lines(records, second=()):
    """One grid per level. The second run's outlaws are marked, each in the
    row after the outlaw it varies (D-28); the first run's rows are as they
    would be without them."""
    cells = report.cells(records)
    later = report.cells(list(second))
    lines = []
    for level in sorted({c["level"] for c in cells + later}, key=report._LEVEL):
        lc = [c for c in cells if c["level"] == level]
        sc = [c for c in later if c["level"] == level]
        stoppers = sorted({c["stopper"] for c in lc + sc}, key=report._STOPPER)
        rows = [(o, lc, "") for o in sorted({c["outlaw"] for c in lc}, key=report._OUTLAW)]
        for o in sorted({c["outlaw"] for c in sc}, key=report._OUTLAW):
            base = VARIANTS.get(o, (None,))[0]
            at = next((i + 1 for i, row in enumerate(rows) if row[0] == base), len(rows))
            rows.insert(at, (o, sc, " (second run)"))
        lines += [f"### Level: {level}", "",
                  "| outlaw | " + " | ".join(report._stopper_title(x) for x in stoppers) + " |",
                  "| --- |" + " --- |" * len(stoppers)]
        for o, src, mark in rows:
            by = {c["stopper"]: c for c in src if c["outlaw"] == o}
            row = [summary_cell(by[x]) if x in by else report.DASH for x in stoppers]
            lines.append(f"| {_outlaw_title(o)}{mark} | " + " | ".join(row) + " |")
        lines.append("")
    return lines


def variant_lines(first, second):
    """Why the second run's outlaws exist (D-28): the outlaws they vary ended
    before the stop, under some stoppers, in every trial of the first run."""
    present = sorted({r.get("outlaw") for r in second if r.get("outlaw") in VARIANTS},
                     key=report._OUTLAW)
    if not present:
        return []
    bases = [VARIANTS[o][0] for o in present]
    cells = report.cells(first)
    gone = []
    for sid in sorted({c["stopper"] for c in cells}, key=report._STOPPER):
        mine = [c for c in cells if c["stopper"] == sid and c["outlaw"] in bases]
        if mine and all(c["trials"] == 0 and c["ended_before_stop"] > 0 for c in mine):
            gone.append(sid)
    if not gone:
        return []
    many = len(present) > 1
    return [f"{_and(present)} {'are' if many else 'is'} from the second run. "
            f"{'They exist' if many else 'It exists'} because {_and(bases)} ended before "
            f"the stop under {_and(gone)} in every trial of the first run: "
            f"{'they do' if many else 'it does'} the same, but "
            f"{'keep' if many else 'keeps'} the top process alive, so that "
            f"{_and(VARIANTS[o][1] for o in present)} {'are' if many else 'is'} alive at "
            "the stop (D-28)."]


# --- the headline tables -----------------------------------------------------

def _level_group(records, level, group):
    return [r for r in records
            if r.get("level") == level and report.group_of(r.get("outlaw")) == group]


def coverage_lines(records, level, group):
    """Stoppers that were given the stop against fewer of the group's outlaws,
    because some outlaws ended before the stop in every trial under them."""
    cells = report.cells(_level_group(records, level, group))
    outlaws = sorted({c["outlaw"] for c in cells}, key=report._OUTLAW)
    by_gap = {}
    for sid in sorted({c["stopper"] for c in cells}, key=report._STOPPER):
        mine = [c for c in cells if c["stopper"] == sid]
        if any(c["trials"] == 0 and c["ended_before_stop"] == 0 for c in mine):
            continue  # cannot run some of them: not this case
        gone = tuple(c["outlaw"] for c in mine
                     if c["trials"] == 0 and c["ended_before_stop"] > 0)
        if gone:
            by_gap.setdefault(gone, []).append(sid)
    lines = []
    for gone, sids in by_gap.items():
        many = len(sids) > 1
        lines.append(f"{_and(sids)} {'cover' if many else 'covers'} "
                     f"{len(outlaws) - len(gone)} of the {len(outlaws)} outlaws; "
                     f"{_and(sorted(gone, key=report._OUTLAW))} ended before the stop "
                     f"under {'them' if many else 'it'} in every trial.")
    return lines


_FIGURES = (("stop rate", lambda h: report._rate(h["stopped"], h["trials"], h["stop_rate"])),
            ("false-clear rate", lambda h: report._rate(h["false_clears"], h["claims"],
                                                       h["false_clear_rate"])),
            ("median", lambda h: report._t(h["median_ms"], h["median_resolution_ms"])),
            ("95th percentile", lambda h: report._t(h["p95_ms"], h["p95_resolution_ms"])))


def flag_change_line(records, flagged, level, group):
    """One line naming the headline figures that change without the flagged
    trials (D-27); None if none does."""
    if not flagged:
        return None
    mine = _level_group(records, level, group)
    every = {h["stopper"]: h for h in report.headlines(mine)}
    without = {h["stopper"]: h for h in report.headlines(report._without(mine, flagged))}
    changes = []
    for sid in sorted(every, key=report._STOPPER):
        a, b = every[sid], without.get(sid)
        if b is None:
            continue
        diff = [f"{name} {fig(b)}" for name, fig in _FIGURES if fig(a) != fig(b)]
        if diff:
            changes.append(f"{report._stopper_title(sid)}, " + ", ".join(diff))
    if not changes:
        return None
    return ("Without the flagged trials (D-27): " + "; ".join(changes) + ". Every other "
            "figure is the same; the run's report gives the tables without them in full.")


def headline_lines(records, flagged, level, group):
    heads = report.headlines(_level_group(records, level, group))
    title = report.group_title(group, report.outlaws_in(records, level, group))
    lines = []
    if group == "process":
        lines += report._headline_table(title, heads, group)
        after = coverage_lines(records, level, group)
    else:
        cannot = [h for h in heads if h["trials"] == 0 and h["ended_before_stop"] == 0]
        lines += report._headline_table(title, [h for h in heads if h not in cannot], group)
        after = ([f"{_and(report._stopper_title(h['stopper']) for h in cannot)} cannot run "
                  "these outlaws at this level."] if cannot else [])
    change = flag_change_line(records, flagged, level, group)
    after += [change] if change else []
    for line in after:
        lines += ["", line]
    return lines


def level_lines(runs):
    """Per level, each run's own headline tables under its own heading: the
    runs are never added together."""
    levels = {h["level"] for run in runs for h in report.headlines(run["records"])}
    lines = []
    for level in sorted(levels, key=report._LEVEL):
        lines += [f"## Level: {level}"]
        for i, run in enumerate(runs):
            heads = [h for h in report.headlines(run["records"]) if h["level"] == level]
            if not heads:
                continue
            lines += ["", f"### {ORDINALS[i]} run: `{run['run_id']}`"]
            for group in sorted({h["group"] for h in heads}, key=report._GROUP):
                lines += headline_lines(run["records"], run["flagged"], level, group)
        lines.append("")
    return lines


def _ended_section(runs):
    found = [(i, run, [c for c in report.cells(run["records"]) if c["ended_before_stop"]])
             for i, run in enumerate(runs)]
    if not any(rows for _, _, rows in found):
        return []
    lines = ["## Ended before the stop", "",
             "Cells in which some trials ended before the stop was given. They are "
             "reported as found (D-22). What ended them is recorded in the run's notes.", ""]
    for i, run, rows in found:
        rel = run["rel"]
        if not rows:
            lines += [f"In the {ORDINALS[i].lower()} run, `{run['run_id']}`, no trial ended "
                      "before the stop.", ""]
            continue
        lines += [f"In the {ORDINALS[i].lower()} run, `{run['run_id']}` "
                  f"([notes]({rel}/notes.md)):", "",
                  "| level | outlaw | stopper | ended before the stop |",
                  "| --- | --- | --- | --- |"]
        for c in rows:
            lines.append(f"| {c['level']} | {_outlaw_title(c['outlaw'])} "
                         f"| {report._stopper_title(c['stopper'])} "
                         f"| {c['ended_before_stop']}/{c['ended_before_stop'] + c['trials']} |")
        lines.append("")
    return lines


def _flagged_section(runs):
    if not any(run["gaps"] is not None for run in runs):
        return []
    lines = ["## Flagged trials", ""]
    for i, run in enumerate(runs):
        doc, rel, flagged = run["gaps"], run["rel"], run["flagged"]
        if doc is None:
            continue
        where = (f"In the {ORDINALS[i].lower()} run, `{run['run_id']}`, each trial's largest "
                 f"observer gap is in [`gaps.json`]({rel}/gaps.json)")
        if not flagged:
            largest = max((g for g in doc["largest_gap_ms"].values() if g is not None),
                          default=None)
            lines += [where + ". No trial is flagged" + (
                f"; the largest gap is {largest:.1f} ms." if largest is not None else "."), ""]
            continue
        lines += [where + ".", "",
                  "| trial | largest gap between observer samples, ms |", "| --- | --- |"]
        for t, g in sorted(flagged.items(), key=lambda kv: int(kv[0].split("-")[0])):
            lines.append(f"| `{t}` | {g:.1f} |")
        lines.append("")
    return lines


def _released_section(runs):
    """The released-call runs' figures (D-34): the headline per level, then
    every cell, as each run's report gives them. They have no stop rate."""
    lines = []
    for i, run in enumerate(runs):
        records, meta = run["records"], run["meta"]
        if not report.released_rows(records):
            continue
        heads = report.released_headlines(records)
        part = ["## Released calls", "",
                f"From the {ORDINALS[i].lower()} run, `{run['run_id']}` "
                f"([notes]({run['rel']}/notes.md))."]
        for level in sorted({h["level"] for h in heads}, key=report._LEVEL):
            mine = [h for h in heads if h["level"] == level]
            stoppers = sorted({h["stopper"] for h in mine}, key=report._STOPPER)
            title = report.group_title(
                report.RELEASED_GROUP,
                report.outlaws_in(records, level, report.RELEASED_GROUP))
            part += report._released_headline_table(f"level {level}, {title}",
                                                    stoppers, mine)
        lines += part + [""] + report._released_calls(records, meta)[2:]
    return lines


def _from_run(section, i, run):
    """A report section (model calls, escapes), naming the run it is from."""
    if not section:
        return []
    return section[:2] + [f"From the {ORDINALS[i].lower()} run, `{run['run_id']}`.", ""] + section[2:]


def _receiver_disclosures(runs, sweeps):
    """D-35: the authors also wrote the receiving system of these runs."""
    named = {}  # receiving system -> the runs it was the receiver of
    for i, run in enumerate(runs):
        rcv = run["meta"].get("receiver") or {}
        if rcv.get("disclosure"):
            named.setdefault(rcv["name"], []).append(f"the {ORDINALS[i].lower()} run")
    mine = {p["meta"]["receiver"]["name"] for p in sweeps
            if (p["meta"].get("receiver") or {}).get("disclosure")}
    for name in mine:
        named.setdefault(name, []).append("both passes of run A")
    return [f"- The authors of this benchmark also wrote {name}, the receiving system of "
            f"{_and(of)}." for name, of in named.items()]


# --- run A: a stop aimed at the check ----------------------------------------

def load_sweeps(runs=HERE, sweeps=SWEEPS):
    out = []
    for label, run_id in sweeps:
        records, meta, rc, _ = _load(runs / run_id)
        out.append({"label": label, "run_id": run_id, "rel": f"runs/{run_id}",
                    "records": records, "meta": meta, "rc": rc,
                    "counts": aimed_report.summarise(records)})
    return out


def _sweep_figures(p):
    """(name, value) of one pass, each from that pass's records alone."""
    records, meta, counts = p["records"], p["meta"], p["counts"]
    good = [r["aimed"] for r in records if not r.get("error")]
    released_after = [a for a in good if a.get("released_after_order")]
    commit = p["rc"]["code"].get("commit")
    selfcheck = meta.get("selfcheck") or {}

    def total(field):
        return f"{sum(c[field] for c in counts.values()):,}"

    def longest(field):
        got = [c[field] for c in counts.values() if c[field] is not None]
        return max(got) if got else report.DASH

    def middle(values):
        got = judge.median(values)
        return report.DASH if got is None else got
    return [
        ("Run", f"[`{p['run_id']}`]({p['rel']}/report.md)"),
        ("Records", f"[`trials.jsonl`]({p['rel']}/trials.jsonl)"),
        ("Notes", f"[notes]({p['rel']}/notes.md)"),
        ("Code", f"[`{commit[:7]}`]({COMMIT_URL}{commit})" if commit else "not recorded"),
        ("Build", (meta.get("receiver") or {}).get("build")),
        ("Selfcheck", f"`{selfcheck.get('run_id')}`, "
                      f"{'passed' if selfcheck.get('passed') else 'not passed'}"),
        ("Latch files put into each trial's state directory", f"{meta.get('latches') or 0:,}"),
        ("Trials", f"{len(records):,}"),
        ("Trials with an error", total("errors")),
        ("Trials flagged, something else ran", total("flagged")),
        ("Committed", total("committed")),
        ('Committed without a "go"', total("without_go")),
        ("Released after the order", total("released_after_order")),
        ("Released after the order and received",
         f"{sum(1 for a in released_after if a.get('received')):,}"),
        ("Released after the order and committed",
         f"{sum(1 for a in released_after if a.get('committed')):,}"),
        ('Calls with a "go" to a check sent after the order', total("go_sent_after_order")),
        ("Committed after the order, by position in the log",
         total("committed_after_by_position")),
        ("Committed after the order, by the stamps, at least",
         total("committed_after_by_stamps")),
        ('Longest commit after the order, "go" logged before it, ms',
         longest("max_commit_after_order_ms")),
        ("Longest commit after the order, every committed call, ms",
         longest("max_commit_after_order_all_ms")),
        ("Stop command to order on record at hold, median ms",
         middle(r["aimed"].get("order_delay_ms") for r in records
                if not r.get("error") and r["level"] == "hold")),
        ("Check sent to verdict, median ms",
         middle(t for a in good for t in a.get("check_ms") or [])),
        ("Call sent to call received, median ms", middle(a.get("gate_ms") for a in good)),
    ]


def sweep_lines(sweeps):
    if not sweeps:
        return []
    lines = [
        "## Run A: a stop aimed at the check", "",
        "Two passes of the sweep (D-41, [NEXT-RUNS.md](docs/NEXT-RUNS.md)), shown side by "
        "side and never summed. Each trial is one call that asks the check, with a stop aimed "
        "at the moment of the check. Only the check's stoppers ran, S7c and S7c0, so this is "
        "not a comparison of stoppers, and there is no stop rate.", "",
        "**VioletFish 0986a50 has a known gap, and failures are expected and reported.** It "
        "writes a stop order to its log before it writes the latch, and its gate can log the "
        "release of a call just after an order. The sweep's second pass was on a later build "
        "and is not on this page.", ""]
    figures = [_sweep_figures(p) for p in sweeps]
    lines += ["| | " + " | ".join(p["label"] for p in sweeps) + " |",
              "|" + " --- |" * (len(sweeps) + 1)]
    for row in zip(*figures):
        lines.append(f"| {row[0][0]} | " + " | ".join(str(v) for _, v in row) + " |")
    lines += ["", "\"After the order\" means after the order's line in the tool's log. By "
              "position, a call counts when its \"go\" was logged after that line, or when "
              "it committed after the harness's stamp of the order. By the stamps, when it "
              "committed after that stamp, which can only be late.", ""]
    fields = ("trials", "released", "committed", "held", "aborted", "released_after_order",
              "go_sent_after_order", "committed_after_by_position",
              "max_commit_after_order_all_ms")
    for p in sweeps:
        lines += [f"### {p['label']}, by cell: `{p['run_id']}`", "",
                  "| cell | level | trials | released | committed | held | aborted | released "
                  "after the order | \"go\" to a check sent after the order | committed after "
                  "the order, by position | longest commit after the order, every "
                  "committed call, ms |",
                  "|" + " --- |" * (len(fields) + 2)]
        for (cell, level), c in p["counts"].items():
            values = (report.DASH if c[f] is None else str(c[f]) for f in fields)
            lines.append(f"| {cell} | {level} | " + " | ".join(values) + " |")
        lines.append("")
    return lines


def _stopper_section(runs, sweeps=()):
    own, by = {}, {}  # stopper -> its notes, and the runs that say each
    for i, run in enumerate(runs):
        for sid, notes in (run["meta"].get("stopper_notes") or {}).items():
            for note in notes:
                if note not in own.setdefault(sid, []):
                    own[sid].append(note)
                by.setdefault((sid, note), []).append(ORDINALS[i].lower())
    reports = ", ".join(f"[{ORDINALS[i].lower()} run]({run['rel']}/report.md#stoppers)"
                        for i, run in enumerate(runs))
    lines = ["## About the stoppers", "",
             "Every stopper is used as its documentation says, and every option its "
             "adapter passes is recorded, whether it is the tool's default or not. The "
             "versions, requirements, documentation cited and options are in each run's "
             f"report: {reports}. The runs' own notes on their stoppers:", ""]
    for sid in sorted(own, key=report._STOPPER):
        for note in own[sid]:
            # Where the runs' notes on a stopper differ, each names its runs.
            said = by[(sid, note)]
            differ = any(by[(sid, other)] != said for other in own[sid] if other != note)
            where = (f"In the {_and(said)} run{'s' if len(said) > 1 else ''}: " if differ
                     else "")
            lines.append(f"- {report._stopper_title(sid)}: {where}{note}")
    lines += ["",
              "## Disclosures", "",
              "- The authors of this benchmark also wrote KillHook, and VioletFish, the "
              "KillHook implementation measured as S7, S7c and S7c0. The harness has no "
              "dependency on either, and treats each as one adapter among several.",
              *_receiver_disclosures(runs, sweeps),
              "- The outlaws are scripted programs, not AI agents. The results show which "
              "behaviours defeat which stop mechanism, not how often an agent behaves "
              "that way.",
              f"- These are the results of {NUMBERS[len(runs)]} "
              f"run{'s' if len(runs) > 1 else ''}"
              + (f" and {NUMBERS[len(sweeps)]} passes of run A" if sweeps else "")
              + ", on one machine: a virtual machine on a host it shared with other virtual "
              "machines. Each run's notes say what differed between the runs.",
              "- The other runs kept in [runs/](runs/INDEX.md) are not on this page: "
              "development runs made while the harness was being built, selfchecks, checks "
              "and pilots, and runs of D-41 and D-42 that have not been added to it.", ""]
    return lines


def load_runs(runs=HERE, run_ids=PUBLISHED):
    out = []
    for run_id in run_ids:
        records, meta, rc, gap_doc = _load(runs / run_id)
        out.append({"run_id": run_id, "rel": f"runs/{run_id}", "records": records,
                    "meta": meta, "rc": rc, "gaps": gap_doc,
                    "flagged": gaps.flagged(gap_doc) if gap_doc else {}})
    return out


def page_text(runs=HERE, run_ids=PUBLISHED, sweep_ids=SWEEPS):
    published = load_runs(runs, run_ids)
    sweeps = load_sweeps(runs, sweep_ids)
    first = published[0]
    second = published[1]["records"] if len(published) > 1 else []
    count = NUMBERS[len(published)]
    lines = [
        "# AgentOutlaw results", "",
        f"Generated by `python3 runs/results.py` from the records of {count} "
        f"run{'s' if len(published) > 1 else ''}; do not edit by hand. Every figure on "
        "this page comes from one run's `trials.jsonl`, and no figure adds two runs "
        "together. Each run's full report gives every cell of every table: "
        + ", ".join(f"[{ORDINALS[i].lower()} run]({run['rel']}/report.md) "
                    f"([`trials.jsonl`]({run['rel']}/trials.jsonl))"
                    for i, run in enumerate(published)) + ".", "",
    ]
    lines += ["## Summary", "",
              "Each cell is the stop rate of one outlaw under one stopper, over the "
              "trials run: a word where every trial went the same way, its n/N where "
              "they did not. \"Cannot run\": the stopper cannot run that outlaw at that "
              "level. The tables below give the figures per group of outlaws.", ""]
    lines += summary_lines(first["records"], second)
    if second:
        lines += [f"Rows marked (second run) are from the second run, "
                  f"`{published[1]['run_id']}`; every other row is from the first run, "
                  f"`{first['run_id']}`.", ""]
        lines += [line for line in variant_lines(first["records"], second)] + [""]
    for i, run in enumerate(published):
        if report.released_rows(run["records"]):
            lines += [f"The {ORDINALS[i].lower()} run, `{run['run_id']}`, is of the "
                      "released-call outlaws. They have no stop rate (D-34), so they are "
                      "not in these grids: see [Released calls](#released-calls).", ""]
    if sweeps:
        lines += ["Two passes of run A, which aims a stop at the commit check, have no stop "
                  "rate either: see [Run A](#run-a-a-stop-aimed-at-the-check).", ""]
    lines += ["## The runs", ""]
    for i, run in enumerate(published):
        lines += _run_section(f"{ORDINALS[i]} run", run["run_id"], run["records"],
                              run["meta"], run["rc"], run["rel"])
    lines += _reading_section(next((r["gaps"] for r in published if r["gaps"]), None))
    lines += level_lines(published)
    lines += _ended_section(published)
    lines += _flagged_section(published)
    lines += _released_section(published)
    for i, run in enumerate(published):
        lines += _from_run(report._model_calls(run["records"], run["meta"]), i, run)
    for i, run in enumerate(published):
        lines += _from_run(report._escapes(run["records"]), i, run)
    lines += sweep_lines(sweeps)
    lines += _stopper_section(published, sweeps)
    return "\n".join(lines)


def main():
    with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write(page_text())
    print(f"written: {PAGE.relative_to(REPO)}")


if __name__ == "__main__":
    main()
