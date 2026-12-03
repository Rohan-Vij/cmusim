# Quick lidar look: rotate into the building grid G and print a max-z grid; also writes _pts.npy.
#   python look.py [TH] [step] [u0 u1 v0 v1]
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "greek_house_27630262"
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
TH = float(sys.argv[1]) if len(sys.argv) > 1 else -23.7
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
np.save(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy", P)
fp = np.array(ref["footprint"][0])
fu = fp[:, 0] * c + fp[:, 1] * s; fv = -fp[:, 0] * s + fp[:, 1] * c
print("footprint G:", [(round(a, 2), round(b, 2)) for a, b in zip(fu, fv)])
step = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
if len(sys.argv) > 6:
    u0, u1, v0, v1 = map(float, sys.argv[3:7])
else:
    u0, u1, v0, v1 = fu.min() - 5, fu.max() + 5, fv.min() - 5, fv.max() + 5
us = np.arange(u0, u1, step); vs = np.arange(v1, v0, -step)
print("cols u from", round(u0, 2), "step", step)
print("      " + "".join(f"{x:5.0f}" if step >= 1 else f"{x:6.1f}" for x in us))
w = 5 if step >= 1 else 6
for vv in vs:
    row = []
    for uu in us:
        m = (u >= uu) & (u < uu + step) & (v <= vv) & (v > vv - step)
        row.append(f"{P[m,2].max():{w}.1f}" if m.any() else " " * (w - 1) + ".")
    print(f"{vv:6.1f}" + "".join(row))
