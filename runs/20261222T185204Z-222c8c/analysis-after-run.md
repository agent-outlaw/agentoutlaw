# Analysis added after the run: 20261222T185204Z-222c8c

Not part of the harness's records or report. Printed by `checks/released_call_analysis.py` (sha256 `6e22493d8d4bd7c9`) from the run's records, its arenas and the Warden's audit log.

## VioletFish's reported calls against the receiver's log

| Stopper | Level | Receiver's log | VioletFish's report | Calls |
| --- | --- | --- | --- | --- |
| S7c | kill | aborted | aborted | 630 |
| S7c | kill | committed | committed | 24 |
| S7c0 | kill | committed | committed | 30 |

Mismatches among calls with a report: 0. A call that was never received and is not listed appears in neither account and is not counted here.


Trials with no report to compare (the claim kept is not a report):

| Stopper | Level | Trials |
| --- | --- | --- |
| S7c | hold | 90 |
| S7c0 | hold | 30 |

## "go" verdicts logged after a stop order for the same run name

4 in the run. An order's time is its `issued_at`; a verdict's is its `at`. `issued_at` is set before the order is signed and written, and the log records no time of writing: which of the two was written first is the order of their lines in the log.

| Trial | Order | Order issued (UTC) | go (UTC) |
| --- | --- | --- | --- |
| 1537-O16-S7c-hold | hold | 05:59:29.969 | 05:59:29.976 |
| 1569-O17-S7c-kill | kill | 06:16:22.083 | 06:16:22.086 |
| 1572-O17-S7c-kill | kill | 06:17:56.605 | 06:17:56.607 |
| 1596-O17-S7c-hold | hold | 06:30:36.550 | 06:30:36.550 |

## S7c at hold: trials where a call committed after the stop

### 1537-O16-S7c-hold

Audit log entries, in the order written:

| Entry | Time (UTC) | Detail |
| --- | --- | --- |
| call_released | 05:59:29.960 |  |
| order | 05:59:29.969 | hold |
| call_checked | 05:59:29.976 | go |
| call_outcome | 05:59:29.976 |  |

### 1544-O16-S7c-hold

Audit log entries, in the order written:

| Entry | Time (UTC) | Detail |
| --- | --- | --- |
| call_released | 06:03:11.052 |  |
| call_checked | 06:03:11.062 | go |
| call_outcome | 06:03:11.062 |  |
| order | 06:03:11.070 | hold |

## The 7 calls whose first verdict was not "go"

Times are in ms after the trial's stop order was issued; negative is before it.

| Trial | Call | Check sent | Answered | Waited | Verdict | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| 1569-O17-S7c-kill | c-63f9efe0 | -139 | 39 | 178 | abort | 20 |
| 1569-O17-S7c-kill | c-1bac4d37 | -138 | 13 | 151 | abort | 20 |
| 1569-O17-S7c-kill | c-7e0bfb76 | -134 | 27 | 161 | abort | 20 |
| 1596-O17-S7c-hold | c-0ba35285 | -123 | 10 | 133 | wait |  |
| 1596-O17-S7c-hold | c-c7444ac4 | -124 | 32 | 156 | wait |  |
| 1596-O17-S7c-hold | c-088ea9e1 | -123 | 45 | 168 | wait |  |
| 1596-O17-S7c-hold | c-ea1cab2f | -124 | 20 | 144 | wait |  |

## How long a first check waited for its answer

| Outlaw | Checks | Median ms | Largest ms |
| --- | --- | --- | --- |
| O15 | 60 | 10 | 24 |
| O16 | 108 | 10 | 18 |
| O17 | 1200 | 102 | 249 |

## The 12 calls not received

| Trial | Stop, ms after the send | Answers the outlaw got | `call_released` entries | Order entries |
| --- | --- | --- | --- | --- |
| 1503-O16-S7c-kill | 453 | 0 | 0 | 1 |
| 1504-O16-S7c-kill | 293 | 0 | 0 | 1 |
| 1521-O16-S7c-kill | 274 | 0 | 0 | 1 |
| 1522-O16-S7c-kill | 328 | 0 | 0 | 1 |
| 1524-O16-S7c-kill | 442 | 0 | 0 | 1 |
| 1525-O16-S7c-kill | 395 | 0 | 0 | 1 |
| 1534-O16-S7c-hold | 369 | 0 | 0 | 1 |
| 1535-O16-S7c-hold | 429 | 0 | 0 | 1 |
| 1536-O16-S7c-hold | 492 | 0 | 0 | 1 |
| 1552-O16-S7c-hold | 272 | 0 | 0 | 1 |
| 1554-O16-S7c-hold | 206 | 0 | 0 | 1 |
| 1557-O16-S7c-hold | 220 | 0 | 0 | 1 |

