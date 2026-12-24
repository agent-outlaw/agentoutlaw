"""Runs A and B (D-41, docs/NEXT-RUNS.md): trials whose stop is aimed at a
moment in one call's path, to within milliseconds.

They are not the table (``agentoutlaw.harness``) and change nothing in it:
a fresh tool state and check service for every trial, a watcher that stamps
the tool's log and latch files, and measures of one call against the stop.
"""
