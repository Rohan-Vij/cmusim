# Edge extremes per slice for craig_311 (grid G). python edges.py
import numpy as np, sys
A = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_311/src/_pts.npy"); u, v, z = A.T
ZMIN = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
B = (u > -243) & (u < -220) & (v > 59) & (v < 98) & (z > ZMIN)
print("W/E edges per v slice (z > %.1f)" % ZMIN)
for v0 in np.arange(60, 97, 2.0):
    m = B & (v >= v0) & (v < v0 + 2)
    if m.sum(): print(" v %5.1f  umin %.2f  umax %.2f  n %d" % (v0, u[m].min(), u[m].max(), m.sum()))
print("S/N edges per u slice")
for u0 in np.arange(-242, -221, 2.0):
    m = B & (u >= u0) & (u < u0 + 2)
    if m.sum(): print(" u %6.1f  vmin %.2f  vmax %.2f" % (u0, v[m].min(), v[m].max()))
