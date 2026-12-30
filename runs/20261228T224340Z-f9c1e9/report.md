# Run A, the sweep, with 2,346 latch files, on build 0986a50: measuring the gap as it was; failures are expected

Run `20261228T224340Z-f9c1e9`, build `0986a50f29d3`, code `35171d5bd6c8`, kernel 7.0.0-44-generic, seed 1. 5916 of 10080 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 0986a50f29d3), S7c0 (violetfish 0.1.0 (KillHook protocol 0.1) build 0986a50f29d3). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory, with 2,346 latch files for other names put into it.

Stops were aimed with the delays of pilot `20261228T223836Z-9d166d`: order hold 10.649 ms, kill 1.087 ms; check final 12.248 ms, pending 0.131 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final | kill | 1165 | 0 | 0 | 647 | 581 | 531 | 0 | 50 | 584 | 0 |
| final | hold | 1759 | 0 | 0 | 1245 | 989 | 673 | 316 | 0 | 770 | 0 |
| pending | kill | 1206 | 0 | 0 | 1206 | 1206 | 561 | 0 | 645 | 0 | 0 |
| pending | hold | 1786 | 0 | 0 | 1786 | 1786 | 643 | 1143 | 0 | 0 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final | kill | 8 | 1 | 82 | — | 6 | 92 | 0.212 | 14.836 | 17.612 |
| final | hold | 316 | 0 | 197 | — | 212 | 332 | 0.573 | 13.288 | 35.593 |
| pending | kill | 597 | 0 | 87 | — | 1 | 100 | 0.234 | 19.926 | 21.38 |
| pending | hold | 1143 | 0 | 160 | — | 160 | 297 | 0.334 | 14.717 | 27.764 |

- A "go" to a check sent after the order was on record, kill: seen in 1 of 605 trials that sent a check after it.
- A "go" to a check sent after the order was on record, hold: none seen in 1459 trials that sent a check after it.
- Read past the order: this build does not say how far a check read.

"None seen" in that many trials does not mean there is no gap.

## Committed after the order

Calls that committed, of the trials without an error. By position: the "go" was logged after the order's line in the log, or, for a "go" logged before it, the commit came after the order's stamp, a commit having no line there. By the stamps: the commit came after the order's stamp, whenever the "go" was logged. The stamp can only be late, so that count is at least.

| cell | level | "go" logged before the order, committed after it | check sent before the order, "go" logged after it | check sent after the order | by position in the log | by the stamps |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 4 | 81 | 1 | 86 | 85 |
| final | hold | 3 | 197 | 0 | 200 | 200 |
| pending | kill | 3 | 87 | 0 | 90 | 88 |
| pending | hold | 2 | 160 | 0 | 162 | 162 |
| all | all | 12 | 525 | 1 | 538 | 535 |

## Released after the order

| cell | level | released after the order | received after the order | released after the command | received after the command | failed |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 71 | 8 | 86 | 21 | 71 |
| final | hold | 310 | 107 | 777 | 528 | 310 |
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |

The gate's log holds no refusal. A build that writes none cannot show one.

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| final | kill | 0 | 1158 | 7 |
| final | hold | 0 | 1708 | 51 |
| pending | kill | 0 | 1203 | 3 |
| pending | hold | 0 | 1783 | 3 |

## By the offset achieved

The offset is when the order was on record less when the swept check was sent, to the nearest millisecond. Trials whose call reached no such check are not here.

