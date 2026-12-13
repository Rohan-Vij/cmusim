# Joseph Stern Building (forbes_4607_stern): same grid G as forbes_4611_chipotle / forbes_4609 (Pepper Space, shared east party wall).
# Writes src/_pts.npy (u, v, Z) in grid G and prints a max-Z map.
#   python prof.py [res] [U0 U1 V0 V1] [zmin]
# Grid G: origin O = (-223.20, -49.50) (front SW corner, Forbes Ave), rotated TH = 2.5 deg.
#   u = dx cos + dy sin (+u = east, toward Zebina Way); v = -dx sin + dy cos (+v = north, away from Forbes).
#   Heights are absolute Z (NAVD88 - 272).
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY, TH = -223.20, -49.50, 2.5
d = json.load(open(ROOT + "/blender/reference/forbes_4607_stern/ref.json"))
P = np.array(d["points"], float).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
A = np.stack([u, v, P[:, 2]], 1)
np.save(ROOT + "/blender/reference/forbes_4607_stern/src/_pts.npy", A)
fp = d["footprint"][0]
print("OSM footprint G:", [(round((x-OX)*c+(y-OY)*s, 2), round(-(x-OX)*s+(y-OY)*c, 2)) for x, y in fp])
res = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
U0, U1, V0, V1 = (map(float, sys.argv[2:6]) if len(sys.argv) > 5 else (-28, -6, -4, 31))
zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -99
m = (u >= U0) & (u < U1) & (v >= V0) & (v < V1) & (P[:, 2] >= zmin)
nu, nv = int(round((U1-U0)/res)), int(round((V1-V0)/res))
grid = np.full((nv, nu), np.nan)
for (uu, vv, hh) in A[m]:
    i, j = int((uu-U0)/res), int((vv-V0)/res)
    if i >= nu or j >= nv: continue
    if np.isnan(grid[j, i]) or hh > grid[j, i]:
        grid[j, i] = hh
print("max Z per cell; rows v desc; cols u from", U0)
print("      " + "".join(f"{U0+i*res:>5.1f}" for i in range(0, nu)))
for j in range(nv-1, -1, -1):
    print(f"{V0+j*res:6.1f}" + "".join("    ." if np.isnan(x) else f"{x:5.1f}" for x in grid[j]))
