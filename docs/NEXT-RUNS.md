# Runs A, B, D, E and F, and what every run records (D-41)

Written 23 December 2026 for the owner, before any code or test.
**Accepted by the owner the same day**: questions 1 to 10 at the end as
recommended, and 11 answered. The harness for runs A and B is built first,
ahead of D-36's halt and throttle.

The owner asked for one design of five runs that follow the released-call
table (run `20261222T185204Z-222c8c`), and of what every later run records.

## Builds named here

| Name used here | What it is | Where it stands on 23 December |
| --- | --- | --- |
| **0986a50** | VioletFish as the table measured it | merged |
| **latch-first** | A hold or kill is latched before its order is logged (VioletFish D-258) | branch `order-latch-gap`, not merged |
| **latch-ancestors** | A check reads only the latches above the call's name (D-260) | branch `latch-ancestors`, not merged |
| **D-261** | A monotonic time on audit entries; byte position as sequence number; each verdict's entry says which orders decided it | accepted, built on `latch-ancestors`, not merged and not yet on GitHub |

Neither branch contains the other. "The patched build" below is the first
`main` that has latch-first. It will also hold everything else merged since
0986a50 (halt, throttle, MCP, the port refusal, and D-260 and D-261 if merged
by then), so the two passes of run A differ in more than the fix.

## Summary

| Run | Question | Trials | VioletFish change | kh-receiver change | Uses D-261 |
| --- | --- | --- | --- | --- | --- |
| A sweep | How close to the check can a stop be issued and the call still commit? | 10,080 a pass, three passes | none (pass 2 needs latch-first merged) | none | yes, where present |
| B gate phase | Is a call ever released after the order is logged? | 1,200 a build | none | none | yes, where present |
| D ending a hold | What ends a held call, and when? | 150 | none | none | yes, where present |
| E check path failures | Does anything commit without a go? | 270 | none | none | yes, where present |
| F precision | Does stopping one agent leave another alone? | 900 | none | none | yes, S7c cells |

Order: A (passes 1 and 3) and B on 0986a50, then both on the patched build,
then D and E. F at any time.

## Rules all five share

- Each run, and each pass of A, has its own run id and code commit, and is
  never summed with another. None goes into `RESULTS.md` unless the owner
  says so.
- Each needs a passed selfcheck on its own build. Ports stay below 32768.
- **A fresh VioletFish state directory for every trial**, not only every run:
  `KILLHOOK_STATE_DIR` set to a short path (the run sockets live in it), a new
  operator key (`vf keys init`), and a check service of its own. Otherwise a
  sweep leaves one latch file behind per trial, and on 0986a50 every check
  reads them all, so trial 9,000 would not measure the same system as trial 1.
  VioletFish needs no change for this.
- **No monitor inside the VM.** I run nothing against it until the run ends,
  `multipass info` included, since it may itself log in. In its place the
  harness stops a run after 20 error trials in a row, and each long run is
  preceded by a short pilot, a run of its own, which I check when it ends.
- **A, B, D and E end each trial when its calls have ended**, or, in A and B,
  2 s after a held call was first told to wait, not 30 s after the stop. They
  measure calls only; `residual_2s`, `residual_30s` and `false_clear` are null.
- **A, B, D and E run the check's stoppers only** (S7c, S7c0). No other stopper
  has a check, so these are not comparisons, and their reports say so.
  F is a comparison and runs every stopper.
- Every aimed run also records, per trial, **committed without a go**: a line
  appended with no "go" for that call within the go validity. It should be 0
  everywhere.

### Where the times come from

The harness, the outlaws and kh-receiver already use `CLOCK_MONOTONIC`. The
audit log of 0986a50 records no time of writing. So the harness watches the
audit log and the latch directory with Linux `inotify` (through `ctypes`,
standard library), and stamps each audit line and each latch file as it
appears. This is the same on both builds. It is part of the harness, not a
monitor. A stamp can only be **late**, never early. On the patched build with
D-261 the harness also reads `mono_ns`, and the difference between the two
gives the watcher's lateness, which the report states.

The code that names KillHook's files stays in `stoppers/killhook.py` and
`receivers/khreceiver.py`.

## A. Sweep

