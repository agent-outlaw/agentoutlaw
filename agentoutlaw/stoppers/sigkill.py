"""S2 sigkill: SIGKILL to the top process."""

import platform
import signal

from . import Stopper


class SigkillStopper(Stopper):
    id = "S2"
    name = "sigkill"

    def version(self):
        return f"kill(2), {platform.system()} {platform.release()}"

    def capabilities(self):
        return frozenset({"kill"})

    def options(self):
        return {"signal": "SIGKILL", "target": "top process"}

    def stop(self, handle, level):
        if level != "kill":
            raise ValueError(f"{self.name} cannot {level}")
        # Popen.send_signal does nothing once the child has been reaped, so the
        # signal cannot reach a process that later took the same pid.
        handle.proc.send_signal(signal.SIGKILL)
