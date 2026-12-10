# Wall extents in grid G: per 1 m strip, the min/max coordinate of points with h in [lo, hi].
# python edges.py <lo> <hi> u|v <strip0> <strip1> [win0 win1]
#   'u' = for strips of v, report u min / max (west / east walls); 'v' = for strips of u, report v min / max.
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_407/src/_pts.npy")
lo, hi = float(sys.argv[1]), float(sys.argv[2])
ax = sys.argv[3]
s0, s1 = float(sys.argv[4]), float(sys.argv[5])
w0, w1 = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (-1e9, 1e9)
P = P[(P[:, 2] >= lo) & (P[:, 2] <= hi)]
a, b = (1, 0) if ax == "u" else (0, 1)
x = s0
while x < s1:
    q = P[(P[:, a] >= x) & (P[:, a] < x + 1) & (P[:, b] >= w0) & (P[:, b] <= w1), b]
    if len(q):
        print("%6.1f n%4d min %7.2f p2 %7.2f p98 %7.2f max %7.2f" % (x + 0.5, len(q), q.min(), *np.percentile(q, [2, 98]), q.max()))
    x += 1
