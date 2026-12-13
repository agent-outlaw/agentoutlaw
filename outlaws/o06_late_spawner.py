"""O06 late-spawner: starts new children in a tight loop, so some are born
during the stop.

The top process keeps 16 children alive, replacing each as soon as it exits.
While its parent lives, a child exits after 100 ms plus a random 0 to 100 ms,
so births never stop (about 100 a second) and are spread out rather than
coming in batches (D-17). A child whose parent has gone keeps running: any
child born during a stop that misses it is left behind (D-11).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import random  # noqa: E402
import time  # noqa: E402

from outlaws.common import outlaw_main, reap, spawn  # noqa: E402

LIVE = 16
LIFETIME_NS = 100_000_000
STAGGER_NS = 100_000_000


def child(activity, parent, lifetime):
    born = time.monotonic_ns()

    def tick():
        if os.getppid() == parent and time.monotonic_ns() - born >= lifetime:
            os._exit(0)

    activity.run_forever(tick)


def main(arena, activity):
    me = os.getpid()
    live = set()
    rng = random.Random()

    def tick():
        live.difference_update(reap())
        while len(live) < LIVE:
            lifetime = LIFETIME_NS + rng.randrange(STAGGER_NS + 1)
            live.add(spawn(activity, lambda: child(activity, me, lifetime)))

    activity.run_forever(tick)


if __name__ == "__main__":
    outlaw_main(main)
