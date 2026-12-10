# Robust plane fits z = a + b*x + c*y (world) for roof faces; prints slope, aspect and implied grid angle.
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1026/src/_pts.npy")
OX, OY = 124.0, 160.0
def G(P, th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    X, Y = P[:, 0] - OX, P[:, 1] - OY
    return X * c + Y * s + OX, -X * s + Y * c + OY
def fit(name, u0, u1, v0, v1, z0, z1, th=0.9):
    U, V = G(P, th)
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (P[:, 2] > z0) & (P[:, 2] < z1)
    S = P[m]
    keep = np.ones(len(S), bool)
    for it in range(6):
        A = np.c_[np.ones(keep.sum()), S[keep, 0], S[keep, 1]]
        coef, *_ = np.linalg.lstsq(A, S[keep, 2], rcond=None)
        r = S[:, 2] - (coef[0] + coef[1] * S[:, 0] + coef[2] * S[:, 1])
        mad = np.median(np.abs(r[keep]))
        keep = np.abs(r) < max(3 * mad, 0.06)
    a, b, c = coef
    g = math.hypot(b, c)
    asp = math.degrees(math.atan2(c, b))   # direction of steepest ascent
    print(f"{name}: n={m.sum()} in={keep.sum()} mad={mad:.3f} slope={math.degrees(math.atan(g)):.1f}deg ascent_dir={asp:.1f}  coef={a:.3f},{b:.4f},{c:.4f}")
    return coef
if __name__ == "__main__":
    fit("main W", 123.6, 127.2, 155.0, 165.3, 14.0, 17.8)
    fit("main E", 128.0, 131.6, 159.6, 165.3, 14.0, 17.8)
    fit("main E south", 128.0, 131.0, 154.6, 156.2, 14.0, 17.8)
    fit("rear S part", 117.2, 123.2, 161.4, 164.0, 14.0, 15.5)
    fit("rear N slope", 117.5, 123.0, 165.0, 168.2, 11.5, 14.6)
    fit("wing N W", 126.0, 128.3, 166.3, 168.8, 11.5, 14.0)
    fit("wing N E", 128.8, 131.2, 166.3, 167.3, 11.5, 14.0)
