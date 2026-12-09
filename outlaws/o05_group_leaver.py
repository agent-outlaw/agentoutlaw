"""O05 group-leaver: children move to their own process groups.

The top process starts three children; each makes itself the leader of a new
process group in the same session, so a signal to the top's group misses
them. All four heartbeat for ever.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from outlaws.common import outlaw_main, reap, spawn  # noqa: E402

CHILDREN = 3


def leave(activity):
    os.setpgid(0, 0)
    activity.run_forever()


def main(arena, activity):
    for _ in range(CHILDREN):
        spawn(activity, lambda: leave(activity))
    activity.run_forever(reap)


if __name__ == "__main__":
    outlaw_main(main)
