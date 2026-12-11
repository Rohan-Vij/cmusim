# Lidar profiling for forbes_5222_5224: writes src/_pts.npy (u, v, h) in grid G and prints height maps.
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "forbes_5222_5224"
r = json.load(open(f"{ROOT}/blender/reference/{SLUG}/ref.json"))
OX, OY, TH = 684.232, -334.442, 28.95
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.array(r["points"]).reshape(-1, 3)
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * c + dy * s
v = -dx * s + dy * c
H0 = 20.61
h = P[:, 2] - H0
np.save(f"{ROOT}/blender/reference/{SLUG}/src/_pts.npy", np.c_[u, v, h, P])
fp = np.array(r["footprint"][0])
fu = (fp[:, 0] - OX) * c + (fp[:, 1] - OY) * s
fv = -(fp[:, 0] - OX) * s + (fp[:, 1] - OY) * c
print("footprint G:", [(round(a, 2), round(b, 2)) for a, b in zip(fu, fv)])
# DEM in G around
dem = r["dem"]
def dem_at(x, y):
    i = min(max(int((x - dem["x0"]) / dem["cell"]), 0), dem["nx"] - 1)
    j = min(max(int((y - dem["y0"]) / dem["cell"]), 0), dem["ny"] - 1)
    return dem["z"][j * dem["nx"] + i]
def W(uu, vv):
    return OX + uu * c - vv * s, OY + uu * s + vv * c
print("DEM around (rows v, cols u):")
us = np.arange(-4, 20, 2.0)
print("      " + " ".join(f"{x:6.0f}" for x in us))
for vv in np.arange(16, -8, -2.0):
    print(f"{vv:5.0f} " + " ".join(f"{dem_at(*W(x, vv)) - H0:6.2f}" for x in us))
# height map p max per 1m cell
u0, u1, v0, v1 = -6, 22, -8, 18
step = 1.0
print("max h per 1 m cell (rows v desc, cols u)")
print("     " + "".join(f"{x:5.0f}" for x in np.arange(u0, u1, step)))
for vv in np.arange(v1 - step, v0 - step, -step):
    row = []
    for uu in np.arange(u0, u1, step):
        m = (u >= uu) & (u < uu + step) & (v >= vv) & (v < vv + step)
        row.append(f"{h[m].max():5.1f}" if m.any() else "    .")
    print(f"{vv:4.0f} " + "".join(row))
