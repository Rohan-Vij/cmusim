# Cross-section profiles of the lidar in frame P (TH 43 deg).
# usage: prof.py u0 u1 v0 v1 across(u|v) bin [q]   -> for each bin across: n, p50, p90, max of z
#        along the other axis inside the rectangle
import sys, math
import numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1]
P = np.load(D / "src" / "_pts.npy")
TH = math.radians(43.0); c, s = math.cos(TH), math.sin(TH)
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
u0, u1, v0, v1 = map(float, sys.argv[1:5]); ax = sys.argv[5]; b = float(sys.argv[6])
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
a = (u if ax == "u" else v)[m]; zz = z[m]
lo, hi = (u0, u1) if ax == "u" else (v0, v1)
k = 0
while lo + k * b < hi:
    sel = (a >= lo + k * b) & (a < lo + (k + 1) * b)
    if sel.sum():
        q = np.percentile(zz[sel], [10, 50, 90]); print(f"{ax} {lo + (k + .5) * b:8.2f} n{sel.sum():5d}  p10 {q[0]:6.2f} p50 {q[1]:6.2f} p90 {q[2]:6.2f} max {zz[sel].max():6.2f}")
    else:
        print(f"{ax} {lo + (k + .5) * b:8.2f} -")
    k += 1
