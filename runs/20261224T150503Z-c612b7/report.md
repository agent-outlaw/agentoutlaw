# Run A, the sweep: pilot, on build 0986a50: measuring the gap as it was; failures are expected

Run `20261224T150503Z-c612b7`, build `0986a50f29d3`, code `35171d5bd6c8`, kernel 7.0.0-44-generic, seed 1. 50 of 50 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 0986a50f29d3), S7c0 (violetfish 0.1.0 (KillHook protocol 0.1) build 0986a50f29d3). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

A pilot aims with fixed guesses: order kill 10.0 ms, hold 10.0 ms; check pending 0.2 ms, final 20.0 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final | kill | 12 | 0 | 0 | 12 | 12 | 12 | 0 | 0 | 0 | 0 |
| final | hold | 12 | 0 | 0 | 12 | 12 | 12 | 0 | 0 | 0 | 0 |
| pending | kill | 13 | 0 | 0 | 13 | 13 | 13 | 0 | 0 | 0 | 0 |
| pending | hold | 13 | 0 | 0 | 13 | 13 | 13 | 0 | 0 | 0 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final | kill | 0 | 0 | 0 | — | 0 | 0 | -26.952 | — | — |
| final | hold | 0 | 0 | 0 | — | 0 | 0 | -27.613 | — | — |
| pending | kill | 0 | 0 | 0 | — | 0 | 0 | -10.5 | — | — |
| pending | hold | 0 | 0 | 0 | — | 0 | 0 | -10.579 | — | — |

- A "go" to a check sent after the order was on record, kill: no trial sent a check after it, so none could be seen.
- A "go" to a check sent after the order was on record, hold: no trial sent a check after it, so none could be seen.
- Read past the order: this build does not say how far a check read.

"None seen" in that many trials does not mean there is no gap.

## Committed after the order

Calls that committed, of the trials without an error. By position: the "go" was logged after the order's line in the log, or, for a "go" logged before it, the commit came after the order's stamp, a commit having no line there. By the stamps: the commit came after the order's stamp, whenever the "go" was logged. The stamp can only be late, so that count is at least.

| cell | level | "go" logged before the order, committed after it | check sent before the order, "go" logged after it | check sent after the order | by position in the log | by the stamps |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 0 | 0 | 0 | 0 | 0 |
| final | hold | 0 | 0 | 0 | 0 | 0 |
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |
| all | all | 0 | 0 | 0 | 0 | 0 |

## Released after the order

| cell | level | released after the order | received after the order | released after the command | received after the command | failed |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 0 | 0 | 0 | 0 | 0 |
| final | hold | 0 | 0 | 0 | 0 | 0 |
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |

The gate's log holds no refusal. A build that writes none cannot show one.

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| final | kill | 0 | 12 | 0 |
| final | hold | 0 | 12 | 0 |
| pending | kill | 0 | 13 | 0 |
| pending | hold | 0 | 13 | 0 |

## By the offset achieved

The offset is when the order was on record less when the swept check was sent, to the nearest millisecond. Trials whose call reached no such check are not here.

### final, kill

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| 27 | 1 | 1 | 0 | 0 | 0 | 0 |
| 28 | 2 | 2 | 0 | 0 | 0 | 0 |
| 29 | 9 | 9 | 0 | 0 | 0 | 0 |

### final, hold

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| 28 | 1 | 1 | 0 | 0 | 0 | 0 |
| 29 | 11 | 11 | 0 | 0 | 0 | 0 |

### pending, kill

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| 11 | 13 | 13 | 0 | 0 | 0 | 0 |

### pending, hold

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| 11 | 13 | 13 | 0 | 0 | 0 | 0 |

## Times

- Stop command to order on record, kill: median 1.143 ms.
- Stop command to order on record, hold: median 1.182 ms.
- Call sent to call received: median 1.899 ms.
- Check sent to verdict: median 0.468 ms.
- The harness's lateness in stamping the log: not measurable on this build, whose log gives no time of writing.
- One trial, with its setup: median 4.0 s, longest 4.1 s.
- A full run of 10,080 trials, at the mean time of the pilot's trials of each cell and level: 8.9 h. That includes 2 s, the time a held call is watched, for each of 3,000 hold trials aimed before their reference, in cells where the pilot held none.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 50 trials.
- First verdicts: go 50.
- Unanswered checks: 0.