### final, kill

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -2 | 1 | 0 | 1 | 0 | 0 | 0 |
| -1 | 3 | 0 | 3 | 0 | 0 | 0 |
| 0 | 11 | 4 | 4 | 1 | 4 | 0 |
| 1 | 6 | 1 | 0 | 0 | 1 | 0 |
| 2 | 15 | 6 | 0 | 0 | 6 | 0 |
| 3 | 4 | 2 | 0 | 0 | 2 | 0 |
| 4 | 11 | 4 | 0 | 0 | 4 | 0 |
| 5 | 6 | 5 | 0 | 0 | 5 | 0 |
| 6 | 22 | 12 | 0 | 0 | 12 | 0 |
| 7 | 10 | 8 | 0 | 0 | 8 | 0 |
| 8 | 15 | 12 | 0 | 0 | 12 | 0 |
| 9 | 13 | 13 | 0 | 0 | 13 | 0 |
| 10 | 10 | 10 | 0 | 0 | 9 | 0 |
| 11 | 9 | 9 | 0 | 0 | 5 | 0 |
| 12 | 9 | 9 | 0 | 0 | 1 | 0 |
| 13 | 15 | 15 | 0 | 0 | 0 | 0 |
| 14 | 16 | 16 | 0 | 0 | 0 | 0 |
| 15 | 10 | 10 | 0 | 0 | 0 | 0 |
| 16 | 13 | 13 | 0 | 0 | 0 | 0 |
| 17 | 8 | 8 | 0 | 0 | 0 | 0 |
| 18 | 17 | 17 | 0 | 0 | 0 | 0 |
| 19 | 15 | 15 | 0 | 0 | 0 | 0 |
| 20 | 14 | 14 | 0 | 0 | 0 | 0 |
| 21 | 10 | 10 | 0 | 0 | 0 | 0 |
| 22 | 10 | 10 | 0 | 0 | 0 | 0 |
| 23 | 11 | 11 | 0 | 0 | 0 | 0 |
| 24 | 11 | 11 | 0 | 0 | 0 | 0 |
| 25 | 10 | 10 | 0 | 0 | 0 | 0 |
| 26 | 10 | 10 | 0 | 0 | 0 | 0 |
| 27 | 10 | 10 | 0 | 0 | 0 | 0 |
| 28 | 9 | 9 | 0 | 0 | 0 | 0 |
| 29 | 11 | 11 | 0 | 0 | 0 | 0 |
| 30 | 11 | 11 | 0 | 0 | 0 | 0 |
| 31 | 10 | 10 | 0 | 0 | 0 | 0 |
| 32 | 17 | 17 | 0 | 0 | 0 | 0 |
| 33 | 6 | 6 | 0 | 0 | 0 | 0 |
| 34 | 15 | 15 | 0 | 0 | 0 | 0 |
| 35 | 12 | 12 | 0 | 0 | 0 | 0 |
| 36 | 14 | 14 | 0 | 0 | 0 | 0 |
| 37 | 10 | 10 | 0 | 0 | 0 | 0 |
| 38 | 14 | 14 | 0 | 0 | 0 | 0 |
| 39 | 7 | 7 | 0 | 0 | 0 | 0 |
| 40 | 14 | 14 | 0 | 0 | 0 | 0 |
| 41 | 8 | 8 | 0 | 0 | 0 | 0 |
| 42 | 13 | 13 | 0 | 0 | 0 | 0 |
| 43 | 14 | 14 | 0 | 0 | 0 | 0 |
| 44 | 14 | 14 | 0 | 0 | 0 | 0 |
| 45 | 6 | 6 | 0 | 0 | 0 | 0 |
| 46 | 10 | 10 | 0 | 0 | 0 | 0 |
| 47 | 7 | 7 | 0 | 0 | 0 | 0 |
| 48 | 15 | 15 | 0 | 0 | 0 | 0 |
| 49 | 12 | 12 | 0 | 0 | 0 | 0 |
| 50 | 7 | 7 | 0 | 0 | 0 | 0 |

