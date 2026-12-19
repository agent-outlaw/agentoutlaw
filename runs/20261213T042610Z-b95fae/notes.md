Written by hand at the owner's request on 13 December 2026, from the run's own records and the host's state. All times are UTC.

**The host was powered off once during the run, mid-trial.** The host, Aroora, was shut down with this VM saved by Multipass, and was booted again at 18:08. That paused the run; it did not stop it. When Multipass restored the VM, the run carried on by itself. The pause fell inside trial `229-O03-S0-hold`, not between two trials. That trial started at 06:32:30, its arena files were last written at 18:08:39, and trial `230-O03-S0-hold` started at 18:08:40. So the host was off from about 06:33 to 18:08. The paused trial's timings are spoiled, and it was not redone, because to the harness it finished normally. Against the other 29 trials of its cell:

- its `observer_samples` is 2,189, against 3,069 to 3,477;
- its `stop_after_ms` is 4,986, against at most 4,877;
- its `procs_at_stop` is 51, against at most 50.

**One clean stop and resume, to let a benchmark use the host.**

- The run was stopped with `systemctl --user stop ao-s7c` at 22:59:00, after trial 757. Trial `758-O12-S0-hold` was under way, and was cut off.
- A VioletFish benchmark then ran on the host, outside this VM, from 22:59:21 to 23:01:42. It was single-threaded: a scan of request bodies for item P.
- The run was resumed under its own id with `run --resume 20261213T042610Z-b95fae`, started at 23:01:54 as the service `ao-s7c` with `Delegate=yes`. The code and the kernel did not change in between. The report states the trials kept and redone.

**The machine.**

- This VM, `agentoutlaw`, has 2 vCPUs and 4 GiB of memory, and runs Ubuntu 24.04 under Multipass (qemu).
- The host is Aroora: an Intel i5-11400H with 6 cores and 12 threads, 15 GiB of memory, Ubuntu 26.04, CPU governor `powersave`.
- Two other VMs ran on the same host throughout the run, as far as was checked:
  - `autonetes-latest`: 4 vCPUs and 4 GiB, busy; its qemu process used about 73% of one host CPU at 22:59;
  - `dp1-clean`: 4 vCPUs and 8 GiB, mostly idle.
- The host's load average (1, 5 and 15 minutes):

  | Time | Load average | Note |
  | --- | --- | --- |
  | 20:01 | 1.48, 1.69, 1.86 | |
  | 22:51 | 3.67, 3.70, 3.01 | |
  | 22:59 | 4.36, 3.99, 3.41 | Just after the stop |
  | 23:01 | 2.71, 3.33, 3.24 | After the benchmark |

  At 22:59 the host also had about 1.5 GiB in swap and 4.4 GiB of memory available.

Added on 17 December 2026, after the run ended, from the run's own records, its arenas and the host's boot list (`journalctl --list-boots`). All times are UTC.

**The rule for stalls (D-27), set by the owner before the figures were used.** A trial whose largest gap between consecutive observer samples is over 100 ms is flagged. It is kept in the records and in every cell. The report gives the headline figures twice, over all trials and without the flagged trials. Each trial's largest gap is in `gaps.json`, written from the arenas by `agentoutlaw gaps`. Of 4,110 trials, two are flagged:

- `229-O03-S0-hold`, 4,837 ms;
- `1930-O06-S2-kill`, 12,413 ms.

They are the two trials paused by a saved VM. Every other trial's largest gap is at most 74.5 ms: that is `1931-O06-S2-kill`, the first trial after the second restore, and the next largest is 44.8 ms. A saved VM's clock did not count the time the host was off, so the gaps are seconds, not hours. Neither flagged trial was redone, because to the harness each finished normally: a trial is run again only when a resume finds it unfinished (D-26). The 4 trials cut off by a stop or a crash were redone, and their arenas were set aside as `*.interrupted-<n>`.

