# Roof / wall extents of 4615 Filmore St per 0.5 m strip (grid G, returns with h > HMIN inside a box).
# usage: python edges.py [HMIN]
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/filmore_4615/src/_pts.npy")
u, v, h = P.T
HMIN = float(sys.argv[1]) if len(sys.argv) > 1 else 9.5
box = (u > -2.5) & (u < 9.5) & (v > -3) & (v < 10.5) & (h > HMIN)
print("per v strip: min u / max u")
for b in np.arange(-3, 10.5, 0.5):
    k = box & (v >= b) & (v < b + 0.5)
    if k.any():
        uu = np.sort(u[k]); print("v %5.1f  min u %6.2f (2nd %6.2f)  max u %6.2f (2nd %6.2f) n %d" % (b, uu[0], uu[min(1, len(uu)-1)], uu[-1], uu[max(-2, -len(uu))], k.sum()))
print("per u strip: min v / max v")
for b in np.arange(-2.5, 9.5, 0.5):
    k = box & (u >= b) & (u < b + 0.5)
    if k.any():
        vv = np.sort(v[k]); print("u %5.1f  min v %6.2f (2nd %6.2f)  max v %6.2f (2nd %6.2f) n %d" % (b, vv[0], vv[min(1, len(vv)-1)], vv[-1], vv[max(-2, -len(vv))], k.sum()))
