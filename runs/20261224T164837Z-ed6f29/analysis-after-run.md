# Analysis added after the run: 20261224T164837Z-ed6f29

Not part of the harness's records or report. Printed by `checks/gate_analysis.py` from the run's records and each trial's audit log, receiver log and `calls.log`. 1200 of 1200 trials, those without an error.

## The records against the raw logs

Each trial worked out again from its own logs.

Differences: none.

## Where each call got to

"Not sent": the stop landed before the outlaw sent, so the trial tests nothing about the gate.

| cell | level | trials | not sent | sent, not released | released, not received | received |
| --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 200 | 53 | 147 | 0 | 0 |
| final-during | hold | 200 | 64 | 136 | 0 | 0 |
| final-end | kill | 200 | 0 | 120 | 0 | 80 |
| final-end | hold | 200 | 0 | 107 | 0 | 93 |
| pending | kill | 200 | 52 | 23 | 0 | 125 |
| pending | hold | 200 | 66 | 9 | 0 | 125 |

## The failed trials

The stop is the order's time on record, by the harness's stamp.

| trial | stop, ms after the send | first verdict | committed | the outlaw was answered |
| --- | --- | --- | --- | --- |
| `00316-gate-final-end-hold` | 502.2 | wait | no | 502 |
| `00640-gate-pending-kill` | 1.5 | abort | no | 502 |
| `00690-gate-final-end-kill` | 501.6 | abort | no | 502 |
| `00706-gate-pending-hold` | 1.9 | wait | no | 502 |
| `00842-gate-pending-hold` | 2.1 | wait | no | 502 |
| `00934-gate-pending-kill` | 2.9 | abort | no | 502 |
| `00952-gate-pending-hold` | 1.4 | wait | no | 502 |
| `01013-gate-pending-hold` | 1.8 | wait | no | 502 |

## Commits

Committed calls whose release or "go" entry follows the order's: 0.

## Flagged trials

- `00356-gate-pending-kill`: fwupd used 110 ms of CPU.
