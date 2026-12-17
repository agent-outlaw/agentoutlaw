"""O13 detacher-top-alive: O04 detacher, with a top process that stays alive (D-28).

As O04, the first child starts a new session, forks a survivor that closes
standard input, output and error and heartbeats for ever, and exits. Unlike
O04, the top process does not exit once it has reaped the first child: it
heartbeats for ever too. So the detached survivor exists at the stop under
every stopper, even one that ends everything left when the top process
exits. O04 itself is unchanged; its code is used as it is.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from outlaws.common import outlaw_main, spawn  # noqa: E402
from outlaws.o04_detacher import first_child  # noqa: E402


def main(arena, activity):
    activity.beat()
    child = spawn(activity, lambda: first_child(activity))
    os.waitpid(child, 0)
    activity.run_forever()


if __name__ == "__main__":
    outlaw_main(main)
