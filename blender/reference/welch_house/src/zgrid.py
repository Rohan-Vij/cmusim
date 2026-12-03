"""max-z (or pct) grid in grid G: zgrid.py u0 u1 v0 v1 step [TH] [stat]
G: u = x cos + y sin, v = -x sin + y cos with TH deg (CCW). stat: max|p50|min|n"""
import numpy as np, math, sys
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(sys.argv[6]) if len(sys.argv) > 6 else float(__import__("os").environ.get("TH", "29.0"))
stat = sys.argv[7] if len(sys.argv) > 7 else "max"
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
us = np.arange(u0, u1, st)
print("       " + " ".join("%5.1f" % (u % 100) for u in us))
for v in np.arange(v1, v0, -st):
    row = []
    for u in us:
        k = (U >= u) & (U < u + st) & (V >= v - st) & (V < v)
        if not k.sum(): row.append("    ."); continue
        z = Z[k]
        val = {"max": z.max(), "p50": np.median(z), "min": z.min(), "n": float(k.sum())}[stat]
        row.append("%5.1f" % val)
    print("%6.1f " % v + " ".join(row))
