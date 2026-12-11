"""Read-only: raw lidar points in the SE corner (u 5.5..7.6, v 1.8..5.0) vs the first model object hit from above. Never saves.
    blender -b blender/henry_4626.blend --python blender/reference/henry_4626/renders/review/probe_se.py
"""
import bpy, math, json
from mathutils import Vector
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.31); C, S = math.cos(TH), math.sin(TH); OX, OY = -186.85, 138.495
def G(x, y): x, y = x - OX, y - OY; return (x * C + y * S, -x * S + y * C)
ref = json.load(open(ROOT + "/blender/reference/henry_4626/ref.json"))
P = ref["points"]; P = [P[i:i + 3] for i in range(0, len(P), 3)] if not isinstance(P[0], list) else P
bpy.data.collections["REF"].hide_viewport = True
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get(); scene = bpy.context.scene
rows = []
for x, y, z in P:
    u, v = G(x, y)
    if 5.4 < u < 7.8 and 1.8 < v < 5.2:
        hit, loc, nrm, idx, ob, _ = scene.ray_cast(deps, Vector((x, y, 500)), Vector((0, 0, -1)))
        rows.append((round(u, 2), round(v, 2), round(z - 4.92, 2), ob.name if hit else None, round(loc.z - 4.92, 2) if hit else None))
for r in sorted(rows, key=lambda r: (r[1], r[0])): print("SE", *r)
