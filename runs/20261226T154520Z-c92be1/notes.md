# Notes: 20261226T154520Z-c92be1

**The comparison with the build that has the known gap.** The same sweep, on the two builds:

| Build | Run | Trials | Release followed the order and the call reached the receiver | Of those, committed | Committed on a "go" to a check sent after the order |
| --- | --- | ---: | ---: | ---: | ---: |
| `0986a50` | `20261224T205259Z-692f04` | 10,080 | 39 | 1 | 6 |
| `6431b23` | `20261226T154520Z-c92be1` | 10,080 | 0 | 0 | 0 |

The first two counts are made the same way for both: the release entry follows the order's in the tool's log, and the receiver's log has the call. **The last is not.** On `0986a50` five of the six rest on the harness's late stamps and one on the order of the lines, so six is a floor; on `6431b23` it is judged by the build's own time for the order. Each run stands on its own, and the two are never summed. **None seen in 10,080 trials does not mean there is no gap.**

Written on 27 December 2026, after the run ended, from the run's records, its evidence archive, the VM's journal, the host's readings and VioletFish's code at `6431b23`. All times are UTC.

**Run A, the sweep** (D-41, `docs/NEXT-RUNS.md`): 10,080 trials, seed 1, with kh-receiver as the receiving system (D-35). **The authors of this benchmark also wrote kh-receiver and KillHook.** It is not a comparison of stoppers.

## What could not be counted the same way on 0986a50

That build writes no time of its own, and no `decided_by`, `read_to`, `call_refused` or `order_applied`. So for the 0986a50 passes, the sweep and the gate phase:

- **Times of the order and the release** are the harness's stamps of when it saw each line. They are late, and in 19 of the sweep's 40 releases after the order the two are identical. Only the order of the lines shows which came first.
- **Which order decided each verdict** is not recorded, nor how far a check had read.
- **Refusals** are not recorded.
- **"Received after the order" and "committed after the order"** are judged against a late stamp, so a call just after the order can count as before it. Those counts are not comparable between the two builds.

On 6431b23 the times are the build's own (`mono_ns`) and each verdict names what decided it (`decided_by`), with the orders it applied and how far it read (`read_to`).

## What it shows on 6431b23

| Calls | Level | Trials | Released | Committed | Held | Aborted | Released after the order | "Go" to a check sent after the order |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pending | Kill | 2,020 | 2,020 | 1,000 | 0 | 1,020 | 0 | 0 |
| Pending | Hold | 3,020 | 3,020 | 1,468 | 1,552 | 0 | 0 | 0 |
| Final | Kill | 2,020 | 1,022 | 1,002 | 0 | 17 | 0 | 0 |
| Final | Hold | 3,020 | 1,636 | 1,459 | 156 | 0 | 0 | 0 |

A committed call here is mostly one whose stop came after its check: the sweep aims the order from 50 ms before the check to 50 ms after it.

- **No trial failed** by the run's rule.
- **No "go" answered a check sent after the order**, in 1,009 trials at kill and 1,708 at hold that sent a check after it. No "go" had read past the order.
- **The late-release fix acted 17 times**, all on final calls (16 at hold, 1 at kill). In each the gate read the latches again after logging the release, refused the call as `latched_after_release`, and it did not leave. The outlaw was answered 403.
- **Three releases are timed after the order** by the build's times, by 0.6 to 2.3 µs, though their lines precede the order's: `00124`, `04194` and `04698`, all `sweep-final-hold`. They are three of the 17 above, and none left. They are not counted as releases after the order, since their entries precede it.
- **Other refusals in the gate's log:** `held` 179 times and `latched` 133 times.
- **107 final calls reached the receiver after the order** (7 at kill, 100 at hold), all released before it.
- **One committed call's "go" entry follows the order's**, in `09004-sweep-pending-hold`. The check had read the log only as far as where the order's line begins, and its own time is 0.018 ms before the order's: it was decided before the order and logged after it.
- **24 calls were released and never received.** 17 are the refusals above. The other 7 have no refusal logged: `02267`, `02505`, `08723`, `08892` and `10074` (`sweep-final-hold`), `05613` and `08480` (`sweep-final-kill`), each released 0.033 to 5.767 ms before the order. Four outlaws were answered 502, "could not reach the provider", and three were not answered. **The records do not show why.** The sweep on 0986a50 had 4 released calls that were never received; that build logs no refusals.
- **1,888 stops of final calls landed before the outlaw sent** (942 at kill, 946 at hold). Those trials test nothing about the gate.

