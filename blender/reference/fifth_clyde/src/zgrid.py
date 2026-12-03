# Print a 1 m max-z grid of the REF lidar points over the footprint bbox (+pad), for massing analysis.
import json, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/fifth_clyde/ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
np.save(ROOT + "/blender/reference/fifth_clyde/src/_pts.npy", P)
x0, x1, y0, y1 = [float(a) for a in sys.argv[1:5]] if len(sys.argv) > 4 else (-55, 0, 252, 322)
c = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
Q = P[m]
nx, ny = int((x1 - x0) / c), int((y1 - y0) / c)
G = np.full((ny, nx), np.nan)
for x, y, z in Q:
    i, j = int((x - x0) / c), int((y - y0) / c)
    if 0 <= i < nx and 0 <= j < ny:
        G[j, i] = z if np.isnan(G[j, i]) else max(G[j, i], z)
print("     " + "".join(f"{int(x0 + i * c) % 100:>3d}" if i % 5 == 0 else "   " for i in range(nx)))
for j in range(ny - 1, -1, -1):
    print(f"{y0 + j * c:6.0f} " + "".join("  ." if np.isnan(v) else f"{int(round(v)):3d}" for v in G[j]))
