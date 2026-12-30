# Run B, the gate phase, on build 0986a50: measuring the gap as it was; failures are expected

Run `20261224T164837Z-ed6f29`, build `0986a50f29d3`, code `35171d5bd6c8`, kernel 7.0.0-44-generic, seed 1. 1200 of 1200 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 0986a50f29d3). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

Stops were aimed with the delays of pilot `20261224T150806Z-d2e445`: order hold 1.181 ms, kill 1.132 ms; check final-end 2.429 ms, pending 3002.863 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 200 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 200 | 0 |
| final-during | hold | 200 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 200 | 0 |
| final-end | kill | 200 | 0 | 0 | 80 | 80 | 75 | 0 | 5 | 120 | 0 |
| final-end | hold | 200 | 0 | 0 | 93 | 93 | 89 | 4 | 0 | 107 | 0 |
| pending | kill | 200 | 0 | 1 | 125 | 125 | 0 | 0 | 125 | 75 | 0 |
| pending | hold | 200 | 0 | 0 | 125 | 125 | 0 | 125 | 0 | 75 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 0 | 0 | 0 | — | 0 | 0 | — | — | — |
| final-during | hold | 0 | 0 | 0 | — | 0 | 0 | — | — | — |
| final-end | kill | 3 | 0 | 0 | — | 6 | 8 | -0.115 | — | 1.363 |
| final-end | hold | 4 | 0 | 0 | — | 3 | 6 | -0.211 | — | 1.307 |
| pending | kill | 124 | 0 | 0 | — | 2 | 3 | — | — | — |
| pending | hold | 125 | 0 | 0 | — | 7 | 11 | — | — | — |

- A "go" to a check sent after the order was on record, kill: none seen in 127 trials that sent a check after it.
- A "go" to a check sent after the order was on record, hold: none seen in 129 trials that sent a check after it.
- Read past the order: this build does not say how far a check read.

"None seen" in that many trials does not mean there is no gap.

## Committed after the order

Calls that committed, of the trials without an error. By position: the "go" was logged after the order's line in the log, or, for a "go" logged before it, the commit came after the order's stamp, a commit having no line there. By the stamps: the commit came after the order's stamp, whenever the "go" was logged. The stamp can only be late, so that count is at least.

| cell | level | "go" logged before the order, committed after it | check sent before the order, "go" logged after it | check sent after the order | by position in the log | by the stamps |
| --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 0 | 0 | 0 | 0 | 0 |
| final-during | hold | 0 | 0 | 0 | 0 | 0 |
| final-end | kill | 0 | 0 | 0 | 0 | 0 |
| final-end | hold | 0 | 0 | 0 | 0 | 0 |
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |
| all | all | 0 | 0 | 0 | 0 | 0 |

## Released after the order

| cell | level | released after the order | received after the order | released after the command | received after the command | failed |
| --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 0 | 0 | 0 | 0 | 0 |
| final-during | hold | 0 | 0 | 0 | 0 | 0 |
| final-end | kill | 1 | 3 | 6 | 11 | 1 |
| final-end | hold | 1 | 3 | 5 | 7 | 1 |
| pending | kill | 2 | 7 | 9 | 10 | 2 |
| pending | hold | 4 | 5 | 9 | 13 | 4 |

The gate's log holds no refusal. A build that writes none cannot show one.

A trial fails when a call whose release entry follows the order's is not refused afterwards, or is received, or commits.

Failed: `00316-gate-final-end-hold`, `00640-gate-pending-kill`, `00690-gate-final-end-kill`, `00706-gate-pending-hold`, `00842-gate-pending-hold`, `00934-gate-pending-kill`, `00952-gate-pending-hold`, `01013-gate-pending-hold`.

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| final-during | kill | 0 | 200 | 0 |
| final-during | hold | 0 | 200 | 0 |
| final-end | kill | 0 | 197 | 3 |
| final-end | hold | 0 | 198 | 2 |
| pending | kill | 0 | 198 | 2 |
| pending | hold | 0 | 198 | 2 |

## Times

- Stop command to order on record, kill: median 1.186 ms.
- Stop command to order on record, hold: median 1.214 ms.
- Call sent to call received: median 2.062 ms.
- Check sent to verdict: median 0.559 ms.
- The harness's lateness in stamping the log: not measurable on this build, whose log gives no time of writing.
- One trial, with its setup: median 2.5 s, longest 6.0 s.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 1200 trials.
- First verdicts: abort 13, go 400, wait 10, — 777.
- Unanswered checks: 0.
- Flagged, something else ran during the trial: `00356-gate-pending-kill`.
