# Map + classification of verify's disagreement cells, using verify_against_lidar.py's own cell sets (run in Blender):
#   blender -b blender/forbes_craig_apartments.blend --python blender/reference/forbes_craig_apartments/src/iou_cells.py
# Map (world grid, x east, y north): '#' model+lidar, 'm' model-only beyond 1 m, 'L' lidar-only beyond 1 m,
#   'N' lidar-only inside a neighbour's OSM ring (ref.json neighbors), 'l' lidar-only within 1 m of the model,
#   '+' model-only within 1 m.
# Each other lidar-only cell is classed from its raw points: rough (p90-p10 > 1 m: tree crown) or flat (structure),
# and by region in grid G (TH 18.7). Also prints a tolerant IoU with neighbour + tree cells masked out.
import json
import math
from collections import Counter

import numpy as np

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_craig_apartments", "FORBES_CRAIG_APARTMENTS"
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
cov_m, cov_l = g["cov_m"], g["cov_l"]
only_l, only_m = set(g["only_lidar"]), set(g["only_model"])
ref = g["ref"]
dsm, dem = ref["dsm"], ref["dem"]
nx, ny = dsm["nx"], dsm["ny"]
TH = 18.7
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = np.load(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy")
ii = np.round(P[:, 0] - dsm["x0"]).astype(int)
jj = np.round(P[:, 1] - dsm["y0"]).astype(int)
keyed = {}
for a, b, z in zip(ii, jj, P[:, 2]):
    if (a, b) in only_l:
        keyed.setdefault((a, b), []).append(z)


def pir(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def neighbour(x, y):
    for nb in ref["neighbors"]:
        if pir(x, y, nb["outer"]):
            return nb.get("name") or nb["id"]
    return None


def region(u, v):
    # the model outline (massing.py MAIN_RING) grown by 1 m: anything here would be a missed part of the building
    if -329.15 < u < -290.9 and 39.15 < v < 60.2 and v < 55.8 + 0.30 * (u + 328.15) + 1.05:
        return "within 1 m of the model walls"
    if v < 40.0:
        return "S of the Forbes face (street trees / sidewalk)"
    if v > 59.3:
        return "N of the N face (rear patio trees)"
    if u < -328.3:
        return "W of the W face"
    if u > -291.8:
        return "E of the E party wall"
    return "over the footprint"


kinds = Counter()
rows = []
for (a, b) in sorted(only_l):
    x, y = dsm["x0"] + a, dsm["y0"] + b
    u, v = x * c + y * s, -x * s + y * c
    nb = neighbour(x, y)
    zs = np.array(keyed.get((a, b), []))
    if nb:
        k = "neighbour:" + nb
    elif len(zs) == 0:
        k = "nopts"
    else:
        k = "rough" if np.percentile(zs, 90) - np.percentile(zs, 10) > 1.0 else "flat"
    kinds[k] += 1
    rows.append((k, region(u, v), round(u, 1), round(v, 1), round(dsm["z"][b * nx + a], 2),
                 round(dem["z"][b * nx + a], 2), round(float(np.median(zs)), 2) if len(zs) else None, len(zs)))

reg = Counter((r[1], r[0]) for r in rows)
for k in sorted(reg):
    print("REGION", k, reg[k])
masked = {(a, b) for (a, b), r in zip(sorted(only_l), rows) if r[0].startswith("neighbour") or r[0] == "rough"}
union = (cov_m | cov_l) - masked
iou_masked = 1 - (len(only_l - masked) + len(only_m)) / max(len(union), 1)
print("RESULT", json.dumps({k: g["result"][k] for k in ("iou_lidar_tolerant", "roof_residual_median_abs",
                                                         "roof_residual_p95_abs", "cells_model_only_beyond_1m")}),
      "iou_tolerant_masked", round(iou_masked, 4))
print("lidar-only", len(only_l), dict(kinds), "model-only", len(only_m))
for r in rows:
    if r[0] in ("flat", "nopts"):
        print("  L", r)
for (a, b) in sorted(only_m):
    x, y = dsm["x0"] + a, dsm["y0"] + b
    print("  M", round(x * c + y * s, 1), round(-x * s + y * c, 1), "dsm", dsm["z"][b * nx + a], "dem", dem["z"][b * nx + a])
allc = cov_m | cov_l | only_l
js = sorted({b for _, b in allc})
i0 = min(a for a, _ in allc) - 1
i1 = max(a for a, _ in allc) + 2
near_l = cov_l - cov_m
near_m = cov_m - cov_l
nbset = {(a, b) for (a, b), r in zip(sorted(only_l), rows) if r[0].startswith("neighbour")}
for b in range(max(js), min(js) - 1, -1):
    row = ""
    for a in range(i0, i1):
        k = (a, b)
        row += ("#" if k in cov_m and k in cov_l else "N" if k in nbset else "L" if k in only_l else
                "m" if k in only_m else "l" if k in near_l else "+" if k in near_m else " ")
    print(f"{dsm['y0'] + b:6.0f} {row}")
print("x0", dsm["x0"] + i0)
