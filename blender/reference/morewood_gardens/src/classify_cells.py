"""Classify the lidar-only cells of the verify check (run in Blender, read-only, never saves):

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/morewood_gardens.blend \
        --python blender/reference/morewood_gardens/src/classify_cells.py

Runs blender/scripts/verify_against_lidar.py on MOREWOOD_GARDENS, then for every lidar-only cell (more than one
cell from the model) looks at the raw REF points in that 1 m cell:
  neighbour - inside (or within 1 m of) a neighbour footprint from ref.json (Morewood E-Tower, Stever House, ...)
  tree      - returns penetrate: z p90 - p10 > 1.0 m, or the lowest return is > 1.5 m below the top, or < 3 points
  solid     - anything else (a real structure the model is missing: fix it)
Prints the counts, the masked tolerant IoU and every 'solid' cell in the grid frame G (TH = -24.3).
"""
import json
import math

import numpy as np

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + r"/blender/reference/morewood_gardens/ref.json", "MODEL_COLLECTION": "MOREWOOD_GARDENS",
     "__name__": "__v__"}
exec(open(ROOT + r"/blender/scripts/verify_against_lidar.py").read(), g)
res, ref = g["result"], g["ref"]
only_lidar, only_model, cov_m, cov_l = g["only_lidar"], g["only_model"], g["cov_m"], g["cov_l"]
dsm, dem = ref["dsm"], ref["dem"]
nx, c = dsm["nx"], dsm["cell"]
P = np.array(ref["points"]).reshape(-1, 3)
TH = -24.3
cs, sn = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(x, y):
    return round(x * cs + y * sn, 1), round(-x * sn + y * cs, 1)


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def in_neighbour(x, y):
    for nb in ref["neighbors"]:
        if any(pip(x + dx, y + dy, nb["outer"]) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            return nb["name"] or nb["id"]
    return None


cls = {"neighbour": [], "tree": [], "solid": []}
for i, j in only_lidar:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
    nb = in_neighbour(x, y)
    m = (np.abs(P[:, 0] - x) <= c / 2) & (np.abs(P[:, 1] - y) <= c / 2)
    z = P[m, 2]
    if nb:
        cls["neighbour"].append((i, j, nb))
    elif len(z) < 3 or np.percentile(z, 90) - np.percentile(z, 10) > 1.0 or z.max() - z.min() > 1.5:
        cls["tree"].append((i, j))
    else:
        cls["solid"].append((i, j, G(x, y), round(zd, 2), round(zd - zg, 2), len(z)))


def dilate(cells, r=1):
    return {(a + di, b + dj) for (a, b) in cells for di in range(-r, r + 1) for dj in range(-r, r + 1)}


drop = {(a[0], a[1]) for a in cls["neighbour"] + cls["tree"]}
l2 = cov_l - drop
ol = l2 - dilate(cov_m)
om = cov_m - dilate(l2)
iou_masked = 1 - (len(ol) + len(om)) / max(len(cov_m | l2), 1)
drop_nb = {(a[0], a[1]) for a in cls["neighbour"]}
l3 = cov_l - drop_nb
iou_nb = 1 - (len(l3 - dilate(cov_m)) + len(cov_m - dilate(l3))) / max(len(cov_m | l3), 1)
print("CLASSIFY lidar_only", len(only_lidar), {k: len(v) for k, v in cls.items()},
      "iou_tolerant", res["iou_lidar_tolerant"], "neighbour-masked", round(iou_nb, 4),
      "neighbour+tree-masked", round(iou_masked, 4))
from collections import Counter
print("  neighbours:", Counter(n for _, _, n in cls["neighbour"]))
for s in sorted(cls["solid"], key=lambda t: t[2]):
    print("  solid G", s[2], "dsm", s[3], "h", s[4], "pts", s[5])
print("  model-only G", [G(dsm["x0"] + i * c, dsm["y0"] + j * c) for i, j in only_model])
print("  metrics", {k: res[k] for k in ("roof_residual_median_abs", "roof_residual_p95_abs", "iou_lidar_tolerant",
                                        "cells_lidar_only_beyond_1m", "cells_model_only_beyond_1m", "model_max_z",
                                        "dsm_max_in_footprint")})
