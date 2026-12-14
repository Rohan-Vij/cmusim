# Robust plane fits z = a + b*x + c*y (world) for roof faces of 1030 Devonshire; prints slope, aspect, inliers.
# python fit.py  (windows are in grid G: rotated TH about O = (127, 142), u ~ x, v ~ y)
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1030/src/_pts.npy")
OX, OY = 127.0, 142.0
def G(P, th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    X, Y = P[:, 0] - OX, P[:, 1] - OY
    return X * c + Y * s + OX, -X * s + Y * c + OY
def fit(name, u0, u1, v0, v1, z0, z1, th=1.0, quiet=False):
    U, V = G(P, th)
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (P[:, 2] > z0) & (P[:, 2] < z1)
    S = np.c_[U[m], V[m], P[m, 2]]
    keep = np.ones(len(S), bool)
    for it in range(8):
        A = np.c_[np.ones(keep.sum()), S[keep, 0], S[keep, 1]]
        coef, *_ = np.linalg.lstsq(A, S[keep, 2], rcond=None)
        r = S[:, 2] - (coef[0] + coef[1] * S[:, 0] + coef[2] * S[:, 1])
        mad = np.median(np.abs(r[keep]))
        keep = np.abs(r) < max(3 * mad, 0.06)
    a, b, c = coef
    g = math.hypot(b, c)
    asp = math.degrees(math.atan2(c, b))
    K = S[keep]
    print(f"{name}: n={m.sum()} in={keep.sum()} mad={mad:.3f} slope={math.degrees(math.atan(g)):.1f}deg asc={asp:.1f} "
          f"z={a:.3f}{b:+.4f}u{c:+.4f}v  u[{K[:,0].min():.2f},{K[:,0].max():.2f}] v[{K[:,1].min():.2f},{K[:,1].max():.2f}] z[{K[:,2].min():.2f},{K[:,2].max():.2f}]")
    return coef
if __name__ == "__main__":
    for th in (0.0, 1.0, 2.0):
        print("th", th)
        fit("main W", 124.9, 127.4, 135.0, 150.6, 14.3, 17.6, th)
        fit("main E", 127.9, 132.5, 146.5, 150.6, 12.5, 17.6, th)
    fit("main E south", 127.9, 131.0, 134.5, 140.5, 14.0, 17.6)
    fit("main E north", 127.9, 132.5, 147.0, 150.4, 12.5, 17.6)
    fit("ridge band", 127.3, 127.9, 135.8, 150.3, 16.9, 17.7)
    fit("W gable S slope", 122.0, 125.0, 141.0, 143.9, 14.0, 17.2)
    fit("W gable N slope", 122.0, 125.0, 144.2, 147.2, 14.0, 17.2)
    fit("W gable ridge", 121.0, 127.0, 143.6, 144.4, 16.5, 17.4)
    fit("W wing S slope", 120.0, 124.6, 145.3, 147.3, 11.3, 14.0)
    fit("W wing N slope", 120.0, 124.6, 147.7, 150.0, 11.3, 14.0)
    fit("rear lean-to S", 122.5, 124.7, 135.3, 141.0, 11.7, 13.0)
    fit("garage E", 127.3, 130.0, 131.3, 134.0, 12.3, 14.8)
    fit("garage S low", 127.8, 130.6, 128.8, 130.8, 11.3, 12.6)
