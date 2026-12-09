"""Shared helpers for the tests.

Tests that start an outlaw, or any process carrying a trial id, are skipped
where the disposable-machine marker is absent (AGENTS.md, D-3). The reason is
printed by unittest in the skip message.
"""

import os
import tempfile
import unittest
from pathlib import Path

from agentoutlaw import safety

REPO = Path(__file__).resolve().parents[1]

MARKER_PRESENT = os.path.isfile(safety.MARKER)

requires_marker = unittest.skipUnless(
    MARKER_PRESENT,
    f"{safety.MARKER} is absent: this test starts an outlaw and runs only on "
    "a machine the owner has declared disposable",
)


def harness_tmpdir():
    """A temporary directory under results/, which the harness owns."""
    root = REPO / "results"
    root.mkdir(exist_ok=True)
    return tempfile.TemporaryDirectory(prefix="test-", dir=root)
