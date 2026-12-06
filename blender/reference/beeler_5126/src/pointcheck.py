# Point-wise lidar check for 5126 Beeler St (read-only, never saves):
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/beeler_5126.blend \
#       --python blender/reference/beeler_5126/src/pointcheck.py
# verify_against_lidar.py compares the model at each 1 m cell centre with the DSM, which is the MAXIMUM return in
# the cell: on a 0.61-0.63 pitch that reads 0.2-0.4 m above the surface at the centre, so its roof residual on this
# side-gable house is biased (median -0.2 m) by construction. This script instead casts a vertical ray at every raw
# roof return over the model and reports model_top - return_z by part.
import json
import math
import sys
from pathlib import Path

import bpy
import mathutils
from mathutils.bvhtree import BVHTree

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
sys.path.insert(0, str(ROOT / "blender/scripts"))
from kit import common  # noqa: E402

ref = json.load(open(ROOT / "blender/reference/beeler_5126/ref.json"))
coll = common.model_collection("BEELER_5126")
objs = common.model_objects(coll, {"MESH"})
OX, OY, TH = 665.52, -89.78, math.radians(35.2)
c, s = math.cos(TH), math.sin(TH)
down = mathutils.Vector((0, 0, -1))

trees = {}
for o in objs:
    v, p = common.world_mesh_data([o])
    trees[o.name] = BVHTree.FromPolygons(v, p)
allv, allp = common.world_mesh_data(objs)
bvh_all = BVHTree.FromPolygons(allv, allp)

P = ref["points"]
res = {}
for k in range(0, len(P), 3):
    x, y, z = P[k], P[k + 1], P[k + 2]
    dx, dy = x - OX, y - OY
    u, v = dx * c + dy * s, -dx * s + dy * c
    if not (-4.6 < u < 5.0 and -7.2 < v < 6.5) or z < 22.1:
        continue
    hit = bvh_all.ray_cast(mathutils.Vector((x, y, 60.0)), down)
    if hit[0] is None:
        continue
    zm = hit[0].z
    # which part: the object whose own top surface is the hit
    part = None
    for n, t in trees.items():
        h = t.ray_cast(mathutils.Vector((x, y, 60.0)), down)
        if h[0] is not None and abs(h[0].z - zm) < 1e-3:
            part = n
            break
    r = zm - z
    if abs(r) > 1.5:          # tree crowns over the SW rear corner, wall returns, neighbour eaves
        part = "outliers(|r|>1.5)"
    # skip returns within 0.3 m (in plan) of a roof edge: half-hits on fascias and gutters
    res.setdefault(part, []).append(r)

out = {}
for part, rs in sorted(res.items()):
    a = sorted(abs(r) for r in rs)
    srt = sorted(rs)
    out[part] = {"n": len(rs), "median_abs": round(a[len(a) // 2], 3), "p95_abs": round(a[int(0.95 * len(a))], 3),
                 "bias_median": round(srt[len(srt) // 2], 3)}
allr = [r for p, rs in res.items() if not p.startswith("outliers") for r in rs]
a = sorted(abs(r) for r in allr)
out["ALL(|r|<=1.5)"] = {"n": len(allr), "median_abs": round(a[len(a) // 2], 3), "p95_abs": round(a[int(0.95 * len(a))], 3),
                        "bias_median": round(sorted(allr)[len(allr) // 2], 3)}
for k, v in out.items():
    print("POINTCHECK", k, json.dumps(v))
