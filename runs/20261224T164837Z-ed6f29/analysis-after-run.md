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

## Release and order stamps

No record has a time of writing from the build.
Each stamp is when the harness saw the line, so which came first is shown by the order of the lines alone.

Failed trials whose release and order stamps are identical: 4 of 8 (`00706-gate-pending-hold`, `00842-gate-pending-hold`, `00934-gate-pending-kill`, `01013-gate-pending-hold`).

## Final calls released before the order

171 final calls have their release entry before the order's: 164 committed, 3 held at its check, 4 aborted at their check.

- held: `00419-gate-final-end-hold`, `00679-gate-final-end-hold`, `00697-gate-final-end-hold`
- aborted: `00040-gate-final-end-kill`, `00303-gate-final-end-kill`, `00579-gate-final-end-kill`, `00968-gate-final-end-kill`

## Commits

Committed calls whose release or "go" entry follows the order's: 0.

## Flagged trials

- `00356-gate-pending-kill`: fwupd used 110 ms of CPU.

## Gate and check times

Printed by `checks/gate_times.py` from the raw logs of the runs named.

Median ms, with the number of times measured. Gate: a call sent to the call received, which for a final call includes any final hold. Check: a check sent to its verdict.

| stopper | calls in the trial | 20261224T164837Z-ed6f29 gate | 20261224T164837Z-ed6f29 check | 20261222T185204Z-222c8c gate | 20261222T185204Z-222c8c check |
| --- | --- | --- | --- | --- | --- |
| S7c | 1 final | 502.1 (173) | 0.5 (205) | 511.9 (48) | 10.1 (48) |
| S7c | 1 pending | 1.9 (250) | 0.6 (1486) | 11.4 (60) | 10.0 (3313) |
| S7c | 20 pending | — | — | 94.1 (1200) | 10.0 (65967) |
| S7c0 | 1 final | — | — | 12.3 (60) | 10.6 (60) |

- 20261224T164837Z-ed6f29: latch files at a trial's start, 0 to 0.
- 20261222T185204Z-222c8c: not recorded per trial.