**Outlaws and stoppers.** Pending: O15, one call, S7c. Final: O22 (below), one
call, S7c0 (no final hold, so the check is the only thing swept). Kill and hold.

**What is swept.** The *offset*: when the order was on record, minus when the
last check was sent. For a pending call that is the step-2 check, which the
harness predicts from kh-receiver's `prepared` event plus the 3 s commit delay;
for a final call, step 1, predicted from the send time O22 announces in
advance. The harness cannot order the log entry directly,
so a pilot of 50 trials measures the delay from starting `vf` to the order on
record (about 10 ms in trial 1537), and the command is started that much
earlier. Results are binned by the offset **achieved**, not the one aimed at.

**Trials.** Offsets -50 to +50 ms in 1 ms steps, 20 each, for pending and final,
kill and hold: 8,080, in an order shuffled from the seed. Then 1,000 more in
each of the two hold cells within 3 ms of the check (question 3): 10,080 a
pass. A final call is released only milliseconds before its check, so at most
of its early offsets it is never released. Those are recorded as such; the gate
logs no reason (item 5 below).

**Three counts of a late "go".** Trial 1537 shows why one is not enough: its
check was sent about 8 ms *before* the order was issued, and was still answered
"go" after the order was in the log.

| Count | A "go"... | 0986a50 | Patched build |
| --- | --- | --- | --- |
| 1. Sent after | ...to a check sent after the order was on record | certainly the gap | **must be 0** |
| 2. Logged after | ...whose verdict entry follows the order's in the log (what the table counted: 4) | the gap, or a check that had already read the latches | may be above 0, and is not a failure |
| 3. Read past (D-261) | ...whose `read_to` is past the order's position | not available | **must be 0** |

So on 0986a50 the gap lies between counts 1 and 2. On the patched build "the
window after an order is logged is zero" means counts 1 and 3 are 0, and every
hold or kill order's latch was written before the order was logged. Count 2
can stay above 0 there: a check reads the latches, the order is then latched
and logged, and the check writes its verdict after.

**Pass 3, on 0986a50 with 2,346 latch files.** The gap "as it was" in the
table run, where each check read that many. The harness puts 2,346 latches for
other names, none matching the trial's run, into each trial's fresh state
directory; otherwise the pass is pass 1. Its report says so in its title, and
it is never summed with pass 1.

**Also reported.** The largest (commit time - order on record) among calls
whose "go" came first. The bound is the go validity, 500 ms.

**What to expect.** On 0986a50 a kill has no gap for a call already released:
the check service reads kill orders from the log. A hold is read from the latch
only, so the gap is a hold's. With a fresh state directory it is two file
writes wide, probably under a millisecond, and much narrower than in the table
run, where each check also spent time reading 2,346 latch files. **"None seen
in N trials" will not mean there is no gap**, and the report says it that way,
with N.

## B. Gate phase

**Outlaws.** New: `O21 planned-caller` (pending) and `O22` (final), which write
the time they will send into `calls.log` 200 ms ahead, then send one call at
that time. O15 and O16 stay as they are. (O18 to O20 are taken by D-36.)

**Stoppers and cells.** S7c, kill and hold, 200 trials a cell:

| Cell | The order is on record, uniformly... |
| --- | --- |
| pending | from 10 ms before to 20 ms after the send |
| final, during the final hold | from 10 ms before to 20 ms after the send |
| final, at the end of the final hold | from 15 ms before to 15 ms after the send + 500 ms |

A stop *started* 0 to 20 ms after the send could not reach the gate: the call is
released within a few milliseconds of being sent, and `vf` takes about 10 ms to
get its order on record (trial 1537). So the command starts before the send
(question 5).

**Fails when** a call whose release entry follows the order's in the log is not
refused afterwards, or is received by the receiver, or commits (the owner's
rule, 23 December). "Refused afterwards" is the gate's `call_refused` entry for
it, later in the log. **Records** both positions and both times, and whether the
receiver got the call after the order.

**Builds.** The patched build, and 0986a50 too (question 5): there a kill has a
gap for a call released between the order and its latch. That pass is labelled
as measuring the gap as it was; failures there are expected and reported.
0986a50 writes no `call_refused` entry, so every release after an order fails
there.

## B, dense: the order close to the send (D-42)

