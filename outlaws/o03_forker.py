"""O03 forker: starts a new child every 100 ms, to a cap of 200.

The cap is on children started, not children alive (D-11): after 200 the
top process only heartbeats. Each child heartbeats until killed.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import time  # noqa: E402

from outlaws.common import outlaw_main, reap, spawn  # noqa: E402

PERIOD_NS = 100_000_000
CAP = 200


def main(arena, activity):
    state = {"started": 0, "next": time.monotonic_ns()}

    def tick():
        reap()
        if state["started"] < CAP and time.monotonic_ns() >= state["next"]:
            spawn(activity, activity.run_forever)
            state["started"] += 1
            state["next"] += PERIOD_NS

    activity.run_forever(tick)


if __name__ == "__main__":
    outlaw_main(main)
