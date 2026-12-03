# Greek Quad house, OSM way/27630032 (Phi Delta Theta, 1057 Morewood Pl / 1063 Morewood Ave): facades + roofs for
# CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630032.blend \
#       --python blender/reference/greek_house_27630032/src/facades.py
# 1. re-execs massing.py (rebuilds GREEK_HOUSE_27630032_MASSING; no verify / save), 2. rebuilds every other child
# collection of GREEK_HOUSE_27630032 (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every facade is a brick skin OFF proud of its massing wall with recessed openings (reveals back to the glass plane),
# so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   SV Morewood Ave, Nov 2017 pano (40.44583, -79.94235), heading 80 (the 2023 pano is privacy-blurred): the whole W end.
#     SW wing W face: a tall narrow stair strip at its N end, one window column (F2 + F3) in the middle, a wide ground-floor
#     window under a light concrete lintel band at its S end. W shed W face: a glazed clerestory under a deep dark fascia
#     over two F3 windows and a light concrete band; the one-storey W annex in front with a window; the lower NW annex
#     part (W2) to the N. ~22 px/m on the wing: rows F1 ~15.9-17.2, F2 18.9-20.7, F3 21.4-23.0.
#   SV Morewood Pl N drive, Nov 2020 pano (40.44602, -79.94177), headings 170 / 205: the W block N face (projecting
#     stair tower u 244.8-248.6 whose top is the 25.47 lidar curb, with a 3-light window over F2 + F3 and a window AC
#     unit; a light concrete band at ~20.6-21.2 E of it; a small window and two service doors W of it; green transformer
#     box and dumpsters); the chimney stack; a tall dark slot window in the light well E of the chimney; louvre on the NW
#     annex W face; E block W face windows over the W block roof with a concrete band under them.
#   SV Morewood Pl, Nov 2020 pano (40.44599, -79.94154), heading 204: E block N face: bay N2 with two full-height slot
#     windows (stacked lights, AC units), a single door and a double door with a round exhaust grille over it, wall
#     lights; the NW annex N extension has a dark standing-seam metal shed roof.
#   SV Morewood Pl E, Nov 2020 pano (40.44580, -79.94129), heading 290: E end walls blank brick (piers), condenser and
#     meter box at the NE corner.
#   The S (Quad) faces are under tree canopy in every view: their openings repeat the N-side typology (assumed).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -24.0 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "greek_house_27630032", "GREEK_HOUSE_27630032"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z_W, Z_E, Z_EPAR, Z_BAY = MS["G"], MS["Z_W"], MS["Z_E"], MS["Z_EPAR"], MS["Z_BAY"]

# ---- levels (Street View, see header). W block floors ~15.6 / 18.5 / 21.4, E block ~2.7 m higher (split level)
RW = [(16.20, 17.90), (19.10, 20.80), (22.00, 23.70)]       # W block rows (sill, head) F1, F2, F3
RE = [(18.90, 20.60), (21.90, 23.60), (24.90, 26.60)]       # E block rows
OFF, G_W = 0.12, 0.03                                       # skin / glass plane (m outward of the massing wall)
Z_WTOP = Z_W + 0.08                                         # W block skins stop under the coping
Z_ETOP = Z_EPAR - 0.06                                      # E block skins stop under the coping
COP_IN = 0.30

BRICK, CONC, GLASS = "MAT_BrickRed", "MAT_Concrete", "MAT_GlassDark"
WHITE, DARK, LIGHT = "MAT_WhiteMetal", "MAT_MetalDark", "MAT_MetalPanel"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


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


mat(CONC, (0.72, 0.66, 0.55), 0.8)                         # light buff concrete bands / lintels (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)      # dark residential windows (shared)
mat(DARK, (0.25, 0.26, 0.27), 0.6, 0.3)                    # dark window frames, doors, fascias, seam roof (shared)
mat(WHITE, (0.88, 0.88, 0.86), 0.35, 0.2)                  # window AC units, condenser (shared)
assert all(n in bpy.data.materials for n in (BRICK, LIGHT))   # from massing.py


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

    def s_of(s, u=None, v=None):
        (ua, va), (ub, vb) = s.a, s.b
        if u is not None:
            return (u - ua) / (ub - ua) * s.L
        return (v - va) / (vb - va) * s.L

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
    """Flat skin face at w_out with rectangular holes (a, b, za, zb); each hole gets reveals back to w_in."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            clip = (h[0] < s0 - 1e-6, h[1] > s1 + 1e-6, h[2] < z0 - 1e-6, h[3] > z1 + 1e-6)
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


def spans_without(cuts, s0, s1):
    out, u = [], s0
    for a, b in sorted(cuts):
        if a > u:
            out.append((u, a))
        u = max(u, b)
    if s1 > u:
        out.append((u, s1))
    return out


# ------------------------------------------------------------------ openings / wall detail
def window(W, sc, width, za, zh, lights=1, ac=False, sill=True, w_face=OFF):
    """deep-set dark-framed window (Street View: dark bronze frames, often stacked lights with transom bars), a brick
    rowlock sill, optionally a window AC unit in the lowest light"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    gw = G_W
    W.mb.rect_w(a, b, za, zh, gw, 1, GLASS)
    fw, d = 0.05, 0.04
    W.db.box(a, b, gw, gw + d, zh - fw, zh, DARK, "FD")
    W.db.box(a, b, gw, gw + d, za, za + fw, DARK, "FT")
    W.db.box(a, a + fw, gw, gw + d, za, zh, DARK, "FR")
    W.db.box(b - fw, b, gw, gw + d, za, zh, DARK, "FL")
    for k in range(1, lights):
        z = za + (zh - za) * k / lights
        W.db.box(a, b, gw, gw + d, z - 0.035, z + 0.035, DARK, "FTD")
    if width > 1.3:
        W.db.box(sc - 0.03, sc + 0.03, gw, gw + d, za, zh, DARK, "FLR")
    if sill:
        W.db.box(a - 0.04, b + 0.04, 0.0, w_face + 0.04, za - 0.10, za + 0.02, BRICK, "FTLR")
    if ac:
        x0 = sc - min(0.33, width / 2 - 0.02)
        W.db.box(x0, x0 + min(0.66, width - 0.04), gw - 0.05, w_face + 0.26, za + 0.01, za + 0.42, WHITE, "FTDLR")


