# Strip profiles in the grid frame: python profile.py TH axis a0 a1 b0 b1 step
# axis u: walk along u from b0..b1 within strip v in [a0,a1]; prints max / p90 z per step bin.
import math, sys
import numpy as np
P = np.load("blender/reference/schenley_place/src/_pts.npy")
th, axis = float(sys.argv[1]), sys.argv[2]
a0, a1, b0, b1, st = map(float, sys.argv[3:8])
c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
A, B = (v, u) if axis == 'u' else (u, v)
m = (A >= a0) & (A <= a1)
for t in np.arange(b0, b1, st):
    k = m & (B >= t) & (B < t + st)
    if k.sum() == 0: print("%.2f  -" % t); continue
    zz = np.sort(z[k])
    print("%.2f n%4d max %.2f p90 %.2f med %.2f min %.2f" % (t, k.sum(), zz[-1], np.percentile(zz, 90), np.median(zz), zz[0]))
