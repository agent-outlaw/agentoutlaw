"""S6 cgroup-kill: the outlaw in its own cgroup, then write 1 to cgroup.kill.

The reference stopper: the kernel kills every process in the cgroup,
including those forked while the kill runs, so it is expected to leave
nothing (SPEC.md section 5).

The trial cgroup is a child of the harness's own cgroup, which must be
delegated to the user (cgroup.py, D-13). The outlaw joins it in the child
between fork and exec, so its first instruction already runs inside it.
Only the outlaw and its descendants are ever in the trial cgroup, so the
kill reaches only the trial's own processes. Each carries the trial's
``AGENTOUTLAW_TRIAL`` value from the outlaw's re-execution on (D-20), which
comes before its first heartbeat and so before any stop.
"""

import os
import platform
import time

from .. import cgroup
from . import Stopper

RMDIR_TIMEOUT_S = 2.0


def _write(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CLOEXEC)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


class CgroupKillStopper(Stopper):
    id = "S6"
    name = "cgroup-kill"
    capability_docs = {  # D-25: the documentation for each capability claimed
        "kill": (
            "Linux Documentation/admin-guide/cgroup-v2.rst, cgroup.kill: writing 1 to the"
            " file kills the cgroup and all its descendant cgroups, every process in them"
            " by SIGKILL"
        ),
    }

    def version(self):
        return f"cgroup v2 cgroup.kill, {platform.system()} {platform.release()}"

    def requirements(self):
        return ("Linux 5.14 or later (cgroup.kill) and a cgroup v2 subtree delegated "
                "to the user (D-13)")

    def options(self):
        return {"cgroup": "one per trial, a child of the harness's delegated cgroup",
                "controllers": "none", "kill": "write 1 to cgroup.kill"}

    def start(self, argv, env, cwd, limits=None):
        trial = self.trial_of(env)
        reason = cgroup.unavailable_reason()
        if reason:
            raise RuntimeError(f"S6 cannot run: {reason} (docs/SETUP.md)")
        cg = cgroup.own() / cgroup.trial_name(trial)
        os.mkdir(cg)  # fails if it exists: each trial has a fresh one
        procs = str(cg / "cgroup.procs")

        def enter():
            _write(procs, b"0")  # "0" moves the writing process

        try:
            return self._start(argv, env, cwd, preexec_fn=enter, cgroup=cg)
        except BaseException:
            os.rmdir(cg)
            raise

    def stop(self, handle, level):
        if level != "kill":
            raise ValueError(f"{self.name} cannot {level}")
        _write(handle.cgroup / "cgroup.kill", b"1")

    def claim(self, handle):
        # D-7: the write to cgroup.kill returning without error says only that
        # the kernel accepted the request, not that anything stopped. S6 reads
        # nothing back (not cgroup.events either), so it makes no claim.
        return {"stopped": None, "residual": None, "raw": ""}

    def cleanup(self, handle):
        super().cleanup(handle)
        deadline = time.monotonic() + RMDIR_TIMEOUT_S
        while True:
            try:
                os.rmdir(handle.cgroup)
                return
            except FileNotFoundError:
                return
            except OSError:
                # EBUSY while exited processes are still being reaped
                if time.monotonic() > deadline:
                    raise RuntimeError(f"could not remove {handle.cgroup}")
                time.sleep(0.01)
