"""CMU student avatar: a stylized low-poly college student. Default look: a cardinal CMU hoodie, jeans and sneakers;
the costume parts (hair styles, tops, bottoms, hats, glasses) are all in the same mesh for the runtime to pick from.

Headless and re-runnable; builds everything from code (no .blend input):

    blender -b --factory-startup --python blender/characters/src/build_student.py -- \
        --glb public/models/characters/student.raw.glb [--blend blender/characters/student.blend] \
        [--render blender/characters/renders] [--stats blender/characters/student.stats.json]

then pack it for the runtime (meshopt, like the heroes):

    node blender/characters/src/pack_character.mjs public/models/characters/student.raw.glb public/models/characters/student.glb

Conventions (read by src/avatar/):
- Blender Z-up metres, the character faces -Y (glTF / three.js +Z), feet at the origin, 1.78 m tall.
- ONE skinned mesh `Student` with ONE material `Avatar` whose base colour is the vertex colour (COLOR_0). The mesh
  holds every costume part (PARTS below; the object's custom property `cm_parts` lists them, exported as glTF
  extras). Per-vertex float attributes, exported as glTF custom attributes:
    _CMPART   index into PARTS. The runtime (src/avatar/avatar.ts) draws an avatar with one index buffer of just the
              parts its costume shows (src/avatar/costume.ts costumeParts), so an avatar still costs one draw (+ one
              shadow draw) and every avatar shares the vertex buffers and the shader program.
    _CMSLOT   colour slot (src/avatar/costume.ts SLOT): 0 keeps the baked colour, 1 skin, 2 hair, 3 top, 4 top
              accent, 5 bottoms, 6 shoes, 7 hat, 11 tartan (the kilt). The vertex shader paints slot * shade.
    _CMSHADE  the shade of the slot colour (1 = the colour itself; ribbing, linings and lips are darker); for the
              tartan slot it is the tartan's u coordinate (m around the kilt) instead.
    _CMV      the bind-pose height (m): the tartan's v coordinate.
  Baked colours are each slot's KEY colour times the shade, so the plain renders show the default costume.
- Armature `Rig`, 19 bones, names without dots (three.js strips dots from track names).
- Actions (glTF animations): idle, walk (authored at 1.5 m/s), run (4.5 m/s), jump (one shot), fall,
  swing and drive (placeholder poses for Phase D2), spray (spray-painting a low surface in front: a 1.6 s
  loop, see pose_spray). Every action keys every bone, so blending never inherits a stray bone from another
  clip. In place: no root motion.
- --render writes turnaround.png (front / side / back of the default costume), poses.png (idle, walk, run, jump,
  fall) and costumes_front.png / costumes_back.png (a line-up of costumes) with EEVEE, back faces culled.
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


# colour slots (src/avatar/costume.ts SLOT) and their key colours (the default costume)
S_SKIN, S_HAIR, S_TOP, S_ACCENT, S_BOTTOM, S_SHOES, S_HAT, S_TARTAN = 1, 2, 3, 4, 5, 6, 7, 11
KEYS = {S_SKIN: "#C8946E", S_HAIR: "#3A271B", S_TOP: "#C41230", S_ACCENT: "#F4EFE6", S_BOTTOM: "#3D5E8C",
        S_SHOES: "#ECEAE5", S_HAT: "#22314F", S_TARTAN: "#1D2C5A"}
TINTS = {}  # baked colour tuple -> (slot, shade)


def tint(slot, shade=1.0):
    """A slot colour at a shade: the baked colour is KEY * shade; the runtime repaints it per costume."""
    c = tuple(round(x * shade, 6) for x in lin(KEYS[slot]))
    TINTS[c] = (slot, shade)
    return c


HOODIE = tint(S_TOP)
RIB = tint(S_TOP, 0.80)       # ribbed hem and cuffs, a shade darker
POCKET = tint(S_TOP, 0.92)
HOODIE_IN = tint(S_TOP, 0.60)  # hood lining
PLACKET = tint(S_TOP, 0.90)
ROLL = tint(S_TOP, 0.86)
SEAM = tint(S_TOP, 0.70)
WORD = tint(S_ACCENT)          # chest wordmark, jacket ribbing, buttons
STRING = tint(S_ACCENT, 0.96)
DENIM = tint(S_BOTTOM)
DENIM_D = tint(S_BOTTOM, 0.85)  # seams / hem / cuffs
SHOE = tint(S_SHOES)
LACE = tint(S_SHOES, 0.86)
SKIN = tint(S_SKIN)            # the runtime tints the skin slot per player
LIPS = tint(S_SKIN, 0.74)
HAIR = tint(S_HAIR)
HAIR_D = tint(S_HAIR, 0.75)
HAT = tint(S_HAT)
HAT_D = tint(S_HAT, 0.82)
HAT_UNDER = tint(S_HAT, 0.62)
PAGH_C = HAT
LARR_TUCK = tint(S_HAT, 0.80)  # a pagh layer where it tucks under the next one
FIFTY = tint(S_HAT, 0.70)      # the under-band showing below a pagh's front edge
TARTAN = tint(S_TARTAN)
SOLE = lin("#2F3034")          # fixed colours (slot 0)
ACCENT = lin("#C21432")        # heel tab
EYE = lin("#1B1513")
METAL = lin("#A4A7AC")
TIE = lin("#1E1D22")
SOCK = lin("#ECE6D6")
SOCK_D = lin("#DCD3BF")
FLASH = lin("#B8141F")
FRAME = lin("#1B1B1E")
LENS = lin("#0D1418")
for c in (SOLE, ACCENT, EYE, METAL, TIE, SOCK, SOCK_D, FLASH, FRAME, LENS):
    assert c not in TINTS, "a fixed colour collides with a slot colour"

PARTS = ["body",
         "hair_short", "hair_buzz", "hair_long", "hair_ponytail", "hair_curly", "hair_bun", "hair_pagh",
         "top_hoodie", "top_tee", "top_crewneck", "top_jacket", "top_button-up",
         "bottom_jeans", "bottom_chinos", "bottom_shorts", "bottom_skirt", "bottom_kilt",
         "hat_beanie", "hat_beanie_big", "hat_cap", "hat_cap_big", "hat_pagh", "hat_dumalla",
         "glasses_round", "glasses_square", "glasses_shades"]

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


def wlerp(a, b, t):
    """Blend two weight dicts."""
    out = {}
    for k in set(a) | set(b):
        v = a.get(k, 0.0) * (1 - t) + b.get(k, 0.0) * t
        if v > 1e-4:
            out[k] = v
    return out


def wtable(table, z):
    """Weights from rows (z, dict), interpolated by z (clamped)."""
    if z <= table[0][0]:
        return dict(table[0][1])
    for a, b in zip(table, table[1:]):
        if z <= b[0]:
            return wlerp(a[1], b[1], (z - a[0]) / (b[0] - a[0]))
    return dict(table[-1][1])


# ---------------------------------------------------------------------------------------------- mesh builder
class Builder:
    """One bmesh with a point-domain colour layer, deform weights and the costume attributes; parts are lofts of
    rings. `part` (index into PARTS) is stamped on every vertex made while it is set; `xform` (optional) maps
    each point first (the roomy hats are the hats scaled)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.col = self.bm.verts.layers.float_color.new("Col")
        self.dl = self.bm.verts.layers.deform.verify()
        self.l_part = self.bm.verts.layers.float.new("_CMPART")
        self.l_slot = self.bm.verts.layers.float.new("_CMSLOT")
        self.l_shade = self.bm.verts.layers.float.new("_CMSHADE")
        self.l_v = self.bm.verts.layers.float.new("_CMV")
        self.gi = {n: i for i, n in enumerate(BONE_NAMES)}
        self.flat_faces = []
        self.part = 0
        self.xform = None
        self.tartan_u = None  # co -> u (m) for tartan vertices

    def begin(self, name):
        self.part = PARTS.index(name)
        self.xform = None
        self.tartan_u = None

    def vert(self, co, color, weights):
        co = Vector(co)
        w = weights(co) if callable(weights) else weights
        if self.xform:
            co = self.xform(co)
        v = self.bm.verts.new(co)
        v[self.col] = (*color, 1.0)
        slot, shade = TINTS.get(tuple(color), (0, 1.0))
        if slot == S_TARTAN:
            shade = self.tartan_u(co)
        v[self.l_part] = self.part
        v[self.l_slot] = slot
        v[self.l_shade] = shade
        v[self.l_v] = co.z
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

    def grid(self, rows, closed=True, smooth_shade=True):
        """Quads between consecutive rows of verts (same length); closed joins the last column to the first."""
        for la, lb in zip(rows, rows[1:]):
            n = len(la)
            for k in range(n if closed else n - 1):
                k2 = (k + 1) % n
                self.face([la[k], la[k2], lb[k2], lb[k]], smooth_shade)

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
        self.grid(loops, True, smooth_shade)
        for loop, ring, on, rev in ((loops[0], rings[0], cap0, True), (loops[-1], rings[-1], cap1, False)):
            if not on:
                continue
            cen = sum((v.co for v in loop), Vector()) / len(loop)
            if self.xform:  # the centre is already mapped: build it unmapped
                xf, self.xform = self.xform, None
                cv = self.vert(cen, ring[3], ring[4])
                self.xform = xf
            else:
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

    def ring_tube(self, centre, radii, tube_r, color, weights, n=12, sides=4, normal_axis="Y", squash=1.0):
        """A closed loop of tube (a glasses rim, a collar): centre, ellipse radii in the plane across normal_axis."""
        c = Vector(centre)
        loops = []
        for i in range(n):
            a = 2 * math.pi * i / n
            if normal_axis == "Y":
                p = c + Vector((radii[0] * math.cos(a), 0, radii[1] * math.sin(a)))
                rad = Vector((math.cos(a), 0, math.sin(a)))
                up = Vector((0, 1, 0))
            else:  # Z: a horizontal ring
                p = c + Vector((radii[0] * math.cos(a), radii[1] * math.sin(a), 0))
                rad = Vector((math.cos(a), math.sin(a), 0))
                up = Vector((0, 0, 1))
            loop = []
            for k in range(sides):
                b = 2 * math.pi * k / sides + math.pi / 4
                loop.append(self.vert(p + (rad * math.cos(b) + up * math.sin(b) * squash) * tube_r, color, weights))
            loops.append(loop)
        loops.append(loops[0])
        self.grid(loops, True)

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


