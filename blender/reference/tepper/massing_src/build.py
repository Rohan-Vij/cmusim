# Run inside Blender: builds TEPPER_MASSING from geom.py
import bpy, bmesh, json, math, sys, importlib
from mathutils import Vector

SCR = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/tepper/massing_src"
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
if SCR not in sys.path:
    sys.path.insert(0, SCR)
import geom
importlib.reload(geom)

ref = json.load(open(ROOT + "/blender/reference/tepper/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


# ---- collection ---------------------------------------------------------------
parent = bpy.data.collections["TEPPER"]
coll = bpy.data.collections.get("TEPPER_MASSING")
if coll is None:
    coll = bpy.data.collections.new("TEPPER_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

# ---- materials ----------------------------------------------------------------
MATS = {
    "MAT_Brick": (0.80, 0.66, 0.45, 1),
    "MAT_Glass": (0.30, 0.45, 0.50, 1),
    "MAT_MetalPanel": (0.62, 0.64, 0.66, 1),
    "MAT_RoofMembrane": (0.82, 0.82, 0.80, 1),
    "MAT_GreenRoof": (0.30, 0.42, 0.20, 1),
    "MAT_Concrete": (0.60, 0.59, 0.56, 1),
}
for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.15 if n == "MAT_Glass" else 0.8
        if n in ("MAT_Glass", "MAT_MetalPanel"):
            bsdf.inputs["Metallic"].default_value = 0.3 if n == "MAT_Glass" else 0.6


def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def make_obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def prism_bm(ring, z0, z1):
    ring = list(ring)
    if signed_area(ring) < 0:
        ring = ring[::-1]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    fb = bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    n = len(ring)
    sides = [bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i])) for i in range(n)]
    return bm, ft, fb, sides


ROOFMAT = {"MAT_Glass": "MAT_Glass"}
built = []
for vol in geom.V:
    name, ring, top = vol["name"], vol["poly"], vol["top"]
    base = vol["base"]
    z0 = (ground_min(ring) - 1.0) if base == "ground" else float(base)
    wall = vol["mat"]
    roof = vol.get("roofmat", "MAT_RoofMembrane")
    if vol.get("kind") == "vault":
        vd = vol["vault"]
        fr, vc, zc, k = vd["fr"], vd["vc"], vd["zc"], vd["k"]
        # bounding range in frame coords
        cs = math.cos(math.radians(geom.TH[fr])), math.sin(math.radians(geom.TH[fr]))
        us = [x * cs[0] + y * cs[1] for x, y in ring]
        vs = [-x * cs[1] + y * cs[0] for x, y in ring]
        u0, u1 = min(us) - 0.01, max(us) + 0.01
        v0, v1 = min(vs), max(vs)
        nseg = 12
        prof = [v0 + (v1 - v0) * i / nseg for i in range(nseg + 1)]
        bm = bmesh.new()
        # build closed extrusion: section in (v,z) along u
        sec = [(v, z0) for v in (v0, v1)][::1]
        # polygon section: bottom v0 -> v1, then top v1 -> v0
        secpts = [(v0, z0), (v1, z0)] + [(v, zc - k * (v - vc) ** 2) for v in prof[::-1]]
        def w(u, v, z):
            x, y = geom.W(fr, u, v)
            return (x, y, z)
        ra = [bm.verts.new(w(u0, v, z)) for v, z in secpts]
        rb = [bm.verts.new(w(u1, v, z)) for v, z in secpts]
        n = len(secpts)
        bm.faces.new(ra)
        bm.faces.new(rb[::-1])
        for i in range(n):
            bm.faces.new((ra[i], ra[(i + 1) % n], rb[(i + 1) % n], rb[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = make_obj(name, bm, [wall])
        cut_bm, *_ = prism_bm(ring, z0 - 1, 60)
        cut = make_obj(name + "_cutter", cut_bm, [wall])
        mod = ob.modifiers.new("isect", "BOOLEAN")
        mod.operation = "INTERSECT"
        mod.solver = "EXACT"
        mod.object = cut
        bpy.context.view_layer.objects.active = ob
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut, do_unlink=True)
        built.append(name)
        continue
    bm, ft, fb, sides = prism_bm(ring, z0, top)
    if vol.get("kind") == "ramp":
        rp = vol["ramp"]
        c_, s_ = math.cos(math.radians(geom.TH[rp["fr"]])), math.sin(math.radians(geom.TH[rp["fr"]]))
        for v_ in ft.verts:
            uu = v_.co.x * c_ + v_.co.y * s_
            t_ = (uu - rp["u0"]) / (rp["u1"] - rp["u0"])
            v_.co.z = rp["z0"] + max(0.0, min(1.0, t_)) * (rp["z1"] - rp["z0"])
    mats = [wall]
    if roof not in mats:
        mats.append(roof)
    ft.material_index = mats.index(roof)
    ob = make_obj(name, bm, mats)
    built.append(name)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
result = {"built": built, "tris": tris}
_old = bpy.data.materials.get("MAT_Limestone")
if _old is not None and _old.users == 0:
    bpy.data.materials.remove(_old)
