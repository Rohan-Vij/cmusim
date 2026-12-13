# Strip scans for craig_428_starbucks: python scan.py u|v lo hi a0 a1 step
# 'v -3 -2 0 18 0.5' = points with v in [-3,-2], binned along u from 0 to 18 by 0.5; prints n, max, p90, p50 per bin.
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_428_starbucks/src/_pts.npy")
u, v, h = P.T
ax, lo, hi, a0, a1, st = sys.argv[1], *map(float, sys.argv[2:7])
along, across = (u, v) if ax == "v" else (v, u)
m = (across >= lo) & (across < hi)
for b in np.arange(a0, a1, st):
    k = m & (along >= b) & (along < b + st)
    if k.sum():
        z = h[k]
        print("%7.2f n%4d max %6.2f p90 %6.2f p50 %6.2f min %6.2f" % (b, k.sum(), z.max(), np.percentile(z, 90), np.median(z), z.min()))
    else:
        print("%7.2f -" % b)
