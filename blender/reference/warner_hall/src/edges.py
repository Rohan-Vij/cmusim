"""Wall-edge extraction: per 1 m slice, extent of lidar points above zcut (grid frame TH=-15). uv run python edges.py [zcut]"""
import json, math, sys
from pathlib import Path
import numpy as np
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
c, s = math.cos(math.radians(-15)), math.sin(math.radians(-15))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
zc = float(sys.argv[1]) if len(sys.argv) > 1 else 38.0
B = (Z > zc) & (U > 183) & (U < 211) & (V > -64) & (V < -21)
print("u extents per v slice")
for v in np.arange(-62, -22, 2.0):
    m = B & (V >= v) & (V < v + 2)
    if m.sum(): print(" v %.0f n%4d u %.2f..%.2f  zmed %.2f" % (v, m.sum(), np.percentile(U[m], 0.5), np.percentile(U[m], 99.5), np.median(Z[m])))
print("v extents per u slice")
for u in np.arange(185, 209, 2.0):
    m = B & (U >= u) & (U < u + 2)
    if m.sum(): print(" u %.0f n%4d v %.2f..%.2f" % (u, m.sum(), np.percentile(V[m], 0.5), np.percentile(V[m], 99.5)))
