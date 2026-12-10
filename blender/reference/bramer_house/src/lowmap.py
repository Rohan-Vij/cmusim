"""lowest return per cell in G: (z-25)*10 as 2 digits ('^^' >= 34.95, '__' < 25). python lowmap.py u0 u1 v0 v1 [du dv]"""
import sys, math, numpy as np
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy")); c, s = math.cos(math.radians(-23)), math.sin(math.radians(-23))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1 = map(float, sys.argv[1:5]); du = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5; dv = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
for v in np.arange(v1 - dv, v0 - 1e-6, -dv):
    row = ""
    for u in np.arange(u0, u1 - 1e-6, du):
        k = (U >= u) & (U < u + du) & (V >= v) & (V < v + dv)
        if k.sum() == 0: row += " ."; continue
        q = round((Z[k].min() - 25) * 10)
        row += "^^" if q > 99 else ("__" if q < 0 else "%2d" % q)
    print("%6.1f " % v + row)
print("       " + "".join(("%-2d" % (int(u) % 100)) if abs(u - round(u)) < 1e-6 else "  " for u in np.arange(u0, u1 - 1e-6, du)))
