# Presence grid of points within a z band (to find a roof under tree canopy).  python band.py zlo zhi step u0 u1 v0 v1
import math, sys, numpy as np
P = np.load("_pts.npy"); TH = -24
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:,0]*c + P[:,1]*s; v = -P[:,0]*s + P[:,1]*c; z = P[:,2]
zl, zh, st, u0, u1, v0, v1 = map(float, sys.argv[1:8])
m = (z >= zl) & (z <= zh)
us = np.arange(u0, u1, st)
print("       " + "".join(f"{x:4.0f}" if abs(x - round(x)) < 1e-6 else "    " for x in us))
for vv in np.arange(v1, v0, -st):
    row = ""
    for uu in us:
        k = m & (u >= uu) & (u < uu + st) & (v <= vv) & (v > vv - st)
        n = k.sum()
        row += "   ." if n == 0 else f"{n:4d}"
    print(f"{vv:6.1f} " + row)
