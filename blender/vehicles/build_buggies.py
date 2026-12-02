"""Build the CMU buggy variants in headless Blender and export one glb each.

    blender -b --factory-startup --python blender/vehicles/build_buggies.py -- \
        [--only comet,viper] [--out public/models/vehicles] [--blend blender/vehicles/buggies.blend]

Reads src/vehicles/variants.json (the same numbers the runtime physics uses). Everything is procedural:
a lofted torpedo shell (super-ellipse sections), a livery painted per face as vertex colours, a clear
windscreen over a dark cockpit liner, a helmet (the prone driver's head, the only part of the driver you can
see through the screen), a pushbar at the tail and three small wheels.

glb node contract (src/vehicles/model.ts):
  BUGGY_<ID>       root empty at the road surface under the middle of the shell, nose toward -Z in three.js
    BODY           shell + cockpit liner + pushbar, material BuggyPaint (vertex colours)
    WINDSHIELD     material BuggyGlass
    DRIVER         helmet, material BuggyPaint; shown only while someone drives
    WHEEL_F | WHEEL_FL, WHEEL_FR   front wheel(s), origin on the axle (they steer)
    WHEEL_R | WHEEL_RL, WHEEL_RR   rear wheel(s), origin on the axle
Prints one `CMUSIM_RESULT {...}` line per variant with triangle counts.
"""
import json
import math
import os
import sys

import bmesh
import bpy
import mathutils

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


VARIANTS = json.load(open(os.path.join(ROOT, "src", "vehicles", "variants.json")))["variants"]
ONLY = set(filter(None, (arg("--only") or "").split(",")))
OUT = os.path.join(ROOT, arg("--out", "public/models/vehicles"))
BLEND = arg("--blend")

RINGS = 46          # sections along the shell
SEGS = 28           # vertices around a section
SE_TOP = 2.6        # super-ellipse exponent of the upper half (rounder)
SE_BOT = 4.0        # lower half (flatter belly)
CARBON = "#1a1b1e"
LINER = "#0c0d0f"
TIRE = "#1c1c1c"
HUB = "#b9bcc2"


# ------------------------------------------------------------------------------------------------ shape
def frac_profile(s, at, nose, tail):
    """0..1 envelope along the length: super-elliptic nose up to `at`, cosine taper to `tail` at s = 1."""
    if s <= at:
        u = max(0.0, s / at)
        return max(0.0, 1.0 - (1.0 - u) ** nose) ** (1.0 / nose)
    u = (s - at) / (1.0 - at)
    g = 0.5 + 0.5 * math.cos(math.pi * u)
    return tail + (1.0 - tail) * g ** 0.7


def section(v, s):
    """(half width, centre z, half height up, half height down) of the shell at s (mirrors src/vehicles/specs.ts)."""
    L, W, H, c = v["length"], v["width"], v["height"], v["clearance"]
    fw = frac_profile(s, v["widthMaxAt"], v["nose"], v["tailWidth"])
    fh = frac_profile(s, v["heightMaxAt"], v["nose"], v["tailHeight"])
    mid = (c + H) * 0.5
    zn = c + 0.36 * (H - c)
    zt = c + 0.5 * (H - c)
    zc = zn + (mid - zn) * min(1.0, s / v["heightMaxAt"]) if s < v["heightMaxAt"] else mid + (zt - mid) * (s - v["heightMaxAt"]) / (1 - v["heightMaxAt"])
    up = (H - zc) * fh
    down = (zc - c) * fh ** 0.45
    return W * 0.5 * fw, zc, up, down


def ring_point(v, s, theta, inset=0.0):
    hw, zc, up, down = section(v, s)
    hw, up, down = max(hw - inset, 0.002), max(up - inset, 0.002), max(down - inset, 0.002)
    cth, sth = math.cos(theta), math.sin(theta)
    e = 2.0 / (SE_TOP if sth >= 0 else SE_BOT)
    x = hw * math.copysign(abs(cth) ** (2.0 / SE_TOP if sth >= 0 else 2.0 / SE_BOT), cth)
    z = zc + (up if sth >= 0 else down) * math.copysign(abs(sth) ** e, sth)
    y = v["length"] * (0.5 - s)
    return mathutils.Vector((x, y, z))


