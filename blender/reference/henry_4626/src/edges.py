# Wall / roof-edge extents per 0.5 m strip from src/_pts.npy (grid G, h above 4.92).
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4626/src/_pts.npy")
u, v, h = P.T
print("-- per v strip: W neighbour max u (h>10.9, u<1), own min u (6.5<h<10.45, u>-1.5), own max u (6.5<h<10.45, u<8)")
for v0 in np.arange(-3, 14, 0.5):
    s = (v >= v0) & (v < v0 + 0.5)
    a = s & (h > 10.9) & (u < 1) & (u > -3)
    b = s & (h > 6.5) & (h < 10.45) & (u > -1.5) & (u < 3)
    c = s & (h > 6.5) & (h < 10.45) & (u < 8) & (u > 3)
    f = lambda k, fn: ("%6.2f" % fn(u[k])) if k.any() else "     ."
    print("v %5.1f  Wnb %s  ownW %s  ownE %s  (n %d)" % (v0, f(a, np.max), f(b, np.min), f(c, np.max), c.sum()))
print("-- per u strip: max v (h>7, v<14), porch max v (3<h<5), min v (h>6.5, v>-6)")
for u0 in np.arange(-0.5, 7.5, 0.5):
    s = (u >= u0) & (u < u0 + 0.5)
    a = s & (h > 7) & (v < 14) & (v > 5)
    b = s & (h > 3) & (h < 5) & (v > 11) & (v < 16)
    c = s & (h > 6.5) & (h < 10.4) & (v > -6) & (v < 5)
    f = lambda k, fn: ("%6.2f" % fn(v[k])) if k.any() else "     ."
    print("u %5.1f  N %s  porchN %s  S %s" % (u0, f(a, np.max), f(b, np.max), f(c, np.min)))
