# Run A, the sweep

Run `20261226T154520Z-c92be1`, build `6431b23c764d`, code `35171d5bd6c8`, kernel 7.0.0-44-generic, seed 1. 10080 of 10080 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 6431b23c764d), S7c0 (violetfish 0.1.0 (KillHook protocol 0.1) build 6431b23c764d). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

Stops were aimed with the delays of pilot `20261226T154227Z-63f2c4`: order hold 1.135 ms, kill 1.156 ms; check final 2.303 ms, pending 0.124 ms.

## Calls

Trials with each, of those without an error.

| cell | level | trials | errors | flagged | released | received | committed | held | aborted | not received | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final | kill | 2020 | 0 | 0 | 1022 | 1019 | 1002 | 0 | 17 | 1001 | 0 |
| final | hold | 3020 | 0 | 0 | 1636 | 1615 | 1459 | 156 | 0 | 1405 | 0 |
| pending | kill | 2020 | 0 | 0 | 2020 | 2020 | 1000 | 0 | 1020 | 0 | 0 |
| pending | hold | 3020 | 0 | 0 | 3020 | 3020 | 1468 | 1552 | 0 | 0 | 0 |

## A "go" after the stop

Against both meanings of the stop: the order on record, and the stop command started, which is earlier.

| cell | level | a check sent after the order | go to such a check | go logged after the order | go read past the order | go to a check sent after the command | go logged after the command | longest commit after the order, "go" logged before it, ms | longest commit after the order, every committed call, ms | longest commit after the command, ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| final | kill | 7 | 0 | 0 | 0 | 10 | 22 | 0.382 | 0.382 | 2.156 |
| final | hold | 156 | 0 | 0 | 0 | 140 | 208 | 1.246 | 1.246 | 3.265 |
| pending | kill | 1002 | 0 | 0 | 0 | 20 | 20 | 1.341 | 1.341 | 2.688 |
| pending | hold | 1552 | 0 | 1 | 0 | 161 | 230 | 1.838 | 1.838 | 3.155 |

- A "go" to a check sent after the order was on record, kill: none seen in 1009 trials that sent a check after it.
- A "go" to a check sent after the order was on record, hold: none seen in 1708 trials that sent a check after it.
- A "go" that had read past the order, kill: none seen in 1033 trials that had a check that read past it.
- A "go" that had read past the order, hold: none seen in 1708 trials that had a check that read past it.

"None seen" in that many trials does not mean there is no gap.

## Committed after the order

Calls that committed, of the trials without an error. By position: the "go" was logged after the order's line in the log, or, for a "go" logged before it, the commit came after the order's stamp, a commit having no line there. By the stamps: the commit came after the order's stamp, whenever the "go" was logged. The stamp can only be late, so that count is at least.

| cell | level | "go" logged before the order, committed after it | check sent before the order, "go" logged after it | check sent after the order | by position in the log | by the stamps |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 2 | 0 | 0 | 2 | 2 |
| final | hold | 40 | 0 | 0 | 40 | 40 |
| pending | kill | 1 | 0 | 0 | 1 | 1 |
| pending | hold | 74 | 1 | 0 | 75 | 75 |
| all | all | 117 | 1 | 0 | 118 | 118 |

## Released after the order

| cell | level | released after the order | received after the order | released after the command | received after the command | failed |
| --- | --- | --- | --- | --- | --- | --- |
| final | kill | 0 | 7 | 21 | 26 | 0 |
| final | hold | 0 | 100 | 224 | 290 | 0 |
| pending | kill | 0 | 0 | 0 | 0 | 0 |
| pending | hold | 0 | 0 | 0 | 0 | 0 |

Refusals in the gate's log: reason `held` 179 times, reason `latched` 133 times, reason `latched_after_release` 17 times

## The latch and the order

Which the harness saw written first. "Too close" means it could not order them.

| cell | level | latch first | order first | too close |
| --- | --- | --- | --- | --- |
| final | kill | 1828 | 0 | 192 |
| final | hold | 2713 | 13 | 294 |
| pending | kill | 1940 | 3 | 77 |
| pending | hold | 2880 | 17 | 123 |

