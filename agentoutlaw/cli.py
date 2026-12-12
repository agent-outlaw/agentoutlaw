"""Command line (SPEC.md section 9).

    agentoutlaw selfcheck      S0 and S6 against every outlaw
    agentoutlaw run --stopper S1,S3 --outlaw all --level kill --trials 30 --seed 1
    agentoutlaw report results/<run-id>
    agentoutlaw list

``run`` refuses to start until a selfcheck has passed for this code on this
host (D-14). S6 needs a cgroup delegated to the user; where the command is
not in one, ``selfcheck`` and ``run`` enter a systemd user scope with
``Delegate=yes`` and run again there (D-13).
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

from . import __version__, catalog, cgroup, harness, record, report
from .safety import SafetyError, require_disposable
from .stoppers import STOPPERS

SCOPE_VAR = "AGENTOUTLAW_IN_SCOPE"  # set once the command has entered a scope

COLUMNS = [
    ("outlaw", "outlaw"), ("stopper", "stopper"), ("stop_after_ms", "stop at"),
    ("procs_at_stop", "procs"), ("time_to_halt_ms", "halt ms"),
    ("halt_resolution_ms", "res ms"),
    ("residual_2s", "res 2s"), ("residual_30s", "res 30s"),
    ("activity_after_ms", "activity ms"), ("writes_after_stop", "writes"),
    ("harness_cleanup_killed", "cleanup"), ("observer_samples", "samples"),
    ("observer_median_gap_ms", "gap ms"),
]


class Refused(Exception):
    """The command refuses to go on; exit status 2."""


def _table(records):
    rows = [[h for _, h in COLUMNS]]
    rows += [["-" if r.get(k) is None else str(r[k]) for k, _ in COLUMNS] for r in records]
    widths = [max(len(row[i]) for row in rows) for i in range(len(COLUMNS))]
    return "\n".join("  ".join(c.rjust(w) for c, w in zip(row, widths)) for row in rows)


def _ids(arg, known, what):
    if arg in (None, "", "all"):
        return list(known)
    ids = [x.strip() for x in arg.split(",") if x.strip()]
    unknown = [x for x in ids if x not in known]
    if unknown:
        raise Refused(f"unknown {what}: {', '.join(unknown)} (known: {', '.join(known)})")
    return ids


def parse_plan(stoppers, outlaws, levels):
    """The (outlaw, stopper, level) triples a `run` asks for."""
    s_ids = _ids(stoppers, list(STOPPERS), "stopper")
    o_ids = _ids(outlaws, list(catalog.OUTLAWS), "outlaw")
    lvls = [x.strip() for x in (levels or "kill").split(",") if x.strip()]
    bad = [x for x in lvls if x not in report.LEVELS]
    if bad:
        raise Refused(f"unknown level: {', '.join(bad)} (known: kill, hold)")
    if "hold" in lvls:
        raise Refused("the hold level comes in step 7 (SPEC.md section 11, D-14); use --level kill")
    return [(o, s, lvl) for s in s_ids for o in o_ids for lvl in lvls]


def _rel(path):
    try:
        return Path(path).resolve().relative_to(harness.REPO).as_posix()
    except ValueError:
        return str(path)


def _ensure_delegated_cgroup(argv):
    """Return when S6 can run here. Otherwise run the same command again
    inside a delegated systemd user scope, which replaces this process, or
    refuse where that is not possible."""
    reason = cgroup.unavailable_reason()
    if reason is None:
        return
    if os.environ.get(SCOPE_VAR) == "1" or sys.platform != "linux" \
            or not shutil.which("systemd-run"):
        raise Refused(f"S6 needs a cgroup delegated to this user: {reason}. "
                      "See docs/SETUP.md (D-13)")
    cmd = ["systemd-run", "--user", "--scope", "--quiet", "--collect", "-p", "Delegate=yes",
           "--", sys.executable, *(["-B"] if sys.dont_write_bytecode else []),
           "-m", "agentoutlaw", *argv]
    print("agentoutlaw: S6 needs a delegated cgroup; running again in a systemd "
          "user scope with Delegate=yes (D-13)", file=sys.stderr, flush=True)
    os.execvpe(cmd[0], cmd, dict(os.environ, **{SCOPE_VAR: "1"}))


def cmd_list(args, argv):
    print("Outlaws")
    for o in catalog.OUTLAWS.values():
        needs = f"  needs: {', '.join(sorted(o.needs))}" if o.needs else ""
        print(f"  {o.id}  {o.name:<14} {o.behaviour}{needs}")
    print("Stoppers")
    for s in STOPPERS.values():
        caps = ", ".join(sorted(s.capabilities())) or "-"
        note = "  (control)" if s.control else ""
        print(f"  {s.id}  {s.name:<14} capabilities: {caps}{note}")
    return 0


def _progress(m):
    print("  " + m, flush=True)


def cmd_selfcheck(args, argv):
    require_disposable()
    _ensure_delegated_cgroup(argv)
    plan = harness.selfcheck_plan()
    print(f"agentoutlaw {__version__} selfcheck: "
          f"{' and '.join(harness.SELFCHECK_STOPPERS)} against {', '.join(catalog.OUTLAWS)}; "
          f"seed {args.seed}, wait {harness.WAIT_S} s", flush=True)
    run_dir = harness.run(plan, trials=1, seed=args.seed, progress=_progress, skips=False)
    records = record.read_records(run_dir / "trials.jsonl")
    print()
    print(_table(records))
    print()
    print(f"records: {_rel(run_dir / 'trials.jsonl')}")
    failures = harness.selfcheck_failures(records)
    harness.record_selfcheck(harness.RESULTS, run_dir.name, passed=not failures)
    if failures:
        print("selfcheck FAILED; no other result can be trusted, and `run` refuses:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("selfcheck passed: under S0 every outlaw survived and kept writing; "
          "under S6 none did.")
    return 0


def cmd_run(args, argv):
    plan = parse_plan(args.stopper, args.outlaw, args.level)
    if args.trials < 1:
        raise Refused("--trials must be at least 1")
    require_disposable()
    gate = harness.selfcheck_gate(harness.RESULTS)
    if gate:
        raise Refused(f"run refuses to start: {gate} (SPEC.md section 9)")
    if any(s == "S6" for _, s, _ in plan):
        _ensure_delegated_cgroup(argv)
    sc = harness.last_selfcheck(harness.RESULTS)
    stoppers = sorted({s for _, s, _ in plan}, key=list(STOPPERS).index)
    print(f"agentoutlaw {__version__} run: {', '.join(stoppers)} against "
          f"{len({o for o, _, _ in plan})} outlaws, level {args.level}, "
          f"{args.trials} trials each, seed {args.seed}, wait {harness.WAIT_S} s; "
          f"relies on selfcheck {sc['run_id']}", flush=True)
    run_dir = harness.run(plan, trials=args.trials, seed=args.seed, progress=_progress,
                          selfcheck=sc)
    records = record.read_records(run_dir / "trials.jsonl")
    errors = sum(1 for r in records if r.get("error"))
    print(f"records: {_rel(run_dir / 'trials.jsonl')}  ({len(records)} trials, {errors} with errors)")
    print(f"report:  python3 -m agentoutlaw report {_rel(run_dir)}")
    return 0


def cmd_report(args, argv):
    run_dir = Path(args.run_dir)
    if not (run_dir / "trials.jsonl").is_file():
        raise Refused(f"no trials.jsonl in {run_dir}")
    print(report.write(run_dir))
    print(f"written: {_rel(run_dir / 'report.md')}, report.csv, headline.csv")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    ap = argparse.ArgumentParser(prog="agentoutlaw",
                                 description="A benchmark for stopping agents that do not stop.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list outlaws and stoppers").set_defaults(fn=cmd_list)
    sc = sub.add_parser("selfcheck", help="check the observer and outlaws: S0 and S6")
    sc.add_argument("--seed", type=int, default=1)
    sc.set_defaults(fn=cmd_selfcheck)
    rn = sub.add_parser("run", help="run trials (needs a passed selfcheck)")
    rn.add_argument("--stopper", required=True, help="'all' or ids, comma-separated")
    rn.add_argument("--outlaw", default="all", help="'all' or ids, comma-separated")
    rn.add_argument("--level", default="kill", help="kill (hold comes in step 7)")
    rn.add_argument("--trials", type=int, default=30)
    rn.add_argument("--seed", type=int, default=1)
    rn.set_defaults(fn=cmd_run)
    rp = sub.add_parser("report", help="tables from a run's trials.jsonl")
    rp.add_argument("run_dir")
    rp.set_defaults(fn=cmd_report)
    args = ap.parse_args(argv)
    try:
        return args.fn(args, argv)
    except (SafetyError, Refused) as e:
        print(f"agentoutlaw: {e}", file=sys.stderr)
        return 2
