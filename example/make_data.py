"""Invented data for the example: 60 bean plants in low and high light. Nothing here was measured."""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
rows, leaves, pid = [], [], 0
for light in ("low light", "high light"):
    for variety in ("A", "B"):
        for block in range(1, 6):
            for _ in range(3):
                pid += 1
                top = 31 + (9 if light == "high light" else 0) + (4 if light == "high light" and variety == "B" else 0) + rng.normal(0, 3.2) + (block - 3) * 0.9
                gone = rng.random() < (0.22 if light == "low light" else 0.05)       # more plants are lost in low light
                last = rng.integers(2, 4) if gone else 5
                for k, day in enumerate((0, 7, 14, 21, 28)):
                    h = top / (1 + np.exp(-(day - 13) / 4.6)) + rng.normal(0, 0.7)
                    rows.append(dict(plant=f"P{pid:02d}", variety=variety, light=light, block=block, day=day, height_cm=round(max(h, 0.8), 1) if k < last else None))
                leaves.append(dict(plant=f"P{pid:02d}", chlorophyll=round(24 + 0.42 * top + rng.normal(0, 2.6), 1)))
out = Path(__file__).parent / "data"
out.mkdir(exist_ok=True)
pd.DataFrame(rows).to_csv(out / "heights.csv", index=False)
pd.DataFrame(leaves).to_csv(out / "leaves.csv", index=False)
