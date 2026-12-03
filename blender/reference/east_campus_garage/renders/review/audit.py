"""Review audit for east_campus_garage (read-only: never saves the .blend).

    blender -b blender/east_campus_garage.blend --python blender/reference/east_campus_garage/renders/review/audit.py
Object bounds in frame G (NOTES.md), bottoms against the site DEM, massing closure, unsupported bottoms (ray down from
each lowest vertex: next surface below = model or DEM), glass faces below grade, cross-object coplanar faces.
"""
import bpy, bmesh, math, json, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOPN = "east_campus_garage", "EAST_CAMPUS_GARAGE"
OX, OY = 411.95, -131.83
TH = math.atan2(-27.90, 95.93); CG, SG = math.cos(TH), math.sin(TH)
site = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
d = site["dem"]
def G(x, y):
    dx, dy = x - OX, y - OY
    return (dx * CG + dy * SG, -dx * SG + dy * CG)
def gz(x, y):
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
    vol = bm.calc_volume(signed=True)
    if nm or vol <= 0: print("MASS-BAD", o.name, "nonmanifold", nm, "vol", round(vol, 1))
    bm.free()
print("MASS checked", len(bpy.data.collections[TOPN + "_MASSING"].objects))

for cn, o in objs:
    bad = sum(1 for p in o.data.polygons if p.area < 1e-6)
    if bad: print("DEGEN", o.name, bad)

# ---- BVH of the whole model
verts, tris, owner = [], [], []
for cn, o in objs:
    me = o.data; M = o.matrix_world
    me.calc_loop_triangles()
    base = len(verts); verts += [M @ v.co for v in me.vertices]
    for t in me.loop_triangles:
        tris.append(tuple(base + i for i in t.vertices)); owner.append(o.name)
bvh = BVHTree.FromPolygons(verts, tris)

# ---- unsupported bottoms: for every downward-facing face centroid / bottom vertex, the gap to what is below
float_ = collections.defaultdict(list)
for cn, o in objs:
    me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in me.polygons:
        n = (R @ p.normal).normalized()
        if n.z > -0.9 or p.area < 0.002: continue
        c = M @ p.center
        hit = bvh.ray_cast(c + Vector((0, 0, -0.002)), Vector((0, 0, -1)), 5.0)
        g = gz(c.x, c.y)
        below = max(hit[0].z if hit[0] is not None else -1e9, g)
        gap = c.z - below
        if gap > 0.04:
            u, v = G(c.x, c.y)
            float_[o.name].append((round(u, 2), round(v, 2), round(c.z, 2), round(gap, 2), hit[2] is not None and owner[hit[2]] or "DEM"))
for k, L in float_.items():
    big = [e for e in L if e[3] > 0.04]
    print("FLOAT", k, "faces", len(big), "max", max(e[3] for e in big))
    for e in sorted(big, key=lambda e: -e[3])[:6]: print("   ", e)

# ---- buried: vertical faces whose top is under the DEM (sunk detail) and glass faces below grade
for cn, o in objs:
    me = o.data; M = o.matrix_world
    zt = max((M @ v.co).z for v in me.vertices)
    vs = [M @ v.co for v in me.vertices]
    cx = sum(v.x for v in vs) / len(vs); cy = sum(v.y for v in vs) / len(vs)
    if zt < gz(cx, cy) + 0.05: print("SUNK", o.name, round(zt, 2), round(gz(cx, cy), 2))

# ---- coplanar overlaps across objects / materials
faces = []
for cn, o in objs:
    M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        if p.area < 0.02: continue
        n = (R @ p.normal).normalized()
        pts = [M @ me.vertices[i].co for i in p.vertices]
        mat = me.materials[p.material_index].name if me.materials else "?"
        faces.append((o.name, n, n.dot(pts[0]), pts, mat))
buck = collections.defaultdict(list)
for i, f in enumerate(faces):
    n = f[1]; buck[(round(n.x * 20), round(n.y * 20), round(n.z * 20), round(f[2] * 50))].append(i)
def proj(pts, n):
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    t1 = n.cross(a).normalized(); t2 = n.cross(t1)
    return [(p.dot(t1), p.dot(t2)) for p in pts]
def bbox(P): return (min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P))
hits = collections.Counter(); ex = {}
for key, idx in buck.items():
    if len(idx) < 2 or len(idx) > 6000: continue
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            fa, fb = faces[idx[a]], faces[idx[b]]
            if fa[0] == fb[0] and fa[4] == fb[4]: continue
            if fa[1].dot(fb[1]) < 0.999 or abs(fa[2] - fb[2]) > 0.005: continue
            A, B = bbox(proj(fa[3], fa[1])), bbox(proj(fb[3], fa[1]))
            ox = min(A[1], B[1]) - max(A[0], B[0]); oy = min(A[3], B[3]) - max(A[2], B[2])
            if ox > 0.02 and oy > 0.02:
                k = (fa[0], fa[4], fb[0], fb[4]); hits[k] += 1
                if k not in ex:
                    cen = sum(fa[3], Vector()) / len(fa[3])
                    ex[k] = (round(ox, 2), round(oy, 2), tuple(round(c, 2) for c in G(cen.x, cen.y)), round(cen.z, 2), tuple(round(c, 2) for c in fa[1]))
for k, n in hits.most_common(60): print("COPLANAR", n, k, ex[k])

# ---- interpenetration of detail with other objects: bench planks vs posts etc. (BVH overlap pairs)
trees = {}
for cn, o in objs:
    me = o.data; M = o.matrix_world
    trees[o.name] = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
names = [o.name for _, o in objs]
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        ov = trees[names[i]].overlap(trees[names[j]])
        if ov: print("OVERLAP", names[i], names[j], len(ov))
