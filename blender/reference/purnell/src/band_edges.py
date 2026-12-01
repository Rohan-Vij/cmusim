"""Edges of a roof band: points with zlo<=z<=zhi; scan lines.  band_edges.py u|v c0 c1 st zlo zhi a0 a1"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = -15.6
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
ax = sys.argv[1]; c0, c1, st, zlo, zhi, a0, a1 = map(float, sys.argv[2:9])
A, B = (U, V) if ax == "v" else (V, U)
cc = c0
while cc <= c1 + 1e-6:
    m = (np.abs(B - cc) < st / 2) & (A >= a0) & (A <= a1) & (Z >= zlo) & (Z <= zhi)
    if m.sum() > 3:
        q = np.sort(A[m]); print("%.1f: %.2f .. %.2f (p2 %.2f p98 %.2f) n=%d" % (cc, q[0], q[-1], np.percentile(q, 2), np.percentile(q, 98), m.sum()))
    else: print("%.1f: none" % cc)
    cc += st
