# Find rooftop objects on craig_414: returns > 0.3 m above the fitted roof plane inside the outline, clustered at 0.25 m.
import numpy as np
from collections import deque
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_414/src/_pts.npy")
u, v, h = P.T
plane = 3.059 + 0.03103 * u + 0.00393 * v
wedge = np.where((v < 3.1) & (u < 4.7), 3.85 - 0.163 * (u - 0.3), 0)
base = np.maximum(plane, wedge)
m = (u > -1.2) & (u < 20.5) & (v > -0.25) & (v < 9.9) & (u > 0.65 - 0.24 * v) & (h - base > 0.3) & (h < 7)
cell = 0.25
idx = {}
for k in np.where(m)[0]:
    idx.setdefault((int(u[k] // cell), int(v[k] // cell)), []).append(k)
seen = set()
for key in sorted(idx):
    if key in seen: continue
    comp, dq = [], deque([key]); seen.add(key)
    while dq:
        a = dq.popleft(); comp += idx[a]
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                b = (a[0] + di, a[1] + dj)
                if b in idx and b not in seen: seen.add(b); dq.append(b)
    c = np.array(comp)
    if len(c) < 3: continue
    print("n %3d u %.2f..%.2f v %.2f..%.2f h p50 %.2f p90 %.2f max %.2f (above roof p50 %.2f)" % (
        len(c), np.percentile(u[c], 2), np.percentile(u[c], 98), np.percentile(v[c], 2), np.percentile(v[c], 98),
        np.median(h[c]), np.percentile(h[c], 90), h[c].max(), np.median(h[c] - base[c])))