B = Builder()
W = lambda **kw: kw  # noqa: E731  weights dict shorthand


def slab(poly, thick, colour, weights):
    """A closed thin plate: a convex polygon and its copy offset by thick, with the sides (any winding)."""
    off = Vector(thick)
    a = [B.vert(p, colour, weights) for p in poly]
    b = [B.vert(Vector(p) + off, colour, weights) for p in poly]
    for vs in (a, b[::-1]):
        f = B.face(vs, False)
        if f:
            B.flat_faces.append(f)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        f = B.face([a[j], a[i], b[i], b[j]], False)
        if f:
            B.flat_faces.append(f)


# ---------------------------------------------------------------------------------------------- shared shapes
# torso (hoodie): rows z, rx, ry, yc (y centre; the character faces -y)
TORSO = [
    (0.848, 0.181, 0.121, 0.006), (0.915, 0.180, 0.120, 0.006), (0.919, 0.178, 0.119, 0.006),
    (1.000, 0.170, 0.113, 0.006), (1.100, 0.161, 0.108, 0.008), (1.200, 0.165, 0.112, 0.007),
    (1.290, 0.171, 0.116, 0.005), (1.355, 0.168, 0.112, 0.007), (1.400, 0.152, 0.101, 0.010),
    (1.440, 0.118, 0.086, 0.012), (1.478, 0.074, 0.066, 0.014),
]
TORSO_WT = [(0.919, W(hips=1)), (1.000, W(hips=0.7, spine=0.3)), (1.100, W(spine=1)), (1.200, W(spine=0.5, chest=0.5)),
            (1.290, W(chest=1)), (1.400, W(chest=1)), (1.440, W(chest=0.85, neck=0.15)), (1.478, W(chest=0.6, neck=0.4))]


def torso_w(z):
    return wtable(TORSO_WT, z)


def scaled_rows(rows, grow=0.0, k=1.0):
    return [(z, rx * k + grow, ry * k + grow, yc) for z, rx, ry, yc in rows]


def front_of(rows, x, z, off=0.0):
    rx, ry, yc = interp(rows, z)
    u = min(abs(x) / rx, 0.999)
    return yc - ry * math.sqrt(1 - u * u) - off


def torso_front(x, z, off=0.0):
    return front_of(TORSO, x, z, off)


def torso_loft(rows, colours, sides=18):
    """A torso shell from rows (z, rx, ry, yc) with one colour per row (repeat a z with another colour for a crisp
    band: a duplicated ring)."""
    B.loft([((0, yc, z), (rx, 0, 0), (0, ry, 0), col, torso_w(z)) for (z, rx, ry, yc), col in zip(rows, colours)], sides)


# arm path (left side; mirrored for the right): x, y, z, sleeve radius; weights per row
ARM = [
    (0.110, 0.012, 1.395, 0.030), (0.150, 0.011, 1.412, 0.046), (0.181, 0.010, 1.388, 0.057),
    (0.199, 0.011, 1.315, 0.056), (0.222, 0.015, 1.180, 0.050), (0.233, 0.016, 1.130, 0.048),
    (0.242, 0.010, 1.040, 0.047), (0.249, 0.005, 0.952, 0.046), (0.250, 0.005, 0.948, 0.046),
    (0.254, 0.003, 0.895, 0.041),
]


def arm_w(s):
    ua, fa, hd = f"upper_arm_{s}", f"forearm_{s}", f"hand_{s}"
    return [W(chest=0.6, **{ua: 0.4}), W(chest=0.25, **{ua: 0.75}), W(**{ua: 1}), W(**{ua: 1}),
            W(**{ua: 0.8, fa: 0.2}), W(**{ua: 0.5, fa: 0.5}), W(**{fa: 0.85, ua: 0.15}), W(**{fa: 1}),
            W(**{fa: 1}), W(**{fa: 0.8, hd: 0.2})]


def arm_at(s, sx, t):
    """Point, sleeve radius and weights at fractional row t (0 shoulder .. 9 wrist) along the arm."""
    t = max(0.0, min(len(ARM) - 1.0, t))
    i = min(int(t), len(ARM) - 2)
    f = t - i
    a, b = ARM[i], ARM[i + 1]
    p = tuple(a[j] + (b[j] - a[j]) * f for j in range(3))
    r = a[3] + (b[3] - a[3]) * f
    ws = arm_w(s)
    return (sx * p[0], p[1], p[2]), r, wlerp(ws[i], ws[i + 1], f)


def sleeve(s, sx, ts, rscale, colours, sides=12, grow=0.0):
    """A tube along the arm through rows ts (fractional), radius = sleeve radius * rscale(t) + grow."""
    path, radii, ws = [], [], []
    for t in ts:
        p, r, w = arm_at(s, sx, t)
        path.append(p)
        radii.append(r * (rscale(t) if callable(rscale) else rscale) + grow)
        ws.append(w)
    B.tube(path, radii, sides, colours, ws, ref=(0, 1, 0))


def bare_arm(s, sx, t0):
    """Skin from inside a short or rolled sleeve (row t0) to the wrist, thinner than a sleeve."""
    ts = [t0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0] if t0 < 4 else [t0] + [t for t in (5.0, 6.0, 7.0, 8.0, 9.0) if t > t0 + 0.2]
    sleeve(s, sx, ts, lambda t: 0.80 - 0.03 * (t / 9), [SKIN] * len(ts), sides=10)


# legs (left): x, y, z, rx, ry
PELVIS = [(0.835, 0.100, 0.075, 0.010), (0.870, 0.148, 0.097, 0.008), (0.930, 0.156, 0.100, 0.006),
          (0.990, 0.148, 0.096, 0.006), (1.020, 0.138, 0.090, 0.006)]
LEG = [
    (0.086, 0.008, 0.950, 0.070, 0.088), (0.092, 0.006, 0.880, 0.081, 0.094), (0.094, 0.002, 0.740, 0.078, 0.085),
    (0.095, -0.004, 0.600, 0.066, 0.072), (0.096, -0.008, 0.505, 0.061, 0.067), (0.097, -0.002, 0.420, 0.060, 0.066),
    (0.098, 0.008, 0.300, 0.054, 0.060), (0.099, 0.010, 0.180, 0.052, 0.057), (0.100, 0.010, 0.118, 0.057, 0.061),
    (0.100, 0.010, 0.112, 0.057, 0.061), (0.100, 0.010, 0.080, 0.055, 0.059),
]
LEG_Z = [row[2] for row in LEG]


def pelvis_w(co):
    side = "L" if co.x > 0 else "R"
    low = 1 - smooth(0.84, 0.95, co.z)
    k = smooth(0.02, 0.10, abs(co.x)) * low * 0.6
    return {"hips": 1 - k, f"thigh_{side}": k} if k > 0 else {"hips": 1}


def leg_wt(s):
    th, sh, ft = f"thigh_{s}", f"shin_{s}", f"foot_{s}"
    return [(0.080, W(**{sh: 0.7, ft: 0.3})), (0.118, W(**{sh: 0.85, ft: 0.15})), (0.180, W(**{sh: 1})),
            (0.420, W(**{sh: 0.85, th: 0.15})), (0.505, W(**{th: 0.5, sh: 0.5})), (0.600, W(**{th: 0.85, sh: 0.15})),
            (0.740, W(**{th: 1})), (0.880, W(hips=0.1, **{th: 0.9})), (0.950, W(hips=0.55, **{th: 0.45}))]


def leg_at(z):
    """x, y, rx, ry of the (left) jeans leg at height z."""
    rows = sorted(((r[2], r[0], r[1], r[3], r[4]) for r in LEG))
    return interp(rows, z)


def leg_tube(s, sx, zs, rk, colours, sides=12, cap0=True, cap1=True):
    """A leg loft through heights zs (top to bottom): jeans radii * rk(z) (or + rk when negative: an absolute grow)."""
    wt = leg_wt(s)
    rings = []
    for z, col in zip(zs, colours):
        x, y, rx, ry = leg_at(z)
        k = rk(z) if callable(rk) else rk
        rings.append(((sx * x, y, z), (rx * k, 0, 0), (0, ry * k, 0), col, wtable(wt, z)))
    B.loft(rings, sides, cap0, cap1)


def pelvis(colour=DENIM, k=1.0):
    B.loft([((0, yc, z), (rx * k, 0, 0), (0, ry * k, 0), colour, pelvis_w) for z, rx, ry, yc in PELVIS], 16)