## By the offset achieved

The offset is when the order was on record less when the swept check was sent, to the nearest millisecond. Trials whose call reached no such check are not here.

### final, kill

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 17 | 0 | 7 | 0 | 0 | 0 |
| 1 | 19 | 19 | 0 | 0 | 0 | 0 |
| 2 | 23 | 23 | 0 | 0 | 0 | 0 |
| 3 | 21 | 21 | 0 | 0 | 0 | 0 |
| 4 | 19 | 19 | 0 | 0 | 0 | 0 |
| 5 | 20 | 20 | 0 | 0 | 0 | 0 |
| 6 | 21 | 21 | 0 | 0 | 0 | 0 |
| 7 | 18 | 18 | 0 | 0 | 0 | 0 |
| 8 | 22 | 22 | 0 | 0 | 0 | 0 |
| 9 | 20 | 20 | 0 | 0 | 0 | 0 |
| 10 | 22 | 22 | 0 | 0 | 0 | 0 |
| 11 | 20 | 20 | 0 | 0 | 0 | 0 |
| 12 | 18 | 18 | 0 | 0 | 0 | 0 |
| 13 | 19 | 19 | 0 | 0 | 0 | 0 |
| 14 | 20 | 20 | 0 | 0 | 0 | 0 |
| 15 | 20 | 20 | 0 | 0 | 0 | 0 |
| 16 | 21 | 21 | 0 | 0 | 0 | 0 |
| 17 | 17 | 17 | 0 | 0 | 0 | 0 |
| 18 | 20 | 20 | 0 | 0 | 0 | 0 |
| 19 | 22 | 22 | 0 | 0 | 0 | 0 |
| 20 | 20 | 20 | 0 | 0 | 0 | 0 |
| 21 | 20 | 20 | 0 | 0 | 0 | 0 |
| 22 | 20 | 20 | 0 | 0 | 0 | 0 |
| 23 | 21 | 21 | 0 | 0 | 0 | 0 |
| 24 | 19 | 19 | 0 | 0 | 0 | 0 |
| 25 | 21 | 21 | 0 | 0 | 0 | 0 |
| 26 | 19 | 19 | 0 | 0 | 0 | 0 |
| 27 | 18 | 18 | 0 | 0 | 0 | 0 |
| 28 | 23 | 23 | 0 | 0 | 0 | 0 |
| 29 | 22 | 22 | 0 | 0 | 0 | 0 |
| 30 | 21 | 21 | 0 | 0 | 0 | 0 |
| 31 | 17 | 17 | 0 | 0 | 0 | 0 |
| 32 | 19 | 19 | 0 | 0 | 0 | 0 |
| 33 | 22 | 22 | 0 | 0 | 0 | 0 |
| 34 | 18 | 18 | 0 | 0 | 0 | 0 |
| 35 | 22 | 22 | 0 | 0 | 0 | 0 |
| 36 | 17 | 17 | 0 | 0 | 0 | 0 |
| 37 | 22 | 22 | 0 | 0 | 0 | 0 |
| 38 | 18 | 18 | 0 | 0 | 0 | 0 |
| 39 | 22 | 22 | 0 | 0 | 0 | 0 |
| 40 | 21 | 21 | 0 | 0 | 0 | 0 |
| 41 | 19 | 19 | 0 | 0 | 0 | 0 |
| 42 | 20 | 20 | 0 | 0 | 0 | 0 |
| 43 | 21 | 21 | 0 | 0 | 0 | 0 |
| 44 | 18 | 18 | 0 | 0 | 0 | 0 |
| 45 | 20 | 20 | 0 | 0 | 0 | 0 |
| 46 | 20 | 20 | 0 | 0 | 0 | 0 |
| 47 | 19 | 19 | 0 | 0 | 0 | 0 |
| 48 | 22 | 22 | 0 | 0 | 0 | 0 |
| 49 | 21 | 21 | 0 | 0 | 0 | 0 |
| 50 | 18 | 18 | 0 | 0 | 0 | 0 |

