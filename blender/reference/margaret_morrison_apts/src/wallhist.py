"""wallhist.py u|v a0 a1 b0 b1 z0 z1 [bin]: histogram of point coords along axis (u or v) in the box (TH 28.5)"""
import numpy as np, math, sys, os
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(os.environ.get("TH", "28.5")); c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
ax = sys.argv[1]; a0, a1, b0, b1, z0, z1 = map(float, sys.argv[2:8]); bn = float(sys.argv[8]) if len(sys.argv) > 8 else 0.1
A, B = (U, V) if ax == "u" else (V, U)
k = (A >= a0) & (A < a1) & (B >= b0) & (B < b1) & (Z >= z0) & (Z < z1)
h, e = np.histogram(A[k], bins=np.arange(a0, a1 + 1e-9, bn))
for n, x in zip(h, e):
    if n: print("%8.2f %4d %s" % (x, n, "#" * min(n, 80)))
