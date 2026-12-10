# Robust plane fits z = a + b*x + c*y (world) for roof faces; prints slope, aspect (direction of ascent).
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1016/src/_pts.npy")
OX, OY = 125.0, 197.0
def G(P, th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    X, Y = P[:, 0] - OX, P[:, 1] - OY
    return X * c + Y * s + OX, -X * s + Y * c + OY
def fit(name, u0, u1, v0, v1, z0, z1, th=0.0):
    U, V = G(P, th)
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (P[:, 2] > z0) & (P[:, 2] < z1)
    S = P[m]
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
    print(f"{name}: n={m.sum()} in={keep.sum()} mad={mad:.3f} slope={math.degrees(math.atan(g)):.1f}deg grad={g:.3f} ascent_dir={asp:.1f}  coef={a:.3f},{b:.4f},{c:.4f}")
    return coef
if __name__ == "__main__":
    fit("N main N", 124.0, 128.5, 200.2, 203.2, 14.3, 17.2)
    fit("N main E", 128.6, 131.2, 196.5, 202.0, 14.3, 17.2)
    fit("N main W", 121.3, 124.0, 196.8, 199.8, 14.3, 17.2)
    fit("N main S (E part)", 128.0, 131.0, 195.6, 198.5, 14.3, 17.2)
    fit("S wing W", 120.6, 123.8, 189.5, 195.5, 14.0, 16.0)
    fit("S wing E", 124.6, 128.3, 190.5, 195.0, 14.0, 16.0)
    fit("S wing S", 121.5, 127.5, 189.0, 191.0, 14.0, 16.0)