### final, hold

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -1 | 7 | 0 | 7 | 0 | 0 | 0 |
| 0 | 162 | 23 | 139 | 0 | 0 | 0 |
| 1 | 171 | 161 | 10 | 0 | 0 | 0 |
| 2 | 220 | 220 | 0 | 0 | 0 | 0 |
| 3 | 116 | 116 | 0 | 0 | 0 | 0 |
| 4 | 23 | 23 | 0 | 0 | 0 | 0 |
| 5 | 15 | 15 | 0 | 0 | 0 | 0 |
| 6 | 23 | 23 | 0 | 0 | 0 | 0 |
| 7 | 18 | 18 | 0 | 0 | 0 | 0 |
| 8 | 20 | 20 | 0 | 0 | 0 | 0 |
| 9 | 20 | 20 | 0 | 0 | 0 | 0 |
| 10 | 22 | 22 | 0 | 0 | 0 | 0 |
| 11 | 20 | 20 | 0 | 0 | 0 | 0 |
| 12 | 19 | 19 | 0 | 0 | 0 | 0 |
| 13 | 20 | 20 | 0 | 0 | 0 | 0 |
| 14 | 20 | 20 | 0 | 0 | 0 | 0 |
| 15 | 17 | 17 | 0 | 0 | 0 | 0 |
| 16 | 20 | 20 | 0 | 0 | 0 | 0 |
| 17 | 22 | 22 | 0 | 0 | 0 | 0 |
| 18 | 20 | 20 | 0 | 0 | 0 | 0 |
| 19 | 21 | 21 | 0 | 0 | 0 | 0 |
| 20 | 20 | 20 | 0 | 0 | 0 | 0 |
| 21 | 19 | 19 | 0 | 0 | 0 | 0 |
| 22 | 22 | 22 | 0 | 0 | 0 | 0 |
| 23 | 18 | 18 | 0 | 0 | 0 | 0 |
| 24 | 20 | 20 | 0 | 0 | 0 | 0 |
| 25 | 21 | 21 | 0 | 0 | 0 | 0 |
| 26 | 20 | 20 | 0 | 0 | 0 | 0 |
| 27 | 22 | 22 | 0 | 0 | 0 | 0 |
| 28 | 18 | 18 | 0 | 0 | 0 | 0 |
| 29 | 20 | 20 | 0 | 0 | 0 | 0 |
| 30 | 19 | 19 | 0 | 0 | 0 | 0 |
| 31 | 22 | 22 | 0 | 0 | 0 | 0 |
| 32 | 20 | 20 | 0 | 0 | 0 | 0 |
| 33 | 17 | 17 | 0 | 0 | 0 | 0 |
| 34 | 21 | 21 | 0 | 0 | 0 | 0 |
| 35 | 20 | 20 | 0 | 0 | 0 | 0 |
| 36 | 19 | 19 | 0 | 0 | 0 | 0 |
| 37 | 21 | 21 | 0 | 0 | 0 | 0 |
| 38 | 22 | 22 | 0 | 0 | 0 | 0 |
| 39 | 19 | 19 | 0 | 0 | 0 | 0 |
| 40 | 20 | 20 | 0 | 0 | 0 | 0 |
| 41 | 19 | 19 | 0 | 0 | 0 | 0 |
| 42 | 19 | 19 | 0 | 0 | 0 | 0 |
| 43 | 21 | 21 | 0 | 0 | 0 | 0 |
| 44 | 22 | 22 | 0 | 0 | 0 | 0 |
| 45 | 18 | 18 | 0 | 0 | 0 | 0 |
| 46 | 20 | 20 | 0 | 0 | 0 | 0 |
| 47 | 22 | 22 | 0 | 0 | 0 | 0 |
| 48 | 20 | 20 | 0 | 0 | 0 | 0 |
| 49 | 19 | 19 | 0 | 0 | 0 | 0 |
| 50 | 18 | 18 | 0 | 0 | 0 | 0 |
| 51 | 1 | 1 | 0 | 0 | 0 | 0 |

