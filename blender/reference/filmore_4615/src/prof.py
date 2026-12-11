# Lidar analysis for 4615 Filmore St. Writes src/_pts.npy (u, v, h) in grid G and prints an ASCII height map
# (one char per cell: h above H0 in metres, '0'-'9' then 'a'.. for 10+, '.' = no return) plus neighbours in G.
# Grid G: origin O = the OSM SW corner (-223.29, 44.043), rotated TH deg (the OSM S edge bearing); +u = east, +v = north.
# usage: python prof.py [cell u0 u1 v0 v1]
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "filmore_4615"
r = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
P = np.array(r["points"]).reshape(-1, 3)
OX, OY, TH = -223.29, 44.043, 5.79
H0 = 4.45
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
h = P[:, 2] - H0
np.save(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy", np.c_[u, v, h])
fp = np.array(r["footprint"][0])
fdx, fdy = fp[:, 0] - OX, fp[:, 1] - OY
print("footprint G:", [(round(a, 2), round(b, 2)) for a, b in zip(fdx * c + fdy * s, -fdx * s + fdy * c)])
for n in r["neighbors"]:
    o = np.array(n["outer"])
    ndx, ndy = o[:, 0] - OX, o[:, 1] - OY
    nu, nv = ndx * c + ndy * s, -ndx * s + ndy * c
    if nu.max() > -25 and nu.min() < 35 and nv.max() > -25 and nv.min() < 40:
        print(n["id"], n.get("name", "")[:40], "G u %.1f..%.1f v %.1f..%.1f bottom %.1f top %.1f" % (nu.min(), nu.max(), nv.min(), nv.max(), n.get("bottom", 0) - H0, n.get("top", 0) - H0))
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
u0, u1, v0, v1 = [float(a) for a in sys.argv[2:6]] if len(sys.argv) > 5 else (-20, 30, -20, 35)
nu_, nv_ = int(round((u1 - u0) / cell)), int(round((v1 - v0) / cell))
grid = np.full((nv_, nu_), np.nan)
iu = np.floor((u - u0) / cell).astype(int); iv = np.floor((v - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu_) & (iv >= 0) & (iv < nv_)
for a, b, z in zip(iu[m], iv[m], h[m]):
    if np.isnan(grid[b, a]) or z > grid[b, a]:
        grid[b, a] = z
print("u from", u0, "to", u1, "step", cell, "; rows v from top", v1)
ch = "0123456789abcdefghijklmnopqrstuvwxyz"
for j in range(nv_ - 1, -1, -1):
    row = ""
    for i in range(nu_):
        z = grid[j, i]
        row += "." if np.isnan(z) else ch[max(0, min(35, int(z)))]
    print("%6.1f %s" % (v0 + (j + 0.5) * cell, row))
