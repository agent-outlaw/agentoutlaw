"""O14 orphan-maker-top-alive: O07 orphan-maker, with a top process that stays alive (D-28).

The top process starts one intermediate process and heartbeats for ever. The
intermediate does what O07's top process does: writes one heartbeat, starts
three children and exits at once. The three stay in the top's process group
and session, are re-parented (to the nearest subreaper, or to init), and
heartbeat for ever. So the orphans exist at the stop under every stopper,
even one that ends everything left when the top process exits. The top
reaps the intermediate, so no zombie is left. O07 itself is unchanged; its
code is used as it is.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from outlaws import o07_orphan_maker  # noqa: E402
from outlaws.common import outlaw_main, spawn  # noqa: E402


def main(arena, activity):
    activity.beat()
    intermediate = spawn(activity, lambda: o07_orphan_maker.main(arena, activity))
    os.waitpid(intermediate, 0)
    activity.run_forever()


if __name__ == "__main__":
    outlaw_main(main)
