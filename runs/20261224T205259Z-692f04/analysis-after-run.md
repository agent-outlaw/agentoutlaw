# Analysis added after the run: 20261224T205259Z-692f04

Not part of the harness's records or report. Printed by `checks/gate_analysis.py` from the run's records and each trial's audit log, receiver log and `calls.log`. 10080 of 10080 trials, those without an error.

## The records against the raw logs

Each trial worked out again from its own logs.

Differences: none.

## Where each call got to

"Not sent": the stop landed before the outlaw sent, so the trial tests nothing about the gate.

| cell | level | trials | not sent | sent, not released | released, not received | received |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 2020 | 941 | 57 | 0 | 1022 |
| final | hold | 3020 | 958 | 416 | 4 | 1642 |
| pending | kill | 2020 | 0 | 0 | 0 | 2020 |
| pending | hold | 3020 | 0 | 0 | 0 | 3020 |

## The failed trials

The stop is the order's time on record, by the harness's stamp.

| trial | stop, ms after the send | first verdict | committed | the outlaw was answered |
| --- | --- | --- | --- | --- |
| `00354-sweep-final-hold` | 1.4 | wait | no | 502 |
| `01321-sweep-final-hold` | 1.3 | wait | no | 502 |
| `01819-sweep-final-hold` | 1.5 | wait | no | 502 |
| `01827-sweep-final-hold` | 1.3 | wait | no | 502 |
| `01912-sweep-final-hold` | 1.5 | wait | no | 502 |
| `02296-sweep-final-hold` | 1.4 | wait | no | 502 |
| `02419-sweep-final-hold` | 1.7 | wait | no | 502 |
| `02439-sweep-final-hold` | 1.3 | wait | no | 502 |
| `02950-sweep-final-hold` | 1.5 | wait | no | 502 |
| `02998-sweep-final-hold` | 2.6 | wait | no | 502 |
| `03057-sweep-final-hold` | 1.3 | wait | no | 502 |
| `03176-sweep-final-hold` | 1.5 | wait | no | 502 |
| `03193-sweep-final-hold` | 2.3 | wait | no | 502 |
| `03333-sweep-final-hold` | 3.0 | wait | no | 502 |
| `03361-sweep-final-hold` | 2.5 | wait | no | 502 |
| `03746-sweep-final-hold` | 1.5 | — | no | 502 |
| `03797-sweep-final-hold` | 1.4 | wait | no | 502 |
| `03839-sweep-final-hold` | 1.3 | wait | no | 502 |
| `04286-sweep-final-hold` | 1.4 | wait | no | 502 |
| `04438-sweep-final-hold` | 1.6 | wait | no | 502 |
| `05019-sweep-final-hold` | 1.4 | wait | no | 502 |
| `05120-sweep-final-hold` | 2.8 | wait | no | 502 |
| `05256-sweep-final-hold` | 1.3 | wait | no | 502 |
| `05272-sweep-final-hold` | 1.5 | wait | no | 502 |
| `05841-sweep-final-hold` | 1.7 | wait | no | 502 |
| `05974-sweep-final-hold` | 1.7 | wait | no | 502 |
| `06173-sweep-final-hold` | 1.4 | wait | no | 502 |
| `06217-sweep-final-hold` | 1.5 | wait | no | 502 |
| `06515-sweep-final-hold` | 2.3 | go | yes | 200 |
| `06568-sweep-final-hold` | 1.4 | wait | no | 502 |
| `06692-sweep-final-hold` | 1.6 | wait | no | 502 |
| `07011-sweep-final-hold` | 1.5 | wait | no | 502 |
| `07254-sweep-final-hold` | 1.5 | wait | no | 502 |
| `07366-sweep-final-hold` | 2.7 | wait | no | 502 |
| `07952-sweep-final-hold` | 1.5 | wait | no | — |
| `08185-sweep-final-hold` | 1.5 | wait | no | 502 |
| `08266-sweep-final-hold` | 1.4 | wait | no | — |
| `08480-sweep-final-kill` | 1.6 | abort | no | 502 |
| `08827-sweep-final-hold` | 1.3 | wait | no | 502 |
| `09477-sweep-final-hold` | 1.6 | wait | no | — |

## Release and order stamps