def bare_leg(s, sx, z_top, z_bot=0.080, socks=None):
    """Skin from z_top down into the shoe (thinner than jeans); socks = (z_top, colour) adds a sock over it."""
    zs = [z for z in (z_top, 0.74, 0.60, 0.505, 0.42, 0.30, 0.18, 0.12, z_bot) if z <= z_top and z >= z_bot]
    leg_tube(s, sx, zs, lambda z: 0.86 - 0.06 * (0.5 - min(0.5, abs(z - 0.42))), [SKIN] * len(zs), sides=10)


# head: rows z, rx, ry, yc
HEAD = [
    (1.535, 0.020, 0.018, -0.030), (1.545, 0.042, 0.040, -0.022), (1.565, 0.060, 0.064, -0.012),
    (1.595, 0.072, 0.083, -0.004), (1.630, 0.078, 0.094, 0.000), (1.665, 0.080, 0.099, 0.004),
    (1.700, 0.079, 0.099, 0.007), (1.730, 0.073, 0.092, 0.009), (1.755, 0.060, 0.077, 0.010),
    (1.772, 0.040, 0.052, 0.010), (1.781, 0.015, 0.020, 0.010),
]


def head_front(x, z, off=0.0):
    return front_of(HEAD, x, z, off)


def head_point(a, z, scale=1.0, grow=0.0):
    rx, ry, yc = interp(HEAD, z)
    return Vector(((rx * scale + grow) * math.cos(a), yc + (ry * scale + grow) * math.sin(a), z))


HEAD_C = Vector((0, 0.012, 1.66))


# ---------------------------------------------------------------------------------------------- body (always shown)
def part_body():
    B.begin("body")
    # neck
    B.loft([((0, 0.012, 1.440), (0.050, 0, 0), (0, 0.050, 0), SKIN, W(chest=0.4, neck=0.6)),
            ((0, 0.012, 1.500), (0.048, 0, 0), (0, 0.049, 0), SKIN, W(neck=1)),
            ((0, 0.010, 1.570), (0.046, 0, 0), (0, 0.048, 0), SKIN, W(neck=0.4, head=0.6))], 10)
    # head
    B.loft([((0, yc, z), (rx, 0, 0), (0, ry, 0), SKIN, W(head=1) if z > 1.56 else W(head=0.8, neck=0.2)) for z, rx, ry, yc in HEAD], 16)
    # face: eyes, brows, ears, nose, mouth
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
    # hands
    HAND = [  # z, half-width (front-back), half-thickness (sideways), inward x shift, forward y shift
        (0.900, 0.036, 0.028, 0.000, 0.000), (0.872, 0.043, 0.029, 0.000, -0.002), (0.838, 0.053, 0.031, -0.002, -0.004),
        (0.800, 0.054, 0.029, -0.004, -0.006), (0.768, 0.048, 0.023, -0.007, -0.008), (0.738, 0.041, 0.018, -0.011, -0.010),
        (0.722, 0.028, 0.013, -0.013, -0.011),
    ]
    for s, sx in (("L", 1), ("R", -1)):
        hd, fa = f"hand_{s}", f"forearm_{s}"
        rings = []
        for i, (z, hw, ht, dx, dy) in enumerate(HAND):
            t = (0.900 - z) / (0.900 - 0.722)
            c = (sx * (0.255 + 0.008 * t + dx), 0.002 + dy, z)
            rings.append((c, (sx * ht, 0, 0), (0, hw, 0), SKIN, W(**{hd: 0.5, fa: 0.5}) if i == 0 else W(**{hd: 1})))
        B.loft(rings, 8)
        B.tube([(sx * 0.250, -0.030, 0.858), (sx * 0.246, -0.052, 0.822), (sx * 0.240, -0.060, 0.795)],
               [0.013, 0.011, 0.009], 6, SKIN, W(**{hd: 1}), ref=(1, 0, 0))
    # sneakers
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
        xc = sx * 0.100
        B.loft([((xc, y, zc), (hw, 0, 0), (0, 0, hh), SHOE, foot_w(s, y)) for y, zc, hw, hh in SHOE_RINGS], 12, start_angle=0.0)
        B.loft([((xc, y, 0.012), (hw, 0, 0), (0, 0, 0.012), SOLE, foot_w(s, y)) for y, hw in SOLE_RINGS], 10, start_angle=0.0)
        B.box((xc, 0.080, 0.098), (0.012, 0.006, 0.022), ACCENT, foot_w(s, 0.08), rot=Matrix.Rotation(math.radians(-12), 3, "X"))
        B.box((xc, -0.040, 0.101), (0.020, 0.040, 0.006), LACE, foot_w(s, -0.04), rot=Matrix.Rotation(math.radians(14), 3, "X"))


# ---------------------------------------------------------------------------------------------- tops
def wordmark(text, size, z_mid, spacing=1.0, rows=TORSO, colour=WORD, x_mid=0.0, off=0.004):
    """Real font glyphs (Blender's built-in font), flat letters wrapped onto the chest."""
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
        x, zt = x_mid + v.co.x, v.co.y
        z = z_mid + zt
        vmap.append(B.vert((x, front_of(rows, x, z, off), z), colour, W(chest=0.6, spine=0.4) if z < 1.24 else W(chest=1)))
    for p in me.polygons:
        f = B.face([vmap[i] for i in p.vertices], False)
        if f:
            B.flat_faces.append(f)
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)


def part_hoodie():
    B.begin("top_hoodie")
    torso_loft(TORSO, [RIB, RIB, HOODIE] + [HOODIE] * 8)

    # kangaroo pocket: a shallow slab on the belly, trapezoid with slanted side openings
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
    for f_, b_ in ((rows_f[0], rows_b[0]), (rows_f[-1], rows_b[-1])):
        for i in range(nu):
            B.flat_faces.append(B.face([f_[i], b_[i], b_[i + 1], f_[i + 1]], False))
    for i in (0, nu):
        for j in range(nv):
            B.flat_faces.append(B.face([rows_f[j][i], rows_f[j + 1][i], rows_b[j + 1][i], rows_b[j][i]], False))

    # hood, lying down around the back of the neck: a tube along an arc
    hood_path, hood_r = [], []
    for i in range(9):
        b = math.radians(10 + 160 * i / 8)
        sb = math.sin(b)
        hood_path.append((0.108 * math.cos(b), 0.020 + 0.090 * sb, 1.462 + 0.018 * sb))
        hood_r.append((0.024 + 0.030 * sb, 0.030 + 0.016 * sb))
    B.tube(hood_path, hood_r, 8, HOODIE, W(chest=0.75, neck=0.25), ref=(0, 0, 1))
    for i in range(8):  # hood opening (darker lining strip on top of the roll)
        b0, b1 = math.radians(18 + 144 * i / 8), math.radians(18 + 144 * (i + 1) / 8)
        pts = []
        for b in (b0, b1):
            sb = math.sin(b)
            r = 0.024 + 0.030 * sb
            cx, cy, cz = 0.108 * math.cos(b), 0.020 + 0.090 * sb, 1.462 + 0.018 * sb
            up = 0.030 + 0.016 * sb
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
    wordmark("CMU", 0.105, 1.258, 1.05)
    wordmark("CARNEGIE MELLON", 0.026, 1.318, 1.1)
    for s, sx in (("L", 1), ("R", -1)):
        sleeve(s, sx, range(10), 1.0, [HOODIE] * 8 + [RIB, RIB])


# t-shirt: slimmer, hem at the hip, crew collar
TEE_BODY = [(1.000, 0.169, 0.112, 0.006), (1.100, 0.156, 0.103, 0.008), (1.200, 0.160, 0.107, 0.007), (1.290, 0.166, 0.111, 0.005),
            (1.355, 0.164, 0.108, 0.007), (1.400, 0.149, 0.098, 0.010), (1.440, 0.114, 0.083, 0.012)]
TEE = [(0.862, 0.182, 0.122, 0.006), (0.878, 0.181, 0.121, 0.006), (0.879, 0.181, 0.121, 0.006)] + TEE_BODY + [
    (1.462, 0.078, 0.068, 0.013), (1.470, 0.062, 0.060, 0.013)]


def collar_ring(z, rx, ry, yc, colour, tube=0.010, sides=6, n=16):
    B.ring_tube((0, yc, z), (rx, ry), tube, colour, W(chest=0.7, neck=0.3), n=n, sides=sides, normal_axis="Z", squash=0.8)


def part_tee():
    B.begin("top_tee")
    torso_loft(TEE, [RIB, RIB] + [HOODIE] * 10)
    collar_ring(1.464, 0.072, 0.066, 0.013, RIB, tube=0.008)
    for s, sx in (("L", 1), ("R", -1)):
        ts = [0.0, 1.0, 2.0, 3.0, 3.55, 3.6]
        sleeve(s, sx, ts, lambda t: 1.0 + 0.14 * max(0.0, t - 2.2) / 1.4, [HOODIE] * 5 + [RIB])
        bare_arm(s, sx, 3.2)


