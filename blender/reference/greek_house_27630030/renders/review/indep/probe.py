"""Independent review probe (read-only, never saves)."""
import bpy, json, math, collections
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/greek_house_27630030/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
C, S = math.cos(math.radians(-23.6)), math.sin(math.radians(-23.6))
def G(x, y): return (x * C + y * S, -x * S + y * C)
root = bpy.data.collections["GREEK_HOUSE_27630030"]
def walk(c):
    yield c
    for ch in c.children: yield from walk(ch)
objs = []
for c in walk(root):
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render: objs.append((c.name, o))
print("NOBJ", len(objs))
for cn, o in objs:
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs = [o.matrix_world @ v.co for v in me.vertices]
    mats = sorted({m.name for m in o.data.materials if m})
    zmin = min(v.z for v in vs); zmax = max(v.z for v in vs)
    # bmesh islands lowest point vs DEM
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen = set(); floats = []
    for v0 in bm.verts:
        if v0.index in seen: continue
        stack = [v0]; isl = []
        seen.add(v0.index)
        while stack:
            v = stack.pop(); isl.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen: seen.add(w.index); stack.append(w)
        ws = [o.matrix_world @ v.co for v in isl]
        lo = min(ws, key=lambda p: p.z)
        gmin = min(gz(p.x, p.y) for p in ws)
        gmax = max(gz(p.x, p.y) for p in ws)
        if lo.z > gmax + 0.25 and lo.z < gmax + 1.2:
            u, vv = G(lo.x, lo.y)
            floats.append((round(u, 2), round(vv, 2), round(lo.z, 2), round(gmax, 2), len(isl)))
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    print("OBJ", cn, o.name, len(me.polygons), mats, round(zmin, 2), round(zmax, 2), "nonmanifold", nm, "cm_collide", o.get("cm_collide"), "floats", floats[:6])
