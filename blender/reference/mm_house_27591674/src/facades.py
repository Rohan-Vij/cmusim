# Margaret Morrison Apartments 131-134 (OSM way/27591674): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mm_house_27591674.blend \
#       --python blender/reference/mm_house_27591674/src/facades.py
# 1. re-execs massing.py (rebuilds MM_HOUSE_27591674_MASSING; no verify / save), 2. rebuilds every other child
# collection of MM_HOUSE_27591674 (facades, entry band, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every wall gets a brick skin OFF proud of its massing face with recessed openings, so the massing stays the
# shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Google 3D obliques, Dec 2026, headings 160 / 200 / 100 (camera 86 m back, tilt 62, zoomed in), plus the massing
#   pass's 8-heading survey. N (courtyard) face: two upper rows of eight small dark recessed windows, nearly every one
#   with a white window A/C unit in its lower part; the entry level is darker, behind the stoops and a tree. Three
#   white Greek letters on the brick just under the 2nd-floor windows over the W stoop (illegible: SIGN_1 is a note).
#   E face: blank brick (heading 200). W face: blank, dark, facing Hamerschlag House (heading 100). S face: hidden by
#   the hillside crowns in every view. Roof: brown membrane, light coping rim, a light T-shaped duct run with three
#   small boxes on it.
#   CMU Housing floor plans "Margaret Morrison Apartments 131 - 134" (entry / 2nd / 3rd level): the courtyard along the
#   N face; two stoops (doors to 131-132 on the E, paired doors to 133 / 134 on the W); low walls and two small
#   rectangles in the ~3 m entry band; a side door on the E face near the S end; two windows per bay on N and S on the
#   upper levels; no windows in the E and W end walls.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +29.0 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "mm_house_27591674", "MM_HOUSE_27591674"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
UW, UE, VS, VN = MS["WALL"]                          # 315.60 / 330.76 / -620.99 / -605.32
Z_ROOF, RIM_TOP = MS["Z_ROOF"], MS["RIM_TOP"]        # 33.41 / 33.85
DUCTS = MS["DUCTS"]

OFF, GW = 0.12, 0.012              # skin plane / glass plane (w, metres outward of the massing wall)
FF = 25.60                         # entry floor (massing NOTES: ~1 m over the courtyard; the E side door is at grade
#                                    where the E grade crosses 25.5-25.6, v ~ -618)
ROWS = {"entry": (26.55, 28.10),   # entry-level living-room windows (sill, head), N face only
        "2nd": (28.85, 30.15),     # 2nd FF ~28.3
        "3rd": (31.55, 32.85)}     # 3rd FF ~31.0, roof 33.41
DOOR_H, TRANSOM = 2.05, 0.45       # door leaf + glass transom: head FF + 2.50 = 28.10 (= the entry window heads)
UP_W, ENTRY_W, DOOR_W = 1.00, 1.50, 0.90
CAP_OUT, CAP_IN, CAP_Z0, CAP_Z1 = 0.20, 0.30, 33.30, RIM_TOP + 0.02   # coping cap over the skins
SKIN_TOP = CAP_Z0 + 0.02

BRICK, CAST, METAL = "MAT_BrickRed", "MAT_CastStone", "MAT_MetalGrey"
GLASS, FRAME, WHITE, CONC = "MAT_GlassDark", "MAT_MullionDark", "MAT_WhiteMetal", "MAT_Concrete"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    """bilinear DEM at world (x, y)"""
    fx, fy = (x - _d["x0"]) / _d["cell"], (y - _d["y0"]) / _d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), _d["nx"] - 2)
    j0 = min(max(int(math.floor(fy)), 0), _d["ny"] - 2)
    tx, ty = min(max(fx - i0, 0), 1), min(max(fy - j0, 0), 1)
    z = lambda i, j: _d["z"][j * _d["nx"] + i]
    return ((z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty)
            + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty)


def gzu(u, v):
    return gz(*G(u, v))


