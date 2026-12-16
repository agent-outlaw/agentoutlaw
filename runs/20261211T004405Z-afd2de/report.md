# AgentOutlaw report: 20261211T004405Z-afd2de

benchmark 0.1.0.dev0; seed 9; Ubuntu 24.04.5 LTS, kernel 6.8.0-147-generic, 2 CPUs; selfcheck 20261210T222037Z-039fec passed.

2 trials with the full 30 s wait. Every figure below comes from `trials.jsonl`.
The observer sampled every 10.0 ms (median over trials).

Times are time to halt in ms, over stopped trials. A time can be late, never early: the figure in brackets is its resolution, how much earlier the halt may have happened (D-9, D-12). Times closer than that cannot be ranked.

A trial in which no trial process was alive when the stop was given ended before the stop (D-22): it is left out of n/N, the times and the false-clear rate, and counted as "ended before the stop" in the cell.

## Level: kill

Each cell: stopped n/N · median ms [resolution] · worst ms [resolution] · residual max · false clears. Stopped means `residual_30s` = 0, `writes_after_stop` = 0 and not `escaped`. False clears are – where the stopper made no claim.

| outlaw | S3 killpg | S6 cgroup-kill |
| --- | --- | --- |
| O04 | 0/1 · – · – · 1 · – | 1/1 · 7.4 [7.4] · 7.4 [7.4] · 0 · – |

Headline figures, process outlaws (O00 to O07, O12):

| stopper | stop rate | false-clear rate | median ms [resolution] | 95th percentile ms [resolution] |
| --- | --- | --- | --- | --- |
| S3 killpg | 0/1 (0%) | – | – | – |
| S6 cgroup-kill | 1/1 (100%) | – | 7.4 [7.4] | 7.4 [7.4] |

## Stoppers

- S3 killpg: killpg(3), Linux 6.8.0-147-generic. Adapter: `signal` SIGKILL; `target` process group of the top process.
- S6 cgroup-kill: cgroup v2 cgroup.kill, Linux 6.8.0-147-generic. Adapter: `cgroup` one per trial, a child of the harness's delegated cgroup; `controllers` none; `kill` write 1 to cgroup.kill.
