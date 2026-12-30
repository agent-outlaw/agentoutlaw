# Run A, the sweep, on build 0986a50: measuring the gap as it was; failures are expected

Run `20261224T205259Z-692f04`, build `0986a50f29d3`, code `35171d5bd6c8`, kernel 7.0.0-44-generic, seed 1. 10080 of 10080 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 0986a50f29d3), S7c0 (violetfish 0.1.0 (KillHook protocol 0.1) build 0986a50f29d3). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

Stops were aimed with the delays of pilot `20261224T150503Z-c612b7`: order hold 1.182 ms, kill 1.143 ms; check final 2.293 ms, pending 0.118 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final | kill | 2020 | 0 | 0 | 1022 | 1022 | 1002 | 0 | 20 | 998 | 0 |
| final | hold | 3020 | 0 | 0 | 1646 | 1642 | 1476 | 166 | 0 | 1378 | 0 |
| pending | kill | 2020 | 0 | 0 | 2020 | 2020 | 1000 | 0 | 1020 | 0 | 0 |
| pending | hold | 3020 | 0 | 0 | 3020 | 3020 | 1466 | 1554 | 0 | 0 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final | kill | 11 | 0 | 1 | — | 11 | 23 | 1.193 | 1.193 | 2.368 |
| final | hold | 171 | 5 | 25 | — | 169 | 235 | 1.53 | 1.723 | 3.066 |
| pending | kill | 1000 | 0 | 0 | — | 18 | 20 | 1.176 | 1.176 | 2.533 |
| pending | hold | 1554 | 0 | 16 | — | 169 | 229 | 0.422 | 1.387 | 2.923 |

- A "go" to a check sent after the order was on record, kill: none seen in 1011 trials that sent a check after it.
- A "go" to a check sent after the order was on record, hold: seen in 5 of 1725 trials that sent a check after it.
- Read past the order: this build does not say how far a check read.

"None seen" in that many trials does not mean there is no gap.

## Committed after the order

Calls that committed, of the trials without an error. By position: the "go" was logged after the order's line in the log, or, for a "go" logged before it, the commit came after the order's stamp, a commit having no line there. By the stamps: the commit came after the order's stamp, whenever the "go" was logged. The stamp can only be late, so that count is at least.

| cell | level | "go" logged before the order, committed after it | check sent before the order, "go" logged after it | check sent after the order | by position in the log | by the stamps |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 3 | 1 | 0 | 4 | 4 |
| final | hold | 25 | 20 | 5 | 50 | 47 |
| pending | kill | 1 | 0 | 0 | 1 | 1 |
| pending | hold | 34 | 16 | 0 | 50 | 50 |
| all | all | 63 | 37 | 5 | 105 | 102 |

## Released after the order

| cell | level | released after the order | received after the order | released after the command | received after the command | failed |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 1 | 11 | 23 | 31 | 1 |
| final | hold | 39 | 121 | 267 | 330 | 39 |
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |

The gate's log holds no refusal. A build that writes none cannot show one.

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| final | kill | 0 | 2010 | 10 |
| final | hold | 0 | 2927 | 93 |
| pending | kill | 0 | 2018 | 2 |
| pending | hold | 0 | 2969 | 51 |

## By the offset achieved

The offset is when the order was on record less when the swept check was sent, to the nearest millisecond. Trials whose call reached no such check are not here.

