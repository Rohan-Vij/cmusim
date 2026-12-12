# ASCII roof map in grid frame: python ascii_roof.py u0 u1 v0 v1 cell base
import math, sys
import numpy as np
P = np.load("blender/reference/schenley_place/src/_pts.npy")
u0, u1, v0, v1, cell, base = map(float, sys.argv[1:7])
TH = 43.8
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
M = np.full((nv, nu), np.nan)
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
iu = ((u[m] - u0) / cell).astype(int); iv = ((v[m] - v0) / cell).astype(int)
for a, b, zz in zip(iv, iu, z[m]):
    if np.isnan(M[a, b]) or zz > M[a, b]: M[a, b] = zz
print("     " + "".join("%-10d" % (u0 + k * cell) for k in range(0, nu, int(10))))
for r in range(nv - 1, -1, -1):
    row = ""
    for k in range(nu):
        x = M[r, k]
        row += " " if np.isnan(x) else ("%d" % min(9, max(0, int((x - base) / 0.5))) if x >= base else ".")
    print("%6.1f %s" % (v0 + r * cell, row))
