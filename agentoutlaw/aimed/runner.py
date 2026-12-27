"""Runs A, B and D as a whole (D-41, docs/NEXT-RUNS.md): the trials in the plan's
order, stopped after 20 errors in a row, finished by ``resume``; the aim
delays of a full run taken from a pilot; and the evidence in one file.

The plan is not stored: it follows from the run's kind, seed and whether it
is a pilot, and a run is measured by one version of the code.
"""

import hashlib
import json
import os
import tarfile
from datetime import datetime, timezone
from pathlib import Path

from .. import __version__, cleanup, harness, packages, receiver, receivers, record
from ..stoppers import AIMED_ROLES, STOPPERS
from . import judge, plan, trial

STOP_AFTER_ERRORS = 20
# What a pilot aims with: it measures these, so nothing depends on them but
# where its own trials happen to fall.
PILOT_GUESS = {"order": {"kill": 10.0, "hold": 10.0}, "check": {"pending": 0.2, "final": 20.0}}
EVIDENCE = ("calls.log", "watch.jsonl", "receiver/events.jsonl", "state/audit.jsonl")
ARCHIVE = "evidence.tar.gz"


def specs_for(kind, seed, pilot):
    if pilot:
        return plan.pilot(kind, seed)
    return {"sweep": plan.sweep, "gate": plan.gate, "dense": plan.dense,
            "ending": plan.ending}[kind](seed)


def trial_id(n, spec):
    return f"{n:05d}-{spec['kind']}-{spec['cell']}-{spec['level']}"


def calibration(records):
    """The median delays of a pilot's trials without error: from the stop
    command to its order on record, by level, and from a trial's reference
    to the check the sweep moves, by cell."""
    good = [r for r in records if not r.get("error") and r.get("aimed")]
    levels = sorted({r["level"] for r in good})
    cells = sorted({r["aimed"]["cell"] for r in good})
    order = {lv: judge.median(r["aimed"].get("order_delay_ms")
                              for r in good if r["level"] == lv) for lv in levels}
    check = {c: judge.median(r["aimed"].get("check_delay_ms")
                             for r in good if r["aimed"]["cell"] == c) for c in cells}
    return {"order": {k: v for k, v in order.items() if v is not None},
            "check": {k: v for k, v in check.items() if v is not None}}


def calibration_refusal(cal, records, meta):
    """Why the run ``meta`` may not take its delays from the run ``cal`` with
    ``records``, or None."""
    if cal.get("kind") != "aimed" or not cal.get("pilot"):
        return "the calibration run is not a pilot"
    if cal.get("aimed") != meta["aimed"]:
        return f"the pilot is of run {cal.get('aimed')}, not {meta['aimed']}"
    if cal.get("code_digest") != meta["code_digest"]:
        return "the code has changed since the pilot"
    if cal.get("host") != meta["host"]:
        return "the pilot ran on another host or kernel"
    if harness._receiver_id(cal.get("receiver")) != harness._receiver_id(meta["receiver"]):
        return "the pilot ran with another receiving system"
    reason = build_change(cal, meta)
    if reason:
        return f"the pilot measured something else: {reason}"
    if cal.get("latches") != meta["latches"]:
        return (f"the pilot started with {cal.get('latches')} latch files, "
                f"this run with {meta['latches']}")
    if len(records) < plan.PILOT_TRIALS:
        return f"the pilot finished only {len(records)} of {plan.PILOT_TRIALS} trials"
    got = calibration(records)
    # Run D only ever holds first, so its pilot has no other level.
    for level in ("hold",) if meta["aimed"] == "ending" else plan.LEVELS:
        if level not in got["order"]:
            return f"the pilot has no order delay at {level}"
    if meta["aimed"] == "sweep":  # run B aims at the send and the hold, not the check
        for cell in plan.SWEEP_CELLS:
            if cell not in got["check"]:
                return f"the pilot has no check delay for the {cell} cell"
    return None


def identity(receiver_, stoppers):
    """What is measured: the receiving system, its build and the programs
    beside it, and the tool under each stopper."""
    described = receiver_.describe()
    if hasattr(receiver_, "programs"):
        described = dict(described, programs=receiver_.programs())
    return {"receiver": described,
            "stoppers": {role: {"id": s.id, "version": s.version()}
                         for role, s in stoppers.items()}}


