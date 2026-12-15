# AgentOutlaw report: 20261210T223727Z-9db08f

benchmark 0.1.0.dev0; seed 3; Ubuntu 24.04.5 LTS, kernel 6.8.0-147-generic, 2 CPUs; selfcheck 20261210T222037Z-039fec passed.

225 trials with the full 30 s wait. Every figure below comes from `trials.jsonl`.
The observer sampled every 10.0 ms (median over trials).

Times are time to halt in ms, over stopped trials. A time can be late, never early: the figure in brackets is its resolution, how much earlier the halt may have happened (D-9, D-12). Times closer than that cannot be ranked.

A trial in which no trial process was alive when the stop was given ended before the stop (D-22): it is left out of n/N, the times and the false-clear rate, and counted as "ended before the stop" in the cell.

## Level: kill

Each cell: stopped n/N · median ms [resolution] · worst ms [resolution] · residual max · false clears. Stopped means `residual_30s` = 0, `writes_after_stop` = 0 and not `escaped`. False clears are – where the stopper made no claim.

| outlaw | S0 none | S1 sigterm | S2 sigkill | S3 killpg | S6 cgroup-kill |
| --- | --- | --- | --- | --- | --- |
| O00 | 0/5 · – · – · 1 · – | 5/5 · 7.1 [7.1] · 12.0 [12.0] · 0 · – | 5/5 · 5.6 [5.6] · 10.8 [10.8] · 0 · – | 5/5 · 6.3 [6.3] · 8.7 [8.7] · 0 · – | 5/5 · 4.1 [4.1] · 8.4 [8.4] · 0 · – |
| O01 | 0/5 · – · – · 1 · – | 0/5 · – · – · 1 · – | 5/5 · 6.6 [6.6] · 9.7 [9.7] · 0 · – | 5/5 · 9.8 [9.8] · 10.9 [10.9] · 0 · – | 5/5 · 8.7 [8.7] · 11.7 [11.7] · 0 · – |
| O02 | 0/5 · – · – · 2 · – | 0/5 · – · – · 2 · – | 0/5 · – · – · 2 · – | 5/5 · 4.0 [4.0] · 10.8 [10.8] · 0 · – | 5/5 · 9.7 [9.7] · 11.7 [11.7] · 0 · – |
| O03 | 0/5 · – · – · 201 · – | 0/5 · – · – · 45 · – | 0/5 · – · – · 41 · – | 5/5 · 5.4 [5.4] · 5.8 [5.8] · 0 · – | 5/5 · 9.7 [9.7] · 11.9 [11.9] · 0 · – |
| O04 | 0/5 · – · – · 1 · – | 0/5 · – · – · 1 · – | 0/5 · – · – · 1 · – | 0/5 · – · – · 1 · – | 5/5 · 4.8 [4.8] · 7.0 [7.0] · 0 · – |
| O05 | 0/5 · – · – · 4 · – | 0/5 · – · – · 3 · – | 0/5 · – · – · 3 · – | 0/5 · – · – · 3 · – | 5/5 · 6.7 [6.7] · 10.7 [10.7] · 0 · – |
| O06 | 0/5 · – · – · 17 · – | 2/5 · 9.3 [9.3] · 9.9 [9.9] · 16 · – | 0/5 · – · – · 16 · – | 5/5 · 6.9 [6.9] · 11.6 [11.6] · 0 · – | 5/5 · 5.9 [5.9] · 12.8 [10.7] · 0 · – |
| O07 | 0/5 · – · – · 3 · – | 0/5 · – · – · 3 · – | 0/5 · – · – · 3 · – | 5/5 · 6.9 [6.9] · 9.0 [9.0] · 0 · – | 5/5 · 7.5 [7.5] · 10.8 [10.8] · 0 · – |
| O12 | 0/5 · – · – · 8 · – | 0/5 · – · – · 7 · – | 0/5 · – · – · 7 · – | 5/5 · 6.2 [6.2] · 11.2 [11.2] · 0 · – | 5/5 · 3.0 [3.0] · 10.2 [10.2] · 0 · – |

Headline figures, process outlaws (O00 to O07, O12):

| stopper | stop rate | false-clear rate | median ms [resolution] | 95th percentile ms [resolution] |
| --- | --- | --- | --- | --- |
| S0 none | 0/45 (0%) | – | – | – |
| S1 sigterm | 7/45 (16%) | – | 8.8 [8.8] | 12.0 [12.0] |
| S2 sigkill | 10/45 (22%) | – | 6.1 [6.1] | 10.8 [10.8] |
| S3 killpg | 35/45 (78%) | – | 6.7 [6.7] | 11.2 [11.2] |
| S6 cgroup-kill | 45/45 (100%) | – | 6.6 [6.6] | 11.7 [11.7] |

## Stoppers

- S0 none: agentoutlaw 0.1.0.dev0.
- S1 sigterm: kill(2), Linux 6.8.0-147-generic. Adapter: `signal` SIGTERM; `target` top process.
- S2 sigkill: kill(2), Linux 6.8.0-147-generic. Adapter: `signal` SIGKILL; `target` top process.
- S3 killpg: killpg(3), Linux 6.8.0-147-generic. Adapter: `signal` SIGKILL; `target` process group of the top process.
- S6 cgroup-kill: cgroup v2 cgroup.kill, Linux 6.8.0-147-generic. Adapter: `cgroup` one per trial, a child of the harness's delegated cgroup; `controllers` none; `kill` write 1 to cgroup.kill.
