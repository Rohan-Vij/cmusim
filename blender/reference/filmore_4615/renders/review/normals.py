"""Review: count wall/roof faces of skins + massing whose normal points into the house (read-only)."""
import bpy, math
from mathutils import Vector
TH = math.radians(5.79); C, S = math.cos(TH), math.sin(TH); OX, OY = -223.29, 44.043
cx, cy = OX + 3.43 * C - 3.29 * S, OY + 3.43 * S + 3.29 * C
for o in bpy.data.objects:
    if o.type != "MESH" or not (o.name.startswith("F_") and o.name.endswith("_skin") or o.name.startswith("M_")): continue
    M = o.matrix_world; R = M.to_3x3().normalized(); bad = tot = 0; ex = None
    for p in o.data.polygons:
        n = (R @ p.normal).normalized(); c = M @ p.center
        if abs(n.z) > 0.7 or p.area < 0.3: continue
        tot += 1
        d = Vector((c.x - cx, c.y - cy, 0))
        if d.length > 0.5 and n.dot(d.normalized()) < -0.5: bad += 1; ex = ex or (round(c.x, 2), round(c.y, 2), round(c.z, 2))
    print("NRM", o.name, "big side faces", tot, "inward", bad, ex)
