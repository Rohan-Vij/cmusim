# Edge extents of 5216 Forbes per strip (grid G): min/max of the coordinate over the points of a class.
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_5216/src/_pts.npy"); u, v, h = P.T
def ext(name, m, col):
    a = np.sort({"u": u, "v": v}[col][m])
    if len(a) == 0: print(name, "none"); return
    print("%-34s n %3d %s min %.2f p5 %.2f p50 %.2f p95 %.2f max %.2f" % (name, len(a), col, a[0], *np.percentile(a, [5, 50, 95]), a[-1]))
H = (u > -3) & (u < 16) & (v > -4) & (v < 9)
ext("main roof S rake v", H & (u > 1) & (u < 8) & (v < 1) & (h > 6.2), "v")
ext("main roof N rake v", H & (u > 1) & (u < 8) & (v > 5) & (h > 6.2), "v")
ext("main roof W eave u", H & (v > -1) & (v < 6.5) & (u < 2) & (h > 6.0), "u")
ext("pent u", H & (v > -1) & (v < 6.5) & (u < 1.2) & (h > 3.3) & (h < 5.8), "u")
ext("pent v", H & (u < 0.3) & (h > 3.3) & (h < 4.6), "v")
ext("S wall-face v (u1-8,h1-5.8)", H & (u > 1) & (u < 8) & (v < -0.7) & (h < 5.8) & (h > 1), "v")
ext("N wall-face v (u1-8,h1-5.8)", H & (u > 1) & (u < 8) & (v > 6.0) & (h < 5.8) & (h > 1), "v")
ext("wing N wall-face v", H & (u > 9.5) & (u < 13) & (v > 6) & (h < 3.7) & (h > 0.5), "v")
ext("wing S wall-face v", H & (u > 9.8) & (u < 13) & (v < 1) & (h < 3.5) & (h > 0.5), "v")
ext("wing S eave v (h>3.6)", H & (u > 9.8) & (u < 13) & (v < 1.0) & (h > 3.6), "v")
ext("wing N eave v (h>3.6)", H & (u > 9.8) & (u < 13) & (v > 5.5) & (h > 3.6), "v")
ext("wing E rake u (h>3.7)", H & (v > -0.2) & (v < 6.6) & (u > 12) & (h > 3.7), "u")
ext("wing E wall-face u", H & (v > 0) & (v < 6.5) & (u > 12.5) & (u < 14) & (h < 3.7) & (h > 0.6), "u")
ext("main E? wall-face u (v<-0.2,h<3.6)", H & (u > 7.5) & (u < 10.5) & (v < -0.1) & (v > -2) & (h < 3.6) & (h > 0.5), "u")
ext("SE hood v", H & (u > 8) & (u < 10.5) & (v < 0) & (h > 3.6) & (h < 5), "v")
ext("SE hood u", H & (u > 7.5) & (u < 11) & (v < -0.3) & (v > -1.8) & (h > 3.6) & (h < 5), "u")
k = H & (u > 14) & (h > 0.5)
print("front (u>14) pts", k.sum(), "h p50 %.2f" % np.median(h[k]))
