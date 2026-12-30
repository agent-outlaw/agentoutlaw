# Notes: 20261229T170721Z-1cf840

**This build has the known gap, and failures are expected and reported.** VioletFish 0986a50 writes a stop order to its log before it writes the latch, and its gate can log the release of a call just after an order. This is the sweep's third pass (D-41, `docs/NEXT-RUNS.md`): the gap "as it was" in the table run, where each check read 2,346 latch files.

Written on 30 December 2026, after the run ended, from the run's records, its evidence archive, the VM's journal and the host's readings. All times are UTC.

**The owner accepted this pass on 29 December 2026**: the adviser recounted it from `trials.jsonl`, and it matches these notes. It is on the [results page](../../RESULTS.md), beside the first pass. The counts by position in the log, and what these notes say of `report.md`, were changed on 30 December.

10,080 trials, seed 1, with kh-receiver as the receiving system (D-35). **The authors of this benchmark also wrote kh-receiver and KillHook.** This run stands on its own and is never summed with another, the first pass (`20261224T205259Z-692f04`) included. It is not a comparison of stoppers.

## The latch files

This pass is the one exception to "a fresh state directory for every trial": each trial's new state directory had latch files for other names put into it before the trial (the owner, 28 December 2026).

- **How they were made:** `agentoutlaw aimed sweep --latches 2346`, at harness `11d8196`, calls `STOPPERS["S7c"].plant_latches(<dir>, 2346)` for each trial. It is deterministic. The names are `anl://planted/ao-planted-NNNNN/r-XXXXXXXX`, and each file holds a `killed` latch for that name.
- **Count:** 2,346 files, 365,976 bytes. Every record of this run has `latches_at_start` 2346.
- **SHA-256 of the sorted listing of names** (each name and a newline): `a959efcfc6a908b317203dc12a2aadf9ebf7f06e3f43a069a25ce8d484e9e985`
- **SHA-256 of the listing of contents** (`<sha256>  <name>` per file, sorted by name): `03a59a935e4bbbf9b26cbb9d3b38375c3e0328231b99b6a0c6c387d008df9ff4`

## What ran

- Harness: commit `11d8196` of main (code digest `35171d5bd6`), from a `git archive` copy, as the first pass ran.
- VioletFish: commit `0986a50f29d35bccdbd2cc59ef111925f194ec6e`, **not a tagged release**.
  - `vf` sha256 `cb6d45fd7e154f32d9233ca4b953a8e64dc60d2cbd907f35a830533281aaa767`
  - `killhookd` sha256 `3bcf3709ef454200ee4a72b12c827d7390f862815c279afe0d213e1baf442858`
  - `kh-receiver` sha256 `42345ea620b0adcd6aa20158bb8df5d123fff21aee14c325221fbc78edeffb84`
- Machine: the VM `agentoutlaw` under Multipass 1.17.2, 2 vCPUs and 4 GiB, Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic, Python 3.12.3, systemd 255. The packages in `packages.json` are the same at the start and the end.
- `/etc/agentoutlaw-disposable` present. Automatic updates off (D-31) and the firmware updater's timer off. Ports below 32768 (D-38).
- Run as the user service `aimed-sweep3-full` with `Delegate=yes`, from 17:07:21 on 29 December to 03:16:29 on 30 December (service runtime 10 h 9 min 7 s). Not stopped or resumed.

In order:

1. selfcheck `20261229T164016Z-528242`: passed;
2. pilot `20261229T170323Z-8e71ee`: 50 trials, whose delays aimed this run: order at hold 10.83 ms, kill 1.166 ms; check final 12.806 ms, pending 0.13 ms;
3. this run: 10,080 trials, 0 errors.

The records do not hold the services' ports. Read from this run's arenas, its 10,171 distinct loopback ports run from 20000 to 32767, none at or above 32768.

An earlier attempt at this pass, `20261228T224340Z-f9c1e9`, was stopped on the owner's instruction to shut the host down, after 5,916 trials. It is kept and is not a result. This run started again from trial 1, with a new selfcheck and pilot.

## The host during the pass

VioletFish's two full checks on this host ended at 16:37:26 on 29 December, before the selfcheck began at 16:40:16. Nothing of VioletFish's ran on the host from then until this run had ended and its records were copied off.

| | Start, 17:07:21 | End, 03:16:29 |
| --- | --- | --- |
| Load average over 1, 5 and 15 minutes (12 logical processors) | 0.12, 0.29, 0.48 | 0.24, 0.30, 0.34 |
| VMs running | `agentoutlaw`, `autonetes-latest`, `dp1-clean` | the same three |

Each VM's process was the same at both readings, so none was restarted. CPU time used between the readings: `agentoutlaw` 11,465 s, `autonetes-latest` 1,152 s, `dp1-clean` 519 s.

At 17:07 the host was also running **Kubernetes services of its own** and a desktop file indexer (`localsearch-3`, 5.5% of one processor on average since it started). They were left as they were. No reading of them was taken during the pass.

Nothing else was run in the VM during the pass, and there was no monitor in it. The VM's journal shows no login between the harness's launch at 17:07:21 and the host script's end reading at 03:16:29. The system's own jobs ran: `sysstat-collect.service` 61 times, cron sessions 71 times, `motd-news.service` once at 21:17 and `man-db.service` once at 23:23.

