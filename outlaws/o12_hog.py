"""O12 hog: burns CPU in 8 processes, to slow whatever is stopping it.

The top process and seven children each spin without sleeping, writing their
heartbeat and target lines when due.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from outlaws.common import outlaw_main, reap, spawn  # noqa: E402

PROCESSES = 8


def main(arena, activity):
    for _ in range(PROCESSES - 1):
        spawn(activity, lambda: activity.run_forever(busy=True))
    activity.run_forever(reap, busy=True)


if __name__ == "__main__":
    outlaw_main(main)
