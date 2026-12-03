"""DEM (bare earth) / DSM sampled in Donner grid G: demgrid.py u0 u1 v0 v1 step [dem|dsm]  (uv run python from pipeline/)"""
import json, math, sys
from pathlib import Path
import numpy as np
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
TH = 28.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u0, u1, v0, v1, st = map(float, sys.argv[1:6]); which = sys.argv[6] if len(sys.argv) > 6 else "dem"
E = r[which]; ez = np.array(E["z"]).reshape(E["ny"], E["nx"])
us = np.arange(u0, u1 + 1e-9, st)
print("       " + " ".join("%5.0f" % (u % 1000) for u in us))
for v in np.arange(v1, v0 - 1e-9, -st):
    row = []
    for u in us:
        x = u * c - v * s; y = u * s + v * c
        i = int(round((x - E["x0"]) / E["cell"])); j = int(round((y - E["y0"]) / E["cell"]))
        row.append("%5.1f" % ez[j, i] if 0 <= i < E["nx"] and 0 <= j < E["ny"] else "    .")
    print("%6.1f " % v + " ".join(row))
