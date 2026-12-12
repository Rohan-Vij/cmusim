"""Lidar in the plan frame (u east along Forbes face, v north along Dithridge face), TH deg CCW from east.
Prints per-cell max point z (rounded to 0.1 m -> shown as int dm above 10 m) over a u/v window.
Run: python src/uvgrid.py [cell] [u0 u1 v0 v1] [stat]"""
import json, math, sys
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
pts = np.load(D / "src/_pts.npy")
TH = math.radians(float(__import__("os").environ.get("TH", "5.0")))
C, S = math.cos(TH), math.sin(TH)
u = pts[:, 0] * C + pts[:, 1] * S
v = -pts[:, 0] * S + pts[:, 1] * C
z = pts[:, 2]
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
U0, U1, V0, V1 = [float(a) for a in sys.argv[2:6]] if len(sys.argv) > 5 else (-400, -350, -40, -2)
stat = sys.argv[6] if len(sys.argv) > 6 else "max"
m = (u >= U0) & (u < U1) & (v >= V0) & (v < V1)
uu, vv, zz = u[m], v[m], z[m]
nu, nv = int((U1 - U0) / cell), int((V1 - V0) / cell)
iu = ((uu - U0) / cell).astype(int); iv = ((vv - V0) / cell).astype(int)
G = np.full((nv, nu), np.nan)
for k in range(len(zz)):
    a, b = iv[k], iu[k]
    if stat == "max":
        G[a, b] = zz[k] if np.isnan(G[a, b]) else max(G[a, b], zz[k])
    else:
        G[a, b] = zz[k] if np.isnan(G[a, b]) else min(G[a, b], zz[k])
print("cols u from %.1f step %.2f" % (U0, cell))
print("      " + "".join("%3d" % (int(U0 + i * cell) % 100 if True else 0) for i in range(nu)))
for j in range(nv - 1, -1, -1):
    print("%6.1f" % (V0 + j * cell) + "".join("  ." if np.isnan(g) else "%3d" % round(g) for g in G[j]))
