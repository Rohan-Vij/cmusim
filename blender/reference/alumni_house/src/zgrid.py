# Max-z grid of raw points in a G-box at a chosen cell: zgrid.py u0 u1 v0 v1 cell [zmin]
import math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
TH = -11.76
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.load(ROOT + "/blender/reference/alumni_house/src/_pts.npy")
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
u0, u1, v0, v1, st = map(float, sys.argv[1:6]); zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -99
us = np.arange(u0, u1, st); vs = np.arange(v1, v0, -st)
print("       " + "".join(f"{x:6.2f}" for x in us))
for vv in vs:
    row = []
    for uu in us:
        m = (u >= uu) & (u < uu + st) & (v < vv) & (v >= vv - st) & (z > zmin)
        row.append(f"{z[m].max():6.2f}" if m.any() else "     .")
    print(f"{vv - st:6.2f} " + "".join(row))
