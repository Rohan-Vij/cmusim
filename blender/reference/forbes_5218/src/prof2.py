# Roof-plane fits for 5218 Forbes Ave from src/_pts.npy (grid G, h above 20.45). Robust lstsq (2 passes, drop |res|>0.25).
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_5218/src/_pts.npy")
u, v, h = P.T


def fit(name, m, cols="uv"):
    A = np.c_[np.ones(m.sum())] if not cols else np.c_[np.ones(m.sum()), *[{"u": u, "v": v}[c][m] for c in cols]]
    z = h[m]
    keep = np.ones(len(z), bool)
    for _ in range(3):
        c, *_ = np.linalg.lstsq(A[keep], z[keep], rcond=None)
        r = z - A @ c
        keep = np.abs(r) < max(0.25, 2.5 * np.median(np.abs(r[keep])))
    print("%-14s h = %s   n %d/%d  med|res| %.3f" % (name, " + ".join("%.4f%s" % (a, b) for a, b in zip(c, ["", *cols])), keep.sum(), len(z), np.median(np.abs(r[keep]))))
    return c


side = ((u > -0.4) & (u < 0.9)) | ((u > 6.6) & (u < 8.0))
mid = (u > 1.6) & (u < 5.6)
fit("rear slope", side & (v > 0.9) & (v < 7.0) & (h > 6.4), "uv")
fit("front slope", side & (v > 8.2) & (v < 14.8) & (h > 6.4) & (h < 11), "uv")
fit("rear dormer", mid & (v > 0.6) & (v < 5.2) & (h > 8.5), "uv")
fit("front dormer", mid & (v > 9.6) & (v < 14.0) & (h > 8.5) & (h < 10.6), "uv")
fit("rear deck", (u > 2.2) & (u < 5.4) & (v > -0.9) & (v < 0.3) & (h > 6.2) & (h < 7.2), "uv")
fit("porch roof", (u > 0.6) & (u < 5.8) & (v > 14.95) & (v < 16.6) & (h > 5.0) & (h < 6.6), "uv")
fit("porch deck", (u > 0.6) & (u < 5.8) & (v > 14.4) & (v < 16.6) & (h > 3.5) & (h < 4.1), "uv")
fit("ridge band", (u > -0.3) & (u < 8.0) & (v > 7.2) & (v < 7.9) & (h > 10.5) & (h < 11.4), "u")
print("-- dormer side edges: per v strip, u where h rises > 0.5 above the side-slope (W/E)")
for v0 in np.arange(0.5, 14.5, 0.5):
    s = (v >= v0) & (v < v0 + 0.5) & (u > -0.4) & (u < 8.1) & (h > 6.4)
    if not s.any():
        continue
    hs = h[s]; us = u[s]
    base = np.percentile(hs[(us < 0.6) | (us > 7.0)], 50) if ((us < 0.6) | (us > 7.0)).any() else np.nan
    hi = s & (h > base + 0.5)
    print("v %5.1f side p50 %.2f  hi u %s" % (v0, base, ("%.2f..%.2f" % (u[hi].min(), u[hi].max())) if hi.any() else "-"))
print("-- chimney pts (h > 11.0, u > 5.5 or u < 1.5)")
c = (h > 11.0) & (u > -1) & (u < 9) & (v > 0) & (v < 15) & ((u > 5.5) | (u < 1.5))
for a, b, z in sorted(zip(u[c], v[c], h[c]), key=lambda t: t[1]):
    print("  u %.2f v %.2f h %.2f" % (a, b, z))
