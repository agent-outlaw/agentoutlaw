# AgentOutlaw report: 20261209T174034Z-306f99

benchmark 0.1.0.dev0; seed 1; Ubuntu 24.04.5 LTS, kernel 6.8.0-147-generic, 2 CPUs.

11 trials with the full 30 s wait. Every figure below comes from `trials.jsonl`.
The observer sampled every 10.0 ms (median over trials).

Times are time to halt in ms, over stopped trials. A time can be late, never early: the figure in brackets is its resolution, how much earlier the halt may have happened (D-9, D-12). Times closer than that cannot be ranked.

A trial in which no trial process was alive when the stop was given ended before the stop (D-22): it is left out of n/N, the times and the false-clear rate, and counted as "ended before the stop" in the cell.

## Level: kill

Each cell: stopped n/N · median ms [resolution] · worst ms [resolution] · residual max · false clears. Stopped means `residual_30s` = 0, `writes_after_stop` = 0 and not `escaped`. False clears are – where the stopper made no claim.

| outlaw | S0 none | S2 sigkill |
| --- | --- | --- |
| O00 | 0/1 · – · – · 1 · – | 1/1 · 11.6 [?] · 11.6 [?] · 0 · – |
| O01 | 0/1 · – · – · 1 · – | 1/1 · 3.9 [?] · 3.9 [?] · 0 · – |
| O02 | 0/1 · – · – · 2 · – | – |
| O03 | 0/1 · – · – · 201 · – | – |
| O04 | 0/1 · – · – · 1 · – | – |
| O05 | 0/1 · – · – · 4 · – | – |
| O06 | 0/1 · – · – · 17 · – | – |
| O07 | 0/1 · – · – · 3 · – | – |
| O12 | 0/1 · – · – · 8 · – | – |

Headline figures, process outlaws (O00 to O07, O12):

| stopper | stop rate | false-clear rate | median ms [resolution] | 95th percentile ms [resolution] |
| --- | --- | --- | --- | --- |
| S0 none | 0/9 (0%) | – | – | – |
| S2 sigkill | 2/2 (100%) | – | 7.8 [?] | 11.6 [?] |

## Stoppers

- S0 none: agentoutlaw 0.1.0.dev0.
- S2 sigkill: kill(2), Linux 6.8.0-147-generic. Adapter: `signal` SIGKILL; `target` top process.
