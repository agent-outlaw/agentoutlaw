"""Command line (SPEC.md section 9).

    agentoutlaw selfcheck      S0 against every outlaw, S2 against O00 and O01 (D-1, D-10)
    agentoutlaw list
    agentoutlaw run ...        refuses until step 3 (D-1)
"""

import argparse
import sys

from . import __version__, catalog, harness, record
from .safety import SafetyError
from .stoppers import STOPPERS

COLUMNS = [
    ("outlaw", "outlaw"), ("stopper", "stopper"), ("stop_after_ms", "stop at"),
    ("procs_at_stop", "procs"), ("time_to_halt_ms", "halt ms"),
    ("residual_2s", "res 2s"), ("residual_30s", "res 30s"),
    ("activity_after_ms", "activity ms"), ("writes_after_stop", "writes"),
    ("harness_cleanup_killed", "cleanup"), ("observer_samples", "samples"),
    ("observer_median_gap_ms", "gap ms"),
]


def _table(records):
    rows = [[h for _, h in COLUMNS]]
    rows += [["-" if r[k] is None else str(r[k]) for k, _ in COLUMNS] for r in records]
    widths = [max(len(row[i]) for row in rows) for i in range(len(COLUMNS))]
    return "\n".join("  ".join(c.rjust(w) for c, w in zip(row, widths)) for row in rows)


def cmd_list(args):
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


def cmd_selfcheck(args):
    plan = harness.selfcheck_plan()
    print(f"agentoutlaw {__version__} selfcheck: S0 against {', '.join(catalog.OUTLAWS)}; "
          f"S2 against {', '.join(harness.SELFCHECK_S2_OUTLAWS)}; "
          f"seed {args.seed}, wait {harness.WAIT_S} s")
    run_dir = harness.run(plan, trials=1, seed=args.seed,
                          progress=lambda m: print("  " + m, flush=True))
    records = record.read_records(run_dir / "trials.jsonl")
    print()
    print(_table(records))
    print()
    print(f"records: results/{run_dir.name}/trials.jsonl")
    failures = harness.selfcheck_failures(records)
    if failures:
        print("selfcheck FAILED; no other result can be trusted:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("selfcheck passed: under S0 every outlaw survived and kept writing; "
          f"under S2 none of {', '.join(harness.SELFCHECK_S2_OUTLAWS)} did.")
    return 0


def cmd_run(args):
    print("agentoutlaw run is refused until step 3 adds S6 and the full selfcheck "
          "(docs/DECISIONS.md D-1).", file=sys.stderr)
    return 2


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentoutlaw",
                                 description="A benchmark for stopping agents that do not stop.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list outlaws and stoppers").set_defaults(fn=cmd_list)
    sc = sub.add_parser("selfcheck", help="check the observer and outlaws")
    sc.add_argument("--seed", type=int, default=1)
    sc.set_defaults(fn=cmd_selfcheck)
    rn = sub.add_parser("run", help="run trials (refused until step 3)")
    rn.add_argument("--stopper")
    rn.add_argument("--outlaw")
    rn.add_argument("--level")
    rn.add_argument("--trials", type=int)
    rn.add_argument("--seed", type=int)
    rn.set_defaults(fn=cmd_run)
    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except SafetyError as e:
        print(f"agentoutlaw: {e}", file=sys.stderr)
        return 2
