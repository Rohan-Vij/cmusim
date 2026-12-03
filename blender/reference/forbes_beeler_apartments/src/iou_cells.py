# Map + classification of verify's disagreement cells, using verify_against_lidar.py's own cell sets (run in Blender):
#   blender -b blender/forbes_beeler_apartments.blend --python blender/reference/forbes_beeler_apartments/src/iou_cells.py
# Map (world grid, x east, y north): '#' model+lidar, 'm' model-only beyond 1 m, 'L' lidar-only beyond 1 m,
#   'l' lidar-only within 1 m of the model, '+' model-only within 1 m, '.' compared cell without structure.
# Each lidar-only cell is classed from its raw points: rough (p90-p10 > 1 m: tree crown) or flat (structure).
import json
import math
from collections import Counter

import numpy as np

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_beeler_apartments", "FORBES_BEELER_APARTMENTS"
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
cov_m, cov_l = g["cov_m"], g["cov_l"]
only_l, only_m = set(g["only_lidar"]), set(g["only_model"])
ref = g["ref"]
dsm, dem = ref["dsm"], ref["dem"]
nx, ny = dsm["nx"], dsm["ny"]
TH = -5.49
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.load(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy")
ii = np.round(P[:, 0] - dsm["x0"]).astype(int)
jj = np.round(P[:, 1] - dsm["y0"]).astype(int)
keyed = {}
for a, b, z in zip(ii, jj, P[:, 2]):
    if (a, b) in only_l:
        keyed.setdefault((a, b), []).append(z)
kinds = Counter()
rows = []
for (a, b) in sorted(only_l):
    x, y = dsm["x0"] + a, dsm["y0"] + b
    u, v = x * c + y * s, -x * s + y * c
    zs = np.array(keyed.get((a, b), []))
    if len(zs) == 0:
        k = "nopts"
    else:
        k = "rough" if np.percentile(zs, 90) - np.percentile(zs, 10) > 1.0 else "flat"
    kinds[k] += 1
    rows.append((k, round(u, 1), round(v, 1), round(dsm["z"][b * nx + a], 2), round(dem["z"][b * nx + a], 2),
                 round(float(np.median(zs)), 2) if len(zs) else None, len(zs)))


def region(u, v):
    if u < 431.0:
        return "W of the bar W end"
    if u > 579.5 + 0.1177 * (v + 1.0) - 0.0 and v > -50:
        return "E of the Beeler face (slope shrubs / trees)"
    if v > 0.6 or (u < 524.0 and v > -12.6):
        return "N of the building (wooded hillside / path shrubs)"
    if v < -32.5:
        return "S of the Forbes face (street trees, porch front)"
    return "other"


reg = Counter()
for r in rows:
    reg[(region(r[1], r[2]), r[0])] += 1
for k in sorted(reg):
    print("REGION", k, reg[k])
print("RESULT", json.dumps({k: g["result"][k] for k in ("iou_lidar_tolerant", "roof_residual_median_abs",
                                                         "roof_residual_p95_abs", "cells_model_only_beyond_1m")}))
print("lidar-only", len(only_l), dict(kinds), "model-only", len(only_m))
for r in rows:
    if r[0] != "rough":
        print("  L", r)
for (a, b) in sorted(only_m):
    x, y = dsm["x0"] + a, dsm["y0"] + b
    print("  M", round(x * c + y * s, 1), round(-x * s + y * c, 1), "dsm", dsm["z"][b * nx + a], "dem", dem["z"][b * nx + a])
js = sorted({b for _, b in cov_m | cov_l | only_l})
i0 = min(a for a, _ in cov_m | cov_l) - 1
i1 = max(a for a, _ in cov_m | cov_l) + 2
near_l = cov_l - cov_m
near_m = cov_m - cov_l
for b in range(max(js), min(js) - 1, -1):
    row = ""
    for a in range(i0, i1):
        k = (a, b)
        row += ("#" if k in cov_m and k in cov_l else "L" if k in only_l else "m" if k in only_m else
                "l" if k in near_l else "+" if k in near_m else " ")
    print(f"{dsm['y0'] + b:6.0f} {row}")
print("x0", dsm["x0"] + i0)
