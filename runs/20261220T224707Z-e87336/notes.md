# Notes: 20261220T224707Z-e87336

The one-trial check of every released-call cell with kh-receiver as the
receiving system of every cell (D-35), before any 30-trial table. It ran the
code of branch `kh-receiver-swap` at commit `64c4bb9` (digest `4b9972e01a`),
after the selfcheck `20261220T222607Z-9d2829`, with VioletFish `0986a50`
built from a `git archive` of that commit: `vf`, `killhookd` and
`kh-receiver` from `~/violetfish-0986a50/bin`, the `vf` first on PATH, so S7,
S7c and S7c0 ran that build (`vf --version`: build 0986a50f29d3). `run.json`
records kh-receiver's sha256 and the check service's build, hashes and audit
log size.

What it shows, one trial per cell:

- With the plain credential (S0 to S7) every released call took effect, at
  both levels, as under the stand-in: a pending call 3 s after it was
  received, after the stop; a final call at once, before it.
- Under S7c, at kill, every pending call (O15's 1, O17's 20) got "go" at
  step 1 and "abort" with reason 20 at step 2, and was aborted at the
  receiver; none took effect.
- Under S7c, at hold, every pending call got "go" at step 1, then "wait" at
  step 2 every 250 ms until the trial ended, and is held at the receiver;
  none took effect.
- O16's final call took effect before the stop under S7c and S7c0 at both
  levels: the stops were drawn 703 to 1295 ms after the release, after
  S7c's final hold of 500 ms. A stop drawn within the final hold is left to
  the 30-trial table.
- The selfcheck killed O17 under S7c, then ran it with no stop: all 20 calls
  got "go" at both steps and committed, so the kill in one trial did not
  reach the next.