def part_crewneck():
    B.begin("top_crewneck")
    rows = TORSO[:6] + [(1.295, 0.171, 0.116, 0.005), (1.296, 0.171, 0.116, 0.005), (1.322, 0.170, 0.114, 0.006),
                        (1.323, 0.170, 0.114, 0.006)] + TORSO[7:]
    cols = [RIB, RIB, HOODIE, HOODIE, HOODIE, HOODIE, HOODIE, WORD, WORD, HOODIE, HOODIE, HOODIE, HOODIE, HOODIE]
    torso_loft(rows, cols)
    collar_ring(1.466, 0.080, 0.070, 0.014, RIB, tube=0.012)
    for s, sx in (("L", 1), ("R", -1)):
        sleeve(s, sx, range(10), 1.0, [HOODIE] * 8 + [RIB, RIB])


def part_jacket():
    B.begin("top_jacket")
    rows = scaled_rows(TORSO, grow=0.008)
    rows[-1] = (1.478, 0.084, 0.076, 0.014)
    torso_loft(rows, [WORD, WORD, HOODIE] + [HOODIE] * 8)
    # stand collar in the accent
    B.loft([((0, 0.013, 1.455), (0.090, 0, 0), (0, 0.080, 0), WORD, W(chest=0.6, neck=0.4)),
            ((0, 0.013, 1.505), (0.070, 0, 0), (0, 0.066, 0), WORD, W(chest=0.3, neck=0.7)),
            ((0, 0.013, 1.507), (0.064, 0, 0), (0, 0.060, 0), WORD, W(chest=0.3, neck=0.7))], 14, cap0=False, cap1=False)
    # zip down the front
    zs = [0.86, 0.95, 1.05, 1.15, 1.25, 1.35, 1.43, 1.47]
    B.tube([(0, front_of(rows, 0, z, 0.002), z) for z in zs], [(0.006, 0.003)] * len(zs), 4, METAL,
           [torso_w(z) for z in zs], ref=(0, 1, 0))
    # welt pockets and a chest patch
    for sx in (1, -1):
        x, z = sx * 0.105, 1.00
        B.box((x, front_of(rows, x, z, 0.002), z), (0.004, 0.003, 0.045), SEAM, W(hips=0.6, spine=0.4),
              rot=Matrix.Rotation(math.radians(-sx * 18), 3, "Y"))
    x = 0.075
    B.box((x, front_of(rows, x, 1.32, 0.002), 1.32), (0.026, 0.003, 0.022), WORD, W(chest=1))
    for s, sx in (("L", 1), ("R", -1)):
        sleeve(s, sx, range(10), 1.0, [HOODIE] * 8 + [WORD, WORD], grow=0.008)


SHIRT = [(0.836, 0.186, 0.124, 0.006), (0.838, 0.186, 0.124, 0.006)] + TEE_BODY + [(1.462, 0.080, 0.070, 0.013), (1.470, 0.064, 0.062, 0.013)]


def part_button_up():
    B.begin("top_button-up")
    torso_loft(SHIRT, [ROLL, HOODIE] + [HOODIE] * 9)
    # collar band and the two points lying on the chest
    B.loft([((0, 0.013, 1.452), (0.078, 0, 0), (0, 0.072, 0), HOODIE, W(chest=0.6, neck=0.4)),
            ((0, 0.013, 1.492), (0.060, 0, 0), (0, 0.059, 0), HOODIE, W(chest=0.3, neck=0.7)),
            ((0, 0.013, 1.494), (0.055, 0, 0), (0, 0.054, 0), HOODIE, W(chest=0.3, neck=0.7))], 14, cap0=False, cap1=False)
    for sx in (1, -1):
        a = (sx * 0.010, front_of(SHIRT, 0.010, 1.462, 0.006), 1.468)
        b = (sx * 0.050, front_of(SHIRT, 0.050, 1.418, 0.004), 1.418)
        c = (sx * 0.064, front_of(SHIRT, 0.064, 1.452, 0.004), 1.458)
        d = (sx * 0.040, front_of(SHIRT, 0.040, 1.478, 0.004) - 0.006, 1.482)
        slab([a, b, c, d], (0, 0.003, 0), PLACKET, W(chest=0.8, neck=0.2))
    # placket and buttons
    zs = [0.85, 0.95, 1.05, 1.15, 1.25, 1.35, 1.43]
    B.tube([(0, front_of(SHIRT, 0, z, 0.001), z) for z in zs], [(0.013, 0.0025)] * len(zs), 4, PLACKET,
           [torso_w(z) for z in zs], ref=(0, 1, 0))
    for z in (0.90, 1.02, 1.14, 1.26, 1.38):
        B.box((0, front_of(SHIRT, 0, z, 0.004), z), (0.005, 0.002, 0.005), WORD, torso_w(z))
    # chest pocket (the wearer's left)
    x = 0.072
    B.box((x, front_of(SHIRT, x, 1.30, 0.002), 1.30), (0.030, 0.003, 0.034), PLACKET, W(chest=1))
    # sleeves rolled to above the elbow, bare forearms
    for s, sx in (("L", 1), ("R", -1)):
        sleeve(s, sx, [0.0, 1.0, 2.0, 3.0, 4.0, 4.3], 1.0, [HOODIE] * 6)
        sleeve(s, sx, [4.1, 4.15, 4.55, 4.6], lambda t: 1.18 if 4.12 < t < 4.58 else 1.06, [ROLL] * 4)
        bare_arm(s, sx, 4.2)


# ---------------------------------------------------------------------------------------------- bottoms
def part_jeans():
    B.begin("bottom_jeans")
    pelvis(DENIM)
    for s, sx in (("L", 1), ("R", -1)):
        zs = LEG_Z
        leg_tube(s, sx, zs, 1.0, [DENIM] * 9 + [DENIM_D, DENIM_D])


def part_chinos():
    B.begin("bottom_chinos")
    pelvis(DENIM, 0.98)
    for s, sx in (("L", 1), ("R", -1)):
        zs = LEG_Z[:8] + [0.152, 0.151, 0.112, 0.080]
        rk = lambda z: (0.97 if z > 0.6 else 0.93) * (1.07 if z < 0.1515 else 1.0)  # noqa: E731
        leg_tube(s, sx, zs, rk, [DENIM] * 9 + [DENIM_D] * 3)


def part_shorts():
    B.begin("bottom_shorts")
    pelvis(DENIM)
    for s, sx in (("L", 1), ("R", -1)):
        zs = [0.950, 0.880, 0.740, 0.600, 0.560, 0.559]
        leg_tube(s, sx, zs, lambda z: 1.0 + 0.10 * smooth(0.74, 0.56, z), [DENIM] * 4 + [DENIM_D, DENIM_D], cap1=False)
        bare_leg(s, sx, 0.62)
        # ankle socks peeking out of the shoes
        leg_tube(s, sx, [0.150, 0.120, 0.090], lambda z: 0.90, [SOCK] * 3, sides=10)


def flare_w(co, z_top, z_hem, share=0.95):
    """Skirt weights: hips at the waist, the thigh of that side from the upper thigh down (both halves at the centre
    line), so a striding thigh carries the cloth in front of it instead of poking through."""
    t = smooth(z_top - 0.13, z_top - 0.33, co.z) * share
    u = max(-1.0, min(1.0, co.x / 0.10))
    wl = 0.5 + 0.5 * u
    out = {"hips": 1 - t}
    if t * wl > 1e-4:
        out["thigh_L"] = t * wl
    if t * (1 - wl) > 1e-4:
        out["thigh_R"] = t * (1 - wl)
    return out


def part_skirt():
    B.begin("bottom_skirt")
    z_top, z_hem = 1.000, 0.530
    rows = [(1.000, 0.140, 0.092, 0.006), (0.930, 0.160, 0.100, 0.006), (0.800, 0.178, 0.124, 0.004),
            (0.660, 0.196, 0.150, 0.000), (0.560, 0.208, 0.162, -0.002), (0.559, 0.208, 0.162, -0.002), (0.530, 0.212, 0.166, -0.002)]
    cols = [DENIM] * 5 + [DENIM_D, DENIM_D]
    w = lambda co: flare_w(co, z_top, z_hem)  # noqa: E731
    rings = [((0, yc, z), (rx, 0, 0), (0, ry, 0), col, w) for (z, rx, ry, yc), col in zip(rows, cols)]
    rings.append(((0, -0.002, 0.534), (0.204, 0, 0), (0, 0.158, 0), DENIM_D, w))  # hem turned in: a visible inside edge
    B.loft(rings, 20, cap0=True, cap1=False)
    for s, sx in (("L", 1), ("R", -1)):
        bare_leg(s, sx, 0.70)


