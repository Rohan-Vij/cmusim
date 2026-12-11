# Fine z-max maps (z - 20) in grid G; usage: prof2.py u0 u1 v0 v1 step
import sys
import numpy as np
A = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/beeler_5111/src/_pts.npy")
u, v, z = A[:, 0], A[:, 1], A[:, 5]
u0, u1, v0, v1, S = map(float, sys.argv[1:6])
us = np.arange(u0, u1 + 1e-6, S)
print("      " + "".join("%5.1f" % x for x in us))
for vv in np.arange(v1, v0 - 1e-6, -S):
    row = []
    for uu in us:
        m = (u >= uu - S / 2) & (u < uu + S / 2) & (v >= vv - S / 2) & (v < vv + S / 2)
        row.append("%5.2f" % (z[m].max() - 20) if m.any() else "   . ")
    print("%5.2f " % vv + "".join(row))
