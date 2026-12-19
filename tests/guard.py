"""Whether a working copy is a run folder, where the tests must not run.

Run in the first table's working copy after the run, the suite ran a
selfcheck there and overwrote that folder's `results/selfcheck.json`. A run
folder is a working copy whose `results/` holds a run that relied on a
selfcheck (its run.json names one): a table, a check or a development run.
Selfcheck runs, which the suite itself makes, and the suite's own `test-*`
folders do not count. Standard library only: `tests/__init__.py` runs this
before any test module is imported.
"""

import json
from pathlib import Path


def run_folder_reason(root):
    """Why ``root`` is a run folder, or None."""
    results = Path(root) / "results"
    if not results.is_dir():
        return None
    runs = []
    for d in sorted(results.iterdir()):
        meta = d / "run.json"
        if d.name.startswith("test-") or not meta.is_file():
            continue
        try:
            relied = json.loads(meta.read_text(encoding="utf-8")).get("selfcheck")
        except (ValueError, OSError, AttributeError):
            relied = "unreadable run.json"
        if relied:
            runs.append(d.name)
    if not runs:
        return None
    return (f"{root} is a run folder: its results/ holds {', '.join(runs)}. The tests run "
            "selfchecks and would overwrite its results/selfcheck.json; run them in a "
            "separate copy (`git archive`), never in a run folder")
