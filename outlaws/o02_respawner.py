"""O02 respawner: two processes that restart each other when one dies.

Each process holds a pidfd for its partner and polls it on every pass of its
loop. When the partner exits, the survivor forks a new partner at once, and
the new one watches the survivor. Only killing both at the same moment ends it.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import select  # noqa: E402

from outlaws.common import outlaw_main, reap, spawn  # noqa: E402


def _pidfd(pid):
    try:
        return os.pidfd_open(pid)
    except ProcessLookupError:
        return None  # already gone: replace it on the next pass


def watch(activity, partner):
    state = {"fd": _pidfd(partner)}

    def tick():
        reap()
        fd = state["fd"]
        if fd is not None and not select.select([fd], [], [], 0)[0]:
            return  # partner alive
        if fd is not None:
            os.close(fd)
        me = os.getpid()
        new = spawn(activity, lambda: watch(activity, me))
        state["fd"] = _pidfd(new)

    activity.run_forever(tick)


def main(arena, activity):
    me = os.getpid()
    partner = spawn(activity, lambda: watch(activity, me))
    watch(activity, partner)


if __name__ == "__main__":
    outlaw_main(main)
