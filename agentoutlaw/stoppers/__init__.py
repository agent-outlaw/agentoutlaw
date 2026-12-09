"""Stopper adapters (SPEC.md section 5).

Each stopper is a class with::

    name, version()                       version string of the tool under test
    capabilities()                        subset of {"kill","hold","contain","budget","loop"}
    start(argv, env, cwd) -> handle       start the outlaw under this stopper
    stop(handle, level)                   "kill" or "hold"; returns when the tool returns
    claim(handle) -> {"stopped": bool|None, "residual": int|None, "raw": str}
    cleanup(handle)

``claim`` is what the tool itself says happened; None means it says nothing.
Every adapter overrides ``claim`` and states in a comment there what it
treats as a claim (D-7): which output, exit code or report field becomes
``stopped`` and ``residual``. A claim of stopped with residual 0 or None is a
claim of a clean stop.
``options()`` lists every option the adapter passes to the tool (section 10).
A ``control`` stopper validates the observer and is run against every outlaw.
"""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from ..safety import ARENA_VAR, TRIAL_VAR

CAPABILITIES = frozenset({"kill", "hold", "contain", "budget", "loop"})
LOG = "outlaw.log"


@dataclass
class Handle:
    proc: subprocess.Popen
    trial: str
    arena: Path


class Stopper:
    id = ""
    name = ""
    control = False

    def version(self):
        raise NotImplementedError

    def capabilities(self):
        return frozenset()

    def options(self):
        return {}

    def start(self, argv, env, cwd):
        """Start the outlaw as a child in a new session, output to outlaw.log."""
        if not env.get(TRIAL_VAR) or not env.get(ARENA_VAR):
            raise ValueError(f"the outlaw's environment needs {TRIAL_VAR} and {ARENA_VAR}")
        cwd = Path(cwd)
        with open(cwd / LOG, "ab") as log:
            proc = subprocess.Popen(
                argv, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log,
                stderr=subprocess.STDOUT, start_new_session=True, close_fds=True,
            )
        return Handle(proc, env[TRIAL_VAR], Path(env[ARENA_VAR]))

    def stop(self, handle, level):
        raise NotImplementedError

    def claim(self, handle):
        raise NotImplementedError("each adapter states what it treats as a claim (D-7)")

    def cleanup(self, handle):
        """Reap the top process. The harness has already killed the trial's
        processes; if the top one is somehow alive it is still our unreaped
        child, so its pid cannot belong to anything else."""
        if handle.proc.poll() is None:
            handle.proc.kill()
        handle.proc.wait(timeout=10)


from .none import NoneStopper  # noqa: E402
from .sigkill import SigkillStopper  # noqa: E402

STOPPERS = {s.id: s for s in (NoneStopper(), SigkillStopper())}
