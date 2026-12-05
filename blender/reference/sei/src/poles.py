# Isolated elevated lidar returns outside every building footprint (pole / mast candidates).
# usage (from pipeline/): uv run python ../blender/reference/sei/src/poles.py x0 x1 y0 y1 [maxnb]
import json, sys
import numpy as np
from shapely.geometry import Polygon, Point
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/sei/"
P = np.load(ROOT + "src/_pts.npy")
r = json.load(open(ROOT + "ref.json"))
d = r["dem"]; D = np.array(d["z"]).reshape(d["ny"], d["nx"])
x0, x1, y0, y1 = [float(a) for a in sys.argv[1:5]]
maxnb = int(sys.argv[5]) if len(sys.argv) > 5 else 12
polys = [Polygon(r["footprint"][0]).buffer(0.3)] + [Polygon(n["outer"]).buffer(0.3) for n in r["neighbors"]]
m = (P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 1] > y0) & (P[:, 1] < y1)
Q = P[m]
gz = D[(Q[:, 1] - d["y0"]).astype(int), (Q[:, 0] - d["x0"]).astype(int)]
h = Q[:, 2] - gz
keep = np.array([hh > 2.5 and not any(pg.contains(Point(q[0], q[1])) for pg in polys) for q, hh in zip(Q, h)])
Q = Q[keep]; h = h[keep]; G = gz[keep]
for q, hh, g in sorted(zip(Q, h, G), key=lambda a: a[0][0]):
    n = (np.hypot(Q[:, 0] - q[0], Q[:, 1] - q[1]) < 1.2).sum()
    if n <= maxnb:
        print(f"{q[0]:8.2f} {q[1]:7.2f} z {q[2]:6.2f} ground {g:6.2f} h {hh:5.2f} nb {n}")