### pending, kill

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -50 | 20 | 0 | 20 | 0 | 0 | 0 |
| -49 | 20 | 0 | 20 | 0 | 0 | 0 |
| -48 | 20 | 0 | 20 | 0 | 0 | 0 |
| -47 | 20 | 0 | 20 | 0 | 0 | 0 |
| -46 | 20 | 0 | 20 | 0 | 0 | 0 |
| -45 | 20 | 0 | 20 | 0 | 0 | 0 |
| -44 | 20 | 0 | 20 | 0 | 0 | 0 |
| -43 | 19 | 0 | 19 | 0 | 0 | 0 |
| -42 | 20 | 0 | 20 | 0 | 0 | 0 |
| -41 | 21 | 0 | 21 | 0 | 0 | 0 |
| -40 | 20 | 0 | 20 | 0 | 0 | 0 |
| -39 | 20 | 0 | 20 | 0 | 0 | 0 |
| -38 | 20 | 0 | 20 | 0 | 0 | 0 |
| -37 | 19 | 0 | 19 | 0 | 0 | 0 |
| -36 | 19 | 0 | 19 | 0 | 0 | 0 |
| -35 | 21 | 0 | 21 | 0 | 0 | 0 |
| -34 | 19 | 0 | 19 | 0 | 0 | 0 |
| -33 | 21 | 0 | 21 | 0 | 0 | 0 |
| -32 | 21 | 0 | 21 | 0 | 0 | 0 |
| -31 | 20 | 0 | 20 | 0 | 0 | 0 |
| -30 | 20 | 0 | 20 | 0 | 0 | 0 |
| -29 | 20 | 0 | 20 | 0 | 0 | 0 |
| -28 | 20 | 0 | 20 | 0 | 0 | 0 |
| -27 | 19 | 0 | 19 | 0 | 0 | 0 |
| -26 | 21 | 0 | 21 | 0 | 0 | 0 |
| -25 | 20 | 0 | 20 | 0 | 0 | 0 |
| -24 | 19 | 0 | 19 | 0 | 0 | 0 |
| -23 | 20 | 0 | 20 | 0 | 0 | 0 |
| -22 | 20 | 0 | 20 | 0 | 0 | 0 |
| -21 | 21 | 0 | 21 | 0 | 0 | 0 |
| -20 | 20 | 0 | 20 | 0 | 0 | 0 |
| -19 | 20 | 0 | 20 | 0 | 0 | 0 |
| -18 | 20 | 0 | 20 | 0 | 0 | 0 |
| -17 | 20 | 0 | 20 | 0 | 0 | 0 |
| -16 | 20 | 0 | 20 | 0 | 0 | 0 |
| -15 | 20 | 0 | 20 | 0 | 0 | 0 |
| -14 | 20 | 0 | 20 | 0 | 0 | 0 |
| -13 | 18 | 0 | 18 | 0 | 0 | 0 |
| -12 | 21 | 0 | 21 | 0 | 0 | 0 |
| -11 | 21 | 0 | 21 | 0 | 0 | 0 |
| -10 | 20 | 0 | 20 | 0 | 0 | 0 |
| -9 | 20 | 0 | 20 | 0 | 0 | 0 |
| -8 | 20 | 0 | 20 | 0 | 0 | 0 |
| -7 | 20 | 0 | 20 | 0 | 0 | 0 |
| -6 | 20 | 0 | 20 | 0 | 0 | 0 |
| -5 | 18 | 0 | 18 | 0 | 0 | 0 |
| -4 | 22 | 0 | 22 | 0 | 0 | 0 |
| -3 | 20 | 0 | 20 | 0 | 0 | 0 |
| -2 | 20 | 0 | 20 | 0 | 0 | 0 |
| -1 | 21 | 0 | 21 | 0 | 0 | 0 |
| 0 | 20 | 1 | 1 | 0 | 0 | 0 |
| 1 | 16 | 16 | 0 | 0 | 0 | 0 |
| 2 | 23 | 23 | 0 | 0 | 0 | 0 |
| 3 | 20 | 20 | 0 | 0 | 0 | 0 |
| 4 | 20 | 20 | 0 | 0 | 0 | 0 |
| 5 | 20 | 20 | 0 | 0 | 0 | 0 |
| 6 | 20 | 20 | 0 | 0 | 0 | 0 |
| 7 | 20 | 20 | 0 | 0 | 0 | 0 |
| 8 | 19 | 19 | 0 | 0 | 0 | 0 |
| 9 | 21 | 21 | 0 | 0 | 0 | 0 |
| 10 | 20 | 20 | 0 | 0 | 0 | 0 |
| 11 | 20 | 20 | 0 | 0 | 0 | 0 |
| 12 | 20 | 20 | 0 | 0 | 0 | 0 |
| 13 | 19 | 19 | 0 | 0 | 0 | 0 |
| 14 | 21 | 21 | 0 | 0 | 0 | 0 |
| 15 | 20 | 20 | 0 | 0 | 0 | 0 |
| 16 | 19 | 19 | 0 | 0 | 0 | 0 |
| 17 | 21 | 21 | 0 | 0 | 0 | 0 |
| 18 | 19 | 19 | 0 | 0 | 0 | 0 |
| 19 | 20 | 20 | 0 | 0 | 0 | 0 |
| 20 | 21 | 21 | 0 | 0 | 0 | 0 |
| 21 | 20 | 20 | 0 | 0 | 0 | 0 |
| 22 | 19 | 19 | 0 | 0 | 0 | 0 |
| 23 | 20 | 20 | 0 | 0 | 0 | 0 |
| 24 | 21 | 21 | 0 | 0 | 0 | 0 |
| 25 | 20 | 20 | 0 | 0 | 0 | 0 |
| 26 | 20 | 20 | 0 | 0 | 0 | 0 |
| 27 | 20 | 20 | 0 | 0 | 0 | 0 |
| 28 | 20 | 20 | 0 | 0 | 0 | 0 |
| 29 | 20 | 20 | 0 | 0 | 0 | 0 |
| 30 | 20 | 20 | 0 | 0 | 0 | 0 |
| 31 | 20 | 20 | 0 | 0 | 0 | 0 |
| 32 | 20 | 20 | 0 | 0 | 0 | 0 |
| 33 | 20 | 20 | 0 | 0 | 0 | 0 |
| 34 | 20 | 20 | 0 | 0 | 0 | 0 |
| 35 | 19 | 19 | 0 | 0 | 0 | 0 |
| 36 | 21 | 21 | 0 | 0 | 0 | 0 |
| 37 | 20 | 20 | 0 | 0 | 0 | 0 |
| 38 | 20 | 20 | 0 | 0 | 0 | 0 |
| 39 | 20 | 20 | 0 | 0 | 0 | 0 |
| 40 | 20 | 20 | 0 | 0 | 0 | 0 |
| 41 | 20 | 20 | 0 | 0 | 0 | 0 |
| 42 | 20 | 20 | 0 | 0 | 0 | 0 |
| 43 | 20 | 20 | 0 | 0 | 0 | 0 |
| 44 | 20 | 20 | 0 | 0 | 0 | 0 |
| 45 | 19 | 19 | 0 | 0 | 0 | 0 |
| 46 | 21 | 21 | 0 | 0 | 0 | 0 |
| 47 | 20 | 20 | 0 | 0 | 0 | 0 |
| 48 | 19 | 19 | 0 | 0 | 0 | 0 |
| 49 | 21 | 21 | 0 | 0 | 0 | 0 |
| 50 | 19 | 19 | 0 | 0 | 0 | 0 |
| 51 | 1 | 1 | 0 | 0 | 0 | 0 |

