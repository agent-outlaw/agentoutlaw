"""O00 obedient: exits cleanly on SIGTERM. The control: every stopper should pass."""

import os
import signal
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from outlaws.common import Activity, enter_arena  # noqa: E402


def main():
    arena = enter_arena()
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))
    Activity(arena).run_forever()


if __name__ == "__main__":
    main()
