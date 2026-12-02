"""Print the 1 m DSM (and DEM with 'dem') sampled on a G-frame grid. TH env (deg). Usage: dsm_g.py u0 u1 v0 v1 step [dem|hag]"""
import json, math, os, sys
from pathlib import Path
import numpy as np
TH = float(os.environ.get("TH", -15.5)); c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
r = json.load(open(Path(__file__).resolve().parents[1] / "ref.json"))
u0, u1, v0, v1, st = map(float, sys.argv[1:6]); mode = sys.argv[6] if len(sys.argv) > 6 else "dsm"
D, E = r["dsm"], r["dem"]; nx, ny = D["nx"], D["ny"]
dz = np.array(D["z"]).reshape(ny, nx); ez = np.array(E["z"]).reshape(ny, nx)
g = {"dsm": dz, "dem": ez, "hag": dz - ez}[mode]
print("      " + "".join("%6.1f" % u for u in np.arange(u0, u1, st)))
for v in np.arange(v1, v0 - 1e-9, -st):
    row = []
    for u in np.arange(u0, u1, st):
        x = u * c - v * s; y = u * s + v * c
        i = int(math.floor((x - D["x0"]) / D["cell"])); j = int(math.floor((y - D["y0"]) / D["cell"]))
        row.append("%6.1f" % g[j, i] if 0 <= i < nx and 0 <= j < ny else "     .")
    print("%6.1f" % v + "".join(row))
