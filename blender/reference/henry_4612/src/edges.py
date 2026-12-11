# Wall / eave extents of 4612 Henry St per 1 m strip (grid G, returns with h > 4.5 m inside a box around the building).
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4612/src/_pts.npy")
u, v, h = P.T
box = (u > -1.2) & (u < 11.5) & (v > -2) & (v < 15.6) & (h > 4.5)
print("per v strip: min u / max u")
for b in np.arange(-1, 15.5, 1.0):
    k = box & (v >= b) & (v < b + 1)
    if k.any():
        uu = np.sort(u[k]); print("v %5.1f  min u %6.2f (2nd %6.2f)  max u %6.2f (2nd %6.2f) n %d" % (b, uu[0], uu[min(1, len(uu)-1)], uu[-1], uu[max(-2, -len(uu))], k.sum()))
print("per u strip: min v / max v")
for b in np.arange(-1, 10.5, 1.0):
    k = box & (u >= b) & (u < b + 1)
    if k.any():
        vv = np.sort(v[k]); print("u %5.1f  min v %6.2f (2nd %6.2f)  max v %6.2f (2nd %6.2f) n %d" % (b, vv[0], vv[1], vv[-1], vv[-2], k.sum()))