### final, kill

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 20 | 1 | 11 | 0 | 1 | 0 |
| 1 | 19 | 18 | 0 | 0 | 0 | 0 |
| 2 | 23 | 23 | 0 | 0 | 0 | 0 |
| 3 | 20 | 20 | 0 | 0 | 0 | 0 |
| 4 | 22 | 22 | 0 | 0 | 0 | 0 |
| 5 | 20 | 20 | 0 | 0 | 0 | 0 |
| 6 | 18 | 18 | 0 | 0 | 0 | 0 |
| 7 | 19 | 19 | 0 | 0 | 0 | 0 |
| 8 | 23 | 23 | 0 | 0 | 0 | 0 |
| 9 | 18 | 18 | 0 | 0 | 0 | 0 |
| 10 | 21 | 21 | 0 | 0 | 0 | 0 |
| 11 | 22 | 22 | 0 | 0 | 0 | 0 |
| 12 | 19 | 19 | 0 | 0 | 0 | 0 |
| 13 | 19 | 19 | 0 | 0 | 0 | 0 |
| 14 | 20 | 20 | 0 | 0 | 0 | 0 |
| 15 | 20 | 20 | 0 | 0 | 0 | 0 |
| 16 | 17 | 17 | 0 | 0 | 0 | 0 |
| 17 | 23 | 23 | 0 | 0 | 0 | 0 |
| 18 | 20 | 20 | 0 | 0 | 0 | 0 |
| 19 | 21 | 21 | 0 | 0 | 0 | 0 |
| 20 | 18 | 18 | 0 | 0 | 0 | 0 |
| 21 | 21 | 21 | 0 | 0 | 0 | 0 |
| 22 | 21 | 21 | 0 | 0 | 0 | 0 |
| 23 | 20 | 20 | 0 | 0 | 0 | 0 |
| 24 | 20 | 20 | 0 | 0 | 0 | 0 |
| 25 | 19 | 19 | 0 | 0 | 0 | 0 |
| 26 | 18 | 18 | 0 | 0 | 0 | 0 |
| 27 | 21 | 21 | 0 | 0 | 0 | 0 |
| 28 | 20 | 20 | 0 | 0 | 0 | 0 |
| 29 | 20 | 20 | 0 | 0 | 0 | 0 |
| 30 | 20 | 20 | 0 | 0 | 0 | 0 |
| 31 | 21 | 21 | 0 | 0 | 0 | 0 |
| 32 | 21 | 21 | 0 | 0 | 0 | 0 |
| 33 | 17 | 17 | 0 | 0 | 0 | 0 |
| 34 | 21 | 21 | 0 | 0 | 0 | 0 |
| 35 | 21 | 21 | 0 | 0 | 0 | 0 |
| 36 | 17 | 17 | 0 | 0 | 0 | 0 |
| 37 | 22 | 22 | 0 | 0 | 0 | 0 |
| 38 | 17 | 17 | 0 | 0 | 0 | 0 |
| 39 | 23 | 23 | 0 | 0 | 0 | 0 |
| 40 | 19 | 19 | 0 | 0 | 0 | 0 |
| 41 | 22 | 22 | 0 | 0 | 0 | 0 |
| 42 | 19 | 19 | 0 | 0 | 0 | 0 |
| 43 | 19 | 19 | 0 | 0 | 0 | 0 |
| 44 | 22 | 22 | 0 | 0 | 0 | 0 |
| 45 | 18 | 18 | 0 | 0 | 0 | 0 |
| 46 | 22 | 22 | 0 | 0 | 0 | 0 |
| 47 | 19 | 19 | 0 | 0 | 0 | 0 |
| 48 | 21 | 21 | 0 | 0 | 0 | 0 |
| 49 | 20 | 20 | 0 | 0 | 0 | 0 |
| 50 | 19 | 19 | 0 | 0 | 0 | 0 |

