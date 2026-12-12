# Edge extremes per 1 m slice in a rotated grid.
# usage: fit.py TH axis(u|v) side(min|max) a0 a1 b0 b1 zlo zhi
#   axis=u: slices along v in [b0,b1); reports min/max u of points with u in [a0,a1) per slice
#   axis=v: slices along u in [a0,a1); reports min/max v of points with v in [b0,b1) per slice
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/warwick_plaza/src/_pts.npy")
TH = float(sys.argv[1]); axis, side = sys.argv[2], sys.argv[3]
a0, a1, b0, b1, zlo, zhi = [float(a) for a in sys.argv[4:10]]
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
m = (u >= a0) & (u < a1) & (v >= b0) & (v < b1) & (z >= zlo) & (z < zhi)
u, v, z = u[m], v[m], z[m]
f = np.min if side == "min" else np.max
vals = []
if axis == "u":
    for b in np.arange(math.floor(b0), b1, 1.0):
        k = (v >= b) & (v < b + 1)
        if k.sum() > 3:
            e = f(u[k]); vals.append(e); print(f"v {b:7.1f} u {e:8.2f} n {k.sum()}")
else:
    for a in np.arange(math.floor(a0), a1, 1.0):
        k = (u >= a) & (u < a + 1)
        if k.sum() > 3:
            e = f(v[k]); vals.append(e); print(f"u {a:7.1f} v {e:8.2f} n {k.sum()}")
if vals:
    print("p10/p50/p90", np.percentile(vals, [10, 50, 90]).round(2))
