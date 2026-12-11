# Lidar analysis for 4618 Henry St. Writes src/_pts.npy (u, v, h) in grid G and prints an ASCII height map
# (one char per cell: h above H0 in metres, '0'-'9' then 'a'.. for 10+, '.' = no return) plus neighbours in G.
# Grid G: origin O = the OSM SW corner (-212.818, 131.278), rotated TH deg; +u = east-ish, +v = north-ish.
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "henry_4618"
r = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
P = np.array(r["points"]).reshape(-1, 3)
OX, OY, TH = -212.818, 131.278, 5.28
H0 = 6.40
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
h = P[:, 2] - H0
np.save(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy", np.c_[u, v, h])
def toG(o):
    o = np.array(o); ddx, ddy = o[:, 0] - OX, o[:, 1] - OY
    return ddx * c + ddy * s, -ddx * s + ddy * c
fu, fv = toG(r["footprint"][0])
print("footprint G:", [(round(a, 2), round(b, 2)) for a, b in zip(fu, fv)])
for n in r["neighbors"]:
    nu, nv = toG(n["outer"])
    if nu.max() > -25 and nu.min() < 35 and nv.max() > -25 and nv.min() < 40:
        print(n["id"], n.get("name", ""), "G u %.1f..%.1f v %.1f..%.1f bottom %.1f top %.1f" % (nu.min(), nu.max(), nv.min(), nv.max(), n["bottom"] - H0, n["top"] - H0),
              [(round(a, 2), round(b, 2)) for a, b in zip(nu, nv)] if nu.min() < 20 and nu.max() > -10 else "")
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