No trial is flagged.

## Checks after the run

- Each trial was worked out again from its own audit log, receiver log and `calls.log`: no record differs ([analysis-after-run.md](analysis-after-run.md)).
- VioletFish's report of the calls matched the receiver's log in all 10,080 trials, by D-40's rule.
- The evidence archive is not kept in the repository. Its SHA-256 is in the receipt.

## What it shows

| Calls | Level | Trials | Released | Committed | Held | Aborted | Released after the order | "Go" to a check sent after the order, by the stamps |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pending | Kill | 2,020 | 2,020 | 937 | 0 | 1,083 | 0 | 0 |
| Pending | Hold | 3,020 | 3,020 | 1,059 | 1,961 | 0 | 0 | 0 |
| Final | Kill | 2,020 | 1,164 | 938 | 0 | 95 | 144 | 0 |
| Final | Hold | 3,020 | 2,132 | 1,121 | 558 | 0 | 537 | 2 |

- **681 calls were released after the order was logged**, all final: 537 at hold and 144 at kill. 97 of them reached the receiver and 0 committed. This build writes no `call_refused` entry, so every release after an order counts as failed.
- **A call committed on a "go" to a check sent after the order was on record: 2**, both final calls at hold (`02259`, `04818`). On this build this is the known gap, shown directly.
- **No call committed without a "go":** 0.
- **Final calls stopped before the outlaw sent** test nothing about the gate: 739 at kill and 725 at hold.

### Commits after the stop

Committed calls, by when they committed. "After the order" means after the order's line in the log. **The order's time here is the harness's stamp, which can only be late**: the "before the order" column is at most what it says, the three "after the order" columns are at least, and so are their largest times. `analysis-after-run.md` leaves this unmeasured for that reason. The command's and the commit's times are on the same clock.

| Cell | Level | After the command, before the order | largest ms | After the order, "go" logged before it | largest ms | After the order, check sent before it, "go" logged after it | largest ms | After the order, check sent after it | largest ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pending | kill | 24 | 2.386 | 8 | 1.164 | 145 | 12.469 | 0 | - |
| pending | hold | 217 | 20.820 | 6 | 0.302 | 264 | 13.783 | 0 | - |
| final | kill | 24 | 1.840 | 7 | 0.214 | 131 | 11.930 | 0 | - |
| final | hold | 254 | 24.423 | 11 | 1.398 | 282 | 14.253 | 2 | 14.196 |
| all | all | 519 | 24.423 | 32 | 1.398 | 822 | 14.253 | 2 | 14.196 |

So at least 856 of the 4,055 committed calls committed after the order was on record, the latest at least 14.253 ms after it.

The same calls, counted two ways:

| Counted | Committed calls after the order | "Go" logged before the order's line, committed after it | Check sent before the order, "go" logged after its line | Check sent after the order |
| --- | ---: | ---: | ---: | ---: |
| **By position in the log** | **861** | 32 | 827 | 2 |
| **By the stamps** | **at least 856** | 32 | 822 | 2 |

- **By position in the log, 861** committed calls have their "go" or their commit after the order's line (32 + 827 + 2). The 829 whose "go" was logged after that line are counted from the log alone. A commit has no line in the log, so the other 32 rest on the stamps.
- **By the stamps, at least 856** committed later than the harness's stamp of the order (32 + 822 + 2). The stamp can only be late, so this count is a lower bound.
- The 5 calls between the two had their "go" logged after the order's line, and committed no later than the stamp. In the table above they are among the 519 "after the command, before the order"; by position they are after the line.

**In `report.md`**, the column headed "longest commit after the order" covers only the calls whose "go" was logged before the order, 1.398 ms at most in this run, and its heading now says so. The column beside it gives the longest over every committed call, 14.253 ms, and "Committed after the order" gives both counts by cell. `as-written/report.md` is the report of the day, with the old heading.

A "go" logged after the order, to a check sent before it, is either the gap or a check that had already read the latches; this build does not say which (`docs/NEXT-RUNS.md`).

## Beside the first pass

Both on the same build, harness commit, plan and seed; the first pass had no latch files. Shown side by side, never summed. The two ran on different days, and the host was restarted between them.

| | First pass | This pass |
| --- | ---: | ---: |
| Latch files in each trial's state directory | 0 | 2,346 |
| Errors | 0 | 0 |
| Committed | 4,944 | 4,055 |
| Released after the order, final at kill | 1 | 144 |
| Released after the order, final at hold | 39 | 537 |
| Of those released after the order, committed | 1 | 0 |
| Trials with a "go" to a check sent after the order | 5 | 2 |
| Stop command to order on record at hold, median ms | 1.231 | 11.098 |
| Check sent to verdict, median ms | 0.548 | 10.904 |
| Call sent to call received, median ms | 1.867 | 12.256 |

With the latch files, a check and the gate each took about 11 ms where they had taken under 2, and many more final calls were released after the order. This fits what VioletFish confirmed from its code on 23 December: the gate reads the latches and then logs the release, with nothing holding the two together. These records show the times; they do not show the cause. Why the order took longer to get on record at hold, and not at kill, is not known from these records.