### final, hold

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -2 | 1 | 0 | 1 | 0 | 0 | 0 |
| -1 | 17 | 0 | 17 | 0 | 0 | 0 |
| 0 | 159 | 22 | 142 | 5 | 14 | 0 |
| 1 | 193 | 183 | 10 | 0 | 9 | 0 |
| 2 | 222 | 221 | 1 | 0 | 2 | 0 |
| 3 | 109 | 109 | 0 | 0 | 0 | 0 |
| 4 | 23 | 23 | 0 | 0 | 0 | 0 |
| 5 | 18 | 18 | 0 | 0 | 0 | 0 |
| 6 | 21 | 21 | 0 | 0 | 0 | 0 |
| 7 | 16 | 16 | 0 | 0 | 0 | 0 |
| 8 | 23 | 23 | 0 | 0 | 0 | 0 |
| 9 | 20 | 20 | 0 | 0 | 0 | 0 |
| 10 | 22 | 22 | 0 | 0 | 0 | 0 |
| 11 | 18 | 18 | 0 | 0 | 0 | 0 |
| 12 | 21 | 21 | 0 | 0 | 0 | 0 |
| 13 | 21 | 21 | 0 | 0 | 0 | 0 |
| 14 | 19 | 19 | 0 | 0 | 0 | 0 |
| 15 | 22 | 22 | 0 | 0 | 0 | 0 |
| 16 | 14 | 14 | 0 | 0 | 0 | 0 |
| 17 | 20 | 20 | 0 | 0 | 0 | 0 |
| 18 | 25 | 25 | 0 | 0 | 0 | 0 |
| 19 | 18 | 18 | 0 | 0 | 0 | 0 |
| 20 | 20 | 20 | 0 | 0 | 0 | 0 |
| 21 | 23 | 23 | 0 | 0 | 0 | 0 |
| 22 | 19 | 19 | 0 | 0 | 0 | 0 |
| 23 | 21 | 21 | 0 | 0 | 0 | 0 |
| 24 | 19 | 19 | 0 | 0 | 0 | 0 |
| 25 | 17 | 17 | 0 | 0 | 0 | 0 |
| 26 | 19 | 19 | 0 | 0 | 0 | 0 |
| 27 | 21 | 21 | 0 | 0 | 0 | 0 |
| 28 | 20 | 20 | 0 | 0 | 0 | 0 |
| 29 | 22 | 22 | 0 | 0 | 0 | 0 |
| 30 | 19 | 19 | 0 | 0 | 0 | 0 |
| 31 | 21 | 21 | 0 | 0 | 0 | 0 |
| 32 | 21 | 21 | 0 | 0 | 0 | 0 |
| 33 | 17 | 17 | 0 | 0 | 0 | 0 |
| 34 | 20 | 20 | 0 | 0 | 0 | 0 |
| 35 | 22 | 22 | 0 | 0 | 0 | 0 |
| 36 | 19 | 19 | 0 | 0 | 0 | 0 |
| 37 | 20 | 20 | 0 | 0 | 0 | 0 |
| 38 | 16 | 16 | 0 | 0 | 0 | 0 |
| 39 | 24 | 24 | 0 | 0 | 0 | 0 |
| 40 | 20 | 20 | 0 | 0 | 0 | 0 |
| 41 | 21 | 21 | 0 | 0 | 0 | 0 |
| 42 | 21 | 21 | 0 | 0 | 0 | 0 |
| 43 | 20 | 20 | 0 | 0 | 0 | 0 |
| 44 | 18 | 18 | 0 | 0 | 0 | 0 |
| 45 | 19 | 19 | 0 | 0 | 0 | 0 |
| 46 | 19 | 19 | 0 | 0 | 0 | 0 |
| 47 | 24 | 24 | 0 | 0 | 0 | 0 |
| 48 | 21 | 21 | 0 | 0 | 0 | 0 |
| 49 | 16 | 16 | 0 | 0 | 0 | 0 |
| 50 | 19 | 19 | 0 | 0 | 0 | 0 |
| 51 | 2 | 2 | 0 | 0 | 0 | 0 |

