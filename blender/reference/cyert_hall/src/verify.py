"""Run the lidar check on CYERT_HALL (background Blender, read-only):
    blender -b blender/cyert_hall.blend --python blender/reference/cyert_hall/src/verify.py
"""
import json

g = {"REF_JSON": r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/cyert_hall/ref.json",
     "MODEL_COLLECTION": "CYERT_HALL", "__name__": "__v__"}
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
print("VERIFY " + json.dumps(r))
d, c = g["dsm"], g["c"]
print("LIDAR_ONLY", [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_lidar"]])
print("MODEL_ONLY", [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_model"]])

# Tree check (Cyert-specific, informational): split lidar-only cells by raw-point roughness. Roofs have in-cell
# point std ~0.03 m; tree crowns 0.7-2 m. Cells with std >= 0.3 (or < 3 points) are counted as vegetation.
import math as _m
_P = g["ref"]["points"]
_cells = {}
for _k in range(0, len(_P), 3):
    _cells.setdefault((int(_m.floor(_P[_k] + 0.5)), int(_m.floor(_P[_k + 1] + 0.5))), []).append(_P[_k + 2])
def _std(a):
    mu = sum(a) / len(a); return (sum((z - mu) ** 2 for z in a) / len(a)) ** 0.5
_lo = [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_lidar"]]
_hard = [xy for xy in _lo if len(_cells.get((int(round(xy[0])), int(round(xy[1]))), [])) >= 3
         and _std(_cells[(int(round(xy[0])), int(round(xy[1])))]) < 0.3]
_union = len(g["cov_m"] | g["cov_l"]) - (len(_lo) - len(_hard))
print("TREES lidar_only %d  vegetation(rough) %d  smooth %d  iou_tolerant_excl_trees %.4f" % (
    len(_lo), len(_lo) - len(_hard), len(_hard), 1 - (len(_hard) + len(g["only_model"])) / max(_union, 1)))
print("SMOOTH_LIDAR_ONLY", _hard)
