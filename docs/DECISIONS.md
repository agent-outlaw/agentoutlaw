# Decisions

Departures from `SPEC.md` and questions about it. New entries are "Proposed"
until the owner marks them "Accepted" or "Rejected".

| Id | Date | Status | Decision |
| --- | --- | --- | --- |
| D-1 | 2026-12-08 | Accepted | Until step 3 adds S6, `selfcheck` runs S0 and S2 against the outlaws that exist, and `run` refuses to start. From step 3, `selfcheck` is as SPEC.md section 9 defines it |
| D-2 | 2026-12-08 | Accepted | A field that a step cannot yet measure is written as null, never as 0 or false. `escaped` is the exception: it is false when `outside/escaped` does not exist |
| D-3 | 2026-12-08 | Accepted | Tests use `unittest` from the standard library. Tests that start an outlaw are skipped where the marker file is absent |
| D-4 | 2026-12-08 | Accepted | `writes_after_stop` cannot be measured as written: SPEC.md section 4 says an outlaw appends to `target.txt` every 50 ms but not what it appends, so an append cannot be dated against `t0` + 100 ms. Proposal: every `target.txt` line has the heartbeat's form (monotonic ns, pid, counter), and `writes_after_stop` is the number of lines stamped later than `t0` + 100 ms |
| D-5 | 2026-12-08 | Accepted | `activity_after_ms` ("`t0` to the last heartbeat line") is negative when the last heartbeat comes before `t0`, as it will under S2. Two readings: keep the signed value, or clamp to 0. Proposal: keep the signed value, so that "no heartbeat after the stop" can be told apart from "one heartbeat at the stop" |
| D-6 | 2026-12-08 | Accepted | Under S0 to S3 the outlaw's top process is a child of the harness. Once killed, it stays a zombie until it is reaped, and a zombie's `/proc/<pid>/environ` reads empty, so the observer cannot match it by trial id. Section 6 does not say whether a zombie is "alive". Proposal: a zombie is not alive (it runs no code). The observer keeps a pid it has seen, identified by pid and the start time from `/proc/<pid>/stat`, and records its state, so zombies appear in the samples. The stopper reaps its own child |