def s_samples(n):
    # cosine spacing: dense at the nose and tail where the curvature is
    return [0.5 - 0.5 * math.cos(math.pi * i / n) for i in range(n + 1)]


# ------------------------------------------------------------------------------------------------ colour
def hex_lin(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb) + (1.0,)


def livery_colour(v, s, x, z, hw, zc, up):
    """Colour of a shell face whose centre is at length fraction s, lateral x, height z."""
    L = v["livery"]
    base, stripe, accent = L["base"], L["stripe"], L["accent"]
    p = L["pattern"]
    top = z > zc + up * 0.15
    rel = x / max(hw, 1e-3)   # -1..1 across
    if z < v["clearance"] + 0.025:
        return CARBON                                             # belly
    if s < 0.045:
        return accent                                             # nose cap
    if s > 0.975:
        return CARBON                                             # tail edge
    # race roundel on both flanks (blank number disc)
    side_z = zc + up * 0.1
    ds = (s - 0.62) * v["length"]
    if abs(rel) > 0.8 and (ds * ds + (z - side_z) ** 2) < 0.115 ** 2:
        return "#f8fafc" if p != "pinstripes" else accent
    if p == "center-stripe":
        if top and abs(x) < 0.055:
            return stripe
        if top and 0.07 < abs(x) < 0.085:
            return accent
    elif p == "side-flash":
        band = zc + up * (0.05 + 0.5 * max(0.0, s - 0.3))
        if abs(rel) > 0.45 and band - 0.03 < z < band + 0.045 and s > 0.12:
            return stripe
        if top and abs(x) < 0.03 and s > 0.3:
            return accent
    elif p == "chevrons":
        for k in (0.34, 0.44, 0.54):
            if top and abs((s - k) - 0.22 * abs(rel) * 0.5) < 0.018:
                return stripe
        if abs(rel) > 0.5 and abs(z - zc) < 0.02:
            return accent
    elif p == "two-tone":
        if z < zc - 0.01:
            return stripe
        if abs(z - (zc - 0.01)) < 0.035 and z >= zc - 0.01:
            return accent
    elif p == "pinstripes":
        for off in (0.05, 0.09):
            if top and abs(abs(x) - off) < 0.008:
                return stripe
        if top and abs(x) < 0.025:
            return accent
        if abs(rel) > 0.55 and abs(z - zc) < 0.012:
            return stripe
    return base


# ------------------------------------------------------------------------------------------------ build
def new_obj(name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if me.color_attributes.get("Color"):
        me.color_attributes.active_color_name = "Color"
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def paint(bm, face_colours):
    layer = bm.loops.layers.color.get("Color") or bm.loops.layers.color.new("Color")
    for f, col in face_colours:
        c = hex_lin(col)
        for loop in f.loops:
            loop[layer] = c


def material(name, rough, metal=0.0, alpha=1.0, base=(0.8, 0.8, 0.8, 1.0)):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Base Color"].default_value = base
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except AttributeError:
            m.blend_method = "BLEND"
    else:
        attr = nt.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Color"
        nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def build_shell(v, paint_mat, glass_mat):
    ss = s_samples(RINGS)
    ws0, ws1 = v["windshield"]
    bm = bmesh.new()
    rings = []
    for s in ss[1:]:
        rings.append([bm.verts.new(ring_point(v, s, 2 * math.pi * j / SEGS)) for j in range(SEGS)])
    nose = bm.verts.new(ring_point(v, 0.0, 0.0))
    tail_c = bm.verts.new(mathutils.Vector((0.0, v["length"] * -0.5, section(v, 1.0)[1])))
    faces = []   # (face, s centre, is windscreen)
    for j in range(SEGS):
        f = bm.faces.new((nose, rings[0][(j + 1) % SEGS], rings[0][j]))
        faces.append((f, ss[1] * 0.5, False))
    for i in range(len(rings) - 1):
        sc = 0.5 * (ss[i + 1] + ss[i + 2])
        hw, zc, up, down = section(v, sc)
        for j in range(SEGS):
            a, b = rings[i][j], rings[i][(j + 1) % SEGS]
            c, d = rings[i + 1][(j + 1) % SEGS], rings[i + 1][j]
            f = bm.faces.new((a, d, c, b))
            cen = f.calc_center_median()
            glass = ws0 <= sc <= ws1 and cen.z > zc + up * 0.3 and abs(cen.x) < hw * 0.78
            faces.append((f, sc, glass))
    tail = []
    for j in range(SEGS):
        f = bm.faces.new((tail_c, rings[-1][j], rings[-1][(j + 1) % SEGS]))
        f.smooth = False
        tail.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])   # closed hull: outward normals
    for f, _, _ in faces:
        f.smooth = True
    cols = []
    for f, sc, glass in faces:
        cen = f.calc_center_median()
        hw, zc, up, down = section(v, sc)
        cols.append((f, livery_colour(v, sc, cen.x, cen.z, hw, zc, up)))
    for f in tail:
        cols.append((f, CARBON))
    paint(bm, cols)
    # split the windscreen faces into their own object
    glass_faces = [f for f, _, g in faces if g]
    gbm = bmesh.new()
    vmap = {}
    for f in glass_faces:
        nv = []
        for vert in f.verts:
            if vert not in vmap:
                vmap[vert] = gbm.verts.new(vert.co + vert.normal * 0.002)
            nv.append(vmap[vert])
        gf = gbm.faces.new(nv)
        gf.smooth = True
    bmesh.ops.delete(bm, geom=glass_faces, context="FACES_ONLY")
    shell = new_obj("BODY", bm, paint_mat)
    windscreen = new_obj("WINDSHIELD", gbm, glass_mat)
    return shell, windscreen


