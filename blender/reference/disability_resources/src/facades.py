# Disability Resources (Margaret Morrison Plaza, OSM way/27591646) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/disability_resources.blend \
#       --python blender/reference/disability_resources/src/facades.py
# 1. re-execs massing.py (rebuilds DISABILITY_RESOURCES_MASSING; no verify / save), 2. rebuilds every other child
# collection of DISABILITY_RESOURCES (facades, street level, gap stair, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every wall gets a brick skin OFF proud of its massing face with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (NOTES.md "Facades"): the Chrome extension dropped once and the Google 3D obliques never loaded. The
# window rows follow the massing pass's Street View notes (Nov 2024, pano
# "5123 Margaret Morrison St", headings 152 / 105) and the building system Delta Tau Delta's facade pass MEASURED on the
# same row (same brick, same 31.3 roof, same terrace / frame): window rows (sill, head) 24.25-25.35 / 26.75-27.85 /
# 29.55-30.60, twin units 1.84 m and single units 0.93 m with dark frames and concrete sills, storefront glass
# 18.80-20.80 and doors to 20.05 with louvre panels over them. Here the units are scaled to this frame's 3.55 m bays
# (twin 1.62 m, single 0.85 m; two openings per bay, paired around the pier lines the way DTD's pano A shows them).
# Two Street View panos taken in this pass (NOTES.md "Facades") fix the storefront run, the street-level piers and the
# blank E elevation; the S and W window layouts stay ASSUMED (no view of them loaded).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +29.1 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "disability_resources", "DISABILITY_RESOURCES"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
UW, UE, VN, VS = MS["U_W"], MS["U_E"], MS["V_N"], MS["V_S"]      # 332.50 / 355.05 / -565.85 / -581.60
Z_ROOF, COP, PAR_IN = MS["Z_ROOF"], MS["COP"], MS["PAR_IN"]
V_FRONT, V_BAND_IN, V_STORE = MS["V_FRONT"], MS["V_BAND_IN"], MS["V_STORE"]
DECK, BAND_BOT, BAND_TOP, SOFFIT = MS["Z_DECK"], MS["Z_BAND_BOT"], MS["Z_BAND_TOP"], MS["Z_SOFFIT"]
BEAM_BOT = MS["Z_BEAM_BOT"]
PIERS, PIER_W = MS["PIERS"], MS["PIER_W"]
UEP0, UEP1 = MS["U_ENDPIER0"], MS["U_ENDPIER1"]
UFW = MS["U_FRAME_W"]                               # W end of the street frame (332.34, tucks into DTD's end faces)
BAY = PIERS[1] - PIERS[0]                           # 3.55

OFF, G_W = 0.10, 0.03              # brick skin / glass plane (w, metres outward of the massing face)
# Window rows (sill, head): Delta Tau Delta pano A (same row, same floors 23.10 / 25.85 / 28.60, roof 31.27 here).
R1, R2, R3 = (24.25, 25.35), (26.75, 27.85), (29.55, 30.60)
CAP_Z0, CAP_Z1 = 31.52, 31.72      # cast-stone coping over the overhanging parapet (lidar edge maxima 31.6-31.87)
ZTOP_SKIN = Z_ROOF + 0.03          # skins stop just inside the parapet's underside (the parapet overhangs 0.25 m)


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # windows + shop glass (shared: DTD, Margaret Morrison Apts)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                  # window / storefront frames, rails (shared)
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
    """punched window centred at s = sc: hole in the skin, dark glass, dark aluminium frame (the twin units split in
    two), a concrete sill. No lintel: the plain 1970s brick runs over the heads (as on Delta Tau Delta)."""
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
    """window air-conditioner on the sill (massing pass, Street View: many upper windows carry one)"""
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
    return (sum(map(ord, name)) + 3 * row + col) % 3 == 0


