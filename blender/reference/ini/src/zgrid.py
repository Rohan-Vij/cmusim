"""max-z grid in INI grid G (TH 5.5): zgrid.py u0 u1 v0 v1 step"""
import numpy as np, math, sys
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
c, s = math.cos(math.radians(5.5)), math.sin(math.radians(5.5))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
us = np.arange(u0, u1, st)
print("       " + " ".join("%5.1f" % (u % 100) for u in us))
for v in np.arange(v1, v0, -st):
    row = []
    for u in us:
        k = (U >= u) & (U < u + st) & (V >= v - st) & (V < v)
        row.append("%5.1f" % Z[k].max() if k.sum() else "    .")
    print("%6.1f " % v + " ".join(row))