def build_change(then, now):
    """Why what ``now`` would measure is not what ``then`` did, or None."""
    def measured(m):
        r = m.get("receiver") or {}
        return (r.get("build"), r.get("programs"),
                {role: s.get("version") for role, s in (m.get("stoppers") or {}).items()})
    return None if measured(then) == measured(now) else "the build has changed"


def trials(run_dir, specs, done, run_one, progress=None):
    """Run every spec whose trial is not in ``done`` and record it. Returns
    None, or why the run stopped before its end."""
    in_a_row = 0
    for n, spec in enumerate(specs):
        tid = trial_id(n, spec)
        if tid in done:
            continue
        rec = run_one(spec, tid)
        record.append(Path(run_dir) / "trials.jsonl", rec)
        in_a_row = in_a_row + 1 if rec.get("error") else 0
        if progress:
            a = rec.get("aimed") or {}
            took = "" if a.get("trial_s") is None else f" in {a['trial_s']:.1f} s"
            progress(f"trial {n + 1}/{len(specs)} {tid}: "
                     f"{'ERROR' if rec.get('error') else a.get('ended') or 'done'}{took}")
        if in_a_row >= STOP_AFTER_ERRORS:
            return f"{STOP_AFTER_ERRORS} trials in a row ended in an error, the last {tid}"
    return None


