# Grid H for craig_420: origin = OSM NW node (-294.912, -36.072) (same as G), rotated TH2 = 18.5 deg (square to Forbes
# Ave, the alignment of the old mansard building and of the Forbes-Craig Apartments). a = along Forbes (+a ~ ENE,
# toward S Craig St), b = perpendicular (+b ~ NNW, toward Subway). h = Z - 4.67. Writes _ptsH.npy (a, b, h) and prints
# a 0.5 m max-height map (0-9, a=10 ... ).
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/craig_420/ref.json", encoding="utf-8"))
P = np.array(r["points"]).reshape(-1, 3)
OX, OY, TH2, H0 = -294.912, -36.072, 18.5, 4.67
c, s = math.cos(math.radians(TH2)), math.sin(math.radians(TH2))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
a, b, h = dx * c + dy * s, -dx * s + dy * c, P[:, 2] - H0
np.save(ROOT + "/blender/reference/craig_420/src/_ptsH.npy", np.c_[a, b, h])
fp = np.array(r["footprint"][0]); fdx, fdy = fp[:, 0] - OX, fp[:, 1] - OY
print("footprint H:", [(round(x, 2), round(y, 2)) for x, y in zip(fdx * c + fdy * s, -fdx * s + fdy * c)])
cell = 0.5; a0, a1, b0, b1 = -4, 20, -22, 6
na, nb = int((a1 - a0) / cell), int((b1 - b0) / cell)
g = np.full((nb, na), np.nan)
ia = ((a - a0) / cell).astype(int); ib = ((b - b0) / cell).astype(int)
m = (a >= a0) & (b >= b0) & (ia < na) & (ib < nb)
for x, y, z in zip(ia[m], ib[m], h[m]):
    if np.isnan(g[y, x]) or z > g[y, x]:
        g[y, x] = z
ch = "0123456789abcdefghijklmnopqrstuvwxyz"
print("a from", a0, "step", cell, "(tick every 1 m)")
print("       " + "".join(("%d" % (abs(int(a0 + i * cell)) % 10)) if i % 2 == 0 else " " for i in range(na)))
for j in range(nb - 1, -1, -1):
    print("%6.2f " % (b0 + (j + 0.5) * cell) + "".join(" " if np.isnan(z) else ch[min(35, max(0, int(z)))] for z in g[j]))
