"""Plot DSM-DEM heights with the OSM outline (and optional massing plan) for the massing pass.
Run from pipeline/: uv run python ../blender/reference/bellefield_hall/src/plot_dsm.py [out.png] [res]"""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
out = sys.argv[1] if len(sys.argv) > 1 else str(D / "renders/dsm.png")
res = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
P = np.array(r["points"]).reshape(-1, 3)
x0, y0 = P[:, 0].min(), P[:, 1].min()
nx, ny = int((P[:, 0].max() - x0) / res) + 1, int((P[:, 1].max() - y0) / res) + 1
G = np.full((ny, nx), np.nan)
ix = ((P[:, 0] - x0) / res).astype(int); iy = ((P[:, 1] - y0) / res).astype(int)
order = np.argsort(P[:, 2])
G[iy[order], ix[order]] = P[order, 2]
fig, ax = plt.subplots(figsize=(14, 14))
lim = [float(a) for a in sys.argv[3:7]] if len(sys.argv) > 6 and sys.argv[3] != "--plan" else None
im = ax.imshow(G, origin="lower", extent=(x0, x0 + nx * res, y0, y0 + ny * res), cmap="turbo", vmin=float(__import__("os").environ.get("VMIN","10")), vmax=float(__import__("os").environ.get("VMAX","50")))
plt.colorbar(im, ax=ax, shrink=0.7)
fp = np.array(r["footprint"][0] + [r["footprint"][0][0]])
ax.plot(fp[:, 0], fp[:, 1], "w-", lw=1.5)
for n in r["neighbors"]:
    o = np.array(n["outer"] + [n["outer"][0]]); ax.plot(o[:, 0], o[:, 1], "m-", lw=0.8)
pp = Path(__file__).with_name("_plan.json")
if pp.exists() and "--plan" in sys.argv:
    for k, v in json.load(open(pp)).items():
        a = np.array(v + [v[0]]); ax.plot(a[:, 0], a[:, 1], "k-", lw=1)
ax.set_xticks(np.arange(np.floor(x0 / 5) * 5, x0 + nx * res, 5)); ax.set_yticks(np.arange(np.floor(y0 / 5) * 5, y0 + ny * res, 5))
ax.tick_params(labelsize=6); ax.grid(alpha=0.3)
if lim:
    ax.set_xlim(lim[0], lim[1]); ax.set_ylim(lim[2], lim[3])
    ax.set_xticks(np.arange(lim[0], lim[1], 2)); ax.set_yticks(np.arange(lim[2], lim[3], 2))
plt.savefig(out, dpi=90, bbox_inches="tight")
print(out)
