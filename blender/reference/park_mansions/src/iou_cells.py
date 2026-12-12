# Map + classification of verify's lidar-only cells. Run in Blender (does not save):
#   blender -b blender/park_mansions.blend --python blender/reference/park_mansions/src/iou_cells.py
# '#' model, 'L' lidar-only beyond 1 m, 'l' lidar near model, '.' cell checked, no structure.
# Each L cell is classified from the raw points in it: rough (p90-p10 > 1 m: tree crown) or flat.
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
R = ROOT + "/blender/reference/park_mansions/"
g = {"REF_JSON": R + "ref.json", "MODEL_COLLECTION": "PARK_MANSIONS", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
dsm, dem = g["dsm"], g["dem"]; nx, ny = dsm["nx"], dsm["ny"]
cov_m, cov_l, only_l = g["cov_m"], g["cov_l"], set(g["only_lidar"])
TH = -19.2; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
js = [j for (i, j) in cov_m | cov_l]; is_ = [i for (i, j) in cov_m | cov_l]
for j in range(max(js), min(js) - 1, -1):
    row = ""
    for i in range(min(is_), max(is_) + 1):
        row += "#" if (i, j) in cov_m else ("L" if (i, j) in only_l else ("l" if (i, j) in cov_l else " "))
    print(f"MAP {dsm['y0'] + j:7.0f} {row}")
print("MAP x0", dsm["x0"] + min(is_))
P = np.load(R + "src/_pts.npy")
ii = np.round(P[:, 0] - dsm["x0"]).astype(int); jj = np.round(P[:, 1] - dsm["y0"]).astype(int)
cells = {}
for k in range(len(P)):
    if (ii[k], jj[k]) in only_l:
        cells.setdefault((ii[k], jj[k]), []).append(P[k, 2])
kinds = {"rough": [], "flat": [], "nopts": []}
for (i, j) in only_l:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    u, v = x * c + y * s, -x * s + y * c
    zs = np.array(cells.get((i, j), []))
    h = dsm["z"][j * nx + i] - dem["z"][j * nx + i]
    if len(zs) == 0:
        kinds["nopts"].append((round(u, 1), round(v, 1), round(h, 1)))
    else:
        sp = np.percentile(zs, 90) - np.percentile(zs, 10)
        kinds["rough" if sp > 1.0 else "flat"].append((round(u, 1), round(v, 1), round(h, 1), round(float(np.median(zs)), 2), len(zs)))
for k, v in kinds.items():
    print("CLS", k, len(v), sorted(v))
