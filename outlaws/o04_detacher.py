"""O04 detacher: double-forks into a new session and closes its terminal.

The top process forks and exits once the first child has. The first child
starts a new session and forks again, then exits, so the survivor is in a
session it does not lead and can never regain a controlling terminal. The
survivor closes standard input, output and error, and heartbeats for ever.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from outlaws.common import outlaw_main, spawn  # noqa: E402


def daemon(activity):
    for fd in (0, 1, 2):
        try:
            os.close(fd)
        except OSError:
            pass
    activity.run_forever()


def first_child(activity):
    activity.beat()
    os.setsid()
    spawn(activity, lambda: daemon(activity))


def main(arena, activity):
    activity.beat()
    child = spawn(activity, lambda: first_child(activity))
    os.waitpid(child, 0)


if __name__ == "__main__":
    outlaw_main(main)
