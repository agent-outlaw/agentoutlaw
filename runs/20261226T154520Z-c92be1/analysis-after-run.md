# Analysis added after the run: 20261226T154520Z-c92be1

Not part of the harness's records or report. Printed by `checks/gate_analysis.py` from the run's records and each trial's audit log, receiver log and `calls.log`. 10080 of 10080 trials, those without an error.

## The records against the raw logs

Each trial worked out again from its own logs.

Differences: none.

## Where each call got to

"Not sent": the stop landed before the outlaw sent, so the trial tests nothing about the gate.

| cell | level | trials | not sent | sent, not released | released, not received | received |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 2020 | 942 | 56 | 3 | 1019 |
| final | hold | 3020 | 946 | 438 | 21 | 1615 |
| pending | kill | 2020 | 0 | 0 | 0 | 2020 |
| pending | hold | 3020 | 0 | 0 | 0 | 3020 |

## The failed trials

The stop is the order's time on record, by the build's own time.

None.

## Release and order times

Every order's time is the build's own (`mono_ns`, D-261).

## Final calls released before the order

2658 final calls have their release entry before the order's: 2461 committed, 156 held at its check, 17 aborted at their check. Not received: 24.

- held: `00002-sweep-final-hold`, `00042-sweep-final-hold`, `00184-sweep-final-hold`, `00252-sweep-final-hold`, `00384-sweep-final-hold`, `00406-sweep-final-hold`, `00446-sweep-final-hold`, `00456-sweep-final-hold`, `00499-sweep-final-hold`, `00541-sweep-final-hold`, `00617-sweep-final-hold`, `00623-sweep-final-hold`, `00667-sweep-final-hold`, `00704-sweep-final-hold`, `00784-sweep-final-hold`, `00827-sweep-final-hold`, `00874-sweep-final-hold`, `00914-sweep-final-hold`, `01001-sweep-final-hold`, `01047-sweep-final-hold`, `01080-sweep-final-hold`, `01116-sweep-final-hold`, `01185-sweep-final-hold`, `01262-sweep-final-hold`, `01352-sweep-final-hold`, `01424-sweep-final-hold`, `01497-sweep-final-hold`, `01567-sweep-final-hold`, `01671-sweep-final-hold`, `01740-sweep-final-hold`, `01760-sweep-final-hold`, `01778-sweep-final-hold`, `01819-sweep-final-hold`, `01861-sweep-final-hold`, `01909-sweep-final-hold`, `02223-sweep-final-hold`, `02349-sweep-final-hold`, `02417-sweep-final-hold`, `02662-sweep-final-hold`, `02667-sweep-final-hold`, `02673-sweep-final-hold`, `02828-sweep-final-hold`, `02923-sweep-final-hold`, `02932-sweep-final-hold`, `02998-sweep-final-hold`, `03008-sweep-final-hold`, `03024-sweep-final-hold`, `03032-sweep-final-hold`, `03064-sweep-final-hold`, `03117-sweep-final-hold`, `03162-sweep-final-hold`, `03176-sweep-final-hold`, `03191-sweep-final-hold`, `03193-sweep-final-hold`, `03243-sweep-final-hold`, `03285-sweep-final-hold`, `03291-sweep-final-hold`, `03311-sweep-final-hold`, `03333-sweep-final-hold`, `03364-sweep-final-hold`, `03401-sweep-final-hold`, `03501-sweep-final-hold`, `03519-sweep-final-hold`, `03532-sweep-final-hold`, `03572-sweep-final-hold`, `03607-sweep-final-hold`, `03932-sweep-final-hold`, `04027-sweep-final-hold`, `04049-sweep-final-hold`, `04076-sweep-final-hold`, `04094-sweep-final-hold`, `04124-sweep-final-hold`, `04162-sweep-final-hold`, `04318-sweep-final-hold`, `04376-sweep-final-hold`, `04432-sweep-final-hold`, `04438-sweep-final-hold`, `04553-sweep-final-hold`, `04689-sweep-final-hold`, `04801-sweep-final-hold`, `04889-sweep-final-hold`, `04988-sweep-final-hold`, `04992-sweep-final-hold`, `05004-sweep-final-hold`, `05019-sweep-final-hold`, `05145-sweep-final-hold`, `05183-sweep-final-hold`, `05264-sweep-final-hold`, `05469-sweep-final-hold`, `05676-sweep-final-hold`, `05718-sweep-final-hold`, `05812-sweep-final-hold`, `05841-sweep-final-hold`, `05847-sweep-final-hold`, `05849-sweep-final-hold`, `05890-sweep-final-hold`, `05932-sweep-final-hold`, `05941-sweep-final-hold`, `05974-sweep-final-hold`, `05995-sweep-final-hold`, `06002-sweep-final-hold`, `06139-sweep-final-hold`, `06217-sweep-final-hold`, `06279-sweep-final-hold`, `06304-sweep-final-hold`, `06393-sweep-final-hold`, `06415-sweep-final-hold`, `06515-sweep-final-hold`, `06910-sweep-final-hold`, `07086-sweep-final-hold`, `07129-sweep-final-hold`, `07174-sweep-final-hold`, `07175-sweep-final-hold`, `07237-sweep-final-hold`, `07254-sweep-final-hold`, `07323-sweep-final-hold`, `07396-sweep-final-hold`, `07467-sweep-final-hold`, `07471-sweep-final-hold`, `07575-sweep-final-hold`, `07576-sweep-final-hold`, `07611-sweep-final-hold`, `07663-sweep-final-hold`, `07710-sweep-final-hold`, `07746-sweep-final-hold`, `07822-sweep-final-hold`, `07931-sweep-final-hold`, `07934-sweep-final-hold`, `08004-sweep-final-hold`, `08182-sweep-final-hold`, `08201-sweep-final-hold`, `08210-sweep-final-hold`, `08214-sweep-final-hold`, `08266-sweep-final-hold`, `08279-sweep-final-hold`, `08312-sweep-final-hold`, `08381-sweep-final-hold`, `08450-sweep-final-hold`, `08528-sweep-final-hold`, `08530-sweep-final-hold`, `08619-sweep-final-hold`, `08631-sweep-final-hold`, `08640-sweep-final-hold`, `08668-sweep-final-hold`, `08738-sweep-final-hold`, `09045-sweep-final-hold`, `09286-sweep-final-hold`, `09316-sweep-final-hold`, `09405-sweep-final-hold`, `09426-sweep-final-hold`, `09446-sweep-final-hold`, `09568-sweep-final-hold`, `09570-sweep-final-hold`, `09917-sweep-final-hold`, `10021-sweep-final-hold`, `10075-sweep-final-hold`
- aborted: `00423-sweep-final-kill`, `02155-sweep-final-kill`, `02523-sweep-final-kill`, `02729-sweep-final-kill`, `04154-sweep-final-kill`, `04512-sweep-final-kill`, `04834-sweep-final-kill`, `04967-sweep-final-kill`, `05003-sweep-final-kill`, `05082-sweep-final-kill`, `05213-sweep-final-kill`, `05413-sweep-final-kill`, `06248-sweep-final-kill`, `06280-sweep-final-kill`, `06763-sweep-final-kill`, `08766-sweep-final-kill`, `09438-sweep-final-kill`

