import bpy, bmesh, math, json, sys
from collections import defaultdict
from mathutils import Vector
root = bpy.data.collections["CONSTRUCTION_1511149577"]
def objs(c):
    out = list(c.objects)
    for ch in c.children: out += objs(ch)
    return out
obs = [o for o in objs(root) if o.type == "MESH" and not o.hide_render]
print("objects", len(obs))
faces = []
inv = []
for o in obs:
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    M = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    # signed volume per connected component
    bm.faces.ensure_lookup_table()
    seen = set(); 
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; comp = []
        seen.add(f.index)
        while stack:
            g = stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        closed = all(len(e.link_faces) == 2 for g in comp for e in g.edges)
        if closed:
            vol = 0.0
            for g in comp:
                vs = [M @ v.co for v in g.verts]
                for i in range(1, len(vs) - 1):
                    vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6
            if vol < -1e-4: inv.append((o.name, round(vol, 3), len(comp)))
    for f in bm.faces:
        vs = [M @ v.co for v in f.verts]
        n = (M.to_3x3() @ f.normal).normalized()
        if n.length < 0.5: continue
        mat = o.material_slots[f.material_index].material.name if o.material_slots and o.material_slots[f.material_index].material else "?"
        faces.append((o.name, mat, n, vs, f.calc_area()))
    bm.free()
print("faces", len(faces))
print("inverted closed components", len(inv), inv[:15])
# coplanar scan: bucket by quantised normal; compare plane offsets
B = defaultdict(list)
for k, (on, mat, n, vs, a) in enumerate(faces):
    if a < 0.02: continue
    key = (round(n.x, 2), round(n.y, 2), round(n.z, 2))
    d = n.dot(vs[0])
    B[key].append((d, k))
hits = defaultdict(float)
def basis(n):
    t = Vector((0, 0, 1)).cross(n)
    if t.length < 1e-3: t = Vector((1, 0, 0))
    t.normalize(); b = n.cross(t); return t, b
def poly2(vs, t, b): return [(v.dot(t), v.dot(b)) for v in vs]
def bbox(p): xs = [q[0] for q in p]; ys = [q[1] for q in p]; return min(xs), max(xs), min(ys), max(ys)
for key, lst in B.items():
    lst.sort()
    n = Vector(key).normalized(); t, b = basis(n)
    for i in range(len(lst)):
        d0, k0 = lst[i]
        j = i + 1
        while j < len(lst) and lst[j][0] - d0 <= 0.035:
            d1, k1 = lst[j]; j += 1
            f0, f1 = faces[k0], faces[k1]
            if f0[0] == f1[0] and f0[1] == f1[1]: continue
            a0 = bbox(poly2(f0[3], t, b)); a1 = bbox(poly2(f1[3], t, b))
            w = min(a0[1], a1[1]) - max(a0[0], a1[0]); h = min(a0[3], a1[3]) - max(a0[2], a1[2])
            if w > 0.02 and h > 0.02:
                gap = round(abs(d1 - d0), 3)
                hits[(f0[0], f0[1], f1[0], f1[1], gap)] += w * h
tot = sorted(hits.items(), key=lambda kv: -kv[1])
print("coplanar/near-coplanar overlaps (same facing, <=3.5cm, bbox overlap):", len(tot))
for (a, ma, bb, mb, gap), area in tot[:40]:
    if area > 0.5: print(f"  {a}[{ma}] vs {bb}[{mb}] gap {gap} area~{area:.1f}")
# glass vs opaque different-facing? also opposite-facing coincident (back-to-back) skip
# lowest z per object
low = sorted(((min(v.z for f in faces if f[0]==o.name for v in f[3]), o.name) for o in obs))
print("lowest:", low[:8])
mats = defaultdict(int)
for f in faces: mats[f[1]] += 1
print("faces per material", dict(mats))
for o in obs:
    if o.get("cm_collide") is not None: pass
print("names:", sorted(o.name for o in obs))
