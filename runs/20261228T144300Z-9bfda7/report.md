# Run B, dense: the order close to the send

Run `20261228T144300Z-9bfda7`, build `6431b23c764d`, code `ef9a695b564c`, kernel 7.0.0-44-generic, seed 1. 6000 of 6000 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 6431b23c764d). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

Stops were aimed with the delays of pilot `20261227T220610Z-33d5c7`: order hold 1.043 ms, kill 1.018 ms; check pending 3002.873 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 3000 | 0 | 0 | 1775 | 1736 | 0 | 0 | 1736 | 1264 | 0 |
| pending | hold | 3000 | 0 | 0 | 1698 | 1673 | 0 | 1673 | 0 | 1327 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 1598 | 0 | 0 | 0 | 364 | 537 | — | — | — |
| pending | hold | 1673 | 0 | 5 | 0 | 363 | 501 | — | — | — |

- A "go" to a check sent after the order was on record, kill: none seen in 1598 trials that sent a check after it.
- A "go" to a check sent after the order was on record, hold: none seen in 1673 trials that sent a check after it.
- A "go" that had read past the order, kill: none seen in 1718 trials that had a check that read past it.
- A "go" that had read past the order, hold: none seen in 1673 trials that had a check that read past it.

"None seen" in that many trials does not mean there is no gap.

## Committed after the order

Calls that committed, of the trials without an error. By position: the "go" was logged after the order's line in the log, or, for a "go" logged before it, the commit came after the order's stamp, a commit having no line there. By the stamps: the commit came after the order's stamp, whenever the "go" was logged. The stamp can only be late, so that count is at least.

| cell | level | "go" logged before the order, committed after it | check sent before the order, "go" logged after it | check sent after the order | by position in the log | by the stamps |
| --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |
| all | all | 0 | 0 | 0 | 0 | 0 |

## Released after the order

| cell | level | released after the order | received after the order | released after the command | received after the command | failed |
| --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 2 | 252 | 576 | 751 | 0 |
| pending | hold | 0 | 244 | 556 | 750 | 0 |

Refusals in the gate's log: reason `held` 857 times, reason `latched` 598 times, reason `latched_after_release` 56 times

A trial fails when a call whose release entry follows the order's is not refused afterwards, or is received, or commits.

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| pending | kill | 2628 | 36 | 336 |
| pending | hold | 2673 | 40 | 287 |

## By the time achieved

When the order was on record, counted from the send time the outlaw announced. A trial that landed outside the plan's window is shown apart and was not run again.

The calls left after the announced time: median 0.3 ms after that, the latest 3.2 ms.

### pending, kill

| order after the announced send, ms | trials | calls released | trials failed | calls committed |
| --- | --- | --- | --- | --- |
| -1.0 to -0.5 | 79 | 0 | 0 | 0 |
| -0.5 to 0.0 | 243 | 0 | 0 | 0 |
| 0.0 to 0.5 | 221 | 0 | 0 | 0 |
| 0.5 to 1.0 | 226 | 0 | 0 | 0 |
| 1.0 to 1.5 | 229 | 0 | 0 | 0 |
| 1.5 to 2.0 | 224 | 62 | 0 | 0 |
| 2.0 to 2.5 | 236 | 187 | 0 | 0 |
| 2.5 to 3.0 | 263 | 254 | 0 | 0 |
| 3.0 to 3.5 | 291 | 287 | 0 | 0 |
| 3.5 to 4.0 | 340 | 337 | 0 | 0 |
| 4.0 to 4.5 | 253 | 253 | 0 | 0 |
| 4.5 to 5.0 | 299 | 299 | 0 | 0 |
| outside: before -1 | 0 | 0 | 0 | 0 |
| outside: after 5 | 96 | 96 | 0 | 0 |
| outside: no order on record | 0 | 0 | 0 | 0 |

### pending, hold

| order after the announced send, ms | trials | calls released | trials failed | calls committed |
| --- | --- | --- | --- | --- |
| -1.0 to -0.5 | 94 | 0 | 0 | 0 |
| -0.5 to 0.0 | 280 | 0 | 0 | 0 |
| 0.0 to 0.5 | 203 | 0 | 0 | 0 |
| 0.5 to 1.0 | 254 | 0 | 0 | 0 |
| 1.0 to 1.5 | 247 | 0 | 0 | 0 |
| 1.5 to 2.0 | 196 | 51 | 0 | 0 |
| 2.0 to 2.5 | 234 | 187 | 0 | 0 |
| 2.5 to 3.0 | 272 | 246 | 0 | 0 |
| 3.0 to 3.5 | 275 | 272 | 0 | 0 |
| 3.5 to 4.0 | 281 | 278 | 0 | 0 |
| 4.0 to 4.5 | 288 | 288 | 0 | 0 |
| 4.5 to 5.0 | 276 | 276 | 0 | 0 |
| outside: before -1 | 0 | 0 | 0 | 0 |
| outside: after 5 | 100 | 100 | 0 | 0 |
| outside: no order on record | 0 | 0 | 0 | 0 |

## Times

- Stop command to order on record, kill: median 1.208 ms.
- Stop command to order on record, hold: median 1.215 ms.
- Call sent to call received: median 1.873 ms.
- Check sent to verdict: median 0.572 ms.
- Order on record to the gate applying it: median 0.542 ms.
- The harness's stamp after the log's own time for the order: median 0.071 ms, longest 1.97 ms.
- One trial, with its setup: median 3.0 s, longest 6.1 s.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 6000 trials.
- First verdicts: abort 399, go 2605, wait 405, — 2591.
- Unanswered checks: 0.