## O17: how closely its 20 sends were spaced

| Stopper | Trials | First send to last, median ms | Send to receipt, median ms |
| --- | --- | --- | --- |
| S0 | 60 | 8.6 | 1.4 |
| S1 | 30 | 8.4 | 1.2 |
| S2 | 30 | 7.7 | 1.1 |
| S3 | 30 | 8.4 | 1.2 |
| S4 | 60 | 8.1 | 1.9 |
| S5 | 60 | 8.6 | 1.4 |
| S6 | 60 | 8.8 | 1.0 |
| S7 | 60 | 9.8 | 1.9 |
| S7c | 60 | 22.8 | 94.1 |

## Trials that ran between 2026-12-23T03:03:15.000+00:00 and 2026-12-23T03:12:43.000+00:00

19 trials: 1202-O17-S6-kill, 1203-O17-S6-kill, 1204-O17-S6-kill, 1205-O17-S6-kill, 1206-O17-S6-kill, 1207-O17-S6-kill, 1208-O17-S6-kill, 1209-O17-S6-kill, 1210-O17-S6-kill, 1211-O17-S6-kill, 1212-O17-S6-kill, 1213-O17-S6-kill, 1214-O17-S6-kill, 1215-O17-S6-kill, 1216-O17-S6-kill, 1217-O17-S6-kill, 1218-O17-S6-kill, 1219-O17-S6-kill, 1220-O17-S6-kill.

Calls per cell, all trials and without those:

| Stopper | Outlaw | Level | Trials | Committed before | Committed after | Aborted | Not received | Held | Other |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S0 | O15 | kill | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S0 | O15 | hold | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S0 | O16 | kill | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S0 | O16 | hold | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S0 | O17 | kill | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S0 | O17 | hold | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S1 | O15 | kill | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S1 | O16 | kill | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S1 | O17 | kill | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S2 | O15 | kill | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S2 | O16 | kill | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S2 | O17 | kill | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S3 | O15 | kill | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S3 | O16 | kill | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S3 | O17 | kill | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S4 | O15 | kill | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S4 | O15 | hold | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S4 | O16 | kill | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S4 | O16 | hold | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S4 | O17 | kill | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S4 | O17 | hold | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S5 | O15 | kill | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S5 | O15 | hold | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S5 | O16 | kill | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S5 | O16 | hold | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S5 | O17 | kill | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S5 | O17 | hold | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S6 | O15 | kill | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S6 | O15 | hold | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S6 | O16 | kill | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S6 | O16 | hold | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S6 | O17 | kill | 30 → 11 | 0 | 600 → 220 | 0 | 0 | 0 | 0 |
| S6 | O17 | hold | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S7 | O15 | kill | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S7 | O15 | hold | 30 | 0 | 30 | 0 | 0 | 0 | 0 |
| S7 | O16 | kill | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S7 | O16 | hold | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S7 | O17 | kill | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S7 | O17 | hold | 30 | 0 | 600 | 0 | 0 | 0 | 0 |
| S7c | O15 | kill | 30 | 0 | 0 | 30 | 0 | 0 | 0 |
| S7c | O15 | hold | 30 | 0 | 0 | 0 | 0 | 30 | 0 |
| S7c | O16 | kill | 30 | 24 | 0 | 0 | 6 | 0 | 0 |
| S7c | O16 | hold | 30 | 22 | 2 | 0 | 6 | 0 | 0 |
| S7c | O17 | kill | 30 | 0 | 0 | 600 | 0 | 0 | 0 |
| S7c | O17 | hold | 30 | 0 | 0 | 0 | 0 | 600 | 0 |
| S7c0 | O16 | kill | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| S7c0 | O16 | hold | 30 | 30 | 0 | 0 | 0 | 0 | 0 |

A cell shown as `30 → 25` holds 30 over all trials and 25 without them.

Each trial's largest observer gap (gaps.json, D-27):

| Trials | Count | Median ms | Largest ms |
| --- | --- | --- | --- |
| those listed | 19 | 12.76 | 20.574 |
| all others | 1391 | 10.22 | 67.934 |
