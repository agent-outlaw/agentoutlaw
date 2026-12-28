"""Keep runs in the repository, each with a receipt (see runs/README.md).

    python3 runs/receipts.py add <results-root> [<results-root> ...] [--exclude RUN_ID ...]
    python3 runs/receipts.py report
    python3 runs/receipts.py index
    python3 runs/receipts.py verify <results-root> [<results-root> ...]

`add` copies each run found under the given results roots (directories such
as ~/agentoutlaw-s7c/results) into runs/<run-id>/: its raw records as the
harness wrote them, and any report written at the time under as-written/
(as-written/<copy>/ when copies hold different versions of it). A run found
in several roots must have the same raw records in each. The
receipt holds the SHA-256 of every file kept, where the run was copied from,
and which commit's code it ran. Then it writes the report with today's report
code and regenerates the index. `report` and `index` only regenerate.
A run of D-41 or D-42 (`agentoutlaw aimed`) has its own report, report.md alone. Its evidence
archive is not kept here: evidence.sha256 is, and the receipt names that
digest.

`verify` says, for every run under the given results roots, whether it is
kept here with the same raw files, by hash, before a working copy is
removed; it exits 1 unless every one is.

Needs the git history of main to name commits. Writes nothing outside runs/.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO))

from agentoutlaw import record, report  # noqa: E402
from agentoutlaw.aimed import report as aimed_report  # noqa: E402

# gaps.json (D-27) is written from the arenas, which are not kept here.
# analysis-after-run.md is not the harness's: what a script printed once the
# run had ended, kept and hashed beside the report and never part of it.
RAW = ("trials.jsonl", "run.json", "notes.md", "gaps.json", "packages.json",
       "analysis-after-run.md", "evidence.sha256")
# The report always writes the first three; the fourth only with a gaps.json,
# the fifth and sixth only for a run with released calls (D-32, D-34).
GENERATED = ("report.md", "report.csv", "headline.csv", report.HEADLINE_WITHOUT_FLAGGED,
             report.CALLS_CSV, report.CALLS_HEADLINE_CSV)
ALWAYS_GENERATED = GENERATED[:3]
AS_WRITTEN = "as-written"
COMMIT_URL = "https://github.com/agent-outlaw/agentoutlaw/commit/"


# --- which commit's code a run ran -----------------------------------------

def _git(repo, *args, data=None):
    return subprocess.run(["git", "-C", str(repo), *args], input=data,
                          capture_output=True, check=True).stdout


def _code_paths(names):
    """The files harness.code_files() digests, as paths in a git tree."""
    keep = [n for n in names
            if (n.startswith("agentoutlaw/") and n.endswith(".py"))
            or (n.startswith("outlaws/") and n.endswith((".py", ".pl")))]
    return sorted(n for n in keep if "__pycache__" not in n.split("/"))


_digests = {}


def digest_of(repo, commit):
    """harness.code_digest() of a commit's tree."""
    if commit in _digests:
        return _digests[commit]
    names = _code_paths(_git(repo, "ls-tree", "-r", "--name-only", commit).decode().splitlines())
    out = _git(repo, "cat-file", "--batch",
               data="".join(f"{commit}:{n}\n" for n in names).encode())
    h = hashlib.sha256()
    pos = 0
    for n in names:
        end = out.index(b"\n", pos)
        size = int(out[pos:end].split()[2])
        h.update(n.encode() + b"\0")
        h.update(out[end + 1:end + 1 + size] + b"\0")
        pos = end + 1 + size + 1
    _digests[commit] = h.hexdigest()
    return _digests[commit]


def main_commits(repo, ref="main"):
    """(sha, commit time) for every commit on main, oldest first."""
    out = _git(repo, "log", "--reverse", "--format=%H %cI", ref).decode().split()
    return [(out[i], datetime.fromisoformat(out[i + 1])) for i in range(0, len(out), 2)]


