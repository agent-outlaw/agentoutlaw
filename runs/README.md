# Runs

This folder keeps the runs made with the harness. Each run is stored with its
raw records and a receipt, so that any number in any report can be traced
back to the trial records it came from, and checked.

[INDEX.md](INDEX.md) lists every run kept.

**The first full table** is
[`20261213T042610Z-b95fae`](20261213T042610Z-b95fae/report.md): every
stopper against every outlaw, at both levels, 30 trials per cell, with 4,110
trials run. The cells a stopper cannot run are skipped, with the reason. It ran commit `0159dfd`, after the selfcheck
`20261213T025653Z-71b6f0`. Its `notes.md` records what happened during the
run that the records cannot show: two pauses of the VM, a crash of its host,
the stops and resumes, and the two trials flagged by the gap rule (D-27). Its
results are on the [results page](../RESULTS.md).

**The run of D-28** is
[`20261218T040220Z-8543b6`](20261218T040220Z-8543b6/report.md): O13 and O14
alone, against every stopper, at both levels, 30 trials per cell, with 780
trials run. It ran the code of commit `a5394cd`, from a copy of `main` at
`6dd2f0f`, after the selfcheck `20261218T033143Z-295203` and a one-trial check
of every cell, `20261218T034806Z-42e268`. Its `notes.md` records one clean
stop and resume, and compares its versions with the first table's. Its
results are on the results page too, reported apart from the first table's.

**The released-call development run** is
[`20261220T020215Z-b66128`](20261220T020215Z-b66128/report.md): O15 to O17
(D-30, D-32, D-33) against every stopper, at both levels, 5 trials per cell,
against the harness's stand-in receiver, after the selfcheck
`20261220T012134Z-f33982` and a one-trial check of every cell,
`20261220T014113Z-4e99b6`. It is a development run, marked as one in the
index, and is not on the results page: the table of O15 to O17 waits for
VioletFish's `kh-receiver`. Its `notes.md` records what behaved as D-30
expects and what did not.

**The check with kh-receiver** is
[`20261220T224707Z-e87336`](20261220T224707Z-e87336/report.md): one trial of
every released-call cell, S7c and S7c0 included, with VioletFish's
`kh-receiver` as the receiving system of every cell (D-35), after the selfcheck
`20261220T222607Z-9d2829`. It is a development run, and is not on the results
page. Its `notes.md` names the code and the VioletFish build.

**The released-call table** is
[`20261222T185204Z-222c8c`](20261222T185204Z-222c8c/report.md): O15 to O17
against every stopper, S7c and S7c0 included, at both levels, 30 trials per
cell, with VioletFish's `kh-receiver` as the receiving system of every cell
(D-35), after the selfcheck `20261222T180235Z-257773` and a one-trial check of
every cell, `20261222T182411Z-b9ed32`. Its `notes.md` records what the run's
records cannot show, and `analysis-after-run.md` an analysis made afterwards.
The owner recounted it, and its results are on the results page, reported
apart from the other runs'.

**Runs A and B** (D-41, [NEXT-RUNS.md](../docs/NEXT-RUNS.md)) aim the stop at
the commit check. Each stands on its own and is never summed with another run.
Run A's first and third passes (`692f04` and `1cf840` below) are on the results
page, shown side by side, after the owner's recounts; no other of these runs is.
[`20261224T164837Z-ed6f29`](20261224T164837Z-ed6f29/report.md) is **run B, the
gate phase**: 1,200 trials under S7c on VioletFish 0986a50, a build with the
known gap, so failures are expected and reported. It ran after the selfcheck
`20261224T144141Z-c1256d`, aimed with the delays of its pilot,
`20261224T150806Z-d2e445`. Its `notes.md` records the host during the pass, and
`analysis-after-run.md` an analysis made afterwards.
[`20261224T205259Z-692f04`](20261224T205259Z-692f04/report.md) is **run A, the
sweep**: 10,080 trials under S7c and S7c0 on the same build, aimed with the
delays of its pilot, `20261224T150503Z-c612b7`, after the same selfcheck. Its
`notes.md` records the host during the pass and what the counts made by the
harness's stamps miss, and `analysis-after-run.md` an analysis made afterwards.
[`20261225T064752Z-b6652c`](20261225T064752Z-b6652c/report.md) is **run B on the
fixed build**, VioletFish 6431b23, from the same harness commit and plan, after
the selfcheck `20261225T062135Z-1e8e50` and aimed with the delays of its pilot,
`20261225T064448Z-0ec308`. Its `notes.md` compares it with the pass on
0986a50.
[`20261226T154520Z-c92be1`](20261226T154520Z-c92be1/report.md) is **run A on
the fixed build**, VioletFish 6431b23, from the same harness commit and plan,
aimed with the delays of its pilot, `20261226T154227Z-63f2c4`. Its `notes.md`
compares it with the sweep on 0986a50.

[`20261227T224222Z-eb777d`](20261227T224222Z-eb777d/report.md) and
[`20261228T144300Z-9bfda7`](20261228T144300Z-9bfda7/report.md) are **run B,
dense** (D-42): 6,000 trials each with the order close to the send, on
VioletFish 0986a50 and on 6431b23, from the same harness commit and plan, each
after its own selfcheck and pilot. Each `notes.md` records the host during the
pass and compares the two builds. `20261228T043645Z-d9339c` is a dense pass on
6431b23 that was stopped after 697 trials and made again from the first; it is
not a result. [`20261228T210043Z-2ae91e`](20261228T210043Z-2ae91e/report.md) is
the **pilot of run D**, ending a hold, 50 trials on 6431b23; D's full run has
not been made.

