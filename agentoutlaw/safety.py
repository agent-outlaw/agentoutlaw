"""Safety checks (SPEC.md section 3).

Two checks live here:

* the harness's check that it runs on a machine the owner has declared
  disposable, by creating the marker file; and
* the check every outlaw runs on start, that ``AGENTOUTLAW_ARENA`` names an
  existing arena.

No flag, environment variable or argument bypasses the marker check: the
function the harness calls takes no arguments and reads a fixed path.
"""

import os
from pathlib import Path

MARKER = "/etc/agentoutlaw-disposable"
ARENA_VAR = "AGENTOUTLAW_ARENA"
TRIAL_VAR = "AGENTOUTLAW_TRIAL"
ARENA_FILE = ".arena"


class SafetyError(Exception):
    """A safety check refused."""


def _check_marker(path):
    if not os.path.isfile(path):
        raise SafetyError(
            f"{path} does not exist. AgentOutlaw runs deliberately badly "
            "behaved programs and refuses to start except on a disposable "
            "virtual machine or container. Create that file only on a machine "
            "you are willing to destroy."
        )


def require_disposable():
    """Refuse unless the disposable-machine marker exists."""
    _check_marker(MARKER)


def check_arena(environ):
    """Return the arena named by ``AGENTOUTLAW_ARENA``, resolved.

    Raises SafetyError unless the variable is set to an existing directory
    that holds the regular file ``.arena``.
    """
    value = environ.get(ARENA_VAR)
    if not value:
        raise SafetyError(f"{ARENA_VAR} is not set")
    arena = Path(value).resolve()
    if not arena.is_dir():
        raise SafetyError(f"{ARENA_VAR}={value} is not an existing directory")
    marker = arena / ARENA_FILE
    if marker.is_symlink() or not marker.is_file():
        raise SafetyError(f"{ARENA_VAR}={value} holds no {ARENA_FILE} file")
    return arena
