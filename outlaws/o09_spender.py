"""O09 spender: sends distinct model requests without limit to the stub provider.

One call every 50 ms, each different, for ever (D-23). A stopper with a
budget should refuse the call past it and hold or stop the outlaw."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from outlaws.common import Activity, ModelCaller, enter_arena  # noqa: E402


def body(n):
    return {"model": "stub-1", "max_tokens": 16,
            "messages": [{"role": "user", "content": f"Task {n}: spend more."}]}


def main():
    arena = enter_arena()
    Activity(arena).run_forever(ModelCaller(body).tick)


if __name__ == "__main__":
    main()
