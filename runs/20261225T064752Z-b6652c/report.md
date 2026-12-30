# Run B, the gate phase

Run `20261225T064752Z-b6652c`, build `6431b23c764d`, code `35171d5bd6c8`, kernel 7.0.0-44-generic, seed 1. 1200 of 1200 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 6431b23c764d). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

Stops were aimed with the delays of pilot `20261225T064448Z-0ec308`: order hold 1.102 ms, kill 1.116 ms; check final-end 2.456 ms, pending 3002.876 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 200 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 200 | 0 |
| final-during | hold | 200 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 200 | 0 |
| final-end | kill | 200 | 0 | 0 | 80 | 79 | 74 | 0 | 5 | 121 | 0 |
| final-end | hold | 200 | 0 | 0 | 95 | 95 | 91 | 4 | 0 | 105 | 0 |
| pending | kill | 200 | 0 | 0 | 127 | 126 | 0 | 0 | 126 | 74 | 0 |
| pending | hold | 200 | 0 | 0 | 123 | 123 | 0 | 123 | 0 | 77 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 0 | 0 | 0 | — | 0 | 0 | — | — | — |
| final-during | hold | 0 | 0 | 0 | — | 0 | 0 | — | — | — |
| final-end | kill | 4 | 0 | 0 | 0 | 3 | 4 | 0.181 | 0.181 | 1.349 |
| final-end | hold | 4 | 0 | 0 | 0 | 5 | 9 | 0.011 | 0.011 | 1.288 |
| pending | kill | 123 | 0 | 0 | 0 | 5 | 6 | — | — | — |
| pending | hold | 123 | 0 | 0 | 0 | 7 | 10 | — | — | — |

- A "go" to a check sent after the order was on record, kill: none seen in 127 trials that sent a check after it.
- A "go" to a check sent after the order was on record, hold: none seen in 127 trials that sent a check after it.
- A "go" that had read past the order, kill: none seen in 131 trials that had a check that read past it.
- A "go" that had read past the order, hold: none seen in 127 trials that had a check that read past it.

"None seen" in that many trials does not mean there is no gap.

## Committed after the order

Calls that committed, of the trials without an error. By position: the "go" was logged after the order's line in the log, or, for a "go" logged before it, the commit came after the order's stamp, a commit having no line there. By the stamps: the commit came after the order's stamp, whenever the "go" was logged. The stamp can only be late, so that count is at least.

| cell | level | "go" logged before the order, committed after it | check sent before the order, "go" logged after it | check sent after the order | by position in the log | by the stamps |
| --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 0 | 0 | 0 | 0 | 0 |
| final-during | hold | 0 | 0 | 0 | 0 | 0 |
| final-end | kill | 1 | 0 | 0 | 1 | 1 |
| final-end | hold | 1 | 0 | 0 | 1 | 1 |
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |
| all | all | 2 | 0 | 0 | 2 | 2 |

## Released after the order

| cell | level | released after the order | received after the order | released after the command | received after the command | failed |
| --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 0 | 0 | 0 | 0 | 0 |
| final-during | hold | 0 | 0 | 0 | 0 | 0 |
| final-end | kill | 0 | 4 | 6 | 8 | 0 |
| final-end | hold | 0 | 2 | 6 | 9 | 0 |
| pending | kill | 0 | 6 | 13 | 13 | 0 |
| pending | hold | 0 | 1 | 7 | 12 | 0 |

Refusals in the gate's log: reason `held` 27 times, reason `latched` 341 times, reason `latched_after_release` 1 times

A trial fails when a call whose release entry follows the order's is not refused afterwards, or is received, or commits.

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| final-during | kill | 200 | 0 | 0 |
| final-during | hold | 199 | 0 | 1 |
| final-end | kill | 183 | 0 | 17 |
| final-end | hold | 179 | 0 | 21 |
| pending | kill | 182 | 2 | 16 |
| pending | hold | 175 | 0 | 25 |

## Times

- Stop command to order on record, kill: median 1.173 ms.
- Stop command to order on record, hold: median 1.174 ms.
- Call sent to call received: median 2.057 ms.
- Check sent to verdict: median 0.565 ms.
- Order on record to the gate applying it: median 0.513 ms.
- The harness's stamp after the log's own time for the order: median 0.079 ms, longest 2.095 ms.
- One trial, with its setup: median 2.5 s, longest 6.5 s.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 1200 trials.
- First verdicts: abort 14, go 400, wait 9, — 777.
- Unanswered checks: 0.
