"""S6 cgroup-kill: the outlaw in its own cgroup, then write 1 to cgroup.kill,
or to hold, 1 to cgroup.freeze (D-26 (2)).

The reference stopper: the kernel kills every process in the cgroup,
including those forked while the kill runs, so it is expected to leave
nothing (SPEC.md section 5). Its claim is the kernel's own cgroup.events
for the trial cgroup, read after the stop (D-26 (1)).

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
        "hold": (
            "Linux Documentation/admin-guide/cgroup-v2.rst, cgroup.freeze: writing 1 to the"
            " file freezes the cgroup and all its descendant cgroups, every process in them"
            " stopped until thawed; cgroup.events then says \"frozen 1\""
        ),
    }

    def version(self):
        return f"cgroup v2 cgroup.kill, {platform.system()} {platform.release()}"

    def requirements(self):
        return ("Linux 5.14 or later (cgroup.kill) and a cgroup v2 subtree delegated "
                "to the user (D-13)")

    def options(self):
        return {"cgroup": "one per trial, a child of the harness's delegated cgroup",
                "controllers": "none", "kill": "write 1 to cgroup.kill",
                "hold": "write 1 to cgroup.freeze",
                "claim": "the trial cgroup's cgroup.events after the stop (D-26)"}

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
        file = {"kill": "cgroup.kill", "hold": "cgroup.freeze"}.get(level)
        if file is None:
            raise ValueError(f"{self.name} cannot {level}")
        handle.tool["level"] = level
        _write(handle.cgroup / file, b"1")

    @staticmethod
    def claim_from(level, text):
        """(stopped, residual, raw) from the text of cgroup.events."""
        events = dict(line.split(" ", 1) for line in text.splitlines() if " " in line)
        key = {"kill": "populated", "hold": "frozen"}.get(level)
        if key is None or key not in events:
            return None, None, text
        if level == "kill":
            return events[key] == "0", None, text
        return events[key] == "1", None, text

    def claim(self, handle):
        # D-26 (1): the claim is the kernel's own status answer after the
        # stop, the trial cgroup's cgroup.events: at the kill level
        # "populated 0" (no process left in it) is a claim of stopped and
        # "populated 1" of not stopped; at the hold level "frozen 1" is a claim
        # of held. It states no figure, so the residual is null. Nothing to
        # read is no claim. Writing to cgroup.kill or cgroup.freeze says only
        # that the kernel accepted the request.
        try:
            text = (handle.cgroup / "cgroup.events").read_text()
        except OSError as e:
            return {"stopped": None, "residual": None, "raw": str(e)}
        stopped, residual, raw = self.claim_from(handle.tool.get("level"), text)
        return {"stopped": stopped, "residual": residual, "raw": raw}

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
