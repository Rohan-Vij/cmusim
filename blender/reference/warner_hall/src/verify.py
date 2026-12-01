"""Run the lidar check on WARNER_HALL (background Blender, read-only):
    blender -b blender/warner_hall.blend --python blender/reference/warner_hall/src/verify.py [-- --cells out.json]

Prints the shared metrics, plus `iou_lidar_tolerant_no_trees`: the same edge-tolerant IoU after dropping lidar cells
that are tree canopy (raw-point z 10-90 % spread > 1.0 m inside the 1 m cell, or 3x3 DSM std > 0.6 m). Warner Hall
stands in a ring of street / lawn trees (Forbes, the east lawn, the south walk), so the raw IoU is dominated by crowns.
"""
import json
import sys

import numpy as np

g = {"REF_JSON": r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/warner_hall/ref.json",
     "MODEL_COLLECTION": "WARNER_HALL", "__name__": "__v__"}
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/scripts/verify_against_lidar.py").read(), g)
res = dict(g["result"])

ref, d, c = g["ref"], g["dsm"], g["c"]
nx, ny = d["nx"], d["ny"]
P = np.array(ref["points"]).reshape(-1, 3)
I = np.floor((P[:, 0] - d["x0"]) / c + 0.5).astype(int)
J = np.floor((P[:, 1] - d["y0"]) / c + 0.5).astype(int)
D = np.array(d["z"]).reshape(ny, nx)
key = J * nx + I
order = np.argsort(key)
ks, zs = key[order], P[order, 2]
bounds = np.searchsorted(ks, np.arange(nx * ny + 1))


def is_tree(i, j):
    a, b = bounds[j * nx + i], bounds[j * nx + i + 1]
    if b - a >= 3:
        p10, p90 = np.percentile(zs[a:b], [10, 90])
        if p90 - p10 > 1.0:
            return True
    nb = D[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2]
    return float(nb.std()) > 0.6


cov_m, cov_l = g["cov_m"], g["cov_l"]
trees = {cell for cell in cov_l - cov_m if is_tree(*cell)}
cov_l2 = cov_l - trees
dil = g["dilate"]
only_l = sorted(cov_l2 - dil(cov_m))
only_m = sorted(cov_m - dil(cov_l2))
res["iou_lidar_tolerant_no_trees"] = round(1 - (len(only_l) + len(only_m)) / max(len(cov_m | cov_l2), 1), 4)
res["tree_cells_removed"] = len(trees)
res["lidar_only_no_trees"] = [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in only_l]
res.pop("worst_cells", None)
print("VERIFY " + json.dumps(res))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if "--cells" in argv:
    cells = [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_lidar"]]
    json.dump(cells, open(argv[argv.index("--cells") + 1], "w"))
