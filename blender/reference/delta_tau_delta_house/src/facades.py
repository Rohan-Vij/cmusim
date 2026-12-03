# Delta Tau Delta House (Margaret Morrison Greek Row, OSM way/27591621) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/delta_tau_delta_house.blend \
#       --python blender/reference/delta_tau_delta_house/src/facades.py
# 1. re-execs massing.py (rebuilds DELTA_TAU_DELTA_HOUSE_MASSING; no verify / save), 2. rebuilds every other child
# collection of DELTA_TAU_DELTA_HOUSE (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every wall gets a brick skin OFF proud of its massing face with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   - Street View Nov 2024, pano A at world (549.51, -327.82) (G u 330.62, v -547.83), heading 152, square onto the
#     street front: the whole N elevation from the street to the parapet.  Columns were measured by casting the pixel
#     columns onto the frame / storefront / wall planes (pinhole, vertical fov 80 -> f = 381 px; the DTD wall edges
#     land on u 323.06 / 338.00 against the lidar 322.72 / 338.00), rows by fitting pitch 4.4 deg and eye 20.73 to
#     three lidar heights (parapet 31.62, beam 26.65, street 18.45; rms 0.2 m).
#   - Street View Nov 2024, pano B at (550.5, -331.5) heading 120 from the W end: the W end pier, the street stair
#     slot behind it (straight flight rising S under a soffit), the frame bays in perspective, the link and the row.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +28.07 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "delta_tau_delta_house", "DELTA_TAU_DELTA_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
B, PD, FR, LK, LS = MS["BODY"], MS["PODIUM"], MS["FRAME"], MS["LINK"], MS["LINK_STAIR"]
SHOP_U0, SHOP_V, BAND_Z = MS["SHOP_U0"], MS["SHOP_V"], MS["BAND_Z"]
FRAME_W, END_PIER, BAY, GWE = MS["FRAME_W"], MS["END_PIER"], MS["BAY"], MS["GAP_WALK_E"]
UW, UE, VS, VN = B["u0"], B["u1"], B["v0"], B["v1"]          # 322.72 / 338.00 / -575.68 / -559.90

OFF, G_W = 0.10, 0.03              # brick skin / glass plane (w, metres outward of the massing face)
DECK = PD["top"]                   # terrace deck 23.05
# Window rows (sill, head).  Pano A: top row 29.61 / 30.53; through the frame the 2nd row shows its sill at ~26.6
# and the 1st row its head at ~25.4 (the rest is hidden by the beam and the terrace parapet).  Three floors of about
# 2.75 m over the terrace (23.10 / 25.85 / 28.60), sills ~0.95-1.1 over the floors.
R1, R2, R3 = (24.25, 25.35), (26.75, 27.85), (29.55, 30.60)
CAP_Z0, CAP_Z1 = 31.50, 31.68      # coping cap over the parapet (massing parapet top 31.62)

