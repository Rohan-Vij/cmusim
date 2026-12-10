# p90/min/spread map at a given cell size over a u,v window in the building grid. python grid.py TH cell u0 u1 v0 v1 [stat]
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/spirit_house/src/_pts.npy")
TH, cell, u0, u1, v0, v1 = map(float, sys.argv[1:7])
stat = sys.argv[7] if len(sys.argv) > 7 else "p90"
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
m = (U > u0) & (U < u1) & (V > v0) & (V < v1)
U, V, Z = U[m], V[m], P[m, 2]
iu = ((U - u0) / cell).astype(int); iv = ((V - v0) / cell).astype(int)
nu, nv = int((u1 - u0) / cell) + 1, int((v1 - v0) / cell) + 1
print("      " + "".join("%6.1f" % (u0 + i * cell) for i in range(nu)))
for j in range(nv - 1, -1, -1):
    row = []
    for i in range(nu):
        k = (iu == i) & (iv == j)
        if not k.any(): row.append("    . "); continue
        z = Z[k]
        if stat == "p90": val = np.percentile(z, 90)
        elif stat == "min": val = z.min()
        elif stat == "max": val = z.max()
        elif stat == "spread": val = z.max() - z.min()
        elif stat == "n": val = k.sum()
        row.append("%6.1f" % val)
    print("%6.1f" % (v0 + j * cell) + "".join(row))