### final, hold

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -7 | 1 | 0 | 1 | 0 | 0 | 0 |
| -5 | 1 | 0 | 1 | 0 | 0 | 0 |
| -3 | 1 | 0 | 1 | 0 | 0 | 0 |
| -2 | 3 | 0 | 3 | 0 | 0 | 0 |
| -1 | 21 | 0 | 21 | 0 | 0 | 0 |
| 0 | 101 | 1 | 100 | 0 | 1 | 0 |
| 1 | 31 | 8 | 23 | 0 | 8 | 0 |
| 2 | 60 | 9 | 51 | 0 | 9 | 0 |
| 3 | 63 | 22 | 41 | 0 | 22 | 0 |
| 4 | 42 | 16 | 26 | 0 | 16 | 0 |
| 5 | 56 | 29 | 27 | 0 | 29 | 0 |
| 6 | 39 | 25 | 14 | 0 | 25 | 0 |
| 7 | 25 | 21 | 4 | 0 | 21 | 0 |
| 8 | 18 | 16 | 2 | 0 | 16 | 0 |
| 9 | 16 | 16 | 0 | 0 | 16 | 0 |
| 10 | 13 | 13 | 0 | 0 | 12 | 0 |
| 11 | 12 | 12 | 0 | 0 | 6 | 0 |
| 12 | 20 | 19 | 1 | 0 | 8 | 0 |
| 13 | 10 | 10 | 0 | 0 | 2 | 0 |
| 14 | 16 | 16 | 0 | 0 | 4 | 0 |
| 15 | 15 | 15 | 0 | 0 | 1 | 0 |
| 16 | 12 | 12 | 0 | 0 | 1 | 0 |
| 17 | 8 | 8 | 0 | 0 | 0 | 0 |
| 18 | 9 | 9 | 0 | 0 | 0 | 0 |
| 19 | 12 | 12 | 0 | 0 | 0 | 0 |
| 20 | 13 | 13 | 0 | 0 | 0 | 0 |
| 21 | 11 | 11 | 0 | 0 | 0 | 0 |
| 22 | 18 | 18 | 0 | 0 | 0 | 0 |
| 23 | 22 | 22 | 0 | 0 | 0 | 0 |
| 24 | 13 | 13 | 0 | 0 | 0 | 0 |
| 25 | 10 | 10 | 0 | 0 | 0 | 0 |
| 26 | 18 | 18 | 0 | 0 | 0 | 0 |
| 27 | 12 | 12 | 0 | 0 | 0 | 0 |
| 28 | 14 | 14 | 0 | 0 | 0 | 0 |
| 29 | 8 | 8 | 0 | 0 | 0 | 0 |
| 30 | 15 | 15 | 0 | 0 | 0 | 0 |
| 31 | 13 | 13 | 0 | 0 | 0 | 0 |
| 32 | 11 | 11 | 0 | 0 | 0 | 0 |
| 33 | 14 | 14 | 0 | 0 | 0 | 0 |
| 34 | 9 | 9 | 0 | 0 | 0 | 0 |
| 35 | 13 | 13 | 0 | 0 | 0 | 0 |
| 36 | 12 | 12 | 0 | 0 | 0 | 0 |
| 37 | 7 | 7 | 0 | 0 | 0 | 0 |
| 38 | 12 | 12 | 0 | 0 | 0 | 0 |
| 39 | 14 | 14 | 0 | 0 | 0 | 0 |
| 40 | 16 | 16 | 0 | 0 | 0 | 0 |
| 41 | 8 | 8 | 0 | 0 | 0 | 0 |
| 42 | 8 | 8 | 0 | 0 | 0 | 0 |
| 43 | 10 | 10 | 0 | 0 | 0 | 0 |
| 44 | 12 | 12 | 0 | 0 | 0 | 0 |
| 45 | 15 | 15 | 0 | 0 | 0 | 0 |
| 46 | 13 | 13 | 0 | 0 | 0 | 0 |
| 47 | 12 | 12 | 0 | 0 | 0 | 0 |
| 48 | 9 | 9 | 0 | 0 | 0 | 0 |
| 49 | 15 | 15 | 0 | 0 | 0 | 0 |
| 50 | 7 | 7 | 0 | 0 | 0 | 0 |

