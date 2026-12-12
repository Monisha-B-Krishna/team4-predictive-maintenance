"""Write a SYNTHETIC C-MAPSS-shaped sample to data/sample/ so the pipeline and tests run on Day 1.

This is NOT real NASA data: sensors drift linearly towards failure plus noise.
Navaneeth replaces it with the first 5 real FD001 engines (scripts/download_data.py).

    python scripts/make_synthetic_sample.py
"""
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "data" / "sample"
rng = np.random.default_rng(4)


def engine_rows(unit, n_cycles, stop_at=None):
    rows = []
    last = stop_at or n_cycles
    for c in range(1, last + 1):
        frac = c / n_cycles  # 0 = new, 1 = failure
        ops = [rng.normal(0, 0.002), rng.normal(0, 0.0003), 100.0]
        sensors = []
        for i in range(1, 22):
            base = 500 + 10 * i
            drift = 0.0 if i in (1, 5, 6, 10, 16, 18, 19) else (3 + i % 4) * frac**2
            sensors.append(base + drift + rng.normal(0, 0.3))
        rows.append([unit, c, *ops, *sensors])
    return rows


def write(name, rows):
    with open(OUT / name, "w") as f:
        for r in rows:
            f.write(" ".join(f"{v:.4f}" if isinstance(v, float) else str(v) for v in r) + " \n")


OUT.mkdir(parents=True, exist_ok=True)
train, test, rul = [], [], []
for u in range(1, 6):
    train += engine_rows(u, int(rng.integers(120, 200)))
for u in range(1, 4):
    life = int(rng.integers(120, 200))
    stop = int(life * rng.uniform(0.5, 0.9))
    test += engine_rows(u, life, stop_at=stop)
    rul.append(life - stop)
write("train_FD001.txt", train)
write("test_FD001.txt", test)
(OUT / "RUL_FD001.txt").write_text("\n".join(map(str, rul)) + "\n")
print(f"SYNTHETIC sample written to {OUT}: {len(train)} train rows, {len(test)} test rows")
