# Least-squares/RANSAC roof planes in the building grid. python planes.py TH u0 u1 v0 v1 [zmin zmax]
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/spirit_house/src/_pts.npy")
TH = float(sys.argv[1]); u0, u1, v0, v1 = map(float, sys.argv[2:6])
zmin, zmax = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (-1e9, 1e9)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > zmin) & (Z < zmax)
u, v, z = U[m], V[m], Z[m]
rng = np.random.default_rng(1)
best = None
A = np.c_[np.ones_like(u), u, v]
for _ in range(800):
    k = rng.choice(len(u), 3, replace=False)
    try: co = np.linalg.solve(A[k], z[k])
    except np.linalg.LinAlgError: continue
    inl = np.abs(A @ co - z) < 0.08
    if best is None or inl.sum() > best.sum(): best = inl
co, *_ = np.linalg.lstsq(A[best], z[best], rcond=None)
r = z[best] - A[best] @ co
print(f"n {len(u)} inliers {best.sum()}  z = {co[0]:.3f} + {co[1]:.4f} u + {co[2]:.4f} v  slope {math.degrees(math.atan(math.hypot(co[1], co[2]))):.1f} deg  mad {np.median(np.abs(r)):.3f}")
print(f"inlier u {u[best].min():.2f}..{u[best].max():.2f}  v {v[best].min():.2f}..{v[best].max():.2f}  z {z[best].min():.2f}..{z[best].max():.2f}")
