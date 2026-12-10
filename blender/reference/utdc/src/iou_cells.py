# Run verify and print a cell map: '#' both, 'L' lidar-only beyond 1 m, 'l' lidar-only within 1 m,
# 'M' model-only beyond 1 m, 'm' model-only within 1 m, '.' footprint-near but empty. Doesn't save.
#   blender -b blender/utdc.blend --python blender/reference/utdc/src/iou_cells.py
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + "/blender/reference/utdc/ref.json", "MODEL_COLLECTION": "UTDC", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
cm, cl, dil = g["cov_m"], g["cov_l"], g["dilate"]
dm, dl = dil(cm), dil(cl)
dsm, dem = g["dsm"], g["dem"]
nx = dsm["nx"]
allc = cm | cl
i0, i1 = min(i for i, j in allc), max(i for i, j in allc)
j0, j1 = min(j for i, j in allc), max(j for i, j in allc)
print("x0", dsm["x0"] + i0, "y range", dsm["y0"] + j0, dsm["y0"] + j1)
for j in range(j1, j0 - 1, -1):
    row = ""
    for i in range(i0, i1 + 1):
        k = (i, j)
        if k in cm and k in cl: ch = "#"
        elif k in cl: ch = "L" if k not in dm else "l"
        elif k in cm: ch = "M" if k not in dl else "m"
        else: ch = " "
        if ch == "L":
            h = dsm["z"][j * nx + i] - dem["z"][j * nx + i]
            ch = "T" if h < 15 else "L"   # low lidar-only (< 15 m above ground): trees / low structures
        row += ch
    print(f"{dsm['y0'] + j:6.0f} {row}")
print({k: g["result"][k] for k in ("iou_lidar_tolerant", "cells_lidar_only_beyond_1m", "cells_model_only_beyond_1m")})
import json as _j
ol = sorted(cl - dm)
_j.dump([[dsm["x0"] + i, dsm["y0"] + j, round(dsm["z"][j * nx + i] - dem["z"][j * nx + i], 2)] for i, j in ol],
        open(ROOT + "/blender/reference/utdc/src/_lidar_only.json", "w"))
# Same IoU with the cells under / beside the neighbouring buildings (OSM neighbours, 1.5 m buffer) and the low
# (< 15 m above ground) lidar-only cells outside the footprint removed: what the building itself scores.
_ref = g["ref"]


def _near_nb(x, y, d=1.5):
    for nb in _ref["neighbors"]:
        r = nb["outer"]
        if g["point_in_ring"](x, y, r):
            return True
        n = len(r)
        for k in range(n):
            (ax, ay), (bx, by) = r[k], r[(k + 1) % n]
            vx, vy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / max(vx * vx + vy * vy, 1e-9)))
            if math.hypot(ax + vx * t - x, ay + vy * t - y) < d:
                return True
    return False


import math
keep = lambda k: not _near_nb(dsm["x0"] + k[0], dsm["y0"] + k[1])
cm2, cl2 = {k for k in cm if keep(k)}, {k for k in cl if keep(k)}
dm2, dl2 = dil(cm2), dil(cl2)
print("excl. neighbours: model", len(cm2), "lidar", len(cl2), "lidar-only>1m", len(cl2 - dm2),
      "model-only>1m", len(cm2 - dl2), "tolerant-ish IoU", round(1 - (len(cl2 - dm2) + len(cm2 - dl2)) / max(len(cm2 | cl2), 1), 4))
print("removed lidar cells", len(cl - cl2))
_c5, _s5 = math.cos(math.radians(5.49)), math.sin(math.radians(5.49))
for k in sorted(cl2 - dm2, key=lambda k: (k[1], k[0])):
    x, y = dsm["x0"] + k[0], dsm["y0"] + k[1]
    print("LO", x, y, "u", round(x * _c5 + y * _s5, 1), "v", round(-x * _s5 + y * _c5, 1),
          "h", round(dsm["z"][k[1] * nx + k[0]] - dem["z"][k[1] * nx + k[0]], 1))