# ================================================================== window columns (N and S faces)
# Two openings per 3.55 m frame bay, paired around the pier lines as on DTD (pano A: twin | pier | twin, then
# single | pier | single): even pier lines (0, 2, 4, 6) have twins on both sides, odd lines (1, 3, 5) singles.
TW, SW = 1.62, 0.85
COLS = []                                           # (u centre, width, mullion)
for k in range(len(PIERS) - 1):
    p = PIERS[k]
    if k % 2 == 0:
        COLS += [(p + 0.30 + TW / 2, TW, True), (p + BAY - 0.38 - SW / 2, SW, False)]
    else:
        COLS += [(p + 0.38 + SW / 2, SW, False), (p + BAY - 0.30 - TW / 2, TW, True)]
DOOR_N = {4, 5}          # terrace doors: the two singles either side of the centre pier (u 343.45); assumed (hidden
                         # behind the frame in the massing pass's panos)
# S face (export pass, REVIEW.md defect 5): Google 3D from the SSE shows 3 rows of about 13-15 evenly spaced openings
# with many AC units, not the N face's pier-driven pairs. So 14 single openings at an even 1.61 m pitch. The ground row
# and the back door stay hidden behind MM Apartments (door position assumed).
NS = 14
COLS_S = [(UW + (UE - UW) * (k + 0.5) / NS, 0.95, False) for k in range(NS)]
DOOR_S = 10              # back door at grade (assumed position, u 349.4)


# ================================================================== N FACE (onto the terrace, outward +v)
def facade_n():
    w = Wall("N", (UE + OFF, VN), (UW - OFF, VN))        # s = UE + OFF - u
    s_of = lambda u: UE + OFF - u
    for ci, (uc, wd, mull) in enumerate(COLS):
        sc = s_of(uc)
        window(w, sc, wd, *R3, mull)
        if ac_pick("N3", 3, ci):
            ac_unit(w, sc - (wd / 4 if mull else 0), R3[0])
        window(w, sc, wd, *R2, mull)
        if ac_pick("N2", 2, ci):
            ac_unit(w, sc - (wd / 4 if mull else 0), R2[0])
        if ci in DOOR_N:
            door(w, sc, 0.95, DECK + 0.03, 2.20, glass=True)
        else:
            window(w, sc, wd, *R1, mull)
    skin(w.mb, 0.0, w.L, DECK - 0.02, ZTOP_SKIN, w.holes, BRICK, OFF, G_W)
    # wall-pack lights over the terrace, under the beam line (as on DTD)
    for u in (PIERS[1], PIERS[3], PIERS[5]):
        sc = s_of(u)
        w.db.box(sc - 0.10, sc + 0.10, OFF, OFF + 0.14, 26.20, 26.42, DARK, "FTDLR")
    emit(w, "N")


facade_n()


# ================================================================== S FACE (back, outward -v), grade 23.07-23.27
def facade_s():
    w = Wall("S", (UW - OFF, VS), (UE + OFF, VS))        # s = u - (UW - OFF)
    s_of = lambda u: u - (UW - OFF)
    zg = w.ground(w=1.0)
    for ci, (uc, wd, mull) in enumerate(COLS_S):
        sc = s_of(uc)
        window(w, sc, wd, *R3, mull)
        if ac_pick("S3", 3, ci):
            ac_unit(w, sc - (wd / 4 if mull else 0), R3[0])
        window(w, sc, wd, *R2, mull)
        if ac_pick("S2", 2, ci + 1):
            ac_unit(w, sc - (wd / 4 if mull else 0), R2[0])
        if ci == DOOR_S:
            zs = max(23.10, w.g(sc, 1.0) + 0.05)
            door(w, sc, 1.00, zs, 2.15, glass=False)
            # landing (top 3 cm over the door line, so the door's threshold (to zs + 0.005) is buried in it and no
            # concrete faces coincide; review defect 6)
            w.mb.box(sc - 0.80, sc + 0.80, 0.0, OFF + 1.10, w.g(sc, 1.5) - 0.3, zs + 0.03, CONC, "FTLR")
            w.db.box(sc - 0.65, sc + 0.65, OFF + 0.02, OFF + 0.95, zs + 2.35, zs + 2.45, DARK, "FBTDLR")  # hood
        elif R1[0] > w.g(sc, 1.0) + 0.3:
            window(w, sc, wd, *R1, mull)
    skin(w.mb, 0.0, w.L, zg - 0.5, ZTOP_SKIN, w.holes, BRICK, OFF, G_W)
    # downspouts at both back corners (the roof drains to the back), clear of the end openings
    for s in (0.25, w.L - 0.25):
        w.db.box(s - 0.05, s + 0.05, OFF, OFF + 0.10, w.g(s, 0.5) - 0.1, Z_ROOF - 0.05, DARK, "FLR")
    emit(w, "S")


