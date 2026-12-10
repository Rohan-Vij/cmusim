# DSM - DEM (height above bare earth) and DEM on the building frame G, sampled from the 1 m rasters in ref.json.
# usage: python hgrid.py u0 u1 v0 v1 cell [dsm|dem|h]
import json, math, os, sys
import numpy as np
TH = 5.71
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
R = {k: np.array(d[k]["z"]).reshape(d[k]["ny"], d[k]["nx"]) for k in ("dsm", "dem")}
g = d["dsm"]
def samp(k, x, y):
    i = int(round((x - g["x0"]) / g["cell"])); j = int(round((y - g["y0"]) / g["cell"]))
    if 0 <= i < g["nx"] and 0 <= j < g["ny"]: return R[k][j, i]
    return np.nan
u0, u1, v0, v1, c = map(float, sys.argv[1:6]); st = sys.argv[6] if len(sys.argv) > 6 else "h"
nx, ny = int(round((u1 - u0) / c)), int(round((v1 - v0) / c))
print("       " + "".join(f"{u0 + i * c:6.1f}" if i % 2 == 0 else "      " for i in range(nx)))
for j in range(ny - 1, -1, -1):
    vv = v0 + (j + 0.5) * c; row = []
    for i in range(nx):
        uu = u0 + (i + 0.5) * c
        x, y = uu * c_ - vv * s_, uu * s_ + vv * c_
        a, b = samp("dsm", x, y), samp("dem", x, y)
        v = {"dsm": a, "dem": b, "h": a - b}[st]
        row.append(f"{v:6.1f}")
    print(f"{v0 + j * c:7.1f}" + "".join(row))
