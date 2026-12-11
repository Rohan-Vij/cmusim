# Read-only (never saves): exact coplanar-overlap check for HENRY_4626. Faces that face the same way in the same plane
# (5 mm) are clipped against each other (convex polygon clipping in the plane's own 2D frame), so faces that only share
# an edge are not reported (the review's audit.py used axis-aligned bounding boxes in a rotated frame).
#   blender -b blender/henry_4626.blend --python blender/reference/henry_4626/src/coplanar_check.py
import collections

import bpy
from mathutils import Vector

TOP = "HENRY_4626"


def objs(c):
    out = [o for o in c.objects if o.type == "MESH" and not o.hide_render]
    for ch in c.children:
        out += objs(ch)
    return out


def clip(P, Q):
    """Sutherland-Hodgman: P clipped by convex CCW Q (2D lists)"""
    out = P
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]
        inp, out = out, []
        if not inp:
            break
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def area(P):
    return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))


faces = []
for o in objs(bpy.data.collections[TOP]):
    M = o.matrix_world
    R = M.to_3x3()
    me = o.data
    for p in me.polygons:
        if p.area < 1e-4:
            continue
        n = (R @ p.normal).normalized()
        pts = [M @ me.vertices[i].co for i in p.vertices]
        mt = me.materials[p.material_index].name if me.materials else "?"
        faces.append((o.name, n, n.dot(pts[0]), pts, mt))

buck = collections.defaultdict(list)
for i, f in enumerate(faces):
    n = f[1]
    buck[(round(n.x * 20), round(n.y * 20), round(n.z * 20), round(f[2] * 50))].append(i)

hits = collections.defaultdict(float)
ex = {}
for idx in buck.values():
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            fa, fb = faces[idx[a]], faces[idx[b]]
            if fa[1].dot(fb[1]) < 0.999 or abs(fa[2] - fb[2]) > 0.005:
                continue
            n = fa[1]
            ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
            t1 = n.cross(ax).normalized()
            t2 = n.cross(t1)
            A = [(p.dot(t1), p.dot(t2)) for p in fa[3]]
            B = [(p.dot(t1), p.dot(t2)) for p in fb[3]]
            if area(A) < 0:
                A = A[::-1]
            if area(B) < 0:
                B = B[::-1]
            I = clip(A, B)
            ar = abs(area(I)) if len(I) > 2 else 0.0
            if ar > 1e-4:
                k = (fa[0], fa[4], fb[0], fb[4])
                hits[k] += ar
                ex.setdefault(k, (round(fa[3][0].x, 2), round(fa[3][0].y, 2), round(fa[3][0].z, 2)))
for k, ar in sorted(hits.items(), key=lambda kv: -kv[1]):
    print("OVERLAP", round(ar, 4), "m2", k, ex[k])
print("OVERLAP_PAIRS", len(hits))
