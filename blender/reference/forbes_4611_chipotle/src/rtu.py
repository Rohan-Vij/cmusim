# Rooftop-object clusters on the rear (v 15.6..27.8) and front (v 0.5..14.6) roofs: connected 0.25 m cells of returns
# that stand above the roof plane by more than DZ. Prints n, u/v ranges (p2..p98), Z p50/p90 per cluster.
import numpy as np
from collections import deque
A = np.load(__file__.replace("rtu.py", "_pts.npy"))
u, v, z = A.T
def run(label, U0, U1, V0, V1, roof, DZ):
    m = (u > U0) & (u < U1) & (v > V0) & (v < V1) & (z > roof(v) + DZ)
    P = A[m]
    res = 0.25
    cells = {}
    for k, (uu, vv, zz) in enumerate(P):
        cells.setdefault((int(np.floor(uu / res)), int(np.floor(vv / res))), []).append(k)
    seen = set(); out = []
    for c0 in cells:
        if c0 in seen: continue
        q = deque([c0]); seen.add(c0); comp = []
        while q:
            c = q.popleft(); comp += cells[c]
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    n = (c[0] + di, c[1] + dj)
                    if n in cells and n not in seen:
                        seen.add(n); q.append(n)
        S = P[comp]
        if len(S) < 4: continue
        out.append((len(S), *np.percentile(S[:, 0], [2, 98]), *np.percentile(S[:, 1], [2, 98]), *np.percentile(S[:, 2], [50, 90])))
    print(label)
    for o in sorted(out, key=lambda o: o[3]):
        print("  n %3d  u %5.2f..%5.2f  v %5.2f..%5.2f  Z p50 %5.2f p90 %5.2f" % o)
run("rear roof (roof 7.55 - 0.016(v-16))", 0.9, 5.2, 15.6, 27.7, lambda v: 7.55 - 0.016 * (v - 16), 0.35)
run("front roof (roof 11.80 - 0.019 v)", 0.8, 5.2, 0.5, 14.6, lambda v: 11.80 - 0.019 * v, 0.25)
