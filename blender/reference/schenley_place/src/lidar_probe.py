# Lidar probe helpers for Schenley Place (run with plain python from the repo root).
import json, sys
import numpy as np
R = json.load(open("blender/reference/schenley_place/ref.json"))
P = np.array(R["points"]).reshape(-1, 3)
np.save("blender/reference/schenley_place/src/_pts.npy", P)
fp = np.array(R["footprint"][0])
print("footprint", fp.tolist())
# edges: lengths and angles
for i in range(len(fp)):
    a, b = fp[i], fp[(i + 1) % len(fp)]
    d = b - a
    print(i, "len %.2f ang %.2f" % (np.hypot(*d), np.degrees(np.arctan2(d[1], d[0]))))
print("z hist")
h, e = np.histogram(P[:, 2], bins=np.arange(13, 52, 0.5))
for c, lo in zip(h, e):
    if c > 50: print("%.1f %d" % (lo, c))
