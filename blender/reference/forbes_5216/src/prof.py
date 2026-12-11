# Lidar analysis for 5216 Forbes Ave. Writes src/_pts.npy (u, v, h) in grid G and prints an ASCII height map
# (one char per cell: h above H0 in metres, '0'-'9' then 'a'.. for 10+, '.' = no return) plus footprint/neighbours in G.
#   prof.py [cell] [u0 u1 v0 v1]
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "forbes_5216"
r = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
P = np.array(r["points"]).reshape(-1, 3)
OX, OY, TH = 670.333, -313.623, float(sys.argv[6]) if len(sys.argv) > 6 else 30.82
H0 = 19.76
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def toG(x, y):
    dx, dy = np.asarray(x) - OX, np.asarray(y) - OY
    return dx * c + dy * s, -dx * s + dy * c
u, v = toG(P[:, 0], P[:, 1])
h = P[:, 2] - H0
np.save(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy", np.c_[u, v, h])
fp = np.array(r["footprint"][0])
fu, fv = toG(fp[:, 0], fp[:, 1])
print("footprint G:", [(round(a, 2), round(b, 2)) for a, b in zip(fu, fv)])
for n in r["neighbors"]:
    o = np.array(n["outer"])
    nu, nv = toG(o[:, 0], o[:, 1])
    if nu.max() > -30 and nu.min() < 45 and nv.max() > -30 and nv.min() < 40:
        print(n["id"], n.get("name", ""), "G u %.1f..%.1f v %.1f..%.1f bottom %.1f top %.1f" % (nu.min(), nu.max(), nv.min(), nv.max(), n["bottom"] - H0, n["top"] - H0))
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
u0, u1, v0, v1 = [float(a) for a in sys.argv[2:6]] if len(sys.argv) > 5 else (-25, 38, -20, 30)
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
