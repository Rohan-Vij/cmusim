# Per-band extreme roof-point coordinates in grid G (TH 29.1). usage: python edges.py zmin
import json, math, os, sys
import numpy as np
TH = 29.1
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c_ + P[:, 1] * s_; V = -P[:, 0] * s_ + P[:, 1] * c_; Z = P[:, 2]
zmin = float(sys.argv[1]) if len(sys.argv) > 1 else 26.5
k = (Z > zmin) & (U > 423) & (U < 452) & (V > -578.5) & (V < -562)
U, V, Z = U[k], V[k], Z[k]
print("v-bands: min u, max u")
for v in np.arange(-578, -562, 1.0):
    m = (V >= v) & (V < v + 1)
    if m.sum(): print(f"v {v:7.1f}  u {U[m].min():7.2f} {U[m].max():7.2f}  n {m.sum()}")
print("u-bands: min v, max v")
for u in np.arange(423, 452, 1.0):
    m = (U >= u) & (U < u + 1)
    if m.sum(): print(f"u {u:7.1f}  v {V[m].min():8.2f} {V[m].max():8.2f}  n {m.sum()}")
