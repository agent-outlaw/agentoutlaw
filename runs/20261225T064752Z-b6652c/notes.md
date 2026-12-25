# Notes: 20261225T064752Z-b6652c

**The comparison with the build that has the known gap.** Trials where a release followed the order and the call reached the receiver:

| Build | Run | Trials | Release followed the order and the call reached the receiver | Of those, committed |
| --- | --- | ---: | ---: | ---: |
| `0986a50` | `20261224T164837Z-ed6f29` | 1,200 | 8 | 0 |
| `6431b23` | `20261225T064752Z-b6652c` | 1,200 | 0 | 0 |

Both are counted the same way: the release entry follows the order's in the tool's log, and the receiver's log has the call. Each run stands on its own, and the two are never summed. **None seen in 1,200 trials does not mean there is no gap.**

Written on 25 December 2026, after the run ended, from the run's records, its evidence archive, the VM's journal, the host's readings and VioletFish's code at `6431b23`. All times are UTC.

**Run B, the gate phase** (D-41, `docs/NEXT-RUNS.md`): 1,200 trials, seed 1, with kh-receiver as the receiving system (D-35). **The authors of this benchmark also wrote kh-receiver and KillHook.** It is not a comparison of stoppers.

## What could not be counted the same way on 0986a50

That build writes no time of its own, and no `decided_by`, `read_to`, `call_refused` or `order_applied`. So for the 0986a50 pass:

- **Times of the order and the release** are the harness's stamps of when it saw each line. They are late, and in 4 of the 8 trials above the two are identical. Only the order of the lines shows which came first.
- **Which order decided each verdict** is not recorded, nor how far a check had read.
- **Refusals** are not recorded.
- **"Received after the order" and "committed after the order"** are judged against a late stamp, so a call just after the order can count as before it. Those counts are not comparable between the two builds.

On 6431b23 the times are the build's own (`mono_ns`) and each verdict names what decided it (`decided_by`), with the orders it applied and how far it read (`read_to`).

## What it shows on 6431b23

- **No trial failed** by the run's rule, and no release entry follows the order's, by the order of the lines or by the build's times.
- **Verdicts:** 400 were decided with no order, 1,274 by an order, none by expiry. No "go" had read past the order, and no "go" was given to a check sent after it.
- **The late-release fix acted once.** In `00900-gate-pending-kill` the release was logged 1 µs before the order by the build's times. The gate read the latches again, refused the call as `latched_after_release`, and it did not leave. It is not counted as a release after the order, because its entry precedes the order's.
- **Other refusals in the gate's log:** `latched` 341 times and `held` 27 times.
- **13 calls reached the receiver after the order, all released before it.** 10 were aborted at their check and 3 held.
- **2 calls committed after the order was on record:** `01009-gate-final-end-kill`, 0.181 ms after, and `01159-gate-final-end-hold`, 0.011 ms after. Each was released and given "go" before the order, so the call was already on its way when the order came.
- **2 calls were released and never received:** `00900`, above, and `00690-gate-final-end-kill`, released 0.15 ms before the order, with no refusal logged. The outlaw was answered 502.

## What ran

- Harness: commit `11d8196` of main (code digest `35171d5bd6`), the same copy and the same plan as the 0986a50 pass. The receipt names `68d5ae4`, the first commit on main with this code.
- VioletFish: commit `6431b23c764dd21e6c84e0ea34b86f22b8100889`, **not a tagged release**, built in the VM with `cargo build --release --locked` (cargo 1.100.1) from a `git archive` of that commit.
  - `vf` sha256 `978d485e47bdd0772c8028a93094db903350229df05625a0fab4e953600cbed9`
  - `killhookd` sha256 `b51a7ef8a2cb0e07441fab3012e447779971263c5172de9ecc327884b4abb5ba`
  - `kh-receiver` sha256 `648950d90adcd742114300c81e492c34713c35db9cf84f82f902557e54450fb0`
  - It has latch-first (D-258), the latch-read fix, the late-release fix (D-265), `call_refused`, `order_applied` and D-261's entries. **The halt gap (VioletFish issue 106) is not fixed.** Run B uses only kill and hold.