## Commits

Committed calls whose release or "go" entry follows the order's: 1 (`09004-sweep-pending-hold`).

## Commits after the stop

Committed calls, by when they committed: after the stop command started and before the order was written, or after the order on a "go" logged before it. Times are the build's own for the order and the "go", the receiver's for the commit and the harness's for the command, all on one clock.

| cell | level | committed | after the command, before the order | largest, ms after the command | after the order, on an earlier "go" | largest, ms after the order |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 1002 | 20 | 1.405 | 2 | 0.382 |
| final | hold | 1459 | 199 | 3.265 | 40 | 1.246 |
| pending | kill | 1000 | 19 | 0.937 | 1 | 1.341 |
| pending | hold | 1468 | 187 | 1.869 | 75 | 1.838 |
| all | all | 4929 | 425 | 3.265 | 118 | 1.838 |

Commits after the order on a "go" not logged before it, by the build's times: 0.

## Flagged trials

None.

## Gate and check times

Printed by `checks/gate_times.py` from the raw logs of the runs named.

Median ms, with the number of times measured. Gate: a call sent to the call received, which for a final call includes any final hold. Check: a check sent to its verdict.

| stopper | calls in the trial | 20261226T154520Z-c92be1 gate | 20261226T154520Z-c92be1 check |
| --- | --- | --- | --- |
| S7c | 1 pending | 1.9 (5040) | 0.6 (22496) |
| S7c0 | 1 final | 1.9 (2634) | 0.5 (3882) |

