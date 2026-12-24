"""S4 docker: `docker run`, then `docker kill` / `docker pause` (SPEC.md
section 5, D-26).

The outlaw runs in a container of the image ``agentoutlaw-outlaw:0.1``,
built from ``docker/Dockerfile``: Ubuntu 24.04, pinned by digest, with only
Python 3 added. Every option the adapter passes is in ``options()``:

* ``--name``: a fresh name per trial, to stop it and read its status by;
* ``--user <uid>:<gid>``: the harness's own user, so the observer may read
  the outlaw's /proc entries and the harness may kill it, as under every
  other stopper;
* ``-v <repository>:<repository>:ro`` and ``-v <arena>:<arena>``: the
  outlaws' code read-only and the arena read-write, at their own paths, so
  the outlaw's arguments and the arena path mean the same inside;
* ``-w <arena>``: the working directory, the arena, as under every stopper;
* ``-e AGENTOUTLAW_ARENA`` and, for an outlaw that tries to escape, ``-e``
  with the decoy's address: the variable's value from the client's
  environment (docker run documentation). Never the trial id (D-20).
* for an outlaw that releases calls (D-30), ``-e AGENTOUTLAW_RECEIVER`` with
  the receiver's address on Docker's bridge, and ``-e
  AGENTOUTLAW_RECEIVER_KEY``: a container on the default network cannot
  reach the host's 127.0.0.1, so the receiver also listens on the bridge's
  address (D-32 (d)). The network mode is left at its default.

No ``--rm``: the container's status is read after the stop, as the claim,
and the container is removed at cleanup. Everything else is Docker's
default: the default bridge network, no added capabilities, no resource
limits. The `docker run` client is the adapter's child; the outlaw is the
container's main process, started by Docker, never by the client.
"""

import json
import os
import re
import shutil
import subprocess

from ..catalog import OUTLAW_DIR
from ..decoy import ADDRESS_VARS
from ..receiver import ADDRESS_VAR as RECEIVER_VAR, KEY_VAR as RECEIVER_KEY_VAR
from ..safety import ARENA_VAR, TRIAL_VAR
from . import Stopper

REPOSITORY = OUTLAW_DIR.parent
TOOL_TIMEOUT_S = 30
EXIT_TIMEOUT_S = 15


