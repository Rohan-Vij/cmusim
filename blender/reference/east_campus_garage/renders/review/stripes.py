"""Review probe (read-only): stall stripes vs the deck surface; ramp-end face material; deck strip vs ramp at the stadium edge."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OX, OY = 411.95, -131.83
TH = math.atan2(-27.90, 95.93); CG, SG = math.cos(TH), math.sin(TH)
def W(u, v): return (OX + u * CG - v * SG, OY + u * SG + v * CG)
vs, ps = [], []
for o in bpy.data.collections["EAST_CAMPUS_GARAGE_MASSING"].objects:
    M = o.matrix_world; b = len(vs); vs += [M @ v.co for v in o.data.vertices]; ps += [[b + i for i in p.vertices] for p in o.data.polygons]
bvh = BVHTree.FromPolygons(vs, ps)
o = bpy.data.objects["F_Roof_poles_striping_detail"]; me = o.data
wi = [i for i, m in enumerate(me.materials) if m.name == "MAT_WhiteMetal"][0]
worst = []; n = 0; buried = 0
for p in me.polygons:
    if p.material_index != wi: continue
    for t in (0.1, 0.3, 0.5, 0.7, 0.9):
        # sample along the polygon
        a = me.vertices[p.vertices[0]].co.lerp(me.vertices[p.vertices[3]].co, t)
        b = me.vertices[p.vertices[1]].co.lerp(me.vertices[p.vertices[2]].co, t)
        c = (a + b) / 2
        h = bvh.ray_cast(Vector((c.x, c.y, 60)), Vector((0, 0, -1)))
        if h[0] is None: continue
        d = c.z - h[0].z; n += 1
        if d < 0.002: buried += 1
        worst.append(d)
worst.sort()
print("STRIPE samples", n, "buried(<2mm)", buried, "min gap", round(worst[0], 4), "p5", round(worst[len(worst)//20], 4), "max", round(worst[-1], 4))