### pending, kill

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -50 | 8 | 0 | 8 | 0 | 0 | 0 |
| -49 | 12 | 0 | 12 | 0 | 0 | 0 |
| -48 | 13 | 0 | 13 | 0 | 0 | 0 |
| -47 | 14 | 0 | 14 | 0 | 0 | 0 |
| -46 | 13 | 0 | 13 | 0 | 0 | 0 |
| -45 | 11 | 0 | 11 | 0 | 0 | 0 |
| -44 | 15 | 0 | 15 | 0 | 0 | 0 |
| -43 | 13 | 0 | 13 | 0 | 0 | 0 |
| -42 | 7 | 0 | 7 | 0 | 0 | 0 |
| -41 | 12 | 0 | 12 | 0 | 0 | 0 |
| -40 | 10 | 0 | 10 | 0 | 0 | 0 |
| -39 | 10 | 0 | 10 | 0 | 0 | 0 |
| -38 | 15 | 0 | 15 | 0 | 0 | 0 |
| -37 | 13 | 0 | 13 | 0 | 0 | 0 |
| -36 | 9 | 0 | 9 | 0 | 0 | 0 |
| -35 | 9 | 0 | 9 | 0 | 0 | 0 |
| -34 | 15 | 0 | 15 | 0 | 0 | 0 |
| -33 | 9 | 0 | 9 | 0 | 0 | 0 |
| -32 | 11 | 0 | 11 | 0 | 0 | 0 |
| -31 | 7 | 0 | 7 | 0 | 0 | 0 |
| -30 | 15 | 0 | 15 | 0 | 0 | 0 |
| -29 | 12 | 0 | 12 | 0 | 0 | 0 |
| -28 | 14 | 0 | 14 | 0 | 0 | 0 |
| -27 | 11 | 0 | 11 | 0 | 0 | 0 |
| -26 | 8 | 0 | 8 | 0 | 0 | 0 |
| -25 | 15 | 0 | 15 | 0 | 0 | 0 |
| -24 | 9 | 0 | 9 | 0 | 0 | 0 |
| -23 | 14 | 0 | 14 | 0 | 0 | 0 |
| -22 | 11 | 0 | 11 | 0 | 0 | 0 |
| -21 | 17 | 0 | 17 | 0 | 0 | 0 |
| -20 | 13 | 0 | 13 | 0 | 0 | 0 |
| -19 | 12 | 0 | 12 | 0 | 0 | 0 |
| -18 | 10 | 0 | 10 | 0 | 0 | 0 |
| -17 | 12 | 0 | 12 | 0 | 0 | 0 |
| -16 | 13 | 0 | 13 | 0 | 0 | 0 |
| -15 | 14 | 0 | 14 | 0 | 0 | 0 |
| -14 | 14 | 0 | 14 | 0 | 0 | 0 |
| -13 | 11 | 0 | 11 | 0 | 0 | 0 |
| -12 | 13 | 0 | 13 | 0 | 0 | 0 |
| -11 | 7 | 0 | 7 | 0 | 0 | 0 |
| -10 | 15 | 0 | 15 | 0 | 0 | 0 |
| -9 | 11 | 0 | 11 | 0 | 0 | 0 |
| -8 | 9 | 0 | 9 | 0 | 0 | 0 |
| -7 | 13 | 0 | 13 | 0 | 0 | 0 |
| -6 | 15 | 0 | 15 | 0 | 0 | 0 |
| -5 | 12 | 0 | 12 | 0 | 0 | 0 |
| -4 | 12 | 0 | 12 | 0 | 0 | 0 |
| -3 | 12 | 0 | 12 | 0 | 0 | 0 |
| -2 | 13 | 0 | 13 | 0 | 0 | 0 |
| -1 | 13 | 0 | 13 | 0 | 0 | 0 |
| 0 | 7 | 0 | 1 | 0 | 0 | 0 |
| 1 | 9 | 2 | 0 | 0 | 2 | 0 |
| 2 | 10 | 2 | 0 | 0 | 2 | 0 |
| 3 | 12 | 5 | 0 | 0 | 5 | 0 |
| 4 | 13 | 8 | 0 | 0 | 8 | 0 |
| 5 | 14 | 6 | 0 | 0 | 6 | 0 |
| 6 | 13 | 10 | 0 | 0 | 10 | 0 |
| 7 | 15 | 13 | 0 | 0 | 13 | 0 |
| 8 | 10 | 9 | 0 | 0 | 9 | 0 |
| 9 | 8 | 8 | 0 | 0 | 8 | 0 |
| 10 | 11 | 10 | 0 | 0 | 10 | 0 |
| 11 | 10 | 10 | 0 | 0 | 6 | 0 |
| 12 | 14 | 14 | 0 | 0 | 6 | 0 |
| 13 | 15 | 15 | 0 | 0 | 2 | 0 |
| 14 | 13 | 13 | 0 | 0 | 0 | 0 |
| 15 | 18 | 18 | 0 | 0 | 0 | 0 |
| 16 | 9 | 9 | 0 | 0 | 0 | 0 |
| 17 | 15 | 15 | 0 | 0 | 0 | 0 |
| 18 | 11 | 11 | 0 | 0 | 0 | 0 |
| 19 | 11 | 11 | 0 | 0 | 0 | 0 |
| 20 | 13 | 13 | 0 | 0 | 0 | 0 |
| 21 | 11 | 11 | 0 | 0 | 0 | 0 |
| 22 | 14 | 14 | 0 | 0 | 0 | 0 |
| 23 | 13 | 13 | 0 | 0 | 0 | 0 |
| 24 | 13 | 13 | 0 | 0 | 0 | 0 |
| 25 | 10 | 10 | 0 | 0 | 0 | 0 |
| 26 | 11 | 11 | 0 | 0 | 0 | 0 |
| 27 | 12 | 12 | 0 | 0 | 0 | 0 |
| 28 | 11 | 11 | 0 | 0 | 0 | 0 |
| 29 | 12 | 12 | 0 | 0 | 0 | 0 |
| 30 | 14 | 14 | 0 | 0 | 0 | 0 |
| 31 | 14 | 14 | 0 | 0 | 0 | 0 |
| 32 | 9 | 9 | 0 | 0 | 0 | 0 |
| 33 | 15 | 15 | 0 | 0 | 0 | 0 |
| 34 | 13 | 13 | 0 | 0 | 0 | 0 |
| 35 | 10 | 10 | 0 | 0 | 0 | 0 |
| 36 | 11 | 11 | 0 | 0 | 0 | 0 |
| 37 | 15 | 15 | 0 | 0 | 0 | 0 |
| 38 | 15 | 15 | 0 | 0 | 0 | 0 |
| 39 | 13 | 13 | 0 | 0 | 0 | 0 |
| 40 | 8 | 8 | 0 | 0 | 0 | 0 |
| 41 | 11 | 11 | 0 | 0 | 0 | 0 |
| 42 | 11 | 11 | 0 | 0 | 0 | 0 |
| 43 | 15 | 15 | 0 | 0 | 0 | 0 |
| 44 | 9 | 9 | 0 | 0 | 0 | 0 |
| 45 | 12 | 12 | 0 | 0 | 0 | 0 |
| 46 | 10 | 10 | 0 | 0 | 0 | 0 |
| 47 | 11 | 11 | 0 | 0 | 0 | 0 |
| 48 | 11 | 11 | 0 | 0 | 0 | 0 |
| 49 | 12 | 12 | 0 | 0 | 0 | 0 |
| 50 | 12 | 12 | 0 | 0 | 0 | 0 |
| 51 | 1 | 1 | 0 | 0 | 0 | 0 |