def build_liner(v):
    """Dark cockpit tub under the windscreen, normals inward, so the opening reads as a cockpit, not a hole."""
    ws0, ws1 = v["windshield"]
    ss = [ws0 - 0.02 + (ws1 - ws0 + 0.1) * i / 8 for i in range(9)]
    bm = bmesh.new()
    rings = [[bm.verts.new(ring_point(v, s, 2 * math.pi * j / SEGS, inset=0.012)) for j in range(SEGS)] for s in ss]
    cols = []
    for i in range(len(rings) - 1):
        for j in range(SEGS):
            a, b = rings[i][j], rings[i][(j + 1) % SEGS]
            c, d = rings[i + 1][(j + 1) % SEGS], rings[i + 1][j]
            f = bm.faces.new((a, b, c, d))     # reversed winding: faces point inward
            cols.append((f, LINER))
    # bulkheads closing both ends
    for ring, rev in ((rings[0], False), (rings[-1], True)):
        f = bm.faces.new(list(reversed(ring)) if rev else ring)
        cols.append((f, LINER))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])   # closed tub: outward ...
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])         # ... then flipped to face the cockpit
    paint(bm, cols)
    return bm


def build_pushbar(v):
    """Short carbon post with a cross handle rising from the tail (what the pushers grab)."""
    s = 0.9
    hw, zc, up, down = section(v, s)
    y = v["length"] * (0.5 - s)
    z0 = zc + up - 0.01
    bm = bmesh.new()
    post = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.014, radius2=0.014, depth=0.24)
    bmesh.ops.translate(bm, verts=post["verts"], vec=(0, y - 0.04, z0 + 0.12))
    bmesh.ops.rotate(bm, verts=post["verts"], cent=(0, y - 0.04, z0), matrix=mathutils.Matrix.Rotation(math.radians(18), 3, "X"))
    bar = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.013, radius2=0.013, depth=0.2)
    bmesh.ops.rotate(bm, verts=bar["verts"], cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(math.radians(90), 3, "Y"))
    top = mathutils.Matrix.Rotation(math.radians(18), 3, "X") @ mathutils.Vector((0, 0, 0.235))
    bmesh.ops.translate(bm, verts=bar["verts"], vec=(0, y - 0.04 + top.y, z0 + top.z))
    paint(bm, [(f, CARBON) for f in bm.faces])
    return bm


