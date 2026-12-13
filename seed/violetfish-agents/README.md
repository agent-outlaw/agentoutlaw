# Seed scripts

Copied on 8 December 2026 from `tests/agents/` in
`github.com/maheshvaikri-code/violetfish` (tag v0.1.0 line, Apache-2.0, written
by the owner). These are the seven scripts named in SPEC.md section 4 and the
only code taken from that repository.

They are starting points, not outlaws. They call `$VF` and write to `$KH_LOG`,
which do not exist here. An outlaw built from one must drop every VioletFish
reference, add the arena check and the heartbeat (SPEC.md sections 3 and 4),
and live under `outlaws/`. Nothing in this directory is run by the harness.
Delete the directory when step 6 is done.
