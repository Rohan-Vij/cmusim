# hgrid.py u0 u1 v0 v1 cell zmax -> max height above DEM per cell (points below zmax) coded per metre 0-9a-z
import sys, json
import numpy as np
from common_frame import uvz, P
R = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/park_mansions/ref.json"))
dem = R["dem"]; E = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
u0, u1, v0, v1, cell, zmax = [float(a) for a in sys.argv[1:7]]
u, v, z = uvz()
i = np.clip(np.round((P[:, 0] - dem["x0"]) / dem["cell"]).astype(int), 0, dem["nx"] - 1)
j = np.clip(np.round((P[:, 1] - dem["y0"]) / dem["cell"]).astype(int), 0, dem["ny"] - 1)
h = z - E[j, i]
nu, nv = int(np.ceil((u1 - u0) / cell)), int(np.ceil((v1 - v0) / cell))
m = (u >= u0) & (u < u0 + nu * cell) & (v >= v0) & (v < v0 + nv * cell) & (z < zmax)
G = np.full((nv, nu), np.nan)
for a, b, hh in zip(((u[m] - u0) / cell).astype(int), ((v[m] - v0) / cell).astype(int), h[m]):
    if np.isnan(G[b, a]) or hh > G[b, a]: G[b, a] = hh
codes = "0123456789abcdefghijklmnopqrstuvwxyz"
for b in range(nv - 1, -1, -1):
    print(f"{v0 + b * cell:7.1f} " + "".join(" " if np.isnan(x) else codes[max(0, min(35, int(x)))] for x in G[b]))
print("u from", u0, "cell", cell)
