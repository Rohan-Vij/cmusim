# Strip scans for craig_413: python scan.py u|v lo hi a0 a1 step
# 'u 10 12 -18 -8 0.25' = points with u in [10,12], binned along v from -18 to -8 by 0.25; prints n, max, p90, p50, min.
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_413/src/_pts.npy")
u, v, h = P.T
ax, lo, hi, a0, a1, st = sys.argv[1], *map(float, sys.argv[2:7])
along, across = (v, u) if ax == "u" else (u, v)
m = (across >= lo) & (across < hi)
for b in np.arange(a0, a1, st):
    k = m & (along >= b) & (along < b + st)
    if k.sum():
        z = h[k]
        print("%7.2f n%4d max %6.2f p90 %6.2f p50 %6.2f min %6.2f" % (b, k.sum(), z.max(), np.percentile(z, 90), np.median(z), z.min()))
    else:
        print("%7.2f -" % b)
