# Robust roof-plane fits and edge extents for 5216 Forbes (grid G, h above 19.76). Prints the numbers massing.py uses.
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_5216/src/_pts.npy"); u, v, h = P.T
def fit(name, m, cols):
    A = np.c_[[np.ones(m.sum())] + [ {"u": u, "v": v}[c][m] for c in cols]].T if False else np.column_stack([np.ones(m.sum())] + [{"u": u, "v": v}[c][m] for c in cols])
    y = h[m]; keep = np.ones(len(y), bool)
    for _ in range(6):
        x, *_ = np.linalg.lstsq(A[keep], y[keep], rcond=None)
        r = y - A @ x; s = max(np.median(np.abs(r[keep])) * 3, 0.06); keep = np.abs(r) < s
    print("%-14s h = %.3f %s  n %d/%d  med|res| %.3f" % (name, x[0], " ".join("%+.4f%s" % (a, c) for a, c in zip(x[1:], cols)), keep.sum(), len(y), np.median(np.abs(r[keep]))))
    return x
W = fit("main W slope", (u > 0.4) & (u < 4.1) & (v > -0.8) & (v < 6.3) & (h > 6.2), ["u", "v"])
E = fit("main E slope", (u > 4.9) & (u < 8.0) & (v > -0.8) & (v < 6.3) & (h > 6.2) & ~((v > 2.3) & (v < 4.2) & (u > 7.5)), ["u", "v"])
uR = (E[0] - W[0]) / (W[1] - E[1]); print("ridge u %.2f h %.2f" % (uR, W[0] + W[1] * uR + W[2] * 2.7))
S = fit("wing S slope", (u > 9.6) & (u < 12.8) & (v > 0.2) & (v < 2.9) & (h > 3.5), ["v", "u"])
N = fit("wing N slope", (u > 9.6) & (u < 12.8) & (v > 3.6) & (v < 6.4) & (h > 3.5), ["v", "u"])
vR = (N[0] - S[0]) / (S[1] - N[1]); print("wing ridge v %.2f h %.2f" % (vR, S[0] + S[1] * vR + S[2] * 11))
pent = fit("W pent", (u > -0.4) & (u < 0.75) & (h < 5.0) & (h > 3.5) & (v > -1.2) & (v < 7), ["u"])
# extents
def ext(name, m, col, q):
    a = {"u": u, "v": v}[col][m]; print("%-28s n %3d  %s p2 %.2f p50 %.2f p98 %.2f min %.2f max %.2f" % (name, len(a), col, *np.percentile(a, [2, 50, 98]), a.min(), a.max()))
ext("main roof S rake (v min)", (u > 1) & (u < 8) & (v < 0) & (h > 6.2), "v", 0)
ext("main roof N rake (v max)", (u > 1) & (u < 8) & (v > 5) & (h > 6.2), "v", 0)
ext("main roof W eave (u min)", (v > -1) & (v < 6.5) & (u < 2) & (h > 6.2), "u", 0)
ext("S wall face pts (v)", (u > 1) & (u < 8) & (v < -0.7) & (h < 5.8) & (h > 1), "v", 0)
ext("N wall face pts (v)", (u > 1) & (u < 8) & (v > 6.3) & (h < 5.8) & (h > 1), "v", 0)
ext("wing N wall face pts", (u > 9) & (u < 13) & (v > 6) & (h < 3.7) & (h > 0.5), "v", 0)
ext("wing S wall face pts", (u > 9.6) & (u < 13) & (v < 1) & (h < 3.5) & (h > 0.5), "v", 0)
ext("wing S eave (v min, h>3.6)", (u > 9.6) & (u < 13) & (v < 1) & (h > 3.6), "v", 0)
ext("wing N eave (v max, h>3.6)", (u > 9.6) & (u < 13) & (v > 5.5) & (h > 3.6), "v", 0)
ext("wing E rake (u max, h>3.7)", (v > -0.2) & (v < 6.6) & (u > 12) & (h > 3.7), "u", 0)
ext("wing E wall face (u)", (v > 0) & (v < 6.5) & (u > 12.5) & (u < 14) & (h < 3.7) & (h > 0.6), "u", 0)
k = (u > 7.8) & (u < 9.6) & (v > 1.5) & (v < 4.5) & (h > 7.0)
print("chimney pts", k.sum(), "u %.2f..%.2f v %.2f..%.2f h p50 %.2f max %.2f" % (u[k].min(), u[k].max(), v[k].min(), v[k].max(), np.median(h[k]), h[k].max()))
k = (u > 8.0) & (u < 10.5) & (v > -1.7) & (v < -0.1) & (h > 3.0) & (h < 5.0)
print("SE hood pts", k.sum()); [print("   %.2f %.2f %.2f" % t) for t in sorted(zip(u[k], v[k], h[k]))]

# symmetric wing gable: h = a + b*u - k*|v - vr| (grid search vr, lstsq a, b, k)
m = (u > 9.4) & (u < 13.0) & (v > -0.2) & (v < 6.6) & (h > 3.7)
best = None
for vr in np.arange(3.0, 3.8, 0.01):
    A = np.column_stack([np.ones(m.sum()), u[m], -np.abs(v[m] - vr)]); y = h[m]; keep = np.ones(len(y), bool)
    for _ in range(5):
        x, *_ = np.linalg.lstsq(A[keep], y[keep], rcond=None); r = y - A @ x; keep = np.abs(r) < max(3 * np.median(np.abs(r[keep])), 0.06)
    s = np.median(np.abs(r[keep]))
    if best is None or s < best[0]: best = (s, vr, x, keep.sum(), len(y))
s, vr, x, nk, n = best
print("wing symmetric: ridge v %.2f  h = %.3f %+.4fu - %.4f|v-vr|  n %d/%d med %.3f  (ridge h u8 %.2f u13.4 %.2f)" % (vr, x[0], x[1], x[2], nk, n, s, x[0] + 8 * x[1], x[0] + 13.4 * x[1]))
hood = fit("SE hood", (u > 8.0) & (u < 9.8) & (v > -1.6) & (v < 0.0) & (h > 3.7) & (h < 4.8), ["u", "v"])
