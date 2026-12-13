# Rooftop-object clusters for craig_420 in grid H: returns > 0.35 m above the local roof model
# (main deck hip: 12.55 at the deck edge rising to 13.05 on the ridge; corner block 9.33 / 9.58 / 9.72), clustered on
# a 0.25 m grid (8-connected). Prints extents p2..p98 and heights.
import numpy as np
from collections import deque
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/craig_420/src/_ptsH.npy")
a, b, h = P.T
def deck(a, b):
    return np.minimum(12.55 + 0.111 * np.minimum(a - 0.0, 9.0 - a), 13.05) * 0 + np.minimum(
        12.55 + 0.111 * np.minimum(np.minimum(a - 0.0, 9.0 - a), np.minimum(b + 16.4, -1.0 - b)), 13.05)
roof = np.full_like(h, np.nan)
inm = (a > 0.0) & (a < 9.0) & (b > -16.4) & (b < -1.0)
roof[inm] = deck(a[inm], b[inm])
cb = (a > -0.3) & (a < 11) & (b > -23.3) & (b < -16.9)
roof[cb & (a < 6.5) & (b > -19.6)] = 9.33
roof[cb & (a < 6.5) & (b <= -19.6)] = 9.58
roof[cb & (a >= 6.5)] = 9.72
k = ~np.isnan(roof) & (h > roof + 0.35)
A, B, Hh, R = a[k], b[k], h[k], roof[k]
ia, ib = np.floor(A / 0.25).astype(int), np.floor(B / 0.25).astype(int)
cells = {}
for i, (x, y) in enumerate(zip(ia, ib)):
    cells.setdefault((x, y), []).append(i)
seen = set(); out = []
for c0 in cells:
    if c0 in seen: continue
    q = deque([c0]); seen.add(c0); idx = []
    while q:
        c = q.popleft(); idx += cells[c]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                n = (c[0] + dx, c[1] + dy)
                if n in cells and n not in seen:
                    seen.add(n); q.append(n)
    idx = np.array(idx)
    if len(idx) >= 3:
        out.append((len(idx), np.percentile(A[idx], 2), np.percentile(A[idx], 98), np.percentile(B[idx], 2), np.percentile(B[idx], 98),
                    np.median(Hh[idx]), np.percentile(Hh[idx], 90), Hh[idx].max(), np.median(R[idx])))
for o in sorted(out, key=lambda t: -t[0]):
    print("n%4d a %.2f..%.2f b %.2f..%.2f h p50 %.2f p90 %.2f max %.2f (roof %.2f)" % o)
