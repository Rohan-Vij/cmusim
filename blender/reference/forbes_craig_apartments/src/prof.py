# prof.py ax a0 a1 b0 b1 step zlo zhi -> per-slice (along ax) z p10/p50/p90/max and count, other axis in b0..b1
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_craig_apartments/src/_pts.npy")
TH = float(__import__("os").environ.get("TH", "18.7"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
ax = sys.argv[1]; a0, a1, b0, b1, st, zlo, zhi = [float(x) for x in sys.argv[2:9]]
A, B = (u, v) if ax == "u" else (v, u)
m0 = (B >= b0) & (B < b1) & (z >= zlo) & (z < zhi)
for a in np.arange(a0, a1, st):
    m = m0 & (A >= a) & (A < a + st)
    if m.sum():
        print(f"{a:8.2f} n{m.sum():5d}  " + " ".join(f"{q:6.2f}" for q in np.percentile(z[m], [10, 50, 90, 100])))
    else:
        print(f"{a:8.2f} -")