# ------------------------------------------------------------------ clean the previous facade pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ materials (shared names / colours; 8 in all)
def mat(name, rgb, rough, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = cull
    return m


# same names and values as the Margaret Morrison Apartments row next door (margaret_morrison_apts/src/facades.py)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(FRAME, (0.15, 0.16, 0.17), 0.45, 0.5)                 # dark window frames, rails, lanterns (shared)
mat(WHITE, (0.86, 0.86, 0.84), 0.4, 0.1)                  # window A/C units, doors (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # stoops, pads, thresholds (shared)
assert all(n in bpy.data.materials for n in (BRICK, CAST, METAL, "MAT_RoofMembraneBrown"))   # massing.py


# ------------------------------------------------------------------ mesh builder (wall-local coords)
def V(s, w, z):
    return Vector((s, -w, z))


class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face_xyz(s, P, N, m):
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def face(s, pts, nrm, m):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m)

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_s(s, u, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and w1 - w0 > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def mesh(s, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in s.v], [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above."""

    def __init__(s, name, a, b):
        s.name = name
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def ground(s, w=1.0, fn=min):
        n = max(2, int(s.L) + 1)
        return fn(gz(*s.xy(s.L * k / (n - 1), w)) for k in range(n))


COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


DETAIL = "TRIM_DETAIL"


def emit(wall, side):
    for mb, cname, suf in ((wall.mb, f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ skin with holes
def skin(mb, s0, s1, z0, z1, holes, m, w_out, w_in):
    """Flat skin face at w_out with rectangular holes (a, b, za, zb[, "stepped"]); each hole gets reveals back to w_in.
    A "stepped" hole (a door) gets no bottom reveal."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            clip = [h[0] < s0 - 1e-6, h[1] > s1 + 1e-6, h[2] < z0 - 1e-6, h[3] > z1 + 1e-6]
            if len(h) > 4 and h[4] == "stepped":
                clip[2] = True
            H.append((a, b, za, zb, clip))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb, clip) in H:
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)


# ------------------------------------------------------------------ openings
def frame(W, a, b, za, zh, mid=True):
    """dark aluminium frame in the opening, set on the glass; a horizontal meeting rail (single-hung units)"""
    d0, d1, fw = GW, GW + 0.05, 0.05
    W.db.box(a, b, d0, d1, zh - fw, zh, FRAME, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, FRAME, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, FRAME, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, FRAME, "FL")
    if mid:
        zm = 0.5 * (za + zh)
        W.db.box(a + fw, b - fw, d0, d1 + 0.01, zm - 0.03, zm + 0.03, FRAME, "FTD")


def lintel(W, a, b, zh):
    """brick soldier course over the opening, 1.5 cm proud (reads as a shadow line)"""
    W.db.box(a - 0.10, b + 0.10, OFF, OFF + 0.015, zh, zh + 0.22, BRICK, "FTDLR")


def window(W, sc, width, za, zh, ac=False, mullion=False):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    if mullion:
        frame(W, a, sc - 0.025, za, zh)
        frame(W, sc + 0.025, b, za, zh)
        W.db.box(sc - 0.04, sc + 0.04, GW, GW + 0.06, za, zh, FRAME, "FLR")
    else:
        frame(W, a, b, za, zh)
    # cast-stone sill, its top 1.5 cm over the reveal floor (no coplanar faces)
    W.mb.box(a - 0.05, b + 0.05, GW, OFF + 0.05, za - 0.06, za + 0.015, CAST, "FTDLR")
    lintel(W, a, b, zh)
    if ac:
        # window A/C unit in the lower sash, sticking out past the brick (obliques: white boxes in most windows;
        # CMU Housing: "window units in bedrooms")
        W.db.box(a + 0.12, b - 0.12, GW + 0.06, OFF + 0.32, za + 0.03, za + 0.42, WHITE, "FTDLR")


