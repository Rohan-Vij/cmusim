"""Height map of the lidar around the bell tower in a rotated frame (analysis helper, not part of the model).
    python lidar_grid.py [cell] [theta_deg] [cx cy half]"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parents[1]
r = json.load(open(HERE / "ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
np.save(HERE / "src" / "_pts.npy", P)
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
th = np.radians(float(sys.argv[2])) if len(sys.argv) > 2 else 0.0
cx, cy, half = (map(float, sys.argv[3:6])) if len(sys.argv) > 5 else (-539.4, 203.3, 8.0)
dx, dy = P[:, 0] - cx, P[:, 1] - cy
u = dx * np.cos(th) + dy * np.sin(th); v = -dx * np.sin(th) + dy * np.cos(th)
m = (abs(u) < half) & (abs(v) < half)
u, v, z = u[m], v[m], P[m, 2]
n = int(2 * half / cell)
G = np.full((n, n), np.nan)
iu = ((u + half) / cell).astype(int); iv = ((v + half) / cell).astype(int)
for i, j, zz in zip(iu, iv, z):
    if np.isnan(G[j, i]) or zz > G[j, i]:
        G[j, i] = zz
print(f"centre ({cx},{cy}) theta {np.degrees(th):.1f} cell {cell}; rows top=+v; max z")
print("       " + "".join(f"{-half + i * cell:>5.1f}" for i in range(n)))
for j in range(n - 1, -1, -1):
    print(f"{-half + j * cell:6.1f} " + "".join("    ." if np.isnan(x) else f"{x:5.1f}" for x in G[j]))
