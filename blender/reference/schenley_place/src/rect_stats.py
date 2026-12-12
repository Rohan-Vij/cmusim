# z stats of lidar points inside grid-frame rects (shrunk by 0.3 m): python rect_stats.py "u0,u1,v0,v1" ...
import math, sys
import numpy as np
P = np.load("blender/reference/schenley_place/src/_pts.npy")
TH = 43.8
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
for a in sys.argv[1:]:
    u0, u1, v0, v1 = map(float, a.split(","))
    k = (u > u0 + .3) & (u < u1 - .3) & (v > v0 + .3) & (v < v1 - .3)
    zz = z[k]
    if len(zz) == 0: print(a, "none"); continue
    print("%-32s n%4d p10 %.2f p50 %.2f p90 %.2f max %.2f" % (a, len(zz), *np.percentile(zz, [10, 50, 90]), zz.max()))
