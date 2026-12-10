# Cross-wall profiles: returns in a strip, binned along one axis; prints n and h percentiles per bin.
import sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
u, v, h = np.load(ROOT + "/blender/reference/craig_300/src/_pts.npy").T
axis = sys.argv[1]; a0, a1, step = map(float, sys.argv[2:5]); b0, b1 = map(float, sys.argv[5:7])
hmin = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0
a, b = (u, v) if axis == "u" else (v, u)
print(f"profile along {axis} {a0}..{a1}, other in {b0}..{b1}, h>{hmin}")
for x in np.arange(a0, a1, step):
    m = (a >= x) & (a < x + step) & (b > b0) & (b < b1) & (h > hmin)
    z = np.sort(h[m])
    if len(z) == 0: print(f"{x:7.2f}  -"); continue
    q = lambda p: z[min(len(z) - 1, int(len(z) * p))]
    print(f"{x:7.2f} n={len(z):4d}  min {z[0]:6.2f} p10 {q(.1):6.2f} p50 {q(.5):6.2f} p90 {q(.9):6.2f} max {z[-1]:6.2f}")
