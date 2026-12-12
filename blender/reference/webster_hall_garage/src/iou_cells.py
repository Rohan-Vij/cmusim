# Run inside Blender (blender -b blender/webster_hall_garage.blend --python src/iou_cells.py): runs
# verify_against_lidar.py against ref_masked.json and prints a G-frame-free world map of the cells
# ('#' model + lidar, 'm' model only (within 1 m), 'L' lidar-only beyond 1 m, 'l' lidar-only within 1 m, 'M' model-only
# beyond 1 m) plus, for each L cell, the raw-point roughness (p90 - p10 > 1 m = tree canopy).
import json
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
R = ROOT + "/blender/reference/webster_hall_garage/"
g = {"REF_JSON": R + "ref_masked.json", "MODEL_COLLECTION": "WEBSTER_HALL_GARAGE", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
dsm = g["ref"]["dsm"]
only_l, only_m, cov_m, cov_l = set(g["only_lidar"]), set(g["only_model"]), g["cov_m"], g["cov_l"]
P = np.load(R + "src/_pts.npy")
allc = cov_m | cov_l
i0, i1 = min(i for i, _ in allc), max(i for i, _ in allc)
j0, j1 = min(j for _, j in allc), max(j for _, j in allc)
tree = rough = 0
for j in range(j1, j0 - 1, -1):
    row = ""
    for i in range(i0, i1 + 1):
        c = (i, j)
        if c in only_l:
            x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
            m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
            z = P[m, 2]
            t = len(z) > 3 and np.percentile(z, 90) - np.percentile(z, 10) > 1.0
            tree += t
            row += "T" if t else "L"
        elif c in only_m:
            row += "M"
        elif c in cov_m and c in cov_l:
            row += "#"
        elif c in cov_m:
            row += "m"
        elif c in cov_l:
            row += "l"
        else:
            row += "."
    print(f"MAP {dsm['y0'] + j * dsm['cell']:6.0f} {row}")
print("MAP x0", dsm["x0"] + i0 * dsm["cell"])
print("IOU", g["result"]["iou_lidar_tolerant"], "L", len(only_l), "trees", tree, "M", len(only_m))
# lidar-only cells by zone: within 2 m of the garage's own OSM outline vs further out (street trees on N Bellefield Ave /
# N Dithridge St, the yard north of the block, neighbour wall smear)
near = sum(1 for (i, j) in only_l if g["near_footprint"](dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"], 2.0))
union = len(cov_m | cov_l)
print("ZONES L_near2m", near, "L_far", len(only_l) - near, "union", union,
      "iou_without_far", round(1 - (near + len(only_m)) / max(union - (len(only_l) - near), 1), 4))
import math as _m
_C, _S = _m.cos(_m.radians(22.25)), _m.sin(_m.radians(22.25))
for (i, j) in sorted(only_l):
    x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
    if g["near_footprint"](x, y, 2.0):
        m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
        z = P[m, 2]
        u, v = (x + 524.766) * _C + (y - 257.883) * _S, -(x + 524.766) * _S + (y - 257.883) * _C
        print("NEAR x %.0f y %.0f  u %6.1f v %6.1f  dsm %.1f  n %d  z p10/p50/p90 %s" % (
            x, y, u, v, dsm["z"][j * dsm["nx"] + i], len(z),
            np.round(np.percentile(z, [10, 50, 90]), 1) if len(z) else "-"))
