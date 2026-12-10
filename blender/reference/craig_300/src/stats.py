# Height stats of returns inside rectangles (u0 u1 v0 v1), given as args: name:u0,u1,v0,v1 ...
import sys
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
u, v, h = np.load(ROOT + "/blender/reference/craig_300/src/_pts.npy").T
for a in sys.argv[1:]:
    n, b = a.split(":"); u0, u1, v0, v1 = map(float, b.split(","))
    m = (u > u0) & (u < u1) & (v > v0) & (v < v1)
    z = np.sort(h[m])
    if len(z) == 0: print(n, "none"); continue
    q = lambda p: z[min(len(z) - 1, int(len(z) * p))]
    hist = np.histogram(z, bins=np.arange(np.floor(z[0]), np.ceil(z[-1]) + 0.5, 0.5))
    top = sorted(zip(hist[0], hist[1]), reverse=True)[:4]
    print(f"{n:12s} n={len(z):5d} p5 {q(.05):6.2f} p25 {q(.25):6.2f} p50 {q(.5):6.2f} p75 {q(.75):6.2f} p95 {q(.95):6.2f} max {z[-1]:6.2f} modes {[(int(c), float(e)) for c, e in top]}")
