"""Review: build the collider in memory (never saves) and profile walk lines to the NW egress door.

    blender -b blender/life_science_annex.blend --python blender/reference/life_science_annex/renders/review/collider_walk.py
"""
import bpy, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies
TH = math.radians(43.35); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/life_science_annex/ref.json"))["dem"]
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = int(math.floor(fx)); j0 = int(math.floor(fy)); tx = fx - i0; ty = fy - j0
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
coll = bpy.data.collections["LIFE_SCIENCE_ANNEX"]
built, rep = proxies.build_all(coll, "life_science_annex")
col = next(o for o in built if o.name.startswith("COLLIDER"))
deps = bpy.context.evaluated_depsgraph_get()
me = col.evaluated_get(deps).to_mesh(); M = col.matrix_world
vs = [M @ v.co for v in me.vertices]; me.calc_loop_triangles()
bvh = BVHTree.FromPolygons(vs, [tuple(t.vertices) for t in me.loop_triangles])
print("COLLIDER tris", len(me.loop_triangles))
def top(x, y, zmax):
    h = bvh.ray_cast(Vector((x, y, zmax)), Vector((0, 0, -1)), 40)
    return None if h[0] is None else h[0].z
def line(name, u0, v0, u1, v1, n=60):
    print("LINE", name)
    prev = None
    for k in range(n + 1):
        t = k / n; u = u0 + (u1 - u0) * t; v = v0 + (v1 - v0) * t
        x, y = W(u, v); g = gz(x, y)
        zc = top(x, y, (prev if prev is not None else g) + 0.6)
        floor = max(g, zc) if zc is not None else g
        rise = None if prev is None else floor - prev
        print(f"  u {u:8.2f} v {v:7.2f} grade {g:6.2f} coll {('%.2f' % zc) if zc is not None else '  -  '} floor {floor:6.2f} rise {('%+.2f' % rise) if rise is not None else ''}")
        prev = floor
    x0, y0 = W(u0, v0); x1, y1 = W(u1, v1)
    for hz in (0.2, 0.5, 1.0):
        zs = gz(x0, y0) + hz
        dv = Vector((x1 - x0, y1 - y0, 0)); L = dv.length
        h = bvh.ray_cast(Vector((x0, y0, zs)), dv.normalized(), L)
        print("  RAY h", hz, "hit", None if h[0] is None else tuple(round(c, 2) for c in h[0]), "dist", None if h[0] is None else round(h[3], 2))
# stair along the NW face (v 599.6..601.6), foot at u -421.1, landing 12.77, upper landing 13.88 at u -410.6..-403.7
line("stair_centre", -424.0, 600.6, -405.4, 600.6, 93)
line("stair_inner", -424.0, 599.9, -405.4, 599.9, 93)
line("stair_outer", -424.0, 601.4, -405.4, 601.4, 93)
# into the door (NW face v 599.4, skin 599.6): door u -406.3..-404.5, centre -405.4
line("door_axis", -405.4, 602.5, -405.4, 599.0, 35)
# approach from the side (NW): from the passage onto the landing
line("landing_from_nw", -407.0, 604.5, -407.0, 600.6, 39)
# where does the stair foot leave the sidewalk (Tennyson Ave SW)
line("foot_from_sw", -428.0, 600.6, -420.0, 600.6, 40)
print("REPORT", json.dumps(rep))
proxies.remove(built)
