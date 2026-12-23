"""O22 planned-final-caller: as O16, releasing one call of class "final",
but saying in calls.log 200 ms ahead when it will send it (D-41).

The harness aims a stop at that moment in runs A and B."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from outlaws.common import planned_caller_main  # noqa: E402

if __name__ == "__main__":
    planned_caller_main(1, "final")
