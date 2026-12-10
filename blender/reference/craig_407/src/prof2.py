# Cross-wall profiles in grid G: python prof2.py u|v <fixed0> <fixed1> <from> <to> [step]
# 'v' = profile along v (bins of v) for points with u in [fixed0, fixed1]; prints n, p10, p50, p90, max of h.
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_407/src/_pts.npy")
ax, f0, f1, a0, a1 = sys.argv[1], *map(float, sys.argv[2:6])
st = float(sys.argv[6]) if len(sys.argv) > 6 else 0.25
fi, ai = (0, 1) if ax == "v" else (1, 0)
sel = P[(P[:, fi] >= f0) & (P[:, fi] <= f1)]
x = a0
while x < a1 - 1e-9:
    z = sel[(sel[:, ai] >= x) & (sel[:, ai] < x + st), 2]
    if len(z):
        print("%7.2f n%4d p10 %6.2f p50 %6.2f p90 %6.2f max %6.2f" % (x + st / 2, len(z), *np.percentile(z, [10, 50, 90]), z.max()))
    else:
        print("%7.2f    -" % (x + st / 2))
    x += st
