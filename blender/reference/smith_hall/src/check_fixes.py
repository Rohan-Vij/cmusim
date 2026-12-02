"""Pass 4 check (read-only, never saves): confirms the review fixes in blender/smith_hall.blend geometrically.

    blender -b blender/smith_hall.blend --python blender/reference/smith_hall/src/check_fixes.py

Prints CHECK {...}: window instances per row on the W/E ends (narrow corner windows + 4 wide), the N door,
the flue (no M_Chimney / ROOF_ChimneyCap left, cap top above the pipe top), the W door sill vs grade.
"""
import json

import bpy

out = {}
objs = bpy.data.objects


def bbox(o):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    pts = [o.matrix_world @ v.co for v in e.data.vertices]
    return [round(min(p[k] for p in pts), 2) for k in range(3)] + [round(max(p[k] for p in pts), 2) for k in range(3)]


for side in "WE":
    row = {}
    for o in objs:
        if o.name.startswith(f"FAC_{side}_") and ("Win" in o.name or "Nar" in o.name):
            n = o.modifiers["Array"].count if "Array" in o.modifiers else 1
            row[o.name] = dict(count=n, bbox=bbox(o))
    out[side] = row
out["N_Door"] = bbox(objs["FAC_N_Door"]) if "FAC_N_Door" in objs else None
out["W_ServiceDoor"] = bbox(objs["FAC_W_ServiceDoor"]) if "FAC_W_ServiceDoor" in objs else None
out["leftovers"] = [n for n in ("M_Chimney", "ROOF_ChimneyCap") if n in objs]
f = objs.get("ROOF_Flue")
if f:
    tops = {}
    for p in f.data.polygons:
        if p.normal.z > 0.9:
            m = f.data.materials[p.material_index].name
            tops[m] = round(max((f.matrix_world @ f.data.vertices[i].co).z for i in p.vertices), 3)
    ztop_pipe = max((f.matrix_world @ f.data.vertices[i].co).z for p in f.data.polygons for i in p.vertices
                    if f.data.materials[p.material_index].name == "MAT_FlueSteel")
    out["flue"] = dict(bbox=bbox(f), capTops=tops, pipeTop=round(ztop_pipe, 3),
                       mats=sorted({m.name for m in f.data.materials}))
print("CHECK " + json.dumps(out))
