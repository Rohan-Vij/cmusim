# Fine height map (decimetres, max per cell) of _pts.npy in grid G, plus the DEM ground in G.
#   python map.py cell u0 u1 v0 v1 [stat=max|min|p50]
import sys, json, math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "winthrop_4638"
A = np.load(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy")
u, v, h = A.T
cell = float(sys.argv[1]); u0, u1, v0, v1 = map(float, sys.argv[2:6])
stat = sys.argv[6] if len(sys.argv) > 6 else "max"
nu_, nv_ = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
print("u cols from", u0, "step", cell, "values h*10 (2 digits = h in dm, capped 99)")
print("      " + "".join("%3d" % int(u0 + i * cell) if (i * cell) % 1 == 0 else "   " for i in range(nu_)))
for j in range(nv_ - 1, -1, -1):
    vv0 = v0 + j * cell
    row = ""
    for i in range(nu_):
        uu0 = u0 + i * cell
        m = (u >= uu0) & (u < uu0 + cell) & (v >= vv0) & (v < vv0 + cell)
        if not m.any():
            row += "  ."; continue
        z = h[m].max() if stat == "max" else (h[m].min() if stat == "min" else np.median(h[m]))
        row += "%3d" % max(-9, min(99, int(round(z * 10))))
    print("%6.2f%s" % (vv0 + cell / 2, row))
