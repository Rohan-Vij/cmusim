"""Max-z grid in the building frame (u along the north wall, v along the west wall), analysis helper.
    python rot_grid.py cell u0 u1 v0 v1 [zmin]"""
import sys, math
from pathlib import Path
import numpy as np
TH = math.radians(18.8)
P = np.load(Path(__file__).resolve().parent / "_pts.npy")
U = P[:, 0] * math.cos(TH) + P[:, 1] * math.sin(TH)
V = -P[:, 0] * math.sin(TH) + P[:, 1] * math.cos(TH)
cell, u0, u1, v0, v1 = map(float, sys.argv[1:6])
zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -1e9
nu, nv = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
G = np.full((nv, nu), np.nan)
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1) & (P[:, 2] >= zmin)
iu = ((U[m] - u0) / cell).astype(int); iv = ((V[m] - v0) / cell).astype(int)
np.fmax.at(G, (iv, iu), P[m, 2])
print("      " + "".join(f"{(u0 + i * cell):<15.0f}" if i % 5 == 0 else "" for i in range(nu)))
for j in range(nv - 1, -1, -1):
    print(f"{v0 + j * cell:6.1f}" + "".join("  ." if np.isnan(v) else f"{v:3.0f}" for v in G[j]))
