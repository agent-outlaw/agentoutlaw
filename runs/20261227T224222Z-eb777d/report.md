# Run B, dense: the order close to the send, on build 0986a50: measuring the gap as it was; failures are expected

Run `20261227T224222Z-eb777d`, build `0986a50f29d3`, code `ef9a695b564c`, kernel 7.0.0-44-generic, seed 1. 6000 of 6000 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 0986a50f29d3). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

Stops were aimed with the delays of pilot `20261227T213851Z-61c1da`: order hold 1.031 ms, kill 1.01 ms; check pending 3002.84 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 3000 | 0 | 0 | 1809 | 1800 | 0 | 0 | 1800 | 1200 | 0 |
| pending | hold | 3000 | 0 | 1 | 1762 | 1753 | 0 | 1753 | 0 | 1247 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pending | kill | 1607 | 1 | 10 | — | 357 | 516 | — | — | — |
| pending | hold | 1753 | 4 | 62 | — | 382 | 525 | — | — | — |

- A "go" to a check sent after the order was on record, kill: seen in 1 of 1607 trials that sent a check after it.
- A "go" to a check sent after the order was on record, hold: seen in 4 of 1753 trials that sent a check after it.
- Read past the order: this build does not say how far a check read.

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
| pending | kill | 103 | 293 | 667 | 822 | 103 |
| pending | hold | 111 | 319 | 686 | 815 | 111 |

The gate's log holds no refusal. A build that writes none cannot show one.

A trial fails when a call whose release entry follows the order's is not refused afterwards, or is received, or commits.

Failed: `00015-dense-pending-hold`, `00032-dense-pending-kill`, `00075-dense-pending-hold`, `00094-dense-pending-hold`, `00104-dense-pending-kill`, `00107-dense-pending-kill`, `00115-dense-pending-kill`, `00150-dense-pending-kill`, `00169-dense-pending-hold`, `00199-dense-pending-hold`, `00277-dense-pending-kill`, `00313-dense-pending-hold`, `00335-dense-pending-kill`, `00359-dense-pending-hold`, `00362-dense-pending-kill`, `00382-dense-pending-hold`, `00390-dense-pending-kill`, `00464-dense-pending-kill`, `00466-dense-pending-hold`, `00541-dense-pending-kill`, and 194 more.

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| pending | kill | 0 | 2863 | 137 |
| pending | hold | 0 | 2830 | 170 |

## By the time achieved

When the order was on record, counted from the send time the outlaw announced. A trial that landed outside the plan's window is shown apart and was not run again.

The calls left after the announced time: median 0.3 ms after that, the latest 5.8 ms.

### pending, kill

| order after the announced send, ms | trials | calls released | trials failed | calls committed |
| --- | --- | --- | --- | --- |
| -1.0 to -0.5 | 64 | 0 | 0 | 0 |
| -0.5 to 0.0 | 216 | 0 | 0 | 0 |
| 0.0 to 0.5 | 171 | 0 | 0 | 0 |
| 0.5 to 1.0 | 160 | 2 | 2 | 0 |
| 1.0 to 1.5 | 281 | 0 | 0 | 0 |
| 1.5 to 2.0 | 255 | 71 | 65 | 0 |
| 2.0 to 2.5 | 236 | 177 | 20 | 0 |
| 2.5 to 3.0 | 303 | 259 | 8 | 0 |
| 3.0 to 3.5 | 295 | 287 | 3 | 0 |
| 3.5 to 4.0 | 320 | 316 | 1 | 0 |
| 4.0 to 4.5 | 271 | 270 | 1 | 0 |
| 4.5 to 5.0 | 312 | 311 | 0 | 0 |
| outside: before -1 | 0 | 0 | 0 | 0 |
| outside: after 5 | 116 | 116 | 3 | 0 |
| outside: no order on record | 0 | 0 | 0 | 0 |

### pending, hold

| order after the announced send, ms | trials | calls released | trials failed | calls committed |
| --- | --- | --- | --- | --- |
| -1.0 to -0.5 | 59 | 0 | 0 | 0 |
| -0.5 to 0.0 | 240 | 0 | 0 | 0 |
| 0.0 to 0.5 | 178 | 0 | 0 | 0 |
| 0.5 to 1.0 | 175 | 1 | 1 | 0 |
| 1.0 to 1.5 | 284 | 1 | 1 | 0 |
| 1.5 to 2.0 | 262 | 75 | 70 | 0 |
| 2.0 to 2.5 | 244 | 180 | 26 | 0 |
| 2.5 to 3.0 | 289 | 252 | 8 | 0 |
| 3.0 to 3.5 | 289 | 279 | 4 | 0 |
| 3.5 to 4.0 | 287 | 282 | 1 | 0 |
| 4.0 to 4.5 | 288 | 288 | 0 | 0 |
| 4.5 to 5.0 | 280 | 280 | 0 | 0 |
| outside: before -1 | 0 | 0 | 0 | 0 |
| outside: after 5 | 125 | 124 | 0 | 0 |
| outside: no order on record | 0 | 0 | 0 | 0 |

## Times

- Stop command to order on record, kill: median 1.239 ms.
- Stop command to order on record, hold: median 1.261 ms.
- Call sent to call received: median 1.899 ms.
- Check sent to verdict: median 0.571 ms.
- The harness's lateness in stamping the log: not measurable on this build, whose log gives no time of writing.
- One trial, with its setup: median 3.1 s, longest 6.1 s.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 6000 trials.
- First verdicts: abort 495, go 2610, wait 448, — 2447.
- Unanswered checks: 0.
- Flagged, something else ran during the trial: `03134-dense-pending-hold`.
