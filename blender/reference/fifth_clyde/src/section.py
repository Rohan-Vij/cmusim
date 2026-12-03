# Vertical section: points in a slab (other-axis range) plotted as (axis, z) occupancy at 0.5 m.
# usage: section.py axis(u|v) a0 a1 (slab range on other axis) lo hi zlo zhi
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
cell = 0.5
na, nz = int((hi - lo) / cell), int((zhi - zlo) / cell)
H = np.zeros((nz, na), int)
for a, h in zip(A[m], z[m]):
    H[int((h - zlo) / cell), int((a - lo) / cell)] += 1
for k in range(nz - 1, -1, -1):
    print(f"{zlo + k * cell:5.1f} " + "".join(" " if n == 0 else ("#" if n > 9 else str(n)) for n in H[k]))
print("      " + "".join("|" if (lo + i * cell) % 5 == 0 else " " for i in range(na)), "from", lo)
