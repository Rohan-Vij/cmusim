# prof.py TH ax a0 a1 b0 b1 step : profile along axis ax (u|v) from b0..b1 in steps, for points with other axis in a0..a1
#   prints n, z p50, p90, max per step
import sys, math
import numpy as np
P = np.load(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/webster_hall/src/_pts.npy")
TH = float(sys.argv[1]); ax = sys.argv[2]; a0, a1, b0, b1, st = [float(x) for x in sys.argv[3:8]]
zlo = float(sys.argv[8]) if len(sys.argv) > 8 else -99
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
A, B = (v, u) if ax == "u" else (u, v)
for b in np.arange(b0, b1, st):
    m = (A >= a0) & (A < a1) & (B >= b) & (B < b + st) & (z >= zlo)
    if m.sum():
        print(f"{b:8.2f} n{m.sum():4d} p10 {np.percentile(z[m],10):6.2f} p50 {np.percentile(z[m],50):6.2f} p90 {np.percentile(z[m],90):6.2f} max {z[m].max():6.2f}")
    else:
        print(f"{b:8.2f} -")
