"""Lidar analysis helper: numeric DSM map (m above Z0, rounded) over the footprint. Run: python src/grid.py [x0 x1 y0 y1]"""
import json, sys
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
pts = np.array(r["points"]).reshape(-1, 3)
np.save(D / "src/_pts.npy", pts)
d = r["dsm"]; dsm = np.array(d["z"]).reshape(d["ny"], d["nx"])
x0, y0 = d["x0"], d["y0"]
fp = np.array(r["footprint"][0])

def inside(x, y, ring=fp):
    c = False
    n = len(ring)
    for i in range(n):
        xa, ya = ring[i]; xb, yb = ring[(i + 1) % n]
        if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
            c = not c
    return c

X0, X1, Y0, Y1 = [int(a) for a in sys.argv[1:5]] if len(sys.argv) > 4 else (-400, -352, -70, 6)
print("     " + "".join("%3d" % (abs(x) % 100) for x in range(X0, X1)))
for y in range(Y1, Y0, -1):
    row = ""
    for x in range(X0, X1):
        z = dsm[int(y - y0), int(x - x0)]
        s = "%3d" % round(z)
        row += (s if inside(x + .5, y + .5) else s.replace(" ", "'", 1) if False else s[:-2] + ("." if True else "") + s[-1:]) if not inside(x + .5, y + .5) else s
    print("%5d" % y + row)
