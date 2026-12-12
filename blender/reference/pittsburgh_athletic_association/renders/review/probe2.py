"""Read-only probe (never saves): SIGN_1 visibility, tris per material, bronze faces on the massing plane."""
import bpy, math, collections
from mathutils import Vector
TH = math.radians(43.45); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
def G(x, y): return (x * C + y * S, -x * S + y * C)
bpy.context.view_layer.layer_collection.children["REF"].exclude = True
dg = bpy.context.evaluated_depsgraph_get()
top = bpy.data.collections["PITTSBURGH_ATHLETIC_ASSOCIATION"]
objs = [o for o in top.all_objects if o.type == "MESH" and not o.hide_render]
tm = collections.Counter()
for o in objs:
    me = o.data
    for p in me.polygons: tm[me.materials[p.material_index].name] += len(p.vertices) - 2
print("TRIS_BY_MAT", dict(tm))
for o2 in objs:
    if o2.name.startswith("SIGN_"):
        print("SIGN_VERTS", sorted({(round(G((o2.matrix_world@v.co).x,(o2.matrix_world@v.co).y)[1],3)) for v in o2.data.vertices}))
# rays at the frieze, from the street toward +v
dvec = Vector((-S, C, 0))
for u in (-590, -575, -563.8, -550, -537):
    for z in (18.1, 18.3, 18.55):
        x, y = W(u, 505.0)
        hit, loc, nor, idx, ob, _ = bpy.context.scene.ray_cast(dg, Vector((x, y, z)), dvec)
        print("FRIEZE_RAY", u, z, ob.name if ob else None, None if loc is None else tuple(round(c, 3) for c in G(loc.x, loc.y)))
# bronze outward faces lying on the SE massing plane (v 510.85) near z 16.9
o = bpy.data.objects["PITTSBURGH_ATHLETIC_ASSOCIATION_WINDOW_DETAIL"]
M = o.matrix_world; R = M.to_3x3()
hits = []
for p in o.data.polygons:
    n = (R @ p.normal).normalized(); c = M @ p.center; u, v = G(c.x, c.y)
    if n.dot(Vector((S, -C, 0))) > 0.99 and abs(v - 510.85) < 0.02: hits.append((round(u, 2), round(c.z, 2), round(p.area, 3)))
print("BRONZE_ON_PLANE", len(hits), sorted(hits)[:30])
