# p90/min/max/n map over a u,v window in the building grid. python grid.py TH cell u0 u1 v0 v1 [stat] [zmin] [zmax]
# Grid G: rotated TH deg CCW about O = (160, 165), so u ~ x (east, away from the street) and v ~ y (north).
import math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/devonshire_1021/src/_pts.npy")
OX, OY = 160.0, 165.0
TH, cell, u0, u1, v0, v1 = map(float, sys.argv[1:7])
stat = sys.argv[7] if len(sys.argv) > 7 else "p90"
zmin = float(sys.argv[8]) if len(sys.argv) > 8 else -1e9
zmax = float(sys.argv[9]) if len(sys.argv) > 9 else 1e9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
X, Y = P[:, 0] - OX, P[:, 1] - OY
U = X * c + Y * s + OX
V = -X * s + Y * c + OY
m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (P[:, 2] > zmin) & (P[:, 2] < zmax)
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
        val = {"p90": lambda: np.percentile(z, 90), "min": z.min, "max": z.max, "med": lambda: np.median(z),
               "spread": lambda: z.max() - z.min(), "n": lambda: k.sum()}[stat]()
        row.append("%6.1f" % val)
    print("%6.1f" % (v0 + j * cell) + "".join(row))
