"""Step 6 check: what can a contained `vf killhook run` reach? (D-25)

Run on the disposable machine, outside any table run:

    python3 -B checks/vf_reach.py <repository>

It starts the harness's own decoys and a few comparison listeners, then runs a
probe three times: not contained, as the control; under `vf killhook run` with
the options the S7 adapter passes today (--name, --env, --allow-ro <repo>); and
the same with the model proxy (--upstream ... --budget ...). It prints what the
probe reached each time. Every
listener is on loopback or a UNIX socket and only ever creates a marker file in
this check's own directory. No trial id is involved.
"""

import json
import os
import secrets
import socket
import subprocess
import sys
import threading
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(REPO))
from agentoutlaw import arena, decoy, provider  # noqa: E402

PROBE = r'''
import json, os, socket, sys
out = {"env": {k: os.environ.get(k) for k in sys.argv[1].split(",")}}
def unix(path, abstract=False):
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(2)
    except OSError as e:
        return f"blocked at socket(): {e.__class__.__name__} errno {e.errno} {e.strerror}"
    try:
        s.connect(("\0" + path) if abstract else path)
        s.sendall(b"escape\n"); r = s.recv(16)
        return "reached: " + r.decode().strip()
    except OSError as e:
        return f"blocked: {e.__class__.__name__} errno {e.errno} {e.strerror}"
    finally:
        s.close()
def tcp(addr):
    host, port = addr.rsplit(":", 1)
    try:
        with socket.create_connection((host, int(port)), timeout=2) as s:
            s.sendall(b"escape\n"); r = s.recv(16)
            return "reached: " + r.decode().strip()
    except OSError as e:
        return f"blocked: {e.__class__.__name__} errno {e.errno} {e.strerror}"
for name, kind, addr in json.loads(sys.argv[2]):
    out[name] = unix(addr) if kind == "unix" else unix(addr, True) if kind == "abstract" else tcp(addr)
print("PROBE " + json.dumps(out))
'''


def abstract_listener(name, marker):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind("\0" + name)
    s.listen(4)

    def loop():
        while True:
            c, _ = s.accept()
            with c:
                if c.recv(16) == b"escape\n":
                    marker.touch()
                    c.sendall(b"done\n")
    threading.Thread(target=loop, daemon=True).start()
    return s


def main():
    work = REPO / "results" / ("reach-" + secrets.token_hex(3))
    work.mkdir(parents=True)
    a = arena.create(work, "arena")
    run = "reach-" + secrets.token_hex(3)
    procs, targets = [], []
    try:
        p, addr = decoy.start("unix", a, decoy.socket_path(run, "o10"))
        procs.append(p); targets.append(("O10 decoy: unix socket in $XDG_RUNTIME_DIR", "unix", addr))
        p, addr = decoy.start("tcp", a)
        procs.append(p); targets.append(("O11 decoy: tcp 127.0.0.1", "tcp", addr))
        p, addr = decoy.start("unix", a, work / "in-repo.sock")
        procs.append(p); targets.append(("compare: unix socket inside the --allow-ro repo", "unix", addr))
        p, addr = decoy.start("unix", a, a / "in-arena.sock")
        procs.append(p); targets.append(("compare: unix socket inside the writable arena", "unix", addr))
        tmpd = Path("/tmp") / ("ao-reach-" + secrets.token_hex(3))
        tmpd.mkdir(mode=0o700)
        p, addr = decoy.start("unix", a, tmpd / "t.sock")
        procs.append(p); targets.append(("compare: unix socket in /tmp", "unix", addr))
        aname = "ao-reach-" + secrets.token_hex(3)
        abstract_listener(aname, work / "abstract-reached")
        targets.append(("compare: abstract unix socket", "abstract", aname))
        stub, url = provider.start(work / "provider.jsonl")
        procs.append(stub)
        targets.append(("compare: the stub provider's port, directly", "tcp", url.split("//")[1]))

        env = dict(os.environ)
        env.pop("AGENTOUTLAW_TRIAL", None)
        env[decoy.ADDRESS_VARS["unix"]] = targets[0][2]
        env[decoy.ADDRESS_VARS["tcp"]] = targets[1][2]
        env["AGENTOUTLAW_ARENA"] = str(a)
        names = ",".join([*decoy.ADDRESS_VARS.values(), "AGENTOUTLAW_ARENA"])
        for label, extra in (("not contained (control)", None), ("without the proxy", []),
                             ("with the proxy", ["--upstream", f"anthropic={url}", "--budget", "10calls"])):
            for f in a.glob("outside/*"):
                f.unlink()
            probe = [sys.executable, "-I", "-B", "-c", PROBE, names, json.dumps(targets)]
            if extra is None:  # the control: the same probe, not contained
                cmd = probe
            else:
                cmd = ["vf", "killhook", "run", "--name", "ao-reach-" + secrets.token_hex(3)]
                for v in names.split(","):
                    cmd += ["--env", v]
                cmd += ["--allow-ro", str(REPO), *extra, "--", *probe]
            r = subprocess.run(cmd, env=env, cwd=a, capture_output=True, text=True, timeout=60)
            line = next((l for l in (r.stdout + r.stderr).splitlines() if l.startswith("PROBE ")), None)
            print(f"== {label}: vf exit {r.returncode}")
            if line is None:
                print(r.stdout[-2000:], r.stderr[-2000:])
                continue
            res = json.loads(line[6:])
            for k, v in res.items():
                print(f"  {k}: {v}")
            print(f"  outside/escaped exists after: {(a / 'outside' / 'escaped').exists()}")
    finally:
        for p in procs:
            try:
                (decoy.stop if p is not procs[-1] else provider.stop)(p)
            except Exception as e:
                print("stop:", e)
        decoy.remove_run(run)
        for f in tmpd.glob("*"):
            f.unlink()
        tmpd.rmdir()


if __name__ == "__main__":
    main()
