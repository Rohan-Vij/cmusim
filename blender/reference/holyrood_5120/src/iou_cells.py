# Dump the verify's lidar-only / model-only cells (beyond 1 m) with point statistics, to tell trees from structure.
#   blender -b blender/holyrood_5120.blend --python blender/reference/holyrood_5120/src/iou_cells.py
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "holyrood_5120"
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": "HOLYROOD_5120", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
ref, dsm, dem = g["ref"], g["dsm"], g["dem"]
P = np.array(ref["points"]).reshape(-1, 3)
TH, OX, OY = -13.2, 562.0, 40.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
out = []
for kind in ("only_lidar", "only_model"):
    for (i, j) in g[kind]:
        x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
        m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        zg = dem["z"][j * dsm["nx"] + i]
        hz = P[m, 2] - zg
        u = (x - OX) * c + (y - OY) * s
        v = -(x - OX) * s + (y - OY) * c
        out.append((kind, x, y, round(u, 1), round(v, 1), round(dsm["z"][j * dsm["nx"] + i] - zg, 2), int(m.sum()),
                    round(float(hz.std()), 2) if m.sum() else -1, round(float(np.ptp(hz)), 2) if m.sum() else -1))
json.dump(out, open(ROOT + f"/blender/reference/{SLUG}/src/_cells.json", "w"))
print("CELLS", len(out))
