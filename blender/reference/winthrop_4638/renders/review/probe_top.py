"""Review: model top h (= Z + 1.11) and the object hit at given G points (read-only)."""
import bpy, math
from mathutils import Vector
TH = math.radians(5.85); C, S = math.cos(TH), math.sin(TH); OX, OY = -147.47, 86.06
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
deps = bpy.context.evaluated_depsgraph_get()
objs = [o for c in walk(bpy.data.collections["WINTHROP_4638"]) for o in c.objects if o.type == "MESH" and not o.hide_render]
sc = bpy.context.scene
for o in bpy.data.objects:
    if o not in objs: o.hide_viewport = True
deps.update()
pts = [(u, v) for u in (-0.6, 0.5, 1.5, 2.5, 3.3, 3.7, 4.2, 6.0, 9.0, 9.7, 10.1, 10.6) for v in (9.0, 9.7, 10.5, 11.2, 11.7, 12.0, 12.2, 12.33)]
for u, v in pts:
    x, y = W(u, v)
    r = sc.ray_cast(deps, Vector((x, y, 40)), Vector((0, 0, -1)))
    print("TOP u %.1f v %.2f h %s %s" % (u, v, None if not r[0] else "%.2f" % (r[1].z + 1.11), r[4].name if r[0] else ""))
