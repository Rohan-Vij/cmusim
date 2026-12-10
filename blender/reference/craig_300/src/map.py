# ASCII max-height map of _pts.npy in grid G: one char per cell, base-36 of floor(h) (h = z - 6.40).
import sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
A = np.load(ROOT + "/blender/reference/craig_300/src/_pts.npy")
u, v, h = A.T
cell = float(sys.argv[1]); u0, u1, v0, v1 = map(float, sys.argv[2:6])
stat = sys.argv[6] if len(sys.argv) > 6 else "max"
nu, nv = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
iu = np.floor((u - u0) / cell).astype(int); iv = np.floor((v - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
cells = {}
for a, b, z in zip(iu[m], iv[m], h[m]):
    cells.setdefault((a, b), []).append(z)
dig = "0123456789abcdefghijklmnopqrstuvwxyz"
hdr = "".join(str(int(abs(u0 + (i + .5) * cell)) % 10) if True else "" for i in range(nu))
print("       " + "".join(("|" if abs((u0 + i * cell) % 5) < 1e-6 else " ") for i in range(nu)))
for j in range(nv - 1, -1, -1):
    row = ""
    for i in range(nu):
        zs = cells.get((i, j))
        if not zs: row += " "; continue
        z = max(zs) if stat == "max" else float(np.median(zs)) if stat == "med" else min(zs)
        row += dig[min(35, max(0, int(z)))]
    print("%6.2f %s" % (v0 + (j + 0.5) * cell, row))
print("u0", u0, "cell", cell, "| marks every 5 m")