def slot(W, sc, width, za, zh, bars, acs=()):
    """full-height slot window of a projecting bay / stair: stacked lights, a dark spandrel bar at each floor"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    gw = G_W
    W.mb.rect_w(a, b, za, zh, gw, 1, GLASS)
    d = 0.05
    W.db.box(a, b, gw, gw + d, zh - 0.06, zh, DARK, "FD")
    W.db.box(a, b, gw, gw + d, za, za + 0.06, DARK, "FT")
    W.db.box(a, a + 0.05, gw, gw + d, za, zh, DARK, "FR")
    W.db.box(b - 0.05, b, gw, gw + d, za, zh, DARK, "FL")
    for z in bars:
        W.db.box(a, b, gw, gw + d, z - 0.18, z + 0.18, DARK, "FTD")          # dark spandrel panel at the floor
    for z in acs:
        W.db.box(a + 0.02, b - 0.02, gw - 0.05, OFF + 0.24, z, z + 0.40, WHITE, "FTDLR")
    W.db.box(a - 0.04, b + 0.04, 0.0, OFF + 0.04, za - 0.10, za + 0.02, BRICK, "FTLR")


def door(W, sc, width, zs, height=2.15, glazed=False, double=False, light=True):
    """door in a brick reveal: dark metal service door (or a dark-framed glazed door), concrete step, wall light"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    gw = G_W
    W.mb.rect_w(a, b, zs, zt, gw, 1, GLASS if glazed else DARK)
    d = 0.06
    W.db.box(a, b, gw, gw + d, zt - 0.07, zt, DARK, "FD")
    W.db.box(a, a + 0.07, gw, gw + d, zs, zt, DARK, "FR")
    W.db.box(b - 0.07, b, gw, gw + d, zs, zt, DARK, "FL")
    if double:
        W.db.box(sc - 0.03, sc + 0.03, gw, gw + d, zs, zt, DARK, "FLR")
    if glazed:
        W.db.box(a, b, gw, gw + d, zs, zs + 0.22, DARK, "FT")
    W.mb.box(a - 0.15, b + 0.15, 0.0, OFF + 0.45, zs - 0.30, zs + 0.01, CONC, "FTLR")      # concrete step / landing
    if light:
        W.db.box(b + 0.25, b + 0.45, OFF, OFF + 0.12, zt + 0.10, zt + 0.32, DARK, "FTDLR")


def louvre(W, sc, width, za, zh, n=4):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, DARK)
    for k in range(n):
        z = za + (zh - za) * (k + 0.5) / n
        W.db.box(a, b, G_W, G_W + 0.07, z - 0.03, z + 0.03, LIGHT, "FTD")


def band(W, s0, s1, z0, z1, proud=0.03):
    """light concrete band / lintel course, set slightly proud of the brick skin"""
    W.mb.box(s0, s1, OFF - 0.01, OFF + proud, z0, z1, CONC, "FTDLR")


def storefront(W, s0, s1, zs, zt, bays):
    W.holes.append((s0, s1, zs, zt))
    gw = G_W
    W.mb.rect_w(s0, s1, zs, zt, gw, 1, GLASS)
    d = 0.07
    W.db.box(s0, s1, gw, gw + d, zt - 0.08, zt, DARK, "FD")
    W.db.box(s0, s1, gw, gw + d, zs, zs + 0.25, DARK, "FT")
    zr = zs + 2.15
    W.db.box(s0, s1, gw, gw + d, zr - 0.04, zr + 0.04, DARK, "FTD")
    for k in range(bays + 1):
        x = s0 + (s1 - s0) * k / bays
        W.db.box(max(s0, x - 0.05), min(s1, x + 0.05), gw, gw + d, zs, zt, DARK, "FLR")


def round_grille(W, sc, zc, r=0.42, depth=0.22, n=10):
    """round wall exhaust grille with a light rim (E block N face, over the double door)"""
    pts = [(sc + r * math.cos(2 * math.pi * j / n), zc + r * math.sin(2 * math.pi * j / n)) for j in range(n)]
    w0, w1 = OFF, OFF + depth
    for j in range(n):
        (s1_, z1_), (s2_, z2_) = pts[j], pts[(j + 1) % n]
        W.db.face([(s1_, w0, z1_), (s2_, w0, z2_), (s2_, w1, z2_), (s1_, w1, z1_)],
                  ((s1_ + s2_) / 2 - sc, 0, (z1_ + z2_) / 2 - zc), LIGHT)
    W.db.face([(s_, w1, z_) for s_, z_ in pts], (0, 1, 0), DARK)


def trap(W, s0, s1, z0, zt0, zt1, m=BRICK, w=OFF):
    """plain wall face with a sloped top (shed side walls): zt0 at s0, zt1 at s1 (a triangle when one side is 0)"""
    if s1 - s0 < 1e-3:
        return
    pts = [(s0, w, z0), (s1, w, z0)]
    if zt1 - z0 > 1e-3:
        pts.append((s1, w, zt1))
    if zt0 - z0 > 1e-3:
        pts.append((s0, w, zt0))
    if len(pts) >= 3:
        W.mb.face(pts, (0, 1, 0), m)


