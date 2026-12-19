"""Package versions at the start, at each resume and at the end of a run.

The owner's decision of 19 December 2026: the VM's unattended upgrades
changed packages during the first full table, and nothing in the run's own
records said so. A run now writes the version of every installed package,
as `dpkg-query` lists it, to `packages.json` in its folder, under "start",
"resume-<n>" and "end". A run that stopped part way has no "end" until it is
resumed and finished. Where the versions cannot be read, the snapshot says
why and lists none.
"""

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

FILE = "packages.json"
QUERY = ["dpkg-query", "-W", "-f", "${binary:Package}\t${Version}\n"]


def parse(text):
    """{package: version} from `dpkg-query` output, one tab-separated pair a line."""
    out = {}
    for line in text.splitlines():
        if "\t" in line:
            name, version = line.split("\t", 1)
            out[name] = version
    return out


def snapshot():
    """{"utc", "packages": {name: version} or None, "unavailable": None or why}."""
    utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        done = subprocess.run(QUERY, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return {"utc": utc, "packages": None, "unavailable": f"{QUERY[0]}: {e}"}
    if done.returncode != 0:
        return {"utc": utc, "packages": None,
                "unavailable": f"{QUERY[0]} exited {done.returncode}: {done.stderr.strip()}"}
    return {"utc": utc, "packages": parse(done.stdout), "unavailable": None}


def read(run_dir):
    """The run's packages.json, or None when it has none."""
    try:
        return json.loads((Path(run_dir) / FILE).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def record(run_dir, moment, snap):
    """Add ``snap`` to the run's packages.json under ``moment``."""
    path = Path(run_dir) / FILE
    doc = read(run_dir) or {}
    doc[moment] = snap
    tmp = path.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=2, sort_keys=False) + "\n")
    os.replace(tmp, path)


def changes(before, after):
    """[(package, old version or None, new version or None)], by name, for
    every package added, removed or changed between two listings."""
    names = sorted(set(before) | set(after))
    return [(n, before.get(n), after.get(n)) for n in names if before.get(n) != after.get(n)]
