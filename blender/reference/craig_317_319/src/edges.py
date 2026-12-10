# Edge extents of the lidar in grid G (src/_pts.npy): per 1 m strip, the min / max of u (or v) of points above a height.
# usage: python edges.py u|v hmin [a0 a1 b0 b1]   ('u': strips along v, report u extents in u range a0..a1)
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_317_319/src/_pts.npy")
ax, hmin = sys.argv[1], float(sys.argv[2])
a0, a1, b0, b1 = (float(x) for x in sys.argv[3:7])
u, v, h = P[:, 0], P[:, 1], P[:, 2]
if ax == "u":
    m = (h > hmin) & (u >= a0) & (u <= a1)
    for s in np.arange(b0, b1, 1.0):
        k = m & (v >= s) & (v < s + 1)
        if k.sum():
            uu = np.sort(u[k])
            print("v %5.1f..%5.1f  n %4d  min u %6.2f (2nd %6.2f)  max u %6.2f (2nd %6.2f)" % (s, s + 1, k.sum(), uu[0], uu[min(1, len(uu)-1)], uu[-1], uu[max(-2, -len(uu))]))
else:
    m = (h > hmin) & (v >= a0) & (v <= a1)
    for s in np.arange(b0, b1, 1.0):
        k = m & (u >= s) & (u < s + 1)
        if k.sum():
            vv = np.sort(v[k])
            print("u %5.1f..%5.1f  n %4d  min v %6.2f (2nd %6.2f)  max v %6.2f (2nd %6.2f)" % (s, s + 1, k.sum(), vv[0], vv[min(1, len(vv)-1)], vv[-1], vv[max(-2, -len(vv))]))
