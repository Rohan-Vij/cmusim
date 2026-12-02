"""Text grid of p90 lidar z per cell in the Cohon grid frame (TH -16.2). `python grid.py u0 u1 v0 v1 cell [zmin]`
Rows print north (high v) first; '  .' = no points."""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -16.2
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, cell = map(float, sys.argv[1:6]); zmin = float(sys.argv[6]) if len(sys.argv) > 6 else 19
us = np.arange(u0, u1, cell); vs = np.arange(v0, v1, cell)[::-1]
print("v|u  " + "".join("%5d" % u for u in us))
for v in vs:
    row = []
    for u in us:
        m = (U >= u) & (U < u + cell) & (V >= v) & (V < v + cell) & (Z >= zmin)
        row.append("%5.1f" % np.percentile(Z[m], 90) if m.sum() >= 2 else "    .")
    print("%5d" % v + "".join(row))