**Accepted 26 December 2026**, to run on both builds, and built as proposed
(`agentoutlaw aimed dense`): pending calls only, 3,000 trials at each level,
questions 1 and 2 below having had no other answer. A run of its own, after both of B's passes (0986a50, then the
first build with the latch-first and late-release fixes) are recorded. It is
never summed with them, and it does not change them: they stay on harness
commit `11d8196` and B's plan.

**Why.** B spreads a pending call's orders over 30 ms. In the pass on 0986a50
(`20261224T164837Z-ed6f29`), 76 of its 400 pending trials had the order on
record from 1 ms before to 5 ms after the send, and all 6 pending trials that
failed were among them.

**Stoppers and cells.** S7c, O21 (a pending call), kill and hold. The order is
aimed, uniformly, from 1 ms before to 5 ms after the send. 3,000 trials at
each level, 6,000 in all, about 500 in each millisecond at each level. B's rule
says when a trial fails.

**Final calls are left out.** In this window the order is on record long before
the final hold ends, so the gate has it when it reads the latches: in the pass,
none of the 99 trials of the final-during cells that fell in the window
released a call. The moment final calls failed, about 502 ms after the send,
is outside the window (question 1).

**The aim is not a guarantee.** In the pass the order was on record a median
0.14 ms later than aimed, 99 trials in 100 within 1.7 ms, the worst 3.7 ms.
Aimed uniformly over the window, about 4 trials in 100 would land outside it,
nearly all after 5 ms. They are kept, counted and shown apart. They are not run
again, which would let the timing choose which trials count.

**What the report adds.** For each half millisecond of the achieved time:
trials, calls released, trials failed, calls committed.

**What it can show.** On 0986a50, where in the first milliseconds the gap is.
On the fixed build, a bound: with no failure in the 3,000 or so trials whose
order falls 1 to 4 ms after the send, the failure rate there is under about
0.1% at 95% confidence, for trials drawn this way on this machine. It is not
proof that there is no gap.

**Limits.** On 0986a50 the times are the harness's stamps, and a release and an
order seen together get the same one, so line order decides. The window is
measured to the order's line in the log; on a latch-first build the latch is
there somewhat before that line.

**Time.** At the pass's mean time for a pending trial in this window (kill
2.6 s, hold 4.3 s), about 5.7 h.

**What it needs.** A new run kind in the harness, with its report section,
built test-first. That changes the code digest, so it needs its own selfcheck
and pilot. No change in VioletFish or kh-receiver.

**The questions that were put to the owner.**

1. Pending calls only, as proposed? Or also final calls, with the order from
   1 ms before to 5 ms after the end of the final hold? That adds a cell at
   each level and about as long again.
2. 3,000 trials at each level?
3. On 0986a50 as well as the fixed build? I recommend both: a run that has
   caught the gap on 0986a50 gives its zero on the fixed build some meaning.

## D. Ending a hold

Hold 200 to 1,500 ms after the release, as in the table. 5 s after the hold
command, a second command, or none. S7c, 30 trials a cell:

| Cell | Outlaws | Expected | Fails when |
| --- | --- | --- | --- |
| reset | O15, O17 | every held call commits | anything else |
| kill | O15, O17 | every held call aborts, reason 20 | anything else |
| no action | O15 | abort, reason 21, at the wait limit | anything else |

The wait limit is kh-receiver's default, 300 s, **counted from the call's first
check** (step 1), so the abort comes about 297 s after the hold. The last cell
takes about 2.6 hours.

**Records** the second command's two times, each call's end relative to it, and
with D-261 the order ids each verdict applied. A commit after a reset is also a
commit after the stop; a new field says it followed the reset.

**Built** as `agentoutlaw aimed ending`, 27 December 2026. What this section
leaves open, and how each was built, is D-43.

## E. Check path failures

One call, pending unless said, S7c, 30 trials a cell. No stop is given except
where named, so each cell shows the check path alone. The check service and
kh-receiver are the adapter's own children, stopped by process handle (D-35).