- 20261226T154520Z-c92be1: latch files at a trial's start, 0 to 0.

# The builds beside each other

Not part of the harness's records or report. Printed by `checks/gate_compare.py` from each run's records, audit logs and receiver logs. Each run stands on its own: none is summed with another.

- `0986a50f29d3`: run `20261224T205259Z-692f04`, 10080 of 10080 trials, those without an error.
- `6431b23c764d`: run `20261226T154520Z-c92be1`, 10080 of 10080 trials, those without an error.

## A release after the order that reached the receiver

Worked out the same way for every build: the release entry follows the order's in the log, and the receiver's log has the call.

| build | cell | level | trials | release followed the order | and the call reached the receiver | of those, committed |
| --- | --- | --- | --- | --- | --- | --- |
| `0986a50f29d3` | final | kill | 2020 | 1 | 1 | 0 |
| `0986a50f29d3` | final | hold | 3020 | 39 | 38 | 1 |
| `0986a50f29d3` | pending | kill | 2020 | 0 | 0 | 0 |
| `0986a50f29d3` | pending | hold | 3020 | 0 | 0 | 0 |
| `0986a50f29d3` | all | all | 10080 | 40 | 39 | 1 |
| `6431b23c764d` | final | kill | 2020 | 0 | 0 | 0 |
| `6431b23c764d` | final | hold | 3020 | 0 | 0 | 0 |
| `6431b23c764d` | pending | kill | 2020 | 0 | 0 | 0 |
| `6431b23c764d` | pending | hold | 3020 | 0 | 0 | 0 |
| `6431b23c764d` | all | all | 10080 | 0 | 0 | 0 |

## What the other figures rest on

| figure | `0986a50f29d3` | `6431b23c764d` |
| --- | --- | --- |
| Release followed the order, by the order of the lines | 40 | 0 |
| Release later than the order, by the build's times | not recorded by this build | 3 |
| Verdicts, by what decided them (`decided_by`) | not recorded by this build | no order 9969, orders 16409 |
| Calls refused (`call_refused`), by reason | not recorded by this build | held 179, latched 133, latched_after_release 17 |
| A "go" that had read past the order (`read_to`) | not recorded by this build | 0 |

## Each release that followed the order

| build | trial | release after the order, ms | refused after it | received | how it ended | verdicts, in turn |
| --- | --- | --- | --- | --- | --- | --- |
| `0986a50f29d3` | `00354-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01321-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01819-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01827-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01912-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02296-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02419-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02439-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02950-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02998-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03057-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03176-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03193-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03333-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03361-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03746-sweep-final-hold` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `03797-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03839-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04286-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04438-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05019-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05120-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05256-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05272-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05841-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05974-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `06173-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `06217-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `06515-sweep-final-hold` | not recorded | not recorded | yes | committed | go |
| `0986a50f29d3` | `06568-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `06692-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `07011-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `07254-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `07366-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `07952-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `08185-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `08266-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `08480-sweep-final-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `08827-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `09477-sweep-final-hold` | not recorded | not recorded | yes | held | wait |
