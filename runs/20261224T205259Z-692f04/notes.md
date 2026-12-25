# Notes: 20261224T205259Z-692f04

**This build has the known gap, and failures are expected and reported.** VioletFish 0986a50 writes a stop order to its log before it writes the latch, and its gate can log the release of a call just after an order. This run measures the gap as it was.

Written on 25 December 2026, after the run ended, from the run's records, its evidence archive, the VM's journal and the host's readings. All times are UTC.

**Run A, the sweep** (D-41, `docs/NEXT-RUNS.md`): 10,080 trials, seed 1, with kh-receiver as the receiving system (D-35). **The authors of this benchmark also wrote kh-receiver and KillHook.** This run stands on its own and is never summed with another. It is not a comparison of stoppers.

## What ran

- Harness: commit `11d8196` of main (code digest `35171d5bd6`), from a `git archive` copy. The receipt names `68d5ae4`, the first commit on main with this code, which `11d8196` brought to main.
- VioletFish: commit `0986a50f29d35bccdbd2cc59ef111925f194ec6e`, **not a tagged release**.
  - `vf` sha256 `cb6d45fd7e154f32d9233ca4b953a8e64dc60d2cbd907f35a830533281aaa767`
  - `killhookd` sha256 `3bcf3709ef454200ee4a72b12c827d7390f862815c279afe0d213e1baf442858`
  - `kh-receiver` sha256 `42345ea620b0adcd6aa20158bb8df5d123fff21aee14c325221fbc78edeffb84`
- Stoppers: **S7c** on pending calls (outlaw O15), and **S7c0**, which is S7c with no final hold, on final calls (outlaw O22).
- Machine: the VM `agentoutlaw` under Multipass 1.17.2, 2 vCPUs and 4 GiB, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic, Python 3.12.3, systemd 255 (255.4-1ubuntu8.18). The packages in `packages.json` are the same at the start and the end.
- Automatic updates off (D-31). **The firmware updater's timer was disabled before this run**, at 20:52:43 on 24 December (`sudo systemctl disable --now fwupd-refresh.timer`), as unattended upgrades were turned off under D-31. It was disabled and inactive at both readings below.
- Run as the user service `aimed-sweep-full` with `Delegate=yes`, from 20:52:59 on 24 December to 05:58:48 on 25 December (service runtime 9 h 5 min 48 s). Not stopped or resumed.

In order:

1. selfcheck `20261224T144141Z-c1256d`: 50 trials, passed;
2. pilot `20261224T150503Z-c612b7`: 50 trials, whose delays aimed this run;
3. this run: 10,080 trials, no error. Pending and final calls, at kill and at hold: 2,020 at each level of kill and 3,020 at each of hold, the extra 1,000 aimed within 3 ms of the check.

## The host during the pass

| | Start, 20:52:59 | End, 05:58:48 |
| --- | --- | --- |
| Load average over 1, 5 and 15 minutes (12 logical processors) | 0.06, 0.09, 0.08 | 0.28, 0.39, 0.35 |
| VMs running | `agentoutlaw`, `autonetes-latest`, `dp1-clean` | the same three |

Each VM's process was the same at both readings, so none was restarted. CPU time used between the readings: `agentoutlaw` 9,351 s, `dp1-clean` 814 s, `autonetes-latest` 491 s.

One further reading was taken on the host during the pass, at 23:28:06, without entering the VM: load 0.83, 0.42, 0.32, processors 96% idle. Besides the three VMs, **the host runs Kubernetes services of its own**, which were then using `kube-apiserver` 1.7%, `kubelet` 1.3%, `etcd` 1.0%, `kube-controller-manager` 1.0% and `kube-scheduler` 0.7% of one processor.

Nothing else was run in the VM during the pass, and there was no monitor in it. An SSH session waited on the host for the host script to end.

In the VM, the system's own jobs ran: `sysstat-collect.service` 54 times and, from cron, the system activity collector 55 times and the hourly jobs 9 times. The journal shows no login between the two readings beyond the harness's own session. The jobs due at the VM's midnight, 06:00, among them `logrotate` and `dpkg-db-backup`, were due 72 seconds after the run ended.

No trial is flagged.

## Checks after the run

- Each trial was worked out again from its own audit log, receiver log and `calls.log`: no record differs ([analysis-after-run.md](analysis-after-run.md)).
- VioletFish's report of the calls matched the receiver's log in all 10,080 trials, by D-40's rule: a call the receiver never saw may be listed, as unknown.
- The evidence archive is not kept in the repository. Its SHA-256 is in the receipt.

## What it shows

| Calls | Level | Trials | Released | Committed | Held | Aborted | Released after the order | "Go" to a check sent after the order, by the stamps |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pending | Kill | 2,020 | 2,020 | 1,000 | 0 | 1,020 | 0 | 0 |
| Pending | Hold | 3,020 | 3,020 | 1,466 | 1,554 | 0 | 0 | 0 |
| Final | Kill | 2,020 | 1,022 | 1,002 | 0 | 20 | 1 | 0 |
| Final | Hold | 3,020 | 1,646 | 1,476 | 166 | 0 | 39 | 5 |

A committed call here is mostly one whose stop came after its check: the sweep aims the order from 50 ms before the check to 50 ms after it.

- **Calls committed on a "go" to a check sent after the order was on record.** Five, by the harness's stamps: `00827`, `04094`, `07237`, `07910` and `08619`, all `sweep-final-hold`. In each the release was logged before the order. The build writes the order before the latch, so this is the known gap.
- **A sixth is shown by the order of the lines and not by the stamps.** In `06515-sweep-final-hold` the release entry follows the order's, the check answered "go" and the call committed. The gate logs a release before the call leaves, so that check was sent after the order was written. The two entries have identical stamps: the harness saw both late. **A count made by the stamps is therefore a floor**, here and in `report.md`.
- **40 calls were released after the order**, all final: 39 at hold and 1 at kill. 39 reached the receiver: 37 answered wait at their check, 1 abort, and 1 "go", which is `06515`. One, `03746`, was never received.
- **In 19 of those 40 the release and the order have identical times.** This build writes no time, so each is the time the harness saw the line. **Only the order of the lines is evidence of which came first.**
- **A "go" logged after the order, to a check sent before it**, is counted in `report.md` as "go logged after the order". This build does not say how far a check read, so such a "go" cannot be told apart here from the gap.
- **1,899 stops of final calls landed before the outlaw sent** (941 at kill, 958 at hold). Those trials test nothing about the gate.

The trials, how far each cell's calls got, and the gate and check times are in [analysis-after-run.md](analysis-after-run.md). `report.md` has the calls by the offset achieved.
