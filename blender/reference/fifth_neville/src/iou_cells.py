# Run verify and print a cell map: '#' both, 'L' lidar-only beyond 1 m, 'l' lidar-only within 1 m,
# 'M' model-only beyond 1 m, 'm' model-only within 1 m, '.' footprint-near but empty. Doesn't save.
#   blender -b blender/fifth_neville.blend --python blender/reference/fifth_neville/src/iou_cells.py
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + "/blender/reference/fifth_neville/ref.json", "MODEL_COLLECTION": "FIFTH_NEVILLE", "__name__": "__v__"}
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
        open(ROOT + "/blender/reference/fifth_neville/src/_lidar_only.json", "w"))