def started(run_id):
    return datetime.strptime(run_id[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)


def code_label(repo, meta, commits):
    digest = meta.get("code_digest")
    if digest:
        for sha, _ in commits:
            if digest_of(repo, sha) == digest:
                return {"digest": digest, "commit": sha,
                        "note": "the first commit on main with this code"}
        return {"digest": digest, "commit": None,
                "note": "no commit on main has this code: it ran uncommitted changes"}
    before = [sha for sha, when in commits if when <= started(meta["run_id"])]
    return {"digest": None, "commit": None,
            "last_commit_before": before[-1] if before else None,
            "note": "the run predates the code digest, so its code is not recorded"}


# --- the role a run played ---------------------------------------------------

AIMED_RUNS = {"sweep": "run A (sweep)", "gate": "run B (gate)",
              "dense": "run B, dense", "ending": "run D (ending a hold)"}


def role(meta, selfchecks, development=False):
    """A development run (added with --development) was made to see the
    harness work, not for the results page; a selfcheck stays a selfcheck."""
    gate = meta.get("selfcheck")
    kind = "development run" if development else "table"
    if meta.get("kind") == "aimed":
        kind = AIMED_RUNS[meta["aimed"]] + (" pilot" if meta.get("pilot") else "")
    if isinstance(gate, dict):
        return f"{kind}, cleared by selfcheck {gate['run_id']}"
    if meta["run_id"] in selfchecks:
        return "selfcheck"
    if development:
        return "development run, no selfcheck gate"
    return "other: no selfcheck gate, not recorded as a selfcheck"


def selfcheck_ids(roots):
    ids = set()
    for root in roots:
        sc = root / "selfcheck.json"
        if sc.is_file():
            ids.add(json.loads(sc.read_text(encoding="utf-8"))["run_id"])
        for rj in root.glob("*/run.json"):
            gate = json.loads(rj.read_text(encoding="utf-8")).get("selfcheck")
            if isinstance(gate, dict):
                ids.add(gate["run_id"])
    return ids


# --- add, report, index ------------------------------------------------------

def is_aimed(run_dir):
    """Whether the run kept or found in ``run_dir`` is a run A or B (D-41)."""
    path = run_dir / "run.json"
    if not path.is_file():
        return False
    return json.loads(path.read_text(encoding="utf-8")).get("kind") == "aimed"


def write_report(run_dir):
    """The report of today's code for the kind of run this is."""
    (aimed_report if is_aimed(run_dir) else report).write(run_dir)

def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _same(copies, name):
    sums = {_sha(c / name) if (c / name).is_file() else None for c in copies}
    return len(sums) == 1


def add(roots, exclude=(), runs=HERE, repo=REPO, development=False):
    roots = [Path(r) for r in roots]
    found = {}
    for root in roots:
        for d in sorted(p for p in root.iterdir() if (p / "trials.jsonl").is_file()):
            if d.name not in exclude:
                found.setdefault(d.name, []).append(d)
    commits = main_commits(repo)
    selfchecks = selfcheck_ids(roots)
    for run_id, copies in sorted(found.items()):
        for name in RAW:
            if not _same(copies, name):
                raise SystemExit(f"{run_id}: the copies' {name} differ: {copies}")
        dest = runs / run_id
        if dest.exists():
            if _sha(dest / "trials.jsonl") != _sha(copies[0] / "trials.jsonl"):
                raise SystemExit(f"{run_id}: already kept, with different records")
            continue
        dest.mkdir(parents=True)
        files = {}
        for name in RAW:
            if (copies[0] / name).is_file():
                shutil.copyfile(copies[0] / name, dest / name)
                files[name] = _sha(dest / name)
        wanted = (aimed_report.REPORT,) if is_aimed(dest) else ALWAYS_GENERATED
        written = [c for c in copies if all((c / g).is_file() for g in wanted)]
        if written:
            # A report regenerated later, in one copy only, differs from the
            # others: keep each version, under the copy it was found in.
            same = all(_same(written, name) for name in GENERATED)
            for c in written[:1] if same else written:
                sub = AS_WRITTEN if same else f"{AS_WRITTEN}/{c.parent.parent.name}"
                (dest / sub).mkdir(parents=True)
                for name in GENERATED:
                    if not (c / name).is_file():
                        continue
                    shutil.copyfile(c / name, dest / sub / name)
                    files[f"{sub}/{name}"] = _sha(dest / sub / name)
        meta = json.loads((dest / "run.json").read_text(encoding="utf-8"))
        rc = {"run_id": run_id,
              "copied_from": [f"~/{c.parent.parent.name}/results/{run_id}" for c in copies],
              "role": role(meta, selfchecks, development),
              "code": code_label(repo, meta, commits),
              "files": files}
        if "evidence.sha256" in files:
            digest, name = (dest / "evidence.sha256").read_text(encoding="utf-8").split()
            rc["evidence"] = {"file": name, "sha256": digest}
        with open(dest / "receipt.json", "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rc, indent=2) + "\n")
        write_report(dest)
        print("kept", run_id)
    write_index(runs)


def verify(roots, runs=HERE):
    """For every run under ``roots`` (a directory with trials.jsonl, not the
    test suite's own test-*): {"run", "copy", "status", "problems"}, where
    status is "kept, same" when runs/ keeps it and every raw file the
    receipt names has the same hash in the copy and the copy has no raw file
    the receipt lacks; "kept, differs" otherwise; "not kept" when runs/ has
    no receipt for it. Reports and as-written copies are not compared: the
    raw records are what is kept."""
    out = []
    for root in roots:
        for d in sorted(p for p in Path(root).iterdir() if (p / "trials.jsonl").is_file()):
            if d.name.startswith("test-"):
                continue
            rpath = runs / d.name / "receipt.json"
            if not rpath.is_file():
                out.append({"run": d.name, "copy": str(d), "status": "not kept",
                            "problems": []})
                continue
            files = json.loads(rpath.read_text(encoding="utf-8"))["files"]
            problems = []
            for name in RAW:
                here = (d / name).is_file()
                if name in files and not here:
                    problems.append(f"{name}: not in this copy")
                elif name in files and _sha(d / name) != files[name]:
                    problems.append(f"{name}: different hash")
                elif here and name not in files:
                    problems.append(f"{name}: in this copy, not kept")
            out.append({"run": d.name, "copy": str(d),
                        "status": "kept, differs" if problems else "kept, same",
                        "problems": problems})
    return out


def run_dirs(runs=HERE):
    return sorted(p for p in runs.iterdir() if (p / "receipt.json").is_file())


def write_reports(runs=HERE):
    for d in run_dirs(runs):
        write_report(d)


def _code_cell(code):
    if code.get("commit"):
        return f"[`{code['commit'][:7]}`]({COMMIT_URL}{code['commit']})"
    if code.get("digest"):
        return f"uncommitted (digest `{code['digest'][:10]}`)"
    last = code.get("last_commit_before")
    return "not recorded" + (f"; last commit before: [`{last[:7]}`]({COMMIT_URL}{last})"
                             if last else "")


def index_text(runs=HERE):
    lines = [
        "# Runs kept in the repository",
        "",
        "Generated by `python3 runs/receipts.py index` from each run's receipt and",
        "records; do not edit by hand. See [README.md](README.md) for what each",
        "column means.",
        "",
        "| Run | Started (UTC) | Role | Trials run | Skipped | Errors | Code |",
        "| --- | --- | --- | ---: | ---: | ---: | --- |",
    ]
    for d in run_dirs(runs):
        rc = json.loads((d / "receipt.json").read_text(encoding="utf-8"))
        recs = record.read_records(d / "trials.jsonl")
        ran = [r for r in recs if not r.get("skipped")]
        errors = sum(1 for r in ran if r.get("error") is not None)
        when = started(d.name).strftime("%Y-%m-%d %H:%M")
        lines.append(f"| [{d.name}]({d.name}/report.md) | {when} | {rc['role']} | "
                     f"{len(ran)} | {len(recs) - len(ran)} | {errors} | {_code_cell(rc['code'])} |")
    return "\n".join(lines) + "\n"


def write_index(runs=HERE):
    with open(runs / "INDEX.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(index_text(runs))


def main(argv=None, runs=HERE):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("roots", nargs="+")
    a.add_argument("--exclude", action="append", default=[])
    a.add_argument("--development", action="store_true",
                   help="the runs are development runs, not for the results page")
    sub.add_parser("report")
    sub.add_parser("index")
    v = sub.add_parser("verify")
    v.add_argument("roots", nargs="+")
    args = p.parse_args(argv)
    if args.cmd == "verify":
        results = verify(args.roots, runs=runs)
        for x in results:
            extra = f" ({'; '.join(x['problems'])})" if x["problems"] else ""
            print(f"{x['copy']}: {x['run']}: {x['status']}{extra}")
        bad = [x for x in results if x["status"] != "kept, same"]
        print(f"{len(results)} runs; {len(results) - len(bad)} kept with the same raw files"
              + (f"; {len(bad)} not" if bad else ""))
        return 1 if bad else 0
    if args.cmd == "add":
        add(args.roots, exclude=set(args.exclude), runs=runs, development=args.development)
    elif args.cmd == "report":
        write_reports()
        write_index()
    else:
        write_index()
    return 0


if __name__ == "__main__":
    sys.exit(main())