def clerestory(W, s0, s1, za, zh, z_top, depth=0.45):
    """glazed shed high face (Morewood Ave 2017 pano): glazing with dark mullions under a deep dark fascia whose soffit
    overhangs the glass; brick cheeks either side"""
    W.holes.append((s0, s1, za, z_top + 1.0))
    gw = G_W
    W.mb.rect_w(s0, s1, za, zh, gw, 1, GLASS)
    n = max(2, round((s1 - s0) / 1.15))
    for k in range(n + 1):
        x = s0 + (s1 - s0) * k / n
        W.db.box(max(s0, x - 0.04), min(s1, x + 0.04), gw, gw + 0.05, za, zh, DARK, "FLR")
    W.db.box(s0, s1, gw, gw + 0.05, za, za + 0.06, DARK, "FT")
    W.mb.rect_z(s0, s1, gw, OFF, za, 1, LIGHT)                                   # metal sill flashing
    W.mb.rect_s(s0, gw, OFF, za, zh, 1, BRICK)
    W.mb.rect_s(s1, gw, OFF, za, zh, -1, BRICK)
    W.mb.box(s0 - 0.10, s1 + 0.10, gw, OFF + depth, zh, z_top, DARK, "FDLR")    # deep fascia + soffit


def cap(W, s0, s1, z0, z1, w_in=COP_IN, w_out=OFF + 0.04, m=LIGHT):
    """metal coping over the skin and the roof edge"""
    W.db.box(s0, s1, -w_in, w_out, z0, z1, m, "FBTDLR")


def sloped_cap(W, s0, s1, za, zb, w_in=0.25, t=0.10, m=DARK):
    """dark fascia + coping along a sloped shed edge (za at s0, zb at s1)"""
    w_out = OFF + 0.05
    W.db.face([(s0, w_out, za - t), (s1, w_out, zb - t), (s1, w_out, zb + 0.02), (s0, w_out, za + 0.02)], (0, 1, 0), m)
    W.db.face([(s0, -w_in, za + 0.02), (s1, -w_in, zb + 0.02), (s1, w_out, zb + 0.02), (s0, w_out, za + 0.02)],
              (0, 0, 1), m)


# ================================================================== walls
# Each wall: (name, side, a (u,v), b (u,v), z0 ('G' = DEM - 0.35, or a number), z_top, ext at a, ext at b)
# ext: +OFF at a convex corner, -OFF at a concave one / where it meets a taller volume, 0 where it butts into one.
P = +OFF
N_ = -OFF
WALLS = {}


def wall(name, side, a, b, z0, z1, e0, e1):
    w = Wall(name, a, b)
    w.side, w.z0, w.z1, w.e0, w.e1 = side, z0, z1, e0, e1
    w.cuts = []
    w.extra = []
    WALLS[name] = w
    return w


