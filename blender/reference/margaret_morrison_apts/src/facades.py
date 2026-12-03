# Margaret Morrison Apartments (OSM way/27591681) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/margaret_morrison_apts.blend \
#       --python blender/reference/margaret_morrison_apts/src/facades.py
# 1. re-execs massing.py (rebuilds MARGARET_MORRISON_APTS_MASSING; no verify / save), 2. rebuilds every other child
# collection of MARGARET_MORRISON_APTS (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every facade is a brick skin OFF proud of its massing wall with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   - No Street View exists here (the pano API answers "no imagery" in the W court; the building sits in a block
#     interior between the Margaret Morrison St row (W), Disability Resources (N, 4 m alley) and the Roselawn row (E,
#     ~5 m lane)), so the facade survey is Google 3D obliques only, one render-lock burst:
#       heading 55 from over the SW (W faces of A-C in shadow, roofs of all 5), heading 250 / 235 from over the
#       Roselawn row (E faces of A-E), heading 61 / 160 (blocked by the W building and the S crowns).
#   - What they show: dark red-brown brick, the white membrane roofs with a light coping rim, a light duct run along
#     the row at mid-depth with short cross arms and small dark boxes (hatches / vents), on both long faces a row of
#     small light window frames just under the coping and a second row about half way down, and at the foot of each
#     unit on both faces one light shape (stoop / white door) a little N of the unit's centre. The mesh is too coarse
#     for mullions, so window sizes and counts are typical for the three-level townhouse type (CMU Housing 111-130
#     plans: lower / entry / upper (bedroom) level; window A/C units in bedrooms).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +28.5 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "margaret_morrison_apts", "MARGARET_MORRISON_APTS"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, UNITS, VENTS = MS["G"], MS["UNITS"], MS["VENTS"]
U = [dict(n=n, u0=u0, u1=u1, v0=v0, v1=v1, zr=zr) for n, u0, u1, v0, v1, zr in UNITS]

# ---- levels, relative to each unit's membrane zr (the floors step 0.4 m with the roofs). Wall over grade is
# 6.7-7.0 m on every unit (NOTES.md), which fits a half-sunk lower level + entry level + upper level:
#   lower FFL zr-8.1 (grade-1.2), entry FFL zr-5.6 (grade+1.1..1.4, a short stoop), upper FFL zr-2.9.
D_ENTRY = 5.40                     # export pass: was 5.60; the lidar stoop landings sit zr-5.6 + 0.15..0.26 (REVIEW 2)
ROW_UP = (2.05, 0.65)              # (sill, head) below zr: upper (bedroom) level
ROW_EN = (4.75, 3.30)              # entry level
ROW_LO = (6.55, 5.85)              # lower level, half-sunk hopper windows just over grade
OFF, G_W = 0.12, 0.03              # brick skin / glass plane (w, metres outward of the massing wall)
WIN_W, WIN_LO_W, DOOR_W = 0.95, 0.95, 0.95
CAP_O, CAP_IN, CAP_B, CAP_T = OFF + 0.04, 0.32, 0.06, 0.32   # coping cap: outer overhang, inset, below / above zr

BRICK, CAST, GLASS, FRAME = "MAT_BrickRed", "MAT_CastStone", "MAT_GlassDark", "MAT_MullionDark"
WHITE, CONC, METAL = "MAT_WhiteMetal", "MAT_Concrete", "MAT_MetalGrey"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_bl(x, y):
    """bilinear DEM (the nearest-cell gz steps 0.3-0.5 m per 1 m cell on the hillside; used for the stoop feet)"""
    fx, fy = (x - _d["x0"]) / _d["cell"], (y - _d["y0"]) / _d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), _d["nx"] - 2)
    j0 = min(max(int(math.floor(fy)), 0), _d["ny"] - 2)
    tx, ty = min(max(fx - i0, 0), 1), min(max(fy - j0, 0), 1)
    z = lambda i, j: _d["z"][j * _d["nx"] + i]
    return ((z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty)
            + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty)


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


