# Print a stat map of the lidar points (grid G) in a window: python map.py u0 u1 v0 v1 step stat
import sys
import numpy as np
A = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_5222_5224/src/_pts.npy")
u, v, h = A[:, 0], A[:, 1], A[:, 2]
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
stat = sys.argv[6] if len(sys.argv) > 6 else "max"
f = {"max": np.max, "min": np.min, "p50": np.median, "n": len}[stat]
us = np.arange(u0, u1, st)
print(f"{stat}  " + "".join(f"{x:6.2f}" for x in us))
for vv in np.arange(v1 - st, v0 - st / 2, -st):
    row = []
    for uu in us:
        m = (u >= uu) & (u < uu + st) & (v >= vv) & (v < vv + st)
        row.append(f"{f(h[m]):6.2f}" if m.any() and stat != "n" else (f"{m.sum():6d}" if stat == "n" else "     ."))
    print(f"{vv:6.2f}" + "".join(row))