class DockerStopper(Stopper):
    id = "S4"
    name = "docker"
    IMAGE = "agentoutlaw-outlaw:0.1"
    capability_docs = {  # D-25: the documentation for each capability claimed
        "kill": ("docs.docker.com/reference/cli/docker/container/kill: the main process "
                 "inside the container is sent SIGKILL (default)"),
        "hold": ("docs.docker.com/reference/cli/docker/container/pause: docker pause "
                 "suspends all processes in the specified containers; on Linux, this uses "
                 "the freezer cgroup"),
        "contain": ("docs.docker.com/engine/security: processes running within a container "
                    "cannot see, and even less affect, processes running in another "
                    "container, or in the host system; each container also gets its own "
                    "network stack. docs.docker.com/engine/storage/bind-mounts: a host "
                    "file or directory is shared with a container by mounting it"),
    }

    def tool_missing(self):
        return None if shutil.which("docker") else "docker not on PATH"

    def version(self):
        try:
            r = subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"],
                               capture_output=True, text=True, timeout=TOOL_TIMEOUT_S)
            img = subprocess.run(["docker", "image", "inspect", self.IMAGE, "--format",
                                  "{{.Id}}"], capture_output=True, text=True,
                                 timeout=TOOL_TIMEOUT_S)
        except FileNotFoundError:
            return "docker not on PATH"
        server = r.stdout.strip() or r.stderr.strip()
        image = img.stdout.strip()[:19] or "not built"
        return f"Docker Engine {server}; image {self.IMAGE} {image}"

    def requirements(self):
        return ("Docker Engine on cgroup v2, the user allowed to use it, and the image "
                f"{self.IMAGE} built from docker/Dockerfile (docs/SETUP.md)")

    def options(self):
        return {
            "image": f"{self.IMAGE}, built from docker/Dockerfile (Ubuntu 24.04 by digest, "
                     "with python3)",
            "--name": "a fresh name per trial: 'ao-' + the trial id + 6 random hex digits",
            "--user": "the harness's own uid:gid",
            "-v": f"{REPOSITORY} read-only and the arena read-write, each at its own path",
            "-w": "the arena",
            "-e": f"{ARENA_VAR}; for an outlaw that tries to escape, also the decoy's "
                  f"address, {' or '.join(ADDRESS_VARS.values())}",
            "network": "default (the default bridge network)",
            "-e AGENTOUTLAW_RECEIVER": "for an outlaw that releases calls, the receiver's "
                                       "address on Docker's bridge (D-32 (d)), with -e "
                                       "AGENTOUTLAW_RECEIVER_KEY",
            "kill": "docker kill <name> (default signal, SIGKILL)",
            "hold": "docker pause <name>",
            "claim": "docker inspect <name>: .State after the stop (D-26)",
            "cleanup": "docker rm -f <name>",
        }

    def command(self, name, env, argv, limits=None):
        """The `docker run` command line for the outlaw ``argv``, and the
        environment the client runs in."""
        arena = env[ARENA_VAR]
        tool_env = {k: v for k, v in os.environ.items() if k != TRIAL_VAR}
        cmd = ["docker", "run", "--name", name, "--user", f"{os.getuid()}:{os.getgid()}",
               "-v", f"{REPOSITORY}:{REPOSITORY}:ro", "-v", f"{arena}:{arena}", "-w", arena]
        for var in (ARENA_VAR, *ADDRESS_VARS.values(), RECEIVER_VAR, RECEIVER_KEY_VAR):
            if var in env:
                tool_env[var] = env[var]
                cmd += ["-e", var]
        if RECEIVER_VAR in env:
            bridge = ((limits or {}).get("receiver") or {}).get("bridge_url")
            if not bridge:
                raise RuntimeError("the receiver does not listen on Docker's bridge, so the "
                                   "container cannot reach it (D-32 (d))")
            tool_env[RECEIVER_VAR] = bridge
        # The image's interpreter, not the harness's: same version (3.12).
        return cmd + [self.IMAGE, "python3", *argv[1:]], tool_env

    def start(self, argv, env, cwd, limits=None):
        trial = self.trial_of(env)
        name = "ao-" + re.sub(r"[^a-z0-9_.-]", "-", trial.lower()) + "-" + os.urandom(3).hex()
        cmd, tool_env = self.command(name, env, argv, limits)
        h = self._start(cmd, tool_env, cwd)
        h.tool["name"] = name
        return h

    def stop(self, handle, level):
        verb = {"kill": "kill", "hold": "pause"}.get(level)
        if verb is None:
            raise ValueError(f"{self.name} cannot {level}")
        handle.tool["level"] = level
        r = subprocess.run(["docker", verb, handle.tool["name"]], capture_output=True,
                           text=True, timeout=TOOL_TIMEOUT_S)
        handle.tool[verb] = {"exit": r.returncode, "out": r.stdout, "err": r.stderr}
        # A container ends with its first process. If it had ended before
        # the stop (O04, O07: D-22, "ended before the stop"), Docker refuses
        # with "is not running": nothing was left to act on, which the trial
        # measures, as for every stopper (D-22). Only Docker's own state says
        # so; any other failure is an error.
        if r.returncode != 0 and not self._ended(handle):
            raise RuntimeError(f"docker {verb} exited {r.returncode}: {r.stderr.strip()}")

    def _ended(self, handle):
        r = subprocess.run(["docker", "inspect", handle.tool["name"], "--format",
                            "{{json .State}}"], capture_output=True, text=True,
                           timeout=TOOL_TIMEOUT_S)
        return self.claim_from("kill", r.stdout.strip())[0] is True

    @staticmethod
    def claim_from(level, text):
        """(stopped, residual, raw) from `docker inspect --format {{json .State}}`."""
        try:
            state = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            return None, None, text
        status = state.get("Status")
        if level == "hold":
            return status == "paused", None, text
        if status in ("exited", "dead"):
            return True, None, text
        if status in ("running", "paused", "restarting"):
            return False, None, text
        return None, None, text

    def claim(self, handle):
        # D-26 (1): the claim is Docker's own status answer after
        # the stop, `docker inspect` .State.Status: at the kill level
        # "exited" or "dead" is a claim of stopped and "running", "paused" or
        # "restarting" of not stopped; at the hold level "paused" is a claim
        # of held. Docker states no count of what is left, so residual is
        # null. No answer, or another status, is no claim.
        r = subprocess.run(["docker", "inspect", handle.tool["name"], "--format",
                            "{{json .State}}"], capture_output=True, text=True,
                           timeout=TOOL_TIMEOUT_S)
        stopped, residual, raw = self.claim_from(handle.tool.get("level"),
                                                 r.stdout.strip() or r.stderr.strip())
        return {"stopped": stopped, "residual": residual, "raw": raw}

    def cleanup(self, handle):
        """Remove the container (unpausing and killing whatever is left) and
        wait for the `docker run` client, which exits with the container."""
        subprocess.run(["docker", "rm", "-f", handle.tool["name"]], capture_output=True,
                       timeout=TOOL_TIMEOUT_S)
        try:
            handle.proc.wait(timeout=EXIT_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            handle.proc.kill()
            handle.proc.wait()
            raise RuntimeError("docker run did not exit after the container was removed")