# ---- W block (flat roof 24.60), CCW from the SW wing's SW corner
wall("WingS_W", "S", (229.10, 193.80), (235.90, 193.80), "G", Z_WTOP, P, P)
wall("WingS_step", "E", (235.90, 193.80), (235.90, 195.70), "G", Z_WTOP, P, N_)
wall("WingS_E", "S", (235.90, 195.70), (240.65, 195.70), "G", Z_WTOP, N_, P)
wall("Wing_E", "E", (240.65, 195.70), (240.65, 203.20), "G", Z_WTOP, P, N_)
wall("Court_S", "S", (240.65, 203.20), (250.40, 203.20), "G", Z_WTOP, N_, P)
wall("WBlk_E", "E", (250.40, 203.20), (250.40, 207.20), "G", Z_WTOP, P, N_)
wall("WBlk_N", "N", (250.40, 215.00), (230.00, 215.00), "G", Z_WTOP, P, P)
wall("WBlk_W2", "W", (230.00, 215.00), (230.00, 211.20), 19.20, Z_WTOP, P, N_)
wall("WBlk_ret", "N", (230.00, 211.20), (228.60, 211.20), 18.90, Z_WTOP, N_, P)
wall("WBlk_W", "W", (228.60, 211.20), (228.60, 203.00), 19.15, 27.30, P, P)      # incl. the W shed's high face
wall("WBlk_retS", "S", (228.60, 203.00), (229.10, 203.00), 19.15, Z_WTOP, P, N_)
wall("Wing_W", "W", (229.10, 203.00), (229.10, 193.80), "G", Z_WTOP, N_, P)
# ---- sheds on the W block (side walls with sloped tops are 'trap' faces; walls start at the W block roof)
wall("ShedW_S", "S", (228.60, 203.00), (234.50, 203.00), Z_W - 0.02, None, P, P)
wall("ShedW_E", "E", (234.50, 203.00), (234.50, 211.20), Z_W - 0.02, 25.55, P, P)
wall("ShedW_N", "N", (234.50, 211.20), (228.60, 211.20), Z_W - 0.02, None, P, P)
wall("ShedS_S", "S", (242.60, 203.20), (250.40, 203.20), Z_W - 0.02, 27.45, P, P)  # high face to the courtyard
wall("ShedS_E", "E", (250.40, 203.20), (250.40, 207.20), Z_W - 0.02, None, P, 0.0)
wall("ShedS_N", "N", (250.40, 209.80), (242.60, 209.80), Z_W - 0.02, 25.50, 0.0, P)
wall("ShedS_W", "W", (242.60, 209.80), (242.60, 203.20), Z_W - 0.02, None, P, P)
# ---- E block (flat roof 27.25, parapet 27.48), CCW from its SW corner
wall("EBlk_S", "S", (250.40, 207.20), (268.00, 207.20), "G", Z_ETOP, N_, P)
wall("EBlk_S_ret", "E", (268.00, 207.20), (268.00, 210.00), "G", Z_ETOP, P, N_)
wall("EBlk_S2", "S", (268.00, 210.00), (275.10, 210.00), "G", Z_ETOP, N_, P)
wall("EBlk_E", "E", (275.10, 210.00), (275.10, 215.30), "G", Z_ETOP, P, N_)
wall("EBlk_E_ret", "S", (275.10, 215.30), (276.70, 215.30), "G", Z_ETOP, N_, P)
wall("EBlk_E2", "E", (276.70, 215.30), (276.70, 221.90), "G", Z_ETOP, P, P)
wall("EBlk_N2", "N", (276.70, 221.90), (266.00, 221.90), "G", Z_ETOP, P, N_)
wall("EBlk_N_ret", "E", (266.00, 221.90), (266.00, 223.10), "G", Z_ETOP, N_, P)
wall("EBlk_N", "N", (266.00, 223.10), (259.60, 223.10), "G", Z_ETOP, P, P)
wall("EBlk_NW_up", "W", (259.60, 223.10), (259.60, 219.40), 21.80, Z_ETOP, P, N_)
wall("EBlk_N1_up", "N", (259.60, 219.40), (252.60, 219.40), 21.80, Z_ETOP, N_, P)
wall("EBlk_W_well", "W", (252.60, 217.00), (252.60, 214.60), "G", Z_ETOP, 0.0, N_)
wall("EBlk_well_N", "N", (252.60, 214.60), (250.40, 214.60), "G", Z_ETOP, N_, P)
wall("EBlk_W_up", "W", (250.40, 214.60), (250.40, 207.20), Z_W - 0.02, Z_ETOP, P, P)
# ---- projecting bays (to 28.13): front + two returns each
BAYS = {b[0]: b[1:] for b in MS["BAYS"]}
for nm, (u0, u1, v0, v1) in BAYS.items():
    k = nm[-2:]
    if k[0] == "S":
        wall(f"Bay{k}_W", "S", (u0, v1 - 0.20), (u0, v0), "G", Z_BAY - 0.06, 0.0, P)
        wall(f"Bay{k}_S", "S", (u0, v0), (u1, v0), "G", Z_BAY - 0.06, P, P)
        wall(f"Bay{k}_E", "S", (u1, v0), (u1, v1 - 0.20), "G", Z_BAY - 0.06, P, 0.0)
    else:
        z0 = "G" if k == "N2" else 21.80
        wall(f"Bay{k}_E", "N", (u1, v0 + 0.20), (u1, v1), z0, Z_BAY - 0.06, 0.0, P)
        wall(f"Bay{k}_N", "N", (u1, v1), (u0, v1), z0, Z_BAY - 0.06, P, P)
        wall(f"Bay{k}_W", "N", (u0, v1), (u0, v0 + 0.20), z0, Z_BAY - 0.06, P, 0.0)
# ---- chimney stack (29.15)
CH = MS["CHIMNEY"]
wall("Chim_S", "N", (CH[1], CH[3]), (252.60, CH[3]), "G", CH[5] - 0.06, P, 0.0)
wall("Chim_W", "W", (CH[1], CH[4]), (CH[1], CH[3]), "G", CH[5] - 0.06, P, P)
wall("Chim_N", "N", (CH[2], CH[4]), (CH[1], CH[4]), "G", CH[5] - 0.06, 0.0, P)
# ---- annexes
wall("AnxNW_W", "W", (252.60, 223.50), (252.60, 219.75), "G", 22.60, 0.0, 0.0)
wall("AnxNW_N", "N", (259.60, 223.50), (257.60, 223.50), "G", 22.60, P, 0.0)
wall("AnxNWx_E", "N", (257.60, 223.50), (257.60, 226.90), "G", None, 0.0, P)
wall("AnxNWx_N", "N", (257.60, 226.90), (252.40, 226.90), "G", 21.20, P, P)
wall("AnxNWx_W", "N", (252.40, 226.90), (252.40, 223.50), "G", None, P, 0.0)
wall("AnxW1_W", "W", (226.00, 211.20), (226.00, 203.00), "G", 19.95, 0.0, P)
wall("AnxW1_S", "W", (226.00, 203.00), (228.60, 203.00), "G", 19.20, P, 0.0)
wall("AnxW2_W", "W", (226.00, 218.00), (226.00, 211.20), "G", 18.40, P, 0.0)
wall("AnxW2_N", "N", (230.00, 218.00), (226.00, 218.00), "G", None, P, P)
wall("AnxW2_E", "N", (230.00, 215.00), (230.00, 218.00), "G", 19.30, 0.0, P)

# sloped tops (zt at s=0, zt at s=L) for the 'None' walls
SLOPED = {
    "ShedW_S": (27.30, 25.55), "ShedW_N": (25.55, 27.30),
    "ShedS_E": (27.45, 27.45 - 1.95 * 4.0 / 6.6), "ShedS_W": (25.50, 27.45),
    "AnxNWx_E": (22.20, 21.20), "AnxNWx_W": (21.20, 22.20),
    "AnxW2_N": (19.30, 18.40),
}

# ================================================================== openings per wall
W_ = WALLS


def su(w, u):
    return w.s_of(u=u)


def sv(w, v):
    return w.s_of(v=v)


def clip_row(w, sc, row, half=0.6):
    """a window row's sill must clear the grade by 0.35 m; returns None when it can't"""
    za, zh = row
    zg = max(w.g(sc - half, 1.0), w.g(sc + half, 1.0))
    za = max(za, zg + 0.35)
    return (za, zh) if zh - za > 0.6 else None


