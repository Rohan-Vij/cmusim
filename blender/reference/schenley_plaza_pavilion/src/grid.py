# coded grid of point z (min z per cell, to see the canopy under tree crowns): python src/grid.py x0 x1 y0 y1 cell [min|max]
import sys, numpy as np
P = np.load("src/_pts.npy")
x0, x1, y0, y1, c = (float(v) for v in sys.argv[1:6]); mode = sys.argv[6] if len(sys.argv) > 6 else "min"
nx, ny = int(round((x1 - x0) / c)), int(round((y1 - y0) / c))
G = np.full((ny, nx), np.nan)
m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
for x, y, z in P[m]:
    i, j = int((x - x0) / c), int((y - y0) / c)
    if i < nx and j < ny:
        v = G[j, i]
        G[j, i] = z if np.isnan(v) else (min(v, z) if mode == "min" else max(v, z))
code = lambda v: "." if np.isnan(v) else ("0123456789ABCDEFGHIJ"[min(int(v), 19)])
print("x0", x0, "cell", c)
for j in range(ny - 1, -1, -1):
    print(f"{y0 + (j + .5) * c:7.2f} " + "".join(code(v) for v in G[j]))
