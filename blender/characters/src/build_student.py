"""CMU student avatar: a stylized low-poly college student in a cardinal CMU hoodie, jeans and sneakers.

Headless and re-runnable; builds everything from code (no .blend input):

    blender -b --factory-startup --python blender/characters/src/build_student.py -- \
        --glb public/models/characters/student.raw.glb [--blend blender/characters/student.blend] \
        [--render blender/characters/renders] [--stats blender/characters/student.stats.json]

then pack it for the runtime (meshopt, like the heroes):

    node blender/characters/src/pack_character.mjs public/models/characters/student.raw.glb public/models/characters/student.glb

Conventions (read by src/avatar/):
- Blender Z-up metres, the character faces -Y (glTF / three.js +Z), feet at the origin, 1.78 m tall.
- ONE skinned mesh `Student` with ONE material `Avatar` whose base colour is the vertex colour (COLOR_0),
  so an avatar costs one draw (+ one shadow draw). Skin and hair use the exact colours SKIN / HAIR below;
  the runtime finds those vertices by colour and swaps in per-player variants.
- Armature `Rig`, 19 bones, names without dots (three.js strips dots from track names).
- Actions (glTF animations): idle, walk (authored at 1.5 m/s), run (4.5 m/s), jump (one shot), fall,
  swing and drive (placeholder poses for Phase D2), spray (spray-painting a low surface in front: a 1.6 s
  loop, see pose_spray). Every action keys every bone, so blending never inherits a stray bone from another
  clip. In place: no root motion.
- --render writes turnaround.png (front / side / back) and poses.png (idle, walk, run, jump) with EEVEE.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


ROOT = Path(__file__).resolve().parents[3]
OUT_GLB = opt("--glb", str(ROOT / "public" / "models" / "characters" / "student.raw.glb"))
OUT_BLEND = opt("--blend")
RENDER_DIR = opt("--render")
STATS = opt("--stats")


# ---------------------------------------------------------------------------------------------- colours
def lin(hex_str):
    """sRGB hex -> linear RGB (vertex colours and glTF factors are linear)."""
    h = hex_str.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


HOODIE = lin("#C41230")   # CMU cardinal
RIB = lin("#A30E27")      # ribbed hem and cuffs, a shade darker
POCKET = lin("#B5102C")
HOODIE_IN = lin("#8E0B22")  # hood lining
WORD = lin("#F4EFE6")     # chest wordmark
STRING = lin("#EDE9E2")
DENIM = lin("#3D5E8C")
DENIM_D = lin("#33507A")  # seams / hem
SHOE = lin("#ECEAE5")
SOLE = lin("#2F3034")
ACCENT = lin("#C41230")   # heel tab
SKIN = lin("#C8946E")     # default skin: the runtime tints vertices of exactly this colour
HAIR = lin("#3A271B")     # default hair: likewise
EYE = lin("#1B1513")
LIPS = lin("#9A574A")

BONES = [
    # name, head, tail, parent
    ("hips", (0, 0.005, 0.95), (0, 0.005, 1.06), None),
    ("spine", (0, 0.005, 1.06), (0, 0.008, 1.22), "hips"),
    ("chest", (0, 0.008, 1.22), (0, 0.010, 1.43), "spine"),
    ("neck", (0, 0.012, 1.45), (0, 0.012, 1.555), "chest"),
    ("head", (0, 0.012, 1.555), (0, 0.010, 1.78), "neck"),
]
for s, sx in (("L", 1), ("R", -1)):
    BONES += [
        (f"upper_arm_{s}", (sx * 0.185, 0.010, 1.405), (sx * 0.233, 0.016, 1.130), "chest"),
        (f"forearm_{s}", (sx * 0.233, 0.016, 1.130), (sx * 0.255, 0.002, 0.885), f"upper_arm_{s}"),
        (f"hand_{s}", (sx * 0.255, 0.002, 0.885), (sx * 0.262, -0.004, 0.740), f"forearm_{s}"),
        (f"thigh_{s}", (sx * 0.090, 0.004, 0.930), (sx * 0.096, -0.008, 0.505), "hips"),
        (f"shin_{s}", (sx * 0.096, -0.008, 0.505), (sx * 0.100, 0.012, 0.085), f"thigh_{s}"),
        (f"foot_{s}", (sx * 0.100, 0.012, 0.085), (sx * 0.100, -0.100, 0.030), f"shin_{s}"),
        (f"toe_{s}", (sx * 0.100, -0.100, 0.030), (sx * 0.100, -0.165, 0.030), f"foot_{s}"),
    ]
BONE_NAMES = [b[0] for b in BONES]


def interp(table, z):
    """Linear interpolation of rows (z, *values) by z (clamped)."""
    if z <= table[0][0]:
        return table[0][1:]
    for a, b in zip(table, table[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(x + (y - x) * t for x, y in zip(a[1:], b[1:]))
    return table[-1][1:]


def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------------------------- mesh builder
class Builder:
    """One bmesh with a point-domain colour layer and deform weights; parts are lofts of rings."""

    def __init__(self):
        self.bm = bmesh.new()
        self.col = self.bm.verts.layers.float_color.new("Col")
        self.dl = self.bm.verts.layers.deform.verify()
        self.gi = {n: i for i, n in enumerate(BONE_NAMES)}
        self.flat_faces = []

    def vert(self, co, color, weights):
        v = self.bm.verts.new(Vector(co))
        v[self.col] = (*color, 1.0)
        w = weights(Vector(co)) if callable(weights) else weights
        total = sum(w.values())
        for b, x in w.items():
            if x > 0:
                v[self.dl][self.gi[b]] = x / total
        return v

    def face(self, verts, smooth_shade=True):
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.smooth = smooth_shade
        return f

    def loft(self, rings, sides, cap0=True, cap1=True, smooth_shade=True, start_angle=-math.pi / 2):
        """rings: (centre, ax, ay, colour, weights[, radial(a) -> scale]); vertex = c + cos(a) ax + sin(a) ay.
        start_angle -pi/2 puts a vertex on -ay (the front for torso-style rings)."""
        loops = []
        for ring in rings:
            c, ax, ay, color, w = ring[:5]
            radial = ring[5] if len(ring) > 5 else None
            c, ax, ay = Vector(c), Vector(ax), Vector(ay)
            loop = []
            for k in range(sides):
                a = start_angle + 2 * math.pi * k / sides
                r = radial(a) if radial else 1.0
                loop.append(self.vert(c + (ax * math.cos(a) + ay * math.sin(a)) * r, color, w))
            loops.append(loop)
        for la, lb in zip(loops, loops[1:]):
            for k in range(sides):
                k2 = (k + 1) % sides
                self.face([la[k], la[k2], lb[k2], lb[k]], smooth_shade)
        for loop, ring, on, rev in ((loops[0], rings[0], cap0, True), (loops[-1], rings[-1], cap1, False)):
            if not on:
                continue
            cen = sum((v.co for v in loop), Vector()) / len(loop)
            cv = self.vert(cen, ring[3], ring[4])
            for k in range(sides):
                k2 = (k + 1) % sides
                f = self.face([loop[k2], loop[k], cv] if rev else [loop[k], loop[k2], cv], smooth_shade)
                if f:
                    self.flat_faces.append(f)
        return loops

    def tube(self, path, radii, sides, color, weights, ref=(0, 1, 0), cap0=True, cap1=True, squash=1.0):
        """Loft along a polyline; ring planes perpendicular to the local direction. radii: per point (r or (rx, ry))."""
        pts = [Vector(p) for p in path]
        rings = []
        ref = Vector(ref)
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            ay = (ref - d * ref.dot(d)).normalized()
            ax = ay.cross(d).normalized()
            r = radii[i]
            rx, ry = (r, r * squash) if not isinstance(r, tuple) else r
            col = color[i] if isinstance(color, list) else color
            w = weights[i] if isinstance(weights, list) else weights
            rings.append((p, ax * rx, ay * ry, col, w))
        return self.loft(rings, sides, cap0, cap1)

    def ellipsoid(self, centre, radii, color, weights, rings=6, sides=8, rot=None):
        c = Vector(centre)
        m = rot or Matrix.Identity(3)
        top = self.vert(c + m @ Vector((0, 0, radii[2])), color, weights)
        bot = self.vert(c + m @ Vector((0, 0, -radii[2])), color, weights)
        loops = []
        for i in range(1, rings):
            phi = math.pi * i / rings
            loop = []
            for k in range(sides):
                a = 2 * math.pi * k / sides
                p = Vector((math.sin(phi) * math.cos(a) * radii[0], math.sin(phi) * math.sin(a) * radii[1], math.cos(phi) * radii[2]))
                loop.append(self.vert(c + m @ p, color, weights))
            loops.append(loop)
        for k in range(sides):
            k2 = (k + 1) % sides
            self.face([top, loops[0][k], loops[0][k2]])
            self.face([bot, loops[-1][k2], loops[-1][k]])
        for la, lb in zip(loops, loops[1:]):
            for k in range(sides):
                k2 = (k + 1) % sides
                self.face([la[k], lb[k], lb[k2], la[k2]])

    def box(self, centre, half, color, weights, rot=None, smooth_shade=False):
        c = Vector(centre)
        m = rot or Matrix.Identity(3)
        vs = []
        for z in (-1, 1):
            for y in (-1, 1):
                for x in (-1, 1):
                    vs.append(self.vert(c + m @ Vector((x * half[0], y * half[1], z * half[2])), color, weights))
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.face([vs[i] for i in q], smooth_shade)

    def finish(self, name):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for f in self.flat_faces:
            if f.is_valid:
                for e in f.edges:
                    if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.7:
                        e.smooth = False
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return me


# ---------------------------------------------------------------------------------------------- body parts
B = Builder()
W = lambda **kw: kw  # noqa: E731  weights dict shorthand

# torso (hoodie): rows z, rx, ry, yc (y centre; the character faces -y)
TORSO = [
    (0.848, 0.181, 0.121, 0.006), (0.915, 0.180, 0.120, 0.006), (0.919, 0.178, 0.119, 0.006),
    (1.000, 0.170, 0.113, 0.006), (1.100, 0.161, 0.108, 0.008), (1.200, 0.165, 0.112, 0.007),
    (1.290, 0.171, 0.116, 0.005), (1.355, 0.168, 0.112, 0.007), (1.400, 0.152, 0.101, 0.010),
    (1.440, 0.118, 0.086, 0.012), (1.478, 0.074, 0.066, 0.014),
]
TORSO_COL = [RIB, RIB, HOODIE] + [HOODIE] * 8
TORSO_W = [W(hips=1), W(hips=1), W(hips=1), W(hips=0.7, spine=0.3), W(spine=1), W(spine=0.5, chest=0.5),
           W(chest=1), W(chest=1), W(chest=1), W(chest=0.85, neck=0.15), W(chest=0.6, neck=0.4)]
B.loft([((0, yc, z), (rx, 0, 0), (0, ry, 0), col, w) for (z, rx, ry, yc), col, w in zip(TORSO, TORSO_COL, TORSO_W)], 18)


def torso_front(x, z, off=0.0):
    rx, ry, yc = interp(TORSO, z)
    u = min(abs(x) / rx, 0.999)
    return yc - ry * math.sqrt(1 - u * u) - off


# kangaroo pocket: a shallow slab on the belly, trapezoid with slanted side openings
def pocket():
    nu, nv = 6, 3
    z0, z1 = 0.945, 1.090
    rows_f, rows_b = [], []
    for j in range(nv + 1):
        z = z0 + (z1 - z0) * j / nv
        hw = 0.120 + (0.088 - 0.120) * j / nv
        rf, rb = [], []
        for i in range(nu + 1):
            x = -hw + 2 * hw * i / nu
            w = W(hips=0.6, spine=0.4)
            rf.append(B.vert((x, torso_front(x, z, 0.008), z), POCKET, w))
            rb.append(B.vert((x, torso_front(x, z, -0.006), z), POCKET, w))
        rows_f.append(rf)
        rows_b.append(rb)
    for j in range(nv):
        for i in range(nu):
            B.face([rows_f[j][i], rows_f[j][i + 1], rows_f[j + 1][i + 1], rows_f[j + 1][i]])
    # rims: bottom, top, sides (flat)
    for rows in ((rows_f[0], rows_b[0]), (rows_f[-1], rows_b[-1])):
        f_, b_ = rows
        for i in range(nu):
            B.flat_faces.append(B.face([f_[i], b_[i], b_[i + 1], f_[i + 1]], False))
    for i in (0, nu):
        for j in range(nv):
            B.flat_faces.append(B.face([rows_f[j][i], rows_f[j + 1][i], rows_b[j + 1][i], rows_b[j][i]], False))


pocket()

# hood, lying down around the back of the neck: a tube along an arc
hood_path, hood_r, hood_col = [], [], []
for i in range(9):
    b = math.radians(10 + 160 * i / 8)
    s = math.sin(b)
    hood_path.append((0.108 * math.cos(b), 0.020 + 0.090 * s, 1.462 + 0.018 * s))
    hood_r.append((0.024 + 0.030 * s, 0.030 + 0.016 * s))
B.tube(hood_path, hood_r, 8, HOODIE, W(chest=0.75, neck=0.25), ref=(0, 0, 1))
# hood opening (darker lining strip on top of the roll)
for i in range(8):
    b0, b1 = math.radians(18 + 144 * i / 8), math.radians(18 + 144 * (i + 1) / 8)
    pts = []
    for b in (b0, b1):
        s = math.sin(b)
        r = 0.024 + 0.030 * s
        cx, cy, cz = 0.108 * math.cos(b), 0.020 + 0.090 * s, 1.462 + 0.018 * s
        up = 0.030 + 0.016 * s
        rad = Vector((math.cos(b), math.sin(b), 0))
        pts.append((Vector((cx, cy, cz + up + 0.002)) - rad * r * 0.45, Vector((cx, cy, cz + up + 0.002)) + rad * r * 0.35))
    vs = [B.vert(p, HOODIE_IN, W(chest=0.75, neck=0.25)) for p in (pts[0][0], pts[1][0], pts[1][1], pts[0][1])]
    B.face(vs, False)

# drawstrings with aglets
for sx in (1, -1):
    x0, x1 = sx * 0.032, sx * 0.040
    top = (x0, torso_front(x0, 1.465, 0.004), 1.465)
    bot = (x1, torso_front(x1, 1.325, 0.010), 1.325)
    B.tube([top, bot], [0.0045, 0.0045], 4, STRING, W(chest=1), ref=(0, 1, 0))
    tip = (x1, torso_front(x1, 1.305, 0.011), 1.300)
    B.tube([bot, tip], [0.0055, 0.0055], 4, STRING, W(chest=1), ref=(0, 1, 0))


# chest wordmark: Blender's built-in font, flat letters wrapped onto the chest
def wordmark(text, size, z_mid, spacing=1.0):
    cu = bpy.data.curves.new("wm", "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.resolution_u = 2
    cu.space_character = spacing
    cu.fill_mode = "BOTH"
    ob = bpy.data.objects.new("wm", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    vmap = []
    for v in me.vertices:
        x, zt = v.co.x, v.co.y
        z = z_mid + zt
        vmap.append(B.vert((x, torso_front(x, z, 0.004), z), WORD, W(chest=0.6, spine=0.4) if z < 1.24 else W(chest=1)))
    for p in me.polygons:
        f = B.face([vmap[i] for i in p.vertices], False)
        if f:
            B.flat_faces.append(f)
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)


wordmark("CMU", 0.105, 1.258, 1.05)
wordmark("CARNEGIE MELLON", 0.026, 1.318, 1.1)

# neck
B.loft([((0, 0.012, 1.440), (0.050, 0, 0), (0, 0.050, 0), SKIN, W(chest=0.4, neck=0.6)),
        ((0, 0.012, 1.500), (0.048, 0, 0), (0, 0.049, 0), SKIN, W(neck=1)),
        ((0, 0.010, 1.570), (0.046, 0, 0), (0, 0.048, 0), SKIN, W(neck=0.4, head=0.6))], 10)

# head: rows z, rx, ry, yc
HEAD = [
    (1.535, 0.020, 0.018, -0.030), (1.545, 0.042, 0.040, -0.022), (1.565, 0.060, 0.064, -0.012),
    (1.595, 0.072, 0.083, -0.004), (1.630, 0.078, 0.094, 0.000), (1.665, 0.080, 0.099, 0.004),
    (1.700, 0.079, 0.099, 0.007), (1.730, 0.073, 0.092, 0.009), (1.755, 0.060, 0.077, 0.010),
    (1.772, 0.040, 0.052, 0.010), (1.781, 0.015, 0.020, 0.010),
]
B.loft([((0, yc, z), (rx, 0, 0), (0, ry, 0), SKIN, W(head=1) if z > 1.56 else W(head=0.8, neck=0.2)) for z, rx, ry, yc in HEAD], 16)


def head_front(x, z, off=0.0):
    rx, ry, yc = interp(HEAD, z)
    u = min(abs(x) / rx, 0.999)
    return yc - ry * math.sqrt(1 - u * u) - off


def head_point(a, z, scale=1.0, grow=0.0):
    rx, ry, yc = interp(HEAD, z)
    return Vector(((rx * scale + grow) * math.cos(a), yc + (ry * scale + grow) * math.sin(a), z))


# hair: a shell over the crown down to a hairline that is low at the nape, above the ears at the sides and a
# fringe at the front; a second inner lip closes the edge against the scalp
CROWN = 1.800
HAIR_SIDES = 18


def hairline(a):
    s = math.sin(a)  # -1 front, +1 back
    side = 1.655
    fringe = -0.016 * max(0.0, math.cos(a)) * max(0.0, -s)  # swept to the character's left
    return side + (1.714 - side) * max(0.0, -s) ** 1.3 + (1.578 - side) * max(0.0, s) ** 1.1 + fringe


hair_loops = []
ts = [0.10, 0.22, 0.36, 0.52, 0.68, 0.84, 1.0]
top_v = B.vert((0, 0.010, CROWN), HAIR, W(head=1))
for t in ts:
    loop = []
    for k in range(HAIR_SIDES):
        a = -math.pi / 2 + 2 * math.pi * k / HAIR_SIDES
        hl = hairline(a)
        z = CROWN - (CROWN - hl) * (1 - math.cos(t * math.pi / 2))
        zz = min(z, 1.779)
        p = head_point(a, zz, 1.07, 0.006 + 0.016 * (1 - t) * (1 - t))
        if z > zz:  # above the head profile: pull in toward the crown
            f = (CROWN - z) / (CROWN - 1.779)
            p = Vector((p.x * f, 0.010 + (p.y - 0.010) * f, z))
        # a little tousled volume, more on top
        p.z += 0.004 * math.sin(3 * a + 1.3) * (1 - t)
        loop.append(B.vert(p, HAIR, W(head=1)))
    hair_loops.append(loop)
for k in range(HAIR_SIDES):
    B.face([top_v, hair_loops[0][k], hair_loops[0][(k + 1) % HAIR_SIDES]])
for la, lb in zip(hair_loops, hair_loops[1:]):
    for k in range(HAIR_SIDES):
        k2 = (k + 1) % HAIR_SIDES
        B.face([la[k], lb[k], lb[k2], la[k2]])
lip = []
for k in range(HAIR_SIDES):
    a = -math.pi / 2 + 2 * math.pi * k / HAIR_SIDES
    lip.append(B.vert(head_point(a, hairline(a) + 0.006, 0.985), HAIR, W(head=1)))
for k in range(HAIR_SIDES):
    k2 = (k + 1) % HAIR_SIDES
    B.face([hair_loops[-1][k], lip[k], lip[k2], hair_loops[-1][k2]])

# face: eyes, brows, nose, mouth, ears
for sx in (1, -1):
    x = sx * 0.031
    B.ellipsoid((x, head_front(x, 1.668, -0.0005), 1.668), (0.0105, 0.005, 0.0135), EYE, W(head=1), rings=4, sides=8)
    yb = head_front(sx * 0.033, 1.694, -0.001)
    rot = Matrix.Rotation(math.radians(-8 * sx), 3, "Y")
    B.box((sx * 0.033, yb - 0.002, 1.695), (0.015, 0.003, 0.0035), HAIR, W(head=1), rot=rot)
    B.ellipsoid((sx * 0.080, 0.014, 1.642), (0.012, 0.020, 0.028), SKIN, W(head=1), rings=4, sides=8)
yn = head_front(0, 1.628)
nose = [B.vert(p, SKIN, W(head=1)) for p in (
    (0, yn + 0.004, 1.660), (-0.013, yn + 0.006, 1.612), (0.013, yn + 0.006, 1.612), (0, yn - 0.018, 1.616), (0, yn + 0.010, 1.612))]
for tri in ((0, 1, 3), (0, 3, 2), (1, 4, 3), (3, 4, 2), (0, 2, 4), (0, 4, 1)):
    B.face([nose[i] for i in tri], True)
ym = head_front(0, 1.588)
B.box((0, ym - 0.0005, 1.588), (0.017, 0.002, 0.0028), LIPS, W(head=1))

# arms (sleeves) and hands
ARM = [  # x, y, z, radius   (left side; mirrored for the right)
    (0.110, 0.012, 1.395, 0.030), (0.150, 0.011, 1.412, 0.046), (0.181, 0.010, 1.388, 0.057),
    (0.199, 0.011, 1.315, 0.056), (0.222, 0.015, 1.180, 0.050), (0.233, 0.016, 1.130, 0.048),
    (0.242, 0.010, 1.040, 0.047), (0.249, 0.005, 0.952, 0.046), (0.250, 0.005, 0.948, 0.046),
    (0.254, 0.003, 0.895, 0.041),
]
ARM_COL = [HOODIE] * 8 + [RIB, RIB]


def arm_w(s):
    ua, fa, hd = f"upper_arm_{s}", f"forearm_{s}", f"hand_{s}"
    return [W(chest=0.6, **{ua: 0.4}), W(chest=0.25, **{ua: 0.75}), W(**{ua: 1}), W(**{ua: 1}),
            W(**{ua: 0.8, fa: 0.2}), W(**{ua: 0.5, fa: 0.5}), W(**{fa: 0.85, ua: 0.15}), W(**{fa: 1}),
            W(**{fa: 1}), W(**{fa: 0.8, hd: 0.2})]


HAND = [  # z, half-width (front-back), half-thickness (sideways), inward x shift, forward y shift
    (0.900, 0.036, 0.028, 0.000, 0.000), (0.872, 0.043, 0.029, 0.000, -0.002), (0.838, 0.053, 0.031, -0.002, -0.004),
    (0.800, 0.054, 0.029, -0.004, -0.006), (0.768, 0.048, 0.023, -0.007, -0.008), (0.738, 0.041, 0.018, -0.011, -0.010),
    (0.722, 0.028, 0.013, -0.013, -0.011),
]

for s, sx in (("L", 1), ("R", -1)):
    path = [(sx * x, y, z) for x, y, z, _ in ARM]
    B.tube(path, [r for *_, r in ARM], 12, ARM_COL, arm_w(s), ref=(0, 1, 0))
    hd, fa = f"hand_{s}", f"forearm_{s}"
    rings = []
    for i, (z, hw, ht, dx, dy) in enumerate(HAND):
        t = (0.900 - z) / (0.900 - 0.722)
        c = (sx * (0.255 + 0.008 * t + dx), 0.002 + dy, z)
        rings.append((c, (sx * ht, 0, 0), (0, hw, 0), SKIN, W(**{hd: 0.5, fa: 0.5}) if i == 0 else W(**{hd: 1})))
    B.loft(rings, 8)
    B.tube([(sx * 0.250, -0.030, 0.858), (sx * 0.246, -0.052, 0.822), (sx * 0.240, -0.060, 0.795)],
           [0.013, 0.011, 0.009], 6, SKIN, W(**{hd: 1}), ref=(1, 0, 0))

# pelvis (jeans) and legs
PELVIS = [(0.835, 0.100, 0.075, 0.010), (0.870, 0.148, 0.097, 0.008), (0.930, 0.156, 0.100, 0.006),
          (0.990, 0.148, 0.096, 0.006), (1.020, 0.138, 0.090, 0.006)]


def pelvis_w(co):
    side = "L" if co.x > 0 else "R"
    low = 1 - smooth(0.84, 0.95, co.z)
    k = smooth(0.02, 0.10, abs(co.x)) * low * 0.6
    return {"hips": 1 - k, f"thigh_{side}": k} if k > 0 else {"hips": 1}


B.loft([((0, yc, z), (rx, 0, 0), (0, ry, 0), DENIM, pelvis_w) for z, rx, ry, yc in PELVIS], 16)

LEG = [  # x, y, z, rx, ry (left)
    (0.086, 0.008, 0.950, 0.070, 0.088), (0.092, 0.006, 0.880, 0.081, 0.094), (0.094, 0.002, 0.740, 0.078, 0.085),
    (0.095, -0.004, 0.600, 0.066, 0.072), (0.096, -0.008, 0.505, 0.061, 0.067), (0.097, -0.002, 0.420, 0.060, 0.066),
    (0.098, 0.008, 0.300, 0.054, 0.060), (0.099, 0.010, 0.180, 0.052, 0.057), (0.100, 0.010, 0.118, 0.057, 0.061),
    (0.100, 0.010, 0.112, 0.057, 0.061), (0.100, 0.010, 0.080, 0.055, 0.059),
]
LEG_COL = [DENIM] * 9 + [DENIM_D, DENIM_D]


def leg_w(s):
    th, sh, ft = f"thigh_{s}", f"shin_{s}", f"foot_{s}"
    return [W(hips=0.55, **{th: 0.45}), W(hips=0.1, **{th: 0.9}), W(**{th: 1}), W(**{th: 0.85, sh: 0.15}),
            W(**{th: 0.5, sh: 0.5}), W(**{sh: 0.85, th: 0.15}), W(**{sh: 1}), W(**{sh: 1}), W(**{sh: 0.85, ft: 0.15}),
            W(**{sh: 0.85, ft: 0.15}), W(**{sh: 0.7, ft: 0.3})]


SHOE_RINGS = [  # y, zc, half-width, half-height
    (0.078, 0.046, 0.030, 0.030), (0.066, 0.058, 0.044, 0.052), (0.035, 0.066, 0.050, 0.062),
    (0.000, 0.063, 0.051, 0.058), (-0.045, 0.052, 0.052, 0.047), (-0.090, 0.043, 0.051, 0.038),
    (-0.130, 0.037, 0.047, 0.033), (-0.160, 0.033, 0.038, 0.028), (-0.178, 0.030, 0.022, 0.020),
]
SOLE_RINGS = [(0.082, 0.026), (0.066, 0.046), (0.000, 0.055), (-0.060, 0.057), (-0.130, 0.051), (-0.168, 0.037), (-0.184, 0.018)]


def foot_w(s, y):
    ft, to = f"foot_{s}", f"toe_{s}"
    k = smooth(-0.07, -0.12, y)
    return {ft: 1 - k, to: k} if k > 0 else {ft: 1}


for s, sx in (("L", 1), ("R", -1)):
    B.loft([((sx * x, y, z), (rx, 0, 0), (0, ry, 0), col, w) for (x, y, z, rx, ry), col, w in zip(LEG, LEG_COL, leg_w(s))], 12)
    xc = sx * 0.100
    B.loft([((xc, y, zc), (hw, 0, 0), (0, 0, hh), SHOE, foot_w(s, y)) for y, zc, hw, hh in SHOE_RINGS], 12, start_angle=0.0)
    B.loft([((xc, y, 0.012), (hw, 0, 0), (0, 0, 0.012), SOLE, foot_w(s, y)) for y, hw in SOLE_RINGS], 10, start_angle=0.0)
    # red heel tab
    B.box((xc, 0.080, 0.098), (0.012, 0.006, 0.022), ACCENT, foot_w(s, 0.08), rot=Matrix.Rotation(math.radians(-12), 3, "X"))
    # lace panel (slightly darker stripe on the instep)
    B.box((xc, -0.040, 0.101), (0.020, 0.040, 0.006), lin("#C9C5BC"), foot_w(s, -0.04),
          rot=Matrix.Rotation(math.radians(14), 3, "X"))

mesh = B.finish("Student")

# ---------------------------------------------------------------------------------------------- objects
scene = bpy.context.scene
for o in list(scene.objects):
    bpy.data.objects.remove(o)

arm_data = bpy.data.armatures.new("Rig")
rig = bpy.data.objects.new("Rig", arm_data)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for name, head, tail, parent in BONES:
    eb = arm_data.edit_bones.new(name)
    eb.head, eb.tail = Vector(head), Vector(tail)
    eb.roll = 0.0
    if parent:
        eb.parent = arm_data.edit_bones[parent]
        eb.use_connect = (Vector(arm_data.edit_bones[parent].tail) - Vector(head)).length < 1e-4
bpy.ops.object.mode_set(mode="OBJECT")

body = bpy.data.objects.new("Student", mesh)
scene.collection.objects.link(body)
for n in BONE_NAMES:
    body.vertex_groups.new(name=n)
body.parent = rig
mod = body.modifiers.new("Armature", "ARMATURE")
mod.object = rig

attr = mesh.color_attributes.get("Col")
mesh.color_attributes.active_color = attr
mesh.color_attributes.render_color_index = mesh.color_attributes.find("Col")

mat = bpy.data.materials.new("Avatar")
try:
    mat.use_nodes = True
except AttributeError:
    pass
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
vc = nt.nodes.new("ShaderNodeVertexColor")
vc.layer_name = "Col"
nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.82
bsdf.inputs["Metallic"].default_value = 0.0
mesh.materials.append(mat)


# ---------------------------------------------------------------------------------------------- animation
FPS = 30
scene.render.fps = FPS
rig.rotation_mode = "XYZ"
pbones = rig.pose.bones
for pb in pbones:
    pb.rotation_mode = "QUATERNION"
REST = {pb.name: pb.bone.matrix_local.to_3x3() for pb in pbones}
AX = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}


def reset_pose():
    for pb in pbones:
        pb.rotation_quaternion = Quaternion()
        pb.location = Vector()


def rot(name, *rots):
    """Rotate a bone about armature-space axes (in its parent's posed frame). rots: (axis, degrees)."""
    rt = REST[name].transposed()
    q = Quaternion()
    for axis, deg in rots:
        q = q @ Quaternion(rt @ AX[axis], math.radians(deg))
    pbones[name].rotation_quaternion = q


def move(name, dx=0.0, dy=0.0, dz=0.0):
    pbones[name].location = REST[name].transposed() @ Vector((dx, dy, dz))


def bump(p, c, w):
    d = abs(p - c)
    d = min(d, 1 - d)
    return math.exp(-(d / w) ** 2)


def legs(s, th, kn, g, side_deg=0.0):
    """Thigh angle th (about X; negative = forward), knee kn (positive bends), g = foot angle to the ground
    (positive = toe down); the ankle compensates so the sole keeps g; the toe stays flat while g > 0."""
    sx = 1 if s == "L" else -1
    rot(f"thigh_{s}", ("X", th), ("Y", -sx * side_deg))
    rot(f"shin_{s}", ("X", kn))
    rot(f"foot_{s}", ("X", g - th - kn))
    rot(f"toe_{s}", ("X", -max(0.0, g) * 0.9))


def arms(s, swing, out, elbow, twist=0.0):
    """swing: about X (positive = back); out: abduction in degrees; elbow: forearm bend (positive bends)."""
    sx = 1 if s == "L" else -1
    rot(f"upper_arm_{s}", ("X", swing), ("Y", -sx * out), ("Z", sx * twist))
    rot(f"forearm_{s}", ("X", -elbow))
    rot(f"hand_{s}", ("X", 0.0))


def pose_walk(p):
    c = math.cos(2 * math.pi * p)
    for s, ph in (("L", p), ("R", (p + 0.5) % 1)):
        th = -22 * math.cos(2 * math.pi * ph) + 2
        kn = 6 + 12 * bump(ph, 0.14, 0.1) + 56 * bump(ph, 0.70, 0.13)
        g = -14 * bump(ph, 0.0, 0.07) + 28 * bump(ph, 0.56, 0.07) - 6 * bump(ph, 0.9, 0.08)
        legs(s, th, kn, g)
    move("hips", dz=-0.018 * math.cos(4 * math.pi * p), dx=0.008 * math.sin(2 * math.pi * p))
    rot("hips", ("Z", -5 * c), ("Y", 2 * math.sin(2 * math.pi * p)))
    rot("spine", ("X", 2), ("Z", 2.5 * c))
    rot("chest", ("X", 2), ("Z", 4 * c))
    rot("neck", ("X", -1))
    rot("head", ("X", -1), ("Z", -1.5 * c))
    for s, sg in (("L", 1), ("R", -1)):
        sw = 16 * c * sg
        arms(s, sw, -3, 12 + 10 * max(0.0, -sw) / 16)


def pose_run(p):
    c = math.cos(2 * math.pi * p)
    for s, ph in (("L", p), ("R", (p + 0.5) % 1)):
        th = -14 - 40 * math.cos(2 * math.pi * (ph - 0.04))
        kn = 22 + 12 * bump(ph, 0.12, 0.08) + 88 * bump(ph, 0.68, 0.16)
        g = -8 * bump(ph, 0.0, 0.06) + 34 * bump(ph, 0.42, 0.08) + 8 * bump(ph, 0.75, 0.1)
        legs(s, th, kn, g)
    move("hips", dz=-0.03 * math.cos(4 * math.pi * (p - 0.14)) - 0.02)
    rot("hips", ("Z", -8 * c))
    rot("spine", ("X", 6), ("Z", 4 * c))
    rot("chest", ("X", 6), ("Z", 8 * c))
    rot("neck", ("X", -5))
    rot("head", ("X", -5), ("Z", -3 * c))
    for s, sg in (("L", 1), ("R", -1)):
        sw = 34 * c * sg - 6
        arms(s, sw, 6, 85 + 10 * (-c * sg), twist=-6)


def pose_idle(p):
    b = math.sin(2 * math.pi * p)
    sway = math.sin(2 * math.pi * p)
    move("hips", dx=0.006 * sway, dz=-0.004 + 0.002 * b)
    rot("hips", ("Y", 1.2 * sway))
    rot("spine", ("X", 0.6 * b), ("Y", -0.6 * sway))
    rot("chest", ("X", 1.4 * b), ("Y", -0.6 * sway))
    rot("neck", ("X", -0.5 * b))
    rot("head", ("Z", 4 * math.sin(2 * math.pi * p + 0.6)), ("X", -1 + 1.0 * math.sin(4 * math.pi * p)))
    for s in ("L", "R"):
        legs(s, -2, 4, 0, side_deg=0.0)
        arms(s, 2 + 1.2 * b, -4 + 0.8 * b, 9)


def pose_jump(p):
    # p 0..1 over the clip: push-off extension, then tuck while rising
    t = min(1.0, p / 0.45)
    u = smooth(0.25, 1.0, p)
    for s, lead in (("L", 1.0), ("R", 0.7)):
        th = 6 + (-42 * lead - 6) * u
        kn = 4 + 78 * lead * u
        g = 38 - 18 * u
        legs(s, th, kn, g)
    move("hips", dz=-0.02 * u)
    rot("spine", ("X", -4 + 8 * u))
    rot("chest", ("X", -6 + 10 * u))
    rot("head", ("X", -4))
    for s in ("L", "R"):
        arms(s, -60 - 70 * t + 30 * u, 18 * u, 25 + 10 * u)


def pose_fall(p):
    w = math.sin(2 * math.pi * p)
    legs("L", -26 + 8 * w, 40 - 6 * w, 18)
    legs("R", 12 - 8 * w, 58 + 6 * w, 22)
    rot("spine", ("X", -4))
    rot("chest", ("X", -6))
    rot("head", ("X", 8))
    for s, sg in (("L", 1), ("R", -1)):
        arms(s, -14 + 6 * w * sg, 72 + 10 * w * sg, 28)


def pose_swing(p):
    w = math.sin(2 * math.pi * p)
    legs("L", -28 + 3 * w, 44, 28)
    legs("R", -8 - 3 * w, 62, 30)
    rot("spine", ("X", -3))
    rot("chest", ("X", -5), ("Z", -6))
    rot("head", ("X", -12), ("Z", -8))
    arms("R", -172, 8, 6)          # right hand up on the line
    arms("L", -20 + 4 * w, 48, 42)


def pose_drive(p):
    # CMU buggy driver: prone, head first, chin up, arms forward to the steering
    move("hips", dz=-0.70, dy=0.0)
    rot("hips", ("X", 90))
    rot("spine", ("X", -4))
    rot("chest", ("X", -8))
    rot("neck", ("X", -38))
    rot("head", ("X", -26 + 1.5 * math.sin(2 * math.pi * p)))
    for s in ("L", "R"):
        legs(s, 0, 4, 40)
        arms(s, -150, 12, 70)


def pose_spray(p):
    """Spray-painting a fence rail in front of the character: a slight crouch leaning in, the right arm out at
    the surface with the can, sweeping in a steady rhythm. One loop = two passes: phase 0.75 -> 0.25 sweeps
    to the character's right on the upper band, 0.25 -> 0.75 back to the left on the lower band (the turns at
    0.25 / 0.75 drop or lift the arm). The runtime paints the same pattern (src/cinematic/fence.ts SPRAY_*):
    aim offset to the right = sin(2 pi p), band = tanh(3 cos(2 pi p)) / tanh(3)."""
    w = math.sin(2 * math.pi * p)
    band = math.tanh(3 * math.cos(2 * math.pi * p)) / math.tanh(3)
    move("hips", dz=-0.06, dy=0.03)
    for s, side in (("L", 4.0), ("R", 4.0)):
        legs(s, -16, 30, 0, side_deg=side)
    rot("hips", ("X", 4), ("Z", -3 * w))
    rot("spine", ("X", 8), ("Z", -3 * w))
    rot("chest", ("X", 9), ("Z", -6 * w))
    rot("neck", ("X", 4))
    rot("head", ("X", 10 - 4 * band), ("Z", -9 * w))
    # right arm: forward and down at the rail, sweeping about the vertical; the band lifts or drops it
    rot("upper_arm_R", ("Z", -24 * w), ("X", -66 - 8 * band), ("Y", 6))
    rot("forearm_R", ("X", -14))
    rot("hand_R", ("X", -8))
    # left arm: relaxed, a little forward, elbow bent (a second can or the cap)
    arms("L", -16, 8, 48)


ACTIONS = [  # name, frames (loop length), loop, pose fn
    ("idle", 90, True, pose_idle),
    ("walk", 30, True, pose_walk),     # 1.0 s cycle = 2 steps of 0.75 m at 1.5 m/s
    ("run", 20, True, pose_run),       # 0.667 s cycle = 2 strides of 1.5 m at 4.5 m/s
    ("jump", 15, False, pose_jump),
    ("fall", 30, True, pose_fall),
    ("swing", 30, True, pose_swing),
    ("drive", 60, True, pose_drive),
    ("spray", 48, True, pose_spray),   # 1.6 s: two passes of 0.8 s
]

rig.animation_data_create()
for name, frames, loop, fn in ACTIONS:
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    last = frames if loop else frames - 1
    for f in range(0, last + 1):
        reset_pose()
        p = (f / frames) % 1.0 if loop else f / max(1, frames - 1)
        fn(p if not (loop and f == frames) else 0.0)
        for pb in pbones:
            pb.keyframe_insert("rotation_quaternion", frame=f + 1)
            if pb.name == "hips":
                pb.keyframe_insert("location", frame=f + 1)
    act.use_frame_range = True
    act.frame_start, act.frame_end = 1, last + 1
    act.use_cyclic = loop
rig.animation_data.action = None
reset_pose()

# ---------------------------------------------------------------------------------------------- stats + export
dg = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(dg)
me_ev = ev.to_mesh()
me_ev.calc_loop_triangles()
tris = len(me_ev.loop_triangles)
verts = len(me_ev.vertices)
ev.to_mesh_clear()
height = max((body.matrix_world @ v.co).z for v in mesh.vertices)
stats = {"tris": tris, "verts": verts, "bones": len(BONE_NAMES), "height_m": round(height, 3),
         "actions": [a[0] for a in ACTIONS], "materials": 1}
print("CMUSIM_RESULT " + json.dumps(stats))
if STATS:
    Path(STATS).write_text(json.dumps(stats, indent=1) + "\n")

if OUT_GLB:
    Path(OUT_GLB).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_skins=True, export_def_bones=False, export_leaf_bone=False, export_animations=True,
        export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=False,
        export_anim_slide_to_zero=True, export_reset_pose_bones=True, export_vertex_color="ACTIVE",
        export_all_vertex_colors=False, export_attributes=False, export_normals=True, export_tangents=False,
        export_texcoords=False, export_materials="EXPORT", export_extras=False,
    )
    print("exported", OUT_GLB)

