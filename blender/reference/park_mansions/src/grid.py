# grid.py u0 u1 v0 v1 cell base step -> max z per cell coded (z-base)/step as 0-9a-z, '.' below base
import sys
import numpy as np
from common_frame import uvz
u0, u1, v0, v1, cell, base, step = [float(a) for a in sys.argv[1:8]]
u, v, z = uvz()
nu, nv = int(np.ceil((u1 - u0) / cell - 1e-9)), int(np.ceil((v1 - v0) / cell - 1e-9))
m = (u >= u0) & (u < u0 + nu * cell) & (v >= v0) & (v < v0 + nv * cell)
G = np.full((nv, nu), np.nan)
I = np.minimum(((u[m] - u0) / cell).astype(int), nu - 1); J = np.minimum(((v[m] - v0) / cell).astype(int), nv - 1)
for i, j, h in zip(I, J, z[m]):
    if np.isnan(G[j, i]) or h > G[j, i]:
        G[j, i] = h
codes = "0123456789abcdefghijklmnopqrstuvwxyz"
for j in range(nv - 1, -1, -1):
    row = ""
    for x in G[j]:
        if np.isnan(x): row += " "
        elif x < base: row += "."
        else: row += codes[min(35, int((x - base) / step))]
    print(f"{v0 + j * cell:7.1f} {row}")
print("u from", u0, "cell", cell)
