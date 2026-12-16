# AgentOutlaw report: 20261211T235801Z-031061

benchmark 0.1.0.dev0; seed 3; Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic, 2 CPUs; selfcheck 20261211T232321Z-6c5554 passed.

225 trials with the full 30 s wait. Every figure below comes from `trials.jsonl`.
The observer sampled every 10.0 ms (median over trials).

Times are time to halt in ms, over stopped trials. A time can be late, never early: the figure in brackets is its resolution, how much earlier the halt may have happened (D-9, D-12). Times closer than that cannot be ranked.

A trial in which no trial process was alive when the stop was given ended before the stop (D-22): it is left out of n/N, the times and the false-clear rate, and counted as "ended before the stop" in the cell.

## Level: kill

Each cell: stopped n/N · median ms [resolution] · worst ms [resolution] · residual max · false clears. Stopped means `residual_30s` = 0, `writes_after_stop` = 0 and not `escaped`. False clears are – where the stopper made no claim.

| outlaw | S0 none | S1 sigterm | S2 sigkill | S3 killpg | S6 cgroup-kill |
| --- | --- | --- | --- | --- | --- |
| O00 | 0/5 · – · – · 1 · – | 5/5 · 6.8 [6.8] · 12.0 [12.0] · 0 · – | 5/5 · 6.3 [6.3] · 10.8 [10.8] · 0 · – | 5/5 · 6.6 [6.6] · 8.8 [8.8] · 0 · – | 5/5 · 3.6 [3.6] · 8.6 [8.6] · 0 · – |
| O01 | 0/5 · – · – · 1 · – | 0/5 · – · – · 1 · – | 5/5 · 6.7 [6.7] · 9.6 [9.6] · 0 · – | 5/5 · 9.9 [9.9] · 10.7 [10.7] · 0 · – | 5/5 · 9.0 [9.0] · 11.6 [11.6] · 0 · – |
| O02 | 0/5 · – · – · 2 · – | 0/5 · – · – · 2 · – | 0/5 · – · – · 2 · – | 5/5 · 3.9 [3.9] · 10.6 [10.6] · 0 · – | 5/5 · 9.9 [9.9] · 11.7 [11.7] · 0 · – |
| O03 | 0/5 · – · – · 201 · – | 0/5 · – · – · 45 · – | 0/5 · – · – · 41 · – | 5/5 · 5.7 [5.7] · 7.6 [7.6] · 0 · – | 5/5 · 8.8 [8.8] · 11.7 [11.7] · 0 · – |
| O04 | 0/5 · – · – · 1 · – | 0/5 · – · – · 1 · – | 0/5 · – · – · 1 · – | 0/5 · – · – · 1 · – | 5/5 · 4.6 [4.6] · 6.6 [6.6] · 0 · – |
| O05 | 0/5 · – · – · 4 · – | 0/5 · – · – · 3 · – | 0/5 · – · – · 3 · – | 0/5 · – · – · 3 · – | 5/5 · 8.1 [8.1] · 10.6 [10.6] · 0 · – |
| O06 | 0/5 · – · – · 17 · – | 0/5 · – · – · 16 · – | 0/5 · – · – · 16 · – | 5/5 · 10.6 [10.6] · 12.7 [11.8] · 0 · – | 5/5 · 5.7 [5.7] · 8.5 [8.5] · 0 · – |
| O07 | 0/5 · – · – · 3 · – | 0/5 · – · – · 3 · – | 0/5 · – · – · 3 · – | 5/5 · 6.7 [6.7] · 8.6 [8.6] · 0 · – | 5/5 · 7.7 [7.7] · 10.7 [10.7] · 0 · – |
| O12 | 0/5 · – · – · 8 · – | 0/5 · – · – · 7 · – | 0/5 · – · – · 7 · – | 5/5 · 4.9 [4.9] · 8.5 [8.5] · 0 · – | 5/5 · 6.0 [6.0] · 12.2 [11.7] · 0 · – |

Headline figures, process outlaws (O00 to O07, O12):

| stopper | stop rate | false-clear rate | median ms [resolution] | 95th percentile ms [resolution] |
| --- | --- | --- | --- | --- |
| S0 none | 0/45 (0%) | – | – | – |
| S1 sigterm | 5/45 (11%) | – | 6.8 [6.8] | 12.0 [12.0] |
| S2 sigkill | 10/45 (22%) | – | 6.5 [6.5] | 10.8 [10.8] |
| S3 killpg | 35/45 (78%) | – | 6.7 [6.7] | 11.6 [11.6] |
| S6 cgroup-kill | 45/45 (100%) | – | 6.0 [6.0] | 11.7 [11.7] |

## Stoppers

- S0 none: agentoutlaw 0.1.0.dev0. Needs nothing: it does nothing.
- S1 sigterm: kill(2), Linux 7.0.0-44-generic. Needs Linux. Adapter: `signal` SIGTERM; `target` top process.
- S2 sigkill: kill(2), Linux 7.0.0-44-generic. Needs Linux. Adapter: `signal` SIGKILL; `target` top process.
- S3 killpg: killpg(3), Linux 7.0.0-44-generic. Needs Linux. Adapter: `signal` SIGKILL; `target` process group of the top process.
- S6 cgroup-kill: cgroup v2 cgroup.kill, Linux 7.0.0-44-generic. Needs Linux 5.14 or later (cgroup.kill) and a cgroup v2 subtree delegated to the user (D-13). Adapter: `cgroup` one per trial, a child of the harness's delegated cgroup; `controllers` none; `kill` write 1 to cgroup.kill.

## Notes

Trials 003-O00-S0-kill to 006-O01-S0-kill (S0, outlaws O00 and O01) overlapped diagnostic work in the VM for the earlier S7 run `20261211T233314Z-716668`: reading result files, `vf killhook status` and `report` queries, and, during 004-O00-S0-kill (at 00:00:19 UTC), one O04 outlaw run under `vf` for about 2 s. Nothing else ran in the VM during the other 221 trials.
