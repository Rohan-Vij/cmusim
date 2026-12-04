# Top view of ref.json: DSM height above DEM, coloured, with the OSM outlines. Writes renders/top_hag.png
import json, sys
import numpy as np
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path(__file__).resolve().parents[1]
r = json.loads((D / "ref.json").read_text())
P = np.array(r["points"], dtype=np.float32).reshape(-1, 3)
np.save(D / "src" / "_pts.npy", P)
def grid(g): return np.array(g["z"]).reshape(g["ny"], g["nx"])
dsm, dem = grid(r["dsm"]), grid(r["dem"])
g = r["dsm"]; x0, y0, c = g["x0"], g["y0"], g["cell"]
ext = [x0, x0 + g["nx"] * c, y0, y0 + g["ny"] * c]
fig, ax = plt.subplots(1, 2, figsize=(22, 10))
im = ax[0].imshow(dsm - dem, origin="lower", extent=ext, cmap="turbo", vmin=0, vmax=18)
plt.colorbar(im, ax=ax[0]); ax[0].set_title("DSM - DEM")
im = ax[1].imshow(dsm, origin="lower", extent=ext, cmap="turbo", vmin=float(sys.argv[1]) if len(sys.argv) > 1 else 8, vmax=float(sys.argv[2]) if len(sys.argv) > 2 else 30)
plt.colorbar(im, ax=ax[1]); ax[1].set_title("DSM z")
for a in ax:
    for ring in r["footprint"]:
        q = np.array(ring + [ring[0]]); a.plot(q[:, 0], q[:, 1], "w-", lw=0.8)
    for n in r["neighbors"]:
        q = np.array(n["outer"] + [n["outer"][0]]); a.plot(q[:, 0], q[:, 1], "k--", lw=0.6)
    a.set_xticks(range(int(ext[0]) // 10 * 10, int(ext[1]), 10), minor=True); a.grid(True, which="both", lw=0.2)
plt.tight_layout(); plt.savefig(D / "renders" / "top_hag.png", dpi=80)
print(P.shape, P[:, 2].min(), P[:, 2].max())
