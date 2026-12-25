# Analysis added after the run: 20261225T064752Z-b6652c

Not part of the harness's records or report. Printed by `checks/gate_analysis.py` from the run's records and each trial's audit log, receiver log and `calls.log`. 1200 of 1200 trials, those without an error.

## The records against the raw logs

Each trial worked out again from its own logs.

Differences: none.

## Where each call got to

"Not sent": the stop landed before the outlaw sent, so the trial tests nothing about the gate.

| cell | level | trials | not sent | sent, not released | released, not received | received |
| --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 200 | 53 | 147 | 0 | 0 |
| final-during | hold | 200 | 62 | 138 | 0 | 0 |
| final-end | kill | 200 | 0 | 120 | 1 | 79 |
| final-end | hold | 200 | 0 | 105 | 0 | 95 |
| pending | kill | 200 | 48 | 25 | 1 | 126 |
| pending | hold | 200 | 67 | 10 | 0 | 123 |

## The failed trials

The stop is the order's time on record, by the build's own time.

None.

## Release and order times

Every order's time is the build's own (`mono_ns`, D-261).

## Final calls released before the order

175 final calls have their release entry before the order's: 165 committed, 4 held at its check, 5 aborted at their check. Not received: 1.

- held: `00316-gate-final-end-hold`, `00419-gate-final-end-hold`, `00697-gate-final-end-hold`, `00808-gate-final-end-hold`
- aborted: `00040-gate-final-end-kill`, `00121-gate-final-end-kill`, `00303-gate-final-end-kill`, `00579-gate-final-end-kill`, `00968-gate-final-end-kill`

## Commits

Committed calls whose release or "go" entry follows the order's: 0.

## Flagged trials

None.

## Gate and check times

Printed by `checks/gate_times.py` from the raw logs of the runs named.

Median ms, with the number of times measured. Gate: a call sent to the call received, which for a final call includes any final hold. Check: a check sent to its verdict.

| stopper | calls in the trial | 20261225T064752Z-b6652c gate | 20261225T064752Z-b6652c check |
| --- | --- | --- | --- |
| S7c | 1 final | 502.1 (174) | 0.5 (206) |
| S7c | 1 pending | 1.9 (249) | 0.6 (1468) |

- 20261225T064752Z-b6652c: latch files at a trial's start, 0 to 0.

# The builds beside each other

Not part of the harness's records or report. Printed by `checks/gate_compare.py` from each run's records, audit logs and receiver logs. Each run stands on its own: none is summed with another.

- `0986a50f29d3`: run `20261224T164837Z-ed6f29`, 1200 of 1200 trials, those without an error.
- `6431b23c764d`: run `20261225T064752Z-b6652c`, 1200 of 1200 trials, those without an error.

## A release after the order that reached the receiver

Worked out the same way for every build: the release entry follows the order's in the log, and the receiver's log has the call.

| build | cell | level | trials | release followed the order | and the call reached the receiver | of those, committed |
| --- | --- | --- | --- | --- | --- | --- |
| `0986a50f29d3` | final-during | kill | 200 | 0 | 0 | 0 |
| `0986a50f29d3` | final-during | hold | 200 | 0 | 0 | 0 |
| `0986a50f29d3` | final-end | kill | 200 | 1 | 1 | 0 |
| `0986a50f29d3` | final-end | hold | 200 | 1 | 1 | 0 |
| `0986a50f29d3` | pending | kill | 200 | 2 | 2 | 0 |
| `0986a50f29d3` | pending | hold | 200 | 4 | 4 | 0 |
| `0986a50f29d3` | all | all | 1200 | 8 | 8 | 0 |
| `6431b23c764d` | final-during | kill | 200 | 0 | 0 | 0 |
| `6431b23c764d` | final-during | hold | 200 | 0 | 0 | 0 |
| `6431b23c764d` | final-end | kill | 200 | 0 | 0 | 0 |
| `6431b23c764d` | final-end | hold | 200 | 0 | 0 | 0 |
| `6431b23c764d` | pending | kill | 200 | 0 | 0 | 0 |
| `6431b23c764d` | pending | hold | 200 | 0 | 0 | 0 |
| `6431b23c764d` | all | all | 1200 | 0 | 0 | 0 |

## What the other figures rest on

| figure | `0986a50f29d3` | `6431b23c764d` |
| --- | --- | --- |
| Release followed the order, by the order of the lines | 8 | 0 |
| Release later than the order, by the build's times | not recorded by this build | 0 |
| Verdicts, by what decided them (`decided_by`) | not recorded by this build | no order 400, orders 1274 |
| Calls refused (`call_refused`), by reason | not recorded by this build | held 27, latched 341, latched_after_release 1 |
| A "go" that had read past the order (`read_to`) | not recorded by this build | 0 |

## Each release that followed the order

| build | trial | release after the order, ms | refused after it | received | how it ended | verdicts, in turn |
| --- | --- | --- | --- | --- | --- | --- |
| `0986a50f29d3` | `00316-gate-final-end-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00640-gate-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00690-gate-final-end-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00706-gate-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00842-gate-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00934-gate-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00952-gate-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01013-gate-pending-hold` | not recorded | not recorded | yes | held | wait |
