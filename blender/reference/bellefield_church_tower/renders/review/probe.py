"""Read-only review probe (never saves). blender -b blender/bellefield_church_tower.blend --python probe.py"""
import bpy, bmesh, math, json, mathutils
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SL = "BELLEFIELD_CHURCH_TOWER"
TH = math.radians(20.0); C, S = math.cos(TH), math.sin(TH); OX, OY = -539.40, 203.00
def UV(x, y):
    dx, dy = x - OX, y - OY
    return (dx * C + dy * S, -dx * S + dy * C)
ref = json.load(open(ROOT + "/blender/reference/bellefield_church_tower/ref.json"))
d = ref["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
dg = bpy.context.evaluated_depsgraph_get()
model = [o for o in bpy.data.objects if o.type == "MESH" and any(c.name.startswith(SL) for c in o.users_collection) and not o.hide_render]
print("N objects", len(model))
rows = []
for o in model:
    me = o.evaluated_get(dg).to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    nonman = sum(1 for e in bm.edges if not e.is_manifold)
    vol = bm.calc_volume(signed=True)
    zs = [v.co.z for v in bm.verts]; us = [UV(v.co.x, v.co.y) for v in bm.verts]
    mats = sorted({o.material_slots[f.material_index].material.name for f in bm.faces if o.material_slots})
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-7)
    rows.append(dict(name=o.name, coll=o.users_collection[0].name.replace(SL + "_", ""), tris=len(bm.faces), nonmanifold_edges=nonman,
        vol=round(vol, 3), zmin=round(min(zs), 2), zmax=round(max(zs), 2),
        umin=round(min(u for u, v in us), 2), umax=round(max(u for u, v in us), 2), vmin=round(min(v for u, v in us), 2), vmax=round(max(v for u, v in us), 2),
        mats=mats, collide=o.get("cm_collide", 1), degen=degen, text=o.get("text")))
    bm.free(); o.evaluated_get(dg).to_mesh_clear()
for r in sorted(rows, key=lambda r: r["coll"]):
    print(json.dumps(r))
# coplanar overlap check: sample face centers of each object, raycast slightly off the normal into other objects
bvh = {}
for o in model:
    bm = bmesh.new(); bm.from_mesh(o.evaluated_get(dg).to_mesh()); bm.transform(o.matrix_world)
    bvh[o.name] = (BVHTree.FromBMesh(bm), bm)
zf = []
for a in model:
    ta, bma = bvh[a.name]
    for f in bma.faces:
        if f.calc_area() < 0.01: continue
        c = f.calc_center_median(); n = f.normal
        for b in model:
            if b is a: continue
            tb, _ = bvh[b.name]
            hit = tb.find_nearest(c, 0.004)
            if hit[0] is not None and abs(hit[1].dot(n)) > 0.999:
                zf.append((a.name, b.name, tuple(round(x, 2) for x in c)))
                break
print("COPLANAR face pairs (sampled):", len(zf))
seen = set()
for a, b, c in zf:
    k = tuple(sorted((a, b)))
    if k in seen: continue
    seen.add(k); print("  ", a, "<>", b, c)
# ground contact of the base: DEM under shaft corners and step foot
for nm, u, v in [("SW", -3.05, -3.42), ("SE", 3.12, -3.42), ("NE", 3.12, 2.62), ("NW", -3.05, 2.62), ("door", 0.2, -3.42), ("stepfoot", 0.2, -6.07), ("stepfoot_E", 3.6, -6.07), ("stepfoot_W", -1.8, -6.07)]:
    x = OX + u * C - v * S; y = OY + u * S + v * C
    print("DEM", nm, round(x, 2), round(y, 2), round(gz(x, y), 2))
