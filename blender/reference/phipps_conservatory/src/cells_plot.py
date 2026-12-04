# plot renders/cells.json over the frame-P max-z raster -> renders/cells.png
import json, math
import numpy as np
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path(__file__).resolve().parents[1]
P = np.load(D / "src" / "_pts.npy")
C = json.loads((D / "renders" / "cells.json").read_text())
r = json.loads((D / "ref.json").read_text())
c, s = math.cos(math.radians(43)), math.sin(math.radians(43))
u0, u1, v0, v1, cell = -710, -550, -440, -262, 0.7
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c
nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
G = np.full((nv, nu), np.nan)
np.fmax.at(G, (((v[m] - v0) / cell).astype(int).clip(0, nv - 1), ((u[m] - u0) / cell).astype(int).clip(0, nu - 1)), P[m, 2])
fig, ax = plt.subplots(figsize=(22, 25))
ax.imshow(G, origin="lower", extent=[u0, u1, v0, v1], cmap="gray", vmin=10, vmax=32, interpolation="nearest")
for ring in r["footprint"]:
    q = np.array(ring + [ring[0]]); ax.plot(q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c, "y-", lw=0.8)
for key, col in (("lidar_only", "r"), ("model_only", "c")):
    a = np.array([(p[0], p[1]) for p in C[key]] or [(0, 0)])
    ins = np.array([p[2] for p in C[key]] or [False])
    ax.scatter(a[ins, 0], a[ins, 1], s=14, c=col, marker="s"); ax.scatter(a[~ins, 0], a[~ins, 1], s=8, c=col, marker="x")
ax.set_xlim(u0, u1); ax.set_ylim(v0, v1)
ax.set_xticks(np.arange(u0, u1, 10)); ax.set_yticks(np.arange(v0, v1, 10)); ax.grid(True, lw=0.3)
ax.set_title(str(C["metrics"]))
plt.tight_layout(); plt.savefig(D / "renders" / "cells.png", dpi=55)
ins = sum(1 for p in C["lidar_only"] if p[2]); print("lidar_only inside fp", ins, "outside", len(C["lidar_only"]) - ins)
