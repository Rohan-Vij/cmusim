# Lidar audit for Spirit House (run in Blender, read-only, never saves):
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/spirit_house.blend \
#       --python blender/reference/spirit_house/src/audit.py
# 1. Re-runs verify_against_lidar.py and classifies every lidar-only cell (beyond 1 m of the model) from the raw
#    points in that 1 m cell: inside a neighbour's OSM outline, multi-return tree crown (z spread > 2 m), a solid
#    crown top / shrub, or low clutter (< 4 m above ground).
# 2. Raw-point roof check: every lidar return that lands on the model's top surface (within 1.2 m of it, so trees
#    are excluded) vs the model top at that x, y: median / p95 of |r| and the share of points under the model.
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "spirit_house", "SPIRIT_HOUSE"
REF = ROOT + f"/blender/reference/{SLUG}/ref.json"
ref = json.load(open(REF))
g = {"REF_JSON": REF, "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
res = g["result"]
only_lidar = sorted(g["cov_l"] - g["dilate"](g["cov_m"]))
dsm, dem = ref["dsm"], ref["dem"]
nx, c = dsm["nx"], dsm["cell"]
P = np.array(ref["points"]).reshape(-1, 3)


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


cls = {}
detail = []
for i, j in only_lidar:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
    nb = next((n["name"] or n["id"] for n in ref["neighbors"] if pip(x, y, n["outer"])), None)
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[m, 2]
    spread = float(z.max() - z.min()) if len(z) else 0.0
    if nb:
        k = f"neighbour {nb}"
    elif len(z) and spread > 2.0:
        k = "tree crown (multi-return, spread > 2 m)"
    elif zd - zg < 4.0:
        k = "low clutter < 4 m (shrubs, cars, steps, rails)"
    else:
        k = "solid crown top / other (spread <= 2 m)"
    cls[k] = cls.get(k, 0) + 1
    detail.append((round(x, 1), round(y, 1), round(zd, 2), round(zd - zg, 2), len(z), round(spread, 2), k))
print("LIDAR_ONLY", len(only_lidar), json.dumps(cls, indent=1))
for d in detail:
    if not d[-1].startswith(("tree", "neighbour")):
        print("  cell", d)

# raw-point roof check
from kit import common  # noqa: E402  (verify put blender/scripts on sys.path)
verts, polys = common.world_mesh_data(common.model_objects(common.model_collection(TOP), {"MESH"}))
bvh = BVHTree.FromPolygons(verts, polys)
r = []
for x, y, z in P:
    hit = bvh.ray_cast(Vector((x, y, 500.0)), Vector((0, 0, -1)))
    if hit[0] is None or hit[0].z < 24.0:
        continue
    d = z - hit[0].z
    if abs(d) < 1.2:
        r.append(d)
r = np.array(r)
a = np.abs(r)
print(f"RAW_ROOF n {len(r)} median_abs {np.median(a):.3f} p95_abs {np.percentile(a, 95):.3f} bias {np.median(r):+.3f} "
      f"under_model(<-0.3) {np.mean(r < -0.3) * 100:.1f}%  above(>0.3) {np.mean(r > 0.3) * 100:.1f}%")
print("VERIFY", json.dumps({k: v for k, v in res.items() if k not in ("worst_cells", "lidar_only_sample_xy")}))
