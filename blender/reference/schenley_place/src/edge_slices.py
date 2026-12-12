# Edge positions per slice: python edge_slices.py TH zlo zhi  (u range, v range of the block)
import math, sys
import numpy as np
P = np.load("blender/reference/schenley_place/src/_pts.npy")
th, zlo, zhi, u0, u1, v0, v1 = map(float, sys.argv[1:8])
c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
m = (z > zlo) & (z < zhi) & (u > u0 - 2) & (u < u1 + 2) & (v > v0 - 2) & (v < v1 + 2)
print("u edges per v slice (min .. max)")
for t in np.arange(v0, v1, 3):
    k = m & (v >= t) & (v < t + 3)
    if k.sum() > 5: print(" v %.0f: u %.2f / %.2f   %.2f / %.2f" % (t, u[k].min(), np.percentile(u[k], 1), np.percentile(u[k], 99), u[k].max()))
print("v edges per u slice")
for t in np.arange(u0, u1, 3):
    k = m & (u >= t) & (u < t + 3)
    if k.sum() > 5: print(" u %.0f: v %.2f / %.2f   %.2f / %.2f" % (t, v[k].min(), np.percentile(v[k], 1), np.percentile(v[k], 99), v[k].max()))