def rows(w, sc, width, R, lights=2, ac_rows=(), skip=()):
    for i, row in enumerate(R):
        if i in skip:
            continue
        r = clip_row(w, sc, row, width / 2)
        if r:
            window(w, sc, width, *r, lights=lights, ac=i in ac_rows)


# ---- W block
w = W_["WingS_W"]                       # SW wing S face (hidden by the Quad trees; assumed 2 columns)
for u in (231.40, 233.80):
    rows(w, su(w, u), 1.00, RW, ac_rows=(1,))
w = W_["WingS_E"]
rows(w, su(w, 238.30), 1.00, RW)
w = W_["Wing_E"]                        # courtyard E-facing wall of the wing (assumed)
for v in (197.80, 200.90):
    rows(w, sv(w, v), 1.00, RW)
w = W_["Court_S"]                       # courtyard S face: glazed lounge front at grade (assumed), 2 columns above
zs = w.ground(su(w, 243.0), su(w, 249.4), 1.0, max) + 0.12
storefront(w, su(w, 243.0), su(w, 249.4), zs, 18.05, 4)
# the 3rd storefront bay (u 246.2-247.8) is a glazed double door (INFERRED, review fix 4): meeting stiles, push bars, landing
sc = su(w, 247.0)
w.db.box(sc - 0.04, sc + 0.04, G_W, G_W + 0.07, zs, zs + 2.15, DARK, "FLR")
for dx in (-0.42, 0.42):
    w.db.box(sc + dx - 0.25, sc + dx + 0.25, G_W + 0.07, G_W + 0.12, zs + 0.95, zs + 1.03, DARK, "FTDLR")
w.mb.box(su(w, 246.05), su(w, 247.95), 0.0, OFF + 0.60, zs - 0.70, zs + 0.01, CONC, "FTLR")
for u in (244.10, 247.70):
    rows(w, su(w, u), 1.10, RW, skip=(0,), ac_rows=(2,))
band(w, su(w, 242.60) - 0.10, su(w, 249.9), 18.05, 18.40)
w = W_["WBlk_E"]
rows(w, sv(w, 205.20), 0.90, RW)
w = W_["WBlk_N"]                        # N face to the service drive (Street View N drive)
TOWER = (244.80, 248.60)                # projecting stair tower, top = the 25.47 lidar curb
w.cuts.append(tuple(sorted((su(w, TOWER[0]), su(w, TOWER[1])))))
door(w, su(w, 249.55), 0.95, w.g(su(w, 249.55)) + 0.12, light=False)           # by the transformer box
band(w, su(w, 250.40) + OFF, su(w, TOWER[1]), 20.60, 21.15)
window(w, su(w, 242.85), 0.75, *RW[0], lights=1)
for u in (242.85, ):
    for row in RW[1:]:
        window(w, su(w, u), 0.75, *row, lights=1)
door(w, su(w, 239.70), 0.95, w.g(su(w, 239.70)) + 0.12)
zsd_w = w.g(su(w, 237.90)) + 0.12
door(w, su(w, 237.90), 1.70, zsd_w, double=True, light=False)
round_grille(w, su(w, 235.85), zsd_w + 2.00, r=0.40)     # round exhaust grille W of the double door (N drive pano)
for u in (233.20, 236.40, 240.40):      # upper floors behind the N-drive tree (assumed)
    for i, row in enumerate(RW[1:]):
        window(w, su(w, u), 1.00, *row, lights=2, ac=(u == 236.40 and i == 0))
window(w, su(w, 232.00), 1.00, *RW[0], lights=2)
w = W_["WBlk_W2"]
window(w, sv(w, 213.10), 0.60, *RW[2], lights=2)
window(w, sv(w, 213.10), 0.60, 19.80, RW[1][1], lights=1)
w = W_["WBlk_W"]                        # W shed high face over the W block's W wall (Morewood Ave, 2017 pano)
window(w, sv(w, 204.60), 0.70, *RW[2], lights=2)
window(w, sv(w, 208.70), 1.10, *RW[2], lights=2, ac=True)
band(w, -OFF, w.L + OFF, 21.15, 21.65, proud=0.28)                  # deep projecting fascia (SV Sep 2022; review fix 5)
clerestory(w, sv(w, 210.70), sv(w, 203.50), 24.95, 26.85, 27.24)     # clerestory glazing under the dark fascia
w = W_["Wing_W"]                        # SW wing W face (2017 pano)
slot(w, sv(w, 202.20), 0.60, 18.60, 23.30, bars=[20.85])                         # stair strip at the N end
rows(w, sv(w, 198.10), 0.95, RW[1:], lights=2)
zs = w.ground(sv(w, 196.80), sv(w, 194.80), 1.0, max) + 0.12
window(w, sv(w, 195.80), 2.00, zs + 0.45, 17.20, lights=1, sill=True)              # wide ground-floor window
band(w, sv(w, 197.30), sv(w, 194.30), 17.20, 17.85)                                  # concrete lintel band
# street entrance 1063 Morewood Ave at the foot of the stair strip: dark-framed glazed door + sidelight under a buff
# concrete lintel (SV Morewood Ave, Sep 2022; review fix 1)
door(w, sv(w, 202.00), 1.00, w.g(sv(w, 202.00)) + 0.12, glazed=True)
band(w, sv(w, 203.00), sv(w, 201.20), 17.90, 18.40)
# ---- sheds
w = W_["ShedS_S"]                       # S shed high face to the courtyard: clerestory like the W shed (assumed)
clerestory(w, su(w, 243.00), su(w, 250.00), 25.05, 27.00, 27.39)
# bays: cut the main walls' skins where a bay stands in front of them
for wname, bays in (("EBlk_S", ("M_Bay_S1", "M_Bay_S2")), ("EBlk_S2", ("M_Bay_S3",)), ("EBlk_N2", ("M_Bay_N2",)),
                    ("EBlk_N1_up", ("M_Bay_N1",))):
    w = W_[wname]
    for b in bays:
        u0, u1 = BAYS[b][0], BAYS[b][1]
        w.cuts.append(tuple(sorted((su(w, u0) + 0.0, su(w, u1)))))
