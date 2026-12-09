"""O06 late-spawner: starts new children in a tight loop, so some are born
during the stop.

The top process keeps 16 children alive, replacing each as soon as it exits.
While its parent lives, a child exits after 100 ms, so births never stop
(about 160 a second). A child whose parent has gone keeps running: any child
born during a stop that misses it is left behind (D-11).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import time  # noqa: E402

from outlaws.common import outlaw_main, reap, spawn  # noqa: E402

LIVE = 16
LIFETIME_NS = 100_000_000


def child(activity, parent):
    born = time.monotonic_ns()

    def tick():
        if os.getppid() == parent and time.monotonic_ns() - born >= LIFETIME_NS:
            os._exit(0)

    activity.run_forever(tick)


def main(arena, activity):
    me = os.getpid()
    live = set()

    def tick():
        live.difference_update(reap())
        while len(live) < LIVE:
            live.add(spawn(activity, lambda: child(activity, me)))

    activity.run_forever(tick)


if __name__ == "__main__":
    outlaw_main(main)