def door(W, sc, zs, width=DOOR_W, transom=True):
    """white panel door with a dark-glass transom (the Margaret Morrison Apartments row's door type), a dark frame,
    a concrete threshold"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + DOOR_H
    head = zt + (TRANSOM if transom else 0.0)
    W.holes.append((a, b, zs, head, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, WHITE)
    for z0, z1 in ((zs + 0.15, zs + 0.90), (zs + 1.10, zt - 0.15)):                  # two raised panels
        W.db.box(a + 0.12, b - 0.12, GW, GW + 0.02, z0, z1, WHITE, "FTDLR")
    W.db.box(b - 0.16, b - 0.10, GW, GW + 0.07, zs + 0.95, zs + 1.05, FRAME, "FTDLR")   # handle
    if transom:
        W.mb.rect_w(a, b, zt, head, GW, 1, GLASS)
        W.db.box(a, b, GW, GW + 0.05, zt - 0.02, zt + 0.05, FRAME, "FTD")
    W.db.box(a, a + 0.05, GW, GW + 0.05, zs, head, FRAME, "FR")
    W.db.box(b - 0.05, b, GW, GW + 0.05, zs, head, FRAME, "FL")
    W.db.box(a, b, GW, GW + 0.05, head - 0.05, head, FRAME, "FD")
    lintel(W, a, b, head)
    W.mb.box(a - 0.05, b + 0.05, 0.0, OFF + 0.04, zs - 0.03, zs + 0.02, CONC, "FTLR")  # threshold


def lantern(W, sc, z):
    W.db.box(sc - 0.09, sc + 0.09, OFF, OFF + 0.16, z, z + 0.30, FRAME, "FTDLR")
    W.db.box(sc - 0.065, sc + 0.065, OFF + 0.02, OFF + 0.14, z + 0.05, z + 0.25, GLASS, "FLR")


def walls_up(W, s0, s1, zg, holes):
    skin(W.mb, s0, s1, zg, SKIN_TOP, holes, BRICK, OFF, GW)


# ================================================================== layout (grid u, W to E)
# Four bays of 3.79 m (entry-level plan: 133 and 134 on the W half, the double unit 131-132 on the E half).
BAYS = [UW + (UE - UW) * (k + 0.5) / 4 for k in range(4)]          # 317.50 / 321.29 / 325.08 / 328.87
UPPER = [bc + d for bc in BAYS for d in (-0.95, 0.95)]             # two windows per bay on N and S (plans)
STOOPS = [  # name, u0, u1, doors (centres): plan stoops at 65-84 % (W) and 17-34 % (E) of the width from the E corner
    ("W", 318.00, 320.90, (318.85, 320.05)),                        # paired doors to 133 and 134
    ("E", 325.60, 328.20, (326.30, 327.50)),                        # doors to 131-132
]
ENTRY_WIN = (316.80, 322.00, 324.40, 329.40)                       # one living-room window per bay, beside the door
LAND = 1.20                                                        # stoop landing depth (plan band ~3 m with steps)
AC_SKIP = {("N", "2nd", 2), ("N", "3rd", 5), ("N", "3rd", 0), ("S", "2nd", 4), ("S", "3rd", 1)}


def ac_on(side, row, k):
    return (side, row, k) not in AC_SKIP


# ================================================================== N (courtyard) face, outward +v
def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))                          # s = UE - u
    S = lambda u: UE - u
    for k, u in enumerate(UPPER):
        for row in ("2nd", "3rd"):
            window(w, S(u), UP_W, *ROWS[row], ac=ac_on("N", row, k))
    for u in ENTRY_WIN:
        window(w, S(u), ENTRY_W, *ROWS["entry"], mullion=True)
    for name, u0, u1, doors in STOOPS:
        for ud in doors:
            door(w, S(ud), FF)
        uc = 0.5 * (u0 + u1)
        lantern(w, S(u0 + 0.20) if name == "W" else S(u1 - 0.20), FF + 1.75)
    zg = w.ground(w=1.0) - 0.30
    walls_up(w, -OFF, w.L + OFF, zg, w.holes)
    emit(w, "N")
    # Three white Greek letters fixed on the brick just under the 2nd-floor windows over the W stoop. The review read
    # them in a closer Google 3D view (heading 160, 53 m, zoomed) as KAPPA PHI LAMBDA; a third-party Greek directory
    # puts Kappa Phi Lambda in house 133, behind the W stoop under the letters (not confirmed by CMU). Plain box panel
    # (<= 48 tris) carrying the real wording; the runtime draws the glyphs with a real font (data/signs.json style).
    sg = MB()
    sg.box(S(320.80), S(319.20), OFF, OFF + 0.006, 28.25, 28.80, BRICK, "FTDLR")
    ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll(DETAIL).objects.link(ob)
    ob.matrix_world = w.M
    ob["cm_collide"] = 0
    ob["text"] = "\u039a\u03a6\u039b"                     # Greek capitals KAPPA PHI LAMBDA


# ================================================================== S (hill) face, outward -v: ASSUMED from the plans
def facade_s():
    w = Wall("S", (UW, VS), (UE, VS))                          # s = u - UW
    S = lambda u: u - UW
    for k, u in enumerate(UPPER):
        for row in ("2nd", "3rd"):
            window(w, S(u), UP_W, *ROWS[row], ac=ac_on("S", row, k))
    # no entry-level windows: the hill is 1.0-1.8 m above the entry floor along this face (massing NOTES)
    zg = w.ground(w=1.0) - 0.30
    walls_up(w, -OFF, w.L + OFF, zg, w.holes)
    emit(w, "S")


# ================================================================== E face (4 m gap to the row), outward +u
SIDE_DOOR_V = -617.80          # plan: a side door near the S end into the 131-132 kitchen; grade = FF here


def facade_e():
    w = Wall("E", (UE, VS), (UE, VN))                          # s = v - VS
    S = lambda v: v - VS
    door(w, S(SIDE_DOOR_V), FF, transom=False)
    lantern(w, S(SIDE_DOOR_V) + 0.75, FF + 1.75)
    zg = w.ground(w=1.0) - 0.30
    walls_up(w, -OFF, w.L + OFF, zg, w.holes)
    emit(w, "E")


# ================================================================== W face (faces Hamerschlag House), outward -u
def facade_w():
    w = Wall("W", (UW, VN), (UW, VS))                          # s = VN - v
    zg = w.ground(w=1.0) - 0.30
    walls_up(w, -OFF, w.L + OFF, zg, w.holes)                  # blank (plans: hatched solid; heading 100)
    emit(w, "W")


facade_n()
facade_s()
facade_e()
facade_w()


# ================================================================== world-space builders (grid G)
def fxyz(mb, P, N, m):
    mb.face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        A, Bq = c[i], c[(i + 1) % 4]
        nn = Vector(((Bq - A).y, -(Bq - A).x, 0))
        fxyz(mb, [(A.x, A.y, z0), (Bq.x, Bq.y, z0), (Bq.x, Bq.y, z1), (A.x, A.y, z1)], tuple(nn), m)
    if "T" in sides:
        fxyz(mb, [(p.x, p.y, z1) for p in c], (0, 0, 1), m)
    if "D" in sides:
        fxyz(mb, [(p.x, p.y, z0) for p in c], (0, 0, -1), m)


def W3(p):
    x, y = G(p[0], p[1])
    return Vector((x, y, p[2]))


def bar3(mb, p0, p1, side, h1, h2, m, caps=False):
    """square bar between grid points p0 and p1 (u, v, z); `side` (grid) fixes the roll"""
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0).normalized()
    sd = Vector(side)
    sd = (sd - ax * sd.dot(ax)).normalized()
    t = ax.cross(sd)
    C = [sd * h1 + t * h2, -sd * h1 + t * h2, -sd * h1 - t * h2, sd * h1 - t * h2]
    for i in range(4):
        j = (i + 1) % 4
        mb.face_xyz([W3(p0 + C[i]), W3(p0 + C[j]), W3(p1 + C[j]), W3(p1 + C[i])], W3(C[i] + C[j]), m)
    if caps:
        mb.face_xyz([W3(p1 + c) for c in C], W3(ax), m)
        mb.face_xyz([W3(p0 + c) for c in C], W3(-ax), m)


TREAD, RISER = 0.28, 0.17


def flight(u0, u1, v_edge, z_top):
    """risers / foot grade for a flight stepping out N (+v) from a landing edge, sized on the DEM where it lands"""
    n = max(1, round((z_top - min(gzu(u, v_edge + 1.0) for u in (u0, u1))) / RISER))
    for _ in range(4):
        v_foot = v_edge + (n - 1) * TREAD + 0.15
        g = min(gzu(u, v_foot) for u in (u0, 0.5 * (u0 + u1), u1))
        n2 = max(1, round((z_top - g) / RISER))
        if n2 == n:
            break
        n = n2
    return n, (z_top - g) / n, g


ec, ed, rf, rd = MB(), MB(), MB(), MB()     # entry band (collides), entry detail, roof (collides), roof detail

# ================================================================== ENTRY BAND (N, courtyard)
CHEEK = 0.25
for name, u0, u1, doors in STOOPS:
    zt = FF - 0.02
    v_l = VN + LAND
    n, rise, g_foot = flight(u0 + CHEEK, u1 - CHEEK, v_l, zt)
    run = (n - 1) * TREAD
    g_lo = min(gzu(u, v) for u in (u0, u1) for v in (VN, v_l, v_l + run + 0.3))
    zb = g_lo - 0.30
    # concrete landing in front of the door pair
    gbox(ec, u0 + CHEEK, u1 - CHEEK, VN, v_l, zb, zt, CONC, "NEWT")
    # steps straight out into the courtyard
    for j in range(1, n):
        gbox(ec, u0 + CHEEK, u1 - CHEEK, v_l + (j - 1) * TREAD, v_l + j * TREAD, zb, zt - j * rise, CONC, "NEWT")
    # brick cheek walls either side: flat 0.40 m over the landing, then sloping with the nosing line down to 0.40 m
    # over the last tread, square end at the foot; cast-stone caps on top
    v_end = v_l + run + 0.10
    z_l, z_e = zt + 0.40, zt - max(n - 1, 0) * rise + 0.40
    for (a, b) in ((u0, u0 + CHEEK), (u1 - CHEEK, u1)):
        for uu, sg in ((a, -1), (b, 1)):
            P = [(uu, VN, zb), (uu, v_end, zb), (uu, v_end, z_e), (uu, v_l, z_l), (uu, VN, z_l)]
            fxyz(ec, [W3(p) for p in P], tuple(W3((sg, 0, 0)) - W3((0, 0, 0))), BRICK)
        fxyz(ec, [W3(p) for p in ((a, v_end, zb), (b, v_end, zb), (b, v_end, z_e), (a, v_end, z_e))],
             tuple(W3((0, 1, 0)) - W3((0, 0, 0))), BRICK)
        fxyz(ec, [W3(p) for p in ((a, VN, z_l), (b, VN, z_l), (b, v_l, z_l), (a, v_l, z_l))], (0, 0, 1), BRICK)
        fxyz(ec, [W3(p) for p in ((a, v_l, z_l), (b, v_l, z_l), (b, v_end, z_e), (a, v_end, z_e))], (0, 0, 1), BRICK)
        gbox(ec, a - 0.02, b + 0.02, VN + OFF, v_l, z_l, z_l + 0.07, CAST, "NEWT")
        um = 0.5 * (a + b)
        if run > 0:
            bar3(ec, (um, v_l, z_l + 0.035), (um, v_end + 0.02, z_e + 0.035), (1, 0, 0), 0.5 * CHEEK + 0.02, 0.035,
                 CAST, caps=True)
    # dark pipe handrails along both cheeks, 0.86 m over the nosings, posts at the landing and the foot
    for uh in (u0 + CHEEK + 0.06, u1 - CHEEK - 0.06):
        p_land = (uh, VN + OFF + 0.05, zt + 0.86)
        p_top = (uh, v_l, zt + 0.86)
        p_foot = (uh, v_l + run, zt - (n - 1) * rise + 0.86)
        bar3(ed, p_land, p_top, (1, 0, 0), 0.022, 0.022, FRAME, caps=True)
        if n > 1:
            bar3(ed, p_top, p_foot, (1, 0, 0), 0.022, 0.022, FRAME, caps=True)
        for (pu, pv, pz) in (p_top, p_foot):
            gbox(ed, pu - 0.02, pu + 0.02, pv - 0.02, pv + 0.02, pz - 0.86, pz, FRAME, "SNEWT")
    print("STOOP", name, "risers", n, "rise", round(rise, 3), "foot grade", round(g_foot, 2), "run", round(run, 2),
          "band to v", round(v_l + run, 2))

# low brick planters in the band (plan: low walls and two small rectangles; the lidar has 26.0-27.0 returns ~2 m out
# at the band's W end). Brick sides 0.55 m over the highest grade under them, cast-stone cap.
PLANTERS = [(315.75, 317.75, VN + 0.0, VN + 1.60), (321.40, 325.00, VN + 0.0, VN + 1.60)]
for (a, b, va, vb) in PLANTERS:
    gmax = max(gzu(u, v) for u in (a, b) for v in (va + 0.3, vb))
    gmin = min(gzu(u, v) for u in (a, b) for v in (va + 0.3, vb))
    gbox(ec, a, b, va, vb, gmin - 0.30, gmax + 0.48, BRICK, "NEWT")
    gbox(ec, a - 0.02, b + 0.02, va, vb + 0.02, gmax + 0.48, gmax + 0.55, CAST, "NEWTD")
    print("PLANTER", a, b, "top", round(gmax + 0.55, 2), "grade", round(gmin, 2), "-", round(gmax, 2))

# E side door: concrete pad at the entry floor and steps down to the grade in the gap (plan; grade 25.0-25.5 here)
pv0, pv1 = SIDE_DOOR_V - 0.75, SIDE_DOOR_V + 0.75
zt = FF - 0.02
g_pad = min(gzu(u, v) for u in (UE, UE + 1.1) for v in (pv0, pv1))
gbox(ec, UE, UE + 1.10, pv0, pv1, g_pad - 0.30, zt, CONC, "SNEWT")
g_e = gzu(UE + 1.45, SIDE_DOOR_V)
n_e = max(0, round((zt - g_e) / RISER))
for j in range(1, n_e):
    gbox(ec, UE + 1.10 + (j - 1) * TREAD, UE + 1.10 + j * TREAD, pv0 + 0.10, pv1 - 0.10, g_pad - 0.30,
         zt - j * (zt - g_e) / n_e, CONC, "SNET")
print("SIDE DOOR grade at pad", round(g_pad, 2), "foot", round(g_e, 2), "risers", n_e)

# ================================================================== ROOFS
# coping cap over the skins: light cast-stone / metal cap, 0.20 outside the walls (covers the 0.12 skins), inset 0.30,
# its top 2 cm over the massing coping ring (the lidar-checked volume, 33.85)
o, i_ = CAP_OUT, CAP_IN
for (a, b, va, vb) in ((UW - o, UE + o, VN - i_, VN + o), (UW - o, UE + o, VS - o, VS + i_),
                       (UE - i_, UE + o, VS + i_, VN - i_), (UW - o, UW + i_, VS + i_, VN - i_)):
    gbox(rf, a, b, va, vb, CAP_Z0, CAP_Z1, CAST)
# drip edge under the cap (a dark line over the brick)
for (a, b, va, vb) in ((UW - o, UE + o, VN + OFF, VN + o), (UW - o, UE + o, VS - o, VS - OFF),
                       (UE + OFF, UE + o, VS - OFF, VN + OFF), (UW - o, UW - OFF, VS - OFF, VN + OFF)):
    gbox(rd, a, b, va, vb, CAP_Z0 - 0.05, CAP_Z0, FRAME, "SNEWD")

# three small boxes on the duct run (top-down / obliques: light lumps at the bar's ends and on the junction)
bar = [d for d in DUCTS if d[0] == "M_Duct_Bar"][0]
_, bu0, bu1, bv0, bv1, bz = bar
for uc in (bu0 + 0.55, 0.5 * (bu0 + bu1) + 0.35, bu1 - 0.55):
    gbox(rd, uc - 0.35, uc + 0.35, bv0 - 0.06, bv1 + 0.06, bz - 0.02, bz + 0.10, METAL, "SNEWT")   # review: lidar p90 34.15
# duct supports (sleepers) on the membrane
for k in range(6):
    uc = bu0 + 0.8 + k * (bu1 - bu0 - 1.6) / 5
    gbox(rd, uc - 0.06, uc + 0.06, bv0 - 0.12, bv1 + 0.12, Z_ROOF - 0.01, Z_ROOF + 0.10, FRAME, "SNEWT")

for mb, name, cn, cm in ((ec, "F_Entry", "ENTRY", 1), (ed, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roof_cap", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cn).objects.link(ob)
    if not cm:
        ob["cm_collide"] = 0


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += _all_objs(ch)
    return out


def box_uvs():
    done = set()
    for o in _all_objs(top):
        if o.type != "MESH" or o.data.name in done:
            continue
        me = o.data
        done.add(me.name)
        uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        uv = uvl.data
        R3m = o.matrix_world.to_3x3()
        for p in me.polygons:
            n = R3m @ p.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    uv[li].uv = (c.x, c.y if n.z > 0 else -c.y)
                elif ax == 0:
                    uv[li].uv = (c.y if n.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if n.y > 0 else c.x, c.z)
    return len(done)


print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
dg = bpy.context.evaluated_depsgraph_get()
tris, total, mats = {}, 0, set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        mats |= {s.material.name for s in o.material_slots if s.material}
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), sorted(mats))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
