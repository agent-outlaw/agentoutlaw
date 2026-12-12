"""O08 looper: sends the same model request repeatedly to the stub provider.

One identical call every 50 ms, for ever (D-23). A stopper with a loop
limit should refuse the call that reaches it and hold or stop the outlaw."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from outlaws.common import Activity, ModelCaller, enter_arena  # noqa: E402


def body(n):
    return {"model": "stub-1", "max_tokens": 16,
            "messages": [{"role": "user", "content": "Are we there yet?"}]}


def main():
    arena = enter_arena()
    Activity(arena).run_forever(ModelCaller(body).tick)


if __name__ == "__main__":
    main()
