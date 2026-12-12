# coded max height grid around the pavilion: python src/hgrid.py [x0 x1 y0 y1 cell]
import json, sys, numpy as np
ref = json.load(open("ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
x0, x1, y0, y1, c = (float(a) for a in (sys.argv[1:6] if len(sys.argv) > 5 else (-612, -576, -296, -258, 1)))
m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
Q = P[m]
nx, ny = int((x1 - x0) / c), int((y1 - y0) / c)
G = np.full((ny, nx), np.nan)
for x, y, z in Q:
    i, j = int((x - x0) / c), int((y - y0) / c)
    if 0 <= i < nx and 0 <= j < ny:
        G[j, i] = z if np.isnan(G[j, i]) else max(G[j, i], z)
print("x0", x0, "cell", c, "cols", nx)
for j in range(ny - 1, -1, -1):
    row = "".join("  ." if np.isnan(v) else f"{v:3.0f}" for v in G[j])
    print(f"{y0 + j * c:7.1f} {row}")