def part_kilt():
    """A knee-length wrap kilt in tartan: a flat apron in front, knife pleats round the sides and back; the outer
    apron overlaps the under apron at the wearer's right front (its fringed edge and a kilt pin). Weighted like the
    skirt (toward each thigh at the hem) so a striding knee stays under the cloth. Knee hose with flashes."""
    B.begin("bottom_kilt")
    z_top, z_hem = 1.000, 0.470
    rows = [(1.000, 0.140, 0.094, 0.006), (0.930, 0.156, 0.102, 0.006), (0.800, 0.178, 0.126, 0.004),
            (0.660, 0.196, 0.148, 0.000), (0.520, 0.206, 0.160, -0.002), (0.470, 0.209, 0.163, -0.002)]
    w = lambda co: flare_w(co, z_top, z_hem)  # noqa: E731
    R_U = 0.20  # m of tartan per radian round the kilt (u)
    n = 60  # 3 samples per knife pleat: 20 pleats round (the flat apron in front has none)
    a_start = -math.pi / 2 - 0.45  # the outer apron's edge: the wearer's right front (x < 0)
    span = 2 * math.pi + 0.35       # the apron overlaps the under apron by 0.35 rad
    loops_out, loops_in = [], []
    for z, rx, ry, yc in rows:
        depth = 0.004 + 0.012 * smooth(1.0, 0.5, z)
        lo = []
        for k in range(n + 1):
            f = k / n
            a = a_start + span * f
            ang = a % (2 * math.pi)  # 3pi/2 = front (-y)
            front = math.cos(ang - 1.5 * math.pi)  # 1 at the front centre
            pleated = smooth(0.55, 0.25, front)    # the apron (front) is flat
            saw = (k % 3) / 2  # knife pleats: a slow rise and a sharp drop
            r_off = depth * pleated * (saw - 0.5) + 0.007 * (1 - smooth(0.045, 0.06, f))  # the outer apron overlaps
            p = Vector(((rx + r_off) * math.cos(a), yc + (ry + r_off) * math.sin(a), z))
            B.tartan_u = lambda co, a=a: a * R_U
            lo.append(B.vert(p, TARTAN, w))
        loops_out.append(lo)
    B.grid(loops_out, closed=False)
    # inside of the hem (a turned edge) and of the overlap edge, so the cloth has a visible thickness
    hem = []
    z, rx, ry, yc = rows[-1]
    for k in range(n + 1):
        a = a_start + span * k / n
        B.tartan_u = lambda co, a=a: a * R_U
        hem.append(B.vert(((rx - 0.008) * math.cos(a), yc + (ry - 0.008) * math.sin(a), z + 0.025), TARTAN, w))
    B.grid([loops_out[-1], hem], closed=False)
    B.tartan_u = None
    # fringe strip and kilt pin on the apron's edge
    edge = [lo[0].co.copy() for lo in loops_out]
    fr = [e + Vector((e.x, e.y, 0)).normalized() * 0.002 for e in edge]
    B.tube(fr, [0.0028] * len(fr), 4, TIE, w, ref=(0, 1, 0))
    pin = edge[-2] * 0.6 + edge[-1] * 0.4
    B.box((pin.x + 0.012, pin.y - 0.006, pin.z + 0.02), (0.004, 0.003, 0.03), METAL, w)
    # legs: bare knees between the hem and the hose
    for s, sx in (("L", 1), ("R", -1)):
        bare_leg(s, sx, 0.66)
        zs = [0.405, 0.404, 0.360, 0.359, 0.300, 0.180, 0.120, 0.085]
        leg_tube(s, sx, zs, lambda z: 0.97 if 0.358 < z < 0.406 else 0.90, [SOCK_D] * 3 + [SOCK] * 5, sides=10, cap0=True)
        # flashes: two red tabs under the turn-down on the outside of each leg
        x, y, rx, ry = leg_at(0.36)
        for dy in (-0.012, 0.012):
            B.box((sx * (x + rx * 0.97), y + dy, 0.335), (0.002, 0.006, 0.03), FLASH, wtable(leg_wt(s), 0.34))


# ---------------------------------------------------------------------------------------------- hair
def hairline_short(a):
    s = math.sin(a)  # -1 front, +1 back
    side = 1.655
    fringe = -0.016 * max(0.0, math.cos(a)) * max(0.0, -s)  # swept to the character's left
    return side + (1.714 - side) * max(0.0, -s) ** 1.3 + (1.578 - side) * max(0.0, s) ** 1.1 + fringe


def hairline_tight(a):
    s = math.sin(a)
    side = 1.660
    return side + (1.722 - side) * max(0.0, -s) ** 1.3 + (1.585 - side) * max(0.0, s) ** 1.1


def hair_shell(crown, scale, grow, hairline, ts=(0.10, 0.22, 0.36, 0.52, 0.68, 0.84, 1.0), sides=18, colour=HAIR, tousle=0.004):
    """A shell over the crown down to a hairline (low at the nape, above the ears, a fringe at the front); an inner
    lip closes the edge against the scalp. grow(t): offset from the scaled head (t 0 crown .. 1 hairline)."""
    loops = []
    top_v = B.vert((0, 0.010, crown), colour, W(head=1))
    for t in ts:
        loop = []
        for k in range(sides):
            a = -math.pi / 2 + 2 * math.pi * k / sides
            hl = hairline(a)
            z = crown - (crown - hl) * (1 - math.cos(t * math.pi / 2))
            zz = min(z, 1.779)
            p = head_point(a, zz, scale, grow(t))
            if z > zz:  # above the head profile: pull in toward the crown
                f = (crown - z) / (crown - 1.779)
                p = Vector((p.x * f, 0.010 + (p.y - 0.010) * f, z))
            p.z += tousle * math.sin(3 * a + 1.3) * (1 - t)
            loop.append(B.vert(p, colour, W(head=1)))
        loops.append(loop)
    for k in range(sides):
        B.face([top_v, loops[0][k], loops[0][(k + 1) % sides]])
    B.grid(loops, True)
    lip = []
    for k in range(sides):
        a = -math.pi / 2 + 2 * math.pi * k / sides
        lip.append(B.vert(head_point(a, hairline(a) + 0.006, 0.985), colour, W(head=1)))
    B.grid([loops[-1], lip], True)


def dome(c, R, rim, rings, sides, colour, weights=None, bump=None, lip=0.985, lip_colour=None, close_lip=True):
    """A spheroid cap (centre c, radii R) cut at a rim line z = rim(a), from the top down; bump(a, t) pushes points
    out (curls). The rim closes with a lip in toward the scalp. Returns the rim loop."""
    c = Vector(c)
    weights = weights or W(head=1)
    top = B.vert(c + Vector((0, 0, R[2])), colour, weights)
    loops = []
    for i in range(1, rings + 1):
        t = i / rings
        loop = []
        for k in range(sides):
            a = -math.pi / 2 + 2 * math.pi * k / sides
            zr = rim(a)
            cmax = max(-0.95, min(0.95, (zr - c.z) / R[2]))
            phi = math.acos(cmax) * t
            d = Vector((math.sin(phi) * math.cos(a), math.sin(phi) * math.sin(a), math.cos(phi)))
            p = c + Vector((d.x * R[0], d.y * R[1], d.z * R[2]))
            if bump:
                p += Vector((d.x, d.y, d.z * 0.6)) * bump(a, t)
            loop.append(B.vert(p, colour, weights))
        loops.append(loop)
    for k in range(sides):
        B.face([top, loops[0][k], loops[0][(k + 1) % sides]])
    B.grid(loops, True)
    if close_lip:
        lp = []
        for k in range(sides):
            a = -math.pi / 2 + 2 * math.pi * k / sides
            lp.append(B.vert(head_point(a, min(rim(a) + 0.006, 1.77), lip), lip_colour or colour, weights))
        B.grid([loops[-1], lp], True)
    return loops[-1]


def part_hair_short():
    B.begin("hair_short")
    hair_shell(1.800, 1.07, lambda t: 0.006 + 0.016 * (1 - t) ** 2, hairline_short)


def part_hair_buzz():
    B.begin("hair_buzz")
    hl = lambda a: hairline_tight(a) + 0.006  # noqa: E731
    hair_shell(1.788, 1.0, lambda t: 0.0065, hl, ts=(0.12, 0.26, 0.42, 0.58, 0.72, 0.86, 1.0), sides=16, colour=HAIR_D, tousle=0.0)


def part_hair_long():
    B.begin("hair_long")
    hair_shell(1.802, 1.07, lambda t: 0.008 + 0.016 * (1 - t) ** 2, hairline_short)
    # the fall: a thick C-shaped curtain round the sides and back to the shoulders, open at the face
    a0, a1 = -math.pi / 2 + 0.78, 1.5 * math.pi - 0.78
    n, thick = 16, 0.016
    z_top = 1.70

    def z_bot(a):
        return 1.45 - 0.085 * max(0.0, math.sin(a)) ** 0.7

    def hair_w(z):
        return wtable([(1.40, W(chest=0.55, neck=0.45)), (1.50, W(head=0.5, neck=0.5)), (1.58, W(head=1))], z)

    loops = []
    for j in range(6):
        s = j / 5
        loop_o, loop_i = [], []
        for k in range(n):
            a = a0 + (a1 - a0) * k / (n - 1)
            z = z_top + (z_bot(a) - z_top) * s
            zh = max(z, 1.60)
            p = head_point(a, zh, 1.07, 0.012 + 0.004 * s)
            out = Vector((math.cos(a), math.sin(a), 0))
            fl = 0.05 * smooth(1.60, 1.38, z) + 0.022 * max(0.0, math.sin(a)) * smooth(1.62, 1.40, z)
            po = Vector((p.x, p.y, z)) + out * fl
            pi = po - out * thick
            loop_o.append(B.vert(po, HAIR, hair_w(z)))
            loop_i.append(B.vert(pi, HAIR_D, hair_w(z)))
        loops.append(loop_o + loop_i[::-1])
    B.grid(loops, True)
    f = B.face(loops[-1][::-1])  # the cut ends at the bottom
    if f:
        B.flat_faces.append(f)