def build_helmet(v, mat):
    ws0, ws1 = v["windshield"]
    s = ws0 + 0.62 * (ws1 - ws0)
    hw, zc, up, down = section(v, s)
    centre = mathutils.Vector((0, v["length"] * (0.5 - s), zc + up - 0.14))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, radius=0.115)
    bmesh.ops.scale(bm, vec=(0.95, 1.12, 0.92), verts=bm.verts)
    cols = []
    for f in bm.faces:
        c = f.calc_center_median()
        visor = c.y > 0.045 and -0.02 < c.z < 0.06          # face-forward visor band
        cols.append((f, "#0b0f14" if visor else v["livery"]["helmet"]))
        f.smooth = True
    paint(bm, cols)
    bmesh.ops.translate(bm, verts=bm.verts, vec=centre)
    return new_obj("DRIVER", bm, mat)


def build_wheel(v, name, x, y, mat):
    r, w = v["wheelRadius"], v["wheelWidth"]
    bm = bmesh.new()
    tire = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=w)
    hub = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r * 0.42, radius2=r * 0.42, depth=w + 0.008)
    cols = []
    hub_faces = set()
    for f in bm.faces:
        if all(vt in hub["verts"] for vt in f.verts):
            hub_faces.add(f)
    for f in bm.faces:
        if f in hub_faces:
            cols.append((f, HUB))
        elif len(f.verts) > 4:
            cols.append((f, "#2b2c2f"))     # side wall
        else:
            cols.append((f, TIRE))
            f.smooth = True
    paint(bm, cols)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(math.radians(90), 3, "Y"))
    ob = new_obj(name, bm, mat)
    ob.location = (x, y, r)
    return ob


def wheel_layout(v):
    yf = v["length"] * 0.5 - v["frontAxle"]
    yr = yf - v["wheelbase"]
    t = v["track"] * 0.5
    if v["layout"] == "reverse":
        return [("WHEEL_FL", -t, yf), ("WHEEL_FR", t, yf), ("WHEEL_R", 0.0, yr)]
    return [("WHEEL_F", 0.0, yf), ("WHEEL_RL", -t, yr), ("WHEEL_RR", t, yr)]


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def build_variant(v):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    paint_mat = material("BuggyPaint", 0.28, 0.0)
    glass_mat = material("BuggyGlass", 0.05, 0.0, alpha=0.45, base=(0.06, 0.09, 0.12, 1.0))
    rubber_mat = material("BuggyRubber", 0.75, 0.0)
    root = bpy.data.objects.new(f"BUGGY_{v['id'].upper()}", None)
    bpy.context.scene.collection.objects.link(root)
    shell, glass = build_shell(v, paint_mat, glass_mat)
    # join liner and pushbar into the shell mesh
    extra = bmesh.new()
    extra.from_mesh(shell.data)
    for part in (build_liner(v), build_pushbar(v)):
        tmp = bpy.data.meshes.new("tmp")
        part.to_mesh(tmp)
        part.free()
        extra.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    extra.to_mesh(shell.data)
    extra.free()
    helmet = build_helmet(v, paint_mat)
    wheels = [build_wheel(v, n, x, y, rubber_mat) for n, x, y in wheel_layout(v)]
    for ob in [shell, glass, helmet, *wheels]:
        ob.parent = root
    # wheels must sit inside the shell outline at their station
    warnings = []
    for n, x, y in wheel_layout(v):
        s = 0.5 - y / v["length"]
        hw = section(v, s)[0]
        if abs(x) + v["wheelWidth"] * 0.5 > hw * 0.95:
            warnings.append(f"{n} pokes out of the shell (|x| {abs(x):.3f} + tyre vs half width {hw:.3f})")
    counts = {ob.name: tris(ob) for ob in [shell, glass, helmet, *wheels]}
    total = sum(counts.values())
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"buggy_{v['id']}.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [root, shell, glass, helmet, *wheels]:
        ob.select_set(True)
    kw = dict(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
              export_extras=True, export_texcoords=False, export_normals=True, export_materials="EXPORT")
    try:
        bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE")
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    if BLEND:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, BLEND.replace(".blend", f"_{v['id']}.blend")))
    print("CMUSIM_RESULT " + json.dumps({"variant": v["id"], "glb": os.path.relpath(path, ROOT).replace("\\", "/"),
                                          "bytes": os.path.getsize(path), "tris": total, "parts": counts,
                                          "warnings": warnings}))


for v in VARIANTS:
    if ONLY and v["id"] not in ONLY:
        continue
    build_variant(v)
