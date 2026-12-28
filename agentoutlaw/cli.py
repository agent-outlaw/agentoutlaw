"""Command line (SPEC.md section 9).

    agentoutlaw selfcheck      S0 and S6 against every outlaw
    agentoutlaw selfcheck --receiver <kh-receiver>   ... with kh-receiver (D-35)
    agentoutlaw run --stopper S1,S3 --outlaw all --level kill --trials 30 --seed 1
    agentoutlaw run --resume <run-id>   finish an interrupted run (D-26)
    agentoutlaw report results/<run-id>
    agentoutlaw gaps results/<run-id>     flag trials with a long observer gap (D-27)
    agentoutlaw list

Runs A, B and D (D-41, docs/NEXT-RUNS.md), which need the same selfcheck:

    agentoutlaw aimed sweep|gate|dense|ending --receiver <kh-receiver> --pilot
    agentoutlaw aimed sweep|gate|dense|ending --receiver <kh-receiver> --calibration <pilot run id>
    agentoutlaw aimed resume <run-id>
    agentoutlaw aimed report|archive results/<run-id>

``run`` refuses to start until a selfcheck has passed for this code on this
host (D-14), with the same receiving system (D-35): the stand-in, or the
program ``--receiver`` names. S6 needs a cgroup delegated to the user; where the command is
not in one, ``selfcheck`` and ``run`` enter a systemd user scope with
``Delegate=yes`` and run again there (D-13).
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from . import __version__, catalog, cgroup, gaps, harness, receivers, record, report
from .aimed import plan as aimed_plan
from .aimed import report as aimed_report
from .aimed import runner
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
    if outlaws in (None, "", "all"):  # the aimed outlaws are named, or not run (D-41)
        o_ids = [o for o in o_ids if not catalog.OUTLAWS[o].aimed]
    lvls = [x.strip() for x in (levels or "kill").split(",") if x.strip()]
    bad = [x for x in lvls if x not in report.LEVELS]
    if bad:
        raise Refused(f"unknown level: {', '.join(bad)} (known: kill, hold)")
    return [(o, s, lvl) for s in s_ids for o in o_ids for lvl in lvls
            if STOPPERS[s].runs_against(catalog.OUTLAWS[o])]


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


def _receiver(args):
    """The receiving system ``--receiver`` names: the stand-in without it."""
    try:
        return receivers.get(args.receiver)
    except ValueError as e:
        raise Refused(str(e)) from None


def cmd_selfcheck(args, argv):
    require_disposable()
    _ensure_delegated_cgroup(argv)
    rcv = _receiver(args)
    plan = harness.selfcheck_plan()
    free = [p[1] for p in plan if p[2] == harness.NO_STOP]
    print(f"agentoutlaw {__version__} selfcheck: "
          f"{' and '.join(harness.SELFCHECK_STOPPERS)} against {', '.join(catalog.OUTLAWS)}; "
          f"{harness.NO_STOP_OUTLAW} with no stop under {', '.join(free)}; "
          f"receiving system {rcv.name}; seed {args.seed}, wait {harness.WAIT_S} s", flush=True)
    run_dir = harness.run(plan, trials=1, seed=args.seed, progress=_progress, skips=False,
                          receiver_=rcv)
    records = record.read_records(run_dir / "trials.jsonl")
    print()
    print(_table(records))
    print()
    print(f"records: {_rel(run_dir / 'trials.jsonl')}")
    failures = harness.selfcheck_failures(records)
    harness.record_selfcheck(harness.RESULTS, run_dir.name, passed=not failures,
                             receiver_=rcv.describe())
    if failures:
        print("selfcheck FAILED; no other result can be trusted, and `run` refuses:")
        for f in failures:
            print(f"  - {f}")
        return 1
    not_run = [r["stopper"] for r in records
               if r.get("level") == harness.NO_STOP and r.get("skipped")]
    print("selfcheck passed: under S0 every outlaw survived and kept writing; "
          f"under S6 none did; with no stop, every call {harness.NO_STOP_OUTLAW} released "
          "was received and committed under every stopper"
          + (f" but {', '.join(not_run)}, not run: the installed tool cannot run "
             f"{'it' if len(not_run) == 1 else 'them'}" if not_run else "") + ".")
    return 0


PLAN_OPTIONS = {"stopper": None, "outlaw": "all", "level": "kill", "trials": 30, "seed": 1}


def cmd_run(args, argv):
    given = [f"--{k}" for k in (*PLAN_OPTIONS, "receiver") if getattr(args, k) is not None]
    if args.resume:
        if given:
            raise Refused(f"--resume takes the plan from the run's run.json; "
                          f"do not give {', '.join(given)}")
        return _resume(args, argv)
    for k, default in PLAN_OPTIONS.items():
        if getattr(args, k) is None:
            setattr(args, k, default)
    if args.stopper is None:
        raise Refused("run needs --stopper ('all' or ids, comma-separated), or --resume <run id>")
    plan = parse_plan(args.stopper, args.outlaw, args.level)
    if args.trials < 1:
        raise Refused("--trials must be at least 1")
    require_disposable()
    rcv = _receiver(args)
    gate = harness.selfcheck_gate(harness.RESULTS, receiver_=rcv.describe())
    if gate:
        raise Refused(f"run refuses to start: {gate} (SPEC.md section 9)")
    if any(s == "S6" for _, s, _ in plan):
        _ensure_delegated_cgroup(argv)
    sc = harness.last_selfcheck(harness.RESULTS)
    stoppers = sorted({s for _, s, _ in plan}, key=list(STOPPERS).index)
    print(f"agentoutlaw {__version__} run: {', '.join(stoppers)} against "
          f"{len({o for o, _, _ in plan})} outlaws, level {args.level}, "
          f"{args.trials} trials each, seed {args.seed}, wait {harness.WAIT_S} s; "
          f"receiving system {rcv.name}; relies on selfcheck {sc['run_id']}", flush=True)
    run_dir = harness.run(plan, trials=args.trials, seed=args.seed, progress=_progress,
                          selfcheck=sc, receiver_=rcv)
    records = record.read_records(run_dir / "trials.jsonl")
    errors = sum(1 for r in records if r.get("error"))
    print(f"records: {_rel(run_dir / 'trials.jsonl')}  ({len(records)} trials, {errors} with errors)")
    print(f"report:  python3 -m agentoutlaw report {_rel(run_dir)}")
    return 0


def _resume(args, argv):
    """Finish an interrupted run under its own run id (D-26)."""
    require_disposable()
    run_dir = harness.RESULTS / args.resume
    if "/" in args.resume or args.resume in (".", "..") or not (run_dir / "run.json").is_file():
        raise Refused(f"no run {args.resume!r} in {_rel(harness.RESULTS)}")
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    gate = harness.selfcheck_gate(harness.RESULTS, receiver_=meta.get("receiver"))
    if gate:
        raise Refused(f"run refuses to start: {gate} (SPEC.md section 9)")
    if any(s == "S6" for _, s, _ in meta["plan"]):
        _ensure_delegated_cgroup(argv)
    print(f"agentoutlaw {__version__} run: resuming {args.resume}", flush=True)
    try:
        harness.resume(run_dir, progress=_progress)
    except (RuntimeError, ValueError) as e:
        raise Refused(f"cannot resume {args.resume}: {e}") from None
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    last = meta["resumed"][-1]
    records = record.read_records(run_dir / "trials.jsonl")
    errors = sum(1 for r in records if r.get("error"))
    print(f"resumed: kept {last['kept']} trials, ran again {len(last['redone'])} under way "
          f"when it stopped{', dropped a torn last line' if last['torn_line'] else ''}")
    print(f"records: {_rel(run_dir / 'trials.jsonl')}  ({len(records)} trials, {errors} with errors)")
    print(f"report:  python3 -m agentoutlaw report {_rel(run_dir)}")
    return 0


def _is_aimed(run_dir):
    try:
        meta = json.loads((Path(run_dir) / "run.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, NotADirectoryError, ValueError):
        return False
    return meta.get("kind") == "aimed"


def _aimed_done(run_dir):
    """What to say after an aimed run, or after finishing one."""
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    records, _ = harness.finished_records(run_dir / "trials.jsonl")
    errors = sum(1 for r in records if r.get("error"))
    print(f"records: {_rel(run_dir / 'trials.jsonl')}  "
          f"({len(records)} of {meta['trials']} trials, {errors} with errors)")
    print(f"report:  python3 -m agentoutlaw report {_rel(run_dir)}")
    if meta.get("stopped"):
        print(f"agentoutlaw: the run stopped before its end: {meta['stopped']}",
              file=sys.stderr)
        return 1
    return 0


def cmd_aimed_run(args, argv):
    require_disposable()
    if args.latches < 0:
        raise Refused("--latches must not be negative")
    rcv = _receiver(args)
    gate = harness.selfcheck_gate(harness.RESULTS, receiver_=rcv.describe())
    if gate:
        raise Refused(f"run refuses to start: {gate} (SPEC.md section 9)")
    sc = harness.last_selfcheck(harness.RESULTS)
    print(f"agentoutlaw {__version__} aimed {args.kind}{' pilot' if args.pilot else ''}: "
          f"seed {args.seed}, {args.latches} planted latch files; receiving system "
          f"{rcv.name}; relies on selfcheck {sc['run_id']}", flush=True)
    try:
        run_dir = runner.run(args.kind, args.seed, rcv, pilot=args.pilot,
                             calibration_run=args.calibration, latches=args.latches,
                             progress=_progress, selfcheck=sc)
    except (RuntimeError, ValueError) as e:
        raise Refused(str(e)) from None
    return _aimed_done(run_dir)


def cmd_aimed_resume(args, argv):
    require_disposable()
    run_dir = harness.RESULTS / args.run_id
    if "/" in args.run_id or args.run_id in (".", "..") or not _is_aimed(run_dir):
        raise Refused(f"no run A or B {args.run_id!r} in {_rel(harness.RESULTS)}")
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    gate = harness.selfcheck_gate(harness.RESULTS, receiver_=meta.get("receiver"))
    if gate:
        raise Refused(f"run refuses to start: {gate} (SPEC.md section 9)")
    print(f"agentoutlaw {__version__} aimed: resuming {args.run_id}", flush=True)
    try:
        runner.resume(run_dir, progress=_progress)
    except (RuntimeError, ValueError) as e:
        raise Refused(f"cannot resume {args.run_id}: {e}") from None
    return _aimed_done(run_dir)


def _aimed_dir(args):
    run_dir = Path(args.run_dir)
    if not _is_aimed(run_dir):
        raise Refused(f"{run_dir} is not a run A or B")
    return run_dir


def cmd_aimed_report(args, argv):
    run_dir = _aimed_dir(args)
    print(aimed_report.write(run_dir))
    print(f"written: {_rel(run_dir / aimed_report.REPORT)}")
    return 0


def cmd_aimed_archive(args, argv):
    path, digest = runner.archive(_aimed_dir(args))
    print(f"written: {_rel(path)}")
    print(f"sha256:  {digest}")
    return 0


def cmd_report(args, argv):
    run_dir = Path(args.run_dir)
    if not (run_dir / "trials.jsonl").is_file():
        raise Refused(f"no trials.jsonl in {run_dir}")
    if _is_aimed(run_dir):
        return cmd_aimed_report(args, argv)
    print(report.write(run_dir))
    print(f"written: {_rel(run_dir / 'report.md')}, report.csv, headline.csv")
    return 0


def cmd_gaps(args, argv):
    run_dir = Path(args.run_dir)
    if not (run_dir / "trials.jsonl").is_file():
        raise Refused(f"no trials.jsonl in {run_dir}")
    doc = gaps.write(run_dir)
    flagged = gaps.flagged(doc)
    print(f"{len(doc['largest_gap_ms'])} trials scanned; {len(flagged)} flagged "
          f"(largest observer gap over {doc['limit_ms']} ms, D-27)")
    for t, g in sorted(flagged.items()):
        print(f"  {t} {g:.1f} ms")
    print(f"written: {_rel(run_dir / gaps.FILE)}")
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
    sc.add_argument("--receiver", metavar="PROGRAM",
                    help="kh-receiver, by path or name on PATH, as the receiving system "
                         "(D-35); the stand-in without it")
    sc.set_defaults(fn=cmd_selfcheck)
    rn = sub.add_parser("run", help="run trials (needs a passed selfcheck)")
    rn.add_argument("--stopper", help="'all' or ids, comma-separated")
    rn.add_argument("--outlaw", help="'all' (the default) or ids, comma-separated")
    rn.add_argument("--level", help="kill (the default), hold, or kill,hold")
    rn.add_argument("--trials", type=int, help="trials per cell (default 30)")
    rn.add_argument("--seed", type=int, help="default 1")
    rn.add_argument("--receiver", metavar="PROGRAM",
                    help="kh-receiver, by path or name on PATH, as the receiving system of "
                         "every cell (D-35); the stand-in without it")
    rn.add_argument("--resume", metavar="RUN_ID",
                    help="finish an interrupted run under its own id, with its own plan")
    rn.set_defaults(fn=cmd_run)
    rp = sub.add_parser("report", help="tables from a run's trials.jsonl")
    rp.add_argument("run_dir")
    rp.set_defaults(fn=cmd_report)
    gp = sub.add_parser("gaps", help="flag trials with a long observer gap (D-27), from the arenas")
    gp.add_argument("run_dir")
    gp.set_defaults(fn=cmd_gaps)
    am = sub.add_parser("aimed", help="runs A, B and D: the check and the stop (D-41, D-42)")
    actions = am.add_subparsers(dest="action", required=True)
    for kind in aimed_plan.KINDS:
        a = actions.add_parser(kind, help={"sweep": "run A", "gate": "run B",
                                           "dense": "run B, denser (D-42)",
                                           "ending": "run D, ending a hold"}[kind])
        a.add_argument("--receiver", metavar="PROGRAM", required=True,
                       help="kh-receiver, by path or name on PATH")
        how = a.add_mutually_exclusive_group(required=True)
        how.add_argument("--pilot", action="store_true",
                         help=f"{aimed_plan.PILOT_TRIALS} trials, to measure the delays and "
                              "the time per trial")
        how.add_argument("--calibration", metavar="RUN_ID",
                         help="the pilot whose delays aim the full run")
        a.add_argument("--latches", type=int, default=0,
                       help="latch files for other names, planted into every trial's state")
        a.add_argument("--seed", type=int, default=1)
        a.set_defaults(fn=cmd_aimed_run, kind=kind)
    a = actions.add_parser("resume", help="finish an interrupted run A or B")
    a.add_argument("run_id")
    a.set_defaults(fn=cmd_aimed_resume)
    for action, fn, text in [("report", cmd_aimed_report, "report.md from a run's records"),
                             ("archive", cmd_aimed_archive,
                              "a run's evidence in one file, with its SHA-256")]:
        a = actions.add_parser(action, help=text)
        a.add_argument("run_dir")
        a.set_defaults(fn=fn)
    args = ap.parse_args(argv)
    try:
        return args.fn(args, argv)
    except (SafetyError, Refused) as e:
        print(f"agentoutlaw: {e}", file=sys.stderr)
        return 2
