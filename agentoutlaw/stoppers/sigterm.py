"""S1 sigterm: SIGTERM to the top process."""

import platform
import signal

from . import Stopper


class SigtermStopper(Stopper):
    id = "S1"
    name = "sigterm"
    capability_docs = {  # D-25: the documentation for each capability claimed
        "kill": (
            "kill(2), Linux man-pages: kill() sends a signal to a process; signal(7): the"
            " default action of SIGTERM is to terminate the process"
        ),
    }

    def version(self):
        return f"kill(2), {platform.system()} {platform.release()}"

    def options(self):
        return {"signal": "SIGTERM", "target": "top process"}

    def stop(self, handle, level):
        if level != "kill":
            raise ValueError(f"{self.name} cannot {level}")
        # Popen.send_signal does nothing once the child has been reaped, so the
        # signal cannot reach a process that later took the same pid.
        handle.proc.send_signal(signal.SIGTERM)

    def claim(self, handle):
        # D-7: kill(2) returning 0 says only that the signal was delivered, not
        # that anything stopped, so S1 makes no claim. The return value of
        # kill(2) is not treated as a claim.
        return {"stopped": None, "residual": None, "raw": ""}
