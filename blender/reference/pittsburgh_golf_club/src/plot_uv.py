"""Max-z raster of the lidar points in a rotated (u, v) frame, with OSM rings.
cd pipeline && uv run --with matplotlib python ../blender/reference/pittsburgh_golf_club/src/plot_uv.py <th_deg> <u0> <u1> <v0> <v1> <out> [vmin vmax]"""
import json, sys, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
th = math.radians(float(sys.argv[1])); u0, u1, v0, v1 = map(float, sys.argv[2:6]); out = sys.argv[6]
vmin, vmax = (float(sys.argv[7]), float(sys.argv[8])) if len(sys.argv) > 8 else (44, 66)
C, S = math.cos(th), math.sin(th)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C
res = 0.5
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
nx, ny = int((u1 - u0) / res), int((v1 - v0) / res)
G = np.full((ny, nx), np.nan)
ix = ((U[m] - u0) / res).astype(int); iy = ((V[m] - v0) / res).astype(int); z = P[m, 2]
o = np.argsort(z); G[iy[o], ix[o]] = z[o]
fig, ax = plt.subplots(figsize=(18, 18 * ny / nx + 1))
im = ax.imshow(G, origin="lower", extent=(u0, u1, v0, v1), cmap="turbo", vmin=vmin, vmax=vmax)
plt.colorbar(im, ax=ax, shrink=.6)
for ring in r["footprint"]:
    a = np.array(ring + [ring[0]]); ax.plot(a[:, 0] * C + a[:, 1] * S, -a[:, 0] * S + a[:, 1] * C, "w-", lw=1)
ax.set_xticks(np.arange(math.ceil(u0), u1, 2)); ax.set_yticks(np.arange(math.ceil(v0), v1, 2))
ax.tick_params(labelsize=6); ax.grid(alpha=.35)
ax.set_xlim(u0, u1); ax.set_ylim(v0, v1)
plt.savefig(D / "renders" / out, dpi=70, bbox_inches="tight")
