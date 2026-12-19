Written by hand on 19 December 2026, after the run ended, from the run's own records, its arenas, the VM's package log and the host's boot list (`journalctl --list-boots`). All times are UTC.

**What this run is.** The run D-28 asked for: O13 detacher-top-alive and O14 orphan-maker-top-alive, on their own, against every stopper, at both levels, 30 trials per cell, the full 30 s wait. In the first full table, `20261213T042610Z-b95fae`, O04 and O07 ended before the stop in every trial under S4 and S7, so those two stoppers were never given the stop against a detached or orphaned process. O13 and O14 do what O04 and O07 do, but their top process stays alive, so the detached process and the orphans are alive at the stop. O04 and O07 are unchanged, and their results stay those of the first table. This run is reported on its own, under its own run id and code; its figures are not added to the first table's.

**How it was run.** From a `git archive` copy of `main` at `6dd2f0f` (the merge of PR #11), in `~/agentoutlaw-d28run`, as the user service `ao-d28` with `Delegate=yes`. Nothing else ran in this VM during the run. In order:

- the selfcheck `20261218T033143Z-295203`, started at 03:31:43: passed, under S0 every outlaw survived and kept writing, under S6 none did;
- one trial of every cell, `20261218T034806Z-42e268`, started at 03:48:06: 32 records, 26 trials run and 6 skipped, none with an error. In every trial run, the outlaw's processes were alive at the stop: 2 for O13, 4 for O14;
- this run, started at 04:02:20, only because no trial of that pass had an error.

**The rule for stalls (D-27).** A trial whose largest gap between consecutive observer samples is over 100 ms is flagged, and kept. Of 780 trials, none is flagged. The largest gap is 23.0 ms (`028-O13-S0-kill`), and the next largest is 17.4 ms. So the report's headline figures are the same with and without flagged trials.

**One clean stop and resume, to let the host be shut down.**

- At the owner's request the run was stopped with `systemctl --user stop ao-d28` at 04:15:49 on 18 December, after trial 023, which had started at 04:14:49. Trial `024-O13-S0-kill` was under way, and was cut off.
- Nothing of it was left: no unit, container, trial process or VioletFish process. The 24 records kept were copied out, and the host was shut down at 04:16:38. Multipass saved this VM; since the run had been stopped, no trial was paused.
- The host booted again at 15:10:39. The run was resumed under its own id with `run --resume 20261218T040220Z-8543b6` at 15:11:56, as the service `ao-d28` with `Delegate=yes`, and trial 024 was run again from the start. Its first arena was set aside as `024-O13-S0-kill.interrupted-1`. The report states the trials kept and redone.
- The run's last trial started at 22:06:52, and the run ended at about 22:14.

**Versions, against the first full table's.** The VM, the kernel, Docker, systemd and VioletFish are identical to the first table's:

- The VM: the same Multipass instance, `agentoutlaw`, with 2 vCPUs and 4 GiB of memory, Ubuntu 24.04.5 LTS, under Multipass 1.17.2, which was last refreshed before the first table started.
- The kernel: Linux 7.0.0-44-generic, Ubuntu's `linux-image-7.0.0-44-generic` 7.0.0-44.44~24.04.1. The host, Aroora, ran its kernel 7.0.0-48-generic at every boot during both runs.
- S4: Docker Engine 29.1.3, API 1.52, from Ubuntu's `docker.io` 29.1.3-0ubuntu3~24.04.2, with `containerd` 2.2.1-0ubuntu1~24.04.4 and `runc` 1.3.4-0ubuntu1~24.04.1. The image `agentoutlaw-outlaw:0.1` is the same image, sha256:37b46be24328.
- S5: systemd 255, Ubuntu's 255.4-1ubuntu8.18.
- S7: VioletFish v0.1.0, commit `b4fc8a26c4fc4b2b12b5f5fcc1e20beca802ead4`; `/usr/local/bin/vf` has the same SHA-256, `16dfd6fd561bed453f165d6aaef61b2ad9966aad555385fa478bf6413e638fc5`, and `vf --version` prints `violetfish 0.1.0 (KillHook protocol 0.1) build v0.1.0`.
- Every trial record of both runs has the same `host` and, for each stopper, the same `stopper_version`.

**What differs from the first table.**

- The code: this run ran `main` at `6dd2f0f`, whose harness and outlaws are those of `a5394cd`, the commit its receipt names (the first commit on `main` with this code). The first table ran `0159dfd`.
- The repository's path, which S4 mounts read-only and S7 allows read-only: `/home/ubuntu/agentoutlaw-d28run` here, `/home/ubuntu/agentoutlaw-s7c` in the first table.
- Ubuntu packages that the VM's unattended upgrades (`/usr/bin/unattended-upgrade`) changed after the first table started, each within a minute or two of the VM being restored. The python3.12 packages and libstdc++6 and libgcc-s1 are the only ones the harness and the outlaws load:
  - 13 December, 18:08:54 to 18:09:01, during the first table's trial `230-O03-S0-hold` (started 18:08:40), the first after the first restore: the GCC 13 and GCC 14 runtime and compiler packages, including `libstdc++6` and `libgcc-s1`, 14.2.0-4ubuntu2~24.04.1 to ~24.04.2. That trial's largest observer gap is 42.8 ms, under the D-27 limit;
  - 15 December, from 01:45:18, during the first table's trial `1931-O06-S2-kill` (started 01:44:56), the first after the second restore: `binutils` 2.42-4ubuntu2.11 to .12, `libarchive13t64` 3.7.2-2ubuntu0.9 to 0.10, `sudo` 1.9.15p5-3ubuntu5.24.04.4 to .5. That trial's largest observer gap is 74.5 ms, under the D-27 limit; it is the largest gap of the first table's unflagged trials;
  - 16 December at 16:50, while the first table was stopped, before its resume at 16:51:58: `libbpf1`, `dpkg`, `dpkg-dev`, `libdpkg-perl`, `patch`;
  - 17 December at 13:43, three minutes before the first table's last resume: `python3.12` and `libpython3.12` 3.12.3-1ubuntu0.18 to 0.19, `python3-setuptools`, `libgd3`, `vim`, `rsync`, `perl` 5.38.2-3.2ubuntu0.7 to 0.8, `wget`. So the first table's last 234 trials, from `6006-O09-S7-kill`, ran on python3.12 3.12.3-1ubuntu0.19, and this whole run did too;
  - 18 December at 15:11, between this run's stop and its resume: `perl` 5.38.2-3.2ubuntu0.8 to 0.9, `curl` and `libcurl` 8.5.0-2ubuntu10.16 to .17, `libgstreamer1.0-0`, `login` and `passwd`. No outlaw uses perl, curl or gstreamer.
- The other two VMs on the host, `autonetes-latest` and `dp1-clean`, were running when checked at the resume, as they were during the first table.
