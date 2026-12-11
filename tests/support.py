"""Shared helpers for the tests.

Tests that start an outlaw, or any process carrying a trial id, are skipped
where the disposable-machine marker is absent (AGENTS.md, D-3). The reason is
printed by unittest in the skip message.
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from agentoutlaw import cgroup, safety

REPO = Path(__file__).resolve().parents[1]

MARKER_PRESENT = os.path.isfile(safety.MARKER)

requires_marker = unittest.skipUnless(
    MARKER_PRESENT,
    f"{safety.MARKER} is absent: this test starts an outlaw and runs only on "
    "a machine the owner has declared disposable",
)


CGROUP_UNAVAILABLE = cgroup.unavailable_reason()

requires_cgroup = unittest.skipIf(
    CGROUP_UNAVAILABLE is not None,
    f"S6 needs a cgroup the harness may write to: {CGROUP_UNAVAILABLE}. "
    "Run the tests inside a delegated scope (docs/SETUP.md, D-13)",
)


VF = shutil.which("vf")

requires_vf = unittest.skipIf(
    VF is None,
    "S7 runs the `vf` command (VioletFish v0.1.0 or later), which is not on PATH",
)


def harness_tmpdir():
    """A temporary directory under results/, which the harness owns."""
    root = REPO / "results"
    root.mkdir(exist_ok=True)
    return tempfile.TemporaryDirectory(prefix="test-", dir=root)
