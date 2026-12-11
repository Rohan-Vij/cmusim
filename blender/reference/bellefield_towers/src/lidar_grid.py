"""Print a coarse height map of the lidar around Bellefield Towers (analysis helper, not part of the model).
    python blender/reference/bellefield_towers/src/lidar_grid.py [cell] [x0 x1 y0 y1]"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parents[1]
r = json.load(open(HERE / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
np.save(HERE / "src" / "_pts.npy", P)
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
if len(sys.argv) > 5:
    x0, x1, y0, y1 = map(float, sys.argv[2:6])
else:
    x0, x1, y0, y1 = P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max()
nx, ny = int((x1 - x0) / cell) + 1, int((y1 - y0) / cell) + 1
G = np.full((ny, nx), np.nan)
m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
Q = P[m]
ix = ((Q[:, 0] - x0) / cell).astype(int); iy = ((Q[:, 1] - y0) / cell).astype(int)
for i, j, z in zip(ix, iy, Q[:, 2]):
    if np.isnan(G[j, i]) or z > G[j, i]:
        G[j, i] = z
print(f"x0 {x0:.1f} y0 {y0:.1f} cell {cell}; rows top=north; values = max z rounded")
print("      " + "".join(f"{x0 + i * cell:>5.0f}" if i % 4 == 0 else "     " for i in range(nx)))
for j in range(ny - 1, -1, -1):
    print(f"{y0 + j * cell:6.0f} " + "".join("    ." if np.isnan(v) else f"{v:5.0f}" for v in G[j]))
