"""Fit the colonnade ring (G frame): points z in [zlo, zhi] in a box; algebraic circle fit, then radial histogram.
python ringfit.py u0 u1 v0 v1 zlo zhi"""
import math, os, sys
from pathlib import Path
import numpy as np
TH = float(os.environ.get("TH", "-15.5"))
P = np.load(Path(__file__).resolve().parent / "_pts.npy").astype(float)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, zl, zh = map(float, sys.argv[1:7])
m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= zl) & (Z <= zh)
u, v, z = U[m], V[m], Z[m]
A = np.c_[2 * u, 2 * v, np.ones(len(u))]
sol, *_ = np.linalg.lstsq(A, u * u + v * v, rcond=None)
cu, cv = sol[0], sol[1]; R = math.sqrt(sol[2] + cu * cu + cv * cv)
print("n %d centre (%.2f, %.2f) R %.2f" % (len(u), cu, cv, R))
cu = float(os.environ.get("CU", cu)); cv = float(os.environ.get("CV", cv))
r = np.hypot(u - cu, v - cv); ang = np.degrees(np.arctan2(v - cv, u - cu))
print("using centre (%.2f, %.2f)" % (cu, cv))
for a0 in range(-180, 180, 20):
    mm = (ang >= a0) & (ang < a0 + 20)
    if mm.sum() < 5: print(" ang %4d..%4d  n %d" % (a0, a0 + 20, mm.sum())); continue
    print(" ang %4d..%4d  n %4d  r p2 %.2f p50 %.2f p98 %.2f   z p50 %.2f p95 %.2f" % (a0, a0 + 20, mm.sum(), np.percentile(r[mm], 2), np.percentile(r[mm], 50), np.percentile(r[mm], 98), np.percentile(z[mm], 50), np.percentile(z[mm], 95)))
for rr in np.arange(8, 16, 0.5):
    mm = (r >= rr) & (r < rr + 0.5) & (v < cv - 3)
    print(" r %.1f n %d z %s" % (rr, mm.sum(), ("%.2f" % np.percentile(z[mm], 90)) if mm.sum() else "-"))
