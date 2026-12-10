"""Robust plane fits in frame G (TH=-23). python planes.py u0 u1 v0 v1 zlo zhi  -> z = a + bu*u + bv*v (RANSAC) and extents of inliers"""
import sys, math, numpy as np
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = -23.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1, zlo, zhi = map(float, sys.argv[1:7])
k = (U >= u0) & (U < u1) & (V >= v0) & (V < v1) & (Z > zlo) & (Z < zhi)
A = np.c_[np.ones(k.sum()), U[k], V[k]]; z = Z[k]
rng = np.random.default_rng(1); best = None
for it in range(3000):
    i = rng.choice(len(z), 3, replace=False)
    try: p = np.linalg.solve(A[i], z[i])
    except np.linalg.LinAlgError: continue
    inl = np.abs(A @ p - z) < 0.15
    if best is None or inl.sum() > best[1].sum(): best = (p, inl)
p, inl = best
p = np.linalg.lstsq(A[inl], z[inl], rcond=None)[0]
inl = np.abs(A @ p - z) < 0.15
print("n", len(z), "inliers", inl.sum(), "z = %.3f + %.4f u + %.4f v" % tuple(p), "slope deg u %.1f v %.1f" % (math.degrees(math.atan(p[1])), math.degrees(math.atan(p[2]))))
uu, vv = A[inl, 1], A[inl, 2]
print("inlier u %.2f..%.2f (p2 %.2f p98 %.2f)  v %.2f..%.2f (p2 %.2f p98 %.2f)  z %.2f..%.2f" % (uu.min(), uu.max(), *np.percentile(uu, [2, 98]), vv.min(), vv.max(), *np.percentile(vv, [2, 98]), z[inl].min(), z[inl].max()))
