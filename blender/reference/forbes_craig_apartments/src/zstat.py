# zstat.py u0 u1 v0 v1 [zlo zhi] -> z percentiles of points in a grid-G box
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_craig_apartments/src/_pts.npy")
TH = float(__import__("os").environ.get("TH", "18.7"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
a = [float(x) for x in sys.argv[1:]]
u0, u1, v0, v1 = a[:4]; zlo, zhi = (a[4], a[5]) if len(a) > 5 else (-99, 999)
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= zlo) & (z < zhi)
print(f"n {m.sum()} p5/25/50/75/95/max", np.round(np.percentile(z[m], [5, 25, 50, 75, 95, 100]), 2) if m.sum() else "")