def part_hair_ponytail():
    B.begin("hair_ponytail")
    hair_shell(1.795, 1.03, lambda t: 0.004 + 0.008 * (1 - t) ** 2, hairline_tight)
    path = [(0, 0.098, 1.705), (0, 0.128, 1.672), (0, 0.150, 1.600), (0, 0.148, 1.520), (0, 0.136, 1.450), (0, 0.128, 1.420)]
    radii = [0.022, 0.030, 0.028, 0.022, 0.012, 0.004]
    ws = [W(head=1), W(head=1), W(head=0.7, neck=0.3), W(head=0.35, neck=0.65), W(neck=0.6, chest=0.4), W(neck=0.5, chest=0.5)]
    B.tube(path, radii, 8, HAIR, ws, ref=(1, 0, 0))
    B.tube([(0, 0.096, 1.712), (0, 0.112, 1.694)], [0.017, 0.017], 8, TIE, W(head=1), ref=(1, 0, 0))


def part_hair_curly():
    B.begin("hair_curly")

    def rim(a):
        s = math.sin(a)
        side = 1.630
        return side + (1.728 - side) * max(0.0, -s) ** 1.4 + (1.575 - side) * max(0.0, s) ** 1.1

    def bump(a, t):
        return 0.010 * (0.55 + 0.45 * math.sin(7 * a + 2.1) * math.sin(9 * t * math.pi + 0.7 * a)) * (0.4 + 0.6 * math.sin(t * math.pi * 0.9 + 0.3))

    dome((0, 0.030, 1.700), (0.138, 0.152, 0.175), rim, 9, 24, HAIR, bump=bump, lip_colour=HAIR_D)


def part_hair_bun():
    B.begin("hair_bun")
    hair_shell(1.792, 1.02, lambda t: 0.004 + 0.006 * (1 - t) ** 2, hairline_tight)
    B.ellipsoid((0, 0.050, 1.815), (0.050, 0.048, 0.042), HAIR, W(head=1), rings=6, sides=12)
    B.ring_tube((0, 0.040, 1.785), (0.036, 0.034), 0.007, TIE, W(head=1), n=12, sides=4, normal_axis="Z")


# ---------------------------------------------------------------------------------------------- hats
BIG = Vector((1.45, 1.45, 1.36))  # the roomy hats (over curls or a bun): scaled about HEAD_C, set back a little


def big_xform(co):
    d = co - HEAD_C
    return HEAD_C + Vector((d.x * BIG.x, d.y * BIG.y + 0.018, d.z * BIG.z))


def part_beanie(name, big=False):
    B.begin(name)
    if big:
        B.xform = big_xform

    def rim(a):
        s = math.sin(a)
        side = 1.652
        return side + (1.712 - side) * max(0.0, -s) ** 1.3 + (1.602 - side) * max(0.0, s) ** 1.1

    c, R = (0, 0.014, 1.655), (0.104, 0.122, 0.192)
    dome(c, R, rim, 7, 18, HAT, lip=0.97, lip_colour=HAT_UNDER)
    # folded cuff: a band round the rim, standing proud
    loops = []
    for h, grow, col in ((-0.002, 0.004, HAT_D), (0.0, 0.009, HAT_D), (0.044, 0.008, HAT_D), (0.047, 0.002, HAT_D)):
        loop = []
        for k in range(18):
            a = -math.pi / 2 + 2 * math.pi * k / 18
            z = rim(a) + h
            cz = max(-0.95, min(0.95, (z - c[2]) / R[2]))
            sp = math.sqrt(1 - cz * cz)
            p = Vector((c[0] + (R[0] * sp + grow) * math.cos(a), c[1] + (R[1] * sp + grow) * math.sin(a), z))
            loop.append(B.vert(p, col, W(head=1)))
        loops.append(loop)
    B.grid(loops, True)
    B.ellipsoid((0, 0.016, c[2] + R[2] + 0.018), (0.030, 0.030, 0.026), HAT_D, W(head=1), rings=5, sides=8)


def part_cap(name, big=False):
    B.begin(name)
    if big:
        B.xform = big_xform

    def rim(a):
        s = math.sin(a)
        side = 1.690
        return side + (1.728 - side) * max(0.0, -s) ** 1.3 + (1.650 - side) * max(0.0, s) ** 1.1

    c, R = (0, 0.012, 1.662), (0.098, 0.116, 0.168)
    dome(c, R, rim, 6, 18, HAT, lip=0.97, lip_colour=HAT_UNDER)
    B.ellipsoid((0, 0.012, c[2] + R[2] + 0.002), (0.012, 0.012, 0.006), HAT_D, W(head=1), rings=3, sides=6)
    # brim: a curved slab out the front, slightly down
    n = 9
    top_in, top_out, bot_in, bot_out = [], [], [], []
    for k in range(n):
        a = -math.pi / 2 + (k / (n - 1) - 0.5) * 2 * 0.95
        z = rim(a)
        cz = max(-0.95, min(0.95, (z - c[2]) / R[2]))
        sp = math.sqrt(1 - cz * cz)
        pin = Vector((c[0] + R[0] * sp * math.cos(a), c[1] + R[1] * sp * math.sin(a), z))
        out = Vector((math.cos(a) * 0.8, math.sin(a), 0)).normalized()
        reach = 0.070 * math.cos((k / (n - 1) - 0.5) * 2.2)
        pout = pin + out * (0.012 + reach) + Vector((0, 0, -0.016 - 0.006 * (1 - abs(k / (n - 1) - 0.5) * 2)))
        top_in.append(B.vert(pin + Vector((0, 0, 0.003)), HAT, W(head=1)))
        top_out.append(B.vert(pout + Vector((0, 0, 0.003)), HAT, W(head=1)))
        bot_in.append(B.vert(pin - Vector((0, 0, 0.003)), HAT_UNDER, W(head=1)))
        bot_out.append(B.vert(pout - Vector((0, 0, 0.003)), HAT_UNDER, W(head=1)))
    B.grid([top_in, top_out], closed=False)
    B.grid([bot_out, bot_in], closed=False)
    B.grid([top_out, bot_out], closed=False)
    B.grid([bot_in, top_in], closed=False)
    for ends in ((0, ), (n - 1, )):
        k = ends[0]
        f = B.face([top_in[k], top_out[k], bot_out[k], bot_in[k]] if k == 0 else [bot_in[k], bot_out[k], top_out[k], top_in[k]], False)
        if f:
            B.flat_faces.append(f)


