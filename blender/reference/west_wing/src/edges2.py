"""edge finder in grid G (TH env): for a set of scanlines report first/last coordinate of points in two z bands
usage: edges2.py axis(c=fixed u -> scan v | fixed v -> scan u) c0 c1 step a0 a1 side(min|max)"""
import sys, math, os, numpy as np
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(os.environ.get("TH", -15.6)); c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
ax, c0, c1, st, a0, a1, side = sys.argv[1], *map(float, sys.argv[2:7]), sys.argv[7]
B, A = (U, V) if ax == "u" else (V, U)
bands = [(32.6, 36.0), (29.9, 31.3), (20.0, 29.0)]
for cc in np.arange(c0, c1 + 1e-9, st):
    out = []
    for lo, hi in bands:
        m = (np.abs(B - cc) < st / 2) & (A >= a0) & (A <= a1) & (Z > lo) & (Z < hi)
        if m.sum() < 2: out.append("   -   "); continue
        q = np.percentile(A[m], 1 if side == "min" else 99)
        out.append("%7.2f" % q)
    print("%s=%6.1f  roof %s ledge %s wall %s" % (ax, cc, *out))
