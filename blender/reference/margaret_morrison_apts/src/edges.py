"""Per-strip roof-edge extremes and wall-face histograms (TH env, default 28.5).
edges.py u|v  lo hi step zmin zmax a0 a1   -> for strips along the other axis, extremes of the given axis"""
import numpy as np, math, sys, os
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(os.environ.get("TH", "28.5")); c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
ax = sys.argv[1]; lo, hi, st, zmin, zmax, a0, a1 = map(float, sys.argv[2:9])
A, B = (U, V) if ax == "u" else (V, U)   # A = measured axis, B = strip axis
for b in np.arange(lo, hi, st):
    k = (B >= b) & (B < b + st) & (Z >= zmin) & (Z < zmax) & (A >= a0) & (A < a1)
    a = np.sort(A[k])
    if len(a) < 5: print("%7.1f n %d" % (b, len(a))); continue
    print("%7.1f n %4d  min3 %.2f  max3 %.2f  zp50 %.2f" % (b, len(a), a[2], a[-3], np.median(Z[k])))