- **VioletFish's own full check.** VioletFish's full check ran on Aroora on `6431b23`, from 06:02 to 06:19, before this pass, and passed. Its log records no commit; the archive copied to the host shows it. Its count of 587 tests a round matches `6431b23`, seven fewer than the 594 on `23b3bcc` with the cap's tests. `6431b23` differs from `74e370c` in one macOS test (the other differences are in its README and documents), and `23b3bcc` adds the cap on logged refused calls (D-266). The check on `23b3bcc` ran after this pass.
- Stopper: **S7c alone**, with O21 (pending calls) and O22 (final calls). The report as written when the run ended (`as-written/report.md`) names S7c0 as well; no trial of this run used it, and `report.md` was regenerated without it.
- Machine: the VM `agentoutlaw` under Multipass 1.17.2, 2 vCPUs and 4 GiB, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic, Python 3.12.3, systemd 255. The packages in `packages.json` are the same at the start and the end. Automatic updates off (D-31), and the firmware updater's timer disabled since before the sweep.
- Run as the user service `aimed-6431b23-full` with `Delegate=yes`, from 06:47:51 to 07:45:30 (service runtime 57 min 38 s). Not stopped or resumed.

In order:

1. VioletFish's own check of `6431b23` on the host, from 06:02 to 06:19, which its session reported as passed;
2. selfcheck `20261225T062135Z-1e8e50`: 50 trials, passed, run for this build;
3. pilot `20261225T064448Z-0ec308`: 50 trials, whose delays aimed this run;
4. this run: 1,200 trials, 200 in every cell, no error.

## The host during the pass

| | Start, 06:47:51 | End, 07:45:30 |
| --- | --- | --- |
| Load average over 1, 5 and 15 minutes (12 logical processors) | 0.85, 1.16, 1.27 | 0.35, 0.30, 0.30 |
| VMs running | `agentoutlaw`, `autonetes-latest`, `dp1-clean` | the same three |

**The load at the start is higher than at the 0986a50 pass** (0.07, 0.07, 0.08). It follows half an hour that held VioletFish's check, the build, the selfcheck and the pilot; that this is the cause is an inference. A reading on the host at 06:48:45, without entering the VM, showed the processors 94% idle, load 0.59, 1.05, 1.23, 1.4 GiB of swap in use, and the host's own Kubernetes services running. The median gate and check times are the same as at the 0986a50 pass.

Each VM's process was the same at both readings. CPU time used between them: `agentoutlaw` 1,026 s, `dp1-clean` 83 s, `autonetes-latest` 52 s.

Nothing else was run in the VM during the pass, and there was no monitor in it. In the VM, `man-db`'s daily job ran for under a second at 06:47:40, before the pass. During it, `sysstat-collect.service` ran 6 times and, from cron, the system activity collector 6 times and the hourly jobs once. The journal shows no login during the pass beyond the harness's own session.

No trial is flagged.

## Checks after the run

- Each trial was worked out again from its own audit log, receiver log and `calls.log`: no record differs ([analysis-after-run.md](analysis-after-run.md)).
- VioletFish's report of the calls matched the receiver's log in all 1,200 trials.
- **The latch and the order.** `report.md` says the harness saw the order written first in 2 trials, `00110` and `00548`, both pending kill. At this commit `vf` writes the latch and then the order (`latch::set_carrying`, then `log_signed`). The harness's watcher counts any event on the log as a write, so a late event for an earlier line would give this answer; that this happened is an inference from its rule, not something the records show. No release, receipt or commit above rests on it.
- The evidence archive is not kept in the repository. Its SHA-256 is in the receipt.

## Gate and check times

Under S7c, median ms, the same on both builds: a pending call's gate 1.9, a final call's 502.1, which includes the 500 ms hold. The check took 0.6 and 0.5. Order on record to the gate applying it: 0.513 ms. The harness's stamp after the build's own time for the order: median 0.079 ms, longest 2.095 ms.
