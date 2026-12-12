"""Review probe (read-only, never saves): inventory, materials, extents, normals, ground contact."""
import bpy, bmesh, json, math, mathutils
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/schenley_plaza_pavilion/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
root = bpy.data.collections["SCHENLEY_PLAZA_PAVILION"]
def walk(c, out):
    for o in c.objects: out.append((c.name, o))
    for ch in c.children: walk(ch, out)
objs = []; walk(root, objs)
dg = bpy.context.evaluated_depsgraph_get()
for cn, o in objs:
    if o.type != "MESH": print(cn, o.name, o.type); continue
    me = o.evaluated_get(dg).to_mesh()
    vs = [o.matrix_world @ v.co for v in me.vertices]
    xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    mats = sorted({me.materials[p.material_index].name if me.materials and me.materials[p.material_index] else "-" for p in me.polygons})
    bm = bmesh.new(); bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    zero = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    bm.free()
    props = {k: o[k] for k in o.keys() if not k.startswith("_")}
    print(f"{cn:40s} {o.name:28s} tris {tris:5d} x {min(xs):8.2f}..{max(xs):8.2f} y {min(ys):8.2f}..{max(ys):8.2f} z {min(zs):6.2f}..{max(zs):6.2f} nonman {nm} zero {zero} mats {mats} props {props} hide_render {o.hide_render}")
    o.evaluated_get(dg).to_mesh_clear()
for m in bpy.data.materials:
    if m.users == 0: continue
    bc = None
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bc = tuple(round(v, 3) for v in n.inputs["Base Color"].default_value); r = n.inputs["Roughness"].default_value
    print("MAT", m.name, "users", m.users, "bc", bc, "cull", m.use_backface_culling, "blend", getattr(m, "surface_render_method", None))
