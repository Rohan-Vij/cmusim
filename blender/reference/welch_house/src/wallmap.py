"""Count of points with zlo<z<zhi per (u, v) cell: wallmap.py u0 u1 v0 v1 step zlo zhi  (TH 29.0)"""
import math, sys
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
c, s = math.cos(math.radians(29.0)), math.sin(math.radians(29.0))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, st, zl, zh = map(float, sys.argv[1:8])
k = (Z > zl) & (Z < zh) & (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
H, ue, ve = np.histogram2d(U[k], V[k], [np.arange(u0, u1 + 1e-6, st), np.arange(v0, v1 + 1e-6, st)])
print("        " + "".join("%4d" % (int(round(u * 10)) % 1000 // 1) if False else "%4.0f" % ((u * 10) % 1000) for u in ue[:-1]))
for j in range(H.shape[1] - 1, -1, -1):
    print("%7.2f " % ve[j] + "".join("%4s" % (int(h) if h else ".") for h in H[:, j]))