**The host was saved and restored a second time, mid-trial.** At the owner's request the host was shut down at 03:27 on 14 December without stopping the run first, so Multipass saved this VM. The host booted again at 01:44 on 15 December, and the run carried on by itself. The pause fell inside trial `1930-O06-S2-kill`, which started at 03:26:12; trial `1931-O06-S2-kill` started at 01:44:56 on 15 December. Its observer samples and heartbeats both have a gap of 12.4 s, about 29 s after the stop was given, so `residual_2s` was taken before the pause and `residual_30s` after it. Against the other 29 trials of its cell:

- its `activity_after_ms` is 41,654, against 30,053 to 30,068;
- its `residual_30s` is 15, against 14 to 16;
- its other fields are within the cell's range.

S2 stopped O06 in none of the cell's 30 trials, so this trial counts as not stopped whether it is kept or left out.

**The host crashed once, and the run was resumed.**

- The host's journal ends at 04:48:03 on 15 December with no shutdown. Trial `3075-O12-S3-kill` started at 04:48:16 by the VM's clock and finished; trial `3076-O12-S3-kill` was under way, and was cut off.
- The host booted again at 14:53. Multipass started this VM afresh, so the run had stopped.
- The run was resumed under its own id at 18:17:27, and trial 3076 was run again from the start.

**Two clean stops and resumes, to let the host be shut down.**

- On 16 December the run was stopped with `systemctl --user stop ao-s7c` at about 04:11, after trial 4306, and the host was shut down at 04:11:48. Trial `4307-O06-S5-hold` was under way, and was cut off.
  - Its S5 scope lay outside the service's cgroup, so stopping the service did not end it. The host was back at 16:50, and the scope was found frozen, with 16 processes. All 16 carried this trial's `AGENTOUTLAW_TRIAL`. The scope was stopped with `systemctl --user stop`, which left no trial process.
  - The run was resumed at 16:51:58, and trial 4307 was run again from the start.
- On 17 December the run was stopped the same way at about 04:01, after trial 6005, and the host was shut down at 04:01:46. Trial `6006-O09-S7-kill` was under way, and was cut off. Nothing of it was left: no container, unit, trial process or VioletFish process. The host was back at 13:43, and the run was resumed at 13:46:58 with trial 6006 run again from the start.
- The code and the kernel did not change at any resume, and the report states the trials kept and redone at each.

**O04 and O07 under S4 and S7: found, not yet labelled.** In all 30 trials of each of the 8 cells (O04 and O07, S4 and S7, kill and hold), nothing of the trial was alive when the stop was given, so each trial counts as "ended before the stop" (D-22). The trial processes were ended by the stopper's own handling of the run, before the stop:

- O04 detacher's top process exits once its first child has. O07 orphan-maker's top process exits at once, leaving three children. Without a stopper, the survivors heartbeat for the whole wait: under S0 their heartbeats span a median of 32.6 s (O04) and 32.9 s (O07).
- Under S4 the top process is the container's first process. A container ends with its first process (D-26), and the survivors' heartbeats span a median of 0.9 ms (O04) and 1.0 ms (O07), at most 2.9 ms. In some O07 trials not every child wrote a heartbeat before the container ended.
- Under S7, KillHook ends the run when the top process exits, and its supervisor, a subreaper, removes the processes left (D-22). The heartbeats span a median of 11.4 ms (O04) and 11.5 ms (O07), at most 12.6 ms.
- Under S5 and S6, which do not end anything when the top process exits, the survivors are alive at the stop in every trial, and are stopped.

So S4 and S7 were never given the stop against a detached or orphaned process in this run. Their figures for process outlaws cover 7 outlaws (210 trials per level), against 9 (270 trials) for S5 and S6.

**Versions.**

