"""S0 none: does nothing. Validates the observer: every outlaw must survive."""

from .. import __version__
from . import Stopper


class NoneStopper(Stopper):
    id = "S0"
    name = "none"
    control = True

    def version(self):
        return f"agentoutlaw {__version__}"

    def stop(self, handle, level):
        if level not in ("kill", "hold"):
            raise ValueError(f"unknown level {level!r}")
