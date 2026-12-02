"""Print DEM (or DSM with DSM=1) sampled on the building grid G (TH=-15.5) every step m: dem_grid.py u0 u1 v0 v1 step"""
import json, math, os, sys
from pathlib import Path
import numpy as np
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
E = r["dsm" if os.environ.get("DSM") else "dem"]
ez = np.array(E["z"]).reshape(E["ny"], E["nx"])
TH = -15.5; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
us = np.arange(u0, u1 + 1e-9, st)
print("      " + " ".join("%6.0f" % u for u in us))
for v in np.arange(v1, v0 - 1e-9, -st):
    row = []
    for u in us:
        x = u * c - v * s; y = u * s + v * c
        i = int(round((x - E["x0"]) / E["cell"])); j = int(round((y - E["y0"]) / E["cell"]))
        row.append("%6.1f" % ez[j, i] if 0 <= i < E["nx"] and 0 <= j < E["ny"] else "     .")
    print("%6.0f" % v + " ".join(row))