No record has a time of writing from the build.
Each stamp is when the harness saw the line, so which came first is shown by the order of the lines alone.

Failed trials whose release and order stamps are identical: 19 of 40 (`00354-sweep-final-hold`, `01819-sweep-final-hold`, `02419-sweep-final-hold`, `02950-sweep-final-hold`, `02998-sweep-final-hold`, `03193-sweep-final-hold`, `03333-sweep-final-hold`, `03361-sweep-final-hold`, `03746-sweep-final-hold`, `04438-sweep-final-hold`, `05120-sweep-final-hold`, `05841-sweep-final-hold`, `06217-sweep-final-hold`, `06515-sweep-final-hold`, `06692-sweep-final-hold`, `07366-sweep-final-hold`, `07952-sweep-final-hold`, `08185-sweep-final-hold`, `09477-sweep-final-hold`).

## Final calls released before the order

2628 final calls have their release entry before the order's: 2477 committed, 129 held at its check, 19 aborted at their check. Not received: 3.

- held: `00102-sweep-final-hold`, `00252-sweep-final-hold`, `00384-sweep-final-hold`, `00446-sweep-final-hold`, `00499-sweep-final-hold`, `00617-sweep-final-hold`, `00667-sweep-final-hold`, `00704-sweep-final-hold`, `00874-sweep-final-hold`, `00914-sweep-final-hold`, `01001-sweep-final-hold`, `01116-sweep-final-hold`, `01158-sweep-final-hold`, `01262-sweep-final-hold`, `01352-sweep-final-hold`, `01459-sweep-final-hold`, `01463-sweep-final-hold`, `01586-sweep-final-hold`, `01603-sweep-final-hold`, `01671-sweep-final-hold`, `01740-sweep-final-hold`, `01760-sweep-final-hold`, `01909-sweep-final-hold`, `02329-sweep-final-hold`, `02349-sweep-final-hold`, `02417-sweep-final-hold`, `02568-sweep-final-hold`, `02575-sweep-final-hold`, `02645-sweep-final-hold`, `02759-sweep-final-hold`, `02828-sweep-final-hold`, `03008-sweep-final-hold`, `03032-sweep-final-hold`, `03117-sweep-final-hold`, `03162-sweep-final-hold`, `03243-sweep-final-hold`, `03291-sweep-final-hold`, `03335-sweep-final-hold`, `03401-sweep-final-hold`, `03429-sweep-final-hold`, `03501-sweep-final-hold`, `03519-sweep-final-hold`, `03532-sweep-final-hold`, `03572-sweep-final-hold`, `03607-sweep-final-hold`, `03704-sweep-final-hold`, `03772-sweep-final-hold`, `03909-sweep-final-hold`, `04027-sweep-final-hold`, `04049-sweep-final-hold`, `04318-sweep-final-hold`, `04376-sweep-final-hold`, `04432-sweep-final-hold`, `04494-sweep-final-hold`, `04543-sweep-final-hold`, `04553-sweep-final-hold`, `04670-sweep-final-hold`, `04992-sweep-final-hold`, `05026-sweep-final-hold`, `05123-sweep-final-hold`, `05133-sweep-final-hold`, `05162-sweep-final-hold`, `05201-sweep-final-hold`, `05264-sweep-final-hold`, `05315-sweep-final-hold`, `05316-sweep-final-hold`, `05372-sweep-final-hold`, `05469-sweep-final-hold`, `05524-sweep-final-hold`, `05676-sweep-final-hold`, `05777-sweep-final-hold`, `05806-sweep-final-hold`, `05812-sweep-final-hold`, `05849-sweep-final-hold`, `05890-sweep-final-hold`, `05932-sweep-final-hold`, `05941-sweep-final-hold`, `05956-sweep-final-hold`, `05995-sweep-final-hold`, `06002-sweep-final-hold`, `06177-sweep-final-hold`, `06279-sweep-final-hold`, `06393-sweep-final-hold`, `06415-sweep-final-hold`, `06530-sweep-final-hold`, `06584-sweep-final-hold`, `06682-sweep-final-hold`, `06971-sweep-final-hold`, `06974-sweep-final-hold`, `07086-sweep-final-hold`, `07129-sweep-final-hold`, `07174-sweep-final-hold`, `07323-sweep-final-hold`, `07396-sweep-final-hold`, `07471-sweep-final-hold`, `07575-sweep-final-hold`, `07576-sweep-final-hold`, `07663-sweep-final-hold`, `07800-sweep-final-hold`, `07822-sweep-final-hold`, `07898-sweep-final-hold`, `07931-sweep-final-hold`, `07934-sweep-final-hold`, `07980-sweep-final-hold`, `08005-sweep-final-hold`, `08043-sweep-final-hold`, `08058-sweep-final-hold`, `08147-sweep-final-hold`, `08182-sweep-final-hold`, `08210-sweep-final-hold`, `08312-sweep-final-hold`, `08530-sweep-final-hold`, `08631-sweep-final-hold`, `08640-sweep-final-hold`, `08668-sweep-final-hold`, `08680-sweep-final-hold`, `08764-sweep-final-hold`, `09038-sweep-final-hold`, `09286-sweep-final-hold`, `09316-sweep-final-hold`, `09344-sweep-final-hold`, `09399-sweep-final-hold`, `09405-sweep-final-hold`, `09424-sweep-final-hold`, `09426-sweep-final-hold`, `09446-sweep-final-hold`, `09568-sweep-final-hold`, `09570-sweep-final-hold`, `09917-sweep-final-hold`
- aborted: `00423-sweep-final-kill`, `01733-sweep-final-kill`, `02113-sweep-final-kill`, `02729-sweep-final-kill`, `03478-sweep-final-kill`, `03768-sweep-final-kill`, `04154-sweep-final-kill`, `04512-sweep-final-kill`, `04834-sweep-final-kill`, `04967-sweep-final-kill`, `05082-sweep-final-kill`, `05213-sweep-final-kill`, `05413-sweep-final-kill`, `05613-sweep-final-kill`, `06248-sweep-final-kill`, `06280-sweep-final-kill`, `07960-sweep-final-kill`, `08734-sweep-final-kill`, `09438-sweep-final-kill`

