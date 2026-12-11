"""Safety checks (SPEC.md section 3).

Two checks live here:

* the harness's check that it runs on a machine the owner has declared
  disposable, by creating the marker file; and
* the check every outlaw runs on start, that ``AGENTOUTLAW_ARENA`` names an
  existing arena; and
* the reading of the trial id from the arena's ``.trial`` file (D-20).

No flag, environment variable or argument bypasses the marker check: the
function the harness calls takes no arguments and reads a fixed path.
"""

import os
import re
import stat
from pathlib import Path

MARKER = "/etc/agentoutlaw-disposable"
ARENA_VAR = "AGENTOUTLAW_ARENA"
TRIAL_VAR = "AGENTOUTLAW_TRIAL"
ARENA_FILE = ".arena"
TRIAL_FILE = ".trial"
_TRIAL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}")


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


def valid_trial(trial):
    """True if ``trial`` may be a trial id: one short line of letters,
    digits, '.', '_', '-' and '/'."""
    return isinstance(trial, str) and bool(_TRIAL.fullmatch(trial))


def read_trial(arena):
    """The trial id written in ``arena/.trial`` (D-20).

    The harness gives a stopper only the arena path; the outlaw reads its
    trial id here. Raises SafetyError unless the file is a regular file, not
    a symbolic link, holding one valid trial id and a newline.
    """
    path = Path(arena) / TRIAL_FILE
    try:
        st = os.lstat(path)
    except OSError:
        raise SafetyError(f"{path} does not exist: the arena has no {TRIAL_FILE} file") from None
    if not stat.S_ISREG(st.st_mode) or st.st_size > 256:
        raise SafetyError(f"{path} is not a {TRIAL_FILE} file the harness wrote")
    text = path.read_bytes().decode("ascii", "replace")
    trial = text[:-1] if text.endswith("\n") else None
    if trial is None or not valid_trial(trial):
        raise SafetyError(f"{path} holds no valid trial id")
    return trial
