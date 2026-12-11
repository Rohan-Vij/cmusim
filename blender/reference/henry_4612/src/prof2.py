# Cross profiles for 4612 Henry St from src/_pts.npy (grid G, h above 6.60).
#   prof2.py v u0 u1 [step]   -> along v, points with u in [u0, u1): per bin n / p10 / p50 / p90 / max
#   prof2.py u v0 v1 [step]   -> along u, points with v in [v0, v1)
import sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
P = np.load(ROOT + "/blender/reference/henry_4612/src/_pts.npy")
u, v, h = P[:, 0], P[:, 1], P[:, 2]
ax, a0, a1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
step = float(sys.argv[4]) if len(sys.argv) > 4 else 0.25
lo, hi = (float(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (-6, 22)
along, across = (v, u) if ax == "v" else (u, v)
m = (across >= a0) & (across < a1)
for b in np.arange(lo, hi, step):
    k = m & (along >= b) & (along < b + step)
    if k.sum() == 0:
        print("%6.2f   -" % b); continue
    q = np.percentile(h[k], [10, 50, 90])
    print("%6.2f n%3d p10 %5.2f p50 %5.2f p90 %5.2f max %5.2f" % (b, k.sum(), q[0], q[1], q[2], h[k].max()))