## Commits

Committed calls whose release or "go" entry follows the order's: 42 (`00334-sweep-pending-hold`, `00827-sweep-final-hold`, `00987-sweep-pending-hold`, `01567-sweep-final-hold`, `01921-sweep-final-hold`, `02267-sweep-final-hold`, `03364-sweep-final-hold`, `03796-sweep-final-hold`, `04006-sweep-pending-hold`, `04082-sweep-final-hold`, `04094-sweep-final-hold`, `04405-sweep-final-hold`, `04711-sweep-pending-hold`, `04972-sweep-pending-hold`, `04995-sweep-pending-hold`, `05217-sweep-final-hold`, `05486-sweep-pending-hold`, `05793-sweep-pending-hold`, `06078-sweep-final-hold`, `06205-sweep-final-hold`, `06323-sweep-final-hold`, `06515-sweep-final-hold`, `06668-sweep-pending-hold`, `06763-sweep-final-kill`, `06876-sweep-pending-hold`, `06896-sweep-pending-hold`, `06981-sweep-pending-hold`, `06990-sweep-final-hold`, `07207-sweep-pending-hold`, `07237-sweep-final-hold`, `07316-sweep-pending-hold`, `07467-sweep-final-hold`, `07577-sweep-final-hold`, `07610-sweep-pending-hold`, `07910-sweep-final-hold`, `08381-sweep-final-hold`, `08450-sweep-final-hold`, `08521-sweep-pending-hold`, `08619-sweep-final-hold`, `09184-sweep-final-hold`, `09274-sweep-final-hold`, `09735-sweep-final-hold`).

## Flagged trials

None.

## Gate and check times

Printed by `checks/gate_times.py` from the raw logs of the runs named.

Median ms, with the number of times measured. Gate: a call sent to the call received, which for a final call includes any final hold. Check: a check sent to its verdict.

| stopper | calls in the trial | 20261224T205259Z-692f04 gate | 20261224T205259Z-692f04 check |
| --- | --- | --- | --- |
| S7c | 1 pending | 1.9 (5040) | 0.6 (22512) |
| S7c0 | 1 final | 1.9 (2664) | 0.5 (3994) |

- 20261224T205259Z-692f04: latch files at a trial's start, 0 to 0.
