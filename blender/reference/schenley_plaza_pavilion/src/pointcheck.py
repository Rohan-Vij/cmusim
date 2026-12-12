# Raw-return fit check for the sloped tent membrane (the kit's verify only compares flat-ish DSM cells, and a tent has
# none). Never saves. Run:
#   "<blender.exe>" -b blender/schenley_plaza_pavilion.blend --python blender/reference/schenley_plaza_pavilion/src/pointcheck.py
# For every lidar return whose xy lies under the model's membrane: residual = model top z (vertical ray) - return z.
# Tree crowns overhang the S/SW/SE eave, so returns are split into tree-free bearings (from the apex: < 125 or >= 255
# deg) and all bearings; returns more than 1.5 m above the model are counted as tree (they cannot be membrane).
# Also the DSM residual over every 1 m cell inside the eave (sloped cells included).
import json
import math

import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, COLL = "schenley_plaza_pavilion", "SCHENLEY_PLAZA_PAVILION_MASSING"
A = (-591.60, -279.70)
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)

verts, polys = [], []
for o in bpy.data.collections[COLL].all_objects:
    if o.type != "MESH" or not o.name.startswith("M_Membrane") and not o.name.startswith("M_Crown"):
        continue
    mw = o.matrix_world
    base = len(verts)
    verts += [mw @ v.co for v in o.data.vertices]
    polys += [[base + i for i in p.vertices] for p in o.data.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
down = mathutils.Vector((0, 0, -1))


def top(x, y):
    h = bvh.ray_cast(mathutils.Vector((x, y, 100.0)), down)
    return h[0].z if h[0] is not None else None


def stats(a):
    a = np.abs(np.array(a))
    return {"n": int(len(a)), "median_abs": round(float(np.median(a)), 3) if len(a) else None,
            "p95_abs": round(float(np.percentile(a, 95)), 3) if len(a) else None}


res_clean, res_all, tree, bias = [], [], 0, []
near = (np.abs(P[:, 0] - A[0]) < 16) & (np.abs(P[:, 1] - A[1]) < 16)
for x, y, z in P[near]:
    zm = top(x, y)
    if zm is None:
        continue
    r = zm - z
    if r < -1.5:
        tree += 1
        continue
    b = math.degrees(math.atan2(x - A[0], y - A[1])) % 360
    res_all.append(r)
    if b < 125 or b >= 255:
        res_clean.append(r)
        bias.append(r)

dsm, dem = ref["dsm"], ref["dem"]
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
res_dsm = []
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        zm = top(x, y)
        if zm is None:
            continue
        b = math.degrees(math.atan2(x - A[0], y - A[1])) % 360
        if 125 <= b < 255:
            continue
        res_dsm.append(zm - dsm["z"][j * nx + i])

out = {"points_tree_free": stats(res_clean), "points_all_bearings": stats(res_all),
       "points_bias_median_tree_free": round(float(np.median(bias)), 3), "points_above_model_gt_1p5m_tree": tree,
       "dsm_cells_tree_free_incl_sloped": stats(res_dsm),
       "dsm_bias_median": round(float(np.median(res_dsm)), 3)}
print("POINTCHECK", json.dumps(out))
json.dump(out, open(ROOT + f"/blender/reference/{SLUG}/hero/pointcheck.json", "w"), indent=1)
