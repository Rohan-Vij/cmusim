# Rooftop-object clusters on the Union Grill roof (points h > 3.85 inside the roof, 0.25 m grid connectivity).
import numpy as np
from collections import deque
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_413/src/_pts.npy")
u, v, h = P.T
m = (u > 1.9) & (u < 33.2) & (v > -16.55) & (v < -9.05) & (h > 3.85) & (h < 7)
Q = P[m]
cells = {}
for i, (a, b, z) in enumerate(Q):
    cells.setdefault((int(np.floor(a / 0.25)), int(np.floor(b / 0.25))), []).append(i)
seen, out = set(), []
for c0 in cells:
    if c0 in seen: continue
    comp, dq = [], deque([c0]); seen.add(c0)
    while dq:
        c = dq.popleft(); comp += cells[c]
        for di in (-2, -1, 0, 1, 2):
            for dj in (-2, -1, 0, 1, 2):
                n = (c[0] + di, c[1] + dj)
                if n in cells and n not in seen:
                    seen.add(n); dq.append(n)
    R = Q[comp]
    out.append((len(R), R[:, 0].min(), R[:, 0].max(), R[:, 1].min(), R[:, 1].max(), np.median(R[:, 2]), np.percentile(R[:, 2], 90), R[:, 2].max()))
for o in sorted(out, key=lambda o: o[1]):
    print("n%4d u %6.2f..%6.2f v %6.2f..%6.2f h p50 %.2f p90 %.2f max %.2f" % o)
