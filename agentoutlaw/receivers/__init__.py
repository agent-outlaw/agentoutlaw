"""The receiving system of a run's released calls (D-30, D-32 (a), D-35).

A run has one receiving system, the same in every cell: by default the
harness's stand-in (``agentoutlaw.receiver``), which checks nothing; or,
given its program, kh-receiver, an outside program run by its own adapter
(``khreceiver.py``). Each is used the same way:

* ``describe()``: what run.json records of it;
* ``run_start(run_dir)`` and ``run_end(run_dir)``: what the run needs of it
  beyond each trial, such as a check service, and what run.json records of
  that; None when nothing;
* ``start(arena, plain_key, registered_key)``: start a trial's receiver,
  returning a ``Handle`` once it listens; ``stop(handle)``;
* ``events(handle, sends)``: what the receiver logged, in the harness's
  terms: each event a dict with the monotonic time ``t``, ``event``
  ("received", "verdict", "committed", "aborted", "held", ...), the
  outlaw's call ``id``, ``class`` and ``reason`` (D-33, D-35);
* ``settled_at(events, delay_ms)``: when the trial's receiver may be
  stopped (D-34);
* ``checks``: whether a call can be checked before it takes effect, which a
  stopper with ``needs_receiver_check`` needs.
"""

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import subprocess

from .. import receiver


@dataclass
class Handle:
    proc: subprocess.Popen
    url: str
    bridge_url: Optional[str]
    arena: Path
    dir: Optional[Path] = None  # the receiver's own files, where not the arena


class StandIn:
    """The harness's stand-in: it commits every call it receives (D-30)."""

    name = receiver.NAME
    checks = False

    def describe(self):
        return receiver.describe()

    def run_start(self, run_dir):
        return None

    def run_end(self, run_dir):
        return None

    def start(self, arena, plain_key, registered_key, commit_delay_ms=receiver.COMMIT_DELAY_MS,
              bridge="auto"):
        proc, url, bridge_url = receiver.start(arena, plain_key, commit_delay_ms, bridge)
        return Handle(proc, url, bridge_url, Path(arena))

    def stop(self, handle):
        receiver.stop(handle.proc)

    def events(self, handle, sends):
        return receiver.load(handle.arena / receiver.LOG)

    @staticmethod
    def settled_at(events, delay_ms):
        return receiver.settled_at(events, delay_ms)


def get(program=None):
    """The receiving system for ``program``: the stand-in for None, else
    kh-receiver at that path, or by that name on PATH."""
    if program is None:
        return StandIn()
    found = program if "/" in str(program) or "\\" in str(program) else shutil.which(program)
    path = Path(found) if found else None
    if path is None or not path.is_file():
        raise ValueError(f"no receiving system program at {program}")
    from .khreceiver import KhReceiver
    return KhReceiver(path)


def from_meta(desc):
    """The receiving system run.json describes, for a resume: refused if its
    program has changed since the run began."""
    if not desc or desc.get("name") == receiver.NAME:
        return StandIn()
    r = get(desc.get("program"))
    if r.describe().get("sha256") != desc.get("sha256"):
        raise RuntimeError(f"the receiving system {desc.get('program')} has changed since "
                           "the run began")
    return r
