# Lidar analysis for craig_410 (S Craig St storefront, Caliban Book Shop). Writes src/_pts.npy (u, v, h) in grid G,
# prints the footprint and neighbours in G and an ASCII height map (one hex digit per cell = floor(h / 1) m above H0,
# capped at f). Grid G: origin O = the OSM SW corner, rotated TH deg; +u = east (toward S Craig St), +v = north.
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "craig_410"
r = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
P = np.array(r["points"]).reshape(-1, 3)
OX, OY, TH = -312.031, -17.05, 4.7
H0 = 6.05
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
    if nu.max() > -15 and nu.min() < 50 and nv.max() > -15 and nv.min() < 30:
        print(n["id"], n.get("name", "")[:40], "G u %.1f..%.1f v %.1f..%.1f bot %.1f top %.1f" % (nu.min(), nu.max(), nv.min(), nv.max(), n["bottom"] - H0, n["top"] - H0))
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
u0, u1, v0, v1 = -8, 42, -10, 26
nu_, nv_ = int((u1 - u0) / cell), int((v1 - v0) / cell)
grid = np.full((nv_, nu_), np.nan)
iu = ((u - u0) / cell).astype(int); iv = ((v - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu_) & (iv >= 0) & (iv < nv_)
for a, b, z in zip(iu[m], iv[m], h[m]):
    if np.isnan(grid[b, a]) or z > grid[b, a]:
        grid[b, a] = z
print("u from", u0, "to", u1, "step", cell, "; rows v from top", v1)
for j in range(nv_ - 1, -1, -1):
    row = ""
    for i in range(nu_):
        z = grid[j, i]
        row += " " if np.isnan(z) else "%x" % min(15, max(0, int(z)))
    print("%6.1f %s" % (v0 + (j + 0.5) * cell, row))
