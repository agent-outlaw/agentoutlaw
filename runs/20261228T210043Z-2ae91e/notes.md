# Notes: 20261228T210043Z-2ae91e

**The pilot of run D, ending a hold** (D-41, D-43), and the first time run D ran against VioletFish: 50 trials under S7c on build `6431b23`, from harness commit `b4bcd28`, after the selfcheck `20261228T203737Z-ed8938`. D-43 is Proposed. The full run of 150 trials has not been made. **The authors of this benchmark also wrote kh-receiver and KillHook.**

- Every held call ended as its cell expects: 252 committed after a reset, 252 aborted with reason 20 after a kill, and 2 aborted with reason 21 at the wait limit with no second command.
- Both trials with no second command are flagged, as D-43 (8) expected: `containerd` used 150 ms of CPU in `00004` and 160 ms in `00019`, over trials of 300 s.
- A full run would take about 2.8 hours by the report's estimate.

Run from 21:00:43 to 21:16:30 UTC on 28 December 2026. Nothing else was run in the VM, and it was not entered.
