# DSM cell stats inside a frame-P rectangle: overall percentiles, and the flat-cell (3x3 range < 1) median
# usage: dsmstat.py u0 u1 v0 v1 [u0 u1 v0 v1 ...]
import sys, math, json
import numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1]
r = json.loads((D / "ref.json").read_text())
g = r["dsm"]; Z = np.array(g["z"]).reshape(g["ny"], g["nx"])
X = g["x0"] + np.arange(g["nx"]) * g["cell"]; Y = g["y0"] + np.arange(g["ny"]) * g["cell"]
X, Y = np.meshgrid(X, Y)
TH = math.radians(43.0); c, s = math.cos(TH), math.sin(TH)
U = X * c + Y * s; V = -X * s + Y * c
from scipy.ndimage import maximum_filter, minimum_filter
flat = (maximum_filter(Z, 3) - minimum_filter(Z, 3)) < 1.0
a = list(map(float, sys.argv[1:]))
for k in range(0, len(a), 4):
    u0, u1, v0, v1 = a[k:k + 4]
    m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
    q = np.percentile(Z[m], [10, 50, 90])
    f = Z[m & flat]
    print(f"[{u0},{u1}]x[{v0},{v1}] n{m.sum()} p10 {q[0]:.2f} p50 {q[1]:.2f} p90 {q[2]:.2f} | flat n{f.size} med {np.median(f) if f.size else float('nan'):.2f}")
