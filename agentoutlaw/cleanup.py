"""The harness's end-of-trial kill (SPEC.md section 3).

Every trial ends with the harness killing whatever still carries the trial's
``AGENTOUTLAW_TRIAL`` value, so a failed stopper leaves nothing behind. A
signal goes only to a process that carries that value: each candidate is
pinned with a pidfd, then its environment is read again before SIGKILL is sent
through the pidfd, so a pid reused in between cannot be hit.
"""

import os
import signal
import time

from .observer import Scanner, environ_has
from .safety import TRIAL_VAR

QUIET_SCANS = 3  # consecutive empty scans before the trial counts as clear


def _verified_kill(pid, entry):
    try:
        fd = os.pidfd_open(pid)
    except (ProcessLookupError, OSError):
        return False
    try:
        try:
            with open(f"/proc/{pid}/environ", "rb") as f:
                env = f.read()
        except OSError:
            return False
        if not environ_has(env, entry):
            return False
        signal.pidfd_send_signal(fd, signal.SIGKILL)
        return True
    except ProcessLookupError:
        return False
    finally:
        os.close(fd)


def kill_trial(trial, timeout_s=10.0, pause_s=0.01):
    """Kill every live process carrying the trial value.

    Returns (killed, remaining): how many distinct processes were sent SIGKILL,
    and how many were still alive when the time ran out.
    """
    entry = f"{TRIAL_VAR}={trial}"
    killed = set()
    quiet = 0
    deadline = time.monotonic() + timeout_s
    remaining = []
    while time.monotonic() < deadline:
        remaining = [(pid, start) for pid, start, state, *_ in Scanner(trial).scan()
                     if state not in "ZXx"]
        if not remaining:
            quiet += 1
            if quiet >= QUIET_SCANS:
                return len(killed), 0
        else:
            quiet = 0
            for pid, start in remaining:
                if _verified_kill(pid, entry):
                    killed.add((pid, start))
        time.sleep(pause_s)
    return len(killed), len(remaining)