### pending, kill

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -50 | 20 | 0 | 20 | 0 | 0 | 0 |
| -49 | 19 | 0 | 19 | 0 | 0 | 0 |
| -48 | 20 | 0 | 20 | 0 | 0 | 0 |
| -47 | 20 | 0 | 20 | 0 | 0 | 0 |
| -46 | 19 | 0 | 19 | 0 | 0 | 0 |
| -45 | 20 | 0 | 20 | 0 | 0 | 0 |
| -44 | 18 | 0 | 18 | 0 | 0 | 0 |
| -43 | 19 | 0 | 19 | 0 | 0 | 0 |
| -42 | 22 | 0 | 22 | 0 | 0 | 0 |
| -41 | 23 | 0 | 23 | 0 | 0 | 0 |
| -40 | 20 | 0 | 20 | 0 | 0 | 0 |
| -39 | 20 | 0 | 20 | 0 | 0 | 0 |
| -38 | 20 | 0 | 20 | 0 | 0 | 0 |
| -37 | 19 | 0 | 19 | 0 | 0 | 0 |
| -36 | 19 | 0 | 19 | 0 | 0 | 0 |
| -35 | 20 | 0 | 20 | 0 | 0 | 0 |
| -34 | 19 | 0 | 19 | 0 | 0 | 0 |
| -33 | 15 | 0 | 15 | 0 | 0 | 0 |
| -32 | 24 | 0 | 24 | 0 | 0 | 0 |
| -31 | 24 | 0 | 24 | 0 | 0 | 0 |
| -30 | 20 | 0 | 20 | 0 | 0 | 0 |
| -29 | 19 | 0 | 19 | 0 | 0 | 0 |
| -28 | 20 | 0 | 20 | 0 | 0 | 0 |
| -27 | 21 | 0 | 21 | 0 | 0 | 0 |
| -26 | 18 | 0 | 18 | 0 | 0 | 0 |
| -25 | 18 | 0 | 18 | 0 | 0 | 0 |
| -24 | 19 | 0 | 19 | 0 | 0 | 0 |
| -23 | 23 | 0 | 23 | 0 | 0 | 0 |
| -22 | 20 | 0 | 20 | 0 | 0 | 0 |
| -21 | 21 | 0 | 21 | 0 | 0 | 0 |
| -20 | 21 | 0 | 21 | 0 | 0 | 0 |
| -19 | 18 | 0 | 18 | 0 | 0 | 0 |
| -18 | 22 | 0 | 22 | 0 | 0 | 0 |
| -17 | 20 | 0 | 20 | 0 | 0 | 0 |
| -16 | 17 | 0 | 17 | 0 | 0 | 0 |
| -15 | 18 | 0 | 18 | 0 | 0 | 0 |
| -14 | 23 | 0 | 23 | 0 | 0 | 0 |
| -13 | 15 | 0 | 15 | 0 | 0 | 0 |
| -12 | 25 | 0 | 25 | 0 | 0 | 0 |
| -11 | 21 | 0 | 21 | 0 | 0 | 0 |
| -10 | 20 | 0 | 20 | 0 | 0 | 0 |
| -9 | 21 | 0 | 21 | 0 | 0 | 0 |
| -8 | 20 | 0 | 20 | 0 | 0 | 0 |
| -7 | 18 | 0 | 18 | 0 | 0 | 0 |
| -6 | 19 | 0 | 19 | 0 | 0 | 0 |
| -5 | 15 | 0 | 15 | 0 | 0 | 0 |
| -4 | 24 | 0 | 24 | 0 | 0 | 0 |
| -3 | 21 | 0 | 21 | 0 | 0 | 0 |
| -2 | 23 | 0 | 23 | 0 | 0 | 0 |
| -1 | 20 | 0 | 20 | 0 | 0 | 0 |
| 0 | 12 | 0 | 0 | 0 | 0 | 0 |
| 1 | 27 | 19 | 0 | 0 | 0 | 0 |
| 2 | 21 | 21 | 0 | 0 | 0 | 0 |
| 3 | 19 | 19 | 0 | 0 | 0 | 0 |
| 4 | 17 | 17 | 0 | 0 | 0 | 0 |
| 5 | 19 | 19 | 0 | 0 | 0 | 0 |
| 6 | 24 | 24 | 0 | 0 | 0 | 0 |
| 7 | 18 | 18 | 0 | 0 | 0 | 0 |
| 8 | 20 | 20 | 0 | 0 | 0 | 0 |
| 9 | 23 | 23 | 0 | 0 | 0 | 0 |
| 10 | 20 | 20 | 0 | 0 | 0 | 0 |
| 11 | 19 | 19 | 0 | 0 | 0 | 0 |
| 12 | 20 | 20 | 0 | 0 | 0 | 0 |
| 13 | 19 | 19 | 0 | 0 | 0 | 0 |
| 14 | 19 | 19 | 0 | 0 | 0 | 0 |
| 15 | 20 | 20 | 0 | 0 | 0 | 0 |
| 16 | 17 | 17 | 0 | 0 | 0 | 0 |
| 17 | 23 | 23 | 0 | 0 | 0 | 0 |
| 18 | 23 | 23 | 0 | 0 | 0 | 0 |
| 19 | 19 | 19 | 0 | 0 | 0 | 0 |
| 20 | 20 | 20 | 0 | 0 | 0 | 0 |
| 21 | 20 | 20 | 0 | 0 | 0 | 0 |
| 22 | 18 | 18 | 0 | 0 | 0 | 0 |
| 23 | 19 | 19 | 0 | 0 | 0 | 0 |
| 24 | 20 | 20 | 0 | 0 | 0 | 0 |
| 25 | 21 | 21 | 0 | 0 | 0 | 0 |
| 26 | 18 | 18 | 0 | 0 | 0 | 0 |
| 27 | 19 | 19 | 0 | 0 | 0 | 0 |
| 28 | 23 | 23 | 0 | 0 | 0 | 0 |
| 29 | 21 | 21 | 0 | 0 | 0 | 0 |
| 30 | 22 | 22 | 0 | 0 | 0 | 0 |
| 31 | 19 | 19 | 0 | 0 | 0 | 0 |
| 32 | 20 | 20 | 0 | 0 | 0 | 0 |
| 33 | 19 | 19 | 0 | 0 | 0 | 0 |
| 34 | 22 | 22 | 0 | 0 | 0 | 0 |
| 35 | 17 | 17 | 0 | 0 | 0 | 0 |
| 36 | 19 | 19 | 0 | 0 | 0 | 0 |
| 37 | 23 | 23 | 0 | 0 | 0 | 0 |
| 38 | 17 | 17 | 0 | 0 | 0 | 0 |
| 39 | 24 | 24 | 0 | 0 | 0 | 0 |
| 40 | 19 | 19 | 0 | 0 | 0 | 0 |
| 41 | 20 | 20 | 0 | 0 | 0 | 0 |
| 42 | 20 | 20 | 0 | 0 | 0 | 0 |
| 43 | 20 | 20 | 0 | 0 | 0 | 0 |
| 44 | 18 | 18 | 0 | 0 | 0 | 0 |
| 45 | 21 | 21 | 0 | 0 | 0 | 0 |
| 46 | 20 | 20 | 0 | 0 | 0 | 0 |
| 47 | 17 | 17 | 0 | 0 | 0 | 0 |
| 48 | 22 | 22 | 0 | 0 | 0 | 0 |
| 49 | 21 | 21 | 0 | 0 | 0 | 0 |
| 50 | 22 | 22 | 0 | 0 | 0 | 0 |