facade_s()


# ================================================================== E FACE (outward +u, onto the planted slope)
# Street View Nov 2024 pano "5198 Margaret Morrison St" (heading 200, from the ENE): the E elevation is plain brick from
# the planted slope to the coping, with no openings; the slope rises from a low retaining wall at the sidewalk to the
# Tudor house way/27591588. (The sparse 19.4-23.0 returns in the gap are its shrubs.)
def facade_e():
    w = Wall("E", (UE, VS - OFF), (UE, VN + OFF))        # s = v - (VS - OFF)
    zg = w.ground(w=1.0)
    skin(w.mb, 0.0, w.L, zg - 0.5, ZTOP_SKIN, [], BRICK, OFF, G_W)
    s = 0.45                                              # downspout at the SE corner
    w.db.box(s - 0.05, s + 0.05, OFF, OFF + 0.10, w.g(s, 0.5) - 0.1, Z_ROOF - 0.05, DARK, "FLR")
    emit(w, "E")


facade_e()


# ================================================================== W FACE (outward -u; DTD's link and E-gap walk)
# In this grid DTD's link (roof 27.15, upstand to 28.2) covers v -566.0..-570.4 against this wall, and DTD's E-gap
# walk (23.05) runs from there to the back line. So: the top row over the link, all three rows over the walk.
def facade_w():
    w = Wall("W", (UW, VN + OFF), (UW, VS - OFF))        # s = VN + OFF - v
    s_of = lambda v: VN + OFF - v
    zg = w.ground(w=0.8)
    window(w, s_of(-568.20), SW, *R3)
    for v in (-574.00, -578.60):
        for row in (R3, R2, R1):
            window(w, s_of(v), SW, *row)
    skin(w.mb, 0.0, w.L, zg - 0.5, ZTOP_SKIN, w.holes, BRICK, OFF, G_W)
    emit(w, "W")


facade_w()


# ================================================================== STREET LEVEL: storefront line under the terrace
SIGNS = []


