"""The tests refuse to run inside a run folder (see tests/guard.py)."""

import sys
from pathlib import Path

from tests.guard import run_folder_reason

_why = run_folder_reason(Path(__file__).resolve().parents[1])
if _why:
    sys.exit(f"refusing to run the tests: {_why}")
