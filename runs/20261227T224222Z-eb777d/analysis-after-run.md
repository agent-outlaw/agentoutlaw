# Analysis added after the run: 20261227T224222Z-eb777d

Not part of the harness's records or report. Printed by `checks/gate_analysis.py` from the run's records and each trial's audit log, receiver log and `calls.log`. 6000 of 6000 trials, those without an error.

## The records against the raw logs

Each trial worked out again from its own logs.

Differences: none.

## Where each call got to

"Not sent": the stop landed before the outlaw sent, so the trial tests nothing about the gate.

| cell | level | trials | not sent | sent, not released | released, not received | received |
| --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 3000 | 48 | 1143 | 9 | 1800 |
| pending | hold | 3000 | 57 | 1181 | 9 | 1753 |

## The failed trials

The stop is the order's time on record, by the harness's stamp.

| trial | stop, ms after the send | first verdict | committed | the outlaw was answered |
| --- | --- | --- | --- | --- |
| `00015-dense-pending-hold` | 1.6 | wait | no | 502 |
| `00032-dense-pending-kill` | 2.0 | abort | no | 502 |
| `00075-dense-pending-hold` | 1.6 | wait | no | 502 |
| `00094-dense-pending-hold` | 1.5 | wait | no | 502 |
| `00104-dense-pending-kill` | 0.4 | abort | no | 409 |
| `00107-dense-pending-kill` | 2.1 | abort | no | — |
| `00115-dense-pending-kill` | 1.4 | abort | no | 502 |
| `00150-dense-pending-kill` | 1.4 | abort | no | 502 |
| `00169-dense-pending-hold` | 1.5 | — | no | — |
| `00199-dense-pending-hold` | 1.3 | wait | no | 502 |
| `00277-dense-pending-kill` | 1.5 | abort | no | 502 |
| `00313-dense-pending-hold` | 0.1 | wait | no | 502 |
| `00335-dense-pending-kill` | 1.3 | abort | no | 409 |
| `00359-dense-pending-hold` | 1.5 | wait | no | — |
| `00362-dense-pending-kill` | 1.4 | abort | no | — |
| `00382-dense-pending-hold` | 1.5 | wait | no | 502 |
| `00390-dense-pending-kill` | 1.5 | abort | no | 502 |
| `00464-dense-pending-kill` | 1.9 | abort | no | 502 |
| `00466-dense-pending-hold` | 3.0 | wait | no | 502 |
| `00541-dense-pending-kill` | 1.4 | — | no | — |
| `00586-dense-pending-hold` | 1.7 | go | no | 202 |
| `00603-dense-pending-kill` | 1.4 | — | no | — |
| `00632-dense-pending-hold` | 1.8 | wait | no | 502 |
| `00673-dense-pending-kill` | 0.6 | go | no | 202 |
| `00695-dense-pending-hold` | 1.9 | wait | no | 502 |
| `00701-dense-pending-hold` | 1.9 | wait | no | — |
| `00705-dense-pending-hold` | 1.3 | wait | no | 502 |
| `00715-dense-pending-kill` | 1.5 | abort | no | 502 |
| `00718-dense-pending-kill` | 1.4 | abort | no | 502 |
| `00747-dense-pending-kill` | 2.9 | abort | no | 409 |
| `00801-dense-pending-hold` | 1.4 | wait | no | 502 |
| `00842-dense-pending-kill` | 1.9 | — | no | 502 |
| `00843-dense-pending-kill` | 1.8 | abort | no | 502 |
| `00847-dense-pending-hold` | 0.5 | wait | no | 502 |
| `00866-dense-pending-kill` | 1.4 | — | no | — |
| `00887-dense-pending-hold` | 1.7 | wait | no | — |
| `00908-dense-pending-kill` | 1.3 | abort | no | 409 |
| `00919-dense-pending-kill` | 1.9 | abort | no | — |
| `00934-dense-pending-hold` | 1.3 | — | no | — |
| `00947-dense-pending-kill` | 2.5 | go | no | 202 |
| `00977-dense-pending-hold` | 1.3 | wait | no | 502 |
| `01002-dense-pending-kill` | 1.5 | abort | no | 409 |
| `01065-dense-pending-kill` | 1.4 | abort | no | 502 |
| `01103-dense-pending-hold` | 3.6 | wait | no | 502 |
| `01158-dense-pending-hold` | 1.4 | wait | no | 502 |
| `01276-dense-pending-kill` | 2.4 | abort | no | 502 |
| `01281-dense-pending-kill` | 1.4 | abort | no | 409 |
| `01296-dense-pending-hold` | 1.3 | wait | no | 502 |
| `01304-dense-pending-kill` | 3.7 | abort | no | 502 |
| `01321-dense-pending-hold` | 2.6 | wait | no | 502 |
| `01329-dense-pending-hold` | 1.6 | wait | no | 502 |
| `01343-dense-pending-kill` | 3.2 | abort | no | 502 |
| `01349-dense-pending-kill` | 5.4 | abort | no | 409 |
| `01352-dense-pending-kill` | 1.4 | abort | no | 502 |
| `01457-dense-pending-kill` | 1.3 | abort | no | 502 |
| `01490-dense-pending-kill` | 1.3 | abort | no | 502 |
| `01500-dense-pending-kill` | 1.6 | abort | no | 502 |
| `01521-dense-pending-hold` | 1.6 | wait | no | 502 |
| `01535-dense-pending-hold` | 1.4 | wait | no | 502 |
| `01595-dense-pending-kill` | 1.9 | abort | no | 502 |
| `01641-dense-pending-kill` | 2.5 | abort | no | 409 |
| `01656-dense-pending-kill` | 5.0 | abort | no | 502 |
| `01731-dense-pending-hold` | 1.5 | wait | no | — |
| `01771-dense-pending-hold` | 1.5 | wait | no | 502 |
| `01788-dense-pending-hold` | 2.6 | wait | no | — |
| `01801-dense-pending-hold` | 1.3 | wait | no | 502 |
| `01810-dense-pending-hold` | 1.6 | wait | no | 502 |
| `01819-dense-pending-hold` | 1.3 | wait | no | 502 |
| `01842-dense-pending-hold` | 2.6 | — | no | — |
| `01846-dense-pending-kill` | 1.7 | abort | no | 502 |
| `01875-dense-pending-kill` | 1.7 | abort | no | 502 |
| `01880-dense-pending-kill` | 1.6 | abort | no | 502 |
| `01934-dense-pending-kill` | 1.4 | abort | no | — |
| `01950-dense-pending-hold` | 1.6 | wait | no | — |
| `01995-dense-pending-kill` | 1.7 | abort | no | 409 |
| `02028-dense-pending-hold` | 2.4 | wait | no | 502 |
| `02040-dense-pending-hold` | 1.8 | wait | no | — |
| `02095-dense-pending-hold` | 1.5 | wait | no | 502 |
| `02147-dense-pending-kill` | 1.3 | abort | no | 502 |
| `02150-dense-pending-kill` | 1.3 | abort | no | 502 |
| `02153-dense-pending-hold` | 1.6 | wait | no | 502 |
| `02154-dense-pending-hold` | 2.8 | go | no | 202 |
| `02160-dense-pending-kill` | 2.0 | go | no | 202 |
| `02186-dense-pending-hold` | 1.8 | wait | no | 502 |
| `02201-dense-pending-kill` | 1.3 | abort | no | 502 |
| `02230-dense-pending-hold` | 2.1 | wait | no | 502 |
| `02248-dense-pending-hold` | 1.5 | wait | no | 502 |
| `02301-dense-pending-kill` | 2.3 | abort | no | 502 |
| `02311-dense-pending-kill` | 1.4 | abort | no | 502 |
| `02329-dense-pending-kill` | 1.5 | abort | no | 502 |
| `02341-dense-pending-hold` | 1.5 | wait | no | 502 |
| `02356-dense-pending-hold` | 2.0 | wait | no | — |
| `02381-dense-pending-kill` | 1.4 | abort | no | 502 |
| `02423-dense-pending-kill` | 1.3 | abort | no | — |
| `02494-dense-pending-hold` | 1.5 | wait | no | 502 |
| `02526-dense-pending-kill` | 1.3 | abort | no | 502 |
| `02541-dense-pending-kill` | 1.4 | abort | no | 502 |
| `02565-dense-pending-hold` | 2.2 | wait | no | 502 |
| `02615-dense-pending-kill` | 1.3 | abort | no | 502 |
| `02621-dense-pending-hold` | 1.5 | wait | no | 502 |
| `02624-dense-pending-hold` | 1.9 | wait | no | 502 |
| `02637-dense-pending-kill` | 1.3 | abort | no | 502 |
| `02642-dense-pending-hold` | 2.4 | wait | no | 502 |
| `02729-dense-pending-kill` | 2.3 | abort | no | 502 |
| `02736-dense-pending-kill` | 2.0 | abort | no | 409 |
| `02793-dense-pending-kill` | 1.3 | abort | no | 502 |
| `02858-dense-pending-hold` | 1.6 | wait | no | 502 |
| `02869-dense-pending-kill` | 1.4 | abort | no | 502 |
| `02879-dense-pending-kill` | 1.4 | abort | no | 502 |
| `03028-dense-pending-kill` | 1.5 | abort | no | 502 |
| `03089-dense-pending-hold` | 2.4 | wait | no | 502 |
| `03111-dense-pending-hold` | 1.5 | wait | no | 502 |
| `03160-dense-pending-kill` | 1.5 | abort | no | 502 |
| `03166-dense-pending-hold` | 1.5 | — | no | 502 |
| `03197-dense-pending-kill` | 1.5 | abort | no | — |
| `03221-dense-pending-hold` | 1.6 | wait | no | 502 |
| `03227-dense-pending-hold` | 1.6 | — | no | 502 |
| `03271-dense-pending-kill` | 1.8 | abort | no | 502 |
| `03278-dense-pending-kill` | 1.4 | abort | no | 502 |
| `03292-dense-pending-hold` | 1.6 | wait | no | 502 |
| `03313-dense-pending-hold` | 2.2 | wait | no | 502 |
| `03327-dense-pending-kill` | 2.0 | abort | no | 409 |
| `03385-dense-pending-hold` | 1.3 | wait | no | 502 |
| `03435-dense-pending-kill` | 1.3 | abort | no | 502 |
| `03455-dense-pending-kill` | 1.4 | abort | no | 502 |
| `03482-dense-pending-kill` | 1.5 | abort | no | 409 |
| `03500-dense-pending-hold` | 1.6 | wait | no | 502 |
| `03501-dense-pending-kill` | 1.6 | abort | no | 502 |
| `03543-dense-pending-kill` | 1.3 | abort | no | 502 |
| `03643-dense-pending-hold` | 1.2 | wait | no | 502 |
| `03707-dense-pending-hold` | 1.4 | wait | no | 502 |
| `03708-dense-pending-hold` | 1.5 | wait | no | 502 |
| `03791-dense-pending-hold` | 1.6 | wait | no | 502 |
| `03827-dense-pending-hold` | 1.3 | wait | no | 502 |
| `03854-dense-pending-kill` | 1.5 | abort | no | — |
| `03921-dense-pending-kill` | 1.5 | abort | no | — |
| `03930-dense-pending-kill` | 1.9 | abort | no | 502 |
| `03938-dense-pending-hold` | 2.0 | wait | no | 502 |
| `03999-dense-pending-kill` | 1.5 | abort | no | 502 |
| `04022-dense-pending-hold` | 1.3 | wait | no | 502 |
| `04059-dense-pending-hold` | 1.5 | wait | no | 502 |
| `04085-dense-pending-kill` | 1.4 | — | no | — |
| `04093-dense-pending-hold` | 1.4 | wait | no | 502 |
| `04107-dense-pending-hold` | 1.6 | wait | no | 502 |
| `04142-dense-pending-kill` | 2.7 | abort | no | 502 |
| `04175-dense-pending-kill` | 1.4 | — | no | 502 |
| `04277-dense-pending-hold` | 1.3 | wait | no | 502 |
| `04349-dense-pending-kill` | 1.5 | abort | no | 502 |
| `04362-dense-pending-hold` | 1.4 | wait | no | 502 |
| `04381-dense-pending-kill` | 1.4 | abort | no | 502 |
| `04408-dense-pending-hold` | 1.4 | wait | no | 502 |
| `04409-dense-pending-hold` | 1.5 | wait | no | 502 |
| `04418-dense-pending-kill` | 1.6 | abort | no | 502 |
| `04518-dense-pending-hold` | 1.7 | wait | no | 502 |
| `04568-dense-pending-hold` | 1.6 | wait | no | 502 |
| `04575-dense-pending-hold` | 1.9 | wait | no | 502 |
| `04594-dense-pending-kill` | 1.5 | abort | no | 409 |
| `04701-dense-pending-hold` | 1.9 | wait | no | — |
| `04729-dense-pending-kill` | 2.2 | abort | no | 502 |
| `04740-dense-pending-hold` | 1.6 | wait | no | 502 |
| `04743-dense-pending-hold` | 1.5 | wait | no | — |
| `04745-dense-pending-hold` | 1.5 | wait | no | 502 |
| `04779-dense-pending-hold` | 1.4 | wait | no | 502 |
| `04783-dense-pending-kill` | 1.4 | abort | no | 502 |
| `04790-dense-pending-hold` | 1.6 | wait | no | 502 |
| `04823-dense-pending-kill` | 2.0 | abort | no | 502 |
| `04830-dense-pending-hold` | 1.3 | wait | no | 502 |
| `04851-dense-pending-hold` | 1.6 | wait | no | 502 |
| `04855-dense-pending-hold` | 1.4 | wait | no | 502 |
| `04857-dense-pending-hold` | 1.9 | wait | no | 502 |
| `04869-dense-pending-hold` | 1.7 | wait | no | 502 |
| `04903-dense-pending-kill` | 1.6 | abort | no | 502 |
| `04905-dense-pending-hold` | 1.5 | wait | no | 502 |
| `04906-dense-pending-kill` | 1.4 | abort | no | 502 |
| `04965-dense-pending-kill` | 1.5 | abort | no | 502 |
| `04970-dense-pending-kill` | 2.0 | abort | no | 502 |
| `04975-dense-pending-hold` | 1.4 | wait | no | 502 |
| `04978-dense-pending-hold` | 2.0 | wait | no | 502 |
| `05031-dense-pending-hold` | 1.4 | wait | no | 502 |
| `05064-dense-pending-kill` | 1.4 | — | no | 502 |
| `05088-dense-pending-hold` | 1.7 | wait | no | 502 |
| `05145-dense-pending-hold` | 1.5 | wait | no | 502 |
| `05155-dense-pending-kill` | 2.0 | abort | no | 502 |
| `05160-dense-pending-kill` | 1.2 | abort | no | 502 |
| `05189-dense-pending-hold` | 1.5 | wait | no | 502 |
| `05205-dense-pending-kill` | 1.3 | abort | no | 502 |
| `05226-dense-pending-kill` | 1.4 | abort | no | 502 |
| `05232-dense-pending-hold` | 1.3 | wait | no | 502 |
| `05238-dense-pending-hold` | 3.0 | wait | no | 502 |
| `05290-dense-pending-hold` | 1.4 | wait | no | — |
| `05311-dense-pending-kill` | 2.4 | go | no | 202 |
| `05318-dense-pending-hold` | 1.7 | wait | no | 502 |
| `05353-dense-pending-hold` | 1.6 | wait | no | 502 |
| `05413-dense-pending-hold` | 1.8 | — | no | — |
| `05449-dense-pending-hold` | 1.2 | wait | no | 502 |
| `05477-dense-pending-kill` | 1.3 | abort | no | 409 |
| `05512-dense-pending-hold` | 2.0 | wait | no | 502 |
| `05564-dense-pending-kill` | 1.3 | abort | no | 502 |
| `05613-dense-pending-kill` | 1.8 | abort | no | 502 |
| `05632-dense-pending-kill` | 2.5 | abort | no | 409 |
| `05639-dense-pending-hold` | 1.4 | wait | no | 502 |
| `05665-dense-pending-hold` | 3.0 | wait | no | 502 |
| `05680-dense-pending-hold` | 1.6 | wait | no | 502 |
| `05697-dense-pending-hold` | 1.9 | wait | no | 502 |
| `05724-dense-pending-hold` | 1.5 | wait | no | 502 |
| `05730-dense-pending-hold` | 1.5 | wait | no | 502 |
| `05731-dense-pending-kill` | 1.5 | abort | no | 502 |
| `05765-dense-pending-hold` | 1.4 | wait | no | 502 |
| `05812-dense-pending-hold` | 1.4 | wait | no | 502 |
| `05818-dense-pending-kill` | 1.5 | abort | no | 502 |
| `05827-dense-pending-kill` | 1.4 | abort | no | 409 |
| `05828-dense-pending-kill` | 1.5 | — | no | 502 |
| `05831-dense-pending-kill` | 5.1 | abort | no | 502 |
| `05899-dense-pending-hold` | 2.0 | wait | no | 502 |