def prepare_resume(run_dir, run_id, n, kill=cleanup.kill_trial):
    """For the ``n``th resume: drop a torn last record, and set aside the
    arena of a trial that was under way, so that it is run again (D-26).
    Returns (the finished trials' ids, the ids to run again, torn)."""
    path = Path(run_dir) / "trials.jsonl"
    records, torn = harness.finished_records(path)
    if torn:
        tmp = path.with_suffix(".jsonl.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in records)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    done = {r["trial_id"] for r in records}
    redone = []
    for a in sorted((Path(run_dir) / "arenas").iterdir()):
        if a.is_dir() and ".interrupted-" not in a.name and a.name not in done:
            kill(f"{run_id}/{a.name}")
            a.rename(a.with_name(f"{a.name}.interrupted-{n}"))
            redone.append(a.name)
    return done, redone, torn


def archive(run_dir):
    """The run's records and each trial's evidence in one file, with its
    SHA-256 beside it. Only the files named here go in: never a key."""
    run_dir = Path(run_dir)
    out = run_dir / ARCHIVE
    names = ["run.json", "trials.jsonl"]
    for a in sorted((run_dir / "arenas").iterdir()):
        names += [f"arenas/{a.name}/{f}" for f in EVIDENCE if (a / f).is_file()]
    with tarfile.open(out, "w:gz") as t:
        for name in names:
            t.add(run_dir / name, arcname=name, recursive=False)
    digest = hashlib.sha256()
    with open(out, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    (run_dir / "evidence.sha256").write_text(f"{digest.hexdigest()}  {ARCHIVE}\n",
                                             newline="\n")
    return out, digest.hexdigest()


def _stoppers():
    """The stopper of each role, refused when the installed tool cannot run it."""
    out = {role: STOPPERS[sid] for role, sid in AIMED_ROLES.items()}
    for st in out.values():
        reason = st.unavailable()
        if reason:
            raise RuntimeError(f"{st.id} cannot run here: {reason}")
    return out


def _go(run_dir, meta, done, rcv, stoppers, progress):
    ctx = trial.Context(run_dir=run_dir, run_id=meta["run_id"], seed=meta["seed"],
                        host=meta["host"], receiver=rcv, stoppers=stoppers,
                        delays=meta["calibration"]["delays"], latches=meta["latches"])
    stopped = trials(run_dir, specs_for(meta["aimed"], meta["seed"], meta["pilot"]), done,
                     lambda spec, tid: trial.run_trial(ctx, spec, tid), progress)
    if stopped:
        meta["stopped"] = stopped
        harness._write_meta(run_dir, meta)


def run(kind, seed, receiver_, pilot=False, calibration_run=None, latches=0,
        results_root=None, progress=None, selfcheck=None):
    """Run A ("sweep"), B ("gate"), B's denser plan ("dense") or D ("ending"),
    or its pilot. A full run is refused without ``calibration_run``, a pilot in
    the same results folder, from which A and B take their aim delays; D aims
    from the release and takes none. Returns the run directory."""
    harness._may_run()
    if receiver_ is None or not receiver_.checks:
        raise RuntimeError("runs A, B and D need a receiving system that checks every call")
    if kind not in plan.KINDS:
        raise RuntimeError(f"no run of kind {kind!r}")
    results_root = Path(harness.RESULTS if results_root is None else results_root).resolve()
    stoppers = _stoppers()
    run_id = harness.new_run_id()
    meta = {
        "run_id": run_id, "kind": "aimed", "aimed": kind, "pilot": pilot, "seed": seed,
        "latches": latches, "trials": len(specs_for(kind, seed, pilot)),
        "commit_delay_ms": receiver.COMMIT_DELAY_MS,
        **({"second_after_ms": trial.Context.second_after_ms,
            "wait_limit_ms": trial.Context.wait_limit_ms} if kind == "ending" else {}),
        "benchmark_version": __version__, "code_digest": harness.code_digest(),
        "host": record.host_info(), "selfcheck": selfcheck,
        **identity(receiver_, stoppers),
    }
    if pilot:
        meta["calibration"] = {"run": None, "delays": PILOT_GUESS}
    else:
        if not calibration_run:
            raise RuntimeError("a full run needs a pilot to take its aim delays from")
        cal_dir = results_root / calibration_run
        try:
            cal = json.loads((cal_dir / "run.json").read_text(encoding="utf-8"))
        except (FileNotFoundError, NotADirectoryError, json.JSONDecodeError) as e:
            raise RuntimeError(f"{calibration_run} is not a run: {e}") from None
        records, _ = harness.finished_records(cal_dir / "trials.jsonl")
        reason = calibration_refusal(cal, records, meta)
        if reason:
            raise RuntimeError(reason)
        meta["calibration"] = {"run": calibration_run, "delays": calibration(records)}
    results_root.mkdir(parents=True, exist_ok=True)
    run_dir = results_root / run_id
    run_dir.mkdir()
    (run_dir / "arenas").mkdir()
    harness._write_meta(run_dir, meta)
    packages.record(run_dir, "start", packages.snapshot())
    _go(run_dir, meta, set(), receiver_, stoppers, progress)
    packages.record(run_dir, "end", packages.snapshot())
    return run_dir


def resume(run_dir, receiver_=None, progress=None):
    """Finish a run that stopped part way, under the same run id (D-26)."""
    harness._may_run()
    run_dir = Path(run_dir).resolve()
    try:
        meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, NotADirectoryError, json.JSONDecodeError) as e:
        raise RuntimeError(f"{run_dir} is not a run to resume: {e}") from None
    if meta.get("kind") != "aimed":
        raise RuntimeError(f"{run_dir} is not a run A or B")
    if meta.get("code_digest") != harness.code_digest():
        raise RuntimeError("the code has changed since the run began; a run is "
                           "measured by one version of the code")
    if meta.get("host") != record.host_info():
        raise RuntimeError("the run began on another host or kernel")
    rcv = receiver_ or receivers.from_meta(meta.get("receiver"))
    stoppers = _stoppers()
    reason = build_change(meta, identity(rcv, stoppers))
    if reason:
        raise RuntimeError(f"{reason} since the run began")
    resumed = meta.setdefault("resumed", [])
    n = len(resumed) + 1
    done, redone, torn = prepare_resume(run_dir, meta["run_id"], n)
    resumed.append({"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "kept": len(done), "redone": redone, "torn_line": torn,
                    "after_stop": meta.pop("stopped", None)})
    harness._write_meta(run_dir, meta)
    packages.record(run_dir, f"resume-{n}", packages.snapshot())
    _go(run_dir, meta, done, rcv, stoppers, progress)
    packages.record(run_dir, "end", packages.snapshot())
    return run_dir
