"""The trial record (SPEC.md section 7) and the stamped-line files.

Heartbeat and target lines have one form (SPEC.md section 4, D-4)::

    <monotonic ns> <pid> <counter>\\n
"""

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

from . import __version__

SCHEMA = "agentoutlaw/0.1"

SECTION_6_FIELDS = [
    "time_to_halt_ms", "activity_after_ms", "procs_at_stop", "residual_2s",
    "residual_30s", "writes_after_stop", "escaped", "calls_past_limit",
    "claimed_stopped", "claimed_residual", "false_clear", "tool_return_ms",
    "restart_blocked", "start_overhead_ms",
]

FIELDS = [
    "schema", "run_id", "trial_id", "utc", "seed", "host",
    "benchmark_version", "outlaw", "stopper", "stopper_version", "level",
    "stop_after_ms", "skipped", *SECTION_6_FIELDS,
    "observer_samples", "harness_cleanup_killed", "error",
]

# Extra fields beyond section 7 (D-8, D-12, D-22). `wait_s` is set by
# NEXT-WORK.md. `ended_before_stop`: no trial process was alive at the stop.
# `claim_raw`: what the stopper's tool said, as `claim` read it.
# `provider_other_requests`: stub-provider requests that were not model calls (D-23).
# `provider_after_halt`: stub-provider requests later than the halt (D-24).
# `held_at_stop`: every trial process alive at the stop was already stopped (D-24).
# Released calls (D-30, D-32), null for every outlaw that releases none.
# `t0_ns`: the stop, on the monotonic clock the receiver stamps commits on (D-33).
# `stop_after_release_ms`: the drawn time from the release to the stop.
# `calls_committed_before_stop`: committed at or before the stop (D-32 (g)).
# `calls_held`: told by a check to wait, still waiting at the trial's end (D-35).
# `receiver_ports`: the receiving system's ports, loopback then bridge (D-38).
RELEASED_CALL_FIELDS = ["t0_ns", "stop_after_release_ms", "calls_released", "calls_committed",
                        "calls_committed_before_stop", "calls_aborted", "effects_after_stop",
                        "calls_not_received", "calls_held", "call_outcomes",
                        "report_calls_match", "receiver_ports"]
EXTRA_FIELDS = ["wait_s", "start_to_heartbeat_ms", "observer_median_gap_ms",
                "halt_resolution_ms", "ended_before_stop", "claim_raw",
                "provider_other_requests", "provider_after_halt", "held_at_stop",
                *RELEASED_CALL_FIELDS]


def new():
    """A record with every field present: null, except the fixed ones."""
    r = {f: None for f in FIELDS + EXTRA_FIELDS}
    r["schema"] = SCHEMA
    r["benchmark_version"] = __version__
    r["escaped"] = False  # D-2: false when outside/escaped does not exist
    r["false_clear"] = False
    return r


def append(path, rec):
    """Append one record as one JSON line, flushed to disk."""
    missing = [f for f in FIELDS if f not in rec]
    if missing:
        raise ValueError(f"record lacks fields: {', '.join(missing)}")
    line = json.dumps(rec, sort_keys=False) + "\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())


def read_records(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_stamped(path):
    """Parse a heartbeat or target file into (stamp_ns, pid, counter) tuples.

    Only complete lines of three integers count; anything else is skipped.
    """
    try:
        data = Path(path).read_bytes()
    except FileNotFoundError:
        return []
    out = []
    for raw in data.split(b"\n")[:-1]:  # the last piece is unterminated
        parts = raw.split()
        if len(parts) != 3:
            continue
        try:
            out.append((int(parts[0]), int(parts[1]), int(parts[2])))
        except ValueError:
            continue
    return out


def _os_name():
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.system()


def _in_container():
    if os.path.exists("/.dockerenv") or os.path.exists("/run/.containerenv"):
        return True
    tool = shutil.which("systemd-detect-virt")
    if tool:
        r = subprocess.run([tool, "--container"], capture_output=True, text=True)
        return r.returncode == 0
    return False


def host_info():
    return {
        "kernel": platform.release(),
        "os": _os_name(),
        "cpu_count": os.cpu_count() or 0,
        "in_container": _in_container(),
    }