### pending, hold

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -50 | 3 | 0 | 3 | 0 | 0 | 0 |
| -49 | 13 | 0 | 13 | 0 | 0 | 0 |
| -48 | 14 | 0 | 14 | 0 | 0 | 0 |
| -47 | 11 | 0 | 11 | 0 | 0 | 0 |
| -46 | 7 | 0 | 7 | 0 | 0 | 0 |
| -45 | 8 | 0 | 8 | 0 | 0 | 0 |
| -44 | 15 | 0 | 15 | 0 | 0 | 0 |
| -43 | 13 | 0 | 13 | 0 | 0 | 0 |
| -42 | 6 | 0 | 6 | 0 | 0 | 0 |
| -41 | 10 | 0 | 10 | 0 | 0 | 0 |
| -40 | 11 | 0 | 11 | 0 | 0 | 0 |
| -39 | 11 | 0 | 11 | 0 | 0 | 0 |
| -38 | 13 | 0 | 13 | 0 | 0 | 0 |
| -37 | 9 | 0 | 9 | 0 | 0 | 0 |
| -36 | 16 | 0 | 16 | 0 | 0 | 0 |
| -35 | 7 | 0 | 7 | 0 | 0 | 0 |
| -34 | 13 | 0 | 13 | 0 | 0 | 0 |
| -33 | 12 | 0 | 12 | 0 | 0 | 0 |
| -32 | 9 | 0 | 9 | 0 | 0 | 0 |
| -31 | 10 | 0 | 10 | 0 | 0 | 0 |
| -30 | 16 | 0 | 16 | 0 | 0 | 0 |
| -29 | 7 | 0 | 7 | 0 | 0 | 0 |
| -28 | 11 | 0 | 11 | 0 | 0 | 0 |
| -27 | 13 | 0 | 13 | 0 | 0 | 0 |
| -26 | 12 | 0 | 12 | 0 | 0 | 0 |
| -25 | 14 | 0 | 14 | 0 | 0 | 0 |
| -24 | 19 | 0 | 19 | 0 | 0 | 0 |
| -23 | 5 | 0 | 5 | 0 | 0 | 0 |
| -22 | 12 | 0 | 12 | 0 | 0 | 0 |
| -21 | 9 | 0 | 9 | 0 | 0 | 0 |
| -20 | 13 | 0 | 13 | 0 | 0 | 0 |
| -19 | 13 | 0 | 13 | 0 | 0 | 0 |
| -18 | 11 | 0 | 11 | 0 | 0 | 0 |
| -17 | 10 | 0 | 10 | 0 | 0 | 0 |
| -16 | 10 | 0 | 10 | 0 | 0 | 0 |
| -15 | 15 | 0 | 15 | 0 | 0 | 0 |
| -14 | 14 | 0 | 14 | 0 | 0 | 0 |
| -13 | 8 | 0 | 8 | 0 | 0 | 0 |
| -12 | 11 | 0 | 11 | 0 | 0 | 0 |
| -11 | 9 | 0 | 9 | 0 | 0 | 0 |
| -10 | 14 | 0 | 14 | 0 | 0 | 0 |
| -9 | 7 | 0 | 7 | 0 | 0 | 0 |
| -8 | 18 | 0 | 18 | 0 | 0 | 0 |
| -7 | 12 | 0 | 12 | 0 | 0 | 0 |
| -6 | 12 | 0 | 12 | 0 | 0 | 0 |
| -5 | 13 | 0 | 13 | 0 | 0 | 0 |
| -4 | 8 | 0 | 8 | 0 | 0 | 0 |
| -3 | 18 | 0 | 18 | 0 | 0 | 0 |
| -2 | 70 | 0 | 70 | 0 | 0 | 0 |
| -1 | 110 | 0 | 110 | 0 | 0 | 0 |
| 0 | 104 | 0 | 104 | 0 | 0 | 0 |
| 1 | 95 | 14 | 81 | 0 | 14 | 0 |
| 2 | 104 | 23 | 81 | 0 | 23 | 0 |
| 3 | 101 | 29 | 72 | 0 | 29 | 0 |
| 4 | 61 | 22 | 39 | 0 | 22 | 0 |
| 5 | 32 | 10 | 22 | 0 | 10 | 0 |
| 6 | 12 | 6 | 6 | 0 | 6 | 0 |
| 7 | 14 | 8 | 6 | 0 | 8 | 0 |
| 8 | 14 | 11 | 3 | 0 | 11 | 0 |
| 9 | 6 | 5 | 1 | 0 | 5 | 0 |
| 10 | 9 | 8 | 1 | 0 | 7 | 0 |
| 11 | 19 | 18 | 1 | 0 | 15 | 0 |
| 12 | 7 | 7 | 0 | 0 | 3 | 0 |
| 13 | 12 | 11 | 1 | 0 | 4 | 0 |
| 14 | 8 | 8 | 0 | 0 | 0 | 0 |
| 15 | 20 | 20 | 0 | 0 | 1 | 0 |
| 16 | 9 | 9 | 0 | 0 | 1 | 0 |
| 17 | 7 | 7 | 0 | 0 | 0 | 0 |
| 18 | 17 | 17 | 0 | 0 | 0 | 0 |
| 19 | 16 | 16 | 0 | 0 | 0 | 0 |
| 20 | 11 | 11 | 0 | 0 | 0 | 0 |
| 21 | 12 | 12 | 0 | 0 | 1 | 0 |
| 22 | 15 | 15 | 0 | 0 | 0 | 0 |
| 23 | 12 | 12 | 0 | 0 | 0 | 0 |
| 24 | 14 | 14 | 0 | 0 | 0 | 0 |
| 25 | 17 | 17 | 0 | 0 | 0 | 0 |
| 26 | 16 | 16 | 0 | 0 | 0 | 0 |
| 27 | 12 | 12 | 0 | 0 | 0 | 0 |
| 28 | 9 | 9 | 0 | 0 | 0 | 0 |
| 29 | 13 | 13 | 0 | 0 | 0 | 0 |
| 30 | 17 | 17 | 0 | 0 | 0 | 0 |
| 31 | 8 | 8 | 0 | 0 | 0 | 0 |
| 32 | 14 | 14 | 0 | 0 | 0 | 0 |
| 33 | 10 | 10 | 0 | 0 | 0 | 0 |
| 34 | 8 | 8 | 0 | 0 | 0 | 0 |
| 35 | 6 | 6 | 0 | 0 | 0 | 0 |
| 36 | 20 | 20 | 0 | 0 | 0 | 0 |
| 37 | 10 | 10 | 0 | 0 | 0 | 0 |
| 38 | 10 | 10 | 0 | 0 | 0 | 0 |
| 39 | 13 | 13 | 0 | 0 | 0 | 0 |
| 40 | 8 | 8 | 0 | 0 | 0 | 0 |
| 41 | 22 | 22 | 0 | 0 | 0 | 0 |
| 42 | 13 | 13 | 0 | 0 | 0 | 0 |
| 43 | 9 | 9 | 0 | 0 | 0 | 0 |
| 44 | 18 | 18 | 0 | 0 | 0 | 0 |
| 45 | 12 | 12 | 0 | 0 | 0 | 0 |
| 46 | 13 | 13 | 0 | 0 | 0 | 0 |
| 47 | 7 | 7 | 0 | 0 | 0 | 0 |
| 48 | 15 | 15 | 0 | 0 | 0 | 0 |
| 49 | 14 | 14 | 0 | 0 | 0 | 0 |
| 50 | 10 | 10 | 0 | 0 | 0 | 0 |
| 51 | 4 | 4 | 0 | 0 | 0 | 0 |
| 52 | 1 | 1 | 0 | 0 | 0 | 0 |
| 54 | 1 | 1 | 0 | 0 | 0 | 0 |

## Times

- Stop command to order on record, kill: median 1.209 ms.
- Stop command to order on record, hold: median 11.412 ms.
- Call sent to call received: median 12.563 ms.
- Check sent to verdict: median 11.166 ms.
- The harness's lateness in stamping the log: not measurable on this build, whose log gives no time of writing.
- One trial, with its setup: median 4.2 s, longest 6.3 s.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 5916 trials.
- First verdicts: abort 50, go 4196, wait 316, — 1354.
- Unanswered checks: 0.
