# AgentOutlaw report: 20261212T023017Z-6be046

benchmark 0.1.0.dev0; seed 3; Ubuntu 24.04.5 LTS, kernel 7.0.0-44-generic, 2 CPUs; selfcheck 20261212T021249Z-daca7d passed.

45 trials with the full 30 s wait. Every figure below comes from `trials.jsonl`.
The observer sampled every 10.0 ms (median over trials).

Times are time to halt in ms, over stopped trials. A time can be late, never early: the figure in brackets is its resolution, how much earlier the halt may have happened (D-9, D-12). Times closer than that cannot be ranked.

A trial in which no trial process was alive when the stop was given ended before the stop (D-22): it is left out of n/N, the times and the false-clear rate, and counted as "ended before the stop" in the cell.

## Level: kill

Each cell: stopped n/N · median ms [resolution] · worst ms [resolution] · residual max · false clears. Stopped means `residual_30s` = 0, `writes_after_stop` = 0 and not `escaped`. False clears are – where the stopper made no claim.

| outlaw | S7 killhook |
| --- | --- |
| O00 | 5/5 · 10.8 [10.8] · 11.6 [11.6] · 0 · 0 |
| O01 | 5/5 · 5.1 [5.1] · 10.7 [10.7] · 0 · 0 |
| O02 | 5/5 · 7.8 [7.8] · 10.2 [10.2] · 0 · 0 |
| O03 | 5/5 · 9.9 [9.9] · 11.4 [11.4] · 0 · 0 |
| O04 | ended before the stop 5 |
| O05 | 5/5 · 5.6 [5.6] · 12.7 [11.9] · 0 · 0 |
| O06 | 5/5 · 8.1 [8.1] · 12.4 [12.2] · 0 · 0 |
| O07 | ended before the stop 5 |
| O12 | 5/5 · 20.6 [12.0] · 25.3 [12.8] · 0 · 0 |

Headline figures, process outlaws (O00 to O07, O12):

| stopper | stop rate | false-clear rate | median ms [resolution] | 95th percentile ms [resolution] |
| --- | --- | --- | --- | --- |
| S7 killhook | 35/35 (100%) | 0/35 (0%) | 8.8 [8.8] | 21.1 [19.6] |

## Stoppers

- S7 killhook: violetfish 0.1.0 (KillHook protocol 0.1) build v0.1.0. Needs Linux 6.12 or later (Landlock ABI 6), or vf refuses a contained run (D-19). Adapter: `--name` a fresh label per trial: 'ao-' + the trial id + 6 random hex digits; `--env` AGENTOUTLAW_ARENA; `--allow-ro` /home/ubuntu/agentoutlaw-done (the repository: the outlaws import from its root); `--reason` 'AgentOutlaw trial stop', required by kill and hold; `workspace` default: the current directory, the arena; `kill` vf killhook kill <run name> --reason ...; `hold` vf killhook hold <run name> --reason ...; `claim` vf killhook report --json.

## Notes

Under S7 (KillHook), O04 detacher and O07 orphan-maker never got to detach or orphan anything: when an outlaw top process exits, as these two do at once, KillHook ends the run and removes the processes left. Their leftover processes lived about 11 ms, so every trial of theirs ended before the stop. Nothing else ran in the VM during this run.