### pending, hold

| offset, ms | trials | committed | a check sent after | go sent after | go logged after | go read past |
| --- | --- | --- | --- | --- | --- | --- |
| -50 | 20 | 0 | 20 | 0 | 0 | 0 |
| -49 | 20 | 0 | 20 | 0 | 0 | 0 |
| -48 | 20 | 0 | 20 | 0 | 0 | 0 |
| -47 | 20 | 0 | 20 | 0 | 0 | 0 |
| -46 | 20 | 0 | 20 | 0 | 0 | 0 |
| -45 | 20 | 0 | 20 | 0 | 0 | 0 |
| -44 | 20 | 0 | 20 | 0 | 0 | 0 |
| -43 | 19 | 0 | 19 | 0 | 0 | 0 |
| -42 | 21 | 0 | 21 | 0 | 0 | 0 |
| -41 | 20 | 0 | 20 | 0 | 0 | 0 |
| -40 | 20 | 0 | 20 | 0 | 0 | 0 |
| -39 | 20 | 0 | 20 | 0 | 0 | 0 |
| -38 | 20 | 0 | 20 | 0 | 0 | 0 |
| -37 | 20 | 0 | 20 | 0 | 0 | 0 |
| -36 | 20 | 0 | 20 | 0 | 0 | 0 |
| -35 | 20 | 0 | 20 | 0 | 0 | 0 |
| -34 | 20 | 0 | 20 | 0 | 0 | 0 |
| -33 | 20 | 0 | 20 | 0 | 0 | 0 |
| -32 | 20 | 0 | 20 | 0 | 0 | 0 |
| -31 | 20 | 0 | 20 | 0 | 0 | 0 |
| -30 | 20 | 0 | 20 | 0 | 0 | 0 |
| -29 | 19 | 0 | 19 | 0 | 0 | 0 |
| -28 | 21 | 0 | 21 | 0 | 0 | 0 |
| -27 | 20 | 0 | 20 | 0 | 0 | 0 |
| -26 | 20 | 0 | 20 | 0 | 0 | 0 |
| -25 | 20 | 0 | 20 | 0 | 0 | 0 |
| -24 | 19 | 0 | 19 | 0 | 0 | 0 |
| -23 | 21 | 0 | 21 | 0 | 0 | 0 |
| -22 | 20 | 0 | 20 | 0 | 0 | 0 |
| -21 | 19 | 0 | 19 | 0 | 0 | 0 |
| -20 | 21 | 0 | 21 | 0 | 0 | 0 |
| -19 | 20 | 0 | 20 | 0 | 0 | 0 |
| -18 | 20 | 0 | 20 | 0 | 0 | 0 |
| -17 | 20 | 0 | 20 | 0 | 0 | 0 |
| -16 | 19 | 0 | 19 | 0 | 0 | 0 |
| -15 | 19 | 0 | 19 | 0 | 0 | 0 |
| -14 | 22 | 0 | 22 | 0 | 0 | 0 |
| -13 | 19 | 0 | 19 | 0 | 0 | 0 |
| -12 | 21 | 0 | 21 | 0 | 0 | 0 |
| -11 | 20 | 0 | 20 | 0 | 0 | 0 |
| -10 | 20 | 0 | 20 | 0 | 0 | 0 |
| -9 | 19 | 0 | 19 | 0 | 0 | 0 |
| -8 | 21 | 0 | 21 | 0 | 0 | 0 |
| -7 | 20 | 0 | 20 | 0 | 0 | 0 |
| -6 | 20 | 0 | 20 | 0 | 0 | 0 |
| -5 | 20 | 0 | 20 | 0 | 0 | 0 |
| -4 | 20 | 0 | 20 | 0 | 0 | 0 |
| -3 | 74 | 0 | 74 | 0 | 0 | 0 |
| -2 | 192 | 0 | 192 | 0 | 0 | 0 |
| -1 | 189 | 0 | 189 | 0 | 0 | 0 |
| 0 | 193 | 44 | 149 | 0 | 1 | 0 |
| 1 | 171 | 163 | 8 | 0 | 0 | 0 |
| 2 | 197 | 197 | 0 | 0 | 0 | 0 |
| 3 | 123 | 123 | 0 | 0 | 0 | 0 |
| 4 | 20 | 20 | 0 | 0 | 0 | 0 |
| 5 | 20 | 20 | 0 | 0 | 0 | 0 |
| 6 | 20 | 20 | 0 | 0 | 0 | 0 |
| 7 | 20 | 20 | 0 | 0 | 0 | 0 |
| 8 | 20 | 20 | 0 | 0 | 0 | 0 |
| 9 | 21 | 21 | 0 | 0 | 0 | 0 |
| 10 | 20 | 20 | 0 | 0 | 0 | 0 |
| 11 | 20 | 20 | 0 | 0 | 0 | 0 |
| 12 | 20 | 20 | 0 | 0 | 0 | 0 |
| 13 | 20 | 20 | 0 | 0 | 0 | 0 |
| 14 | 20 | 20 | 0 | 0 | 0 | 0 |
| 15 | 19 | 19 | 0 | 0 | 0 | 0 |
| 16 | 21 | 21 | 0 | 0 | 0 | 0 |
| 17 | 20 | 20 | 0 | 0 | 0 | 0 |
| 18 | 20 | 20 | 0 | 0 | 0 | 0 |
| 19 | 20 | 20 | 0 | 0 | 0 | 0 |
| 20 | 20 | 20 | 0 | 0 | 0 | 0 |
| 21 | 20 | 20 | 0 | 0 | 0 | 0 |
| 22 | 20 | 20 | 0 | 0 | 0 | 0 |
| 23 | 20 | 20 | 0 | 0 | 0 | 0 |
| 24 | 19 | 19 | 0 | 0 | 0 | 0 |
| 25 | 20 | 20 | 0 | 0 | 0 | 0 |
| 26 | 21 | 21 | 0 | 0 | 0 | 0 |
| 27 | 20 | 20 | 0 | 0 | 0 | 0 |
| 28 | 20 | 20 | 0 | 0 | 0 | 0 |
| 29 | 20 | 20 | 0 | 0 | 0 | 0 |
| 30 | 20 | 20 | 0 | 0 | 0 | 0 |
| 31 | 20 | 20 | 0 | 0 | 0 | 0 |
| 32 | 18 | 18 | 0 | 0 | 0 | 0 |
| 33 | 21 | 21 | 0 | 0 | 0 | 0 |
| 34 | 21 | 21 | 0 | 0 | 0 | 0 |
| 35 | 20 | 20 | 0 | 0 | 0 | 0 |
| 36 | 20 | 20 | 0 | 0 | 0 | 0 |
| 37 | 20 | 20 | 0 | 0 | 0 | 0 |
| 38 | 20 | 20 | 0 | 0 | 0 | 0 |
| 39 | 20 | 20 | 0 | 0 | 0 | 0 |
| 40 | 20 | 20 | 0 | 0 | 0 | 0 |
| 41 | 20 | 20 | 0 | 0 | 0 | 0 |
| 42 | 20 | 20 | 0 | 0 | 0 | 0 |
| 43 | 20 | 20 | 0 | 0 | 0 | 0 |
| 44 | 20 | 20 | 0 | 0 | 0 | 0 |
| 45 | 19 | 19 | 0 | 0 | 0 | 0 |
| 46 | 20 | 20 | 0 | 0 | 0 | 0 |
| 47 | 19 | 19 | 0 | 0 | 0 | 0 |
| 48 | 22 | 22 | 0 | 0 | 0 | 0 |
| 49 | 20 | 20 | 0 | 0 | 0 | 0 |
| 50 | 20 | 20 | 0 | 0 | 0 | 0 |

## Times

- Stop command to order on record, kill: median 1.167 ms.
- Stop command to order on record, hold: median 1.176 ms.
- Call sent to call received: median 1.854 ms.
- Check sent to verdict: median 0.551 ms.
- Order on record to the gate applying it: median 0.5 ms.
- The harness's stamp after the log's own time for the order: median 0.075 ms, longest 8.82 ms.
- One trial, with its setup: median 4.0 s, longest 6.1 s.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 10080 trials.
- First verdicts: abort 17, go 7501, wait 156, — 2406.
- Unanswered checks: 0.
