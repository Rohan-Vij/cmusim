"""Coplanar-overlap check in the building grid G (read-only; never saves). The review's audit.py takes bounding boxes in
world axes, which on this 5.79 deg rotated house flags faces that only share an edge. Here every face is rotated into G
first, so a face aligned with the walls gets an exact box.
    blender -b blender/filmore_4615.blend --python blender/reference/filmore_4615/src/coplanar_check.py
"""
import bpy, math, collections
from mathutils import Vector, Matrix

TH = math.radians(5.79)
R = Matrix.Rotation(-TH, 3, "Z")          # world -> G orientation
top = bpy.data.collections["FILMORE_4615"]


def walk(c):
    yield c
    for ch in c.children:
        yield from walk(ch)


faces = []
for c in walk(top):
    for o in c.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        M = o.matrix_world
        for p in o.data.polygons:
            if p.area < 0.005:
                continue
            pts = [R @ (M @ o.data.vertices[i].co) for i in p.vertices]
            n = (R @ (M.to_3x3() @ p.normal)).normalized()
            mat = o.data.materials[p.material_index].name if o.data.materials else "?"
            faces.append((o.name, n, n.dot(pts[0]), pts, mat))
buck = collections.defaultdict(list)
for i, f in enumerate(faces):
    n = f[1]
    buck[(round(n.x * 20), round(n.y * 20), round(n.z * 20), round(f[2] * 50))].append(i)


def proj(P, n):
    ax = max(range(3), key=lambda k: abs(n[k]))
    k1, k2 = [k for k in range(3) if k != ax]
    return [(p[k1], p[k2]) for p in P]


def bb(P):
    return min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)


hits = collections.Counter()
ex = {}
for idx in buck.values():
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            fa, fb = faces[idx[a]], faces[idx[b]]
            if fa[0] == fb[0] and fa[4] == fb[4]:
                continue
            if fa[1].dot(fb[1]) < 0.999 or abs(fa[2] - fb[2]) > 0.005:
                continue
            A, B = bb(proj(fa[3], fa[1])), bb(proj(fb[3], fa[1]))
            ox = min(A[1], B[1]) - max(A[0], B[0])
            oy = min(A[3], B[3]) - max(A[2], B[2])
            if ox > 0.005 and oy > 0.005:
                k = (fa[0], fa[4], fb[0], fb[4])
                hits[k] += 1
                cen = sum(fa[3], Vector()) / len(fa[3])
                ex.setdefault(k, (round(ox, 3), round(oy, 3), tuple(round(x, 2) for x in cen), tuple(round(x, 2) for x in fa[1])))
print("COPLANAR_G pairs", sum(hits.values()))
for k, n in hits.most_common(60):
    same = k[1] == k[3]
    print("COPLANAR_G", n, "same-material" if same else "DIFFERENT", k, ex[k])
