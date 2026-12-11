"""Export pass: ground / landing / collider-source profile in front of each entrance (read-only, never saves).
    blender -b blender/university_square.blend --python blender/reference/university_square/renders/export/entr_probe.py
"""
import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.51); C, S = math.cos(TH), math.sin(TH)
ref = json.load(open(ROOT + "/blender/reference/university_square/ref.json")); d = ref["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
top = bpy.data.collections["UNIVERSITY_SQUARE"]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
verts, tris = [], []
dg = bpy.context.evaluated_depsgraph_get()
for c in walk(top):
    for o in c.objects:
        if o.type != "MESH" or o.get("cm_collide") == 0 or c.name.endswith("_DETAIL"): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
        b = len(verts); verts += [M @ v.co for v in me.vertices]
        me.calc_loop_triangles(); tris += [tuple(b + i for i in t.vertices) for t in me.loop_triangles]
        e.to_mesh_clear()
bvh = BVHTree.FromPolygons(verts, tris)
# (name, door point on the massing wall (u, v), outward (du, dv))
for nm, (u, v), out in (("main_wcourt", (-248.0, 280.61), (0, -1)), ("e_leg_4615", (-196.38, 278.21), (-1, 0)),
                        ("delivery", (-154.91, 279.3), (1, 0)), ("service", (-184.2, 261.16), (0, -1))):
    prof = []
    for k in range(0, 15):
        w = -0.05 + 0.2 * k
        x, y = W(u + out[0] * w, v + out[1] * w)
        hit = bvh.ray_cast(Vector((x, y, 9.9 if nm != "delivery" else 7.8)), Vector((0, 0, -1)))
        prof.append((round(w, 2), round(gz(x, y), 2), None if hit[0] is None else round(hit[0].z, 2)))
    print("ENTR", nm, prof)
