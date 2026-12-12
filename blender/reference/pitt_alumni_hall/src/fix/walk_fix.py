"""Export-pass walk check (copy of the review walk2.py with the fixed approaches) for pitt_alumni_hall (read-only: never saves the .blend). Adapted from the Boss House review.

    blender -b blender/pitt_alumni_hall.blend --python blender/reference/pitt_alumni_hall/renders/review/audit.py
"""
import bpy, bmesh, math, json, collections
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOPN = "pitt_alumni_hall", "PITT_ALUMNI_HALL"
TH = math.radians(43.5); C, S = math.cos(TH), math.sin(TH)
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
d = ref["dem"]; dsm = ref["dsm"]
def G(x, y): return (x * C + y * S, -x * S + y * C)
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    # bilinear DEM
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty

top = bpy.data.collections[TOPN]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = []
for c in walk(top):
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render: objs.append((c.name, o))
print("NOBJ", len(objs))
for m in bpy.data.materials:
    if m.users: print("MAT", m.name, "users", m.users, "cull", m.use_backface_culling, tuple(round(v, 2) for v in m.diffuse_color))

for cn, o in sorted(objs, key=lambda t: t[0]):
    me = o.data; M = o.matrix_world
    vs = [M @ v.co for v in me.vertices]
    gu = [G(v.x, v.y) for v in vs]
    us = [p[0] for p in gu]; vv = [p[1] for p in gu]
    zmin = min(v.z for v in vs); zmax = max(v.z for v in vs)
    low = [v for v in vs if v.z < zmin + 0.05]
    gaps = [v.z - gz(v.x, v.y) for v in low]
    mats = sorted({me.materials[p.material_index].name for p in me.polygons if me.materials})
    tri = sum(len(p.vertices) - 2 for p in me.polygons)
    print("OBJ", o.name, cn, tri, "u", round(min(us), 2), round(max(us), 2), "v", round(min(vv), 2), round(max(vv), 2),
          "z", round(zmin, 2), round(zmax, 2), "bot-dem", round(min(gaps), 2), round(max(gaps), 2), "collide", o.get("cm_collide"), "text", o.get("text"), ",".join(mats))

for o in bpy.data.collections[TOPN + "_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.transform(o.matrix_world)
    print("MASS", o.name, "nonmanifold", nm, "vol", round(bm.calc_volume(signed=True), 1), "faces", len(bm.faces))
    bm.free()

for cn, o in objs:
    bad = sum(1 for p in o.data.polygons if p.area < 1e-6)
    if bad: print("DEGEN", o.name, bad)

# walk2: door thresholds with rays cast from below the portal heads (z0), collider sources only, plus horizontal
# rays at knee (0.5 m over the local top) and chest (1.2 m) height along the walk to find the first blocking face.
col_objs = [(cn, o) for cn, o in objs if "_DETAIL" not in cn and o.get("cm_collide", 1) != 0 and not o.name.startswith("SIGN_")]
cv, ct = [], []
for cn, o in col_objs:
    me = o.data; M = o.matrix_world; base = len(cv)
    cv += [M @ v.co for v in me.vertices]; me.calc_loop_triangles(); ct += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
cb = BVHTree.FromPolygons(cv, ct)
av, at = [], []
for cn, o in objs:
    me = o.data; M = o.matrix_world; base = len(av)
    av += [M @ v.co for v in me.vertices]; me.calc_loop_triangles(); at += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
ab = BVHTree.FromPolygons(av, at)
def prof(name, u0, v0, u1, v1, z0, n=60):
    print("WALK2", name)
    du, dv = u1 - u0, v1 - v0; L = math.hypot(du, dv)
    dx, dy = W(du / L, dv / L)
    for k in range(n + 1):
        t = k / n; u = u0 + du * t; v = v0 + dv * t; x, y = W(u, v)
        h = cb.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)))
        zt = gz(x, y) if h[0] is None else h[0].z
        hz = []
        for dzz in (0.5, 1.2):
            hh = cb.ray_cast(Vector((x, y, zt + dzz)), Vector((dx, dy, 0)), 0.6)
            hz.append(None if hh[0] is None else round(hh[3], 2))
        hv = ab.ray_cast(Vector((x, y, zt + 1.2)), Vector((dx, dy, 0)), 0.6)
        print("  Q", round(u, 2), round(v, 2), "dem", round(gz(x, y), 3), "top", round(zt, 3), "coll" if h[0] is not None else "terr",
              "block<0.6 knee/chest", hz, "visual", None if hv[0] is None else round(hv[3], 2))
prof("tennyson", -433.5, 527.74, -442.2, 527.74, 12.0, 87)
prof("tennyson_se_edge", -433.5, 524.9, -441.9, 524.9, 12.0, 42)
prof("tennyson_nw_edge", -433.5, 530.6, -441.9, 530.6, 12.0, 42)
prof("rear_stair", -475.37, 568.0, -475.37, 559.5, 12.5, 85)
prof("rear_wooddoor", -472.77, 568.0, -472.77, 559.5, 12.5, 34)
prof("ramp", -455.0, 560.45, -467.0, 560.45, 12.5, 60)
prof("lytton", -509.0, 527.77, -501.0, 527.77, 12.0, 40)
