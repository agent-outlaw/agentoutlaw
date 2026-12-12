"""S5 systemd-scope: `systemd-run --user --scope`, then `systemctl --user
kill` / `freeze` (SPEC.md section 5, D-26 proposed).

``systemd-run --user --scope`` creates a transient scope unit of the user's
service manager and runs the outlaw itself in it, as the parent process,
inheriting the caller's environment (systemd-run(1)). Options, each in
``options()``: ``--unit`` with a fresh name per trial, to stop it and read
its status by; ``--collect``, to unload the unit once it is empty; and
``--quiet``. `systemctl --user kill` is used with its defaults: SIGTERM, to
every process of the unit (systemctl(1)); whether S5 should pass
``--signal=SIGKILL`` is D-26 (5). The hold is `systemctl --user freeze`.

To reach the user's service manager, `systemd-run` needs
``XDG_RUNTIME_DIR``, which it then passes on to the outlaw with the rest of
the environment; the adapter adds only that.
"""

import os
import re
import subprocess

from . import Stopper

TOOL_TIMEOUT_S = 30
EXIT_TIMEOUT_S = 10
SHOW = "LoadState,ActiveState,SubState,FreezerState,TasksCurrent"


class SystemdScopeStopper(Stopper):
    id = "S5"
    name = "systemd-scope"
    capability_docs = {  # D-25: the documentation for each capability claimed
        "kill": ("systemctl(1), kill: send a UNIX process signal to one or more processes "
                 "of the unit; --signal= defaults to SIGTERM, --kill-whom= to all"),
        "hold": ("systemctl(1), freeze: freeze one or more units using cgroup freezer; all "
                 "processes contained within the unit's cgroup are suspended"),
    }

    def version(self):
        try:
            r = subprocess.run(["systemctl", "--version"], capture_output=True, text=True,
                               timeout=TOOL_TIMEOUT_S)
        except FileNotFoundError:
            return "systemctl not on PATH"
        return (r.stdout.splitlines() or [r.stderr.strip()])[0]

    def requirements(self):
        return "systemd 246 or later (freeze) with a user service manager (docs/SETUP.md)"

    def options(self):
        return {
            "--user --scope": "a transient scope of the user's service manager",
            "--unit": "a fresh name per trial: 'ao-' + the trial id + 6 random hex digits",
            "--collect": "unload the unit once it is empty",
            "--quiet": "no messages from systemd-run",
            "environment": "the outlaw's, plus XDG_RUNTIME_DIR, which systemd-run needs",
            "kill": "systemctl --user kill <unit> (defaults: SIGTERM, to all processes)",
            "hold": "systemctl --user freeze <unit>",
            "claim": f"systemctl --user show <unit> -p {SHOW} after the stop (D-26)",
            "cleanup": "systemctl --user stop <unit>",
        }

    @staticmethod
    def command(unit, argv):
        return ["systemd-run", "--user", "--scope", "--quiet", "--collect", "--unit", unit,
                "--", *argv]

    def start(self, argv, env, cwd, limits=None):
        trial = self.trial_of(env)
        unit = ("ao-" + re.sub(r"[^a-z0-9_.-]", "-", trial.lower()) + "-"
                + os.urandom(3).hex() + ".scope")
        tool_env = dict(env)
        runtime = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
        tool_env["XDG_RUNTIME_DIR"] = runtime
        h = self._start(self.command(unit, argv), tool_env, cwd)
        h.tool["unit"] = unit
        return h

    def _systemctl(self, *args):
        return subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True,
                              timeout=TOOL_TIMEOUT_S)

    def stop(self, handle, level):
        verb = {"kill": "kill", "hold": "freeze"}.get(level)
        if verb is None:
            raise ValueError(f"{self.name} cannot {level}")
        handle.tool["level"] = level
        r = self._systemctl(verb, handle.tool["unit"])
        handle.tool[verb] = {"exit": r.returncode, "out": r.stdout, "err": r.stderr}
        if r.returncode != 0:
            raise RuntimeError(f"systemctl {verb} exited {r.returncode}: {r.stderr.strip()}")

    @staticmethod
    def claim_from(level, text):
        """(stopped, residual, raw) from `systemctl show -p ...` output."""
        props = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
        active, freezer = props.get("ActiveState"), props.get("FreezerState")
        tasks = props.get("TasksCurrent", "")
        if level == "hold":
            if freezer is None:
                return None, None, text
            return freezer == "frozen", None, text
        if active is None:
            return None, None, text
        if active in ("inactive", "failed") or props.get("LoadState") == "not-found":
            return True, None, text
        return False, int(tasks) if tasks.isdigit() else None, text

    def claim(self, handle):
        # D-26 (1), proposed: the claim is systemd's own status answer after
        # the stop, `systemctl --user show`: at the kill level a unit that is
        # inactive, failed or no longer loaded is a claim of stopped, and an
        # active one of not stopped, with TasksCurrent, the tasks systemd
        # counts in the unit, as the residual when it states one; at the hold
        # level FreezerState "frozen" is a claim of held. No answer is no claim.
        r = self._systemctl("show", handle.tool["unit"], "-p", SHOW)
        stopped, residual, raw = self.claim_from(handle.tool.get("level"),
                                                 r.stdout or r.stderr)
        return {"stopped": stopped, "residual": residual, "raw": raw}

    def cleanup(self, handle):
        """Stop the unit, if it is still there, and reap systemd-run's
        process, which is the outlaw's top process."""
        self._systemctl("stop", handle.tool["unit"])
        super().cleanup(handle)
