# DEM ground (min/median/max) under a frame-P rectangle. usage: ground.py u0 u1 v0 v1
import sys, math, json
import numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1]
r = json.loads((D / "ref.json").read_text())
g = r["dem"]; Z = np.array(g["z"]).reshape(g["ny"], g["nx"])
xs = g["x0"] + (np.arange(g["nx"]) + 0.5) * g["cell"]; ys = g["y0"] + (np.arange(g["ny"]) + 0.5) * g["cell"]
X, Y = np.meshgrid(xs, ys)
TH = math.radians(43.0); c, s = math.cos(TH), math.sin(TH)
U = X * c + Y * s; V = -X * s + Y * c
u0, u1, v0, v1 = map(float, sys.argv[1:5])
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
print("dem min %.2f med %.2f max %.2f" % (Z[m].min(), np.median(Z[m]), Z[m].max()))
