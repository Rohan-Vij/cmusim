# Writes src/_pts.npy (u, v, h) in grid G (= craig_411 / craig_407 grid) and prints max-h maps.
#   python prof.py [res] [U0 U1 V0 V1]
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY, TH, H0 = -266.0, -8.75, 5.0, 5.44
d = json.load(open(ROOT + "/blender/reference/craig_413/ref.json"))
P = np.array(d["points"], float).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
h = P[:, 2] - H0
A = np.stack([u, v, h], 1)
np.save(ROOT + "/blender/reference/craig_413/src/_pts.npy", A)
fp = d["footprint"][0]
print("OSM footprint G:", [(round((x-OX)*c+(y-OY)*s,2), round(-(x-OX)*s+(y-OY)*c,2)) for x, y in fp])
res = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
U0, U1, V0, V1 = (map(float, sys.argv[2:6]) if len(sys.argv) > 5 else (-4, 42, -20, -5))
m = (u >= U0) & (u < U1) & (v >= V0) & (v < V1)
nu, nv = int(round((U1-U0)/res)), int(round((V1-V0)/res))
grid = np.full((nv, nu), np.nan)
for (uu, vv, hh) in A[m]:
    i, j = int((uu-U0)/res), int((vv-V0)/res)
    if i >= nu or j >= nv: continue
    if np.isnan(grid[j, i]) or hh > grid[j, i]:
        grid[j, i] = hh
print("max h per cell; rows v desc; cols u from", U0)
print("      " + "".join(f"{U0+i*res:>5.0f}" for i in range(0, nu)))
for j in range(nv-1, -1, -1):
    print(f"{V0+j*res:6.1f}" + "".join("    ." if np.isnan(x) else f"{x:5.1f}" for x in grid[j]))
