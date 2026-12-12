"""DSM / nDSM plot with the OSM rings: cd pipeline && uv run python ../blender/reference/pittsburgh_golf_club/src/plot_dsm.py"""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
def grid(k):
    g = r[k]; return np.array(g["z"]).reshape(g["ny"], g["nx"]), g
dsm, g = grid("dsm"); dem, _ = grid("dem")
ext = [g["x0"] - .5, g["x0"] + g["nx"] - .5, g["y0"] - .5, g["y0"] + g["ny"] - .5]
fig, ax = plt.subplots(1, 2, figsize=(22, 11))
for a, arr, t in ((ax[0], dsm, "dsm"), (ax[1], dsm - dem, "ndsm")):
    im = a.imshow(arr, origin="lower", extent=ext, cmap="turbo", vmin=(45 if t == "dsm" else 0), vmax=(66 if t == "dsm" else 18))
    for ring in r["footprint"]:
        p = np.array(ring + [ring[0]]); a.plot(p[:, 0], p[:, 1], "w-", lw=1)
    for n in r["neighbors"]:
        p = np.array(n.get("ring") or n.get("outer") or [[0, 0]]);
        if len(p) > 2: a.plot(p[:, 0], p[:, 1], "k--", lw=.7)
    a.set_title(t); plt.colorbar(im, ax=a, fraction=.04); a.grid(alpha=.3)
    a.set_xticks(np.arange(int(ext[0]) // 10 * 10, ext[1], 10)); a.set_yticks(np.arange(int(ext[2]) // 10 * 10, ext[3], 10))
    a.tick_params(labelsize=6)
fig.tight_layout(); fig.savefig(D / "renders" / "dsm.png", dpi=80)
