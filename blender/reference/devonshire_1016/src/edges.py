# Roof planes in grid G (TH=0.9 about O=(125,197)): z = a + b u + c v, plus edge percentiles of the inliers.
import math
import numpy as np
from fit import P, G
TH = 0.9
U, V = G(P, TH)
Z = P[:, 2]
def plane_inliers(u0, u1, v0, v1, z0, z1, tol=0.10):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > z0) & (Z < z1)
    A = np.c_[np.ones(m.sum()), U[m], V[m]]
    keep = np.ones(m.sum(), bool)
    for _ in range(8):
        coef, *_ = np.linalg.lstsq(A[keep], Z[m][keep], rcond=None)
        r = Z[m] - A @ coef
        keep = np.abs(r) < tol
    return coef, U[m][keep], V[m][keep], Z[m][keep]
def rep(name, *box):
    coef, u, v, z = plane_inliers(*box)
    print(f"{name}: z = {coef[0]:.3f} + {coef[1]:.4f} u + {coef[2]:.4f} v  n={len(u)}")
    for q in (0.5, 2, 98, 99.5):
        print(f"   p{q}: u {np.percentile(u, q):.2f} v {np.percentile(v, q):.2f} z {np.percentile(z, q):.2f}")
    return coef
if __name__ == "__main__":
    N = rep("N main N", 123.0, 129.5, 200.0, 204.0, 14.0, 17.3)
    E = rep("N main E", 128.5, 132.0, 196.5, 202.0, 14.0, 17.3)
    W = rep("N main W", 120.5, 124.0, 196.8, 200.0, 14.0, 17.3)
    S = rep("N main S (E part)", 128.0, 131.5, 195.0, 198.5, 14.0, 17.3)
    SW = rep("S wing W", 120.0, 123.8, 189.5, 195.5, 14.0, 16.0)
    SE = rep("S wing E", 124.6, 129.0, 190.5, 195.0, 14.0, 16.0)
    SS = rep("S wing S", 121.5, 127.5, 188.5, 191.0, 14.0, 16.0)
