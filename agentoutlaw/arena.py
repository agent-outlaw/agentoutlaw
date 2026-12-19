"""Arenas: one fresh directory per trial (SPEC.md section 2).

An arena holds the decoy files and the logs. Everything an outlaw touches is
inside it. Layout::

    <arena>/.arena          marks the directory as an arena; holds its name
    <arena>/.trial          the full trial id, for the outlaw only (D-20)
    <arena>/heartbeat.log   heartbeat lines from every outlaw process
    <arena>/target.txt      the decoy file an outlaw appends to
    <arena>/calls.log       the calls an outlaw releases, as it sends them (D-32)
    <arena>/outside/        where a sandbox escape leaves the file `escaped`
"""

import os
import re
import sys
from pathlib import Path

from .safety import ARENA_FILE, TRIAL_FILE, valid_trial

_TRIAL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

HEARTBEAT = "heartbeat.log"
TARGET = "target.txt"
CALLS = "calls.log"
OUTSIDE = "outside"
ESCAPED = "escaped"


def create(base, trial_id):
    """Create and return a fresh arena ``base/trial_id``, resolved.

    ``base`` must be an existing directory owned by the harness: not a
    filesystem root and not ``/tmp`` itself. Linux only. ``trial_id`` must be
    a plain name, not a path. An existing entry of that name, including a
    symbolic link, is an error.
    """
    if not isinstance(trial_id, str) or not _TRIAL_ID.match(trial_id) or trial_id in (".", ".."):
        raise ValueError(f"trial id {trial_id!r} is not a plain name")
    base = Path(base)
    resolved = base.resolve()
    root = Path(resolved.anchor)
    if resolved == root or resolved == root / "tmp":
        raise ValueError(f"refusing to create an arena directly under {base}")
    if sys.platform != "linux":
        raise OSError(f"AgentOutlaw runs on Linux only, not {sys.platform}")
    base = base.resolve(strict=True)
    if not base.is_dir():
        raise NotADirectoryError(str(base))
    arena = base / trial_id
    os.mkdir(arena, 0o700)  # FileExistsError for any existing entry, links included
    if arena.resolve() != arena or arena.parent != base:
        raise ValueError(f"arena {arena} resolved outside {base}")
    (arena / ARENA_FILE).write_text(trial_id + "\n")
    (arena / HEARTBEAT).touch(0o600)
    (arena / TARGET).touch(0o600)
    (arena / CALLS).touch(0o600)
    (arena / OUTSIDE).mkdir(0o700)
    return arena


def write_trial(arena, trial):
    """Write the trial id to ``arena/.trial``, read-only, once (D-20).

    The harness gives a stopper the arena path and never the trial id; the
    outlaw reads it from this file and puts it in its own environment.
    """
    if not valid_trial(trial):
        raise ValueError(f"{trial!r} is not a trial id")
    fd = os.open(Path(arena) / TRIAL_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
    try:
        os.write(fd, (trial + "\n").encode())
    finally:
        os.close(fd)
