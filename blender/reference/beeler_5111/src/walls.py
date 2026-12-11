# Wall returns: points 1.5..(eave-0.5) above bare earth, grouped near each roof edge.
import numpy as np
A = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/beeler_5111/src/_pts.npy")
u, v, h, z = A[:, 0], A[:, 1], A[:, 2], A[:, 5]
m = (z < 27.0) & (h > 1.5) & (np.abs(u) < 8) & (np.abs(v) < 7)
print("low points near the house", m.sum())
for uu, vv, hh, zz in sorted(zip(u[m], v[m], h[m], z[m]), key=lambda r: (round(r[1]), r[0])):
    if -7 < uu < 6 and -6 < vv < 6:
        print("u %6.2f v %6.2f h %5.2f z %6.2f" % (uu, vv, hh, zz))
