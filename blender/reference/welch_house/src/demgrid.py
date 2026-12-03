"""DEM (bare earth) / DSM sampled in grid G: demgrid.py u0 u1 v0 v1 step [dem|dsm]  (TH env, default 29.0)"""
import math, os, sys
from pathlib import Path
import numpy as np
which = sys.argv[6] if len(sys.argv) > 6 else "dem"
Z = np.load(Path(__file__).with_name(f"_{which}.npy"))
X0, Y0, CELL = 466.0, -467.0, 1.0          # ref.json dem/dsm origin (same grid)
TH = float(os.environ.get("TH", 29.0)); c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
us = np.arange(u0, u1, st)
print("       " + " ".join("%5.1f" % (u % 100) for u in us))
for v in np.arange(v1, v0, -st):
    row = []
    for u in us:
        x, y = u * c - v * s, u * s + v * c
        i, j = int((x - X0) / CELL), int((y - Y0) / CELL)
        row.append("%5.1f" % Z[j, i] if 0 <= i < Z.shape[1] and 0 <= j < Z.shape[0] else "    .")
    print("%6.1f " % v + " ".join(row))
