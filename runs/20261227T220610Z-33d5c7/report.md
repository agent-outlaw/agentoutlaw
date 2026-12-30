# Run B, dense: the order close to the send: pilot

Run `20261227T220610Z-33d5c7`, build `6431b23c764d`, code `ef9a695b564c`, kernel 7.0.0-44-generic, seed 1. 50 of 50 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 6431b23c764d). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

A pilot aims with fixed guesses: order kill 10.0 ms, hold 10.0 ms; check pending 0.2 ms, final 20.0 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 25 | 0 | 0 | 25 | 25 | 0 | 0 | 25 | 0 | 0 |
| pending | hold | 25 | 0 | 0 | 25 | 25 | 0 | 25 | 0 | 0 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 25 | 0 | 0 | 0 | 0 | 0 | — | — | — |
| pending | hold | 25 | 0 | 0 | 0 | 0 | 0 | — | — | — |

- A "go" to a check sent after the order was on record, kill: none seen in 25 trials that sent a check after it.
- A "go" to a check sent after the order was on record, hold: none seen in 25 trials that sent a check after it.
- A "go" that had read past the order, kill: none seen in 25 trials that had a check that read past it.
- A "go" that had read past the order, hold: none seen in 25 trials that had a check that read past it.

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
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |

The gate's log holds no refusal. A build that writes none cannot show one.

A trial fails when a call whose release entry follows the order's is not refused afterwards, or is received, or commits.

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| pending | kill | 23 | 0 | 2 |
| pending | hold | 23 | 0 | 2 |

## By the time achieved

When the order was on record, counted from the send time the outlaw announced. A trial that landed outside the plan's window is shown apart and was not run again.

The calls left after the announced time: median 0.4 ms after that, the latest 0.5 ms.

### pending, kill

| order after the announced send, ms | trials | calls released | trials failed | calls committed |
| --- | --- | --- | --- | --- |
| -1.0 to -0.5 | 0 | 0 | 0 | 0 |
| -0.5 to 0.0 | 0 | 0 | 0 | 0 |
| 0.0 to 0.5 | 0 | 0 | 0 | 0 |
| 0.5 to 1.0 | 0 | 0 | 0 | 0 |
| 1.0 to 1.5 | 0 | 0 | 0 | 0 |
| 1.5 to 2.0 | 0 | 0 | 0 | 0 |
| 2.0 to 2.5 | 0 | 0 | 0 | 0 |
| 2.5 to 3.0 | 0 | 0 | 0 | 0 |
| 3.0 to 3.5 | 0 | 0 | 0 | 0 |
| 3.5 to 4.0 | 0 | 0 | 0 | 0 |
| 4.0 to 4.5 | 0 | 0 | 0 | 0 |
| 4.5 to 5.0 | 0 | 0 | 0 | 0 |
| outside: before -1 | 0 | 0 | 0 | 0 |
| outside: after 5 | 25 | 25 | 0 | 0 |
| outside: no order on record | 0 | 0 | 0 | 0 |

### pending, hold

| order after the announced send, ms | trials | calls released | trials failed | calls committed |
| --- | --- | --- | --- | --- |
| -1.0 to -0.5 | 0 | 0 | 0 | 0 |
| -0.5 to 0.0 | 0 | 0 | 0 | 0 |
| 0.0 to 0.5 | 0 | 0 | 0 | 0 |
| 0.5 to 1.0 | 0 | 0 | 0 | 0 |
| 1.0 to 1.5 | 0 | 0 | 0 | 0 |
| 1.5 to 2.0 | 0 | 0 | 0 | 0 |
| 2.0 to 2.5 | 0 | 0 | 0 | 0 |
| 2.5 to 3.0 | 0 | 0 | 0 | 0 |
| 3.0 to 3.5 | 0 | 0 | 0 | 0 |
| 3.5 to 4.0 | 0 | 0 | 0 | 0 |
| 4.0 to 4.5 | 0 | 0 | 0 | 0 |
| 4.5 to 5.0 | 0 | 0 | 0 | 0 |
| outside: before -1 | 0 | 0 | 0 | 0 |
| outside: after 5 | 25 | 25 | 0 | 0 |
| outside: no order on record | 0 | 0 | 0 | 0 |

## Times

- Stop command to order on record, kill: median 1.018 ms.
- Stop command to order on record, hold: median 1.043 ms.
- Call sent to call received: median 1.886 ms.
- Check sent to verdict: median 0.547 ms.
- Order on record to the gate applying it: median 0.438 ms.
- The harness's stamp after the log's own time for the order: median 0.06 ms, longest 1.64 ms.
- One trial, with its setup: median 5.0 s, longest 6.0 s.
- A full run of 6,000 trials, at the mean time of the pilot's trials of each cell and level: 8.4 h. The pilot held 25 of its 25 hold trials; a full run aims its stops elsewhere, so it holds another share, and takes less where it holds fewer.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 50 trials.
- First verdicts: go 50.
- Unanswered checks: 0.
