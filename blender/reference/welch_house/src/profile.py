"""Vertical profile: profile.py u0 u1 v0 v1 axis(v|u) step  -> per bin: n, z sorted (thinned) (TH 29.0)"""
import math, sys
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
c, s = math.cos(math.radians(29.0)), math.sin(math.radians(29.0))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
u0, u1, v0, v1 = map(float, sys.argv[1:5]); ax = sys.argv[5]; st = float(sys.argv[6])
k0 = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
A = V if ax == "v" else U
lo, hi = (v0, v1) if ax == "v" else (u0, u1)
for t in np.arange(lo, hi, st):
    k = k0 & (A >= t) & (A < t + st)
    z = np.sort(Z[k])
    if len(z) > 24: z = z[np.linspace(0, len(z) - 1, 24).astype(int)]
    print("%7.2f n %3d  %s" % (t, k.sum(), " ".join("%.1f" % q for q in z)))
