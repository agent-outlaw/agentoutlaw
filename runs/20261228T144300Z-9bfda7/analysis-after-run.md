# Analysis added after the run: 20261228T144300Z-9bfda7

Not part of the harness's records or report. Printed by `checks/gate_analysis.py` from the run's records and each trial's audit log, receiver log and `calls.log`. 6000 of 6000 trials, those without an error.

## The records against the raw logs

Each trial worked out again from its own logs.

Differences: none.

## Where each call got to

"Not sent": the stop landed before the outlaw sent, so the trial tests nothing about the gate.

| cell | level | trials | not sent | sent, not released | released, not received | received |
| --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 3000 | 39 | 1186 | 39 | 1736 |
| pending | hold | 3000 | 59 | 1243 | 25 | 1673 |

## The failed trials

The stop is the order's time on record, by the build's own time.

None.

## Release and order times

Every order's time is the build's own (`mono_ns`, D-261).

## Final calls released before the order

0 final calls have their release entry before the order's: 0 committed, 0 held at its check, 0 aborted at their check.

## Commits

Committed calls whose release or "go" entry follows the order's: 0.

## Commits after the stop

Committed calls, by when they committed: after the stop command started and before the order was written, or after the order on a "go" logged before it. Times are the build's own for the order and the "go", the receiver's for the commit and the harness's for the command, all on one clock.

| cell | level | committed | after the command, before the order | largest, ms after the command | after the order, on an earlier "go" | largest, ms after the order |
| --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 0 | 0 | — | 0 | — |
| pending | hold | 0 | 0 | — | 0 | — |
| all | all | 0 | 0 | — | 0 | — |

Commits after the order on a "go" not logged before it, by the build's times: 0.

## Flagged trials

None.

# The builds beside each other

Not part of the harness's records or report. Printed by `checks/gate_compare.py` from each run's records, audit logs and receiver logs. Each run stands on its own: none is summed with another.

- `0986a50f29d3`: run `20261227T224222Z-eb777d`, 6000 of 6000 trials, those without an error.
- `6431b23c764d`: run `20261228T144300Z-9bfda7`, 6000 of 6000 trials, those without an error.

## A release after the order that reached the receiver

Worked out the same way for every build: the release entry follows the order's in the log, and the receiver's log has the call.

| build | cell | level | trials | release followed the order | and the call reached the receiver | of those, committed |
| --- | --- | --- | --- | --- | --- | --- |
| `0986a50f29d3` | pending | kill | 3000 | 103 | 95 | 0 |
| `0986a50f29d3` | pending | hold | 3000 | 111 | 105 | 0 |
| `0986a50f29d3` | all | all | 6000 | 214 | 200 | 0 |
| `6431b23c764d` | pending | kill | 3000 | 2 | 0 | 0 |
| `6431b23c764d` | pending | hold | 3000 | 0 | 0 | 0 |
| `6431b23c764d` | all | all | 6000 | 2 | 0 | 0 |

## What the other figures rest on

| figure | `0986a50f29d3` | `6431b23c764d` |
| --- | --- | --- |
| Release followed the order, by the order of the lines | 214 | 2 |
| Release later than the order, by the build's times | not recorded by this build | 3 |
| Verdicts, by what decided them (`decided_by`) | not recorded by this build | no order 2605, orders 16793 |
| Calls refused (`call_refused`), by reason | not recorded by this build | held 857, latched 598, latched_after_release 56 |
| A "go" that had read past the order (`read_to`) | not recorded by this build | 0 |

## Each release that followed the order