BRICK, BROWN, CONC, METAL = "MAT_BrickRed", "MAT_BrickBrown", "MAT_Concrete", "MAT_MetalGrey"
GLASS, DARK = "MAT_GlassDark", "MAT_MullionDark"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # windows + shop glass (shared, Margaret Morrison Apts)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                  # window / storefront frames, rails, passage voids (shared)
assert all(n in bpy.data.materials for n in (BRICK, BROWN, CONC, METAL, "MAT_RoofMembrane"))   # from massing.py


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
        """bar from (sc, w0, z0) to (sc, w1, z1) (a sloped handrail): half width hs in s, half height hz"""
        P = [(sc - hs, w0, z0 - hz), (sc + hs, w0, z0 - hz), (sc + hs, w0, z0 + hz), (sc - hs, w0, z0 + hz)]
        Q = [(sc - hs, w1, z1 - hz), (sc + hs, w1, z1 - hz), (sc + hs, w1, z1 + hz), (sc - hs, w1, z1 + hz)]
        nz = (0, -(z1 - z0), (w1 - w0))
        s.face([P[3], P[2], Q[2], Q[3]], nz, m)
        s.face([P[0], P[1], Q[1], Q[0]], (0, -nz[1], -nz[2]), m)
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
    w_in. A "stepped" hole (a door) gets no bottom reveal (its threshold is the floor)."""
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


def window(W, sc, width, za, zh, mull=False):
    """punched window centred at s = sc: hole in the skin, dark glass, dark aluminium frame (pano A: dark frames,
    the wide units split in two), a concrete sill.  No lintel: the 1970s brick runs plain over the heads."""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    gw = G_W
    W.mb.rect_w(a, b, za, zh, gw, 1, GLASS)
    fw, d = 0.05, 0.05
    W.db.box(a, b, gw, gw + d, zh - fw, zh, DARK, "FD")
    W.db.box(a, b, gw, gw + d, za, za + fw, DARK, "FT")
    W.db.box(a, a + fw, gw, gw + d, za + fw, zh - fw, DARK, "FR")
    W.db.box(b - fw, b, gw, gw + d, za + fw, zh - fw, DARK, "FL")
    if mull:
        W.db.box(sc - 0.03, sc + 0.03, gw, gw + d, za + fw, zh - fw, DARK, "FLR")
    zr = za + (zh - za) * 0.45                                                              # sash / vent rail
    W.db.box(a + fw, b - fw, gw, gw + d, zr - 0.025, zr + 0.025, DARK, "FTD")
    W.db.box(a - 0.04, b + 0.04, 0.0, OFF + 0.05, za - 0.06, za + 0.01, CONC, "FTLR")       # sill


def ac_unit(W, sc, za):
    """window air-conditioner on the sill (pano A: in about half of the upper windows, in the left pane)"""
    W.db.box(sc - 0.30, sc + 0.30, G_W, OFF + 0.30, za + 0.01, za + 0.38, METAL, "FTLR")
    for k in range(3):
        z = za + 0.09 + k * 0.09
        W.db.box(sc - 0.24, sc + 0.24, OFF + 0.30, OFF + 0.31, z, z + 0.025, DARK, "FTD")


def door(W, sc, width, zs, hgt=2.15, glass=True, louvre=0.0):
    """door at floor zs: dark aluminium frame, glass leaf (or a dark panel), an optional metal louvre over it"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + hgt + louvre
    W.holes.append((a, b, zs, zt, 0.0, "stepped"))
    gw = G_W
    W.mb.rect_w(a, b, zs, zs + hgt, gw, 1, GLASS if glass else DARK)
    d = 0.06
    W.db.box(a, b, gw, gw + d, zs + hgt - 0.05, zs + hgt + 0.02, DARK, "FTD")
    W.db.box(a, a + 0.06, gw, gw + d, zs, zt, DARK, "FR")
    W.db.box(b - 0.06, b, gw, gw + d, zs, zt, DARK, "FL")
    W.db.box(a + 0.06, b - 0.06, gw, gw + d, zs, zs + 0.18, DARK, "FT")                   # kick rail
    W.db.box(sc - 0.02 + width * 0.25, sc + 0.02 + width * 0.25, gw + d, gw + d + 0.05, zs + 0.85, zs + 1.25,
             METAL, "FTDLR")                                                                 # pull
    if louvre > 0:
        W.mb.rect_w(a, b, zs + hgt, zt, gw, 1, DARK)
        n = max(2, int(louvre / 0.09))
        for k in range(n):
            z = zs + hgt + 0.04 + k * (louvre - 0.08) / n
            W.db.box(a + 0.06, b - 0.06, gw, gw + 0.06, z, z + 0.04, METAL, "FTD")
    W.db.box(a, b, 0.0, OFF + 0.02, zs - 0.02, zs + 0.005, CONC, "FT")                     # threshold


def ac_pick(name, row, col):
    return (sum(map(ord, name)) + 3 * row + col) % 2 == 0


# ================================================================== N FACE (street, outward +v) above the terrace
# Pano A (square onto it): 8 windows per row, symmetric about the centre u 330.36 = (UW + UE) / 2:
# wide twin units (1.84 m) at +-1.22 and +-6.07, narrow single units (0.93 m) at +-2.97 and +-4.26.
CU = 0.5 * (UW + UE)
COLS = [(-6.07, 1.82, True), (-4.26, 0.93, False), (-2.97, 0.93, False), (-1.22, 1.84, True),
        (1.22, 1.84, True), (2.97, 0.93, False), (4.26, 0.93, False), (6.07, 1.82, True)]
# AC boxes seen in pano A, top row: in the 4 wide units (left pane); 2nd row: about every other unit.
AC_TOP = {0, 3, 4, 7}
DOOR_N_COL = 2          # terrace entrance (assumed: not visible behind the frame): the narrow column W of the centre


