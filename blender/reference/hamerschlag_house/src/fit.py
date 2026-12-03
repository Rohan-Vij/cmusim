"""Hamerschlag House edge / level fits on raw lidar points in frame G (TH from env, default 29.4). Run from blender/reference/hamerschlag_house..
  edge v|u lo hi a0 a1 zlo zhi side   -> along the other axis, in strips of 1 m from lo..hi, the extreme (min if side=lo,
                                        max if side=hi) coordinate of points with zlo<z<zhi inside a0..a1, + median
  level u0 u1 v0 v1                   -> z percentiles of points in the box
"""
import math, sys
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(__import__("os").environ.get("TH", "29.4"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
a = sys.argv[1:]
if a[0] == "edge":
    ax = a[1]; lo, hi, a0, a1, zlo, zhi = map(float, a[2:8]); side = a[8]
    A, B = (U, V) if ax == "u" else (V, U)   # ax = the coordinate we scan along (strips), B = measured
    res = []
    for t in np.arange(lo, hi, 1.0):
        k = (A >= t) & (A < t + 1) & (B >= a0) & (B <= a1) & (Z > zlo) & (Z < zhi)
        if k.sum() < 2:
            print("%7.1f   -" % t); continue
        b = np.sort(B[k])
        e = b[0] if side == "lo" else b[-1]
        e2 = b[min(2, len(b) - 1)] if side == "lo" else b[max(-3, -len(b))]
        res.append(e2)
        print("%7.1f  %8.2f  (3rd %8.2f) n %d" % (t, e, e2, k.sum()))
    if res:
        print("median 3rd-extreme %.2f" % np.median(res))
elif a[0] == "level":
    u0, u1, v0, v1 = map(float, a[1:5])
    k = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
    z = Z[k]
    print("n", k.sum(), "pct 5/25/50/75/95", np.percentile(z, [5, 25, 50, 75, 95]).round(2) if len(z) else "-")
