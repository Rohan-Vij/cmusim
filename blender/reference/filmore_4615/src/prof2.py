# Front / rear cross profiles (v-h) of 4615 Filmore St over u 1..6.3: prints points binned by v (0.1 m) with their h.
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/filmore_4615/src/_pts.npy")
u, v, h = P.T
for name, v0, v1 in (("FRONT", -2.4, -0.6), ("REAR", 7.2, 10.4)):
    k = (u > 1) & (u < 6.3) & (v > v0) & (v < v1) & (h > 1.5)
    print(name)
    for b in np.arange(v0, v1, 0.1):
        kk = k & (v >= b) & (v < b + 0.1)
        if kk.any():
            print("  v %5.2f n %3d h %s" % (b, kk.sum(), " ".join("%.1f" % x for x in np.sort(h[kk])[::-1][:30])))