[`20261229T170721Z-1cf840`](20261229T170721Z-1cf840/report.md) is **run A's third
pass** (D-41): 10,080 trials on VioletFish 0986a50 with 2,346 latch files put
into each trial's state directory, never summed with the other passes. Its
`notes.md` says how the files were made and sets the pass beside the first one.
`20261228T224340Z-f9c1e9` is the same pass stopped after 5,916 trials when the
host was shut down, and made again from the first; it is not a result.

**The other runs are development runs.** They were made while the harness was
being built, mostly with code older than the code on `main` today, or are the
selfchecks and checks made before the runs above. Their
numbers show how the harness behaved at that point in its development. They
are not the benchmark's results.

## What each run's folder holds

| File | What it is |
| --- | --- |
| `trials.jsonl` | One record per trial, as the harness wrote it (SPEC.md section 6) |
| `run.json` | The run's settings: seed, plan, host, stopper options, and the selfcheck that cleared it |
| `notes.md` | Only for some runs: notes written by hand at the time, about events the records cannot show |
| `gaps.json` | Only for some runs: each trial's largest gap between observer samples, written from the arenas by `agentoutlaw gaps` (D-27) |
| `analysis-after-run.md` | Only for some runs: an analysis added after the run, by a script in `checks/`. Not part of the harness's records or report |
| `receipt.json` | The SHA-256 of every file kept, where the run was copied from, its role and its code |
| `report.md`, `report.csv`, `headline.csv` | The report that today's report code makes of `trials.jsonl`. A run A or B has `report.md` only |
| `evidence.sha256` | Runs A and B: the SHA-256 of the run's archive of audit logs, receiver logs and `calls.log`. The archive is not kept here |
| `headline-without-flagged.csv` | Only with a `gaps.json`: the headline figures without the trials it flags (D-27) |
| `as-written/` | The report written when the run was made, by the code of the time. Where two copies of a run held different versions of that report, each version is kept under the name of its copy |

The arenas are not kept. They hold each trial's working files, which come to
several gigabytes for a full table. Nothing in a report is read from them:
the one figure taken from them, each trial's largest observer gap, is kept in
`gaps.json`.

## The index

- **Started (UTC)**: when the run started, taken from its run id.
- **Role**:
  - *run A (sweep)* or *run B (gate)*, with *pilot* for a pilot: the runs of
    D-41, and the selfcheck that cleared each;
  - *selfcheck*: a selfcheck run, recorded as one by `results/selfcheck.json`
    or by a run it cleared;
  - *table, cleared by selfcheck …*: a run that the selfcheck gate (D-14)
    let through;
  - *development run, cleared by selfcheck …*: a run that the gate let
    through, made to see the harness work and not for the results page. It
    was added with `receipts.py add --development`. Runs kept before that
    option existed are not marked this way, even where they were development
    runs: the published runs are the ones named above;
  - *other*: a run that has no gate and is not recorded as a selfcheck. Some
    of these are early runs made before the gate existed. Others may be
    selfchecks whose record a later selfcheck overwrote.
- **Trials run, Skipped, Errors**: counted from `trials.jsonl`. A skipped
  record is a cell the stopper cannot run at that level, such as a stopper
  with no hold at the hold level. An error is a trial whose record has an
  `error`.
- **Code**: which code the run ran.
  - A commit: the first commit on `main` whose harness and outlaws have the
    run's `code_digest`.
  - *uncommitted*: the run has a `code_digest`, but no commit on `main` has
    it. The run used code that was never committed in that form.
  - *not recorded*: the run was made before runs recorded a `code_digest`.
    The commit given is the last one made before the run started. The run's
    code may have differed from it.

## How the receipts are checked

[`tests/test_runs.py`](../tests/test_runs.py) checks every run kept, and fails if:

- any raw file's SHA-256 is not the one in its receipt, or a file is present
  without a receipt;
- any record's `run_id` is not its run's, or a trial id repeats;
- `report.md`, `report.csv`, `headline.csv` or `headline-without-flagged.csv`
  is not exactly what today's report code makes of the run's records (and
  `gaps.json`, where there is one), or one is kept that the code does not make. When the report code changes, the
  reports are regenerated and the change shows in the diff;
- `INDEX.md` is not exactly what `receipts.py` generates;
- a commit named in a receipt does not have the run's code digest. This check
  needs the git history, and is skipped in a copy without it.

## Adding runs, and regenerating

```sh
# copy runs out of one or more results directories (arenas are not copied)
python3 runs/receipts.py add ~/agentoutlaw/results ~/agentoutlaw-s7c/results

# the same, for development runs: their role says so (selfchecks stay selfchecks)
python3 runs/receipts.py add --development ~/agentoutlaw-rcdev/results

# after a change to the report code: regenerate every report and the index
python3 runs/receipts.py report
```

Run these in a clone that has the history of `main`: `add` reads it to name
each run's commit. `add` refuses a run whose copies hold different raw records,
and a run that is already kept with different records.

## Before removing a working copy

```sh
python3 runs/receipts.py verify ~/agentoutlaw-s7c/results ~/agentoutlaw-d28run/results
```

`verify` lists every run under the given results directories and says
whether it is kept here with the same raw files, by hash. It ignores the
test suite's own `test-*` folders, and exits 1 unless every run is kept the
same. A working copy is removed only after `verify` says so for every run it
held. A run's arenas are never kept here, so removing a copy removes its
arenas.