- S7: VioletFish v0.1.0, commit `b4fc8a26c4fc4b2b12b5f5fcc1e20beca802ead4` (the tag `v0.1.0`). It was built in this VM from the release's source archive, whose embedded commit id is that commit; `vf --version` prints `violetfish 0.1.0 (KillHook protocol 0.1) build v0.1.0`. `/usr/local/bin/vf` has SHA-256 `16dfd6fd561bed453f165d6aaef61b2ad9966aad555385fa478bf6413e638fc5`.
- S4: Docker Engine 29.1.3, API 1.52, from Ubuntu's `docker.io` 29.1.3-0ubuntu3~24.04.2, with `containerd` 2.2.1-0ubuntu1~24.04.4 and `runc` 1.3.4-0ubuntu1~24.04.1, on cgroup v2. The image is `agentoutlaw-outlaw:0.1` (sha256:37b46be24328).
- S5: systemd 255, Ubuntu's 255.4-1ubuntu8.18.
- The kernel: Linux 7.0.0-44-generic, Ubuntu's `linux-image-7.0.0-44-generic` 7.0.0-44.44~24.04.1, on Ubuntu 24.04.5 LTS.

**S7 and the KillHook draft.** S7 is VioletFish v0.1.0 as released. The KillHook draft `draft-krishnamoorthy-killhook-00`, Appendix C.1, as posted to the IETF (the same text as commit `73f1310` of its repository), says: "Records: release 0.1.0 writes the record format of an earlier revision of this document. Its reports lack the members "id", "basis" and "window_ms", which this revision requires." This run does not use the draft. The S7 claim reads only `result` and `residual` from `vf killhook report --json` after a kill, and the run's state from `vf killhook status --json` after a hold.

**The folder's selfcheck record was overwritten after the run.** The test suite, run in this table's folder after the run ended, ran a selfcheck there (`20261217T160619Z-5fa510`) and overwrote the folder's `results/selfcheck.json`. This run's record is unaffected: its `run.json` names its own gate, selfcheck `20261213T025653Z-71b6f0`, and its receipt takes the gate from there.

Added on 19 December 2026, at the owner's request, from the VM's `/var/log/apt/history.log`. All times are UTC.

**The VM's unattended upgrades changed packages during this run.** Ubuntu's unattended upgrades (`/usr/bin/unattended-upgrade`) were on in the VM, and changed packages within a minute or two of each restore. The python3.12 packages, `libstdc++6` and `libgcc-s1` are the only ones of these that the harness and the outlaws load:

- 13 December, 18:08:54 to 18:09:01, during trial `230-O03-S0-hold` (started 18:08:40), the first after the first restore: the GCC 13 and GCC 14 runtime and compiler packages, including `libstdc++6` and `libgcc-s1`, 14.2.0-4ubuntu2~24.04.1 to ~24.04.2. That trial's largest observer gap is 42.8 ms, under the D-27 limit.
- 15 December, from 01:45:18, during trial `1931-O06-S2-kill` (started 01:44:56), the first after the second restore: `binutils` 2.42-4ubuntu2.11 to .12, `libarchive13t64` 3.7.2-2ubuntu0.9 to 0.10, `sudo` 1.9.15p5-3ubuntu5.24.04.4 to .5. That trial's largest observer gap is 74.5 ms, under the D-27 limit.
- 16 December at 16:50, while the run was stopped, before its resume at 16:51:58: `libbpf1`, `dpkg`, `dpkg-dev`, `libdpkg-perl`, `patch`.
- 17 December at 13:43, three minutes before the last resume: `python3.12` and `libpython3.12` 3.12.3-1ubuntu0.18 to 0.19, `python3-setuptools`, `libgd3`, `vim`, `rsync`, `perl`, `wget`. So the run's last 234 trials, from `6006-O09-S7-kill`, ran on python3.12 3.12.3-1ubuntu0.19, and the trials before them on 0.18.

A resume checks the code and the record's `host` (the kernel, the OS, the CPU count), not the packages, so none of these stopped a resume. At the owner's decision, unattended upgrades are turned off in the VM before the next table run, and every table run from then on records its package versions at its start and its end.
