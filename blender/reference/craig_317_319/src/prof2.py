# Roof profiles from src/_pts.npy: p50 / p90 / max of h in bins along one axis inside a box.
# usage: python prof2.py v|u a0 a1 b0 b1 step     (v: bins along v over u a0..a1, from b0 to b1)
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_317_319/src/_pts.npy")
ax = sys.argv[1]
a0, a1, b0, b1, st = (float(x) for x in sys.argv[2:7])
u, v, h = P[:, 0], P[:, 1], P[:, 2]
cross, along = (u, v) if ax == "v" else (v, u)
m = (cross >= a0) & (cross <= a1)
for s in np.arange(b0, b1, st):
    k = m & (along >= s) & (along < s + st)
    if k.sum():
        z = h[k]
        print("%s %6.2f  n %3d  p10 %6.2f  p50 %6.2f  p90 %6.2f  max %6.2f" % (ax, s + st / 2, k.sum(), *np.percentile(z, [10, 50, 90]), z.max()))