def storefront():
    """storefront wall at V_STORE (2.0 m behind the pier faces), between the W wall and the E wall.
    Street View Nov 2024, pano "5123 Margaret Morrison St" (heading 152, square onto the front, E on the left; columns
    cast onto the frame plane with piers 4 / 0 as anchors (347.00 / 332.80), then onto the storefront plane from the
    pano at about u 339.8, v -553.9): shop window u 334.05-337.40, brick, glass door 340.35-341.85 with a louvre panel
    over it, shop window 342.05-345.65; E of pier 4 a shop window 347.40-350.30 (posters) and a door 350.50-351.60
    under a louvre panel, then plain brick to the E end. (The dark passage W of pier 0 is DTD's link passage.)
    Glass 18.80-20.80 over a brick stallriser, dark frames, brick above to the soffit (as on DTD)."""
    w = Wall("Shop", (UE, V_STORE), (UW, V_STORE))      # s = UE - u
    s_of = lambda u: UE - u
    zg = w.ground(w=0.6)

    def door_u(ua, ub, glass, louvre):
        sc = s_of(0.5 * (ua + ub))
        zf = max(w.g(sc, 0.6), 17.60) + 0.03
        door(w, sc, ub - ua, zf, 20.05 - zf, glass=glass, louvre=louvre)

    def shop_window(ua, ub):
        a, b = s_of(ub), s_of(ua)
        za, zh = 18.80, 20.80
        w.holes.append((a, b, za, zh))
        w.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
        n = max(1, round((b - a) / 1.3))
        for k in range(n + 1):
            sx = a + (b - a - 0.08) * k / n
            w.db.box(sx, sx + 0.08, G_W, G_W + 0.08, za, zh, DARK, "FLR")
        w.db.box(a, b, G_W, G_W + 0.08, zh - 0.08, zh, DARK, "FD")
        w.db.box(a, b, G_W, G_W + 0.08, za, za + 0.10, DARK, "FT")
        w.db.box(a - 0.03, b + 0.03, 0.0, OFF + 0.05, za - 0.06, za + 0.005, CONC, "FTLR")

    shop_window(334.05, 337.40)
    # export pass (REVIEW.md defect 4): a dark door under a grey louvre panel just E of the "5140" window (pano 5123,
    # heading 150 / fov 35 and heading 152), edges about u 337.6-338.8
    door_u(337.75, 338.70, False, 0.75)
    door_u(340.35, 341.85, True, 0.75)
    shop_window(342.05, 345.65)
    shop_window(347.40, 350.30)                    # behind pier 4 in the pano (posters in the glass)
    door_u(350.50, 351.60, True, 0.75)
    skin(w.mb, 0.0, w.L, zg - 0.3, SOFFIT + 0.01, w.holes, BRICK, OFF, G_W)
    # Window lettering (export pass, REVIEW.md defect 3; Street View pano 5123, Nov 2024, headings 150 and 128 at
    # fov 35): white decals on the shop glass. Flat SIGN_ panels (12 tris) just in front of the glass and its mullions
    # (which stand to w 0.11), MAT_MullionDark so the pack keeps its 7 materials; the runtime draws the wording in real
    # font glyphs on the outward face.
    def sign_u(ua, ub, za, zb, text):
        n = len(SIGNS) + 1
        mb = MB()
        mb.box(s_of(ub), s_of(ua), G_W + 0.085, G_W + 0.095, za, zb, DARK, "FBTDLR")
        ob = bpy.data.objects.new(f"SIGN_{n}", mb.mesh(f"SIGN_{n}"))
        ob["text"] = text
        ob["cm_collide"] = 0
        coll("FACADE_STREET").objects.link(ob)
        ob.matrix_world = w.M
        SIGNS.append(ob.name)

    sign_u(342.70, 345.10, 19.875, 20.325, "Carnegie Mellon University\nThe Intersection Lounge")
    sign_u(347.95, 349.85, 19.875, 20.325, "Carnegie Mellon University\nEmergency Medical Service")
    sign_u(334.75, 335.25, 19.925, 20.075, "5140")
    emit(w, "STREET")


storefront()


# ================================================================== world-space builders
rf, rc, tf, td, wk = MB(), MB(), MB(), MB(), MB()   # roof detail (no collide), roof copings, street frame, detail, deck end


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


# ---- arcade soffit (light) and a downlight per bay; concrete coping on the terrace parapet band
SOFF_V0 = V_STORE + OFF + 0.01                       # just in front of the storefront skin
fxyz(td, [(*G(UW, SOFF_V0), SOFFIT - 0.01), (*G(UE, SOFF_V0), SOFFIT - 0.01),
          (*G(UE, V_BAND_IN), SOFFIT - 0.01), (*G(UW, V_BAND_IN), SOFFIT - 0.01)], (0, 0, -1), CONC)
for k in range(len(PIERS) - 1):
    uc = 0.5 * (PIERS[k] + PIERS[k + 1])
    gbox(td, uc - 0.15, uc + 0.15, -564.40, -564.10, SOFFIT - 0.06, SOFFIT - 0.01, METAL, "SNEWD")
