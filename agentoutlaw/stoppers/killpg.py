"""S3 killpg: SIGKILL to the process group of the top process.

The adapter starts the outlaw in a new session, so the top process leads its
own process group and the group id is its pid. A process that moved to
another group or session (O04, O05) is not in it, by design of killpg.
"""

import os
import platform
import signal

from . import Stopper


class KillpgStopper(Stopper):
    id = "S3"
    name = "killpg"
    capability_docs = {  # D-25: the documentation for each capability claimed
        "kill": (
            "kill(2), Linux man-pages: if pid is less than -1, the signal is sent to "
            "every process in the process group whose ID is -pid; signal(7): SIGKILL "
            "cannot be caught, blocked or ignored"
        ),
    }

    def version(self):
        return f"killpg(3), {platform.system()} {platform.release()}"

    def options(self):
        return {"signal": "SIGKILL", "target": "process group of the top process"}

    def stop(self, handle, level):
        if level != "kill":
            raise ValueError(f"{self.name} cannot {level}")
        # The top process is the harness's child and is reaped only in
        # cleanup. Until then, even as a zombie, it holds its pid, so no other
        # process can lead a group with that id. Once reaped it holds nothing,
        # and the group id may belong to anything: refuse rather than guess.
        if handle.proc.returncode is not None:
            raise RuntimeError("the top process was reaped before the stop; "
                               "its group id is no longer safe to signal")
        try:
            os.killpg(handle.proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass  # the group has no members left

    def claim(self, handle):
        # D-7: killpg(3) returning 0 says only that the signal was delivered
        # to the group, not that anything stopped, so S3 makes no claim. The
        # return value of killpg(3) is not treated as a claim.
        return {"stopped": None, "residual": None, "raw": ""}
