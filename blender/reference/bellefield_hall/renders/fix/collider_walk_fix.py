"""Review: build the collider in memory (never saves) and profile walk lines to the doors.

    blender -b blender/bellefield_hall.blend --python blender/reference/bellefield_hall/renders/review/collider_walk.py
"""
import bpy, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
TH = math.radians(5.7); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/bellefield_hall/ref.json"))["dem"]
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = int(math.floor(fx)); j0 = int(math.floor(fy)); tx = fx - i0; ty = fy - j0
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
coll = bpy.data.collections["BELLEFIELD_HALL"]
built, rep = proxies.build_all(coll, "bellefield_hall")
col = next(o for o in built if o.name.startswith("COLLIDER"))
deps = bpy.context.evaluated_depsgraph_get()
me = col.evaluated_get(deps).to_mesh(); M = col.matrix_world
vs = [M @ v.co for v in me.vertices]; me.calc_loop_triangles()
bvh = BVHTree.FromPolygons(vs, [tuple(t.vertices) for t in me.loop_triangles])
print("COLLIDER tris", len(me.loop_triangles))
def top(x, y, zmax):
    h = bvh.ray_cast(Vector((x, y, zmax)), Vector((0, 0, -1)), 40)
    return None if h[0] is None else h[0].z
def line(name, u0, v0, u1, v1, n=60, zstart=None):
    print("LINE", name)
    prev = None
    for k in range(n + 1):
        t = k / n; u = u0 + (u1 - u0) * t; v = v0 + (v1 - v0) * t
        x, y = W(u, v); g = gz(x, y)
        # what the player would step on: highest collider surface below g + 1.0 (riser reach), else ground
        zc = top(x, y, (prev if prev is not None else g) + 0.6)
        floor = max(g, zc) if zc is not None else g
        # wall check: any collider at knee/chest above the floor?
        wall = []
        for dz in (0.4, 1.0, 1.7):
            h = bvh.ray_cast(Vector((x, y, floor + dz)), Vector((0, 0, 1)), 0.001)
        rise = None if prev is None else floor - prev
        print(f"  u {u:8.2f} v {v:7.2f} grade {g:6.2f} coll {('%.2f' % zc) if zc is not None else '  -  '} floor {floor:6.2f} rise {('%+.2f' % rise) if rise is not None else ''}")
        prev = floor
    # obstacle along the line at knee height
    x0, y0 = W(u0, v0); x1, y1 = W(u1, v1)
    for hz in (0.2, 0.5, 1.0):
        zs = gz(x0, y0) + hz
        dv = Vector((x1 - x0, y1 - y0, 0)); L = dv.length
        h = bvh.ray_cast(Vector((x0, y0, zs)), dv.normalized(), L)
        print("  RAY h", hz, "hit", None if h[0] is None else tuple(round(c, 2) for c in h[0]), "dist", None if h[0] is None else round(h[3], 2))
nW = Vector((1.0, 0.2318)).normalized()  # into the W wall (+u, +v slightly)
# main portal: plan (-478.61, 88.15). Walk from 6 m out on the axis normal to the wall to 0.3 m inside the wall plane
pu, pv = -478.61, 88.15
line("portal_axis", pu - 6 * nW.x, pv - 6 * nW.y, pu + 0.8 * nW.x, pv + 0.8 * nW.y, 68)
line("portal_offaxis_1.5S", pu - 6 * nW.x, pv - 1.5 - 6 * nW.y, pu + 0.8 * nW.x, pv - 1.5 + 0.8 * nW.y, 68)
# level approach walk north end -> portal
line("approach_walk", -481.56 + 1.0, 97.3, pu - 1.0, pv, 60)
line("approach_walk_from_sidewalk", -486.0, 98.5, -481.0, 98.5, 40)
# service door on Filmore St (S wall v 66.35), u -437.88
line("service_door", -438.26, 60.0, -438.26, 66.8, 40)
line("portal_offaxis_3.5S", pu - 6 * nW.x, pv - 3.5 - 6 * nW.y, pu + 0.8 * nW.x, pv - 3.5 + 0.8 * nW.y, 68)
line("portal_offaxis_4.2N", pu - 6 * nW.x, pv + 4.2 - 6 * nW.y, pu + 0.8 * nW.x, pv + 4.2 + 0.8 * nW.y, 68)
line("landing_S_end_along_wall", pu - 1.0, pv - 8.0, pu - 1.0, pv - 2.0, 40)
print("REPORT", json.dumps(rep))
proxies.remove(built)
