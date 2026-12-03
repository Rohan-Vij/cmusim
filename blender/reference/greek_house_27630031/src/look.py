# Quick lidar look: rotate into the building grid and print a z-grid (max z per 1 m cell) + a DEM summary.
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/greek_house_27630031/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
TH = float(sys.argv[1]) if len(sys.argv) > 1 else -24.3
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
np.save(ROOT + "/blender/reference/greek_house_27630031/src/_pts.npy", P)
fp = np.array(ref["footprint"][0])
fu = fp[:, 0] * c + fp[:, 1] * s; fv = -fp[:, 0] * s + fp[:, 1] * c
print("footprint G:", [(round(a, 2), round(b, 2)) for a, b in zip(fu, fv)])
u0, u1, v0, v1 = fu.min() - 6, fu.max() + 6, fv.min() - 6, fv.max() + 6
step = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
us = np.arange(u0, u1, step); vs = np.arange(v1, v0, -step)
print("cols u from", round(u0, 1), "step", step)
print("      " + "".join(f"{x:5.0f}" for x in us))
for vv in vs:
    row = []
    for uu in us:
        m = (u >= uu) & (u < uu + step) & (v <= vv) & (v > vv - step)
        row.append(f"{P[m,2].max():5.1f}" if m.any() else "    .")
    print(f"{vv:6.1f}" + "".join(row))
