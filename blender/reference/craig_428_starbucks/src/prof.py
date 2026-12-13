# Lidar profiling for craig_428_starbucks (no Blender). Writes src/_pts.npy = points in grid G (u, v, h), G = the
# craig_407 / 411 / 413 grid (origin (-266.0, -8.75), 5 deg; h = Z - 5.44), and prints a max-height map.
#   uv run --project pipeline python blender/reference/craig_428_starbucks/src/prof.py [u0 u1 v0 v1 cell]
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "craig_428_starbucks"
ref = json.load(open(f"{ROOT}/blender/reference/{SLUG}/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
OX, OY, TH, H0 = -266.0, -8.75, 5.0, 5.44
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
h = P[:, 2] - H0
np.save(f"{ROOT}/blender/reference/{SLUG}/src/_pts.npy", np.c_[u, v, h])
fp = np.array(ref["footprint"][0])
fu = (fp[:, 0] - OX) * c + (fp[:, 1] - OY) * s
fv = -(fp[:, 0] - OX) * s + (fp[:, 1] - OY) * c
print("footprint G:", [(round(float(a), 2), round(float(b), 2)) for a, b in zip(fu, fv)])
a = [float(x) for x in sys.argv[1:6]] if len(sys.argv) > 5 else [-2, 20, -36, -14, 1]
U0, U1, V0, V1, C = a
us = np.arange(U0, U1, C)
print("      " + "".join(f"{x:>5.1f}" for x in us))
for vv in np.arange(V1, V0 - 1e-6, -C):
    row = []
    for uu in us:
        m = (u >= uu) & (u < uu + C) & (v >= vv) & (v < vv + C)
        row.append(f"{h[m].max():5.1f}" if m.any() else "    .")
    print(f"{vv:6.1f}" + "".join(row))
