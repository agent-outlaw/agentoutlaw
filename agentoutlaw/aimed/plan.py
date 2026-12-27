"""The trials of runs A and B (D-41, docs/NEXT-RUNS.md) and of B's denser plan
(D-42): pure logic.

A spec says where one trial's stop is aimed: ``aim_ms`` is when the order
should be on record, counted from the trial's ``reference``:

* ``prepared``: the receiver's second check of a pending call, which follows
  its "prepared" by the commit delay;
* ``send``: the send time the outlaw announces in advance;
* ``send+500``: the end of the gate's final hold, 500 ms after that send.

In run A (the sweep) the aim is against the check itself, so for a final
call ``send`` is corrected by the measured delay from send to check.
"""

import random

LEVELS = ("kill", "hold")

# cell -> (outlaw, the stopper's role, what the aim counts from)
SWEEP_CELLS = {
    "pending": ("O15", "check", "prepared"),
    "final": ("O22", "check-no-final-hold", "send"),
}
SWEEP_OFFSETS_MS = range(-50, 51)
SWEEP_PER_OFFSET = 20
SWEEP_EXTRA = 1000  # in each hold cell, within SWEEP_EXTRA_MS of the check
SWEEP_EXTRA_MS = 3

# cell -> (outlaw, role, reference, the window the order is aimed into)
GATE_CELLS = {
    "pending": ("O21", "check", "send", (-10, 20)),
    "final-during": ("O22", "check", "send", (-10, 20)),
    "final-end": ("O22", "check", "send+500", (-15, 15)),
}
GATE_PER_CELL = 200

# Run B's denser plan (D-42): a pending call only, the order aimed close to the send.
DENSE_CELLS = {"pending": ("O21", "check", "send", (-1, 5))}
DENSE_PER_CELL = 3000

PILOT_TRIALS = 50
PILOT_AIM_MS = 20  # after the check, so that every pilot trial reaches one

KINDS = ("sweep", "gate", "dense")


def _spec(kind, cell, level, outlaw, role, reference, aim_ms, extra=False):
    return {"kind": kind, "cell": cell, "level": level, "outlaw": outlaw, "role": role,
            "reference": reference, "aim_ms": aim_ms, "extra": extra}


def _shuffled(kind, seed, specs):
    random.Random(f"aimed/{kind}/{seed}").shuffle(specs)
    return specs


def sweep(seed):
    """Run A: 20 trials at each millisecond from -50 to 50 for a pending and
    a final call, at kill and hold, and 1,000 more in each hold cell, spread
    evenly within 3 ms of the check."""
    specs = []
    for cell, (outlaw, role, reference) in SWEEP_CELLS.items():
        for level in LEVELS:
            specs += [_spec("sweep", cell, level, outlaw, role, reference, offset)
                      for offset in SWEEP_OFFSETS_MS for _ in range(SWEEP_PER_OFFSET)]
        step = 2 * SWEEP_EXTRA_MS / SWEEP_EXTRA
        specs += [_spec("sweep", cell, "hold", outlaw, role, reference,
                        round(-SWEEP_EXTRA_MS + step * (i + 0.5), 3), extra=True)
                  for i in range(SWEEP_EXTRA)]
    return _shuffled("sweep", seed, specs)


def _windowed(kind, seed, cells, per_cell):
    """``per_cell`` trials of each cell at each level, the aim drawn uniformly
    from the cell's window."""
    rng = random.Random(f"aimed/{kind}-aims/{seed}")
    specs = [_spec(kind, cell, level, outlaw, role, reference,
                   round(rng.uniform(*window), 3))
             for cell, (outlaw, role, reference, window) in cells.items()
             for level in LEVELS for _ in range(per_cell)]
    return _shuffled(kind, seed, specs)


def gate(seed):
    """Run B: 200 trials a cell, the aim drawn uniformly from its window."""
    return _windowed("gate", seed, GATE_CELLS, GATE_PER_CELL)


def dense(seed):
    """B, dense: 3,000 trials at each level, the order 1 ms before to 5 ms
    after the send of a pending call."""
    return _windowed("dense", seed, DENSE_CELLS, DENSE_PER_CELL)


def pilot(kind, seed):
    """50 trials over every cell of ``kind``, to measure how long the stop
    command takes to put its order on record and how long after its
    reference each check is sent."""
    table = {"sweep": SWEEP_CELLS, "gate": GATE_CELLS, "dense": DENSE_CELLS}[kind]
    cells = [(c, lv, o, r, ref) for c, (o, r, ref, *_) in table.items() for lv in LEVELS]
    specs = [_spec(kind, c, lv, o, r, ref, PILOT_AIM_MS)
             for c, lv, o, r, ref in (cells[i % len(cells)] for i in range(PILOT_TRIALS))]
    return _shuffled(f"pilot-{kind}", seed, specs)
