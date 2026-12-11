# Point-wise lidar check for 5111 Beeler St (read-only, never saves):
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/beeler_5111.blend \
#       --python blender/reference/beeler_5111/src/pointcheck.py
# verify_against_lidar.py compares 1 m DSM cells (max return per cell) and, on this 68 m2 house, only 5 cells lie
# inside the OSM ring and 1.5 m from its edge. This casts a vertical ray at every raw return over the model and
# reports model_top - return_z per roof face (object + face normal), skipping returns within 0.3 m of a roof edge.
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

ref = json.load(open(ROOT / "blender/reference/beeler_5111/ref.json"))
coll = common.model_collection("BEELER_5111")
objs = common.model_objects(coll, {"MESH"})
OX, OY, TH = 597.25, -79.822, math.radians(30.5)
c, s = math.cos(TH), math.sin(TH)
down = mathutils.Vector((0, 0, -1))
allv, allp = common.world_mesh_data(objs)
bvh = BVHTree.FromPolygons(allv, allp)
names = []
for o in objs:
    names += [o.name] * len(o.data.polygons)


def face_label(idx, nrm):
    dx, dy = nrm.x, nrm.y
    nu, nv = dx * c + dy * s, -dx * s + dy * c
    if nrm.z > 0.95:
        d = "flat"
    else:
        d = max((("+u", nu), ("-u", -nu), ("+v", nv), ("-v", -nv)), key=lambda t: t[1])[0]
    return f"{names[idx]} {d}"


P = ref["points"]
res = {}
allr = []
for k in range(0, len(P), 3):
    x, y, z = P[k], P[k + 1], P[k + 2]
    if z < 26.5:
        continue
    hit = bvh.ray_cast(mathutils.Vector((x, y, 60.0)), down)
    if hit[0] is None:
        continue
    # edge test: all four 0.3 m neighbours must also hit the model
    if any(bvh.ray_cast(mathutils.Vector((x + ex, y + ey, 60.0)), down)[0] is None
           for ex, ey in ((0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3))):
        continue
    r = hit[0].z - z
    lab = face_label(hit[2], hit[1]) if abs(r) <= 1.5 else "outliers(|r|>1.5)"
    res.setdefault(lab, []).append(r)
    if "--dump" in sys.argv and lab.startswith(tuple(sys.argv[sys.argv.index("--dump") + 1].split(","))):
        dx, dy = x - OX, y - OY
        print("PT", lab, "u %.2f v %.2f z %.2f model %.2f" % (dx * c + dy * s, -dx * s + dy * c, z, hit[0].z))
    if abs(r) <= 1.5:
        allr.append(r)


def stats(a):
    a = sorted(a)
    b = sorted(abs(t) for t in a)
    return {"n": len(a), "bias_med": round(a[len(a) // 2], 3), "abs_med": round(b[len(b) // 2], 3),
            "abs_p95": round(b[min(int(0.95 * len(b)), len(b) - 1)], 3)}


for k in sorted(res):
    print("PART", k, json.dumps(stats(res[k])))
print("ALL", json.dumps(stats(allr)))
