# Read-only audit (never saves): buried / floating openings, skin bottoms vs DEM, massing closure, degenerate faces,
# coplanar opposite faces of different materials, objects without UVs.
import json, bmesh, bpy
from collections import defaultdict
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "greek_house_27630033", "GREEK_HOUSE_27630033"
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json")); d = ref["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
def objs(c):
    o = list(c.objects)
    for ch in c.children: o += objs(ch)
    return o
top = bpy.data.collections[TOP]
out = []
nouv, degen = [], 0
for o in objs(top):
    me = o.data; M = o.matrix_world
    if not me.uv_layers: nouv.append(o.name)
    for p in me.polygons:
        if p.area < 1e-8: degen += 1
        m = me.materials[p.material_index].name if me.materials else "-"
        if "Glass" in m and abs((M.to_3x3() @ p.normal).z) < 0.3:
            vs = [M @ me.vertices[v].co for v in p.vertices]
            c = sum(vs, vs[0] * 0) / len(vs)
            n = (M.to_3x3() @ p.normal).normalized()
            g = gz(c.x + n.x * 1.0, c.y + n.y * 1.0)
            zmin = min(v.z for v in vs)
            if zmin < g + 0.05:
                out.append(("BURIED_GLASS", o.name, round(c.x, 2), round(c.y, 2), round(zmin, 2), round(g, 2)))
# skin bottoms
for o in objs(top):
    if not o.name.endswith("_skin"): continue
    me = o.data; M = o.matrix_world
    zs = [(M @ v.co) for v in me.vertices]
    zb = min(v.z for v in zs)
    gmin = min(gz(v.x, v.y) for v in zs if abs(v.z - zb) < 1e-3)
    out.append(("SKIN_BOTTOM", o.name, round(zb, 2), "dem_min_under", round(gmin, 2), "OK" if zb < gmin - 0.05 else "FLOAT"))
# massing closure
for o in bpy.data.collections[TOP + "_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    vol = bm.calc_volume(signed=True); bm.free()
    if nm or vol <= 0: out.append(("MASSING_OPEN", o.name, nm, round(vol, 2)))
# coplanar opposite-facing faces between different objects (z-fight candidates): coarse hash by plane
planes = defaultdict(list)
for o in objs(top):
    me = o.data; M = o.matrix_world; R = M.to_3x3()
    for p in me.polygons:
        n = (R @ p.normal).normalized(); c = M @ p.center
        key = (round(n.x, 2), round(n.y, 2), round(n.z, 2), round(n.dot(c), 2))
        planes[key].append((o.name, me.materials[p.material_index].name if me.materials else "-", p.area, tuple(round(x, 1) for x in c)))
same = 0
for k, L in planes.items():
    objsk = {x[0] for x in L}; mats = {x[1] for x in L}
    if len(objsk) > 1 and len(mats) > 1:
        same += 1
        if same <= 25: out.append(("COPLANAR_SAMEDIR", k, sorted(objsk), sorted(mats)))
out.append(("COPLANAR_SAMEDIR_TOTAL", same))
out.append(("NO_UV", nouv)); out.append(("DEGENERATE_FACES", degen))
print("AUDIT_BEGIN"); [print(*r) for r in out]; print("AUDIT_END")