gbox(tf, UFW, UEP0 - 0.02, V_BAND_IN - 0.04, V_FRONT + 0.04, BAND_TOP - 0.02, BAND_TOP + 0.07, CONC)   # 23.83-23.92
# pendant lamps in front of the shop bays (export pass, review defect 8: a dark lamp hangs in front of each shop bay)
for uc in (335.7, 343.9, 348.9):
    gbox(td, uc - 0.015, uc + 0.015, -564.415, -564.385, 21.95, SOFFIT - 0.01, DARK, "SNEW")      # stem
    gbox(td, uc - 0.15, uc + 0.15, -564.55, -564.25, 21.80, 21.95, DARK, "SNEWTD")              # shade


# ================================================================== E END: terrace deck runs on to the end pier
# Lidar (src/_uv.npy, 0.5 m bins): a level at 22.8-22.9 just behind the band at u 355.5-357, v -563.7..-564.5, and
# beam returns over it; nothing else in the gap but shrubs on the planted slope (Street View from the ENE, see the E
# face). So the terrace deck carries on past the E wall to the end pier (same slab as M_Deck), closed on its open S
# and E sides by the band's dark-brick parapet; the arcade under it stays open to the end pier.
XU0, XU1 = UE, UEP0                                  # from M_Deck's E end (no overlap, review defect 6) .. end pier
gbox(wk, XU0, XU1, VN, V_BAND_IN + 0.02, SOFFIT, DECK, CONC, "T")
gbox(wk, XU0, XU1, VN, V_BAND_IN + 0.02, SOFFIT, DECK, BROWN, "SED")
gbox(wk, UE + OFF, XU1, VN - 0.02, VN + 0.38, DECK - 0.02, BAND_TOP, BROWN, "SNEWT")         # S parapet
gbox(wk, XU1 - 0.38, XU1, VN + 0.38, V_BAND_IN + 0.02, DECK - 0.02, BAND_TOP, BROWN, "NWT")  # E parapet
gbox(tf, UE + OFF - 0.02, XU1 + 0.03, VN - 0.05, VN + 0.41, BAND_TOP - 0.02, BAND_TOP + 0.07, CONC)
gbox(tf, XU1 - 0.41, XU1 + 0.03, VN + 0.41, V_BAND_IN - 0.04, BAND_TOP - 0.02, BAND_TOP + 0.07, CONC)

# ================================================================== ROOFS
CAP_O, CAP_IN = COP + 0.04, PAR_IN + 0.04          # 4 cm outside / inside the massing parapet (no coplanar faces)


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

# Roof detail on the white membrane: the duct run is massing (lidar-measured bar + two branches); add flanged joints
# on the bar, a roof hatch, two vent stacks and two drains toward the back (no lidar returns over 31.4 at those spots,
# so all stay low).
zr = Z_ROOF
for name, u0, u1, v0, v1, z1 in MS["DUCTS"][:2]:
    for k in range(1, int((u1 - u0) / 1.5)):
        uu = u0 + k * 1.5
        gbox(rf, uu - 0.04, uu + 0.04, v0 - 0.04, v1 + 0.04, zr - 0.02, z1 + 0.04, METAL, "SNEWT")
gbox(rf, 336.2, 337.1, -578.9, -578.0, zr - 0.02, zr + 0.45, DARK, "SNEWT")             # roof hatch
for uu, vv in ((346.0, -568.6), (352.6, -578.4)):
    gcyl(rf, uu, vv, 0.08, zr - 0.02, zr + 0.60, DARK, 6)                               # vent stacks
for uu in (334.0, 353.6):
    gcyl(rf, uu, VS + 0.9, 0.15, zr - 0.02, zr + 0.06, DARK, 6)                        # drains

for mb, name, cn, cm in ((rc, "F_Roof_copings", "ROOFS", 1), (rf, "F_Roof_detail", "ROOFS", 0),
                         (tf, "F_Band_coping", "STREET_FRAME", 1), (td, "F_Street_detail", DETAIL, 0),
                         (wk, "F_DeckEnd", "STREET_FRAME", 1)):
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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
