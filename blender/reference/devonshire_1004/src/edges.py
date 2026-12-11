# Roof planes in grid G (TH=0.9 about O=(122.5,233)): z = a + b u + c v (robust), plus edge percentiles of the inliers.
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1004/src/_pts.npy")
OX, OY, TH = 122.5, 233.0, 0.9
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = (P[:, 0] - OX) * c_ + (P[:, 1] - OY) * s_ + OX
V = -(P[:, 0] - OX) * s_ + (P[:, 1] - OY) * c_ + OY
Z = P[:, 2]
def plane_inliers(u0, u1, v0, v1, z0, z1, tol=0.10):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > z0) & (Z < z1)
    A = np.c_[np.ones(m.sum()), U[m], V[m]]
    keep = np.ones(m.sum(), bool)
    for _ in range(10):
        coef, *_ = np.linalg.lstsq(A[keep], Z[m][keep], rcond=None)
        r = Z[m] - A @ coef
        keep = np.abs(r) < tol
    return coef, U[m][keep], V[m][keep], Z[m][keep]
def rep(name, *box):
    coef, u, v, z = plane_inliers(*box)
    g = math.hypot(coef[1], coef[2])
    print(f"{name}: z = {coef[0]:.3f} + {coef[1]:.4f} u + {coef[2]:.4f} v  n={len(u)} slope {math.degrees(math.atan(g)):.1f}deg")
    for q in (0.5, 2, 98, 99.5):
        print(f"   p{q}: u {np.percentile(u, q):.2f} v {np.percentile(v, q):.2f} z {np.percentile(z, q):.2f}")
    return coef
if __name__ == "__main__":
    rep("S block S slope", 118.3, 126.8, 225.5, 229.8, 13.5, 16.6)
    rep("S block N slope E", 123.0, 127.0, 230.4, 234.5, 13.5, 16.6)
    rep("S block N slope W", 118.3, 120.5, 230.4, 232.6, 13.5, 16.6)
    rep("N wing W slope", 117.5, 121.2, 233.0, 237.8, 13.5, 16.2)
    rep("N wing E slope", 121.8, 125.6, 234.6, 237.8, 13.5, 16.2)
    rep("Entry S slope", 127.2, 129.0, 229.5, 231.9, 11.0, 14.3)
    rep("Entry N slope", 127.2, 129.0, 232.2, 234.5, 11.0, 14.3)
    rep("Low roof NE", 125.3, 127.5, 234.2, 236.0, 11.0, 12.9)