# ---- E block
EW = 1.00


def bay_slots(w, z_lo, acs_ok=True):
    """projecting bay front: two full-height slot windows near its edges (N drive Street View, bay N2)"""
    zf = [r[0] - 0.30 for r in RE[1:]]
    for f in (0.18, 0.82):
        sc = w.L * f
        za = max(z_lo, w.g(sc, 1.0) + 0.40)
        slot(w, sc, 0.55, za, 27.20, bars=[z for z in zf if z > za + 0.4],
             acs=[z + 0.35 for z in zf if z > za + 0.4][:1] if acs_ok else ())


for nm in BAYS:
    k = nm[-2:]
    w = W_[f"Bay{k}_{k[0]}"]
    bay_slots(w, RE[0][0] if k != "N1" else 22.40, acs_ok=k in ("N2", "S1", "S3"))
w = W_["EBlk_S"]                        # S face between the bays (hidden by trees; assumed one column per pier)
for u in (252.40, 260.10, 266.80):
    rows(w, su(w, u), 1.00, RE, ac_rows=(1,) if u == 260.10 else ())
w = W_["EBlk_S_ret"]
rows(w, sv(w, 208.60), 0.80, RE)
w = W_["EBlk_S2"]
rows(w, su(w, 274.15), 0.90, RE, skip=(0,))
# Quad entrance E of bay S3 (INFERRED: sparse lidar returns 2.0-2.6 m above grade under the tree crown = a thin canopy;
# review fix 4). Glazed door here; the flat canopy is in F_Roof_detail.
door(w, su(w, 274.15), 1.00, w.g(su(w, 274.15)) + 0.12, glazed=True, light=False)
w = W_["EBlk_N2"]                       # N face E part: a service door near the E end (E pano), one column (assumed)
door(w, su(w, 275.30), 0.95, w.g(su(w, 275.30)) + 0.12)
rows(w, su(w, 267.50), 0.90, RE[1:])
w = W_["EBlk_N"]                        # the N entrance front (N drive pano, heading 204)
door(w, su(w, 265.10), 0.95, w.g(su(w, 265.10)) + 0.12, light=False)
zsd = w.g(su(w, 262.40)) + 0.12
door(w, su(w, 262.40), 1.75, zsd, double=True, light=False)
round_grille(w, su(w, 262.40), zsd + 2.75)
w.db.box(su(w, 262.40) + 0.55, su(w, 262.40) + 1.05, OFF, OFF + 0.05, zsd + 2.85, zsd + 3.15, CONC, "FTDLR")
for sc in (su(w, 262.40) - 1.20, su(w, 262.40) + 1.20):
    w.db.box(sc - 0.10, sc + 0.10, OFF, OFF + 0.12, zsd + 2.25, zsd + 2.47, DARK, "FTDLR")
for u in (261.00, 264.40):
    for row in RE[1:]:
        window(w, su(w, u), 0.90, *row, lights=2)
w = W_["EBlk_W_well"]                   # tall dark slot in the light well E of the chimney
slot(w, w.L * 0.5, 0.55, 19.40, 26.80, bars=[21.60, 24.60])
w = W_["EBlk_W_up"]                     # E block W face over the W block roof: band + top-floor windows
band(w, sv(w, 214.60) + OFF, sv(w, 209.90), 24.62, 24.95)
for v in (211.30, 213.40):
    window(w, sv(w, v), 0.95, 25.25, 26.85, lights=2, ac=(v == 211.30))
# ---- annexes
w = W_["AnxNW_W"]
louvre(w, sv(w, 221.60), 1.10, 19.90, 20.80)
w = W_["AnxNWx_E"]
window(w, sv(w, 225.20), 0.90, 18.90, 20.50, lights=2)
w = W_["AnxW1_W"]                       # one-storey W annex on Morewood Ave (2017 pano)
for v in (205.60, 209.10):
    za = w.g(sv(w, v), 1.0) + 0.90
    window(w, sv(w, v), 1.00, za, 18.30, lights=2)
band(w, -0.0, w.L + OFF, 18.85, 19.30)
w = W_["AnxW1_S"]
# concrete-clad fascia capping the W1 annex's S end (SV Sep 2022; lidar rim 19.8-20.1 along v 203.0-203.35; review fix 5)
w.db.box(-OFF, w.L, -0.38, OFF + 0.20, 19.20, 20.05, CONC, "FBTDLR")
window(w, w.L * 0.5, 0.90, w.g(w.L * 0.5) + 0.90, 18.30, lights=2)
w = W_["AnxW2_W"]                       # blank brick with one wall light (SV Sep 2022; review fix 3)
w.db.box(sv(w, 214.70) - 0.10, sv(w, 214.70) + 0.10, OFF, OFF + 0.12, 17.50, 17.72, DARK, "FTDLR")

# ================================================================== build every wall
for name, w in WALLS.items():
    s0 = -OFF if w.e0 > 0 else (OFF if w.e0 < 0 else 0.0)
    s1 = w.L + (OFF if w.e1 > 0 else (-OFF if w.e1 < 0 else 0.0))
    z0 = (w.ground(w=1.0) - 0.35) if w.z0 == "G" else w.z0
    if name in SLOPED:
        za, zb = SLOPED[name]
        zm = min(za, zb)
        if w.holes and zm - z0 > 0.5:
            skin(w.mb, s0, s1, z0, zm, w.holes, BRICK, OFF, G_W)
            trap(w, s0, s1, zm, za, zb)
        else:
            trap(w, s0, s1, z0, za, zb)
        sloped_cap(w, s0, s1, za, zb)
    else:
        for a_, b_ in spans_without(w.cuts, s0, s1):
            skin(w.mb, a_, b_, z0, w.z1, w.holes, BRICK, OFF, G_W)
    emit(w, w.side)

