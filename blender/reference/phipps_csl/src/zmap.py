# text raster of a percentile of lidar z per cell (world x/y). usage: zmap.py x0 x1 y0 y1 cell [pct]
import sys, numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1]
P = np.load(D / "src" / "_pts.npy")
x0, x1, y0, y1, c = map(float, sys.argv[1:6]); pc = float(sys.argv[6]) if len(sys.argv) > 6 else 90
nx, ny = int(round((x1 - x0) / c)), int(round((y1 - y0) / c))
print("      " + "".join(f"{x0 + i * c:>6.0f}" for i in range(0, nx, 1)))
for j in range(ny - 1, -1, -1):
    ya = y0 + j * c
    row = []
    for i in range(nx):
        xa = x0 + i * c
        m = (P[:, 0] >= xa) & (P[:, 0] < xa + c) & (P[:, 1] >= ya) & (P[:, 1] < ya + c)
        row.append(f"{np.percentile(P[m, 2], pc):6.1f}" if m.sum() > 2 else "     .")
    print(f"{ya:6.0f}" + "".join(row))
