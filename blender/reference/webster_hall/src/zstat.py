# zstat.py x0 x1 y0 y1 [zlo zhi] -> z percentiles of points in a world box
import sys
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/webster_hall/src/_pts.npy")
a = [float(x) for x in sys.argv[1:]]
x0, x1, y0, y1 = a[:4]; zlo, zhi = (a[4], a[5]) if len(a) > 5 else (-99, 999)
x, y, z = P[:, 0], P[:, 1], P[:, 2]
m = (x >= x0) & (x < x1) & (y >= y0) & (y < y1) & (z >= zlo) & (z < zhi)
print(f"n {m.sum()} p5/25/50/75/95/max", np.round(np.percentile(z[m], [5, 25, 50, 75, 95, 100]), 2) if m.sum() else "")