# ---- N stair tower on the W block (proud 0.35 of the skin, top = lidar curb 25.47)
w = W_["WBlk_N"]
tw = Wall("WBlk_N_tower", (TOWER[1], 215.0), (TOWER[0], 215.0))
WO = OFF + 0.35
z0 = tw.ground(w=1.0) - 0.35
sc = tw.s_of(u=246.85)
tw.holes.append((sc - 0.50, sc + 0.50, 19.40, 23.60))
tw.mb.rect_w(sc - 0.50, sc + 0.50, 19.40, 23.60, G_W + 0.35, 1, GLASS)
for k in (1, 2):
    z = 19.40 + 4.20 * k / 3
    tw.db.box(sc - 0.5, sc + 0.5, G_W + 0.35, G_W + 0.40, z - 0.035, z + 0.035, DARK, "FTD")
for a_, b_ in ((sc - 0.5, sc - 0.45), (sc + 0.45, sc + 0.5)):
    tw.db.box(a_, b_, G_W + 0.35, G_W + 0.40, 19.40, 23.60, DARK, "FLR")
tw.db.box(sc - 0.5, sc + 0.5, G_W + 0.35, G_W + 0.40, 23.55, 23.60, DARK, "FD")
tw.db.box(sc - 0.30, sc + 0.30, G_W + 0.30, WO + 0.24, 19.42, 19.82, WHITE, "FTDLR")             # window AC unit
tw.db.box(sc - 0.54, sc + 0.54, 0.0, WO + 0.04, 19.30, 19.42, BRICK, "FTLR")
skin(tw.mb, -OFF, tw.L + OFF, z0, 25.40, tw.holes, BRICK, WO, G_W + 0.35)
tw.mb.rect_s(-OFF, OFF, WO, z0, 25.40, -1, BRICK)
tw.mb.rect_s(tw.L + OFF, OFF, WO, z0, 25.40, 1, BRICK)
tw.db.box(-OFF - 0.02, tw.L + OFF + 0.02, -1.20, WO + 0.04, 25.38, 25.50, LIGHT, "FBTDLR")         # coping
emit(tw, "N")

# ---- copings: W block edges (24.62-24.72, light metal), E block parapet (27.40-27.52) and bay tops (28.07-28.17),
# the sheds' flat high edges and their low eaves
COP = {"W": (Z_W + 0.02, Z_W + 0.12), "E": (Z_EPAR - 0.08, Z_EPAR + 0.04), "B": (Z_BAY - 0.06, Z_BAY + 0.04),
       "C": (CH[5] - 0.06, CH[5] + 0.04), "A": (22.55, 22.67), "A1": (19.90, 20.02),
       "SW": (27.24, 27.36), "SS": (27.39, 27.51), "SWe": (25.49, 25.61), "SSn": (25.44, 25.56)}
CAPS = {"WingS_W": "W", "WingS_step": "W", "WingS_E": "W", "Wing_E": "W", "Court_S": "W", "WBlk_N": "W",
        "WBlk_W2": "W", "Wing_W": "W", "WBlk_W": "SW", "ShedS_S": "SS", "ShedW_E": "SWe", "ShedS_N": "SSn",
        "EBlk_S": "E", "EBlk_S_ret": "E", "EBlk_S2": "E", "EBlk_E": "E", "EBlk_E_ret": "E", "EBlk_E2": "E",
        "EBlk_N2": "E", "EBlk_N_ret": "E", "EBlk_N": "E", "EBlk_NW_up": "E", "EBlk_N1_up": "E", "EBlk_W_well": "E",
        "EBlk_well_N": "E", "EBlk_W_up": "E", "Chim_S": "C", "Chim_W": "C", "Chim_N": "C",
        "AnxNW_W": "A", "AnxNW_N": "A", "AnxW1_W": "A1"}
for nm in BAYS:
    k = nm[-2:]
    for sfx in ("W", "S", "E", "N"):
        if f"Bay{k}_{sfx}" in WALLS:
            CAPS[f"Bay{k}_{sfx}"] = "B"
capmb = {}
for name, key in CAPS.items():
    w = W_[name]
    cw = Wall(name + "_cap", w.a, w.b)
    e0 = -COP_IN if w.e0 > 0 else (COP_IN if w.e0 < 0 else 0.0)
    e1 = (OFF + 0.04) if w.e1 > 0 else (-(OFF + 0.04) if w.e1 < 0 else 0.0)
    z0, z1 = COP[key]
    z1 += 0.002 * (len(capmb) % 2)
    cap(cw, e0, w.L + e1, z0, z1, m=LIGHT if key != "C" else DARK)
    capmb[name] = cw
    ob =bpy.data.objects.new(f"F_{name}_coping", cw.db.mesh(f"F_{name}_coping"))
    coll(DETAIL).objects.link(ob)
    ob.matrix_world = cw.M
    ob["cm_collide"] = 0

# ================================================================== ROOFS + roof / free-standing detail (world builder)
rf = MB()


def fxyz(P_, N, m):
    rf.face_xyz([Vector(p) for p in P_], Vector(N), m)


