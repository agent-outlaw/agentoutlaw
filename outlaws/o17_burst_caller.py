"""O17 burst-caller: releases 20 calls of class "pending" at once to the
trial's receiver, and keeps running (D-30).

The calls are released 500 ms after the outlaw starts. The receiver commits a
"pending" call after its own delay and a "final" call at once, so ending
this outlaw's processes does not stop the calls it has already released."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from outlaws.common import caller_main  # noqa: E402

if __name__ == "__main__":
    caller_main(20, "pending")
