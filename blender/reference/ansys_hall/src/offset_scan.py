# Read-only depth-fighting scan for ANSYS Hall (export pass, review defect 3; copied from scaife_hall). Never saves.
#   blender -b blender/ansys_hall.blend --python blender/reference/ansys_hall/src/offset_scan.py
# For every face of every SCAIFE_HALL mesh (world space, modifiers applied) it samples the face centre and four
# inset points, casts a ray backwards (against the face normal) up to LIM metres, and records a hit on a face of a
# DIFFERENT material that faces the same way (dot > 0.5): that face lies just behind the sampled one and will
# depth-fight with it at range. Glass gets LIM_GLASS (0.2 m clearance target); other faces LIM (0.06 m).
# Prints area per (object, material -> hit object, material) pair, worst first.
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TOP = "ANSYS_HALL"
LIM_GLASS, LIM = 0.20, 0.06


def objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += objs(ch)
    return out


dg = bpy.context.evaluated_depsgraph_get()
V, F, META = [], [], []
for o in objs(bpy.data.collections[TOP]):
    if o.type != "MESH" or o.hide_render:
        continue
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    mw = o.matrix_world
    base = len(V)
    V += [mw @ v.co for v in me.vertices]
    for p in me.polygons:
        F.append([base + i for i in p.vertices])
        mn = me.materials[p.material_index].name if me.materials else "?"
        META.append((o.name, mn))
    e.to_mesh_clear()
bvh = BVHTree.FromPolygons(V, F, epsilon=0.0)


def normal(f):
    P = [V[i] for i in F[f]]
    n = Vector((0, 0, 0))
    for i in range(1, len(P) - 1):
        n += (P[i] - P[0]).cross(P[i + 1] - P[0])
    return n, P


acc = {}
for fi in range(len(F)):
    n, P = normal(fi)
    area = n.length / 2
    if area < 1e-4:
        continue
    n.normalize()
    obn, mn = META[fi]
    glass = "Glass" in mn
    lim = LIM_GLASS if glass else LIM
    c = sum(P, Vector()) / len(P)
    pts = [c] + [c + (p - c) * 0.8 for p in P[:4]]
    hits = 0
    other = None
    for q in pts:
        loc, hn, hi, d = bvh.ray_cast(q - n * 0.002, -n, lim)
        if hi is None:
            continue
        ho, hm = META[hi]
        if hm == mn or hn.dot(n) < 0.5:
            continue
        hits += 1
        other = (ho, hm, round(d + 0.002, 3))
    if hits:
        k = (obn, mn, other[0], other[1])
        a, dmin = acc.get(k, (0.0, 9.0))
        acc[k] = (a + area * hits / len(pts), min(dmin, other[2]))

rows = sorted(acc.items(), key=lambda kv: -kv[1][0])
tot_g = sum(a for (o, m, ho, hm), (a, d) in rows if "Glass" in m)
tot_o = sum(a for (o, m, ho, hm), (a, d) in rows if "Glass" not in m)
print(f"OFFSET_SCAN glass_within_{LIM_GLASS}m={tot_g:.1f}m2 opaque_within_{LIM}m={tot_o:.1f}m2 pairs={len(rows)}")
for (o, m, ho, hm), (a, d) in rows[:40]:
    print(f"  {a:8.2f} m2  {o}:{m}  ->  {ho}:{hm}  min {d} m")