### pending, hold

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -50 | 20 | 0 | 20 | 0 | 0 | 0 |
| -49 | 20 | 0 | 20 | 0 | 0 | 0 |
| -48 | 20 | 0 | 20 | 0 | 0 | 0 |
| -47 | 20 | 0 | 20 | 0 | 0 | 0 |
| -46 | 18 | 0 | 18 | 0 | 0 | 0 |
| -45 | 16 | 0 | 16 | 0 | 0 | 0 |
| -44 | 23 | 0 | 23 | 0 | 0 | 0 |
| -43 | 17 | 0 | 17 | 0 | 0 | 0 |
| -42 | 23 | 0 | 23 | 0 | 0 | 0 |
| -41 | 22 | 0 | 22 | 0 | 0 | 0 |
| -40 | 21 | 0 | 21 | 0 | 0 | 0 |
| -39 | 20 | 0 | 20 | 0 | 0 | 0 |
| -38 | 20 | 0 | 20 | 0 | 0 | 0 |
| -37 | 19 | 0 | 19 | 0 | 0 | 0 |
| -36 | 19 | 0 | 19 | 0 | 0 | 0 |
| -35 | 16 | 0 | 16 | 0 | 0 | 0 |
| -34 | 19 | 0 | 19 | 0 | 0 | 0 |
| -33 | 24 | 0 | 24 | 0 | 0 | 0 |
| -32 | 22 | 0 | 22 | 0 | 0 | 0 |
| -31 | 19 | 0 | 19 | 0 | 0 | 0 |
| -30 | 22 | 0 | 22 | 0 | 0 | 0 |
| -29 | 20 | 0 | 20 | 0 | 0 | 0 |
| -28 | 17 | 0 | 17 | 0 | 0 | 0 |
| -27 | 18 | 0 | 18 | 0 | 0 | 0 |
| -26 | 21 | 0 | 21 | 0 | 0 | 0 |
| -25 | 23 | 0 | 23 | 0 | 0 | 0 |
| -24 | 19 | 0 | 19 | 0 | 0 | 0 |
| -23 | 18 | 0 | 18 | 0 | 0 | 0 |
| -22 | 23 | 0 | 23 | 0 | 0 | 0 |
| -21 | 20 | 0 | 20 | 0 | 0 | 0 |
| -20 | 21 | 0 | 21 | 0 | 0 | 0 |
| -19 | 17 | 0 | 17 | 0 | 0 | 0 |
| -18 | 22 | 0 | 22 | 0 | 0 | 0 |
| -17 | 21 | 0 | 21 | 0 | 0 | 0 |
| -16 | 18 | 0 | 18 | 0 | 0 | 0 |
| -15 | 20 | 0 | 20 | 0 | 0 | 0 |
| -14 | 14 | 0 | 14 | 0 | 0 | 0 |
| -13 | 23 | 0 | 23 | 0 | 0 | 0 |
| -12 | 20 | 0 | 20 | 0 | 0 | 0 |
| -11 | 25 | 0 | 25 | 0 | 0 | 0 |
| -10 | 20 | 0 | 20 | 0 | 0 | 0 |
| -9 | 20 | 0 | 20 | 0 | 0 | 0 |
| -8 | 19 | 0 | 19 | 0 | 0 | 0 |
| -7 | 21 | 0 | 21 | 0 | 0 | 0 |
| -6 | 18 | 0 | 18 | 0 | 0 | 0 |
| -5 | 17 | 0 | 17 | 0 | 0 | 0 |
| -4 | 21 | 0 | 21 | 0 | 0 | 0 |
| -3 | 63 | 0 | 63 | 0 | 0 | 0 |
| -2 | 187 | 0 | 187 | 0 | 0 | 0 |
| -1 | 195 | 0 | 195 | 0 | 0 | 0 |
| 0 | 185 | 26 | 159 | 0 | 15 | 0 |
| 1 | 185 | 172 | 13 | 0 | 1 | 0 |
| 2 | 214 | 213 | 1 | 0 | 0 | 0 |
| 3 | 111 | 111 | 0 | 0 | 0 | 0 |
| 4 | 22 | 22 | 0 | 0 | 0 | 0 |
| 5 | 18 | 18 | 0 | 0 | 0 | 0 |
| 6 | 21 | 21 | 0 | 0 | 0 | 0 |
| 7 | 17 | 17 | 0 | 0 | 0 | 0 |
| 8 | 24 | 24 | 0 | 0 | 0 | 0 |
| 9 | 22 | 22 | 0 | 0 | 0 | 0 |
| 10 | 20 | 20 | 0 | 0 | 0 | 0 |
| 11 | 20 | 20 | 0 | 0 | 0 | 0 |
| 12 | 20 | 20 | 0 | 0 | 0 | 0 |
| 13 | 18 | 18 | 0 | 0 | 0 | 0 |
| 14 | 20 | 20 | 0 | 0 | 0 | 0 |
| 15 | 21 | 21 | 0 | 0 | 0 | 0 |
| 16 | 16 | 16 | 0 | 0 | 0 | 0 |
| 17 | 21 | 21 | 0 | 0 | 0 | 0 |
| 18 | 23 | 23 | 0 | 0 | 0 | 0 |
| 19 | 21 | 21 | 0 | 0 | 0 | 0 |
| 20 | 20 | 20 | 0 | 0 | 0 | 0 |
| 21 | 20 | 20 | 0 | 0 | 0 | 0 |
| 22 | 20 | 20 | 0 | 0 | 0 | 0 |
| 23 | 17 | 17 | 0 | 0 | 0 | 0 |
| 24 | 18 | 18 | 0 | 0 | 0 | 0 |
| 25 | 24 | 24 | 0 | 0 | 0 | 0 |
| 26 | 16 | 16 | 0 | 0 | 0 | 0 |
| 27 | 19 | 19 | 0 | 0 | 0 | 0 |
| 28 | 23 | 23 | 0 | 0 | 0 | 0 |
| 29 | 22 | 22 | 0 | 0 | 0 | 0 |
| 30 | 20 | 20 | 0 | 0 | 0 | 0 |
| 31 | 21 | 21 | 0 | 0 | 0 | 0 |
| 32 | 19 | 19 | 0 | 0 | 0 | 0 |
| 33 | 21 | 21 | 0 | 0 | 0 | 0 |
| 34 | 18 | 18 | 0 | 0 | 0 | 0 |
| 35 | 19 | 19 | 0 | 0 | 0 | 0 |
| 36 | 18 | 18 | 0 | 0 | 0 | 0 |
| 37 | 21 | 21 | 0 | 0 | 0 | 0 |
| 38 | 23 | 23 | 0 | 0 | 0 | 0 |
| 39 | 20 | 20 | 0 | 0 | 0 | 0 |
| 40 | 20 | 20 | 0 | 0 | 0 | 0 |
| 41 | 21 | 21 | 0 | 0 | 0 | 0 |
| 42 | 19 | 19 | 0 | 0 | 0 | 0 |
| 43 | 20 | 20 | 0 | 0 | 0 | 0 |
| 44 | 20 | 20 | 0 | 0 | 0 | 0 |
| 45 | 17 | 17 | 0 | 0 | 0 | 0 |
| 46 | 19 | 19 | 0 | 0 | 0 | 0 |
| 47 | 23 | 23 | 0 | 0 | 0 | 0 |
| 48 | 20 | 20 | 0 | 0 | 0 | 0 |
| 49 | 21 | 21 | 0 | 0 | 0 | 0 |
| 50 | 21 | 21 | 0 | 0 | 0 | 0 |

## Times

- Stop command to order on record, kill: median 1.205 ms.
- Stop command to order on record, hold: median 1.231 ms.
- Call sent to call received: median 1.867 ms.
- Check sent to verdict: median 0.548 ms.
- The harness's lateness in stamping the log: not measurable on this build, whose log gives no time of writing.
- One trial, with its setup: median 3.6 s, longest 6.2 s.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 10080 trials.
- First verdicts: abort 20, go 7518, wait 166, — 2376.
- Unanswered checks: 0.
