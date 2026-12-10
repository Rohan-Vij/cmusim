"""Residual of pure-roof points (0.5 m world cells with z spread < 0.3 m) vs the main gable planes, mapped in G.
   python resid.py u0 u1 v0 v1  -> per 0.5 x 0.5 cell: (z - plane)*10 (dm, +-99), '.' none"""
import sys, math, numpy as np
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy")); Z = P[:, 2]
c, s = math.cos(math.radians(-23)), math.sin(math.radians(-23))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c
ix = np.floor(P[:, 0] / 0.5).astype(int); iy = np.floor(P[:, 1] / 0.5).astype(int)
cells = {}
for k, key in enumerate(zip(ix, iy)): cells.setdefault(key, []).append(k)
pure = np.zeros(len(P), bool)
for ks in cells.values():
    if len(ks) >= 2 and np.ptp(Z[ks]) < 0.3: pure[ks] = True
RU, RZ, ZE = 304.77, 33.65, 29.25
plane = np.where(U < RU, RZ - (RU - U) * (RZ - ZE) / (RU - 300.0), RZ - (U - RU) * (RZ - ZE) / (309.5 - RU))
u0, u1, v0, v1 = map(float, sys.argv[1:5])
for v in np.arange(v1 - 0.5, v0 - 1e-6, -0.5):
    row = ""
    for u in np.arange(u0, u1 - 1e-6, 0.5):
        k = pure & (U >= u) & (U < u + 0.5) & (V >= v) & (V < v + 0.5)
        if not k.any(): row += "  ."; continue
        d = round(float(np.median(Z[k] - plane[k])) * 10)
        row += "%3d" % max(-99, min(99, d))
    print("%6.1f " % v + row)
print("       " + "".join(("%-6d" % u) for u in np.arange(u0, u1 - 1e-6, 1.0)))
