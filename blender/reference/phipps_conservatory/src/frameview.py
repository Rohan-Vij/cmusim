# Max-z raster of the lidar points in the building frame (TH from east), with the OSM outline.
# usage: frameview.py TH u0 u1 v0 v1 cell zmin zmax out.png
import json, sys, math
import numpy as np
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path(__file__).resolve().parents[1]
P = np.load(D / "src" / "_pts.npy")
TH, u0, u1, v0, v1, cell, zmin, zmax = [float(a) for a in sys.argv[1:9]]
out = sys.argv[9]
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
nu, nv = int((u1 - u0) / cell), int((v1 - v0) / cell)
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
I = ((u[m] - u0) / cell).astype(int).clip(0, nu - 1); J = ((v[m] - v0) / cell).astype(int).clip(0, nv - 1)
G = np.full((nv, nu), np.nan)
np.fmax.at(G, (J, I), z[m])
r = json.loads((D / "ref.json").read_text())
fig, ax = plt.subplots(figsize=((u1 - u0) * 0.2 + 2, (v1 - v0) * 0.2 + 1))
im = ax.imshow(G, origin="lower", extent=[u0, u1, v0, v1], cmap="turbo", vmin=zmin, vmax=zmax, interpolation="nearest")
plt.colorbar(im, ax=ax, fraction=0.03)
for ring in r["footprint"]:
    q = np.array(ring + [ring[0]]); ax.plot(q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c, "w-", lw=0.7)
ax.set_xticks(np.arange(math.ceil(u0 / 10) * 10, u1, 10)); ax.set_yticks(np.arange(math.ceil(v0 / 10) * 10, v1, 10))
ax.set_xticks(np.arange(math.ceil(u0 / 2) * 2, u1, 2), minor=True); ax.set_yticks(np.arange(math.ceil(v0 / 2) * 2, v1, 2), minor=True)
ax.grid(True, which="major", lw=0.4, color="k"); ax.grid(True, which="minor", lw=0.1, color="k")
ax.set_xlim(u0, u1); ax.set_ylim(v0, v1); ax.set_xlabel("u (43 deg, SW->NE)"); ax.set_ylabel("v (NW)")
plt.tight_layout(); plt.savefig(D / "renders" / out, dpi=90)
