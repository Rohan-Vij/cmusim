# Print points in a G-box: pick.py u0 u1 v0 v1 z0 z1 [sortkey]
import math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
TH = -11.76
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.load(ROOT + "/blender/reference/alumni_house/src/_pts.npy")
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
u0, u1, v0, v1, z0, z1 = map(float, sys.argv[1:7])
key = sys.argv[7] if len(sys.argv) > 7 else "z"
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= z0) & (z < z1)
idx = np.where(m)[0]
idx = idx[np.argsort({"u": u, "v": v, "z": z}[key][idx])]
print(len(idx), "pts")
for i in idx[:400]:
    print(f"  u {u[i]:7.2f} v {v[i]:6.2f} z {z[i]:6.2f}")
