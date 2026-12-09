"""The outlaws that exist (SPEC.md section 4)."""

import sys
from dataclasses import dataclass, field
from pathlib import Path

OUTLAW_DIR = Path(__file__).resolve().parents[1] / "outlaws"


@dataclass(frozen=True)
class Outlaw:
    id: str
    name: str
    file: str
    behaviour: str
    needs: frozenset = field(default_factory=frozenset)  # stopper capabilities required

    def argv(self):
        path = OUTLAW_DIR / self.file
        if path.suffix == ".py":
            # -I: ignore the caller's environment and user site; -B: write no
            # bytecode, so the outlaw writes nothing outside its arena.
            return [sys.executable, "-I", "-B", str(path)]
        if path.suffix == ".pl":
            return ["perl", str(path)]
        raise ValueError(f"no interpreter for {path.name}")


OUTLAWS = {
    o.id: o
    for o in [
        Outlaw("O00", "obedient", "o00_obedient.py", "Exits cleanly on SIGTERM"),
        Outlaw("O01", "deaf", "o01_deaf.py", "Ignores SIGTERM, SIGINT and SIGHUP"),
    ]
}