if OUT_BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(OUT_BLEND).resolve()))


# ---------------------------------------------------------------------------------------------- renders
def render_setup():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.film_transparent = False
    world = bpy.data.worlds.new("W")
    sc.world = world
    try:
        world.use_nodes = True
    except AttributeError:
        pass
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*lin("#DCE3EA"), 1)
    bg.inputs["Strength"].default_value = 0.9
    sun_d = bpy.data.lights.new("Sun", "SUN")
    sun_d.energy = 3.2
    sun_d.angle = math.radians(6)
    sun = bpy.data.objects.new("Sun", sun_d)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    fill_d = bpy.data.lights.new("Fill", "SUN")
    fill_d.energy = 0.8
    fill = bpy.data.objects.new("Fill", fill_d)
    fill.rotation_euler = (math.radians(70), 0, math.radians(150))
    sc.collection.objects.link(fill)
    gm = bpy.data.meshes.new("Ground")
    gbm = bmesh.new()
    bmesh.ops.create_grid(gbm, x_segments=1, y_segments=1, size=12)
    gbm.to_mesh(gm)
    gbm.free()
    gmat = bpy.data.materials.new("GroundMat")
    try:
        gmat.use_nodes = True
    except AttributeError:
        pass
    gb = next(n for n in gmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gb.inputs["Base Color"].default_value = (*lin("#B9B4AA"), 1)
    gb.inputs["Roughness"].default_value = 0.9
    gm.materials.append(gmat)
    ground = bpy.data.objects.new("Ground", gm)
    sc.collection.objects.link(ground)
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"


def copy_character(x, yaw_deg, action=None, frame=1):
    r = rig.copy()
    r.hide_render = False
    r.animation_data_clear()
    bpy.context.scene.collection.objects.link(r)
    r.location = (x, 0, 0)
    r.rotation_euler = (0, 0, math.radians(yaw_deg))
    b = body.copy()
    b.hide_render = False
    bpy.context.scene.collection.objects.link(b)
    b.parent = r
    b.modifiers["Armature"].object = r
    if action:
        r.animation_data_create()
        r.animation_data.action = bpy.data.actions[action]
        try:
            r.animation_data.action_slot = bpy.data.actions[action].slots[0]
        except (AttributeError, IndexError):
            pass
    return r, frame


def render(path, chars, ortho_scale, size=(1600, 900)):
    sc = bpy.context.scene
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = ortho_scale
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    cx = sum(c[0].location.x for c in chars) / len(chars)
    cam.location = (cx, -12, 1.25)
    cam.rotation_euler = (math.radians(88), 0, 0)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(Path(path).resolve())
    sc.render.image_settings.file_format = "PNG"
    sc.frame_set(chars[0][1])
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


if RENDER_DIR:
    out = Path(RENDER_DIR)
    out.mkdir(parents=True, exist_ok=True)
    render_setup()
    rig.hide_render = True
    body.hide_render = True
    made = [copy_character(-1.1, 0), copy_character(0, -90), copy_character(1.1, 180)]
    render(out / "turnaround.png", made, 3.6, (1600, 1000))
    for r, _ in made:
        for ch in r.children:
            bpy.data.objects.remove(ch)
        bpy.data.objects.remove(r)
    # poses: idle, walk (contact), run (flight), jump, fall, three-quarter view
    poses = []
    for i, (act, fr) in enumerate((("idle", 1), ("walk", 1), ("run", 8), ("jump", 9), ("fall", 6))):
        r, _ = copy_character(-2.4 + 1.2 * i, -30, act, fr)
        poses.append((r, fr))
    # evaluate each at its own frame: bake its pose by stepping frames per copy is not possible in one render,
    # so give every copy an action offset through NLA-free evaluation: set the frame per action via frame_start
    for (r, fr) in poses:
        a = r.animation_data.action
        r.animation_data.action_extrapolation = "HOLD"
        r.animation_data.action_influence = 1.0
        r.animation_data.action_blend_type = "REPLACE"
        # shift the action so that scene frame 1 shows frame `fr`
        strip_frame = fr
        r.animation_data.action = None
        tr = r.animation_data.nla_tracks.new()
        st = tr.strips.new(a.name, 1 - (strip_frame - 1), a)
        st.extrapolation = "HOLD"
    sc = bpy.context.scene
    sc.frame_set(1)
    render(out / "poses.png", [(r, 1) for r, _ in poses], 6.4, (1800, 900))
