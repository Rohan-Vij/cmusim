# Bounding stats of lidar points in a grid-G window and z band: usage box.py u0 u1 v0 v1 zlo zhi
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/wqed/src/_pts.npy")
TH = 1.30
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
u0, u1, v0, v1, zlo, zhi = [float(a) for a in sys.argv[1:7]]
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= zlo) & (z < zhi)
if not m.any():
    print("none"); sys.exit()
q = lambda a: np.round(np.percentile(a[m], [1, 5, 50, 95, 99]), 2)
print("n", m.sum(), "u", q(u), "v", q(v), "z", q(z))
