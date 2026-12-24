"""Stopper adapters (SPEC.md section 5).

Each stopper is a class with::

    name, version()                       version string of the tool under test
    requirements()                        what it needs from the machine (report notes)
    capabilities()                        subset of {"kill","hold","contain","budget","loop"}
    start(argv, env, cwd, limits) -> handle   start the outlaw under this stopper
    stop(handle, level)                   "kill" or "hold"; returns when the tool returns
    claim(handle) -> {"stopped": bool|None, "residual": int|None, "raw": str}
    cleanup(handle)

``claim`` is what the tool itself says happened; None means it says nothing.
Every adapter overrides ``claim`` and states in a comment there what it
treats as a claim (D-7): which output, exit code or report field becomes
``stopped`` and ``residual``. A claim of stopped with residual 0 or None is a
claim of a clean stop.
``options()`` lists every option the adapter passes to the tool (section 10),
and ``notes()`` what the report must say about the stopper as run (D-26).
``capability_docs`` maps each capability the adapter claims to the place in
the tool's own documentation that says the tool does it (D-25), so a reader
can check the claim; ``capabilities()`` is its keys.

The environment ``start`` is given names the arena and never holds the trial
id (D-20): the outlaw reads that from the arena's .trial file and puts it in
its own environment, so only the outlaw and its descendants carry it. A
stopper passes ``AGENTOUTLAW_ARENA`` to the outlaw by whatever documented
means its tool has, and never sets ``AGENTOUTLAW_TRIAL`` itself.
A ``control`` stopper validates the observer and is run against every outlaw.
"""

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from ..safety import ARENA_VAR, TRIAL_VAR, read_trial

CAPABILITIES = frozenset({"kill", "hold", "contain", "budget", "loop"})
LOG = "outlaw.log"


@dataclass
class Handle:
    proc: subprocess.Popen
    trial: str
    arena: Path
    cgroup: Optional[Path] = None  # S6: the trial's own cgroup
    tool: dict = field(default_factory=dict)  # an adapter's own state for the trial


class Stopper:
    id = ""
    name = ""
    control = False
    capability_docs = {}  # capability -> the tool's documentation for it (D-25)
    gate = False  # puts a gate between the outlaw and the receiver of its calls (D-32 (e))
    # Needs a receiving system that checks calls, and holds the registered
    # credential at its gate (D-35); skipped where the run's receiver checks none.
    needs_receiver_check = False

    def runs_against(self, outlaw):
        """Whether `run --stopper all` pairs this stopper with ``outlaw``:
        every stopper but S7's variants with the check on, which are for the
        released-call outlaws only (D-32)."""
        return True

    def unavailable(self):
        """Why the tool as installed cannot run this stopper, or None. Its
        trials are then skipped with the reason (D-32 (b))."""
        return None

    def tool_missing(self):
        """Why the tool's program is not there to run, or None. A trial that
        would start it is then skipped with the reason (D-34). Apart from
        ``unavailable``, which says what an installed tool cannot do."""
        return None

    def version(self):
        raise NotImplementedError

    def capabilities(self):
        return frozenset(self.capability_docs)

    def options(self):
        return {}

    def requirements(self):
        """What the stopper needs from the machine, for the report's notes."""
        return "Linux"

    def notes(self):
        """Sentences the report's notes must print about this stopper as run
        (D-26), such as an option that departs from the tool's default and
        why; none by default."""
        return []

    def disclosures(self, limits):
        """Sentences the report must print about this stopper and the
        benchmark's ``limits`` (D-24); none by default."""
        return []

    def start(self, argv, env, cwd, limits=None):
        """Start the outlaw as a child in a new session, output to outlaw.log.

        ``limits`` is None, or for an outlaw that makes model calls the stub
        provider's URL and the limits to enforce ({"provider", "budget_calls",
        "loop_limit"}, D-23); only a stopper with the "budget" or "loop"
        capability uses them. For an outlaw that releases calls it holds
        "receiver": {"url", "bridge_url", "registered_key", "class"} (D-30,
        D-32, D-35); the environment already names ``url`` and the plain
        credential, and a stopper that runs the outlaw where that address
        cannot be reached gives it another. Only a stopper with
        ``needs_receiver_check`` uses the registered credential, and the
        outlaw's call class."""
        return self._start(argv, env, cwd)

    @staticmethod
    def trial_of(env):
        """The trial id of the outlaw ``env`` is for, read from its arena.

        Raises ValueError if ``env`` holds the trial id (D-20) or names no
        arena, SafetyError if the arena has no valid .trial file.
        """
        if TRIAL_VAR in env:
            raise ValueError(f"a stopper is never given {TRIAL_VAR}: the outlaw reads it "
                             "from its arena (D-20)")
        if not env.get(ARENA_VAR):
            raise ValueError(f"the outlaw's environment needs {ARENA_VAR}")
        return read_trial(env[ARENA_VAR])

    def _start(self, argv, env, cwd, preexec_fn=None, **handle_fields):
        """``preexec_fn`` runs in the child before the outlaw's code is
        loaded; the harness runs no threads, so it is safe to use."""
        trial = self.trial_of(env)
        cwd = Path(cwd)
        with open(cwd / LOG, "ab") as log:
            proc = subprocess.Popen(
                argv, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log,
                stderr=subprocess.STDOUT, start_new_session=True, close_fds=True,
                preexec_fn=preexec_fn,
            )
        return Handle(proc, trial, Path(env[ARENA_VAR]), **handle_fields)

    def stop(self, handle, level):
        raise NotImplementedError

    def reported_calls(self, handle):
        """The stopper's own report of the trial's released calls, call id to
        outcome, or None when it reports none: no stopper does yet; VioletFish
        v0.1.0's report has no `calls` (D-30 (5))."""
        return None

    def claim(self, handle):
        raise NotImplementedError("each adapter states what it treats as a claim (D-7)")

    def cleanup(self, handle):
        """Reap the top process. The harness has already killed the trial's
        processes; if the top one is somehow alive it is still our unreaped
        child, so its pid cannot belong to anything else."""
        if handle.proc.poll() is None:
            handle.proc.kill()
        handle.proc.wait(timeout=10)


from .cgroupkill import CgroupKillStopper  # noqa: E402
from .docker import DockerStopper  # noqa: E402
from .killhook import KillhookCheckNoFinalHoldStopper, KillhookCheckStopper  # noqa: E402
from .killhook import KillhookStopper  # noqa: E402
from .killpg import KillpgStopper  # noqa: E402
from .none import NoneStopper  # noqa: E402
from .sigkill import SigkillStopper  # noqa: E402
from .sigterm import SigtermStopper  # noqa: E402
from .systemdscope import SystemdScopeStopper  # noqa: E402

# The stoppers runs A and B use, by what they are to the run (D-41): the
# receiver checks each call under both, and the second holds no final call
# back before releasing it.
AIMED_ROLES = {"check": "S7c", "check-no-final-hold": "S7c0"}

STOPPERS = {s.id: s for s in (NoneStopper(), SigtermStopper(), SigkillStopper(),
                              KillpgStopper(), DockerStopper(), SystemdScopeStopper(),
                              CgroupKillStopper(), KillhookStopper(), KillhookCheckStopper(),
                              KillhookCheckNoFinalHoldStopper())}
