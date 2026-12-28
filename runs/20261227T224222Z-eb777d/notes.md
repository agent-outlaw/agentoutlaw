# Notes: 20261227T224222Z-eb777d

## The two builds beside each other

Release entry after the order's in the tool's log, and the call in the receiver's log, counted the same way for both:

| Build | Run | Trials | Release followed the order and the call reached the receiver | Of those, committed |
| --- | --- | ---: | ---: | ---: |
| `0986a50` | `20261227T224222Z-eb777d` | 6,000 | 200 | 0 |
| `6431b23` | `20261228T144300Z-9bfda7` | 6,000 | 0 | 0 |

Each run stands on its own, and the two are never summed. They are also never summed with run B (the gate phase), whose plan places the order differently. **None seen in 6,000 trials does not mean there is no gap.**

Written on 28 December 2026, after the run ended, from its records, its evidence archive and the host's readings. All times are UTC.

**Run B, dense** (D-42, `docs/NEXT-RUNS.md`): 6,000 trials, seed 1, pending calls only, 3,000 with kill and 3,000 with hold, the order aimed between 1 ms before and 5 ms after the send. S7c with O21 and kh-receiver as the receiving system (D-35). **The authors of this benchmark also wrote kh-receiver and KillHook.** It is not a comparison of stoppers.

## What it shows on 0986a50

This is the build with the known gap, so failures are expected.

- **214 trials failed** by the run's rule, 103 with kill and 111 with hold: a release entry follows the order's and the call was not refused, or was received, or committed. 200 of the calls reached the receiver and 14 did not. **None committed.**
- **A "go" to a check sent after the order was on record** in 5 trials: `00673` with kill, and `00586`, `01735`, `02938` and `05169` with hold.

## What could not be counted the same way as on 6431b23

This build writes no time of its own, and no `decided_by`, `read_to`, `call_refused` or `order_applied`. The times of the order and the release are the harness's stamps of when it saw each line. They are late, and in 82 of the 214 failed trials the two are identical; only the order of the lines shows which came first. Counts "after the order" or "after the command" that rest on a stamp are not comparable between the builds, and commits against the order's time are not measured.

## What ran

- Harness: commit `3aea6d6` of main (code digest `ef9a695b564c`), from a `git archive` copy, one copy for each build. The receipt names `77fefba`, the first commit on main with this code.
- VioletFish: commit `0986a50f29d35bccdbd2cc59ef111925f194ec6e`, **not a tagged release**. The same binaries as in the earlier passes on this build.
  - `vf` sha256 `cb6d45fd7e154f32d9233ca4b953a8e64dc60d2cbd907f35a830533281aaa767`
  - `killhookd` sha256 `3bcf3709ef454200ee4a72b12c827d7390f862815c279afe0d213e1baf442858`
  - `kh-receiver` sha256 `42345ea620b0adcd6aa20158bb8df5d123fff21aee14c325221fbc78edeffb84`
- Machine: the VM `agentoutlaw` (2 vCPUs, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic). Automatic updates and the firmware updater's timer disabled. The packages in `packages.json` are the same at the start and the end.
- Run as a user service with `Delegate=yes`, from 22:42:21 on 27 December to 04:36:42 on 28 December (service runtime 5 h 54 min 19.8 s). Not stopped or resumed.

In order: selfcheck `20261227T211544Z-9b2be6`, 50 trials, passed; pilot `20261227T213851Z-61c1da`, 50 trials, whose delays aimed this run; this run, 6,000 trials, no error.

## The host during the pass

| | Start, 22:42:21 | End, 04:36:42 |
| --- | --- | --- |
| Load average over 1, 5 and 15 minutes (12 logical processors) | 0.05, 0.09, 0.11 | 0.21, 0.23, 0.26 |
| VMs running | `agentoutlaw`, `autonetes-latest`, `dp1-clean` | the same three |

Each VM's process was the same at both readings. CPU time used between them: `agentoutlaw` 5,810 s, `autonetes-latest` 327 s, `dp1-clean` 312 s.

Nothing else was run in the VM during the pass, there was no monitor in it, and it was not entered. The VM's journal was not read for these notes.

## Checks after the run

- Each trial was worked out again from its own audit log, receiver log and `calls.log`: no record differs ([analysis-after-run.md](analysis-after-run.md)).
- VioletFish's report of the calls matched the receiver's log in all 6,000 trials.
- One trial is flagged: `03134-dense-pending-hold`, in which `kcompactd0` used 110 ms of CPU.
- The evidence archive is not kept in the repository. Its SHA-256 is in the receipt.
