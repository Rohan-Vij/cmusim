"""Circle fit (Cohon grid frame) to the outer boundary of a roof level.
`python circfit.py u0 u1 v0 v1 zmin zmax` -> centre, radius from an algebraic fit to the outermost points per 5-deg sector."""
import math, sys
from pathlib import Path
import numpy as np
TH = -16.2
P = np.load(Path(__file__).resolve().parent / "_pts.npy").astype(float)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, z0, z1 = map(float, sys.argv[1:7])
m = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1) & (Z >= z0) & (Z <= z1)
u, v = U[m], V[m]
cu, cv = u.mean(), v.mean()
for it in range(3):
    ang = np.degrees(np.arctan2(v - cv, u - cu)); rr = np.hypot(u - cu, v - cv)
    bu, bv = [], []
    for a in range(-180, 180, 5):
        k = (ang >= a) & (ang < a + 5)
        if k.sum() >= 3:
            i = np.argsort(rr[k])[-3:]
            bu += list(u[k][i]); bv += list(v[k][i])
    bu, bv = np.array(bu), np.array(bv)
    A = np.c_[bu, bv, np.ones(len(bu))]
    sol, *_ = np.linalg.lstsq(A, bu ** 2 + bv ** 2, rcond=None)
    cu, cv = sol[0] / 2, sol[1] / 2
    R = math.sqrt(sol[2] + cu ** 2 + cv ** 2)
print("n %d  centre u %.2f v %.2f  r_outer %.2f  r_median_pts %.2f  z p50/p90 %.2f %.2f" % (m.sum(), cu, cv, R, np.median(np.hypot(u - cu, v - cv)), np.percentile(Z[m], 50), np.percentile(Z[m], 90)))
