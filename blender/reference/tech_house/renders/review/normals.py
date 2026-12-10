"""Read-only: (1) facade skin faces whose normal points into a massing volume (ray 0.3 m along +n hits massing),
(2) F_E_skin bottom edge against the wing roof surface (gap / overlap). Never saves."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
G = lambda x, y: (x * C + y * S, -x * S + y * C)
W = lambda u, v: (u * C - v * S, u * S + v * C)
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
mass = [o for o in bpy.data.collections["TECH_HOUSE_MASSING"].objects if o.type == "MESH"]
def bvh_of(objs):
    V, T = [], []
    for o in objs:
        M = o.matrix_world; b = len(V); V += [M @ v.co for v in o.data.vertices]
        o.data.calc_loop_triangles(); T += [tuple(b + i for i in t.vertices) for t in o.data.loop_triangles]
    return BVHTree.FromPolygons(V, T)
mb = bvh_of(mass)
bad = 0
for c in walk(bpy.data.collections["TECH_HOUSE"]):
    if "MASSING" in c.name: continue
    for o in c.objects:
        if o.type != "MESH": continue
        M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
        for p in me.polygons:
            if p.area < 0.3: continue
            n = (R @ p.normal).normalized(); cen = M @ p.center
            h_in = mb.ray_cast(cen + n * 0.005, n, 0.3)
            h_back = mb.ray_cast(cen - n * 0.005, -n, 0.3)
            if h_in[0] is not None and h_back[0] is None:
                bad += 1
                print("INWARD?", o.name, me.materials[p.material_index].name, round(p.area, 2), tuple(round(x, 2) for x in G(cen.x, cen.y)), round(cen.z, 2), "n", tuple(round(x, 2) for x in G(n.x, n.y)), round(n.z, 2))
print("INWARD_TOTAL", bad)
# wing roof height just E of the main E wall vs F_E_skin bottom
wr = bvh_of([bpy.data.objects["M_Wing_Roof"]])
es = bpy.data.objects["F_E_skin"]; M = es.matrix_world
bot = {}
for v in es.data.vertices:
    w = M @ v.co; u, vv = G(w.x, w.y)
    if w.z < 29.0: bot.setdefault(round(vv, 2), []).append(round(w.z, 3))
for vv in sorted(bot):
    x, y = W(405.80, vv)
    h = wr.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)))
    print("ESKIN_BOT v", vv, "skin z", min(bot[vv]), "wing roof at u405.8", None if h[0] is None else round(h[0].z, 3))
for vv in (-614.8, -614.0, -613.0, -612.0, -611.0, -610.35, -608.53, -607.0, -606.0, -605.15):
    x, y = W(405.80, vv); h = wr.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)))
    print("WINGROOF v", vv, None if h[0] is None else round(h[0].z, 3))
