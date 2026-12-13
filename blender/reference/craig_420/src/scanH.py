# Strip scans in grid H (see profH.py): python scanH.py a|b lo hi s0 s1 step
#   'b -9 -8 -3 16 0.25' = points with b in [-9,-8), binned along a; prints bin:max/p50 (n).
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_420/src/_ptsH.npy")
a, b, h = P.T
ax, lo, hi, s0, s1, st = sys.argv[1], *map(float, sys.argv[2:7])
along, across = (a, b) if ax == "b" else (b, a)
m = (across >= lo) & (across < hi)
out = []
for x in np.arange(s0, s1, st):
    k = m & (along >= x) & (along < x + st)
    out.append("%g:%s" % (round(x, 2), "%.2f/%.2f(%d)" % (h[k].max(), np.median(h[k]), k.sum()) if k.sum() else "-"))
print(" ".join(out))
