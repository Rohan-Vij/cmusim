"""Radial profile from a centre in G: for each angle sector (width 6 deg) print the radii where points with z >= zmin
start/stop (0.25 m bins) and the p90 z per 0.5 m radius. python rays.py cu cv zmin rmax a0 a1 [step]"""
import math, os, sys
from pathlib import Path
import numpy as np
TH = float(os.environ.get("TH", "-15.5"))
P = np.load(Path(__file__).resolve().parent / "_pts.npy").astype(float)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
cu, cv, zmin, rmax, a0, a1 = map(float, sys.argv[1:7]); st = float(sys.argv[7]) if len(sys.argv) > 7 else 10
r = np.hypot(U - cu, V - cv); ang = np.degrees(np.arctan2(V - cv, U - cu))
a = a0
while a < a1:
    m = (ang >= a - 3) & (ang < a + 3) & (r < rmax) & (Z >= zmin)
    prof = []
    for rr in np.arange(0, rmax, 0.5):
        mm = m & (r >= rr) & (r < rr + 0.5)
        prof.append("%.1f" % np.percentile(Z[mm], 90) if mm.sum() else "  -  ")
    print("a %5.0f: %s" % (a, " ".join(prof)))
    a += st
