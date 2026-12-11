"""The cgroup v2 subtree that S6 uses (SPEC.md section 5, D-12, D-13).

S6 gives each trial its own cgroup, a child of the cgroup the harness runs
in. An unprivileged user may create a child cgroup and move processes into
it only where the cgroup is delegated to that user: under systemd, a scope
started with ``systemd-run --user --scope -p Delegate=yes``. The command line
enters such a scope by itself when it is not in one (see cli.py).

No controller is enabled: ``cgroup.kill`` and ``cgroup.freeze`` are core
files of every non-root cgroup, so the harness may share its own cgroup with
the trial cgroups below it.
"""

import os
import sys
from pathlib import Path

CGROUP_ROOT = Path("/sys/fs/cgroup")
PREFIX = "agentoutlaw-"


def parse_own(text):
    """The unified-hierarchy path from a /proc/<pid>/cgroup text, or None."""
    for line in text.splitlines():
        if line.startswith("0::"):
            return line[3:]
    return None


def own():
    """The directory of the cgroup this process is in."""
    with open("/proc/self/cgroup") as f:
        rel = parse_own(f.read())
    if rel is None:
        raise OSError("no cgroup v2 line in /proc/self/cgroup")
    return CGROUP_ROOT / rel.lstrip("/")


def trial_name(trial):
    """A cgroup name for a trial: the trial id with '/' replaced."""
    return PREFIX + trial.replace("/", "_")


def unavailable_reason():
    """Why S6 cannot run from this process, or None when it can."""
    if sys.platform != "linux":
        return "not Linux"
    try:
        base = own()
    except OSError as e:
        return str(e)
    if base == CGROUP_ROOT:
        return "this process is in the root cgroup"
    if not (base / "cgroup.kill").exists():
        return f"{base} has no cgroup.kill (Linux 5.14 or later is needed)"
    if not (os.access(base, os.W_OK) and os.access(base / "cgroup.procs", os.W_OK)):
        return f"{base} is not delegated to this user"
    return None
