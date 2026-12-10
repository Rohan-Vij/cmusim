# Height map of the lidar points in grid G (src/_pts.npy): per cell the max h, printed as h*10 (decimetres).
# usage: python map.py [cell] [u0 u1 v0 v1] [stat: max|p50|min]
import sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/craig_317_319/src/_pts.npy")
a = sys.argv[1:]
cell = float(a[0]) if a else 1.0
u0, u1, v0, v1 = (float(x) for x in a[1:5]) if len(a) >= 5 else (-4, 30, -3, 24)
stat = a[5] if len(a) > 5 else "max"
nu, nv = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
iu = np.floor((P[:, 0] - u0) / cell).astype(int); iv = np.floor((P[:, 1] - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
print("      " + "".join("%4d" % round(u0 + (i + 0.5) * cell) if i % 1 == 0 else "" for i in range(nu)))
for j in range(nv - 1, -1, -1):
    row = []
    sel = m & (iv == j)
    for i in range(nu):
        z = P[sel & (iu == i), 2]
        if len(z) == 0:
            row.append("   .")
        else:
            val = {"max": z.max(), "p50": np.median(z), "min": z.min()}[stat]
            row.append("%4d" % round(val * 10))
    print("%6.1f" % (v0 + (j + 0.5) * cell) + "".join(row))
