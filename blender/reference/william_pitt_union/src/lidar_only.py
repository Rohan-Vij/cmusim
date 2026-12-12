# Rebuild the massing in memory (no save), run the lidar check and dump every lidar-only / model-only cell with its
# frame-L coordinates, DSM-DEM height and the neighbour footprint it falls in (if any) to renders/review/lidar_only.json.
#   blender -b blender/william_pitt_union.blend --python blender/reference/william_pitt_union/src/lidar_only.py
import json, math, os
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SRC = ROOT + "/blender/reference/william_pitt_union"
g = {"__name__": "__v__"}
exec(open(SRC + "/src/massing.py").read(), g)
v = {"REF_JSON": SRC + "/ref.json", "MODEL_COLLECTION": "WILLIAM_PITT_UNION", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), v)
ref, dsm, dem = v["ref"], v["dsm"], v["dem"]
OX, OY, TH = -790.0, -180.0, 43.55
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def uv(x, y):
    dx, dy = x - OX, y - OY
    return round(dx * c + dy * s, 1), round(-dx * s + dy * c, 1)
def nb(x, y):
    for n in ref["neighbors"]:
        if v["point_in_ring"](x, y, n["outer"]):
            return n["name"] or n["id"]
    return None
out = {}
for key in ("only_lidar", "only_model"):
    rows = []
    for i, j in v[key]:
        x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
        k = j * dsm["nx"] + i
        rows.append(dict(xy=(x, y), uv=uv(x, y), h=round(dsm["z"][k] - dem["z"][k], 1), z=dsm["z"][k],
                         inFP=v["in_footprint"](x, y), nb=nb(x, y)))
    out[key] = rows
os.makedirs(SRC + "/renders/review", exist_ok=True)
json.dump(out, open(SRC + "/renders/review/lidar_only.json", "w"), indent=0)
print("RESULT", json.dumps({k: v["result"][k] for k in ("iou_lidar_tolerant", "roof_residual_median_abs", "roof_residual_p95_abs", "cells_lidar_only_beyond_1m", "cells_model_only_beyond_1m")}))
from collections import Counter
print("by neighbour", Counter(r["nb"] for r in out["only_lidar"]))
print("in footprint", sum(r["inFP"] for r in out["only_lidar"]))
# residual cells (same filter as the verify: inside, flat 3x3 DSM, > 1.5 m from the outline)
import mathutils
bvh, nx, ny = v["bvh"], dsm["nx"], dsm["ny"]
res = []
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        if not v["in_footprint"](x, y) or v["near_footprint"](x, y, 1.5):
            continue
        k = j * nx + i
        nbz = [dsm["z"][jj * nx + ii] for jj in range(max(j - 1, 0), min(j + 2, ny)) for ii in range(max(i - 1, 0), min(i + 2, nx))]
        if max(nbz) - min(nbz) >= 1.0:
            continue
        hit = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), mathutils.Vector((0, 0, -1)))
        if hit[0] is None or hit[0].z - dem["z"][k] <= 2.0 or dsm["z"][k] - dem["z"][k] <= 2.5:
            continue
        r = hit[0].z - dsm["z"][k]
        if abs(r) > 0.6:
            res.append((uv(x, y), round(hit[0].z, 2), round(dsm["z"][k], 2), round(r, 2)))
res.sort()
print("RESID", len(res))
for r in res:
    print("  ", r)
