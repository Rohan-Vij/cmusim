# renders/cells.png: lidar points (z colour), OSM outline, lidar-only cells (red) / model-only (blue) from cells.json
import json, numpy as np
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = Path(__file__).resolve().parents[1]
P = np.load(D / "src" / "_pts.npy"); r = json.load(open(D / "ref.json")); d = json.load(open(D / "renders" / "cells.json"))
fp = np.array(r["footprint"][0])
fig, a = plt.subplots(figsize=(13, 11))
a.scatter(P[:, 0], P[:, 1], c=P[:, 2], s=0.3, cmap="turbo", vmin=0, vmax=17)
a.plot(*np.vstack([fp, fp[:1]]).T, "k-", lw=1.2)
for t in d["lidar_only"]:
    a.add_patch(plt.Rectangle((t[0] - .5, t[1] - .5), 1, 1, fc="none", ec="r", lw=.8))
for t in d["model_only"]:
    a.add_patch(plt.Rectangle((t[0] - .5, t[1] - .5), 1, 1, fc="none", ec="b", lw=.8))
a.set_xlim(-305, -235); a.set_ylim(-778, -722); a.set_aspect("equal"); a.grid(alpha=.3)
plt.savefig(D / "renders" / "cells.png", dpi=65, bbox_inches="tight")
