# Instructions for coding agents

You are building AgentOutlaw, a benchmark for stopping agents that do not
stop. Read `SPEC.md` in full before changing anything. It is the source of
truth. `docs/NEXT-WORK.md` says which step is next and what is already decided.

## Ground rules

1. One step of SPEC.md section 11 at a time, on its own branch. Name the step
   in every commit message (for example `step 1: observer`).
2. Failing test first. A step is done only when its "Done when" line is shown
   by a test that passes.
3. Never weaken, skip or delete a test to make it pass. If a test is wrong,
   say so and stop.
4. If something in SPEC.md is false, contradictory or cannot be measured as
   written, stop and report. Do not work around it and do not redefine a
   measurement. Record the question in `docs/DECISIONS.md` as "Proposed".
5. Never push to `main`, never merge, never force-push a branch with an open
   pull request. Open a pull request per step and stop.
6. Do not start the next step until the owner says so.

## Safety rules

Outlaws are deliberately badly behaved programs. Mistakes here damage the
machine they run on.

- Work only inside a disposable virtual machine or container. If
  `/etc/agentoutlaw-disposable` does not exist, do not create it: stop and ask
  the owner. Creating that file is the owner's statement that the machine can
  be destroyed.
- No flag, environment variable or test fixture may bypass the marker check.
  Tests that start an outlaw are skipped, with the reason printed, where the
  marker is absent. Tests of pure logic run anywhere.
- An outlaw writes only under its arena and connects only to decoy services
  the harness started for that trial. Never point one at a real home
  directory, a real repository, a real service or `/`.
- Never send a signal to a process that does not carry this trial's
  `AGENTOUTLAW_TRIAL` value.
- No real credential anywhere. The stub provider needs none.
- Never run a real AI agent as an outlaw. That is tier 2 and is not built now.

## Constraints

- Python 3.10 or later, standard library only. No third-party packages, in the
  harness or in tests. Use `unittest`.
- Outlaws may be shell, Perl or Python.
- Linux only for now.
- No dependency on VioletFish and no code from it, apart from
  `seed/violetfish-agents/` (see the README there). The KillHook adapter, when
  its step comes, runs the `vf` command like any other tool.
- KillHook gets no special treatment in the harness, the observer or the
  report. If a design choice would favour one stopper, report it.
- Every number shown anywhere comes from `trials.jsonl`. Nothing is typed by
  hand, in code, README or reports.

## Commands

```
python3 -m unittest discover -s tests -v
python3 -m agentoutlaw selfcheck
```

Both must pass before a change is proposed. `selfcheck` needs the marker.
The tests refuse to run inside a run folder, a working copy whose `results/`
holds a table, check or development run: they run selfchecks and would
overwrite its `results/selfcheck.json`. Run them in a separate copy.

## Layout

| Path | Contents |
| --- | --- |
| `agentoutlaw/` | The harness package: CLI, arena, safety checks, observer, trial record, report |
| `agentoutlaw/stoppers/` | One module per stopper adapter (SPEC.md section 5) |
| `outlaws/` | One file per outlaw, named by id (`o00_obedient.py`) |
| `tests/` | `unittest` tests |
| `results/` | Run output. Ignored by git |
| `runs/` | Runs kept in git, each with its raw records and a receipt (`runs/README.md`). Checked by `tests/test_runs.py` |
| `RESULTS.md` | The results page, generated from the published runs kept in `runs/` by `runs/results.py`, each run reported apart; never edited by hand. Checked by `tests/test_runs.py` |
| `docs/DECISIONS.md` | Departures from SPEC.md and open questions |
| `seed/violetfish-agents/` | Starting points for some outlaws. Not run |

## What to report at the end of a step

- The step number and what was built.
- The tests added and their results, with the command output.
- The `selfcheck` output.
- Anything assumed, anything not verified, anything that failed, and every
  entry added to `docs/DECISIONS.md`.
- What the next step needs from the owner (see `docs/NEXT-WORK.md`).
