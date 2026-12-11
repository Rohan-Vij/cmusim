# Lidar profiling for 5111 Beeler St. Writes src/_pts.npy (u, v, h, x, y, z) in grid G.
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/beeler_5111/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
fp = np.array(ref["footprint"][0])
print("footprint", fp.tolist())
c = fp.mean(0)
print("centre", c)
for i in range(4):
    a, b = fp[i], fp[(i + 1) % 4]
    d = b - a
    print("edge", i, round(float(np.hypot(*d)), 2), "deg", round(math.degrees(math.atan2(d[1], d[0])), 1))
dem = ref["dem"]; print({k: dem[k] for k in dem if k != "z"})
dsm = ref["dsm"]; print({k: dsm[k] for k in dsm if k != "z"})
print("neighbors", [(n.get("key"), n.get("name"), round(float(np.mean(np.array(n["footprint"][0])[:, 0])), 1) if "footprint" in n else None) for n in ref["neighbors"]][:30])

TH = 30.5
OX, OY = float(c[0]), float(c[1])
cs, sn = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
u = dx * cs + dy * sn
v = -dx * sn + dy * cs
fu = (fp[:, 0] - OX) * cs + (fp[:, 1] - OY) * sn
fv = -(fp[:, 0] - OX) * sn + (fp[:, 1] - OY) * cs
print("footprint in G u", np.round(fu, 2), "v", np.round(fv, 2))
DZ = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
def demat(x, y):
    i = np.clip(((x - dem["x0"]) / dem["cell"]).astype(int), 0, dem["nx"] - 1)
    j = np.clip(((y - dem["y0"]) / dem["cell"]).astype(int), 0, dem["ny"] - 1)
    return DZ[j, i]
g = demat(P[:, 0], P[:, 1])
np.save(ROOT + "/blender/reference/beeler_5111/src/_pts.npy", np.c_[u, v, P[:, 2] - g, P[:, 0], P[:, 1], P[:, 2]])
# ground around the house
for vv in np.arange(-7, 7.1, 1):
    row = []
    for uu in np.arange(-7, 7.1, 1):
        x = OX + uu * cs - vv * sn; y = OY + uu * sn + vv * cs
        row.append("%5.1f" % demat(np.array([x]), np.array([y]))[0])
    print("dem v%5.1f" % vv, " ".join(row))
# max z map 0.5 m
R = 9; S = 0.5
print("zmax map (z), rows v high->low, cols u -9..9")
for vv in np.arange(R, -R - 0.01, -S):
    row = []
    for uu in np.arange(-R, R + 0.01, S):
        m = (u >= uu - S / 2) & (u < uu + S / 2) & (v >= vv - S / 2) & (v < vv + S / 2)
        row.append("%4.1f" % (P[m, 2].max() - 20) if m.any() else "  . ")
    print("%5.1f " % vv + "".join(row))
