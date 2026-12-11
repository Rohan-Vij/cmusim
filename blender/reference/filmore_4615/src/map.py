# Prints p50 / max / min / count maps (h above 4.45, one decimal) of a window in grid G.
# usage: python map.py cell u0 u1 v0 v1 [stat]  stat = p50|max|min|n
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/filmore_4615/src/_pts.npy")
u, v, h = P.T
cell, u0, u1, v0, v1 = [float(a) for a in sys.argv[1:6]]
stat = sys.argv[6] if len(sys.argv) > 6 else "p50"
nu, nv = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
iu = np.floor((u - u0) / cell).astype(int); iv = np.floor((v - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
cells = {}
for a, b, z in zip(iu[m], iv[m], h[m]):
    cells.setdefault((a, b), []).append(z)
print("      " + "".join("%6.1f" % (u0 + (i + 0.5) * cell) for i in range(nu)))
for j in range(nv - 1, -1, -1):
    row = "%6.2f" % (v0 + (j + 0.5) * cell)
    for i in range(nu):
        z = cells.get((i, j))
        if z is None:
            row += "     ."
        else:
            z = np.array(z)
            val = {"p50": np.median(z), "max": z.max(), "min": z.min(), "n": len(z)}[stat]
            row += "%6.1f" % val
    print(row)
