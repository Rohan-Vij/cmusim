"""Read-only door probe for st_paul_cathedral_rectory (never saves). Door leaves (MAT_DoorOak) bounds, and horizontal rays
toward each door at several heights against the visual mesh and the real collider (kit/proxies.build_all, in memory)."""
import bpy, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import proxies as PX
TOPN = "ST_PAUL_CATHEDRAL_RECTORY"
TH = math.radians(24.0); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
def W(u, v): return (u * C - v * S, u * S + v * C)
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
top = bpy.data.collections[TOPN]
objs = [o for c in walk(top) for o in c.objects if o.type == "MESH" and not o.hide_render]
# door leaves
for o in objs:
    me = o.data; M = o.matrix_world
    for p in me.polygons:
        if me.materials and me.materials[p.material_index].name == "MAT_DoorOak" and p.area > 0.3:
            pts = [M @ me.vertices[i].co for i in p.vertices]; g = [G(q.x, q.y) for q in pts]
            print("DOORFACE", o.name, "u", round(min(a for a, b in g), 2), round(max(a for a, b in g), 2), "v", round(min(b for a, b in g), 2), round(max(b for a, b in g), 2),
                  "z", round(min(q.z for q in pts), 2), round(max(q.z for q in pts), 2), "area", round(p.area, 2), "n", tuple(round(c, 2) for c in G(*(M.to_3x3() @ p.normal).xy)))
vv, vt, own = [], [], []
for o in objs:
    me = o.data; M = o.matrix_world; me.calc_loop_triangles(); b = len(vv)
    vv += [M @ v.co for v in me.vertices]
    for t in me.loop_triangles:
        vt.append(tuple(b + i for i in t.vertices)); own.append((o.name, me.materials[t.material_index].name if me.materials else "?"))
vb = BVHTree.FromPolygons(vv, vt)
built, rep = PX.build_all(top, "st_paul_cathedral_rectory")
col = next(o for o in built if o.name.startswith("COLLIDER_"))
me = col.data; me.calc_loop_triangles(); M = col.matrix_world
cb = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles])
def probe(name, u0, v0, du, dv, zs):
    print("PROBE", name)
    x0, y0 = W(u0, v0); d = Vector((du * C - dv * S, du * S + dv * C, 0)).normalized()
    for z in zs:
        hv = vb.ray_cast(Vector((x0, y0, z)), d, 20); hc = cb.ray_cast(Vector((x0, y0, z)), d, 20)
        print("  z", z, "vis", None if hv[0] is None else (round(hv[3], 2), own[hv[2]]), "coll", None if hc[0] is None else round(hc[3], 2))
zs = [10.75, 11.0, 11.2, 11.5, 11.8, 12.1, 12.4, 12.7, 13.0, 13.3]
probe("main_door", -301.0, 403.6, 1, 0, [11.45, 11.7, 12.0, 12.4, 12.8, 13.2, 13.6, 13.9])
probe("main_door_s", -301.0, 403.0, 1, 0, [11.45, 11.7, 12.0, 12.4, 12.8, 13.2])
probe("side_door", -297.0, 378.3, 1, 0, zs)
probe("side_door_s", -297.0, 377.9, 1, 0, zs)
probe("north_door", -288.4, 418.0, 0, -1, zs)
probe("north_door_w", -288.8, 418.0, 0, -1, zs)
# vertical: what is above the north door step
for vq in (415.6, 415.5, 415.45, 415.42):
    x, y = W(-288.4, vq)
    h = cb.ray_cast(Vector((x, y, 11.05)), Vector((0, 0, 1)), 5); hv = vb.ray_cast(Vector((x, y, 11.05)), Vector((0, 0, 1)), 5)
    print("UP north v", vq, "coll", None if h[0] is None else round(h[0].z, 2), "vis", None if hv[0] is None else (round(hv[0].z, 2), own[hv[2]]))
for uq in (-294.45, -294.35, -294.3, -294.25):
    x, y = W(uq, 378.3)
    h = cb.ray_cast(Vector((x, y, 10.67)), Vector((0, 0, 1)), 5); hv = vb.ray_cast(Vector((x, y, 10.67)), Vector((0, 0, 1)), 5)
    print("UP side u", uq, "coll", None if h[0] is None else round(h[0].z, 2), "vis", None if hv[0] is None else (round(hv[0].z, 2), own[hv[2]]))
PX.remove(built)