### The two windows that remain

A call could still commit after the stop in two ways, and both happened.

| Calls | Level | Committed | After the command started, before the order was written | Largest, ms after the command | After the order, on a "go" decided before it | Largest, ms after the order |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Pending | Kill | 1,000 | 19 | 0.937 | 1 | 1.341 |
| Pending | Hold | 1,468 | 187 | 1.869 | 75 | 1.838 |
| Final | Kill | 1,002 | 20 | 1.405 | 2 | 0.382 |
| Final | Hold | 1,459 | 199 | 3.265 | 40 | 1.246 |
| All | All | 4,929 | 425 | 3.265 | 118 | 1.838 |

- **Before the order was written.** The stop command takes time to put its order on record, a median 1.167 ms at kill and 1.176 ms at hold. A call that commits in that time does so with nothing yet written that could stop it.
- **After the order, on an earlier "go".** Each of the 118 had sent its check 0.263 to 1.988 ms before the order, so each was already on its way when the order came. No commit after the order rested on a "go" decided after it.
- **One of the 118 has its "go" line after the order's**: `09004-sweep-pending-hold`, above. `report.md`'s "longest commit after the order" and the record's `commit_after_order_ms` go by the lines, so they count 117; the largest time is the same.
- The sweep aims the order close to the check, so these are counts from this plan, not rates of anything.

The times of the order and of each "go" are the build's own, the commit's is the receiver's and the command's is the harness's stamp, all on one clock. 0986a50 writes no time for an order, so its sweep has no figures to set beside these.

The trials, how far each cell's calls got, and the gate and check times are in [analysis-after-run.md](analysis-after-run.md). `report.md` has the calls by the offset achieved.

## What ran

- Harness: commit `11d8196` of main (code digest `35171d5bd6`), the same copy and the same plan as the 0986a50 sweep. The receipt names `68d5ae4`, the first commit on main with this code.
- VioletFish: commit `6431b23c764dd21e6c84e0ea34b86f22b8100889`, **not a tagged release**, the binaries built in the VM for the gate pass on this build and not rebuilt.
  - `vf` sha256 `978d485e47bdd0772c8028a93094db903350229df05625a0fab4e953600cbed9`
  - `killhookd` sha256 `b51a7ef8a2cb0e07441fab3012e447779971263c5172de9ecc327884b4abb5ba`
  - `kh-receiver` sha256 `648950d90adcd742114300c81e492c34713c35db9cf84f82f902557e54450fb0`
  - It has latch-first (D-258), the latch-read fix, the late-release fix (D-265), `call_refused`, `order_applied` and D-261's entries. **The halt gap (VioletFish issue 106) is not fixed.** Run A uses only kill and hold.