def facade_n():
    w = Wall("N", (UE + OFF, VN), (UW - OFF, VN))        # s = UE + OFF - u
    s_of = lambda u: UE + OFF - u
    for ci, (du, wd, mull) in enumerate(COLS):
        sc = s_of(CU + du)
        window(w, sc, wd, *R3, mull)
        if ci in AC_TOP:
            ac_unit(w, sc - (wd / 4 if mull else 0), R3[0])
        window(w, sc, wd, *R2, mull)
        if ac_pick("N2", 2, ci):
            ac_unit(w, sc - (wd / 4 if mull else 0), R2[0])
        if ci == DOOR_N_COL:
            door(w, sc, 1.00, DECK + 0.03, 2.20, glass=True)
        else:
            window(w, sc, wd, *R1, mull)
    skin(w.mb, 0.0, w.L, DECK - 0.02, CAP_Z0, w.holes, BRICK, OFF, G_W)
    # wall-pack lights over the terrace (pano A: small dark fixtures under the beam line)
    for du in (-4.9, 0.0, 4.9):
        sc = s_of(CU + du)
        w.db.box(sc - 0.10, sc + 0.10, OFF, OFF + 0.14, 26.20, 26.42, DARK, "FTDLR")
    emit(w, "N")


facade_n()


# ================================================================== S FACE (back, outward -v), grade ~23.0
def facade_s():
    w = Wall("S", (UW - OFF, VS), (UE + OFF, VS))        # s = u - (UW - OFF)
    s_of = lambda u: u - (UW - OFF)
    zg = w.ground(w=1.0)
    for ci, (du, wd, mull) in enumerate(COLS):
        sc = s_of(CU + du)
        window(w, sc, wd, *R3, mull)
        if ac_pick("S3", 3, ci):
            ac_unit(w, sc - (wd / 4 if mull else 0), R3[0])
        window(w, sc, wd, *R2, mull)
        if ac_pick("S2", 2, ci + 1):
            ac_unit(w, sc - (wd / 4 if mull else 0), R2[0])
        if ci == 5:                                      # back door at grade (assumed position)
            zs = max(23.10, w.g(sc, 1.0) + 0.05)
            door(w, sc, 1.00, zs, 2.15, glass=False)
            w.mb.box(sc - 0.80, sc + 0.80, 0.0, OFF + 1.10, w.g(sc, 1.5) - 0.3, zs, CONC, "FTLR")   # landing
            w.db.box(sc - 0.65, sc + 0.65, OFF + 0.02, OFF + 0.95, zs + 2.35, zs + 2.45, DARK, "FBTDLR")  # hood
        elif R1[0] > w.g(sc, 1.0) + 0.3:
            window(w, sc, wd, *R1, mull)
    skin(w.mb, 0.0, w.L, zg - 0.5, CAP_Z0, w.holes, BRICK, OFF, G_W)
    emit(w, "S")


facade_s()


# ================================================================== W FACE (outward -u; toward McGill, 1.2-2.7 m gap)
def facade_w():
    w = Wall("W", (UW, VN + OFF), (UW, VS - OFF))        # s = VN + OFF - v
    zg = w.ground(w=0.8)
    for sc in (4.10, 12.00):                              # assumed: two narrow columns (no eye-level view)
        for row in (R3, R2, R1):
            if row[0] > w.g(sc, 0.8) + 0.3:
                window(w, sc, 0.93, *row)
    skin(w.mb, 0.0, w.L, zg - 0.5, CAP_Z0, w.holes, BRICK, OFF, G_W)
    # downspout at the SW corner (the roof drains to the back)
    s = w.L - 0.45
    w.db.box(s - 0.05, s + 0.05, OFF, OFF + 0.10, w.g(s, 0.5) - 0.1, CAP_Z0 - 0.35, DARK, "FLR")
    emit(w, "W")


facade_w()


# ================================================================== E FACE (outward +u) above the link / onto the gap
def facade_e():
    w = Wall("E", (UE, VS - OFF), (UE, VN + OFF))        # s = v - (VS - OFF)
    s_of = lambda v: v - (VS - OFF)
    s_strip = s_of(LS["v0"])                              # S end of the link's stair strip (v -566.60)
    zg = w.ground(0.0, s_strip, w=1.0)
    for sc in (4.10, 12.00):
        window(w, sc, 0.93, *R3)
    sc = 4.10
    window(w, sc, 0.93, *R2)
    if R1[0] > w.g(sc, 1.0) + 0.3:
        window(w, sc, 0.93, *R1)
    skin(w.mb, 0.0, w.L, LS["top"], CAP_Z0, w.holes, BRICK, OFF, G_W)
    skin(w.mb, 0.0, s_strip, zg - 0.5, LS["top"], w.holes, BRICK, OFF, G_W)
    emit(w, "E")


facade_e()


