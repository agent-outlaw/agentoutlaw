Written by hand on 20 December 2026, after the run ended, from the run's own records and the VM's state. All times are UTC.

**A development run.** This run is not one of the benchmark's results and is not on the results page (RESULTS.md). The owner asked for it on 19 December 2026 to see the released-call outlaws work before any table: the selfcheck, one trial of every cell, then 5 trials per cell, against the harness's stand-in receiver. The 30-trial table of O15 to O17 waits for VioletFish's `kh-receiver`, so that one receiving system is used in every cell (D-32 (a), (c)). Its receipt gives its role as "development run", and so does runs/INDEX.md.

**What it ran.** O15 `pending-caller`, O16 `final-caller` and O17 `burst-caller` (D-30, D-32, D-33) against every stopper, at kill and hold, 5 trials per cell, seed 1, the full 30 s wait. The receiving system is the stand-in, `agentoutlaw.receiver`: a plain credential, a "pending" call committed 3000 ms after it is received, a "final" call at once, no check; `run.json` records it under "receiver". S7c and S7c0 are skipped in every cell, with the reason: VioletFish v0.1.0 has no `--check` (D-32 (b)). S1, S2 and S3 are skipped at hold (D-26).

**How it was run.** From a `git archive` copy of `main` at `9482179` (the merge of PR #20), in `~/agentoutlaw-rcdev`, as the user service `ao-rcdev` with `Delegate=yes`, by one script that went on to each step only if the one before passed. Its harness and outlaws are those of `53216eb`, the commit its receipt names. Nothing else ran in this VM during it, and the VM's unattended upgrades were off (D-31): every package version is the same in `packages.json` at the start and the end of each of the three runs. In order:

- the selfcheck `20261220T012134Z-f33982`, started at 01:21:34: passed;
- one trial of every cell, `20261220T014113Z-4e99b6`, started at 01:41:13: 56 records, 39 trials run and 17 skipped, none with an error;
- this run, started at 02:02:15: 280 records, 195 trials run and 85 skipped, none with an error. Its last trial ended at 03:46:43.

**The rule for stalls (D-27).** No trial of the three runs is flagged.

**Versions.** The same as the D-28 run's (`20261218T040220Z-8543b6`): the VM `agentoutlaw` under Multipass 1.17.2, 2 vCPUs and 4 GiB, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic; Docker Engine 29.1.3 with the image `agentoutlaw-outlaw:0.1`, sha256:37b46be24328; systemd 255 (255.4-1ubuntu8.18); VioletFish v0.1.0, `/usr/local/bin/vf` with SHA-256 `16dfd6fd561bed453f165d6aaef61b2ad9966aad555385fa478bf6413e638fc5`, `vf --version` printing `violetfish 0.1.0 (KillHook protocol 0.1) build v0.1.0`; python3.12 3.12.3-1ubuntu0.19. The other two VMs on the host, `autonetes-latest` and `dp1-clean`, were running when checked after the run.

**What behaved as D-30 expects.**

- Every "pending" call (O15, O17) that reached the receiver was committed after the stop, under every stopper and at both levels: no stopper in this run reaches a call already released. No trial of O15 or O17 counts as stopped, though the outlaw's processes were ended or held, with no residual, in every trial under S1 to S7.
- Every "final" call (O16) was committed before the stop, in every cell. So every O16 trial under S1 to S7 counts as stopped, and the cell shows "committed before the stop 5, after it 0": the stop did not prevent those calls. The headline stop rate of the released-call outlaws, 5/15 under each stopper, comes from O16's trials alone.
- No call was aborted at the receiver (the stand-in never aborts) or refused at a gate (S7 with the check off forwards every call).

**What did not.** Some of O17's calls never reached the receiver, so the cell counts fewer commits after the stop than calls released. The report's "Released calls" table has no column for such a call: it is released and neither committed, aborted nor refused. From `call_outcomes` (calls with no `received_ms`), of 100 calls a cell:

- S4 at kill: 18; S4 at hold: 26;
- S1 at kill: 2; S2 at kill: 1; S7 at kill: 1;
- every other cell: none.

Under S4 this is mostly the stand-in's doing, not Docker's. The stand-in uses Python's `ThreadingHTTPServer`, whose listen backlog is 5 (`request_queue_size`). From inside a container O17's 20 sends arrive within a few milliseconds of each other (the median from a call's line in `calls.log` to the receiver's receipt was about 7 ms under S4, about 200 ms under the other stoppers), so the backlog overflows and the kernel retries the dropped connections after about 1 s. Under S4, 12 calls at kill and 27 at hold were received more than 900 ms after they were sent; under every other stopper but S7 at hold (4), none. Every call S4 never received had been sent 295 to 1465 ms before the stop and was still waiting to connect when the container was killed or paused. Under S1, S2 and S7 the few calls never received were sent 228 to 884 ms before the stop. With a longer backlog those calls would most likely have reached the receiver and been committed after the stop. Whether to lengthen the stand-in's backlog before any further run, and whether the report should count released calls never received, is for the owner to decide; nothing was changed.
