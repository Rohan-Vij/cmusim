# Lidar analysis for 300 S. Craig St. Writes src/_pts.npy (u, v, h) in grid G, prints an ASCII height map.
# Grid G: origin O, rotated TH deg (the OSM north wall); u = +east-ish (toward Craig St), v = +north-ish.
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/craig_300/ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
OX, OY, TH = -312.0, 57.0, 5.55
H0 = 6.40
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
h = P[:, 2] - H0
np.save(ROOT + "/blender/reference/craig_300/src/_pts.npy", np.c_[u, v, h])
fp = np.array(r["footprint"][0])
fdx, fdy = fp[:, 0] - OX, fp[:, 1] - OY
print("footprint G:", [(round(a, 2), round(b, 2)) for a, b in zip(fdx * c + fdy * s, -fdx * s + fdy * c)])
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
u0, u1, v0, v1 = -32, 32, -32, 32
nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
grid = np.full((nv, nu), np.nan)
iu = ((u - u0) / cell).astype(int); iv = ((v - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
for a, b, z in zip(iu[m], iv[m], h[m]):
    if np.isnan(grid[b, a]) or z > grid[b, a]:
        grid[b, a] = z
chars = " .:-=+*#%@"
print("u from", u0, "to", u1, "step", cell, "; rows v from top", v1)
for j in range(nv - 1, -1, -1):
    row = ""
    for i in range(nu):
        z = grid[j, i]
        row += " " if np.isnan(z) else "%x" % min(15, max(0, int(z / 2)))
    print("%6.1f %s" % (v0 + (j + 0.5) * cell, row))