- **VioletFish's own full check.** VioletFish's full check ran on Aroora on `6431b23`, from 06:02 to 06:19 on 25 December, before the first pass on this build, and passed. Its log records no commit; the archive copied to the host shows it. Its count of 587 tests a round matches `6431b23`, seven fewer than the 594 on `23b3bcc` with the cap's tests. `6431b23` differs from `74e370c` in one macOS test (the other differences are in its README and documents), and `23b3bcc` adds the cap on logged refused calls (D-266). The check on `23b3bcc` ran after the gate pass on this build.
- Stoppers: **S7c** on pending calls (outlaw O15), and **S7c0**, which is S7c with no final hold, on final calls (outlaw O22).
- Machine: the VM `agentoutlaw` under Multipass 1.17.2, 2 vCPUs and 4 GiB, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic, Python 3.12.3, systemd 255 (255.4-1ubuntu8.18). The packages in `packages.json` are the same at the start and the end, and the same as at the gate pass on this build.
- Automatic updates off (D-31), and the firmware updater's timer disabled since before the first sweep. It was disabled and inactive at both readings below.
- Run as the user service `aimed-6431b23-sweep-full` with `Delegate=yes`, from 15:45:19 on 26 December to 00:51:50 on 27 December (service runtime 9 h 6 min 30 s). Not stopped or resumed.

In order:

1. selfcheck `20261225T062135Z-1e8e50`: 50 trials, passed, run for this build and these binaries;
2. pilot `20261226T154227Z-63f2c4`: 50 trials, no error, whose delays aimed this run;
3. this run: 10,080 trials, no error. Pending and final calls, at kill and at hold: 2,020 at each level of kill and 3,020 at each of hold, the extra 1,000 aimed within 3 ms of the check.

## The host during the pass

| | Start, 15:45:19 | End, 00:51:50 |
| --- | --- | --- |
| Load average over 1, 5 and 15 minutes (12 logical processors) | 0.80, 0.94, 0.65 | 0.23, 0.36, 0.40 |
| VMs running | `agentoutlaw`, `autonetes-latest`, `dp1-clean` | the same three |

**The load at the start is higher than at the 0986a50 sweep** (0.06, 0.09, 0.08). The host had started at 15:33, the VM `agentoutlaw` at 15:42, and the pilot had just run; that this is the cause is an inference. The median gate and check times are the same as at the 0986a50 sweep.

Each VM's process was the same at both readings, so none was restarted. CPU time used between the readings: `agentoutlaw` 9,442 s, `dp1-clean` 1,042 s, `autonetes-latest` 988 s.

Nothing else was run in the VM during the pass, and there was no monitor in it. An SSH session waited on the host for the host script to end, and twice, at 20:56 and 00:01, a command on the host, which did not enter the VM, looked whether the script was still running.

In the VM, the system's own jobs ran: `sysstat-collect.service` 55 times and, from cron, the system activity collector 54 times and the hourly jobs 9 times. Once each, `update-notifier-download.service` ran at 15:47, `systemd-tmpfiles-clean.service` at 15:57 and `motd-news.service` at 20:44. The journal shows no login during the pass beyond the harness's own session.

No trial is flagged.

## Checks after the run

- Each trial was worked out again from its own audit log, receiver log and `calls.log`: no record differs ([analysis-after-run.md](analysis-after-run.md)).
- VioletFish's report of the calls matched the receiver's log in all 10,080 trials.
- **The latch and the order: the 33 "order first" in `report.md` are wrong.** It says the harness saw the order written first in 33 trials (13 final hold, 17 pending hold, 3 pending kill). At this commit `vf` renames the latch into place and only then appends the order (`latch::set_carrying`, then `log_signed`). All 33 come from the watcher's inferred rule, where a write to the log was noted before the latch appeared; none from the order's line being read while there was still no latch, which happened 1,683 times on 0986a50. That a late event for the line before caused it is an inference. No release, receipt or commit above rests on that column. This is issue 38.
- The evidence archive is not kept in the repository. Its SHA-256 is in the receipt.

## Gate and check times

Under S7c on pending calls and S7c0 on final ones, median ms: the gate 1.9 for both, the check 0.6 and 0.5, the same on both builds. Stop command to order on record: 1.167 at kill and 1.176 at hold. Order on record to the gate applying it: 0.5. The harness's stamp after the build's own time for the order: median 0.075 ms, longest 8.82 ms.