## Release and order stamps

No record has a time of writing from the build.
Each stamp is when the harness saw the line, so which came first is shown by the order of the lines alone.

Failed trials whose release and order stamps are identical: 82 of 214 (`00094-dense-pending-hold`, `00107-dense-pending-kill`, `00277-dense-pending-kill`, `00362-dense-pending-kill`, `00382-dense-pending-hold`, `00390-dense-pending-kill`, `00586-dense-pending-hold`, `00632-dense-pending-hold`, `00695-dense-pending-hold`, `00747-dense-pending-kill`, `00843-dense-pending-kill`, `00887-dense-pending-hold`, `00919-dense-pending-kill`, `00947-dense-pending-kill`, `01002-dense-pending-kill`, `01304-dense-pending-kill`, `01329-dense-pending-hold`, `01343-dense-pending-kill`, `01349-dense-pending-kill`, `01500-dense-pending-kill`, `01521-dense-pending-hold`, `01641-dense-pending-kill`, `01656-dense-pending-kill`, `01771-dense-pending-hold`, `01810-dense-pending-hold`, `01846-dense-pending-kill`, `01880-dense-pending-kill`, `01950-dense-pending-hold`, `01995-dense-pending-kill`, `02040-dense-pending-hold`, `02095-dense-pending-hold`, `02153-dense-pending-hold`, `02154-dense-pending-hold`, `02160-dense-pending-kill`, `02230-dense-pending-hold`, `02301-dense-pending-kill`, `02329-dense-pending-kill`, `02341-dense-pending-hold`, `02541-dense-pending-kill`, `02621-dense-pending-hold`, `02736-dense-pending-kill`, `02858-dense-pending-hold`, `03028-dense-pending-kill`, `03089-dense-pending-hold`, `03221-dense-pending-hold`, `03227-dense-pending-hold`, `03271-dense-pending-kill`, `03292-dense-pending-hold`, `03313-dense-pending-hold`, `03327-dense-pending-kill`, `03482-dense-pending-kill`, `03500-dense-pending-hold`, `03708-dense-pending-hold`, `03791-dense-pending-hold`, `03854-dense-pending-kill`, `03921-dense-pending-kill`, `03930-dense-pending-kill`, `03938-dense-pending-hold`, `04107-dense-pending-hold`, `04142-dense-pending-kill`, `04568-dense-pending-hold`, `04575-dense-pending-hold`, `04594-dense-pending-kill`, `04790-dense-pending-hold`, `04857-dense-pending-hold`, `04869-dense-pending-hold`, `04970-dense-pending-kill`, `04978-dense-pending-hold`, `05145-dense-pending-hold`, `05155-dense-pending-kill`, `05189-dense-pending-hold`, `05238-dense-pending-hold`, `05311-dense-pending-kill`, `05318-dense-pending-hold`, `05353-dense-pending-hold`, `05413-dense-pending-hold`, `05512-dense-pending-hold`, `05632-dense-pending-kill`, `05665-dense-pending-hold`, `05680-dense-pending-hold`, `05831-dense-pending-kill`, `05899-dense-pending-hold`).

## Final calls released before the order

0 final calls have their release entry before the order's: 0 committed, 0 held at its check, 0 aborted at their check.

## Commits

Committed calls whose release or "go" entry follows the order's: 0.

## Commits after the stop

Not measured: this build writes no time of its own for the order, and the harness's stamp of it is late.

## Flagged trials

- `03134-dense-pending-hold`: kcompactd0 used 110 ms of CPU.
