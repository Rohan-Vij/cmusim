"""Lidar analysis helper for Rand Building massing (plain python + numpy).
usage: python lidar_grid.py [cell] [theta_deg] [zlo] [zstep]"""
import json, math, sys
import numpy as np
HERE = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/rand_building"
d = json.load(open(HERE + "/ref.json"))
P = np.array(d["points"]).reshape(-1, 3)
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
TH = math.radians(float(sys.argv[2]) if len(sys.argv) > 2 else 5.23)
ZLO = float(sys.argv[3]) if len(sys.argv) > 3 else 7.0
ZST = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
C, S = math.cos(TH), math.sin(TH)
u = P[:, 0] * C + P[:, 1] * S
v = -P[:, 0] * S + P[:, 1] * C
z = P[:, 2]
np.save(HERE + "/src/_pts.npy", np.c_[u, v, z])
fp = np.array(d["footprint"][0])
fu = fp[:, 0] * C + fp[:, 1] * S
fv = -fp[:, 0] * S + fp[:, 1] * C
print("footprint uv:")
for a, b in zip(fu, fv):
    print(f"  ({a:.2f}, {b:.2f})")
u0, u1, v0, v1 = fu.min() - 6, fu.max() + 6, fv.min() - 6, fv.max() + 6
nu, nv = int((u1 - u0) / cell) + 1, int((v1 - v0) / cell) + 1
G = np.full((nv, nu), np.nan)
iu = ((u - u0) / cell).astype(int); iv = ((v - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
for a, b, c in zip(iv[m], iu[m], z[m]):
    if np.isnan(G[a, b]) or c > G[a, b]:
        G[a, b] = c
print(f"grid u0={u0:.1f} v0={v0:.1f} cell={cell}  char k -> z = {ZLO} + k*{ZST}")
for j in range(nv - 1, -1, -1):
    row = ""
    for i in range(nu):
        h = G[j, i]
        if np.isnan(h): row += " "
        else:
            k = int(np.clip((h - ZLO) / ZST, 0, 35))
            row += "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[k]
    print(f"{v0 + j * cell:7.1f} {row}")
