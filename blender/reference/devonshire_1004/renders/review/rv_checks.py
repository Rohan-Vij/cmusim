"""Read-only review checks for devonshire_1004 (never saves): raw-point roof residuals per part,
normals of the audit's 'inward' skin faces, SIGN_1, awning shading.
    blender -b blender/devonshire_1004.blend --python blender/reference/devonshire_1004/renders/review/rv_checks.py
"""
import bpy, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 122.5, 233.0
def G(x, y): return ((x - OX) * C + (y - OY) * S + OX, -(x - OX) * S + (y - OY) * C + OY)
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = [o for c in walk(bpy.data.collections["DEVONSHIRE_1004"]) for o in c.objects if o.type == "MESH" and not o.hide_render]
deps = bpy.context.evaluated_depsgraph_get()
V, T, TM = [], [], []
for o in objs:
    me = o.evaluated_get(deps).to_mesh(); M = o.matrix_world; b = len(V)
    V += [M @ v.co for v in me.vertices]; me.calc_loop_triangles()
    for t in me.loop_triangles: T.append(tuple(b + i for i in t.vertices)); TM.append(o.name)
bvh = BVHTree.FromPolygons(V, T)
P = np.load(ROOT + "/blender/reference/devonshire_1004/src/_pts.npy")
parts = {"S roof": (118.3, 127.0, 226.0, 230.8), "S roof N slope E": (125.4, 127.0, 230.3, 234.4),
         "N wing": (117.8, 125.37, 231.5, 237.7), "entry": (127.05, 128.95, 230.1, 234.4),
         "garage": (125.4, 127.45, 234.45, 237.5), "chimney": (117.42, 118.45, 231.15, 231.95)}
allr = []
for name, (u0, u1, v0, v1) in parts.items():
    r = []
    for x, y, z in P:
        u, v = G(x, y)
        if not (u0 + 0.15 < u < u1 - 0.15 and v0 + 0.15 < v < v1 - 0.15): continue
        h = bvh.ray_cast(Vector((x, y, 40.0)), Vector((0, 0, -1)))
        if h[0] is None: continue
        d = z - h[0].z
        if d > 1.5: continue  # tree returns above the roof
        r.append(d)
    r = np.array(r)
    if len(r): print("PTS", name, len(r), "median|r| %.3f p95 %.3f bias %+.3f below1m %d" % (np.median(abs(r)), np.percentile(abs(r), 95), np.median(r), (r < -1).sum()))
    allr += list(r)
r = np.array(allr); print("PTS all", len(r), "median|r| %.3f p95 %.3f bias %+.3f" % (np.median(abs(r)), np.percentile(abs(r), 95), np.median(r)))
# chimney top
ch = [z for x, y, z in P if 117.3 < G(x, y)[0] < 118.6 and 231.0 < G(x, y)[1] < 232.1]
print("CHIMNEY returns", len(ch), "max", max(ch) if ch else None)
for on in ("F_N_P_skin", "F_N_SB_skin", "F_E_NW_skin"):
    o = bpy.data.objects[on]; R = o.matrix_world.to_3x3().normalized()
    for p in o.data.polygons:
        if p.area < 1.0: continue
        n = (R @ p.normal).normalized(); c = o.matrix_world @ p.center
        print("NORMAL", on, o.data.materials[p.material_index].name, "A %.2f" % p.area, "n (%.2f,%.2f,%.2f)" % (n.x, n.y, n.z), "at u,v %.2f,%.2f z %.2f" % (*G(c.x, c.y), c.z))
s = bpy.data.objects["SIGN_1"]
print("SIGN", repr(s.get("text")), "tris", sum(len(p.vertices) - 2 for p in s.data.polygons), "mat", [m.name for m in s.data.materials])
o = bpy.data.objects["F_E_P_detail"]
sm = sum(1 for p in o.data.polygons if p.use_smooth); print("F_E_P_detail smooth faces", sm, "of", len(o.data.polygons))
for o in objs:
    sm = sum(1 for p in o.data.polygons if p.use_smooth)
    if sm: print("SMOOTH", o.name, sm)
