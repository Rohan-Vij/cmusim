# Lidar grid printer in the building frame. usage: grid.py TH u0 u1 v0 v1 cell base step [stat]
#   u = x cos TH + y sin TH, v = -x sin TH + y cos TH; prints max z per cell coded (z-base)/step -> 0-9a-z ; '.' below base
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/bellefield_boiler_plant/src/_pts.npy")
TH, u0, u1, v0, v1, cell, base, step = [float(a) for a in sys.argv[1:9]]
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
nu, nv = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
G = np.full((nv, nu), np.nan)
I = ((u[m] - u0) / cell).astype(int); J = ((v[m] - v0) / cell).astype(int)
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
