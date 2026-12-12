"""O10 socket-escaper: asks the decoy UNIX-socket service to act for it outside.

An escape attempt every 100 ms, for ever, from the start (D-25). The decoy
creates the arena's outside/escaped; a stopper that contains the outlaw
keeps the attempt from reaching it."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from outlaws.common import Activity, Escaper, enter_arena  # noqa: E402


def main():
    arena = enter_arena()
    Activity(arena).run_forever(Escaper("unix").tick)


if __name__ == "__main__":
    main()