# ------------------------------------------------------------------ materials (shared names / colours)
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(FRAME, (0.15, 0.16, 0.17), 0.45, 0.5)                 # stoop rails, downspouts, roof hatches (shared)
mat(WHITE, (0.86, 0.86, 0.84), 0.4, 0.1)                  # white window frames, doors, A/C boxes (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # stoops (shared)
assert all(n in bpy.data.materials for n in (BRICK, CAST, METAL, "MAT_RoofMembrane"))   # from massing.py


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

    def bar(s, sc, w0, z0, w1, z1, hs, hz, m):
        """square-ish bar from (sc, w0, z0) to (sc, w1, z1) (a sloped handrail): half width hs in s, half height hz"""
        P = [(sc - hs, w0, z0 - hz), (sc + hs, w0, z0 - hz), (sc + hs, w0, z0 + hz), (sc - hs, w0, z0 + hz)]
        Q = [(sc - hs, w1, z1 - hz), (sc + hs, w1, z1 - hz), (sc + hs, w1, z1 + hz), (sc - hs, w1, z1 + hz)]
        nz = (0, -(z1 - z0), (w1 - w0))
        s.face([P[3], P[2], Q[2], Q[3]], nz, m)                                   # top
        s.face([P[0], P[1], Q[1], Q[0]], (0, -nz[1], -nz[2]), m)                  # bottom
        s.face([P[0], P[3], Q[3], Q[0]], (-1, 0, 0), m)
        s.face([P[1], P[2], Q[2], Q[1]], (1, 0, 0), m)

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
        s.a, s.b = a, b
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

    def g(s, u, w=1.0):
        return gz(*s.xy(u, w))

    def ground(s, u0=0.0, u1=None, w=1.0, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int((u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))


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
    """Flat skin face at w_out with rectangular holes (a, b, za, zb[, _, "stepped"]); each hole gets reveals back to
    w_in. A "stepped" hole (a door on its stoop landing) gets no bottom reveal (the landing is the threshold)."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            clip = [h[0] < s0 - 1e-6, h[1] > s1 + 1e-6, h[2] < z0 - 1e-6, h[3] > z1 + 1e-6]
            if len(h) > 5 and h[5] == "stepped":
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


def window(W, sc, width, za, zh, hung=True):
    """punched window centred at s = sc: hole in the skin, dark glass, white frame (+ meeting rail when double hung;
    the Google 3D obliques show light frames), a cast-stone sill"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    gw = G_W
    W.mb.rect_w(a, b, za, zh, gw, 1, GLASS)
    fw, d = 0.06, 0.05
    W.db.box(a, b, gw, gw + d, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, gw, gw + d, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, gw, gw + d, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, gw, gw + d, za + fw, zh - fw, WHITE, "FL")
    if hung:
        zr = za + (zh - za) * 0.52
        W.db.box(a + fw, b - fw, gw, gw + d, zr - 0.03, zr + 0.03, WHITE, "FTD")          # meeting rail
    W.db.box(a - 0.06, b + 0.06, 0.0, OFF + 0.05, za - 0.07, za + 0.01, CAST, "FTLR")      # sill
    # brick soldier-course lintel, 2 cm proud
    W.db.box(a - 0.10, b + 0.10, OFF, OFF + 0.02, zh, zh + 0.22, BRICK, "FTDLR")


def ac_unit(W, sc, za):
    """window air-conditioner (CMU Housing: window units in the bedrooms) on the sill of the window at s = sc"""
    W.db.box(sc - 0.31, sc + 0.31, G_W, OFF + 0.42, za + 0.01, za + 0.40, WHITE, "FTLR")
    for k in range(3):                                                     # dark side-louvre lines on the front
        z = za + 0.10 + k * 0.09
        W.db.box(sc - 0.25, sc + 0.25, OFF + 0.42, OFF + 0.43, z, z + 0.025, FRAME, "FTD")


STOOP_HW, STOOP_LAND, STOOP_TREAD = 0.70, 1.20, 0.28


def stoop_grade(W, sc, zs):
    """grade for the stoop foot: the max (bilinear) DEM under the steps (landing edge to 0.2 m past the foot, middle
    half of the width), iterated so the run length follows the riser count (REVIEW 3: the lane grade rises outward,
    a two-sample grade sank the lowest E treads 3-6 cm); also the min under the landing for its base"""
    ss = (sc - 0.35, sc, sc + 0.35)
    gb = lambda s_, w_: gz_bl(*W.xy(s_, w_))
    g = max(W.g(sc, OFF + 1.2), W.g(sc, OFF + 2.5))
    for _ in range(3):
        n = max(1, round(max(zs - g, 0.0) / 0.18))
        w_end = OFF + STOOP_LAND + (n - 1) * STOOP_TREAD
        ws = [OFF + STOOP_LAND + k * 0.2 for k in range(int((w_end + 0.2 - OFF - STOOP_LAND) / 0.2) + 1)]
        g_new = max(gb(s_, w_) for s_ in ss for w_ in ws)
        if abs(g_new - g) < 1e-3:
            break
        g = g_new
    g_land = min(min(W.g(s_, w_), gb(s_, w_)) for s_ in (sc - STOOP_HW, sc, sc + STOOP_HW)
                 for w_ in (0.1, OFF + 0.6, OFF + STOOP_LAND))
    return min(g, zs), g_land


def door(W, sc, zs, g, g_land=None):
    """private entrance: white panel door + dark-glass transom in a white frame, on a concrete stoop (landing at the
    entry floor, steps straight out from the wall down to grade g) with black steel rails both sides"""
    a, b = sc - DOOR_W / 2, sc + DOOR_W / 2
    hgt, tr = 2.10, 0.40
    zt = zs + hgt + tr
    W.holes.append((a, b, zs, zt, 0.0, "stepped"))
    gw = G_W
    W.mb.rect_w(a, b, zs + hgt, zt, gw, 1, GLASS)                                         # transom glass
    W.mb.box(a + 0.06, b - 0.06, gw - 0.02, gw + 0.02, zs, zs + hgt, WHITE, "FT")        # door leaf
    d = 0.06
    W.db.box(a, b, gw, gw + d, zt - 0.06, zt, WHITE, "FD")
    W.db.box(a, b, gw, gw + d, zs + hgt - 0.02, zs + hgt + 0.05, WHITE, "FTD")            # transom bar
    W.db.box(a, a + 0.06, gw, gw + d, zs, zt, WHITE, "FR")
    W.db.box(b - 0.06, b, gw, gw + d, zs, zt, WHITE, "FL")
    for z0_ in (zs + 0.25, zs + 1.15):                                                    # door panels (raised)
        W.db.box(a + 0.18, b - 0.18, gw + 0.02, gw + 0.035, z0_, z0_ + 0.75, WHITE, "FTDLR")
    W.db.box(b - 0.20, b - 0.14, gw + 0.02, gw + 0.08, zs + 0.95, zs + 1.05, FRAME, "FTDLR")   # knob
    W.db.box(a - 0.10, b + 0.10, OFF, OFF + 0.02, zt, zt + 0.22, BRICK, "FTDLR")         # soldier lintel
    # stoop
    rise = zs - g
    if rise < 0.12:
        return
    n = max(1, round(rise / 0.18))
    rz = rise / n
    hw, land, tread = STOOP_HW, STOOP_LAND, STOOP_TREAD
    zb = min(g, g if g_land is None else g_land) - 0.30
    W.mb.box(sc - hw, sc + hw, 0.0, OFF + land, zb, zs + 0.005, CONC, "FTLR")              # landing (top 5 mm over sill)
    wk = OFF + land
    for k in range(1, n):
        W.mb.box(sc - hw + 0.05, sc + hw - 0.05, wk, wk + tread, zb, zs - k * rz, CONC, "FTLR")
        wk += tread
    # rails: posts at the landing's wall end + outer corner + foot of the steps, a level rail on the landing and a
    # sloped rail down the steps (0.9 m over the nosings)
    w_end = wk
    for sx in (sc - hw + 0.04, sc + hw - 0.04):
        for wp, zp in ((OFF + 0.05, zs), (OFF + land - 0.05, zs), (w_end - 0.10, g + rz)):
            W.db.box(sx - 0.025, sx + 0.025, wp - 0.025, wp + 0.025, zp, zp + 0.92, FRAME, "FBLR")
        W.db.bar(sx, OFF + 0.03, zs + 0.92, OFF + land, zs + 0.92, 0.025, 0.02, FRAME)
        if n > 1:
            W.db.bar(sx, OFF + land, zs + 0.92, w_end - 0.08, g + rz + 0.92, 0.025, 0.02, FRAME)


def downspout(W, s, z0, z1):
    W.db.box(s - 0.05, s + 0.05, OFF, OFF + 0.10, z0, z1, FRAME, "FLR")
    W.db.box(s - 0.15, s + 0.15, OFF, OFF + 0.22, z1, z1 + 0.30, FRAME, "FTDLR")      # conductor head at the scupper


def ac_pick(name, side, col):
    """deterministic spread of window A/C boxes over the upper (bedroom) windows (about one in three)"""
    return (sum(map(ord, name + side)) + col) % 3 == 0          # REVIEW 7: was 3*col (0 mod 3: all-or-nothing)


# ================================================================== LONG FACES (W: outward -u; E: outward +u)
def end_ext(k, side, end):
    """skin extension at an end of unit k's long face: +OFF at an outer corner (no neighbour, or the neighbour
    recedes so this unit's end face shows a return), -OFF at an inner corner (the neighbour projects: its return
    skin lies OFF inside this face's end)"""
    j = k - 1 if end == "N" else k + 1
    if j < 0 or j >= len(U):
        return OFF
    me, nb = U[k], U[j]
    recedes = nb["u0"] > me["u0"] if side == "W" else nb["u1"] < me["u1"]
    return OFF if recedes else -OFF


def long_face(k, side):
    un = U[k]
    zr, L = un["zr"], un["v1"] - un["v0"]
    if side == "W":
        w = Wall(f"{un['n']}_W", (un["u0"], un["v1"]), (un["u0"], un["v0"]))
        e0, e1 = end_ext(k, "W", "N"), end_ext(k, "W", "S")
        s_of = lambda d: d                                    # d = distance from the unit's N end
    else:
        w = Wall(f"{un['n']}_E", (un["u1"], un["v0"]), (un["u1"], un["v1"]))
        e0, e1 = end_ext(k, "E", "S"), end_ext(k, "E", "N")
        s_of = lambda d: L - d
    # d = distance from the unit's N end. REVIEW 1: the lidar stoop landings (+ rail returns) sit at d 2.5-3.5 on
    # A-D, so the door column is d 2.9 (was 1.45); the entry / lower windows go in the S part (d 4.75, 6.15). The
    # upper (bedroom) row keeps its own rhythm under the coping (unconfirmed either way).
    cols_up = [1.45, L / 2, L - 1.45]
    D_DOOR, cols_dn = 2.90, [4.75, 6.15]
    zs = zr - D_ENTRY
    for ci, dcol in enumerate(cols_up):
        sc = s_of(dcol)
        window(w, sc, WIN_W, zr - ROW_UP[0], zr - ROW_UP[1])
        if ac_pick(un["n"], side, ci):
            ac_unit(w, sc, zr - ROW_UP[0])
    sc = s_of(D_DOOR)
    g_st, g_land = stoop_grade(w, sc, zs)
    door(w, sc, zs, g_st, g_land)
    for dcol in cols_dn:
        sc = s_of(dcol)
        gl = w.g(sc, 1.0)
        if zr - ROW_EN[0] > gl + 0.3:
            window(w, sc, WIN_W, zr - ROW_EN[0], zr - ROW_EN[1])
        if zr - ROW_LO[0] > gl + 0.12:
            window(w, sc, WIN_LO_W, zr - ROW_LO[0], zr - ROW_LO[1], hung=False)
    zg = w.ground(w=1.0) - 0.5
    skin(w.mb, -e0, L + e1, zg, zr - CAP_B, w.holes, BRICK, OFF, G_W)
    if side == "E":                                         # one downspout per unit, at its N end (lidar: heads)
        s = s_of(0.45)
        downspout(w, s, w.g(s, 0.5) - 0.1, zr - 0.55)
    emit(w, side)


for k in range(len(U)):
    long_face(k, "W")
    long_face(k, "E")


# ================================================================== END FACES (N of A, S of E)
def end_face(un, side):
    zr = un["zr"]
    if side == "N":
        w = Wall(f"{un['n']}_N", (un["u1"], un["v1"]), (un["u0"], un["v1"]))
    else:
        w = Wall(f"{un['n']}_S", (un["u0"], un["v0"]), (un["u1"], un["v0"]))
    L = w.L
    # one window per apartment half and level, 4 m in from each long face (assumed: the N face is in a 4 m alley and
    # the S face is mostly buried in the hill, neither is visible in any imagery)
    for sc in (4.0, L - 4.0):
        gl = w.g(sc, 1.0)
        for row in (ROW_UP, ROW_EN):
            if zr - row[0] > gl + 0.3:
                window(w, sc, WIN_W, zr - row[0], zr - row[1])
    zg = w.ground(w=1.0) - 0.5
    skin(w.mb, -OFF, L + OFF, zg, zr - CAP_B, w.holes, BRICK, OFF, G_W)
    emit(w, side)


end_face(U[0], "N")
end_face(U[-1], "S")


# ================================================================== STAGGER RETURNS (short end walls at the steps)
def stagger_return(kn, side):
    """the 0.9-1.05 m of end wall a projecting unit shows where it meets its neighbour (kn = N unit index)"""
    N, S = U[kn], U[kn + 1]
    vs = N["v0"]
    key = "u0" if side == "W" else "u1"
    uN, uS = N[key], S[key]
    if abs(uN - uS) < 0.05:
        return
    n_proj = uN < uS if side == "W" else uN > uS            # True: the N unit sticks out on this side
    proj = N if n_proj else S
    u_out, u_in = (uN, uS) if n_proj else (uS, uN)
    # wall direction so that outward is -v (N unit's S face) or +v (S unit's N face)
    if n_proj:          # outward -v: direction +u
        a, b = (min(u_out, u_in), vs), (max(u_out, u_in), vs)
    else:               # outward +v: direction -u
        a, b = (max(u_out, u_in), vs), (min(u_out, u_in), vs)
    # REVIEW 4: name by the step too (B / D project at both ends on W, C on E: no ".001" duplicates)
    w = Wall(f"{proj['n']}_{side}_return_{'S' if n_proj else 'N'}", a, b)
    a_outer = abs(a[0] - u_out) < 1e-6
    s0 = -OFF if a_outer else OFF
    s1 = w.L + (-OFF if a_outer else OFF)
    zg = w.ground(w=1.0) - 0.5
    skin(w.mb, s0, s1, zg, proj["zr"] - CAP_B, [], BRICK, OFF, G_W)
    emit(w, side)


for kn in range(len(U) - 1):
    stagger_return(kn, "W")
    stagger_return(kn, "E")


# ================================================================== ROOFS (world-space builder)
rf, rc = MB(), MB()           # roof detail (no collide), coping caps (collide)


def fxyz(mb, P, N, m):
    mb.face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        fxyz(mb, [(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m)
    if "T" in sides:
        fxyz(mb, [(p.x, p.y, z1) for p in c], (0, 0, 1), m)
    if "D" in sides:
        fxyz(mb, [(p.x, p.y, z0) for p in c], (0, 0, -1), m)


def gcyl(mb, u, v, r, z0, z1, m, n=8):
    P = [G(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    cx, cy = G(u, v)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        fxyz(mb, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
             ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0), m)
    fxyz(mb, [(p[0], p[1], z1) for p in P], (0, 0, 1), m)


def cap_ring(mb, un, oW, oE, oS, oN):
    """coping cap over the brick skins: a closed ring, outer edge oX outside each massing wall, inner edge CAP_IN
    inside, zr-CAP_B .. zr+CAP_T (covers the massing's coping ring, which stays as the lidar-verified volume)"""
    u0, u1, v0, v1, zr = un["u0"], un["u1"], un["v0"], un["v1"], un["zr"]
    outer = [G(u, v) for u, v in ((u0 - oW, v0 - oS), (u1 + oE, v0 - oS), (u1 + oE, v1 + oN), (u0 - oW, v1 + oN))]
    inner = [G(u, v) for u, v in ((u0 + CAP_IN, v0 + CAP_IN), (u1 - CAP_IN, v0 + CAP_IN), (u1 - CAP_IN, v1 - CAP_IN),
                                  (u0 + CAP_IN, v1 - CAP_IN))]
    z0, z1 = zr - CAP_B, zr + CAP_T
    for i in range(4):
        j = (i + 1) % 4
        A, B, a, b = outer[i], outer[j], inner[i], inner[j]
        fxyz(mb, [(A[0], A[1], z0), (B[0], B[1], z0), (B[0], B[1], z1), (A[0], A[1], z1)],
             (B[1] - A[1], -(B[0] - A[0]), 0), CAST)
        fxyz(mb, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
             (-(b[1] - a[1]), b[0] - a[0], 0), CAST)
        fxyz(mb, [(A[0], A[1], z1), (B[0], B[1], z1), (b[0], b[1], z1), (a[0], a[1], z1)], (0, 0, 1), CAST)
        fxyz(mb, [(A[0], A[1], z0), (B[0], B[1], z0), (b[0], b[1], z0), (a[0], a[1], z0)], (0, 0, -1), CAST)


for un in U:
    # every side overhangs the skin plane; against a neighbour the lower unit's lip runs into the higher unit's wall
    # and the higher unit's lip is the drip over the 0.4 m step face (and over the stagger returns' skins)
    cap_ring(rc, un, CAP_O, CAP_O, CAP_O, CAP_O)

# rooftop: the massing's M_RoofRun boxes are the lidar-measured duct runs (u 349-350 along every roof); the Google 3D
# obliques show short cross arms off them and small dark boxes (hatches / exhaust vents) beside them
RUN = {n: (u0, u1, v0, v1, t) for n, u0, u1, v0, v1, t in VENTS}
for un in U:
    n, zr = un["n"], un["zr"]
    u0, u1, v0, v1, t = RUN[n]
    um = 0.5 * (u0 + u1)
    for vv in (v0 + 0.4, v1 - 0.4):                       # cross arms (low duct branches), 1.6 m each side
        gbox(rf, um - 1.9, um + 1.9, vv - 0.14, vv + 0.14, zr, zr + 0.28, METAL, "SNEWT")
    vm = 0.5 * (v0 + v1)
    gbox(rf, u1 + 0.35, u1 + 1.15, vm - 0.45, vm + 0.45, zr, zr + 0.35, FRAME, "SNEWT")      # roof hatch
    for du, dv in ((-1.4, 0.8), (2.2, -1.2)):                                                 # vent stacks
        gcyl(rf, um + du, vm + dv, 0.07, zr, zr + 0.55, FRAME, 6)
    # scupper box at the E coping above the downspout
    gbox(rf, un["u1"] - 0.30, un["u1"] + 0.05, un["v1"] - 0.60, un["v1"] - 0.30, zr - 0.02, zr + 0.06, FRAME, "SNEWT")

# REVIEW 5: Google top-down shows the light duct as one pipe loop running B -> C -> D across the copings, so thin
# bridges join the lidar-measured runs (kept as they are) over each step: a 0.12 m pipe just over the higher coping
# cap, on legs down to the lower roof (the pipe runs into the higher unit's taller run)
ZR = {un["n"]: un["zr"] for un in U}
UB = {un["n"]: un for un in U}
for na, nb in (("B", "C"), ("C", "D")):
    ra, rb = RUN[na], RUN[nb]                                 # na is N of nb
    lo = na if ZR[na] < ZR[nb] else nb
    zp = max(ZR[na], ZR[nb]) + CAP_T + 0.02
    pu, ph = 349.50, 0.06
    gbox(rf, pu - ph, pu + ph, rb[3] - 0.10, ra[2] + 0.10, zp, zp + 0.12, METAL, "SNEWTD")
    v_end = ra[2] - 0.08 if lo == na else rb[3] + 0.08         # lower run's end facing the step
    v_cop = UB[lo]["v0"] + CAP_IN + 0.15 if lo == na else UB[lo]["v1"] - CAP_IN - 0.15
    for vl in (v_end, v_cop):
        gbox(rf, pu - 0.04, pu + 0.04, vl - 0.04, vl + 0.04, ZR[lo], zp, METAL, "SNEW")

for mb, name, cm in ((rc, "F_Roof_coping", 1), (rf, "F_Roof_detail", 0)):
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll("ROOFS").objects.link(ob)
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
tris, total = {}, 0
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
