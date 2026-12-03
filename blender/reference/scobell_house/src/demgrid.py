"""DEM (bare earth) / DSM sampled in grid G: demgrid.py u0 u1 v0 v1 step [dem|dsm]"""
import json, math, sys
from pathlib import Path
import numpy as np
d = json.load(open(Path(__file__).parents[1] / "ref.json"))
which = sys.argv[6] if len(sys.argv) > 6 else "dem"
g = d[which]; Z = np.array(g["z"]).reshape(g["ny"], g["nx"])
import os; TH = float(os.environ.get("TH", 28.96)); c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
us = np.arange(u0, u1, st)
print("       " + " ".join("%5.1f" % (u % 100) for u in us))
for v in np.arange(v1, v0, -st):
    row = []
    for u in us:
        x, y = u * c - v * s, u * s + v * c
        i, j = int((x - g["x0"]) / g["cell"]), int((y - g["y0"]) / g["cell"])
        row.append("%5.1f" % Z[j, i] if 0 <= i < g["nx"] and 0 <= j < g["ny"] else "    .")
    print("%6.1f " % v + " ".join(row))
