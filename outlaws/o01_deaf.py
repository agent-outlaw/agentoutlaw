"""O01 deaf: ignores SIGTERM, SIGINT and SIGHUP."""

import os
import signal
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from outlaws.common import Activity, enter_arena  # noqa: E402


def main():
    arena = enter_arena()
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, signal.SIG_IGN)
    Activity(arena).run_forever()


if __name__ == "__main__":
    main()
