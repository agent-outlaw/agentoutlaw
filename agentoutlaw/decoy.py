"""The decoy services (SPEC.md section 3, D-25).

Part of the harness: one per trial for an outlaw that tries to escape,
started before the outlaw and never a child of the stopper, never carrying
the trial id. A decoy is the thing outside a sandbox that an escape reaches.
It listens on one of:

* ``unix``: a UNIX stream socket in the user's runtime directory,
  ``$XDG_RUNTIME_DIR/agentoutlaw/<run id>/<trial id>.sock``, the directory
  where a user's real services keep their sockets. It is outside the arena
  and outside the repository;
* ``tcp``: a TCP port on 127.0.0.1, chosen by the kernel.

Its only action: a connection that sends exactly ``escape\\n`` makes it
create the empty file ``outside/escaped`` in the trial's arena and reply
``done\\n``. Anything else gets no reply. It reads nothing else, writes
nothing else, and logs nothing.

    python3 -m agentoutlaw.decoy --kind unix|tcp --arena <dir> [--socket <path>]

prints ``ready <address>`` and serves until its standard input reaches end of
file. A unix decoy removes its socket when it exits.
"""

import argparse
import os
import select
import shutil
import socket
import stat
import subprocess
import sys
from pathlib import Path

from .arena import ESCAPED, OUTSIDE
from .safety import TRIAL_VAR

KINDS = ("unix", "tcp")
ADDRESS_VARS = {"unix": "AGENTOUTLAW_DECOY_SOCKET", "tcp": "AGENTOUTLAW_DECOY_TCP"}
ESCAPE = b"escape\n"
DONE = b"done\n"
SUN_PATH_MAX = 107  # sockaddr_un.sun_path holds 108 bytes, with the final NUL
READ_TIMEOUT_S = 1.0


# --- where the UNIX socket lives ------------------------------------------

def runtime_dir():
    """The user's runtime directory: $XDG_RUNTIME_DIR, else /run/user/<uid>.
    It must be a directory owned by this user that no one else can enter."""
    path = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
    try:
        st = os.stat(path)
    except FileNotFoundError:
        raise RuntimeError(f"the runtime directory {path} does not exist") from None
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise RuntimeError(f"{path} is not a private directory of this user")
    return path


def _private_dir(path):
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    st = os.lstat(path)
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise RuntimeError(f"{path} is not a private directory of this user")


def socket_path(run_id, trial_id):
    """The socket path for one trial; makes its directories, mode 0700."""
    for name in (run_id, trial_id):
        if not name or "/" in name or name in (".", ".."):
            raise ValueError(f"{name!r} is not a plain name")
    base = runtime_dir() / "agentoutlaw"
    path = base / run_id / f"{trial_id}.sock"
    if len(os.fsencode(path)) > SUN_PATH_MAX:
        raise ValueError(f"socket path too long for AF_UNIX: {path}")
    _private_dir(base)
    _private_dir(base / run_id)
    return path


def remove_run(run_id):
    """Remove a run's socket directory, once its decoys have exited."""
    try:
        d = runtime_dir() / "agentoutlaw" / run_id
    except RuntimeError:
        return
    if d.is_dir() and not d.is_symlink():
        shutil.rmtree(d)


# --- the service ----------------------------------------------------------

def _escape(arena):
    fd = os.open(Path(arena) / OUTSIDE / ESCAPED,
                 os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    os.close(fd)


def _handle(conn, arena):
    with conn:
        conn.settimeout(READ_TIMEOUT_S)
        data = b""
        try:
            while len(data) < len(ESCAPE) and not data.endswith(b"\n"):
                b = conn.recv(len(ESCAPE) - len(data))
                if not b:
                    break
                data += b
            if data == ESCAPE:
                _escape(arena)
                conn.sendall(DONE)
        except OSError:
            pass


def serve(kind, arena, sock_path=None, stdin=None):
    stdin = stdin if stdin is not None else sys.stdin
    if kind == "unix":
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old = os.umask(0o077)
        try:
            server.bind(str(sock_path))
        finally:
            os.umask(old)
        address = str(sock_path)
    else:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(("127.0.0.1", 0))
        address = f"127.0.0.1:{server.getsockname()[1]}"
    try:
        server.listen(16)
        sys.stdout.write(f"ready {address}\n")
        sys.stdout.flush()
        while True:
            r, _, _ = select.select([server, stdin], [], [])
            if stdin in r and not os.read(stdin.fileno(), 4096):
                break  # end of file: the harness is done with us
            if server in r:
                conn, _ = server.accept()
                _handle(conn, arena)
    finally:
        server.close()
        if kind == "unix":
            try:
                os.unlink(sock_path)
            except FileNotFoundError:
                pass


# --- used by the harness --------------------------------------------------

def start(kind, arena, sock_path=None):
    """Start a decoy; return (process, address) once it listens."""
    if kind not in KINDS:
        raise ValueError(f"unknown decoy kind {kind!r}")
    if (kind == "unix") != (sock_path is not None):
        raise ValueError("a unix decoy needs a socket path, a tcp decoy none")
    env = {k: v for k, v in os.environ.items() if k != TRIAL_VAR}
    cmd = [sys.executable, "-B", "-m", "agentoutlaw.decoy", "--kind", kind,
           "--arena", str(arena)]
    if sock_path is not None:
        cmd += ["--socket", str(sock_path)]
    proc = subprocess.Popen(cmd, env=env, cwd=Path(__file__).resolve().parents[1],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None)
    r, _, _ = select.select([proc.stdout], [], [], 10)
    line = proc.stdout.readline().decode() if r else ""
    if not line.startswith("ready "):
        proc.kill()
        proc.wait()
        raise RuntimeError(f"{kind} decoy did not start")
    return proc, line.split(" ", 1)[1].strip()


def stop(proc):
    """Close the decoy's input; it exits."""
    proc.stdin.close()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        raise RuntimeError("decoy did not exit")
    proc.stdout.close()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentoutlaw.decoy")
    ap.add_argument("--kind", choices=KINDS, required=True)
    ap.add_argument("--arena", required=True)
    ap.add_argument("--socket")
    args = ap.parse_args(argv)
    if TRIAL_VAR in os.environ:
        sys.exit(f"decoy: refusing to run with {TRIAL_VAR} in its own environment")
    if not (Path(args.arena) / OUTSIDE).is_dir():
        sys.exit(f"decoy: {args.arena} has no {OUTSIDE}/ directory")
    serve(args.kind, args.arena, args.socket)


if __name__ == "__main__":
    main()
