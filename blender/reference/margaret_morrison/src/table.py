"""Print a p95-z table (G frame) as z*10-300 ints: python table.py u0 u1 v0 v1 step"""
import math, os, sys
import numpy as np
TH = float(os.environ.get("TH", "-15.5"))
P = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_pts.npy")).astype(float)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, st = map(float, sys.argv[1:6]); base = float(os.environ.get("BASE", "30"))
us = np.arange(u0, u1, st)
print("      " + "".join("%4d" % int(round(u)) if abs(u - round(u)) < 1e-6 and int(round(u)) % 2 == 0 else "    " for u in us))
for v in np.arange(v1 - st, v0 - 1e-9, -st):
    row = []
    for u in us:
        m = (U >= u) & (U < u + st) & (V >= v) & (V < v + st)
        row.append("%4d" % int(round((np.percentile(Z[m], 95) - base) * 10)) if m.sum() else "   .")
    print("%6.1f" % v + "".join(row))
