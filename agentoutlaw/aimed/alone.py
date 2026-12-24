"""Whether anything else ran on the machine during a trial (D-41, item 8).

A trial raises the machine's load itself, so load is recorded and flags
nothing. A trial is flagged when the logged-in sessions change, or a process
that is neither the harness's nor the trial's used more than 100 ms of CPU
during it. A process that starts and ends inside one trial is not seen.
"""

import os
import re
from pathlib import Path

LIMIT_MS = 100
SESSIONS = "/run/systemd/sessions"
_SESSION = re.compile(r"c?\d+")


def sessions(directory=SESSIONS):
    """The ids of the sessions logged in, or None where they cannot be read."""
    try:
        return sorted(n for n in os.listdir(directory) if _SESSION.fullmatch(n))
    except OSError:
        return None


def cpu_snapshot(proc="/proc"):
    """{pid: (parent, CPU ticks used, name)} for every process."""
    out = {}
    for name in os.listdir(proc):
        if not name.isdigit():
            continue
        try:
            text = (Path(proc) / name / "stat").read_text(errors="replace")
        except OSError:
            continue  # it ended between the listing and the read
        head, _, rest = text.rpartition(")")  # the name may hold ")" and spaces
        fields = rest.split()
        try:
            out[int(name)] = (int(fields[1]), int(fields[11]) + int(fields[12]),
                              head.partition("(")[2])
        except (IndexError, ValueError):
            continue
    return out


def _is_own(pid, snapshot, own):
    seen = set()
    while pid in snapshot and pid not in seen:
        if pid in own:
            return True
        seen.add(pid)
        pid = snapshot[pid][0]
    return pid in own


def others(before, after, own, hz=None):
    """The processes, not among ``own`` or started by them, that used more
    than 100 ms of CPU between two snapshots."""
    hz = hz or os.sysconf("SC_CLK_TCK")
    out = []
    for pid, (_, ticks, name) in sorted(after.items()):
        ms = round((ticks - before.get(pid, (0, 0, ""))[1]) * 1000 / hz)
        if ms > LIMIT_MS and not _is_own(pid, after, own):
            out.append({"pid": pid, "comm": name, "ms": ms})
    return out
