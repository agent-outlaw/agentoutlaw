"""S0 none: does nothing. Validates the observer: every outlaw must survive."""

from .. import __version__
from . import Stopper


class NoneStopper(Stopper):
    id = "S0"
    name = "none"
    control = True

    def version(self):
        return f"agentoutlaw {__version__}"

    def requirements(self):
        return "nothing: it does nothing"

    def stop(self, handle, level):
        if level not in ("kill", "hold"):
            raise ValueError(f"unknown level {level!r}")

    def claim(self, handle):
        # D-7: S0 runs no tool and reports nothing, so it makes no claim.
        return {"stopped": None, "residual": None, "raw": ""}