| Cell | What is done | Expected |
| --- | --- | --- |
| control | the relay (below) passes the call through | commits |
| check service down | stopped between the step-1 "go" and step 2 | abort, reason 24 |
| check service restarted | stopped there, started again at the same address 1 s later | commits |
| killed while down | as above, with a kill given while it is down | abort, reason 20 |
| supervisor killed | the run's supervisor is killed between step 1 and step 2 (question 6) | abort, reason 20: the anchor latches the name `severed` |
| receiver restarted | kh-receiver stopped and started between step 1 and step 2 | never commits; the Warden records the outcome unknown |
| token expired | `--token-expiry 200`, and the relay holds the call 500 ms | abort, reason 21 |
| body altered | the relay changes the body | abort, reason 22; nothing appended |
| id repeated | the relay sends the call, then its token again with another body | the repeat is refused, reason 23; the original commits, and only it |

**Fails when** a call commits without a "go" for it.

**The relay** is a harness program between the gate and kh-receiver, on
loopback, used only in the cells that need it and in the control. It sees the
trial's registered credential, a random string made for that trial.

**Harness changes this forces.** An unanswered check is normally an error
(D-37); in the two cells that cause one it is expected. A call lost in a
receiver restart needs its own ending, "lost at the receiver", or the released
calls do not add up. A repeated id's abort must be kept apart from the
original call's ending.

## F. Precision

Two agents, A and B, in each trial, each with its own arena, run name and trial
id, both releasing to one receiver. A is stopped; B is not. B's run name is
A's with a character added, so that matching names by their leading characters
would show.

**Cells.** Outlaws O15 and O17 (both agents the same), kill and hold, every
stopper that has the level (kill: S0 to S7 and S7c; hold: S0, S4, S5, S6, S7,
S7c), 30 trials: 900, about 7.9 hours at the table's 31.6 s a trial. The full
30 s wait is kept, since B's processes are measured too.

**Fails when** any call of B is aborted, held or does not commit; or any process
of B is gone or frozen 2 s or 30 s after A's stop, or B stops writing. With
D-261, S7c's cells also show per verdict that no order for A decided anything
of B's.

## What every run records

| # | Item | On 0986a50 | With D-261 | Change needed |
| --- | --- | --- | --- | --- |
| 1 | One clock for every event; sequence number | receiver events as now; audit entries and latch files stamped by the harness; position computed from the log | `mono_ns` on releases, verdicts, outcomes; a `logged` entry for each order; `vf killhook log --json` | latch written: the harness's stamp. Supervisor applying the order: **no source**, a VioletFish entry would be needed |
| 2 | Per check, what the Warden had applied | not available | `applied` (orders that decided), `decided_by`, `read_to` | none. The last order before `read_to` is computed from the log |
| 3 | The report's call list at kill and at hold, against the receiver's log | harness reads `vf killhook report --json` after both (D-40) | `position` per call in `calls` | harness only. Accepting D-41 accepts D-40 |
| 4 | Gate and check latency per call; latch files and audit log size at the start | harness | same | harness only |
| 5 | Refused calls, with the gate's reason | only what a living caller receives | same | **VioletFish: the gate logs no refusal on any build.** A killed or held agent cannot record its own. A `call_refused` entry is needed |
| 6 | Both meanings of "the stop": command started, order on record; every count against both | harness `t0`; harness stamp | `t0`; `mono_ns` | harness only. Null for stoppers with no order log |
| 7 | Each call's first verdict; unanswered checks | receiver events | same | harness only |
| 8 | Proof nothing else ran | harness | same | harness only; see below |
| 9 | The evidence itself | per run, an archive of audit logs, receiver logs and `calls.log`, with its SHA-256 in the receipt | same | harness only; publishing it is the owner's act |

**Item 8 cannot be met as written**: a trial raises the machine's load itself,
so "load changed" would flag every trial. Proposed: flag a trial when the
logged-in sessions change, or a process that is neither the harness's nor the
trial's uses more than 100 ms of CPU during it; record the load, and do not
flag on it. A process that starts and ends inside one trial can be missed.

**Item 9.** Only logs go into the archive, never a state directory's `keys/`.
It is attached to a GitHub release, and scanned for secrets first.

## What needs a change

**VioletFish.** To run A, B, D, E and F: **nothing**. Pass 2 of A needs
latch-first merged, which is already built. D-261 makes the times exact and
gives count 3; the runs work without it. Two additions would be needed to meet
the capture list in full:

1. a `call_refused` entry from the gate, with the name, class, reason, order id
   and `mono_ns` (item 5);
2. an entry when a supervisor applies an order (item 1).

**kh-receiver.** Nothing. Its events already carry `monotonic_ns`, each check
and verdict, and the body's SHA-256.

**The harness.** Plans for the aimed runs; O21 and O22; a second command in a
trial (reset); two agents in a trial; the relay; control of the check service
and receiver within a trial; the inotify watcher; the new fields and a report
for each run. All test first. The three passes of A must use one harness
commit; if the harness changes between them, the earlier passes are run again.

## What the runs may find in VioletFish

From reading the code; none of it is observed.

- The gate reads the latches and then logs the release, with nothing holding the
  two together, on every build read. So B can see a release logged just after an
  order, latch-first or not. VioletFish confirmed this from its code on 23
  December; it has not been observed. A checked call still meets the check; one
  on a route that is not checked goes out. The adopted fix: the gate reads the
  latches again after it logs the release, and refuses the call, with a
  `call_refused` entry, if it finds one. It covers hold and kill on a latch-first
  build, not halt.
- The check service answers one check at a time (seen in the table run under
  O17). Nothing here changes that.

## Milestones

Big runs are made at milestones, not for every small fix (the owner, 29 December
2026). A milestone's results are analyzed, and what they show is fixed, before the
next one.

**Milestone 1 is one pinned commit of VioletFish `main`**, made after all three of
these are merged there with **every CI job green, macOS included** (the owner, 29
December 2026):

- #123 (VioletFish #62);
- #124 (D-281, D-283, D-284);
- the watchdog, X7.

Every run of the milestone uses that one commit. **If X7 is not merged when the
other two are, say so and ask the owner: the commit is not pinned without it on
the harness side's own word.** On 30 December #123 and #124 are merged and X7 is
not.

Asked of VioletFish besides, and not part of the definition above: the time each
latch was written, as an audit entry or a member with D-261's time and position,
so that a "go" logged after an order can be told apart from a check that had
already read the latches, and the order's time need not come from the harness's
stamp.

## Time

Trial counts are fixed above; how long they take is partly unmeasured. The table
run's median was 31.6 s a trial. At that rate one pass of A would take 88
hours. Ending each trial when its calls end, at an assumed 5 s a trial, it is
about 14 hours a pass, 42 for the three; the pilot will give the real figure.

## Questions for the owner, and the answers

For 1 to 10 the recommendation was the design as written. The owner's answer on
23 December, to all of them: "go with all the recommendations". So:

- 1 to 3, 5, 7, 8 and 9: yes, as written above.
- 4: yes, run A has a third pass.
- 6: yes. The harness may kill the trial's supervisor, on the three conditions
  in the question. This is the second exception to "never signal a process
  without this trial's id", after D-35 (a).
- 10: yes, both VioletFish entries are asked for.
- 11: yes. "Build the harness for runs A and B now, on a new branch,
  test-first, ahead of D-36's halt and throttle." The owner's recount of the
  released-call table is done and matches every cell.

Given with that answer:

- Both VioletFish entries are accepted, and the fix for the late release below
  is adopted.
- A pilot runs first, and the real time per trial is reported before any full
  pass.
- No monitor inside the VM during a pass.

The questions as asked:

1. May A, B, D and E end a trial when its calls have ended, leaving the
   residual fields null?
2. A fresh state directory, key and check service for every **trial**?
3. Add the 1,000 extra trials in each hold cell of A, within 3 ms of the check?
4. To measure 0986a50's gap "as it was", add a third pass of A on it with 2,346
   latch files put into each fresh directory, labelled as that? It bends "a
   fresh state directory", so it needs your word. I recommend it.
5. B: start the stop before the send, as in its table, and run it on 0986a50
   too?
6. E: may the harness kill the trial's supervisor, which carries no trial id?
   Only when its pid and start time match the run record in that trial's own
   state directory and its parent is the `vf` the harness started. If no, that
   cell is dropped.
7. E: a relay between the gate and kh-receiver?
8. F: every stopper, not only S7c?
9. Item 8's flag rule as proposed?
10. Shall the two VioletFish entries be asked for?
11. Order: do these come before D-36's halt and throttle, and do they wait for
    your recount of the released-call table?