# ================================================================== LINK front (v -559.90, outward +v), on the terrace
def link_front():
    w = Wall("Link_N", (LK["u1"], VN), (UE + OFF, VN))  # s = LK.u1 - u
    s_of = lambda u: LK["u1"] - u
    window(w, s_of(339.35), 0.93, *R1)
    door(w, s_of(341.30), 1.00, DECK + 0.03, 2.20, glass=True)
    skin(w.mb, 0.0, w.L, DECK - 0.02, LK["top"] - 0.10, w.holes, BRICK, OFF, G_W)
    emit(w, "LINK")
    # coping rim on the link's front edge
    w2 = Wall("Link_cap", (LK["u1"], VN), (UE - 0.05, VN))      # ends inside the body
    w2.mb.box(0.0, w2.L, -0.35, OFF + 0.04, LK["top"] - 0.10, LK["top"] + 0.12, CONC, "FBTDR")
    emit(w2, "LINK")


link_front()


def link_back():
    """the link's back (S) faces onto the gap walk at 23.0 (massing notes: a covered passage / stair in the strip
    u 338.0..340.2 comes out on the walk).  Assumed openings: a door in the strip's S face, one window in the link's
    S face over the walk; plain brick on the strip's E return."""
    w = Wall("Link_S1", (UE + OFF, LS["v0"]), (LS["u1"] + OFF, LS["v0"]))
    zg = w.ground(w=1.0)
    zs = max(23.05, w.g(1.0, 1.0) + 0.05)
    door(w, 1.05, 1.00, zs, 2.15, glass=False)
    w.db.box(0.35, 1.75, OFF + 0.02, OFF + 0.95, zs + 2.35, zs + 2.45, DARK, "FBTDLR")             # hood
    skin(w.mb, 0.0, w.L, zg - 0.5, LS["top"] - 0.02, w.holes, BRICK, OFF, G_W)
    emit(w, "LINK")
    w = Wall("Link_E1", (LS["u1"], LS["v0"] - OFF), (LS["u1"], LK["v0"]))
    skin(w.mb, 0.0, w.L, w.ground(w=1.0) - 0.5, LK["top"] - 0.02, [], BRICK, OFF, G_W)
    emit(w, "LINK")
    w = Wall("Link_S2", (LS["u1"] + OFF, LK["v0"]), (LK["u1"], LK["v0"]))
    zg = w.ground(w=1.0)
    if R1[0] > w.g(w.L / 2, 1.0) + 0.3:
        window(w, w.L / 2, 0.93, *R1)
    skin(w.mb, 0.0, w.L, zg - 0.5, LK["top"] - 0.02, w.holes, BRICK, OFF, G_W)
    emit(w, "LINK")


link_back()


# ================================================================== STREET LEVEL (under the terrace band)
def storefront():
    """storefront wall at v SHOP_V (0.50 m behind the pier faces), u SHOP_U0 .. 338.83 (pano A, cast onto v -556.9):
    E bay  u 330.84..337.83: shop window 332.65..335.93, glass door 330.99..332.27 with a louvre panel over it;
    W bay  u 323.05..329.89 (the old stair slot closed): glass door 328.70..329.85 (louvre over), shop window 325.04..328.27.
    Shop windows 18.80..20.80, door heads 20.05, louvres to 20.80; brick infill (the lighter red) above to the band."""
    u1 = 338.83
    w = Wall("Shop", (u1, SHOP_V), (SHOP_U0, SHOP_V))   # s = u1 - u
    s_of = lambda u: u1 - u
    zg = w.ground(w=0.8)
    zf = max(zg, 18.40) + 0.03
    for ua, ub in ((332.65, 335.93), (325.04, 328.27)):
        a, b = s_of(ub), s_of(ua)
        za, zh = 18.80, 20.80
        w.holes.append((a, b, za, zh))
        w.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
        for sx in (a, (a + b) / 2 - 0.04, b - 0.08):                                          # 3 verticals
            w.db.box(sx, sx + 0.08, G_W, G_W + 0.08, za, zh, DARK, "FLR")
        w.db.box(a, b, G_W, G_W + 0.08, zh - 0.08, zh, DARK, "FD")
        w.db.box(a, b, G_W, G_W + 0.08, za, za + 0.10, DARK, "FT")
        w.db.box(a - 0.03, b + 0.03, 0.0, OFF + 0.05, za - 0.06, za + 0.005, CONC, "FTLR")
    for ua, ub in ((330.99, 332.27), (328.70, 329.85)):     # 4 cm off the pier side (no coplanar)
        sc, wd = s_of(0.5 * (ua + ub)), ub - ua
        door(w, sc, wd, zf, 20.05 - zf, glass=True, louvre=0.75)
    skin(w.mb, 0.0, w.L, zg - 0.3, BAND_Z, w.holes, BRICK, OFF, G_W)
    # street-level piers (dark brick), proud of the storefront wall to the band face
    for ua, ub in ((329.89, 330.84), (337.83, 338.83)):
        w.mb.box(s_of(ub), s_of(ua), 0.0, PD["v1"] - SHOP_V, zg - 0.3, BAND_Z + 0.01, BROWN, "FTLR")
    # a light fixture under the band in each bay (pano A)
    for u in (334.3, 326.6):
        w.db.box(s_of(u) - 0.12, s_of(u) + 0.12, 0.10, 0.30, BAND_Z - 0.18, BAND_Z, DARK, "FBDLR")
    emit(w, "STREET")


