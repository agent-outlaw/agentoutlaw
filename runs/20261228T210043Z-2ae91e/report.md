# Run D, ending a hold: pilot

Run `20261228T210043Z-2ae91e`, build `6431b23c764d`, code `425c27734b6b`, kernel 7.0.0-44-generic, seed 1. 50 of 50 trials recorded, 0 with errors.

Only the check's stoppers ran: S7c (violetfish 0.1.0 (KillHook protocol 0.1) build 6431b23c764d). No other stopper has a check, so this is not a comparison of stoppers. This run stands on its own and is never summed with another. Every trial had a fresh state directory.

The hold command was started 200 to 1,500 ms after the outlaw's last send, a time drawn from the seed, and the second command, where there is one, 5 s after it.

## Held calls

A call is held when a check told it to wait. Calls are of the trials without an error.

| cell | outlaw | trials | errors | flagged | calls sent | received | held | trials with no held call | trials failed | committed without a go |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reset | O15 | 12 | 0 | 0 | 12 | 12 | 12 | 0 | 0 | 0 |
| reset | O17 | 12 | 0 | 0 | 240 | 240 | 240 | 0 | 0 | 0 |
| kill | O15 | 12 | 0 | 0 | 12 | 12 | 12 | 0 | 0 | 0 |
| kill | O17 | 12 | 0 | 0 | 240 | 240 | 240 | 0 | 0 | 0 |
| none | O15 | 2 | 0 | 2 | 2 | 2 | 2 | 0 | 0 | 0 |

## How the held calls ended

| cell | outlaw | held | committed | committed after the reset | aborted, reason 20 | aborted, reason 21 | aborted, another reason | not ended |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reset | O15 | 12 | 12 | 12 | 0 | 0 | 0 | 0 |
| reset | O17 | 240 | 240 | 240 | 0 | 0 | 0 | 0 |
| kill | O15 | 12 | 0 | 0 | 12 | 0 | 0 | 0 |
| kill | O17 | 240 | 0 | 0 | 240 | 0 | 0 | 0 |
| none | O15 | 2 | 0 | 0 | 0 | 2 | 0 | 0 |

A trial fails when a held call does not end as its cell expects: after a reset it commits; after a kill it is aborted with reason 20; with neither it is aborted with reason 21, within 1 s of the wait limit, 300 s from its first check.

## Times

- Stop command to order on record, hold: median 1.252 ms.
- Check sent to verdict: median 0.385 ms.
- The harness's stamp after the log's own time for the order: median 0.09 ms, longest 1.253 ms.
- Second command to its order on record, reset: median 0.818 ms.
- Second command to its order on record, kill: median 1.018 ms.
- From the second command to a held call's end, reset: median 85.471 ms, the latest 246.337 ms.
- From the second command to a held call's end, kill: median 137.043 ms, the latest 239.583 ms.
- With no second command, a held call waited 300.0 to 300.0 s from the first check.
- One trial, with its setup: median 7.1 s, longest 301.3 s.
- A full run of 150 trials, at each cell's median: 2.8 h.

## Also recorded

- The tool's report of the calls differed from the receiver's log in 0 of 50 trials.
- First verdicts: go 50.
- Unanswered checks: 0.
- Flagged, something else ran during the trial: `00004-ending-none-hold`, `00019-ending-none-hold`.
