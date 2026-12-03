"""Independent review probe (read-only, never saves): materials, per-island ground contact, normals sanity."""
import bpy, bmesh, json, math, mathutils
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/greek_house_27630262/ref.json"))["dem"]
TH = math.radians(-23.7); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
def gz(x, y):
    fx = (x - d["x0"]) / d["cell"]; fy = (y - d["y0"]) / d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), d["nx"] - 2); j0 = min(max(int(math.floor(fy)), 0), d["ny"] - 2)
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    z = lambda i, j: d["z"][j * d["nx"] + i]
    return (z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty) + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty
root = bpy.data.collections["GREEK_HOUSE_27630262"]
objs = []
def walk(c):
    objs.extend(o for o in c.objects if o.type == "MESH" and not o.hide_render)
    for ch in c.children: walk(ch)
walk(root)
for m in bpy.data.materials:
    if m.users:
        bc = None
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    bc = tuple(round(v, 3) for v in n.inputs["Base Color"].default_value[:3]); rough = round(n.inputs["Roughness"].default_value, 2); met = round(n.inputs["Metallic"].default_value, 2)
        print("MAT", m.name, "base", bc, "rough", rough if bc else None, "metal", met if bc else None, "viewport", tuple(round(v, 3) for v in m.diffuse_color[:3]))
# islands near the ground: lowest vertex vs DEM
for o in objs:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bm.verts.ensure_lookup_table()
    seen = set(); islands = []
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; isl = []
        seen.add(v.index)
        while stack:
            a = stack.pop(); isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen: seen.add(b.index); stack.append(b)
        islands.append(isl)
    for isl in islands:
        zmin = min(v.co.z for v in isl)
        low = [v for v in isl if v.co.z < zmin + 0.02]
        gaps = [v.co.z - gz(v.co.x, v.co.y) for v in low]
        gmax = max(gaps); gmin = min(gaps)
        if zmin < 23 and gmax > 0.08:  # anything near grade whose bottom is above the DEM somewhere
            cx = sum(v.co.x for v in isl) / len(isl); cy = sum(v.co.y for v in isl) / len(isl)
            u, vv = G(cx, cy)
            dz = max(v.co.z for v in isl) - zmin
            print("FLOAT?", o.name, "u %.2f v %.2f" % (u, vv), "zmin %.2f h %.2f" % (zmin, dz), "gap max %.2f min %.2f" % (gmax, gmin), "nverts", len(isl))
    # normals: faces pointing at the building centroid from outside (rough)
    bm.free()
print("DONE")
# extra: per-object summary, signs, collide flags, sliver / coplanar hints
for o in sorted(objs, key=lambda o: o.users_collection[0].name + o.name):
    ws = [o.matrix_world @ v.co for v in o.data.vertices]
    mats = [s.material.name if s.material else None for s in o.material_slots]
    zs = [w.z for w in ws]
    print("OBJ", o.users_collection[0].name.replace("GREEK_HOUSE_27630262", "~"), o.name, "tris", sum(len(p.vertices) - 2 for p in o.data.polygons), "z %.2f-%.2f" % (min(zs), max(zs)), "mats", mats, "collide", o.get("cm_collide"), "text", repr(o.get("text")))
