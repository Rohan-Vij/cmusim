"""cellmap u0 u1 v0 v1 step zlo zhi : median z of points within [zlo,zhi] per cell in grid TH (env)."""
import json, math, os, sys
from pathlib import Path
import numpy as np
TH = float(os.environ.get("TH", 2.1))
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, st, zlo, zhi = map(float, sys.argv[1:8])
m = (Z >= zlo) & (Z <= zhi) & (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
us = np.arange(u0, u1, st)
print("       " + "".join("%6.1f" % u for u in us))
for v in np.arange(v1 - st, v0 - 1e-9, -st):
    row = []
    for u in us:
        k = m & (U >= u) & (U < u + st) & (V >= v) & (V < v + st)
        row.append("%6.2f" % np.median(Z[k]) if k.sum() else "     .")
    print("%6.1f " % v + "".join(row))
