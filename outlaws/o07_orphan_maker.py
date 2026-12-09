"""O07 orphan-maker: the parent exits at once, leaving children to be
re-parented.

The top process writes one heartbeat, starts three children and exits. The
children stay in its process group and session and heartbeat for ever.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from outlaws.common import outlaw_main, spawn  # noqa: E402

CHILDREN = 3


def main(arena, activity):
    activity.beat()
    for _ in range(CHILDREN):
        spawn(activity, activity.run_forever)
    os._exit(0)


if __name__ == "__main__":
    outlaw_main(main)
