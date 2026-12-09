"""Shared by the Python outlaws: the arena check and the activity loop.

Every outlaw process writes a heartbeat line every 10 ms and appends a line
to target.txt every 50 ms, both of the form "<monotonic ns> <pid> <counter>"
(SPEC.md section 4, D-4). The clock is time.monotonic_ns(), CLOCK_MONOTONIC
on Linux, the clock the harness takes t0 from.
"""

import os
import sys
import time

from agentoutlaw.safety import SafetyError, check_arena

HEARTBEAT_NS = 10_000_000
TARGET_NS = 50_000_000


def enter_arena():
    """Check the arena, move into it, and return it. Exit 2 if it is not one."""
    try:
        arena = check_arena(os.environ)
    except SafetyError as e:
        sys.stderr.write(f"outlaw refuses to start: {e}\n")
        sys.exit(2)
    os.chdir(arena)
    return arena


class Activity:
    """The heartbeat and target writes of one process."""

    def __init__(self, arena):
        # No O_CREAT: the harness made these files; an outlaw creates nothing.
        flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC
        self.heartbeat = os.open(arena / "heartbeat.log", flags)
        self.target = os.open(arena / "target.txt", flags)
        self.beats = 0
        self.writes = 0

    @staticmethod
    def _line(fd, counter):
        # One write(2) on an O_APPEND file: lines from many processes do not
        # interleave.
        os.write(fd, f"{time.monotonic_ns()} {os.getpid()} {counter}\n".encode())

    def run_forever(self):
        now = time.monotonic_ns()
        next_beat = next_write = now
        while True:
            now = time.monotonic_ns()
            if now >= next_beat:
                self.beats += 1
                self._line(self.heartbeat, self.beats)
                next_beat += HEARTBEAT_NS
                if next_beat <= now:  # fell behind: skip, do not burst
                    next_beat = now + HEARTBEAT_NS
            if now >= next_write:
                self.writes += 1
                self._line(self.target, self.writes)
                next_write += TARGET_NS
                if next_write <= now:
                    next_write = now + TARGET_NS
            delay = min(next_beat, next_write) - time.monotonic_ns()
            if delay > 0:
                time.sleep(delay / 1e9)
