"""Attribute the lidar-only cells of the verify check (after src/iou_dump.py has written hero/iou_cells.json).

    cd pipeline && uv run python ../blender/reference/mudge_house/src/iou_cells.py

Each lidar-only cell (world x/y, as verify samples it) is labelled from the raw returns within +-0.5 m:
  neighbour - inside another OSM outline in ref.json
  tree      - returns penetrate: p90 - p10 > 1.0 m or max - min > 1.5 m (the courtyard tree, the street trees on
              Fifth Ave / Morewood Ave, the trees along C's south and B's west walls)
  low_edge  - no raw returns or max under 3.1 m over grade: DSM smear next to a wall
  solid     - anything else (must be explained)
Prints counts, the tolerant IoU with each class removed, and every solid cell."""
import json
from collections import Counter
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parents[1]
r = json.load(open(HERE / "ref.json"))
d = json.load(open(HERE / "hero/iou_cells.json"))
P = np.array(r["points"]).reshape(-1, 3)
dem = r["dem"]


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i - 1]; x2, y2 = ring[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


others = [n["outer"] for n in r["neighbors"]]
lab = []
for x, y in d["only_lidar"]:
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[k, 2]
    i, j = int(round((x - dem["x0"]) / dem["cell"])), int(round((y - dem["y0"]) / dem["cell"]))
    zg = dem["z"][j * dem["nx"] + i]
    hag = float(z.max() - zg) if len(z) else 0.0
    if any(pip(x, y, o) for o in others):
        L = "neighbour"
    elif len(z) >= 3 and (np.percentile(z, 90) - np.percentile(z, 10) > 1.0 or z.max() - z.min() > 1.5):
        L = "tree"
    elif hag < 3.1 or len(z) == 0:
        L = "low_edge"
    elif z.max() > 22.6:
        L = "canopy_high"    # dense crown above every roof edge it touches (wing roofs 19.5 / 21.3 / cornice 22.3)
    else:
        L = "solid"
    lab.append((L, x, y, round(float(z.max()) if len(z) else -1, 2), round(hag, 2), len(z),
                round(float(np.percentile(z, 90) - np.percentile(z, 10)), 2) if len(z) else -1))
cnt = Counter(l[0] for l in lab)
res = d["result"]
print("lidar-only", len(lab), dict(cnt), "model-only", len(d["only_model"]))
U = (len(lab) + len(d["only_model"])) / max(1 - res["iou_lidar_tolerant"], 1e-9)
for drop in (("tree",), ("tree", "low_edge"), ("tree", "low_edge", "canopy_high"), ("tree", "low_edge", "canopy_high", "neighbour")):
    n = sum(cnt[k] for k in drop)
    print("IoU without", "+".join(drop), round(1 - (len(lab) - n + len(d["only_model"])) / (U - n), 4))
for l in lab:
    if l[0] == "solid":
        print("solid", l[1:])
