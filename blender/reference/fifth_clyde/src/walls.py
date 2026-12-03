# Histogram of point positions across a face (wall-face returns) in a z band.
# usage: walls.py axis(u|v) a0 a1 (range along face) lo hi (search window across) zlo zhi
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/fifth_clyde/src/_pts.npy")
TH = 5.55
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s
v = -P[:, 0] * s + P[:, 1] * c
z = P[:, 2]
ax = sys.argv[1]
a0, a1, lo, hi, zlo, zhi = [float(x) for x in sys.argv[2:8]]
A, B = (u, v) if ax == "u" else (v, u)
m = (B >= a0) & (B < a1) & (A >= lo) & (A < hi) & (z >= zlo) & (z < zhi)
h, e = np.histogram(A[m], bins=np.arange(lo, hi + 1e-9, 0.2))
for k in range(len(h)):
    if h[k]:
        print(f"{e[k]:8.1f} {h[k]:5d} {'#' * min(80, h[k])}  zmed {np.median(z[m & (A >= e[k]) & (A < e[k + 1])]):.1f}")
