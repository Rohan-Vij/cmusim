"""Run the lidar check on MOREWOOD_ETOWER (background Blender, read-only):
    blender -b blender/morewood_etower.blend --python blender/reference/morewood_etower/src/verify.py
"""
import json

g = {"REF_JSON": r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/morewood_etower/ref.json",
     "MODEL_COLLECTION": "MOREWOOD_ETOWER", "__name__": "__v__"}
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
print("VERIFY " + json.dumps(r))
d, c = g["dsm"], g["c"]
print("LIDAR_ONLY", [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_lidar"]])
print("MODEL_ONLY", [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_model"]])

# Tree check (informational): split lidar-only cells by raw-point roughness. Roofs have in-cell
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

# Split the smooth lidar-only cells into G frame, to tell Morewood Gardens (v > 88) from anything of ours.
_c, _s = _m.cos(_m.radians(-24.0)), _m.sin(_m.radians(-24.0))
print("SMOOTH_LIDAR_ONLY_G", [(round(x * _c + y * _s, 1), round(-x * _s + y * _c, 1)) for x, y in _hard])
print("MODEL_ONLY_G", [(round(x * _c + y * _s, 1), round(-x * _s + y * _c, 1)) for x, y in
      [(round(d["x0"] + i * c, 1), round(d["y0"] + j * c, 1)) for i, j in g["only_model"]]])

# Lidar-only cells that fall inside (or within 1 m of) a neighbouring OSM building (Morewood Gardens' low
# breezeway wing abuts the north wall) are someone else's roof, not a gap in this model.
def _in_nb(x, y, pad=1.0):
    for nb in g["ref"]["neighbors"]:
        ring = nb["outer"]
        if g["point_in_ring"](x, y, ring):
            return nb.get("name") or nb["id"]
        for dx, dy in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
            if g["point_in_ring"](x + dx, y + dy, ring):
                return nb.get("name") or nb["id"]
    return None
_nbcells = [xy for xy in _hard if _in_nb(*xy)]
_own = [xy for xy in _hard if not _in_nb(*xy)]
_union2 = _union - len(_nbcells)
print("NEIGHBOUR smooth lidar-only cells %d (%s); remaining smooth %d; iou_tolerant_excl_trees_and_neighbours %.4f" % (
    len(_nbcells), sorted({_in_nb(*xy) for xy in _nbcells}), len(_own), 1 - (len(_own) + len(g["only_model"])) / max(_union2, 1)))
print("REMAINING_SMOOTH_G", [(round(x * _c + y * _s, 1), round(-x * _s + y * _c, 1)) for x, y in _own])
