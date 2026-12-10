# Robust plane fits z = a + b*u + c*v in grid G (TH about O = (124, 215)); prints slope, ascent direction, edges.
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1008/src/_pts.npy")
OX, OY = 124.0, 215.0
TH = 0.9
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
    S = fit("main S", 118.0, 127.6, 208.5, 212.6, 14.5, 17.8)
    N = fit("main N", 118.0, 127.6, 213.4, 216.4, 15.3, 17.8)
    R = fit("rear N shed", 118.0, 127.6, 217.2, 220.6, 15.3, 17.2)
    P_ = fit("porch E", 127.4, 130.0, 212.5, 217.5, 12.3, 13.8)
    for vv in (212.0, 213.0, 214.0):
        pass
    # ridge S/N
    v = (N[0] - S[0] + (N[1] - S[1]) * 123.0) / (S[2] - N[2])
    print("ridge v %.2f z %.2f" % (v, S[0] + S[1] * 123 + S[2] * v))
    v = (R[0] - N[0] + (R[1] - N[1]) * 123.0) / (N[2] - R[2])
    print("valley v %.2f z %.2f" % (v, N[0] + N[1] * 123 + N[2] * v))
