# Edge extents of roof planes in grid G (TH=1.1 about O): low/high percentiles of u and v of the inliers.
import math
import numpy as np
from fit import P, G
TH = 1.1
U, V = G(P, TH)
Z = P[:, 2]
def plane_inliers(u0, u1, v0, v1, z0, z1, tol=0.12):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > z0) & (Z < z1)
    A = np.c_[np.ones(m.sum()), U[m], V[m]]
    keep = np.ones(m.sum(), bool)
    for _ in range(6):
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
W = rep("main W", 122.5, 127.6, 154.0, 166.5, 13.8, 17.9)
E = rep("main E", 127.9, 132.6, 158.9, 166.5, 13.8, 17.9)
Es = rep("main E S", 127.9, 132.6, 153.8, 156.0, 13.8, 17.9)
R = rep("rear S", 116.0, 123.4, 160.8, 164.4, 13.8, 15.4)
N = rep("rear N", 116.0, 124.8, 165.0, 169.0, 11.4, 14.6)
NWW = rep("wing W", 125.5, 128.5, 165.9, 169.5, 11.4, 14.2)
NWE = rep("wing E", 128.7, 131.6, 165.9, 169.5, 11.4, 14.2)
CG_S = rep("xgable S", 129.4, 132.0, 155.0, 157.1, 15.0, 16.9)
CG_N = rep("xgable N", 129.4, 132.0, 157.5, 159.5, 14.8, 16.9)
CW = rep("canopy W", 121.8, 123.6, 157.0, 160.4, 11.6, 12.9)
CS = rep("canopy S", 116.5, 123.6, 159.9, 161.3, 11.6, 12.9)
# ridge of the main roof
du = W[1] - E[1]
for v in (155.0, 160.0, 165.0):
    u = (E[0] - W[0] + (E[2] - W[2]) * v) / du
    print("ridge v", v, "u %.2f z %.2f" % (u, W[0] + W[1] * u + W[2] * v))
