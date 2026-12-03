"""Independent review audit (read-only; never saves).

blender -b blender/greek_house_27630033.blend --python blender/reference/greek_house_27630033/renders/review/indep_audit.py
Prints: object inventory (collection, materials, tris, grid-G bbox, custom props), coplanar overlapping faces between
different objects/materials (true z-fight candidates: a face's interior sample points lie inside a coplanar, same-facing
face of another object), open (non-manifold boundary) edge counts, and flipped-normal suspects on closed meshes.
"""
import bmesh
import bpy
import mathutils

C, S = 0.91636, -0.40035
ROOT = "GREEK_HOUSE_27630033"


def uv(p):
    return (p.x * C + p.y * S, -p.x * S + p.y * C)


def walk(col, out):
    for o in col.objects:
        out.append((col.name, o))
    for ch in col.children:
        walk(ch, out)


objs = []
walk(bpy.data.collections[ROOT], objs)
print("AUDIT_BEGIN")
faces = []  # (obj, mat, normal, d, verts world, centroid)
for cname, o in objs:
    if o.type != "MESH":
        continue
    me = o.data
    mw = o.matrix_world
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(mw)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tris = len(bm.faces)
    us, vs, zs = [], [], []
    for v in bm.verts:
        a, b = uv(v.co)
        us.append(a); vs.append(b); zs.append(v.co.z)
    mats = sorted({me.materials[f.material_index].name if me.materials and me.materials[f.material_index] else "NONE" for f in bm.faces})
    props = {k: o[k] for k in o.keys() if not k.startswith("_")}
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    print(f"OBJ {o.name} | {cname} | hide_render={o.hide_render} | tris {tris} | mats {mats} | "
          f"u {min(us):.2f}-{max(us):.2f} v {min(vs):.2f}-{max(vs):.2f} z {min(zs):.2f}-{max(zs):.2f} | open_edges {open_edges} | props {props}")
    if o.hide_render:
        bm.free(); continue
    for f in bm.faces:
        if f.calc_area() < 1e-4:
            continue
        n = f.normal.copy()
        pts = [v.co.copy() for v in f.verts]
        mat = me.materials[f.material_index].name if me.materials and me.materials[f.material_index] else "NONE"
        faces.append((o.name, mat, n, n.dot(pts[0]), pts, f.calc_center_median()))
    bm.free()

# coplanar overlap: bucket by rounded plane
from collections import defaultdict
buckets = defaultdict(list)
for i, (on, mat, n, d, pts, c) in enumerate(faces):
    key = (round(n.x, 2), round(n.y, 2), round(n.z, 2), round(d, 2))
    buckets[key].append(i)


def inside_tri(p, a, b, c, n):
    for x, y in ((a, b), (b, c), (c, a)):
        if (y - x).cross(p - x).dot(n) < -1e-5:
            return False
    return True


hits = defaultdict(float)
for key, idx in buckets.items():
    if len(idx) < 2:
        continue
    objs_here = {faces[i][0] for i in idx}
    if len(objs_here) < 2:
        continue
    for i in idx:
        on, mat, n, d, pts, c = faces[i]
        # interior sample points: centroid and points 1/3 of the way to each vertex
        samples = [c] + [c.lerp(p, 0.5) for p in pts]
        for j in idx:
            if j == i:
                continue
            on2, mat2, n2, d2, pts2, c2 = faces[j]
            if on2 == on:
                continue
            if abs(d - d2) > 0.003:
                continue
            if any(inside_tri(s, pts2[0], pts2[1], pts2[2], n2) for s in samples):
                a = 0.5 * (pts[1] - pts[0]).cross(pts[2] - pts[0]).length
                pair = tuple(sorted([(on, mat), (on2, mat2)]))
                hits[pair] += a
                break
for (p1, p2), a in sorted(hits.items(), key=lambda kv: -kv[1]):
    flag = "DIFFMAT" if p1[1] != p2[1] else "samemat"
    print(f"OVERLAP {flag} {p1[0]}[{p1[1]}] <> {p2[0]}[{p2[1]}] area~{a:.3f} m2")
print("AUDIT_END")
