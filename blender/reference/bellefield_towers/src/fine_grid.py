"""Fine lidar max-z grid, 3 chars per cell (analysis helper).  python fine_grid.py cell x0 x1 y0 y1 [zmin]"""
import sys
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).resolve().parent / "_pts.npy")
cell, x0, x1, y0, y1 = map(float, sys.argv[1:6])
zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -1e9
nx, ny = int(round((x1 - x0) / cell)), int(round((y1 - y0) / cell))
G = np.full((ny, nx), np.nan)
m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1) & (P[:, 2] >= zmin)
Q = P[m]
ix = ((Q[:, 0] - x0) / cell).astype(int); iy = ((Q[:, 1] - y0) / cell).astype(int)
np.fmax.at(G, (iy, ix), Q[:, 2])
print("     " + "".join(f"{(x0 + i * cell) % 100:3.0f}" if i % 5 == 0 else "   " for i in range(nx)))
for j in range(ny - 1, -1, -1):
    print(f"{y0 + j * cell:5.1f}" + "".join("  ." if np.isnan(v) else f"{v:3.0f}" for v in G[j]))