storefront()


def link_passage():
    """the link section u 338.83..342.45 is an open covered passage under the band (pano A: deep shade, a light
    ceiling); its back is the link front at v -559.90 with a wide dark opening into the passage / stair behind
    (massing notes: a covered passage leads S to the open walk at 23.0)."""
    w = Wall("Passage", (LK["u1"], VN), (338.83, VN))
    zg = w.ground(w=1.0)
    a, b = 0.35, w.L - 0.35
    zt = BAND_Z - 0.50
    w.holes.append((a, b, zg, zt, 0.0, "stepped"))
    w.mb.rect_w(a, b, zg - 0.05, zt, 0.0 + 0.005, 1, DARK)
    skin(w.mb, 0.0, w.L, zg - 0.3, BAND_Z, w.holes, BRICK, OFF, 0.0)
    emit(w, "STREET")


link_passage()


# (the street stair is built with the W-gap walk after the terrace section, in grid coordinates)


# ================================================================== TERRACE: parapet, rail, frame piers (world builder)
rf, rc, tf, td = MB(), MB(), MB(), MB()     # roof detail (no collide), roof copings (collide), terrace (collide), rails


def fxyz(mb, P, N, m):
    mb.face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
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


def gcyl(mb, u, v, r, z0, z1, m, n=8):
    P = [G(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    cx, cy = G(u, v)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        fxyz(mb, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
             ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0), m)
    fxyz(mb, [(p[0], p[1], z1) for p in P], (0, 0, 1), m)


# Terrace parapet on the street edge: solid dark brick 0.8 m over the deck with a light concrete coping (pano A:
# the light line at 23.86 under the rail), a thin steel rail on top to 1.07 m.
PAR_V0, PAR_V1, PAR_TOP = PD["v1"] - 0.40, PD["v1"], 23.85
gbox(tf, BAY[0], PD["u1"], PAR_V0, PAR_V1, DECK - 0.02, PAR_TOP, BROWN, "SNEW")       # on the lintel over the stair bay too
gbox(tf, BAY[0], PD["u1"], PAR_V0 - 0.03, PAR_V1 + 0.04, PAR_TOP, PAR_TOP + 0.07, CONC)
# W end of the terrace (beside the end pier, over the gap to McGill): the same parapet across the deck's W edge
gbox(tf, PD["u0"], PD["u0"] + 0.30, PD["v0"], PAR_V0, DECK - 0.02, PAR_TOP, BROWN, "SNEWT")
gbox(tf, PD["u0"] - 0.03, PD["u0"] + 0.33, PD["v0"], PAR_V0, PAR_TOP, PAR_TOP + 0.07, CONC, "SNEWT")
# Frame piers (pano A cast onto v -557.2): centres u 326.48 / 330.36 / 334.29 / 338.12 plus the E end pier at the
# EMS house (341.70..342.45, finishes the frame with a clean brick end).  The W end pier is massing (M_Frame).
PIERS = [(326.13, 326.83), (330.01, 330.71), (333.94, 334.64), (337.77, 338.47), (341.75, 342.45)]   # 0.70 m
for ua, ub in PIERS:
    gbox(tf, ua, ub, FR["v0"], FR["v1"], DECK - 0.02, FR["z0"] + 0.02, BROWN, "SNEW")
# Rail: posts at ~1.3 m between the piers, a top rail and a mid rail
zr0, zr1 = PAR_TOP + 0.07, DECK + 1.07
vr = 0.5 * (PAR_V0 + PAR_V1)
edges = [(PD["u0"] + 0.80, PIERS[0][0])] + [(PIERS[i][1], PIERS[i + 1][0]) for i in range(len(PIERS) - 1)]
for ua, ub in edges:
    n = max(1, round((ub - ua) / 1.3))
    for k in range(n + 1):
        u = ua + 0.06 + (ub - ua - 0.12) * k / n
        gbox(td, u - 0.02, u + 0.02, vr - 0.02, vr + 0.02, zr0, zr1, DARK, "SNEW")
    gbox(td, ua, ub, vr - 0.03, vr + 0.03, zr1, zr1 + 0.04, DARK)
    gbox(td, ua, ub, vr - 0.012, vr + 0.012, zr0 + 0.10, zr0 + 0.13, DARK, "SNTD")
# Terrace paving joints are left to the concrete texture.  A pair of planter boxes on the terrace (pano A shows
# none; left out).


# ================================================================== STREET STAIR + W-GAP WALK (review defects 1, 3)
# Pano A / B: the stair rises S from the sidewalk in the open frame bay between the full-height end pier (u 319.2..
# 320.3) and the podium's W end (u 321.80), under the band lintel, and carries on S along DTD's W wall in the gap to
# McGill House.  Lidar (src/zgrid.py, 0.5 m, min z at u 320.0-320.5, where the gap is not hidden by McGill's eave):
# ~19.9-20.1 at v -557.5..-559.5, 20.7-20.8 at -561.5, 21.0-21.1 at -562..-562.5, 22.1-22.2 at -565..-565.5,
# 24.4-24.6 at -574..-576, then 25.9-27.1 at -577..-578 rising to the raised plaza with the round pavilion (27.7-28.0,
# S of the SW corner).  So: a first flight to a landing at 19.95, a stepped walk to 22.15, a second stepped walk to
# 24.40 and a top landing at the body's S line.  The plaza and its steps are not this hero (McGill House's manifest
# leaves "the E plaza with steps and round pavilion" to a landscape spec): the top landing ends with a guard rail.
wk = MB()                                                   # walks (collide)
W_U0 = BAY[0] + 0.02                                        # 320.32: W edge (McGill side)
W_U1N = PD["u0"] - 0.02                                     # 321.78: beside the podium's W pier
W_U1S = UW - OFF + 0.04                                     # 322.66: tucked under DTD's W brick skin
V_POD = PD["v0"]                                            # -559.95: S face of the podium
W_V_END = VS - 0.12                                         # -575.80


def gbar(mb, u, va, za, vb, zb, hu, hz, m):
    """bar along v from (u, va, za) to (u, vb, zb) (a sloped rail), half sizes hu (in u) / hz (in z)"""
    pa0, pa1 = G(u - hu, va), G(u + hu, va)
    pb0, pb1 = G(u - hu, vb), G(u + hu, vb)
    fxyz(mb, [(*pa0, za + hz), (*pa1, za + hz), (*pb1, zb + hz), (*pb0, zb + hz)], (0, 0, 1), m)
    fxyz(mb, [(*pa0, za - hz), (*pa1, za - hz), (*pb1, zb - hz), (*pb0, zb - hz)], (0, 0, -1), m)
    cw, ce = G(u - 1, (va + vb) / 2), G(u + 1, (va + vb) / 2)
    c = G(u, (va + vb) / 2)
    fxyz(mb, [(*pa0, za - hz), (*pb0, zb - hz), (*pb0, zb + hz), (*pa0, za + hz)], (cw[0] - c[0], cw[1] - c[1], 0), m)
    fxyz(mb, [(*pa1, za - hz), (*pb1, zb - hz), (*pb1, zb + hz), (*pa1, za + hz)], (ce[0] - c[0], ce[1] - c[1], 0), m)


def walk_box(vs, vn, z, last=False):
    """one tread / landing block from v vs (S) to vn (N), top z, solid down to the DEM; split at the podium's S face"""
    parts = []
    if vn > V_POD:
        parts.append((max(vs, V_POD), vn, W_U1N))
    if vs < V_POD:
        parts.append((vs, min(vn, V_POD), W_U1S))
    for a, b, u1 in parts:
        zb = min(gzu(uu, vv) for uu in (W_U0, u1) for vv in (a, b)) - 0.40
        gbox(wk, W_U0, u1, a, b, zb, z, CONC, "NT")                                   # tread + riser
        gbox(wk, W_U0, u1, a, b, zb, z, BROWN, "W" + ("S" if last and a == vs else ""))  # brick side wall


def flight(vn, vs, z0, z1, n):
    """n risers from z0 (the level N of the flight) to z1, treads evenly from vn down to vs (rising S)"""
    t, r = (vn - vs) / n, (z1 - z0) / n
    for k in range(n):
        walk_box(vn - (k + 1) * t, vn - k * t, z0 + (k + 1) * r)
    return t, r


z_st = max(gzu(321.0, PD["v1"] + 0.3), 18.30)               # sidewalk at the bay
PROFILE = [                                                 # (v_n, v_s, z_from, z_to, risers); risers 0 = landing
    (PD["v1"], -559.30, z_st, 19.95, max(1, round((19.95 - z_st) / 0.175))),
    (-559.30, -560.10, 19.95, 19.95, 0),
    (-560.10, -565.00, 19.95, 22.15, 12),
    (-565.00, -565.80, 22.15, 22.15, 0),
    (-565.80, -574.00, 22.15, 24.40, 13),
    (-574.00, W_V_END, 24.40, 24.40, 0),
]
for vn, vs, za, zb, n in PROFILE:
    if n:
        flight(vn, vs, za, zb, n)
    else:
        walk_box(vs, vn, zb, last=(vs == W_V_END))
W_WALK_TOP = PROFILE[-1][3]
# podium W pier's S face (u 321.80..322.66 over the walk) and the gap behind the end pier stay brick: nothing to add.

# Guard rail on the W edge (the drop into the 0.3-0.5 m slot to McGill), from behind the end pier to the top
# landing, plus across the S end of the top landing.  Steel, 0.95 m over the nosings, posts at ~1.5 m.
RU = W_U0 + 0.05


def tread_z(v, vn, vs, za, zb, n):
    """walk top at v inside a PROFILE segment"""
    if not n:
        return zb
    k = min(n - 1, max(0, int((vn - v) / ((vn - vs) / n))))
    return za + (k + 1) * (zb - za) / n


for vn, vs, za, zb, n in PROFILE:
    vn_ = min(vn, FR["v0"] - 0.05)
    if vn_ <= vs:
        continue
    half = (zb - za) / n * 0.5 if n else 0.0                  # rail over the nosing line
    za_r = (za + (zb - za) * (vn - vn_) / (vn - vs) + half) if n else zb
    zb_r = (zb + half) if n else zb
    gbar(td, RU, vn_, za_r + 0.95, vs, zb_r + 0.95, 0.025, 0.025, DARK)
    gbar(td, RU, vn_, za_r + 0.50, vs, zb_r + 0.50, 0.012, 0.012, DARK)
    m = max(1, round((vn_ - vs) / 1.5))
    for k in range(m + 1):
        v = vn_ - (vn_ - vs) * k / m
        zr = za_r + (zb_r - za_r) * k / m
        zf = tread_z(min(v, vn - 1e-3), vn, vs, za, zb, n)
        gbox(td, RU - 0.02, RU + 0.02, v - 0.02, v + 0.02, zf - 0.01, zr + 0.95, DARK, "SNEW")
zt = W_WALK_TOP
gbox(td, W_U0, W_U1S, W_V_END + 0.03, W_V_END + 0.08, zt + 0.92, zt + 0.97, DARK)              # S end top rail
gbox(td, W_U0, W_U1S, W_V_END + 0.04, W_V_END + 0.07, zt + 0.48, zt + 0.51, DARK, "SNTD")
for uu in (W_U0 + 0.05, 0.5 * (W_U0 + W_U1S), W_U1S - 0.06):
    gbox(td, uu - 0.02, uu + 0.02, W_V_END + 0.03, W_V_END + 0.07, zt - 0.01, zt + 0.95, DARK, "SNEW")

# ================================================================== E-GAP WALK detail (review defect 2)
# The slab is massing (M_GapWalk_E, top 23.05).  The 24.0 strip the lidar shows at u 339.5..340.5, v -567.5..-574.2
# is a low brick wall with a concrete cap; a guard rail on the slab's E edge (the drop to the 0.35 m slot at the EMS
# house, 2.4-3.4 m to the DEM).
gbox(wk, 339.50, 340.50, -574.20, -567.50, GWE["top"] - 0.02, 23.95, BRICK, "SNEW")
gbox(wk, 339.47, 340.53, -574.23, -567.47, 23.95, 24.05, CONC)
RE = GWE["u1"] - 0.06
gbox(td, RE - 0.025, RE + 0.025, GWE["v0"] + 0.10, GWE["v1b"] - 0.05, GWE["top"] + 0.95, GWE["top"] + 1.00, DARK)
gbox(td, RE - 0.012, RE + 0.012, GWE["v0"] + 0.10, GWE["v1b"] - 0.05, GWE["top"] + 0.48, GWE["top"] + 0.51, DARK, "EWTD")
m = round((GWE["v1b"] - GWE["v0"] - 0.15) / 1.4)
for k in range(m + 1):
    v = GWE["v0"] + 0.10 + (GWE["v1b"] - GWE["v0"] - 0.15) * k / m
    gbox(td, RE - 0.02, RE + 0.02, v - 0.02, v + 0.02, GWE["top"] - 0.01, GWE["top"] + 0.96, DARK, "SNEW")

# ================================================================== ROOFS
CAP_O, CAP_IN = OFF + 0.04, 0.42


def cap_ring(mb, u0, u1, v0, v1, z0, z1, o, inn):
    outer = [G(u, v) for u, v in ((u0 - o, v0 - o), (u1 + o, v0 - o), (u1 + o, v1 + o), (u0 - o, v1 + o))]
    inner = [G(u, v) for u, v in ((u0 + inn, v0 + inn), (u1 - inn, v0 + inn), (u1 - inn, v1 - inn), (u0 + inn, v1 - inn))]
    for i in range(4):
        j = (i + 1) % 4
        A, Bq, a, b = outer[i], outer[j], inner[i], inner[j]
        fxyz(mb, [(A[0], A[1], z0), (Bq[0], Bq[1], z0), (Bq[0], Bq[1], z1), (A[0], A[1], z1)],
             (Bq[1] - A[1], -(Bq[0] - A[0]), 0), CONC)
        fxyz(mb, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
             (-(b[1] - a[1]), b[0] - a[0], 0), CONC)
        fxyz(mb, [(A[0], A[1], z1), (Bq[0], Bq[1], z1), (b[0], b[1], z1), (a[0], a[1], z1)], (0, 0, 1), CONC)
        fxyz(mb, [(A[0], A[1], z0), (Bq[0], Bq[1], z0), (b[0], b[1], z0), (a[0], a[1], z0)], (0, 0, -1), CONC)


cap_ring(rc, UW, UE, VS, VN, CAP_Z0, CAP_Z1, CAP_O, CAP_IN)

# Link roof: the S-edge upstand the lidar shows at 28.1-28.3 (v -564.0..-564.3) and a rooftop unit / skylight box
# under the scattered 28.0-28.5 returns (v -560.8..-563.8).
gbox(rc, UE + OFF, LK["u1"], LK["v0"], LK["v0"] + 0.30, LK["top"] - 0.05, 28.15, BRICK, "SNEWT")
gbox(rc, UE + OFF, LK["u1"], LK["v0"] - 0.03, LK["v0"] + 0.33, 28.15, 28.22, CONC, "SNEWTD")
gbox(rf, 339.40, 341.20, -563.20, -561.40, LK["top"] - 0.02, 27.95, METAL, "SNEWT")      # unit
gbox(rf, 339.55, 341.05, -563.05, -561.55, 27.95, 28.05, DARK, "SNEWT")                 # its fan deck
gcyl(rf, 340.30, -562.30, 0.35, 28.05, 28.12, DARK, 8)                                 # fan ring

# Body roof: the massing duct run (M_Roof_Duct, lidar 31.74-32.03) gets its H-shaped branches (Google top-down in
# the massing pass), low supports and two vent stacks + a roof hatch.
D = MS["DUCT"]
bu0, bu1, bv0, bv1 = D["bar"]
zd = B["deck"]
# lidar check (src/_pts.npy): no returns over 31.3 beside the bar ends, so the branches are low flat ducts
# (<= 0.22 m, below what the 0.25 m grid separates from the deck), 1.2 m each way
for ua in (bu0, bu1 - 0.40):
    gbox(rf, ua, ua + 0.40, bv0 - 1.20, bv1 + 1.20, zd - 0.02, zd + 0.22, METAL, "SNEWT")
for uu in (bu0 + 2.4, bu0 + 4.8, bu1 - 2.4):              # supports under the bar
    gbox(rf, uu - 0.06, uu + 0.06, bv0 + 0.05, bv1 - 0.05, zd - 0.02, zd + 0.25, DARK, "SNEW")
gbox(rf, 332.4, 333.3, -572.6, -571.7, zd - 0.02, zd + 0.45, DARK, "SNEWT")             # roof hatch
for uu, vv in ((326.2, -563.2), (334.6, -572.9)):
    gcyl(rf, uu, vv, 0.08, zd - 0.02, zd + 0.60, DARK, 6)                               # vent stacks

for mb, name, cn, cm in ((rc, "F_Roof_copings", "ROOFS", 1), (rf, "F_Roof_detail", "ROOFS", 0),
                         (tf, "F_Terrace", "STREET_FRAME", 1), (td, "F_Terrace_rail", DETAIL, 0),
                         (wk, "F_GapWalks", "GAP_WALKS", 1)):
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
print("W_WALK_TOP", round(W_WALK_TOP, 2))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
