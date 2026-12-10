# Lidar analysis helper for Spirit House: grid frame, per-cell stats. Run: python frame.py
import json, math, sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/spirit_house/ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
np.save(ROOT + "/blender/reference/spirit_house/src/_pts.npy", P)
fp = np.array(r["footprint"][0])
print("footprint", fp.tolist())
for i in range(len(fp)):
    a, b = fp[i], fp[(i + 1) % len(fp)]
    d = b - a
    print("edge", i, round(float(np.hypot(*d)), 2), "deg", round(math.degrees(math.atan2(d[1], d[0])), 2))
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 25.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s
V = -P[:, 0] * s + P[:, 1] * c
fu = fp[:, 0] * c + fp[:, 1] * s
fv = -fp[:, 0] * s + fp[:, 1] * c
print("fp u", fu.round(2).tolist(), "v", fv.round(2).tolist())
u0, u1, v0, v1 = fu.min() - 4, fu.max() + 4, fv.min() - 4, fv.max() + 4
m = (U > u0) & (U < u1) & (V > v0) & (V < v1)
print("pts near", m.sum())
# grid of max z per 1m cell in u,v
for vv in np.arange(np.floor(v1), np.floor(v0) - 1, -1.0):
    row = []
    for uu in np.arange(np.floor(u0), np.ceil(u1), 1.0):
        k = m & (U >= uu) & (U < uu + 1) & (V >= vv) & (V < vv + 1)
        if k.sum() == 0:
            row.append("   .  ")
        else:
            z = P[k, 2]
            row.append("%5.1f%s" % (np.percentile(z, 90), "*" if z.max() - z.min() > 1.5 else " "))
    print("%7.1f " % vv + "".join(row))
print("u from", np.floor(u0), "step 1")