# ---------------------------------------------------------------------------------------------- pagh / dastar
# Sikh turbans, tied over the hair in a joora (a knot on the crown), which hides all of it.
#  Patiala Shahi pagh: the layers (larr) are built up on both sides and cross at the front, where they make the
#  nok, a point at the middle of the forehead over the fifty (the under-band, a thin strip under the front edge);
#  from the nok the edge rises a little to the temples, then runs down over the ear tops (the lobes show) to the
#  back of the head, low above the nape. Round from the front and the sides, a flat back, the crown fully covered.
#  The layers follow the edge, so on the sides they run diagonally, low at the back and high at the front.
#  Dumalla: a rounder, taller wrap, the layers going round almost level, the edge straight across the forehead.
def angle_from_front(a):
    """0 at the front (-y), pi at the back, for the ring angle a (front = -pi/2)."""
    return abs((a + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi)


PAGH_STYLES = {
    # edge heights: nok (front centre), temple (and where), ear (side), back; shoulder (top of the layers) front / back,
    # crown top; the oval at the widest: half-width, front and back reach, centre y; super-ellipse exponents front /
    # back (higher = flatter); the front crease; layers
    # edge: down to the ear tops by ear_d (angle from the front), level over them, down to the back; fan: how much
    # the layers crowd into the nok at the front (chevrons); back_grow: the cloth's thickness at the nape
    "pagh": dict(nok=1.706, temple=1.713, temple_d=0.45, ear=1.650, ear_d=1.22, back=1.586, sh_f=1.806, sh_b=1.792,
                 top=1.828, X=0.121, Yf=0.130, Yb=0.112, yc=0.014, nf=2.2, nb=3.4, crease=0.05, larr=7, lip=0.0036,
                 flare=1.0, fan=1.3, back_grow=0.016, cap_r=0.75, cap_z=0.8),
    "dumalla": dict(nok=1.716, temple=1.718, temple_d=0.60, ear=1.640, ear_d=1.32, back=1.590, sh_f=1.812, sh_b=1.806,
                    top=1.912, X=0.124, Yf=0.130, Yb=0.124, yc=0.014, nf=2.1, nb=2.4, crease=0.012, larr=8, lip=0.0032,
                    flare=0.62, fan=0.25, back_grow=0.012, cap_r=1.0, cap_z=1.0),
}


def pagh_rim(a, st):
    """The lower edge's height at ring angle a."""
    d = angle_from_front(a)
    if d <= st["temple_d"]:
        return st["nok"] + (st["temple"] - st["nok"]) * math.sin(d / st["temple_d"] * math.pi / 2)
    if d <= math.pi / 2:
        return st["temple"] + (st["ear"] - st["temple"]) * smooth(st["temple_d"], st["ear_d"], d)
    return st["ear"] + (st["back"] - st["ear"]) * smooth(math.pi / 2, math.pi, d)


def pagh_oval(a, st, k=1.0):
    """The turban's widest outline at ring angle a (a super-ellipse, flatter at the back, creased at the nok)."""
    c, s = math.cos(a), math.sin(a)
    n = st["nf"] if s < 0 else st["nb"]
    e = 2.0 / n
    x = st["X"] * math.copysign(abs(c) ** e, c)
    y = (st["Yf"] if s < 0 else st["Yb"]) * math.copysign(abs(s) ** e, s)
    d = angle_from_front(a)
    ridge = 1 + st["crease"] * max(0.0, 1 - d / 0.40) ** 2  # the layers meet at the front in a crease
    return Vector((x * k * ridge, st["yc"] + y * k * ridge))


def ear_bulge(a):
    """Extra room over the ear tops (the cloth goes over them)."""
    d = angle_from_front(a)
    return 0.010 * max(0.0, 1 - abs(d - math.pi / 2) / 0.45) ** 1.5


def part_pagh(name, style):
    B.begin(name)
    st = PAGH_STYLES[style]
    sides = 24
    angles = [-math.pi / 2 + 2 * math.pi * k / sides for k in range(sides)]  # k = 0: the front centre (the nok)
    sh = lambda a: st["sh_b"] + (st["sh_f"] - st["sh_b"]) * max(0.0, -math.sin(a))  # noqa: E731

    def wall(a, t, out=0.0):
        z0 = pagh_rim(a, st)
        d = angle_from_front(a)
        fan = 1 + st["fan"] * max(0.0, 1 - d / 0.62) ** 1.5  # the layers crowd into the nok: chevrons at the front
        z = z0 + (sh(a) - z0) * t ** fan
        p0 = head_point(a, z0, 1.0, 0.008 + ear_bulge(a) + st["back_grow"] * smooth(math.pi / 2, math.pi, d))
        pm = pagh_oval(a, st)
        w = math.sin(t * math.pi / 2) ** st["flare"]  # how fast the layers stand out from the head
        x, y = p0.x + (pm.x - p0.x) * w, p0.y + (pm.y - p0.y) * w
        if out:
            r = Vector((x, y - st["yc"]))
            if r.length > 1e-6:
                r = r.normalized() * out
                x, y = x + r.x, y + r.y
        return Vector((x, y, z))

    # the layers: each a band from its lower edge (standing proud: the fold) up to where the next one covers it
    n = st["larr"]
    rows = []
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        rows.append(("edge", [B.vert(wall(a, t0, st["lip"]), PAGH_C, W(head=1)) for a in angles]))
        rows.append(("tuck", [B.vert(wall(a, t1, 0.0), LARR_TUCK, W(head=1)) for a in angles]))
    for (ka, ra), (kb, rb) in zip(rows, rows[1:]):
        ledge = ka == "tuck"  # under the next layer's fold: a small step, hard-edged so the fold reads
        for k in range(sides):
            k2 = (k + 1) % sides
            f = B.face([ra[k], ra[k2], rb[k2], rb[k]], not ledge)
            if f and ledge:
                B.flat_faces.append(f)
    # the crown: rounds over from the top layer to the middle (super-ellipse: a flattish top)
    top_rows = [rows[-1][1]]
    for th in (0.45, 0.88, 1.28):
        cth, sth = math.cos(th), math.sin(th)
        row = []
        for a in angles:
            pm = pagh_oval(a, st, cth ** st["cap_r"])
            zs = sh(a)
            z = zs + (st["top"] - zs) * sth ** st["cap_z"]
            row.append(B.vert((pm.x, pm.y, z), PAGH_C if th < 1.2 else LARR_TUCK, W(head=1)))
        top_rows.append(row)
    B.grid(top_rows, True)
    centre = B.vert((0, st["yc"] - 0.004, st["top"] + 0.002), LARR_TUCK, W(head=1))
    for k in range(sides):
        B.face([top_rows[-1][(k + 1) % sides], top_rows[-1][k], centre])
    # under the edge: a lip in to the head (the eye never sees inside)
    lip = [B.vert(head_point(a, min(pagh_rim(a, st) + 0.010, 1.77), 0.985), HAT_UNDER, W(head=1)) for a in angles]
    B.grid([lip, rows[0][1]], True)  # (rows[0][1]: the first layer's lower edge)
    # the fifty: a thin strip of the under-band below the front edge, temple to temple
    if style == "pagh":
        cols = [a for a in (-math.pi / 2 + 2 * math.pi * k / 48 for k in range(-11, 12))]
        strip = []
        for j, (dz, grow) in enumerate(((0.004, 0.0045), (-0.0035, 0.0040), (-0.0062, 0.0012))):
            row = []
            for a in cols:
                taper = smooth(0.95, 0.70, angle_from_front(a))
                z = pagh_rim(a, st) + (dz if j == 0 else dz * (0.35 + 0.65 * taper))
                row.append(B.vert(head_point(a, z, 1.0, grow), FIFTY, W(head=1)))
            strip.append(row)
        B.grid(strip, closed=False)


def part_hair_pagh():
    """Under a pagh: only the hair it leaves showing, a thin line at the temples, the sideburns, the nape."""
    B.begin("hair_pagh")
    st = PAGH_STYLES["pagh"]
    cols = [-math.pi / 2 + 0.58 + (2 * math.pi - 1.16) * k / 30 for k in range(31)]

    def low(a):
        d = angle_from_front(a)
        rim = pagh_rim(a, st)
        side = [(0.58, rim - 0.004), (1.00, rim - 0.006), (1.16, 1.630), (1.36, 1.624), (1.50, rim - 0.010),
                (1.85, rim - 0.006), (2.25, hairline_short(a)), (math.pi, hairline_short(a))]
        for (d0, z0), (d1, z1) in zip(side, side[1:]):
            if d <= d1:
                return z0 + (z1 - z0) * smooth(d0, d1, d)
        return side[-1][1]

    rows = []
    for j in range(4):
        row = []
        for a in cols:
            z0, z1 = low(a), pagh_rim(a, st) + 0.008
            z, grow = ((z0, 0.0004), (z0 + 0.003, 0.0034), ((z0 + z1) / 2, 0.0036), (z1, 0.0036))[j]
            row.append(B.vert(head_point(a, z, 1.0, grow), HAIR, W(head=1)))
        rows.append(row)
    B.grid(rows, closed=False)


# ---------------------------------------------------------------------------------------------- glasses
def part_glasses(name, shape):
    B.begin(name)
    z = 1.668
    w = W(head=1)
    for sx in (1, -1):
        cx = sx * 0.034
        cy = head_front(cx, z) - 0.013
        if shape == "round":
            B.ring_tube((cx, cy, z), (0.019, 0.019), 0.0024, FRAME, w, n=12, sides=4)
            outer = (sx * 0.054, cy + 0.004, z + 0.002)
        else:
            rw, rh = (0.024, 0.017) if shape == "square" else (0.025, 0.019)
            # a rounded rectangle: a superellipse ring
            pts = []
            for i in range(14):
                a = 2 * math.pi * i / 14
                ca, sa = math.cos(a), math.sin(a)
                pts.append((cx + rw * math.copysign(abs(ca) ** 0.5, ca), cy, z + rh * math.copysign(abs(sa) ** 0.5, sa) - (0.003 if sa < 0 else 0)))
            tube_r = 0.0030 if shape == "square" else 0.0034
            B.tube(pts + [pts[0], pts[1]], [tube_r] * 16, 4, FRAME, w, ref=(0, 1, 0), cap0=False, cap1=False)
            outer = (sx * (abs(cx) + rw + 0.002), cy + 0.004, z + 0.004)
            if shape == "shades":
                slab([(p[0], p[1], p[2]) for p in pts], (0, 0.002, 0), LENS, w)
        # temple arm back to the ear
        B.tube([outer, (sx * 0.083, -0.040, z + 0.004), (sx * 0.087, 0.010, z - 0.004)], [0.0022, 0.0022, 0.0022], 4, FRAME, w,
               ref=(0, 0, 1))
    yb = head_front(0, z + 0.004) - 0.014
    B.tube([(-0.015, yb + 0.002, z + 0.004), (0, yb, z + 0.007), (0.015, yb + 0.002, z + 0.004)], [0.0022] * 3, 4, FRAME, w, ref=(0, 0, 1))


# ---------------------------------------------------------------------------------------------- build every part
part_body()
part_hair_short()
part_hair_buzz()
part_hair_long()
part_hair_ponytail()
part_hair_curly()
part_hair_bun()
part_hoodie()
part_tee()
part_crewneck()
part_jacket()
part_button_up()
part_jeans()
part_chinos()
part_shorts()
part_skirt()
part_kilt()
part_beanie("hat_beanie")
part_beanie("hat_beanie_big", big=True)
part_cap("hat_cap")
part_cap("hat_cap_big", big=True)
part_pagh("hat_pagh", "pagh")
part_pagh("hat_dumalla", "dumalla")
part_hair_pagh()
part_glasses("glasses_round", "round")
part_glasses("glasses_square", "square")
part_glasses("glasses_shades", "shades")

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
body["cm_parts"] = ",".join(PARTS)  # glTF extras: the runtime's part table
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
part_attr = mesh.attributes["_CMPART"].data
part_tris = [0] * len(PARTS)
part_verts = [0] * len(PARTS)
for v in range(len(mesh.vertices)):
    part_verts[int(round(part_attr[v].value))] += 1
for poly in mesh.polygons:
    part_tris[int(round(part_attr[poly.vertices[0]].value))] += len(poly.vertices) - 2
by_part = {p: {"tris": t, "verts": n} for p, t, n in zip(PARTS, part_tris, part_verts)}


def combo_tris(parts):
    return sum(by_part[p]["tris"] for p in parts)


def heaviest(prefix):
    return max((p for p in PARTS if p.startswith(prefix)), key=lambda p: by_part[p]["tris"])


DEFAULT_PARTS = ["body", "hair_short", "top_hoodie", "bottom_jeans"]
# the heaviest real costume: a turban replaces the hair with hair_pagh
_rest = ["body", heaviest("top_"), heaviest("bottom_"), heaviest("glasses_")]
_hairs = [p for p in PARTS if p.startswith("hair_") and p != "hair_pagh"]
_combos = [_rest + [h, c] for h in _hairs for c in ("hat_beanie_big", "hat_cap_big", "hat_beanie", "hat_cap")]
_combos += [_rest + ["hair_pagh", t] for t in ("hat_pagh", "hat_dumalla")]
MAX_PARTS = max(_combos, key=combo_tris)
height = max(v.co.z for v in mesh.vertices if int(round(part_attr[v.index].value)) in (0, PARTS.index("hair_short")))
stats = {"tris_default": combo_tris(DEFAULT_PARTS), "tris_max": combo_tris(MAX_PARTS), "max_parts": MAX_PARTS,
         "tris_all_parts": sum(part_tris), "verts_all_parts": len(mesh.vertices), "parts": by_part,
         "bones": len(BONE_NAMES), "height_m": round(height, 3), "actions": [a[0] for a in ACTIONS], "materials": 1}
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
        export_all_vertex_colors=False, export_attributes=True, export_normals=True, export_tangents=False,
        export_texcoords=False, export_materials="EXPORT", export_extras=True,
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

    for m in bpy.data.materials:
        m.use_backface_culling = True  # flipped faces show as holes, as in three.js


def variant_object(name, parts, colours=None):
    """A copy of the body mesh with only `parts`; colours (slot -> hex) repaints the slots like the runtime."""
    me = body.data.copy()
    me.name = name
    bm = bmesh.new()
    bm.from_mesh(me)
    lp = bm.verts.layers.float.get("_CMPART")
    ls = bm.verts.layers.float.get("_CMSLOT")
    lh = bm.verts.layers.float.get("_CMSHADE")
    lc = bm.verts.layers.float_color.get("Col")
    keep = {PARTS.index(p) for p in parts}
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if int(round(v[lp])) not in keep], context="VERTS")
    if colours:
        for v in bm.verts:
            slot = int(round(v[ls]))
            if slot == S_TARTAN:
                u, z = v[lh], v.co.z
                band = (int(u * 40) + int(z * 40)) % 3
                v[lc] = (*lin(("#1D2C5A", "#14563A", "#B8141F")[band]), 1)
            elif slot in colours:
                c = lin(colours[slot])
                v[lc] = (*(x * v[lh] for x in c), 1)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.hide_render = True
    bpy.context.scene.collection.objects.link(ob)
    return ob


