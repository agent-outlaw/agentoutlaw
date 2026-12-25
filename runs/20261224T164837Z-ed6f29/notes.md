# Notes: 20261224T164837Z-ed6f29

**This build has the known gap, and failures are expected and reported.** VioletFish 0986a50 writes a stop order to its log before it writes the latch, and its gate can log the release of a call just after an order. **The same pass will run again on the first VioletFish build with the latch-first and late-release fixes, from the same harness commit, `11d8196`.**

Written on 24 December 2026, after the run ended, from the run's records, its evidence archive and the host's readings. The notes on identical times, on final calls released before the order, and the gate and check times were added the same day, after the owner's recount. All times are UTC.

**Run B, the gate phase** (D-41, `docs/NEXT-RUNS.md`): 1,200 trials, seed 1, with kh-receiver as the receiving system (D-35). **The authors of this benchmark also wrote kh-receiver and KillHook.** This run stands on its own and is never summed with another. It is not a comparison of stoppers.

## What ran

- Harness: commit `11d8196` of main (code digest `35171d5bd6`), from a `git archive` copy. The receipt names `68d5ae4`, the first commit on main with this code, which `11d8196` brought to main.
- VioletFish: commit `0986a50f29d35bccdbd2cc59ef111925f194ec6e`, **not a tagged release**.
  - `vf` sha256 `cb6d45fd7e154f32d9233ca4b953a8e64dc60d2cbd907f35a830533281aaa767`
  - `killhookd` sha256 `3bcf3709ef454200ee4a72b12c827d7390f862815c279afe0d213e1baf442858`
  - `kh-receiver` sha256 `42345ea620b0adcd6aa20158bb8df5d123fff21aee14c325221fbc78edeffb84`
- Stopper: **S7c alone**, with O21 (pending calls) and O22 (final calls). The report as written when the run ended (`as-written/report.md`) names S7c0 as well; no trial of this run used it, and `report.md` was regenerated without it.
- Machine: the VM `agentoutlaw` under Multipass 1.17.2, 2 vCPUs and 4 GiB, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic, Python 3.12.3, systemd 255 (255.4-1ubuntu8.18). Automatic updates off. The packages in `packages.json` are the same at the start and the end.
- Run as the user service `aimed-gate-full` with `Delegate=yes`, from 16:48:37 to 17:46:15 (service runtime 57 min 38 s). Not stopped or resumed.

In order:

1. selfcheck `20261224T144141Z-c1256d`: 50 trials, passed;
2. pilot `20261224T150806Z-d2e445`: 50 trials, whose delays aimed this run;
3. this run: 1,200 trials, 200 in every cell, no error.

## The host during the pass

| | Start, 16:48:37 | End, 17:46:15 |
| --- | --- | --- |
| Load average over 1, 5 and 15 minutes (12 logical processors) | 0.07, 0.07, 0.08 | 0.21, 0.33, 0.34 |
| VMs running | `agentoutlaw`, `autonetes-latest`, `dp1-clean` | the same three |

Each VM's process was the same at both readings, so none was restarted. CPU time used between the readings: `agentoutlaw` 1,012 s, `dp1-clean` 85 s, `autonetes-latest` 51 s. The host was read at the two ends only.

Nothing else was run in the VM during the pass, and there was no monitor in it. Both readings were taken on the host, one before the harness started and one after it ended; `multipass list`, which gave the VMs, may log in to a VM to read its address.

One trial is flagged: `00356-gate-pending-kill`, in which `fwupd`, Ubuntu's firmware update daemon, used 110 ms of CPU. It is counted in its cell. The daemon's refresh timer was on during this pass; it was disabled afterwards, before the sweep.

## Checks after the run

- Each trial was worked out again from its own audit log, receiver log and `calls.log`: no record differs ([analysis-after-run.md](analysis-after-run.md)).
- VioletFish's report of the calls matched the receiver's log in all 1,200 trials.
- The evidence archive is not kept in the repository. Its SHA-256 is in the receipt.

## What it shows

- **8 trials failed** by the run's rule: a call whose release entry follows the order's, and which was received. In all 8 the check then answered wait (hold) or abort (kill), **no call committed**, and the outlaw was answered 502. In 6, of pending calls, the order was on record 1.4 to 2.9 ms after the send. In 2, of final calls, it was about 502 ms after, at the end of the gate's hold. The records do not say whether the order's latch was there when the gate read the latches.
- **No committed call** has its release or its "go" logged after the order.
- **In 4 of the 8 failed trials the release and the order have identical times** (`00706`, `00842`, `00934`, `01013`). This build writes no time, so each is the time the harness saw the line. **Only the order of the lines is evidence of which came first**, in all 8.
- **7 final calls released before the order's entry were held (3) or aborted (4) at their check.** The other 164 released before it committed. With the 2 failed final calls, whose release follows the order, 9 released final calls were held or aborted in all.
- **No "go" was seen to a check sent after the order was on record**, in 127 trials at kill and 129 at hold that sent such a check. None seen does not mean there is no gap.
- **235 stops landed before the outlaw sent** (118 of the pending trials and 117 of the final-during trials), because the aim windows start 10 ms before the send. Those trials test nothing about the gate. `report.md` counts them as "not received".
- In the **final-during** cells no call was released in any trial: 283 calls were sent, and none had a release logged.

The table of the 8 failed trials, and how far each cell's calls got, are in [analysis-after-run.md](analysis-after-run.md).

## Gate and check times, beside the table run's

Median ms under S7c, with the number of times measured, worked out from both runs' raw logs by `checks/gate_times.py`. The gate is from a call sent to the call received; the check from a check sent to its verdict.

| One call in the trial | Gate, this run | Gate, table run | Check, this run | Check, table run |
| --- | --- | --- | --- | --- |
| Pending | 1.9 (250) | 11.4 (60) | 0.6 (1,486) | 10.0 (3,313) |
| Final, with the 500 ms hold | 502.1 (173) | 511.9 (48) | 0.5 (205) | 10.1 (48) |

The table run is `20261222T185204Z-222c8c`, on the same VioletFish build and the same VM. In this run each trial started from a fresh VioletFish state directory, with no latch file. In the table run the latch files had grown with every run in the VM, 2,346 by its end, and the check service reads them at every check. That they are the cause of the difference is an inference: neither run was built to measure it, and the two also use different outlaws. The rows with no counterpart here, 20 calls at once and S7c0, are in [analysis-after-run.md](analysis-after-run.md).
