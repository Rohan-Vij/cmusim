"""stat-z grid in grid G: zgrid.py u0 u1 v0 v1 step [stat] (TH env, default 28.5)
G: u = x cos + y sin, v = -x sin + y cos. stat: max|p50|min|n|p90|p10"""
import numpy as np, math, sys, os
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(os.environ.get("TH", "28.5"))
stat = sys.argv[6] if len(sys.argv) > 6 else "max"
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
        val = {"max": z.max(), "p50": np.median(z), "min": z.min(), "n": float(k.sum()),
               "p90": np.percentile(z, 90), "p10": np.percentile(z, 10)}[stat]
        row.append("%5.1f" % val)
    print("%6.1f " % v + " ".join(row))
