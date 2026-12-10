# Robust plane fits z = a + b*u + c*v in grid G (TH=0.9 deg about O=(160,165)); prints slope, aspect, implied angle.
import math, sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1021/src/_pts.npy")
OX, OY, TH = 160.0, 165.0, 0.9
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
X, Y = P[:, 0] - OX, P[:, 1] - OY
U = X * c_ + Y * s_ + OX; V = -X * s_ + Y * c_ + OY; Z = P[:, 2]
def fit(name, u0, u1, v0, v1, z0=0, z1=99, extra=None):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > z0) & (Z < z1)
    if extra is not None: m &= extra(U, V)
    S = np.c_[U[m], V[m], Z[m]]
    keep = np.ones(len(S), bool)
    for it in range(8):
        A = np.c_[np.ones(keep.sum()), S[keep, 0], S[keep, 1]]
        coef, *_ = np.linalg.lstsq(A, S[keep, 2], rcond=None)
        r = S[:, 2] - (coef[0] + coef[1] * S[:, 0] + coef[2] * S[:, 1])
        mad = np.median(np.abs(r[keep]))
        keep = np.abs(r) < max(3 * mad, 0.06)
    a, b, c = coef; g = math.hypot(b, c)
    asp = math.degrees(math.atan2(c, b))
    print(f"{name:12s} n={m.sum():4d} in={keep.sum():4d} mad={mad:.3f} slope={g:.3f} ({math.degrees(math.atan(g)):.1f}deg) ascent={asp:7.1f}  z={a:.3f} {b:+.4f}u {c:+.4f}v")
    Sk = S[keep]
    return coef, Sk
if __name__ == "__main__":
    R = {}
    R["mainW"] = fit("main W", 158.0, 161.6, 157.5, 169.5, 14.5, 18.2, lambda u, v: ((v < 160.2) | (v > 166.4)) & (u - 158 < v - 157.2) & (u - 158 < 169.5 - v))
    R["mainE"] = fit("main E", 162.6, 166.4, 157.5, 169.5, 14.5, 18.2, lambda u, v: (166.2 - u < v - 157.2 - .2) & (166.2 - u < 169.5 - v - .2))
    R["hipS"] = fit("hip S", 158.5, 166.0, 157.0, 161.0, 14.5, 18.2, lambda u, v: (v - 157.0 < u - 158.2 - .2) & (v - 157.0 < 166.2 - u - .2))
    R["hipN"] = fit("hip N", 158.5, 166.0, 165.5, 169.6, 14.5, 18.2, lambda u, v: (169.6 - v < u - 158.2 - .2) & (169.6 - v < 166.2 - u - .2))
    R["pedS"] = fit("ped S", 157.0, 159.8, 160.5, 163.1, 15.0, 17.0)
    R["pedN"] = fit("ped N", 157.0, 159.8, 163.5, 166.2, 15.0, 17.0)
    R["wingS"] = fit("wing S", 167.0, 176.0, 160.0, 163.1, 12.8, 16.2, lambda u, v: (u < 172.2) | (u > 174.6))
    R["wingN"] = fit("wing N", 166.5, 176.0, 163.6, 167.0, 12.8, 16.2, lambda u, v: (u > 171.0))
    R["addE"] = fit("add E", 176.2, 178.8, 162.3, 165.6, 12.3, 13.3)
    R["dormN"] = fit("dormer N", 167.2, 170.8, 165.0, 166.6, 14.6, 15.3)
    import pickle; pickle.dump({k: v[0] for k, v in R.items()}, open("_fit.pkl", "wb"))
