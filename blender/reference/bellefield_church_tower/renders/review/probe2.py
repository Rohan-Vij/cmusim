"""Read-only probe 2 (never saves): z-fight (same-facing coplanar), per-component normals, clearance to bellefield_towers glb."""
import bpy, bmesh, math, mathutils
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SL = "BELLEFIELD_CHURCH_TOWER"
TH = math.radians(20.0); C, S = math.cos(TH), math.sin(TH); OX, OY = -539.40, 203.00
def UV(p): dx, dy = p.x - OX, p.y - OY; return (round(dx * C + dy * S, 2), round(-dx * S + dy * C, 2), round(p.z, 2))
dg = bpy.context.evaluated_depsgraph_get()
model = [o for o in bpy.data.objects if o.type == "MESH" and any(c.name.startswith(SL) for c in o.users_collection) and not o.hide_render]
BM = {}
for o in model:
    bm = bmesh.new(); bm.from_mesh(o.evaluated_get(dg).to_mesh()); bm.transform(o.matrix_world); bm.normal_update()
    BM[o.name] = bm
# 1. per-component signed volume for closed components (negative => inverted normals)
print("== inverted closed components ==")
for o in model:
    bm = BM[o.name]; seen = set(); bad = []
    for f in bm.faces:
        if f.index in seen: continue
        comp = []; stack = [f]; seen.add(f.index)
        while stack:
            g = stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        edges = {e for g in comp for e in g.edges}
        if all(len(e.link_faces) == 2 for e in edges):
            vol = 0.0
            for g in comp:
                vs = [v.co for v in g.verts]
                for i in range(1, len(vs) - 1):
                    vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
            if vol < -1e-6:
                bad.append((round(vol, 4), UV(comp[0].calc_center_median())))
    if bad: print(o.name, len(bad), bad[:6])
# 2. same-facing coplanar overlap across or within objects (z-fight candidates)
print("== same-facing coplanar (z-fight) ==")
trees = {n: BVHTree.FromBMesh(b) for n, b in BM.items()}
hits = {}
for a in model:
    for f in BM[a.name].faces:
        if f.calc_area() < 0.004: continue
        c = f.calc_center_median(); n = f.normal
        for b in model:
            if b is a: continue
            loc, nb, idx, dist = trees[b.name].find_nearest(c, 0.003)
            if loc is not None and nb.dot(n) > 0.999:
                key = tuple(sorted((a.name, b.name)))
                hits.setdefault(key, []).append((UV(c), round(f.calc_area(), 3)))
for k, v in sorted(hits.items(), key=lambda kv: -len(kv[1])):
    print(k, len(v), "area", round(sum(a for _, a in v), 3), v[:3])
# 3. clearance to bellefield_towers
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=ROOT + "/public/models/bellefield_towers.glb")
bt = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
print("== bellefield_towers glb:", len(bt), "meshes", [o.name for o in bt])
dg = bpy.context.evaluated_depsgraph_get()
btbm = bmesh.new()
for o in bt:
    m = o.evaluated_get(dg).to_mesh(); m.transform(o.matrix_world); btbm.from_mesh(m)
btt = BVHTree.FromBMesh(btbm)
zs = [v.co.z for v in btbm.verts]; print("BT z range", min(zs), max(zs))
xs = [v.co.x for v in btbm.verts]; ys = [v.co.y for v in btbm.verts]; print("BT x", min(xs), max(xs), "y", min(ys), max(ys))
for o in bt:
    print("  ", o.name, len(o.data.polygons))
best = []
for o in model:
    dmin = (9e9, None, None)
    for v in BM[o.name].verts:
        loc, n, i, d = btt.find_nearest(v.co, 6.0)
        if loc is not None and d < dmin[0]: dmin = (d, v.co.copy(), loc)
    if dmin[1] is not None: best.append((round(dmin[0], 3), o.name, UV(dmin[1]), tuple(round(x, 2) for x in dmin[2])))
best.sort()
print("== nearest BT distance per object (<6 m) ==")
for b in best[:15]: print(b)
# intersection test: any overlap of BVHs
for o in model:
    t = trees[o.name]
    ov = t.overlap(btt)
    if ov: print("OVERLAP", o.name, len(ov))
# BT geometry inside the church tower plan region (u -4..4.5, v -7..3.5)?
inside = [v.co for v in btbm.verts if -4.5 < (v.co.x-OX)*C+(v.co.y-OY)*S < 5 and -7 < -(v.co.x-OX)*S+(v.co.y-OY)*C < 3.6]
print("BT verts inside tower+steps plan box:", len(inside), [UV(p) for p in inside[:10]])
