"""Depth-fighting check (read-only, never saves): coplanar / near-coplanar overlapping faces facing the same way.

    blender -b blender/cohon_uc.blend --python blender/reference/cohon_uc/src/overlap_check.py -- [max_gap_m]

Every evaluated mesh triangle of COHON_UC (arrays applied, hide_render skipped) is bucketed by facing direction and
plane offset; same-facing triangles of different objects (or materials) whose planes are within max_gap (default
0.06 m) are clipped against each other in the plane and the overlap area is summed per pair. Prints the pairs with
more than 0.1 m2, split into exact (< 5 mm) and near (< max_gap) and flags glass in front of an opaque face.
"""
import math
import sys
from collections import defaultdict

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GAP = float(argv[0]) if argv else 0.06
root = bpy.data.collections["COHON_UC"]


def objs(c):
    for o in c.objects:
        yield o
    for ch in c.children:
        yield from objs(ch)


dg = bpy.context.evaluated_depsgraph_get()
T = []      # (obj, mat, n, d, pts)
for o in set(objs(root)):
    if o.type != "MESH" or o.hide_render:
        continue
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    M = e.matrix_world
    for t in me.loop_triangles:
        P = [M @ me.vertices[i].co for i in t.vertices]
        n = (P[1] - P[0]).cross(P[2] - P[0])
        if n.length < 1e-6:
            continue
        a = n.length / 2
        n.normalize()
        mat = me.materials[t.material_index].name if me.materials else "?"
        T.append((o.name, mat, n, n.dot(P[0]), P, a))
    e.to_mesh_clear()
print("triangles", len(T))


def basis(n):
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(a).normalized()
    return u, n.cross(u)


def clip(poly, a, b):
    """keep the part of poly left of edge a->b (2D)."""
    out = []
    ex, ey = b[0] - a[0], b[1] - a[1]
    side = lambda p: ex * (p[1] - a[1]) - ey * (p[0] - a[0])
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        sp, sq = side(p), side(q)
        if sp >= 0:
            out.append(p)
        if (sp >= 0) != (sq >= 0):
            t = sp / (sp - sq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def area2(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) / 2


def ccw(p):
    s = (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[1][1] - p[0][1]) * (p[2][0] - p[0][0])
    return p if s > 0 else p[::-1]


buckets = defaultdict(list)
for i, (on, mt, n, d, P, a) in enumerate(T):
    key = (round(n.x * 50), round(n.y * 50), round(n.z * 50))
    buckets[key].append(i)

pairs = defaultdict(lambda: [0.0, 9.0])
for key, idx in buckets.items():
    n = T[idx[0]][2]
    bu, bv = basis(n)
    proj = {}
    grid = defaultdict(list)
    for i in idx:
        P = T[i][4]
        q = ccw([(p.dot(bu), p.dot(bv)) for p in P])
        proj[i] = q
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        for gx in range(int(math.floor(min(xs) / 4)), int(math.floor(max(xs) / 4)) + 1):
            for gy in range(int(math.floor(min(ys) / 4)), int(math.floor(max(ys) / 4)) + 1):
                grid[(gx, gy)].append(i)
    seen = set()
    for cell, ids in grid.items():
        for x in range(len(ids)):
            i = ids[x]
            for y in range(x + 1, len(ids)):
                j = ids[y]
                if (i, j) in seen:
                    continue
                seen.add((i, j))
                A, B = T[i], T[j]
                if A[0] == B[0] and A[1] == B[1]:
                    continue
                cB = (B[4][0] + B[4][1] + B[4][2]) / 3
                gap = abs(A[2].dot(cB) - A[3])          # B's distance from A's plane (not d_A - d_B: normal noise)
                if gap > GAP or A[2].dot(B[2]) < 0.999:
                    continue
                pa, pb = proj[i], proj[j]
                if max(p[0] for p in pa) <= min(p[0] for p in pb) or max(p[0] for p in pb) <= min(p[0] for p in pa):
                    continue
                if max(p[1] for p in pa) <= min(p[1] for p in pb) or max(p[1] for p in pb) <= min(p[1] for p in pa):
                    continue
                poly = pa
                for k in range(3):
                    poly = clip(poly, pb[k], pb[(k + 1) % 3])
                    if len(poly) < 3:
                        break
                if len(poly) < 3:
                    continue
                ar = area2(poly)
                if ar < 1e-4:
                    continue
                k_ = tuple(sorted([(A[0], A[1]), (B[0], B[1])])) + ("exact" if gap < 0.005 else "near",)
                pairs[k_][0] += ar
                pairs[k_][1] = min(pairs[k_][1], gap)

rows = sorted(pairs.items(), key=lambda kv: -kv[1][0])
gl = lambda m: "Glass" in m
print("EXACT (< 5 mm), different object or material, > 0.1 m2:")
for (a, b, cl), (ar, gap) in rows:
    if cl == "exact" and ar > 0.1:
        print("  %7.2f m2  gap %.3f  %s [%s]  x  %s [%s]" % (ar, gap, a[0], a[1], b[0], b[1]))
print("NEAR (< %.2f m), different materials, > 0.5 m2:" % GAP)
for (a, b, cl), (ar, gap) in rows:
    if cl == "near" and ar > 0.5 and a[1] != b[1]:
        print("  %7.2f m2  gap %.3f  %s [%s]  x  %s [%s]%s" % (ar, gap, a[0], a[1], b[0], b[1],
                                                         "  GLASS" if gl(a[1]) != gl(b[1]) else ""))
