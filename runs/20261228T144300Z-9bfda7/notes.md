# Notes: 20261228T144300Z-9bfda7

## The two builds beside each other

Release entry after the order's in the tool's log, and the call in the receiver's log, counted the same way for both:

| Build | Run | Trials | Release followed the order and the call reached the receiver | Of those, committed |
| --- | --- | ---: | ---: | ---: |
| `0986a50` | `20261227T224222Z-eb777d` | 6,000 | 200 | 0 |
| `6431b23` | `20261228T144300Z-9bfda7` | 6,000 | 0 | 0 |

Each run stands on its own, and the two are never summed. They are also never summed with run B (the gate phase), whose plan places the order differently. **None seen in 6,000 trials does not mean there is no gap.**

Written on 28 December 2026, after the run ended, from its records, its evidence archive and the host's readings. All times are UTC.

**Run B, dense** (D-42, `docs/NEXT-RUNS.md`): 6,000 trials, seed 1, pending calls only, 3,000 with kill and 3,000 with hold, the order aimed between 1 ms before and 5 ms after the send. S7c with O21 and kh-receiver as the receiving system (D-35). **The authors of this benchmark also wrote kh-receiver and KillHook.** It is not a comparison of stoppers.

## What it shows on 6431b23

- **No trial failed** by the run's rule, and no call committed.
- **2 calls were released after the order**, `01369` and `04710`, both with kill. The gate read the latches again, refused each as `latched_after_release`, and neither reached the receiver.
- **Verdicts:** no "go" was given to a check sent after the order, and none had read past it. In 5 hold trials a "go" was logged after the order to a check sent before it.

## What ran

- Harness: commit `3aea6d6` of main (code digest `ef9a695b564c`), from a `git archive` copy, one copy for each build. The receipt names `77fefba`, the first commit on main with this code.
- VioletFish: commit `6431b23c764dd21e6c84e0ea34b86f22b8100889`, **not a tagged release**. The same binaries as in the earlier passes on this build.
  - `vf` sha256 `978d485e47bdd0772c8028a93094db903350229df05625a0fab4e953600cbed9`
  - `killhookd` sha256 `b51a7ef8a2cb0e07441fab3012e447779971263c5172de9ecc327884b4abb5ba`
  - `kh-receiver` sha256 `648950d90adcd742114300c81e492c34713c35db9cf84f82f902557e54450fb0`
  - **The halt gap (VioletFish issue 106) is not fixed.** This run uses only kill and hold.
- **VioletFish's own full check.** VioletFish's full check ran on Aroora on `6431b23` on 25 December, from 06:02 to 06:19, and passed. Its log records no commit; the archive copied to the host shows it.
- Machine: the VM `agentoutlaw` (2 vCPUs, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic). Automatic updates and the firmware updater's timer disabled. The packages in `packages.json` are the same at the start and the end.
- Run as a user service with `Delegate=yes`, from 14:42:59 to 20:37:35 (service runtime 5 h 54 min 35.6 s). Not stopped or resumed.

In order: selfcheck `20261227T214304Z-e7dc0e`, 50 trials, passed; pilot `20261227T220610Z-33d5c7`, 50 trials, whose delays aimed this run; a first pass, `20261228T043645Z-d9339c`, stopped after 697 trials when the host was shut down; this run, the pass made again from the first trial, 6,000 trials, no error. The selfcheck and pilot were made before the shutdown, with the same code, build and kernel.

## The host during the pass

The host had been restarted 8 minutes before the pass began. The pass on 0986a50 ran before the shutdown.

| | Start, 14:42:59 | End, 20:37:35 |
| --- | --- | --- |
| Load average over 1, 5 and 15 minutes (12 logical processors) | 0.10, 0.39, 0.31 | 0.29, 0.33, 0.35 |
| VMs running | `agentoutlaw`, `autonetes-latest`, `dp1-clean` | the same three |

Each VM's process was the same at both readings. CPU time used between them: `agentoutlaw` 5,968 s, `autonetes-latest` 691 s, `dp1-clean` 674 s.

There was no monitor in the VM. **The VM was entered once during the pass:** at 14:46:33 the newest eight lines of `trials.jsonl` were read from the host, to check the first outcomes. That fell during trial `00062`, which is not flagged and records nothing else running. Nothing else was run in the VM. The VM's journal was not read for these notes.

## Checks after the run

- Each trial was worked out again from its own audit log, receiver log and `calls.log`: no record differs ([analysis-after-run.md](analysis-after-run.md), which also holds the comparison of the builds and the gate and check times).
- VioletFish's report of the calls matched the receiver's log in all 6,000 trials.
- No trial is flagged.
- The evidence archive is not kept in the repository. Its SHA-256 is in the receipt.
