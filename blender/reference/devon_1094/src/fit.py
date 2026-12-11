# Robust plane fits z = a + b*u + c*v in grid G (TH about O = (380, 22.7)); prints slope, ascent direction, edges.
# Plain python on src/_pts.npy (the REF lidar points).
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devon_1094/src/_pts.npy")
OX, OY = 380.0, 22.7
TH = float(sys.argv[1]) if len(sys.argv) > 1 else -23.55
def G(P, th=TH):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    X, Y = P[:, 0] - OX, P[:, 1] - OY
    return X * c + Y * s + OX, -X * s + Y * c + OY
U, V = G(P)
Z = P[:, 2]
def fit(name, u0, u1, v0, v1, z0, z1, tol=0.10, quiet=False):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > z0) & (Z < z1)
    A = np.c_[np.ones(m.sum()), U[m], V[m]]
    keep = np.ones(m.sum(), bool)
    for _ in range(8):
        coef, *_ = np.linalg.lstsq(A[keep], Z[m][keep], rcond=None)
        r = Z[m] - A @ coef
        keep = np.abs(r) < tol
    a, b, c = coef
    g = math.hypot(b, c)
    asp = math.degrees(math.atan2(c, b))
    u, v, z = U[m][keep], V[m][keep], Z[m][keep]
    mad = np.median(np.abs(r[keep]))
    if not quiet:
        print(f"{name}: z = {a:.3f} + {b:.4f} u + {c:.4f} v  n={m.sum()} in={keep.sum()} mad={mad:.3f} "
              f"slope={math.degrees(math.atan(g)):.1f}deg ({g:.3f}) ascent={asp:.1f}")
        for q in (0.5, 2, 98, 99.5):
            print(f"   p{q}: u {np.percentile(u, q):.2f} v {np.percentile(v, q):.2f} z {np.percentile(z, q):.2f}")
    return coef
if __name__ == "__main__":
    E = fit("hip E (front)", 383.4, 386.6, 18.5, 25.5, 36.0, 38.6)
    W = fit("hip W (rear)", 373.0, 376.6, 18.0, 21.0, 36.0, 38.6)
    W2 = fit("hip W (rear, N part)", 373.0, 376.6, 23.6, 26.0, 36.0, 38.6)
    S = fit("hip S", 376.0, 384.0, 14.8, 18.0, 36.0, 38.5)
    N = fit("hip N", 376.5, 381.0, 25.6, 29.3, 36.0, 38.5)
    T = fit("top deck", 377.6, 382.6, 18.6, 25.4, 38.2, 39.0, tol=0.08)
    GR = fit("garage S", 371.5, 378.6, 29.4, 31.9, 33.3, 36.2)
    GN = fit("garage N", 371.5, 378.6, 32.2, 35.0, 33.0, 36.2)
    PO = fit("portico", 386.5, 388.3, 20.0, 24.8, 33.5, 34.8)
