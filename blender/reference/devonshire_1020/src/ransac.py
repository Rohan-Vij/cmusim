# Sequential RANSAC roof-plane finder over grid G (TH 0.9 about O=(125,180)). Prints planes z = a + b u + c v,
# slope, ascent direction, inlier count and the u/v extents of each plane's inliers.
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1020/src/_pts.npy")
OX, OY, TH = 125.0, 180.0, 0.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
X, Y = P[:, 0] - OX, P[:, 1] - OY
U = X * c + Y * s + OX; V = -X * s + Y * c + OY; Z = P[:, 2]
u0, u1, v0, v1, z0, z1 = map(float, sys.argv[1:7]) if len(sys.argv) > 6 else (117, 133, 168, 189, 10.5, 22)
m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > z0) & (Z < z1)
pts = np.c_[U[m], V[m], Z[m]]
rng = np.random.default_rng(1)
tol = 0.08
for k in range(14):
    if len(pts) < 30: break
    best = None
    for it in range(3000):
        i = rng.choice(len(pts), 3, replace=False)
        A = np.c_[np.ones(3), pts[i, 0], pts[i, 1]]
        try: coef = np.linalg.solve(A, pts[i, 2])
        except np.linalg.LinAlgError: continue
        if math.hypot(coef[1], coef[2]) > 2.0: continue
        r = np.abs(pts[:, 2] - (coef[0] + coef[1] * pts[:, 0] + coef[2] * pts[:, 1]))
        inl = r < tol
        # spatial compactness: keep the largest connected-ish cluster by limiting to points near the median
        n = inl.sum()
        if best is None or n > best[0]: best = (n, coef, inl)
    n, coef, inl = best
    A = np.c_[np.ones(n), pts[inl, 0], pts[inl, 1]]
    coef, *_ = np.linalg.lstsq(A, pts[inl, 2], rcond=None)
    r = np.abs(pts[:, 2] - (A[:1] @ coef if False else coef[0] + coef[1] * pts[:, 0] + coef[2] * pts[:, 1]))
    inl = r < tol
    q = pts[inl]
    g = math.hypot(coef[1], coef[2])
    print(f"plane {k}: n={inl.sum()} z={coef[0]:.3f}+{coef[1]:.4f}u+{coef[2]:.4f}v slope={math.degrees(math.atan(g)):.1f} "
          f"asc={math.degrees(math.atan2(coef[2], coef[1])):.0f}  u {np.percentile(q[:,0],1):.2f}-{np.percentile(q[:,0],99):.2f} "
          f"v {np.percentile(q[:,1],1):.2f}-{np.percentile(q[:,1],99):.2f} z {q[:,2].min():.2f}-{q[:,2].max():.2f}")
    pts = pts[~inl]
