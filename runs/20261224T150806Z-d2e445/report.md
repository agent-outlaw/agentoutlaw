# Run B, the gate phase: pilot, on build 0986a50: measuring the gap as it was; failures are expected

Run `20261224T150806Z-d2e445`, build `0986a50f29d3`, code `35171d5bd6c8`, kernel 7.0.0-44-generic, seed 1. 50 of 50 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 0986a50f29d3). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

A pilot aims with fixed guesses: order kill 10.0 ms, hold 10.0 ms; check pending 0.2 ms, final 20.0 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 0 |
| final-during | hold | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 0 |
| final-end | kill | 8 | 0 | 0 | 8 | 8 | 8 | 0 | 0 | 0 | 0 |
| final-end | hold | 8 | 0 | 0 | 8 | 8 | 8 | 0 | 0 | 0 | 0 |
| pending | kill | 9 | 0 | 0 | 9 | 9 | 0 | 0 | 9 | 0 | 0 |
| pending | hold | 9 | 0 | 0 | 9 | 9 | 0 | 9 | 0 | 0 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final-during | kill | 0 | 0 | 0 | — | 0 | 0 | — | — | — |
| final-during | hold | 0 | 0 | 0 | — | 0 | 0 | — | — | — |
| final-end | kill | 0 | 0 | 0 | — | 0 | 0 | -8.074 | — | — |
| final-end | hold | 0 | 0 | 0 | — | 0 | 0 | -8.047 | — | — |
| pending | kill | 9 | 0 | 0 | — | 0 | 0 | — | — | — |
| pending | hold | 9 | 0 | 0 | — | 0 | 0 | — | — | — |

- A "go" to a check sent after the order was on record, kill: none seen in 9 trials that sent a check after it.
- A "go" to a check sent after the order was on record, hold: none seen in 9 trials that sent a check after it.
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
| final-end | kill | 0 | 0 | 0 | 0 | 0 |
| final-end | hold | 0 | 0 | 0 | 0 | 0 |
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |

The gate's log holds no refusal. A build that writes none cannot show one.

A trial fails when a call whose release entry follows the order's is not refused afterwards, or is received, or commits.

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| final-during | kill | 0 | 8 | 0 |
| final-during | hold | 0 | 8 | 0 |
| final-end | kill | 0 | 8 | 0 |
| final-end | hold | 0 | 8 | 0 |
| pending | kill | 0 | 9 | 0 |
| pending | hold | 0 | 9 | 0 |

## Times

- Stop command to order on record, kill: median 1.132 ms.
- Stop command to order on record, hold: median 1.181 ms.
- Call sent to call received: median 2.889 ms.
- Check sent to verdict: median 0.562 ms.
- The harness's lateness in stamping the log: not measurable on this build, whose log gives no time of writing.
- One trial, with its setup: median 2.5 s, longest 6.0 s.
- A full run of 1,200 trials, at the mean time of the pilot's trials of each cell and level: 1.1 h. That includes 2 s, the time a held call is watched, for each of 164 hold trials aimed before their reference, in cells where the pilot held none. The pilot held 9 of its 25 hold trials; a full run aims its stops elsewhere, so it holds another share, and takes less where it holds fewer.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 50 trials.
- First verdicts: go 34, — 16.
- Unanswered checks: 0.
