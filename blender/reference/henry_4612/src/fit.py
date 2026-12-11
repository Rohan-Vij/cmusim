# Least-squares roof planes for 4612 Henry St (grid G, h above 6.60). Prints h = a + b u + c v per region.
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4612/src/_pts.npy")
u, v, h = P.T
chim = ((u > 3.3) & (u < 4.8) & (v > 4.4) & (v < 5.9)) | ((u > 1.3) & (u < 2.7) & (v > 10.8) & (v < 12.6))
def fit(name, k):
    A = np.c_[np.ones(k.sum()), u[k], v[k]]
    co, *_ = np.linalg.lstsq(A, h[k], rcond=None)
    r = h[k] - A @ co
    print(name, "n", k.sum(), "h = %.3f + %.4f u + %.4f v" % tuple(co), "med|r| %.3f p90|r| %.3f" % (np.median(abs(r)), np.percentile(abs(r), 90)))
    return co
S = fit("main S slope", (u > 1.4) & (u < 9.5) & (v > 4.8) & (v < 9.6) & ~chim)
N = fit("main N slope", (u > 1.4) & (u < 9.5) & (v > 10.4) & (v < 14.6) & (h > 6.5) & ~chim)
# ridge line: where the two planes meet at u = 5
for uu in (1.5, 5.0, 9.5):
    vr = (N[0] - S[0] + (N[1] - S[1]) * uu) / (S[2] - N[2])
    print("ridge at u %.1f: v %.3f h %.3f" % (uu, vr, S[0] + S[1] * uu + S[2] * vr))
for vv in (4.5, 15.3):
    for uu in (1.5, 9.5):
        co = S if vv < 10 else N
        print("eave v %.1f u %.1f h %.3f" % (vv, uu, co[0] + co[1] * uu + co[2] * vv))
W = fit("rear W rise", (u > 1.6) & (u < 3.9) & (v > 0) & (v < 4.2))
E = fit("rear E slope", (u > 5.1) & (u < 9.5) & (v > 0) & (v < 4.2))
L = fit("rear W lean-to", (u > -0.5) & (u < 1.3) & (v > 0) & (v < 4.2))