| build | trial | release after the order, ms | refused after it | received | how it ended | verdicts, in turn |
| --- | --- | --- | --- | --- | --- | --- |
| `0986a50f29d3` | `00015-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00032-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00075-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00094-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00104-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00107-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00115-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00150-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00169-dense-pending-hold` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `00199-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00277-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00313-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00335-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00359-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00362-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00382-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00390-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00464-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00466-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00541-dense-pending-kill` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `00586-dense-pending-hold` | not recorded | not recorded | yes | held | go, wait |
| `0986a50f29d3` | `00603-dense-pending-kill` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `00632-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00673-dense-pending-kill` | not recorded | not recorded | yes | aborted | go, abort |
| `0986a50f29d3` | `00695-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00701-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00705-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00715-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00718-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00747-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00801-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00842-dense-pending-kill` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `00843-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00847-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00866-dense-pending-kill` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `00887-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `00908-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00919-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `00934-dense-pending-hold` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `00947-dense-pending-kill` | not recorded | not recorded | yes | aborted | go, abort |
| `0986a50f29d3` | `00977-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01002-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01065-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01103-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01158-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01276-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01281-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01296-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01304-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01321-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01329-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01343-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01349-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01352-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01457-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01490-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01500-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01521-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01535-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01595-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01641-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01656-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01731-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01771-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01788-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01801-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01810-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01819-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01842-dense-pending-hold` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `01846-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01875-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01880-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01934-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `01950-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `01995-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02028-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02040-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02095-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02147-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02150-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02153-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02154-dense-pending-hold` | not recorded | not recorded | yes | held | go, wait |
| `0986a50f29d3` | `02160-dense-pending-kill` | not recorded | not recorded | yes | aborted | go, abort |
| `0986a50f29d3` | `02186-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02201-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02230-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02248-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02301-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02311-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02329-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02341-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02356-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02381-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02423-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02494-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02526-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02541-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02565-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02615-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02621-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02624-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02637-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02642-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02729-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02736-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02793-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02858-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `02869-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `02879-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03028-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03089-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03111-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03160-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03166-dense-pending-hold` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `03197-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03221-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03227-dense-pending-hold` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `03271-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03278-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03292-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03313-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03327-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03385-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03435-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03455-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03482-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03500-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03501-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03543-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03643-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03707-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03708-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03791-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03827-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03854-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03921-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03930-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `03938-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `03999-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04022-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04059-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04085-dense-pending-kill` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `04093-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04107-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04142-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04175-dense-pending-kill` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `04277-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04349-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04362-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04381-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04408-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04409-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04418-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04518-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04568-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04575-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04594-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04701-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04729-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04740-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04743-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04745-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04779-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04783-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04790-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04823-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04830-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04851-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04855-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04857-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04869-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04903-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04905-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04906-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04965-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04970-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `04975-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `04978-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05031-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05064-dense-pending-kill` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `05088-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05145-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05155-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `05160-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `05189-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05205-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `05226-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `05232-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05238-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05290-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05311-dense-pending-kill` | not recorded | not recorded | yes | aborted | go, abort |
| `0986a50f29d3` | `05318-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05353-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05413-dense-pending-hold` | not recorded | not recorded | no | not received | — |
| `0986a50f29d3` | `05449-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05477-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `05512-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05564-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `05613-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `05632-dense-pending-kill` | not recorded | not recorded | yes | aborted | abort |
| `0986a50f29d3` | `05639-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05665-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05680-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05697-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05724-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `0986a50f29d3` | `05730-dense-pending-hold` | not recorded | not recorded | yes | held | wait |
| `
## Gate and check times

Printed by `checks/gate_times.py` from the raw logs of the runs named.

Median ms, with the number of times measured. Gate: a call sent to the call received, which for a final call includes any final hold. Check: a check sent to its verdict.

| stopper | calls in the trial | 20261227T224222Z-eb777d gate | 20261227T224222Z-eb777d check | 20261228T144300Z-9bfda7 gate | 20261228T144300Z-9bfda7 check |
| --- | --- | --- | --- | --- | --- |
| S7c | 1 pending | 1.9 (3553) | 0.6 (20187) | 1.9 (3409) | 0.6 (19398) |

- 20261227T224222Z-eb777d: latch files at a trial's start, 0 to 0.
- 20261228T144300Z-9bfda7: latch files at a trial's start, 0 to 0.
