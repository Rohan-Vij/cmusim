"""Cluster lidar points above a height in a u/v window into connected 0.5 m cells; print bbox + z stats per blob.
python src/blobs.py u0 u1 v0 v1 zmin [zmax]"""
import math, sys
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
pts = np.load(D / "src/_pts.npy")
TH = math.radians(5.0); C, S = math.cos(TH), math.sin(TH)
u = pts[:, 0] * C + pts[:, 1] * S; v = -pts[:, 0] * S + pts[:, 1] * C; z = pts[:, 2]
u0, u1, v0, v1, zmin = map(float, sys.argv[1:6]); zmax = float(sys.argv[6]) if len(sys.argv) > 6 else 99
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= zmin) & (z <= zmax)
cells = {}
for a, b, c in zip(u[m], v[m], z[m]):
    cells.setdefault((int((a - u0) // 0.5), int((b - v0) // 0.5)), []).append((a, b, c))
seen = set()
for k in sorted(cells):
    if k in seen: continue
    stack, blob = [k], []
    seen.add(k)
    while stack:
        c = stack.pop(); blob.append(c)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                n = (c[0] + di, c[1] + dj)
                if n in cells and n not in seen:
                    seen.add(n); stack.append(n)
    P = np.array([p for c in blob for p in cells[c]])
    if len(P) < 3: continue
    print("blob n%4d  u %8.2f..%8.2f  v %7.2f..%7.2f  z max %6.2f p50 %6.2f" % (len(P), P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].max(), np.median(P[:, 2])))