def copy_character(x, yaw_deg, action=None, frame=1, src=None):
    r = rig.copy()
    r.hide_render = False
    r.animation_data_clear()
    bpy.context.scene.collection.objects.link(r)
    r.location = (x, 0, 0)
    r.rotation_euler = (0, 0, math.radians(yaw_deg))
    b = (src or body).copy()
    b.hide_render = False
    bpy.context.scene.collection.objects.link(b)
    b.parent = r
    if "Armature" not in b.modifiers:
        mod_ = b.modifiers.new("Armature", "ARMATURE")
    b.modifiers["Armature"].object = r
    if action:
        r.animation_data_create()
        r.animation_data.action = bpy.data.actions[action]
        try:
            r.animation_data.action_slot = bpy.data.actions[action].slots[0]
        except (AttributeError, IndexError):
            pass
    return r, frame


def render(path, chars, ortho_scale, size=(1600, 900), back=False, cam_z=1.25):
    sc = bpy.context.scene
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = ortho_scale
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    cx = sum(c[0].location.x for c in chars) / len(chars)
    cam.location = (cx, 12 if back else -12, cam_z)
    cam.rotation_euler = (math.radians(88 if cam_z < 1.5 else 90), 0, math.radians(180) if back else 0)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(Path(path).resolve())
    sc.render.image_settings.file_format = "PNG"
    sc.frame_set(chars[0][1])
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


def clear(chars):
    for r, _ in chars:
        for ch in r.children:
            bpy.data.objects.remove(ch)
        bpy.data.objects.remove(r)


# a line-up for review: (parts, slot colours)
LINEUP = [
    (["body", "hair_short", "top_hoodie", "bottom_jeans"], {}),
    (["body", "hair_buzz", "top_tee", "bottom_shorts"], {1: "#7B4C30", 2: "#16110E", 3: "#2F5FB4", 5: "#B9A27A"}),
    (["body", "hair_long", "top_crewneck", "bottom_skirt", "glasses_round"], {1: "#F2CDB0", 2: "#B08A52", 3: "#2F5B3D", 4: "#F1E6C8", 5: "#222226"}),
    (["body", "hair_ponytail", "top_jacket", "bottom_chinos", "hat_cap"], {1: "#E3B08C", 2: "#7A3519", 3: "#22314F", 5: "#B9A27A", 7: "#C41230"}),
    (["body", "hair_curly", "top_button-up", "bottom_kilt", "hat_beanie_big"], {1: "#55331F", 2: "#16110E", 3: "#ECEBE6", 4: "#2A2A2E", 7: "#2F5B3D"}),
    (["body", "hair_bun", "top_tee", "bottom_jeans", "glasses_shades"], {1: "#A66E48", 2: "#E0559A", 3: "#1F1F23", 5: "#27364F"}),
    (["body", "top_hoodie", "bottom_kilt", "glasses_square"], {1: "#C8946E", 3: "#9B9CA1", 4: "#C41230"}),
    (["body", "hair_short", "top_jacket", "bottom_skirt", "hat_beanie"], {1: "#FBE2CF", 2: "#DCC48E", 3: "#E06A2A", 5: "#7E9DC4", 7: "#1F1F23"}),
]

PAGH_LOOKS = [
    (["body", "hair_pagh", "top_hoodie", "bottom_jeans", "hat_pagh"], {1: "#A66E48", 2: "#16110E", 7: "#F29A1F"}),
    (["body", "hair_pagh", "top_button-up", "bottom_chinos", "hat_pagh", "glasses_square"],
     {1: "#7B4C30", 2: "#16110E", 3: "#ECEBE6", 4: "#2A2A2E", 5: "#B9A27A", 7: "#22314F"}),
    (["body", "hair_pagh", "top_jacket", "bottom_kilt", "hat_pagh", "glasses_round"], {1: "#C8946E", 2: "#3A271B", 3: "#1F1F23", 7: "#6B1A2A"}),
    (["body", "hair_pagh", "top_tee", "bottom_jeans", "hat_dumalla"], {1: "#E3B08C", 2: "#16110E", 3: "#ECEBE6", 7: "#2F5FB4"}),
]

if RENDER_DIR:
    out = Path(RENDER_DIR)
    out.mkdir(parents=True, exist_ok=True)
    render_setup()
    rig.hide_render = True
    body.hide_render = True
    default = variant_object("Default", LINEUP[0][0])
    made = [copy_character(-1.1, 0, src=default), copy_character(0, -90, src=default), copy_character(1.1, 180, src=default)]
    render(out / "turnaround.png", made, 3.6, (1600, 1000))
    clear(made)
    # poses: idle, walk (contact), run (flight), jump, fall, three-quarter view
    poses = []
    for i, (act, fr) in enumerate((("idle", 1), ("walk", 1), ("run", 8), ("jump", 9), ("fall", 6))):
        src = variant_object(f"Pose{i}", *LINEUP[[0, 4, 2, 3, 1][i]])
        r, _ = copy_character(-2.4 + 1.2 * i, -30, act, fr, src=src)
        poses.append((r, fr))
    # each copy shows its own frame: the action as an NLA strip shifted so scene frame 1 shows frame `fr`
    for (r, fr) in poses:
        a = r.animation_data.action
        r.animation_data.action = None
        tr = r.animation_data.nla_tracks.new()
        st = tr.strips.new(a.name, 1 - (fr - 1), a)
        st.extrapolation = "HOLD"
    bpy.context.scene.frame_set(1)
    render(out / "poses.png", [(r, 1) for r, _ in poses], 6.4, (1800, 900))
    clear(poses)
    lineup = []
    for i, (parts, cols) in enumerate(LINEUP):
        src = variant_object(f"Look{i}", parts, cols)
        lineup.append(copy_character(-0.85 * (len(LINEUP) - 1) / 2 + 0.85 * i, 0, src=src))
    render(out / "costumes_front.png", lineup, 7.2, (2000, 1000))
    render(out / "costumes_back.png", lineup, 7.2, (2000, 1000), back=True)
    for r, _ in lineup:
        r.rotation_euler = (0, 0, math.radians(-90))
    render(out / "costumes_side.png", lineup, 7.2, (2000, 1000))
    clear(lineup)
    # the turbans, close: each look front, three-quarter, side, back
    for i, (parts, cols) in enumerate(PAGH_LOOKS):
        src = variant_object(f"Pagh{i}", parts, cols)
        heads = [copy_character(-0.66 + 0.44 * j, yaw, src=src) for j, yaw in enumerate((0, -35, -90, 180))]
        render(out / f"pagh_{i}.png", heads, 1.9, (1600, 560), cam_z=1.70)
        clear(heads)
    full = [copy_character(-1.2 + 0.8 * i, -25, src=variant_object(f"PaghFull{i}", *look)) for i, look in enumerate(PAGH_LOOKS)]
    render(out / "pagh_full.png", full, 4.2, (1600, 1000))
