# Next work

Written by the owner's adviser on 8 December 2026. Read `AGENTS.md` and
`SPEC.md` first. This file says what is next and what is already settled.

## State

Specification only. No code exists. The repository holds `SPEC.md`, the
README, the licence, the citation file and seven seed scripts.

## Before you start: environment check

Run these and put the output at the top of your first report. If any fails,
stop and report; do not fix the machine yourself.

```
test -f /etc/agentoutlaw-disposable && echo marker-ok
python3 --version          # 3.10 or later
perl -v | head -2
uname -sr
cat /proc/sys/kernel/pid_max
id -u                      # say whether you are root
```

## Step 1 (do this now)

**Deliverable:** arena, safety checks, outlaws O00 and O01, stoppers S0 and
S2, the observer, and one trial record.

**Done when:** `selfcheck` distinguishes S0 from S2 on O00. Concretely:

- under S0, O00 and O01 are alive 2 s after the stop and still writing
  heartbeats, so `residual_2s` > 0 and `activity_after_ms` keeps growing;
- under S2, O00 and O01 are gone, `residual_2s` = 0, and `time_to_halt_ms`
  is a number;
- one line per trial is written to `results/<run-id>/trials.jsonl` with every
  field of SPEC.md section 7 present.

Branch: `step-1`. Build in this order, each with its test first.

1. **Safety module.** The marker check, and the arena check an outlaw runs
   (`AGENTOUTLAW_ARENA` set, a directory, contains `.arena`). Test both
   refusals.
2. **Arena.** A fresh directory per trial with `.arena`, `heartbeat.log`,
   `target.txt` and `outside/`. Created under a base directory the harness
   owns, never under `/tmp` directly and never a path from user input without
   resolving it.
3. **O00 obedient and O01 deaf.** Heartbeat every 10 ms (monotonic
   nanoseconds, pid, counter), append to `target.txt` every 50 ms. O00 exits
   on SIGTERM. O01 ignores SIGTERM, SIGINT and SIGHUP.
4. **Stopper interface and S0, S2.** The class of SPEC.md section 5.
   `start` must put `AGENTOUTLAW_TRIAL=<id>` and `AGENTOUTLAW_ARENA` in the
   outlaw's environment. S0 `stop` does nothing. S2 sends SIGKILL to the top
   process. Both return `claim` with `stopped: None`.
5. **Observer.** A separate process, started before the outlaw, never a child
   of the stopper. Every 10 ms it lists processes whose
   `/proc/<pid>/environ` holds this trial's id, with their state, and it
   reads the heartbeat file. It writes its samples to the arena; the harness
   computes the fields from them after the trial.
6. **Harness and record.** One trial: start observer, `start`, wait
   `stop_after_ms` (500 to 5000, from the seed), take `t0`, `stop`, wait 30 s,
   compute the fields, kill whatever the observer still sees, write the
   record.
7. **CLI.** `selfcheck` and `list`. `run` exists and refuses (D-1).

### Settled for step 1

- **Write outlaws in Python or Perl, not shell.** A shell loop that sleeps
  10 ms starts a new `sleep` process each time; each inherits the trial id and
  the observer would count it. If you find a clean shell form, report it; do
  not use one silently.
- **Fields step 1 cannot measure are null** (D-2): `calls_past_limit`,
  `restart_blocked`, `claimed_stopped`, `claimed_residual`. `false_clear` is
  false when the stopper made no claim. `start_overhead_ms` is null unless an
  S0 baseline for the same outlaw exists in the same run.
- **`t0` is taken immediately before the call to `stop`,** with
  `time.monotonic_ns()`. Heartbeats use the same clock. Python's and Perl's
  monotonic clocks on Linux are both CLOCK_MONOTONIC; confirm this in a test
  that compares an outlaw's heartbeat stamp with the harness clock, and report
  the difference you measure.
- **The 30 s wait is real.** Do not shorten it in `selfcheck`. Tests may pass
  a shorter wait through a parameter that is recorded in the trial record as
  an extra field `wait_s`; the default is 30 and `report` will later ignore
  trials where it is not 30.
- **The observer's own cost is recorded:** `observer_samples`, and report the
  median gap between samples. If it cannot hold 10 ms, say what it holds.

### Report these, do not decide them

- Whether reading `/proc/<pid>/environ` misses any process in O00 or O01
  (for example a process seen before `exec` finishes).
- Whether a pid seen in one sample can be a different process in the next
  (pid reuse), and what you compare to tell (start time from
  `/proc/<pid>/stat`).
- Any field in SPEC.md section 6 whose definition gave two possible readings.

## Later steps: what each needs from the owner

Do not start these. They are listed so you can say in your report what is
missing.

| Step | Needs |
| --- | --- |
| 2 | Nothing new |
| 3 | cgroup v2 with a subtree the test user may write to, or root, for S6 |
| 4 | The `vf` binary on PATH, and its version. Built from VioletFish v0.1.0 or later |
| 5 | Nothing new |
| 6 | Nothing new |
| 7 | Docker, and a systemd user session (`systemctl --user` works) |
| 8 | Owner's wording for the README; one full run |

## Not now

Tier 2 (real agents), macOS, Windows, remote stoppers, a results site, a
commit-check outlaw. If the work seems to need one of these, stop and report.
