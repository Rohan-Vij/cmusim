# z percentiles of points in a rotated box. usage: zstat.py TH u0 u1 v0 v1 [zlo zhi]
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/warwick_plaza/src/_pts.npy")
a = [float(x) for x in sys.argv[1:]]
TH, u0, u1, v0, v1 = a[:5]; zlo, zhi = (a[5], a[6]) if len(a) > 6 else (-1e9, 1e9)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= zlo) & (z < zhi)
zz = z[m]
print(len(zz), np.percentile(zz, [5, 10, 25, 50, 75, 90, 95, 99]).round(2) if len(zz) else "-")
