# writes renders/dsm.png (DSM HAG) and renders/pts.png (lidar max z per 0.5 m) with the OSM outline
import json, sys
import numpy as np
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
P = np.array(r["points"], float).reshape(-1, 3)
np.save(D / "src" / "_pts.npy", P)
fp = np.array(r["footprint"][0])
def grid(g):
    return np.array(g["z"], float).reshape(g["ny"], g["nx"])
dsm, dem = grid(r["dsm"]), grid(r["dem"])
g = r["dsm"]; ext = [g["x0"], g["x0"] + g["nx"], g["y0"], g["y0"] + g["ny"]]
fig, ax = plt.subplots(1, 2, figsize=(22, 10))
for a, img, t in ((ax[0], dsm, "DSM"), (ax[1], dem, "DEM")):
    im = a.imshow(img, origin="lower", extent=ext, cmap="turbo")
    a.plot(*np.vstack([fp, fp[:1]]).T, "w-", lw=1.5)
    for n in r["neighbors"]:
        o = np.array(n["outer"]); a.plot(*np.vstack([o, o[:1]]).T, "k--", lw=0.8)
    plt.colorbar(im, ax=a); a.set_title(t); a.grid(alpha=.3)
plt.savefig(D / "renders" / "dsm.png", dpi=70, bbox_inches="tight")
fig, a = plt.subplots(figsize=(14, 12))
a.scatter(P[:, 0], P[:, 1], c=P[:, 2], s=0.4, cmap="turbo", vmin=0, vmax=20)
a.plot(*np.vstack([fp, fp[:1]]).T, "k-", lw=1)
a.set_xlim(-305, -230); a.set_ylim(-780, -715); a.set_aspect("equal"); a.grid(alpha=.4)
a.set_xticks(np.arange(-305, -229, 5)); a.set_yticks(np.arange(-780, -714, 5))
plt.savefig(D / "renders" / "pts.png", dpi=70, bbox_inches="tight")
print(P.shape, P[:, 2].min(), P[:, 2].max())
