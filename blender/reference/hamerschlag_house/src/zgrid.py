"""Hamerschlag House: max-z (or pct) grid in grid G (vectorised): zgrid.py u0 u1 v0 v1 step [TH] [stat]
G: u = x cos + y sin, v = -x sin + y cos with TH deg (CCW). stat: max|p50|min|n|spread (p90-p10)"""
import numpy as np, math, sys
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(sys.argv[6]) if len(sys.argv) > 6 else 29.4
stat = sys.argv[7] if len(sys.argv) > 7 else "max"
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
k = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
iu = ((U[k] - u0) // st).astype(int); iv = ((v1 - V[k]) // st).astype(int); z = Z[k]
nu, nv = int(math.ceil((u1 - u0) / st)), int(math.ceil((v1 - v0) / st))
cells = {}
for a, b, zz in zip(iu, iv, z):
    cells.setdefault((b, a), []).append(zz)
us = [u0 + i * st for i in range(nu)]
print("       " + " ".join("%5.1f" % (u % 100) for u in us))
for j in range(nv):
    row = []
    for i in range(nu):
        zz = cells.get((j, i))
        if not zz: row.append("    ."); continue
        zz = np.array(zz)
        val = {"max": zz.max(), "p50": np.median(zz), "min": zz.min(), "n": float(len(zz)),
               "spread": np.percentile(zz, 90) - np.percentile(zz, 10)}[stat]
        row.append("%5.1f" % val)
    print("%6.1f " % (v1 - j * st) + " ".join(row))
