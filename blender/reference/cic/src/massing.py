"""Build CIC > CIC_MASSING from geom.py + roof_boxes.json. Re-runnable (clears the collection).

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/cic.blend \
        --python blender/reference/cic/src/massing.py
"""
import importlib
import json
import sys

import bmesh
import bpy

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SRC = ROOT + "/blender/reference/cic/src"
if SRC not in sys.path:
    sys.path.insert(0, SRC)
import geom  # noqa: E402

importlib.reload(geom)

ref = json.load(open(ROOT + "/blender/reference/cic/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / CELL), int((max(ys) + buf - Y0) / CELL) + 2):
        for i in range(int((min(xs) - buf - X0) / CELL), int((max(xs) + buf - X0) / CELL) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * CELL, Y0 + j * CELL
            if any(pip(x + dx, y + dy, ring) for dx, dy in ((0, 0), (buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


# ---- collection -----------------------------------------------------------------------------------
parent = bpy.data.collections["CIC"]
coll = bpy.data.collections.get("CIC_MASSING")
if coll is None:
    coll = bpy.data.collections.new("CIC_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

# ---- materials ------------------------------------------------------------------------------------
MATS = {
    "MAT_TerraCotta": ((0.80, 0.71, 0.56, 1), 0.7, 0.0),   # beige terra-cotta rainscreen panels
    "MAT_Glass": ((0.22, 0.30, 0.34, 1), 0.1, 0.3),
    "MAT_MetalPanel": ((0.84, 0.84, 0.82, 1), 0.4, 0.5),   # white roof eave / fascia, penthouse
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),
    "MAT_Louver": ((0.66, 0.60, 0.52, 1), 0.6, 0.2),       # rooftop screen louvres (tan in imagery)
}
for n, (col, rough, metal) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal


def make_obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def prism(name, ring, z0, z1, wall, roof="MAT_RoofMembrane", bottom=True):
    ring = geom.ccw(list(ring))
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    if bottom:
        bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    mats = [wall] + ([roof] if roof != wall else [])
    ft.material_index = mats.index(roof)
    return make_obj(name, bm, mats)


def ring_prism(name, outer, inner, z0, z1, mat):
    outer, inner = geom.ccw(list(outer)), geom.ccw(list(inner))
    assert len(outer) == len(inner)
    bm = bmesh.new()
    ob_ = [bm.verts.new((x, y, z0)) for x, y in outer]
    ot = [bm.verts.new((x, y, z1)) for x, y in outer]
    ib = [bm.verts.new((x, y, z0)) for x, y in inner]
    it = [bm.verts.new((x, y, z1)) for x, y in inner]
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob_[i], ob_[j], ot[j], ot[i]))      # outer wall
        bm.faces.new((ib[j], ib[i], it[i], it[j]))        # inner wall
        bm.faces.new((ot[i], ot[j], it[j], it[i]))        # top
        bm.faces.new((ob_[j], ob_[i], ib[i], ib[j]))      # bottom
    return make_obj(name, bm, [mat])


base = geom.base_poly()
zg = ground_min(base) - 1.0
built = []
built.append(prism("M_Base", base, zg, geom.Z_BASE, "MAT_TerraCotta").name)
upper = geom.upper_poly()
# fix pass: the top floor's bottom sits on M_Base's cap (hidden, dropped); the eave is pushed 0.03 m out and the
# parapet ring trimmed 0.02 m in so M_Eave / M_Parapet / M_TopFloor no longer share coplanar outer faces.
built.append(prism("M_TopFloor", upper, geom.Z_BASE, geom.Z_ROOF, "MAT_Glass", bottom=False).name)
built.append(prism("M_Eave", geom.offset(geom.ccw(geom.eave_poly()), -0.03), geom.Z_EAVE_BOT, geom.Z_EAVE,
                   "MAT_MetalPanel", "MAT_MetalPanel").name)
built.append(ring_prism("M_Parapet", geom.offset(geom.ccw(upper), 0.02), geom.offset(geom.ccw(upper), geom.PARAPET_W),
                        geom.Z_ROOF - 0.01, geom.Z_PARAPET, "MAT_MetalPanel").name)
for i, p in enumerate(geom.nw_parapet_polys()):
    built.append(prism(f"M_ParapetNW_{'NW'[i]}", p, geom.Z_EAVE_BOT, geom.Z_PARAPET_NW,
                       "MAT_MetalPanel", "MAT_MetalPanel").name)

boxes = json.load(open(SRC + "/roof_boxes.json"))
for i, b in enumerate(boxes):
    if b["layer"] != 2:      # fix pass: rooftop mechanical (screen fence + AHUs) is built by facades.py (CIC_ROOF)
        continue
    mat = "MAT_MetalPanel" if b["layer"] == 2 else "MAT_Louver"
    nm = ("M_Penthouse_%02d" if b["layer"] == 2 else "M_RoofMech_%02d") % (i + 1)
    built.append(prism(nm, b["poly"], geom.Z_ROOF - 0.05, b["top"], mat, "MAT_MetalPanel" if b["layer"] == 2 else "MAT_Louver").name)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"CIC_MASSING: {len(built)} objects, {tris} tris, base bottom z {zg:.2f}")
bpy.ops.wm.save_mainfile()
