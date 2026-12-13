# Robust plane fit in grid G (TH 0.9 about O=(125,180)): python fit.py u0 u1 v0 v1 z0 z1 -> z = a + b u + c v, edges.
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1020/src/_pts.npy")
OX, OY, TH = 125.0, 180.0, 0.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
X, Y = P[:, 0] - OX, P[:, 1] - OY
U = X * c + Y * s + OX; V = -X * s + Y * c + OY; Z = P[:, 2]
def fit(u0, u1, v0, v1, z0, z1, tol=0.08, quiet=False):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > z0) & (Z < z1)
    A = np.c_[np.ones(m.sum()), U[m], V[m]]
    keep = np.ones(m.sum(), bool)
    for _ in range(10):
        coef, *_ = np.linalg.lstsq(A[keep], Z[m][keep], rcond=None)
        r = Z[m] - A @ coef
        mad = np.median(np.abs(r[keep]))
        keep = np.abs(r) < max(3 * mad, tol)
    u, v, z = U[m][keep], V[m][keep], Z[m][keep]
    g = math.hypot(coef[1], coef[2])
    if not quiet:
        print(f"[{u0},{u1}]x[{v0},{v1}] n={m.sum()} in={keep.sum()} mad={mad:.3f}: z = {coef[0]:.3f} + {coef[1]:.4f} u + {coef[2]:.4f} v"
              f"  slope {math.degrees(math.atan(g)):.1f} asc {math.degrees(math.atan2(coef[2], coef[1])):.0f}"
              f"  u {np.percentile(u,1):.2f}-{np.percentile(u,99):.2f} v {np.percentile(v,1):.2f}-{np.percentile(v,99):.2f} z {z.min():.2f}-{z.max():.2f}")
    return coef
if __name__ == "__main__":
    fit(*map(float, sys.argv[1:7]))