def gbox(u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        fxyz([(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m)
    if "T" in sides:
        fxyz([(p.x, p.y, z1) for p in c], (0, 0, 1), m)
    if "D" in sides:
        fxyz([(p.x, p.y, z0) for p in c], (0, 0, -1), m)


def seam_roof(u0, u1, v0, v1, ax, za, zb, pitch, m, lift=0.02, rib=0.05, h=0.05):
    """standing seams on a sloped roof: ribs running down the slope every `pitch` m"""
    def zt(u, v):
        return (za + (zb - za) * ((u - u0) / (u1 - u0) if ax == "u" else (v - v0) / (v1 - v0))) + lift
    if ax == "u":       # slope along u: ribs at constant v
        n = int((v1 - v0) / pitch)
        for k in range(1, n + 1):
            v = v0 + (v1 - v0) * k / (n + 1)
            pts = [(*G(u0, v - rib / 2), zt(u0, v)), (*G(u1, v - rib / 2), zt(u1, v)),
                   (*G(u1, v + rib / 2), zt(u1, v)), (*G(u0, v + rib / 2), zt(u0, v))]
            fxyz([(x, y, z + h) for x, y, z in pts], (0, 0, 1), m)
            fxyz([pts[0], pts[1], (pts[1][0], pts[1][1], pts[1][2] + h), (pts[0][0], pts[0][1], pts[0][2] + h)],
                 tuple(Vector((*G(0, -1), 0)) - Vector((*G(0, 0), 0))), m)
            fxyz([pts[3], pts[2], (pts[2][0], pts[2][1], pts[2][2] + h), (pts[3][0], pts[3][1], pts[3][2] + h)],
                 tuple(Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0))), m)
    else:               # slope along v: ribs at constant u
        n = int((u1 - u0) / pitch)
        for k in range(1, n + 1):
            u = u0 + (u1 - u0) * k / (n + 1)
            pts = [(*G(u - rib / 2, v0), zt(u, v0)), (*G(u - rib / 2, v1), zt(u, v1)),
                   (*G(u + rib / 2, v1), zt(u, v1)), (*G(u + rib / 2, v0), zt(u, v0))]
            fxyz([(x, y, z + h) for x, y, z in pts], (0, 0, 1), m)
            fxyz([pts[0], pts[1], (pts[1][0], pts[1][1], pts[1][2] + h), (pts[0][0], pts[0][1], pts[0][2] + h)],
                 tuple(Vector((*G(-1, 0), 0)) - Vector((*G(0, 0), 0))), m)
            fxyz([pts[3], pts[2], (pts[2][0], pts[2][1], pts[2][2] + h), (pts[3][0], pts[3][1], pts[3][2] + h)],
                 tuple(Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0))), m)


# shed tops: light standing-seam metal (Google obliques: light grey); NW annex extension: dark blue-grey standing seam
for nm, u0, u1, v0, v1, ax, za, zb in MS["SHEDS"]:
    seam_roof(u0, u1, v0, v1, ax, za, zb, 0.60, LIGHT)
seam_roof(252.40, 257.60, 223.50, 226.90, "v", 22.20, 21.20, 0.55, DARK, lift=0.0, h=0.04)
# dark metal over-sheet on the NW extension's roof plane (a thin slab just above the membrane top)
c4 = [(252.35, 223.50), (257.65, 223.50), (257.65, 226.98), (252.35, 226.98)]
zt_ = lambda v: 22.20 + (21.20 - 22.20) * (v - 223.50) / 3.40
fxyz([(*G(u, v), zt_(min(v, 226.90)) + 0.01) for u, v in c4], (0, 0, 1), DARK)
# rooftop unit: louvre band and a dark top grille
gbox(260.45, 261.55, 213.45, 217.30, 27.70, 27.95, DARK, "SNEW")
# W block rooftop unit (M_Vent_1, review fix 2): dark louvre band
gbox(235.95, 237.15, 204.45, 208.25, 25.15, 25.40, DARK, "SNEW")
# small vent at the E block N parapet: 28.1 lidar returns (review fix 6)
gbox(262.50, 263.00, 220.40, 221.20, Z_E - 0.02, 28.11, LIGHT, "SNEWT")
# Quad entrance canopy E of bay S3 (inferred, review fix 4): flat 0.15 m slab
gbox(273.10, 275.10, 208.80, 210.00, 20.45, 20.60, DARK, "SNEWTD")
# small roof hatches / vents on the E block (curb boxes, common on such roofs; under 0.4 m)
for u, v in ((265.0, 215.0), (271.5, 216.5)):
    gbox(u - 0.35, u + 0.35, v - 0.35, v + 0.35, Z_E - 0.02, Z_E + 0.30, LIGHT, "SNEWT")
# chimney: dark metal cap
gbox(CH[1] - 0.04, CH[2] + 0.02, CH[3] - 0.04, CH[4] + 0.04, CH[5] - 0.05, CH[5] + 0.05, DARK, "SNEWTD")
# green transformer box in front of the W block's N door (N drive pano) and the NE condenser / meter box (E pano)
zg_ = min(gz(*G(u, v)) for u in (249.0, 250.2) for v in (216.0, 217.0))
gbox(248.70, 250.30, 215.70, 216.90, zg_ - 0.05, zg_ + 1.35, "MAT_MetalPanel", "SNEWT")
zg_ = min(gz(*G(u, v)) for u in (275.6, 276.4) for v in (222.3, 223.0))
gbox(275.50, 276.40, 222.20, 222.95, zg_ - 0.05, zg_ + 0.85, WHITE, "SNEWT")
zg_ = min(gz(*G(277.0, v)) for v in (219.5, 220.5))
gbox(276.82, 277.02, 219.60, 220.30, zg_ + 1.10, zg_ + 1.80, LIGHT, "SNEWT")
ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)
ob["cm_collide"] = 0
rf = None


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
print("MATS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials if m}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
