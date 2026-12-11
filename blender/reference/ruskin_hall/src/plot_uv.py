"""Plot lidar point tops in the plan frame (u along 43.6 deg, v along 133.6 deg) with the OSM outline.
Run from pipeline/: uv run --with matplotlib python ../blender/reference/ruskin_hall/src/plot_uv.py out.png res vmin vmax [u0 u1 v0 v1]"""
import json, sys, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
TH = math.radians(43.6); C, S = math.cos(TH), math.sin(TH)
def uv(x, y): return x * C + y * S, -x * S + y * C
out = sys.argv[1]; res = float(sys.argv[2]); vmin, vmax = float(sys.argv[3]), float(sys.argv[4])
P = np.array(r["points"]).reshape(-1, 3)
U, V = uv(P[:, 0], P[:, 1])
lim = [float(a) for a in sys.argv[5:9]] if len(sys.argv) > 8 else [U.min(), U.max(), V.min(), V.max()]
m = (U >= lim[0]) & (U <= lim[1]) & (V >= lim[2]) & (V <= lim[3])
U, V, Z = U[m], V[m], P[m, 2]
nx, ny = int((lim[1] - lim[0]) / res) + 1, int((lim[3] - lim[2]) / res) + 1
G = np.full((ny, nx), np.nan)
ix = ((U - lim[0]) / res).astype(int); iy = ((V - lim[2]) / res).astype(int)
o = np.argsort(Z); G[iy[o], ix[o]] = Z[o]
fig, ax = plt.subplots(figsize=(16, 12))
im = ax.imshow(G, origin="lower", extent=(lim[0], lim[0] + nx * res, lim[2], lim[2] + ny * res), cmap="turbo", vmin=vmin, vmax=vmax)
plt.colorbar(im, ax=ax, shrink=0.7)
fp = np.array(r["footprint"][0] + [r["footprint"][0][0]]); fu, fv = uv(fp[:, 0], fp[:, 1])
ax.plot(fu, fv, "w-", lw=1.2)
pp = D / "src/_plan.json"
if pp.exists():
    for k, poly in json.load(open(pp)).items():
        a = np.array(poly + [poly[0]]); ax.plot(a[:, 0], a[:, 1], "k-", lw=0.8)
step = 2 if lim[1] - lim[0] < 60 else 5
ax.set_xticks(np.arange(math.floor(lim[0]), lim[1], step)); ax.set_yticks(np.arange(math.floor(lim[2]), lim[3], step))
ax.tick_params(labelsize=6); ax.grid(alpha=0.3)
ax.set_xlim(lim[0], lim[1]); ax.set_ylim(lim[2], lim[3])
plt.savefig(out, dpi=80, bbox_inches="tight"); print(out)
