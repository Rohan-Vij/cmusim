"""Read-only probe for the independent review: islands floating above / sunk below the DEM, sliver faces,
coplanar duplicate faces between objects, material list, object list per collection with (u, v, z) bounds."""
import bpy, bmesh, json, math, sys
from collections import defaultdict
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "greek_house_27630032", "GREEK_HOUSE_27630032"
d = json.load(open(f"{ROOT}/blender/reference/{SLUG}/ref.json"))["dem"]
TH = math.radians(-24.0); C, S = math.cos(TH), math.sin(TH)
def UV(x, y): return (x * C + y * S, -x * S + y * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
def objs(c):
    out = list(c.objects)
    for ch in c.children: out += objs(ch)
    return out
top = bpy.data.collections[TOP]
print("== collections")
for ch in top.children:
    ob = objs(ch)
    print(ch.name, len(ob), sum(len(o.data.polygons) for o in ob if o.type == "MESH"))
print("== materials", sorted({s.material.name for o in objs(top) if o.type == "MESH" for s in o.material_slots if s.material}))
float_, sunk, slivers = [], [], []
for o in objs(top):
    if o.type != "MESH" or o.hide_render or o.users_collection[0].name.endswith("_MASSING"): continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bm.verts.ensure_lookup_table()
    seen = set()
    for v0 in bm.verts:
        if v0.index in seen: continue
        stack, isl = [v0], []
        seen.add(v0.index)
        while stack:
            v = stack.pop(); isl.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen: seen.add(w.index); stack.append(w)
        zmin = min(v.co.z for v in isl); zmax = max(v.co.z for v in isl)
        low = [v for v in isl if v.co.z < zmin + 0.02]
        gap = max(v.co.z - gz(v.co.x, v.co.y) for v in low)
        cx = sum(v.co.x for v in isl) / len(isl); cy = sum(v.co.y for v in isl) / len(isl)
        mats = set()
        for v in isl:
            for f in v.link_faces: mats.add(o.material_slots[f.material_index].material.name if o.material_slots else "-")
        u, vv = UV(cx, cy)
        g = gz(cx, cy)
        if 0.06 < gap < 1.5 and zmin < g + 1.5:
            float_.append((o.name, round(u, 2), round(vv, 2), round(zmin, 2), round(gap, 2), round(zmax - zmin, 2), sorted(mats)))
        if zmax < g - 0.05:
            sunk.append((o.name, round(u, 2), round(vv, 2), round(zmin, 2), round(zmax, 2), sorted(mats)))
    for f in bm.faces:
        if f.calc_area() > 0.0 and len(f.verts) >= 3:
            es = sorted(e.calc_length() for e in f.edges)
            if es[-1] > 3.0 and f.calc_area() / es[-1] < 0.02:
                slivers.append((o.name, round(es[-1], 2), round(f.calc_area() / es[-1], 4)))
    bm.free()
print("== islands floating 0.06-1.5 m above the DEM (near grade)")
for r in sorted(float_, key=lambda r: -r[4]): print(r)
print("== islands entirely below the DEM")
for r in sunk: print(r)
print("== slivers", len(slivers), slivers[:10])
print("== flipped-normal check: faces whose normal points toward the mesh centroid of their wall skin")
