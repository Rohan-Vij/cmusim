"""Run the shared lidar check on GATES_HILLMAN and dump the disagreeing cells (for diagnosis).

    blender -b blender/gates_hillman.blend --python blender/reference/gates_hillman/src/verify.py
"""
import json

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SRC = ROOT + "/blender/reference/gates_hillman/src"
g = {"REF_JSON": ROOT + "/blender/reference/gates_hillman/ref.json", "MODEL_COLLECTION": "GATES_HILLMAN", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
d = g["dsm"]
cell = lambda ij: [round(d["x0"] + ij[0] * d["cell"], 1), round(d["y0"] + ij[1] * d["cell"], 1)]
json.dump({"result": g["result"], "only_lidar": [cell(c) for c in g["only_lidar"]],
           "only_model": [cell(c) for c in g["only_model"]], "cov_m": [cell(c) for c in g["cov_m"]]},
          open(SRC + "/verify_last.json", "w"))
print("VERIFY", json.dumps({k: v for k, v in g["result"].items() if k not in ("worst_cells",)}))

# ---- tree-filtered variant (diagnostic only; the shared metric above stays the reference) ---------------------
# A lidar-only cell is "tree" when its 3x3 DSM neighbourhood is rough (std > 0.6 m) or its raw returns spread
# > 1.5 m vertically (canopy). Smooth leftovers are real structures (decks, the NSH bridge stub) or misses.
import numpy as np  # noqa: E402

ref = g["ref"]
P = np.array(ref["points"]).reshape(-1, 3)
Z = np.array(d["z"]).reshape(d["ny"], d["nx"])
trees, smooth = 0, []
for (i, j) in g["only_lidar"]:
    x, y = d["x0"] + i * d["cell"], d["y0"] + j * d["cell"]
    nb = Z[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2]
    s = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    zz = P[s, 2]
    if nb.std() > 0.6 or (len(zz) > 2 and zz.max() - zz.min() > 1.5):
        trees += 1
    else:
        smooth.append((round(x, 1), round(y, 1), float(Z[j, i])))
union = len(g["cov_m"] | g["cov_l"])
iou_nt = 1 - (len(smooth) + len(g["only_model"])) / max(union - trees, 1)
print("TREE-FILTERED", json.dumps({"lidar_only_trees": trees, "lidar_only_smooth": len(smooth),
                                   "iou_lidar_tolerant_no_trees": round(iou_nt, 4), "smooth_sample": smooth[::max(len(smooth) // 15, 1)]}))
