# 5035 Forbes Ave garage court (OSM way/27630242, Greek Quad, off Morewood Pl): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630242.blend \
#       --python blender/reference/greek_house_27630242/src/facades.py
# 1. re-execs massing.py (rebuilds GREEK_HOUSE_27630242_MASSING; no verify / save), 2. rebuilds every other child
# collection of GREEK_HOUSE_27630242 (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every facade is a brick (or concrete) skin OFF proud of its massing wall with recessed openings, so the massing stays
# the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2020, pano at the court mouth on Morewood Pl (40.444988, -79.941533), headings 75 / 95 / 100 / 150:
#     the N bar's court face end to end (W end piece with a lamp and placard, then man-door, garage, wide pier, garage,
#     man-door, a wide brick bay with a lamp, the same module again, then a garage by the E end), cream raised-panel
#     sectional garage doors (4 sections x 4 panels) and flush cream steel man-doors in red brick, a cream precast fascia
#     band in ~2.8 m panels over them, wall-pack lamps under the band with conduit down the brick; the black fence and
#     hedge on top of the court-end wall.
#   Street View Nov 2020, pano N of the N bar on Morewood Pl (40.445073, -79.941485), heading 135: the court E end
#     (brick base with two man-doors and two garage doors under a tall concrete wall with two lamps) and the S bar's
#     court face from its E end (man-door, garage, pier, garage, man-door, wide bay, ... ) - the S bar mirrors the N bar.
#     The N bar's W end: blank brick with a thin cap, the court fascia band's end block projecting past the corner.
#   Street View Nov 2020, pano in the Alpha Sigma Phi lot (40.444907, -79.941588), headings 60 / 85: the S bar's W end and
#     S face are blank brick with a thin light cap; the brick pier with a concrete cap at the SE corner; S of it the
#     terrace's W face, cast concrete with a dark steel door (vision panel) and a small grey electrical box.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -24.2 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "greek_house_27630242", "GREEK_HOUSE_27630242"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, SOUTH, NORTH, TER, PIER = MS["G"], MS["SOUTH"], MS["NORTH"], MS["TER"], MS["PIER"]

# ---- levels
FLOOR = 19.65                                    # court slab (DEM 19.6-19.7 along both court faces)
FASCIA_S = FASCIA_N = MS["BAND_Z0"]             # underside of the court fascia band, 22.18 (export pass, REVIEW.md low 3;
                                                 # was 22.30 / 22.35 from the lidar band edge returns)
FASCIA_E = 22.30                                 # court E end: brick base / cast-concrete wall split (unchanged)
SILL_MAX = 0.08                                  # sills at most FLOOR + 0.08 + 0.02: the integrate terrain patch puts the
                                                 # court at <= 19.75, and the garage heads stay under the band
GD_H = 2.40                                      # sectional garage door, 8 ft (top 0.25 m under the band, Street View)
MD_H = 2.13                                      # man-door, 7 ft
GD_W, MD_W = 2.29, 1.03                          # door widths (Street View proportions, scaled to the 27.65 m face)
OFF, DW = 0.12, 0.02                             # skin plane / door plane (w, metres outward of the massing wall)
FB_D = 0.06                                      # fascia band face, proud of the brick (Street View)
OFF_NC, FB_D_NC = 0.05, 0.02                     # N bar court face: the lidar fascia edge IS the massing line v 145.90
                                                 # (DEM smeared to ~21 there), so skin + band stay within 7 cm of it
CAP = 0.16                                       # thin cap on the blank walls

BRICK, CONC, DOOR, DARK = "MAT_BrickRed", "MAT_Concrete", "MAT_GarageDoorCream", "MAT_MetalDark"

# court faces (u0 Morewood Pl end, U_E = court E end face)
U_W, U_E = SOUTH["u0"], TER["uc"]                # 312.60, 340.25
V_S, V_N = SOUTH["v1"], NORTH["v0"]              # 134.65, 145.90

# door rhythm: (kind, width), kind 'b' brick, 'm' man-door, 'g' garage; one module = m g PIER g m
MOD = [("m", MD_W), ("b", 0.34), ("g", GD_W), ("b", 1.60), ("g", GD_W), ("b", 0.57), ("m", MD_W)]
WIDE = 3.66
L_COURT = U_E - U_W                              # 27.65
# N bar court face from the W end (Street View heading 75 / 95)
SEQ_N = [("b", 2.05)] + MOD + [("b", WIDE)] + MOD + [("b", 0.40), ("g", GD_W)]
# S bar court face from the E end (heading 135; its W end is hidden by the planter shrub, assumed point-symmetric)
SEQ_S = [("b", 0.35)] + MOD + [("b", WIDE)] + MOD + [("b", 0.40), ("g", GD_W)]
# court E end (brick base under the terrace) from the N corner: two man-doors, two garages, a man-door (behind dumpsters)
SEQ_E = [("b", 0.35), ("m", MD_W), ("b", 0.30), ("m", MD_W), ("b", 0.45), ("g", GD_W), ("b", 0.80), ("g", GD_W),
         ("b", 0.50), ("m", MD_W)]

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


mat(DOOR, (0.80, 0.75, 0.61), 0.55, 0.1)          # cream painted steel garage doors and man-doors (Street View)
mat(DARK, (0.25, 0.26, 0.27), 0.6, 0.3)           # lamps, conduit, fence, terrace door (shared tone with other heroes)
assert all(n in bpy.data.materials for n in (BRICK, CONC))   # from massing.py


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
    """Flat skin face at w_out with rectangular holes (a, b, za, zb); each hole gets reveals back to w_in. A hole clipped
    by this skin's band continues in the next band: no reveal at a clipped edge."""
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


# ------------------------------------------------------------------ openings
def garage_door(W, a, b, zs):
    """cream raised-panel sectional door (4 sections x 4 panels) recessed in a brick opening, with the dark gap of the
    head and jamb seals"""
    zt = zs + GD_H
    W.holes.append((a, b, zs - 0.30, zt))       # opening runs under the slab edge: no sill, the door meets the paving
    W.mb.rect_w(a, b, zs - 0.30, zt, DW, 1, DOOR)          # door leaf (flush plane), collides
    d0 = DW
    W.db.box(a, b, d0, d0 + 0.03, zt - 0.06, zt, DARK, "FD")      # head seal
    W.db.box(a, a + 0.04, d0, d0 + 0.03, zs, zt - 0.06, DARK, "FR")
    W.db.box(b - 0.04, b, d0, d0 + 0.03, zs, zt - 0.06, DARK, "FL")
    sec = (GD_H - 0.06) / 4
    pw = (b - a - 0.08 - 5 * 0.12) / 4
    for r in range(4):
        z0 = zs + r * sec
        W.db.box(a + 0.04, b - 0.04, d0, d0 + 0.008, z0, z0 + 0.02, DARK, "FT")   # section joint
        for c in range(4):
            x0 = a + 0.04 + 0.12 + c * (pw + 0.12)
            W.db.box(x0, x0 + pw, d0, d0 + 0.03, z0 + 0.11, z0 + sec - 0.11, DOOR, "FTDLR")
    W.db.box(a + (b - a) / 2 - 0.10, a + (b - a) / 2 + 0.10, d0, d0 + 0.04, zs + 0.10, zs + 0.16, DARK, "FTDLR")  # lift handle


def man_door(W, a, b, zs):
    """flush cream steel man-door in a cream steel frame, dark lever handle, a concrete threshold"""
    zt = zs + MD_H
    W.holes.append((a, b, zs, zt))
    d0 = DW
    W.mb.rect_w(a, b, zs, zt, d0, 1, DOOR)
    fw = 0.06
    W.db.box(a, b, d0, OFF + 0.01, zt - fw, zt, DOOR, "FD")
    W.db.box(a, a + fw, d0, OFF + 0.01, zs, zt - fw, DOOR, "FR")
    W.db.box(b - fw, b, d0, OFF + 0.01, zs, zt - fw, DOOR, "FL")
    hs = b - fw - 0.10
    W.db.box(hs - 0.13, hs, d0, d0 + 0.07, zs + 0.98, zs + 1.02, DARK, "FTDLR")   # lever
    W.db.box(hs - 0.03, hs + 0.01, d0, d0 + 0.05, zs + 0.94, zs + 1.06, DARK, "FTDLR")  # rose
    W.mb.box(a - 0.05, b + 0.05, 0.0, OFF + 0.03, zs - 0.30, zs + 0.01, CONC, "FTLR")  # threshold


def lamp(W, sc, zt):
    """wall-pack lamp under the fascia band with a conduit down the brick (Street View)"""
    W.db.box(sc - 0.14, sc + 0.14, OFF, OFF + 0.20, zt - 0.28, zt - 0.02, DARK, "FTDLR")
    W.db.box(sc - 0.02, sc + 0.02, OFF, OFF + 0.04, zt - 1.40, zt - 0.28, DARK, "FLR")
    W.db.box(sc - 0.07, sc + 0.07, OFF, OFF + 0.06, zt - 1.55, zt - 1.40, DARK, "FTDLR")   # junction box


def layout(W, seq, s_start, zfloor_w=1.6):
    """place the door sequence along the wall from s_start; returns the end s"""
    s = s_start
    for kind, wd in seq:
        a, b = s, s + wd
        if kind in "gm":
            # sill on the court slab; sampled 1.6 m out and clamped, because the DEM along the N bar's face is smeared
            # up to ~21 by its bermed roof (NOTES.md)
            zs = min(max(W.g(a + 0.1, zfloor_w), W.g(b - 0.1, zfloor_w), FLOOR), FLOOR + SILL_MAX) + 0.02
            print("DOOR", W.name, kind, round(a, 2), "sill", round(zs, 3), "head", round(zs + (GD_H if kind == "g" else MD_H), 3))
            (garage_door if kind == "g" else man_door)(W, a, b, zs)
        s = b
    return s


def fascia_band(W, s0, s1, z0, z1, panel=2.80):
    """cream precast fascia band, panels with 20 mm joints (Street View), on the brick skin"""
    n = max(1, round((s1 - s0) / panel))
    pw = (s1 - s0) / n
    for k in range(n):
        a = s0 + k * pw + (0.01 if k else 0.0)
        b = s0 + (k + 1) * pw - (0.01 if k < n - 1 else 0.0)
        W.mb.box(a, b, OFF - 0.02, OFF + FB_D, z0, z1, CONC, "FTDLR")


def cap(W, s0, s1, z, w_in=-0.25, m=CONC):
    """thin light coping cap on a blank wall"""
    W.mb.box(s0, s1, w_in, OFF + 0.04, z - CAP, z + 0.02, m, "FTDLR")


# ================================================================== walls
# --- S bar, S face (Alpha Sigma Phi lot): blank brick, thin cap
w = Wall("BarS_S", (U_W, SOUTH["v0"]), (PIER["u0"], SOUTH["v0"]))
zg = w.ground(w=1.0) - 0.35
skin(w.mb, -OFF, w.L, zg, SOUTH["coping"] - CAP, w.holes, BRICK, OFF, 0.0)
cap(w, -OFF - 0.04, w.L, SOUTH["coping"])
emit(w, "S")

# --- S bar, W end (Morewood Pl): blank brick, thin cap
w = Wall("BarS_W", (U_W, V_S), (U_W, SOUTH["v0"]))
zg = w.ground(w=1.0) - 0.35
skin(w.mb, -OFF, w.L + OFF, zg, SOUTH["coping"] - CAP, w.holes, BRICK, OFF, 0.0)
cap(w, 0.0, w.L - 0.25, SOUTH["coping"])
emit(w, "W")

# --- S bar, court face (faces N): from the court E end to Morewood Pl
w = Wall("BarS_Court", (U_E, V_S), (U_W, V_S))
zg = w.ground(w=1.0) - 0.35
end = layout(w, SEQ_S, 0.0)
print("S court rhythm ends at s", round(end, 2), "of", round(w.L, 2))
skin(w.mb, OFF, w.L + OFF, zg, FASCIA_S, w.holes, BRICK, OFF, DW)
fascia_band(w, OFF, w.L + 0.12, FASCIA_S, SOUTH["coping"])
# the band's end block projects past the W end wall, ~0.4 m deep (Street View, lot and Morewood Pl)
w.mb.box(w.L + 0.12, w.L + 0.40, -0.35, OFF + FB_D, FASCIA_S, SOUTH["coping"] + 0.02, CONC, "FBTDLR")
# terrace return above the band at the court's E corner (u 337.0-340.25): cast concrete up to the parapet
w.mb.box(OFF, U_E - PIER["u0"], -0.40, OFF, SOUTH["coping"], TER["wall"], CONC, "FTR")
lamp(w, 0.35 + MD_W + 0.17, FASCIA_S)   # on the 0.34 m pier between the E man-door and garage (the door head now meets the lamp line)
lamp(w, 0.35 + 9.15 + WIDE / 2, FASCIA_S)
lamp(w, w.L - 1.20, FASCIA_S)
emit(w, "N")

# --- N bar, court face (faces S): from Morewood Pl to the court E end. Thinner skin (OFF_NC): see the constants.
OFF0, FB_D0 = OFF, FB_D
OFF, FB_D = OFF_NC, FB_D_NC
w = Wall("BarN_Court", (U_W, V_N), (U_E, V_N))
zg = w.ground(w=1.0) - 0.35
end = layout(w, SEQ_N, 0.0)
print("N court rhythm ends at s", round(end, 2), "of", round(w.L, 2))
skin(w.mb, -OFF0, w.L - OFF0, zg, FASCIA_N, w.holes, BRICK, OFF, DW)
fascia_band(w, -OFF0, w.L - OFF0, FASCIA_N, NORTH["coping"])
w.mb.box(-0.40, -OFF0, -0.35, OFF + FB_D, FASCIA_N, NORTH["coping"] + 0.02, CONC, "FBTDLR")   # band end block
w.mb.box(PIER["u0"] - U_W, w.L - OFF0, -0.40, OFF, NORTH["coping"], TER["wall"], CONC, "FTL")
lamp(w, 1.70, FASCIA_N)
lamp(w, 2.05 + 9.15 + WIDE / 2, FASCIA_N)
lamp(w, 2.05 + 2 * 9.15 + WIDE + 0.20, FASCIA_N)   # on the 0.40 m pier W of the E garage (the head is now ~3 cm under the band)
emit(w, "S")
OFF, FB_D = OFF0, FB_D0

# --- N bar, W end (Morewood Pl): blank brick, thin cap
w = Wall("BarN_W", (U_W, NORTH["v1"]), (U_W, V_N))
zg = w.ground(w=1.0) - 0.35
skin(w.mb, -OFF, w.L + OFF, zg, NORTH["coping"] - CAP, w.holes, BRICK, OFF, 0.0)
cap(w, -OFF - 0.04, w.L, NORTH["coping"])
emit(w, "W")

# --- N bar, N face (bermed: ground 19.6 at the W end rising to the roof by u ~322): blank brick, thin cap
w = Wall("BarN_N", (SOUTH["u1"], NORTH["v1"]), (U_W, NORTH["v1"]))
zg = w.ground(w=1.0) - 0.35
skin(w.mb, 0.0, w.L + OFF, zg, NORTH["roof"] + 0.12, w.holes, BRICK, OFF, 0.0)
cap(w, 0.0, w.L - 0.25, NORTH["roof"] + 0.12 + CAP)
emit(w, "N")

# --- court E end (faces W): brick base with doors under the tall cast-concrete retaining wall (Street View 135)
w = Wall("CourtE", (U_E, V_N), (U_E, V_S))
zg = w.ground(w=1.0) - 0.35
end = layout(w, SEQ_E, 0.0)
print("E court rhythm ends at s", round(end, 2), "of", round(w.L, 2))
skin(w.mb, OFF_NC, w.L - OFF, zg, FASCIA_E, w.holes, BRICK, OFF, DW)
skin(w.mb, OFF_NC, w.L - OFF, FASCIA_E, TER["wall"] - 0.10, [], CONC, OFF, 0.0)
w.mb.box(OFF_NC, w.L - OFF, -0.45, OFF + 0.04, TER["wall"] - 0.10, TER["wall"] + 0.02, CONC, "FTDLR")   # wall coping
for sc in (2.0, 7.4):
    w.db.box(sc - 0.14, sc + 0.14, OFF, OFF + 0.20, 23.05, 23.33, DARK, "FTDLR")      # lamps on the concrete
emit(w, "W")

# --- terrace W face S of the S bar (faces the Alpha Sigma Phi lot / Morewood Pl): cast concrete, steel door, meter box
w = Wall("TerraceW", (TER["u0"], PIER["v0"]), (TER["u0"], TER["v0"]))
zg = w.ground(w=1.0) - 0.35
zs = max(w.g(0.5, 0.8), w.g(1.4, 0.8)) + 0.02
a, b = 0.40, 1.40
w.holes.append((a, b, zs, zs + 2.13))
w.mb.rect_w(a, b, zs, zs + 2.13, DW, 1, DARK)
w.db.box(a + 0.30, b - 0.30, DW, DW + 0.01, zs + 1.55, zs + 1.90, CONC, "F")   # vision panel / louvre
w.db.box(b - 0.20, b - 0.08, DW, DW + 0.06, zs + 0.98, zs + 1.02, DARK, "FTDLR")
skin(w.mb, 0.0, w.L + OFF, zg, TER["wall"] - 0.10, w.holes, CONC, OFF, DW)
w.mb.box(0.0, w.L + OFF + 0.04, -0.45, OFF + 0.04, TER["wall"] - 0.10, TER["wall"] + 0.02, CONC, "FTDLR")
w.db.box(2.80, 3.10, OFF, OFF + 0.14, zs + 1.30, zs + 1.65, CONC, "FTDLR")              # grey electrical box
emit(w, "W")

# ================================================================== ROOFS + free-standing detail (world builder)
rf = MB()


def fxyz(P_, N, m):
    rf.face_xyz([Vector(p) for p in P_], Vector(N), m)


def gbox(u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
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


# brick pier at the SE corner: concrete cap (Street View, lot)
gbox(PIER["u0"] - 0.05, PIER["u1"] + 0.05, PIER["v0"] - 0.05, PIER["v1"] + 0.05, PIER["z1"] - 0.15, PIER["z1"] + 0.02,
     CONC)
# coping on the terrace's S and E parapets (the W and court faces get theirs from the walls above)
gbox(TER["u0"] + 0.45, TER["u1"], TER["v0"] - 0.04, TER["v0"] + 0.44, TER["wall"] - 0.10, TER["wall"] + 0.02, CONC)
ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)

# black steel picket fence on the court-end wall (Street View 95: posts, two rails, pickets; hedge behind)
rf = MB()
u_f = TER["uc"] + 0.20
z_f0, z_f1 = TER["wall"] + 0.02, TER["wall"] + 1.20
v0f, v1f = V_S - 0.20, V_N + 0.20
nposts = int((v1f - v0f) / 2.4) + 1
for k in range(nposts + 1):
    v = v0f + (v1f - v0f) * k / nposts
    gbox(u_f - 0.03, u_f + 0.03, v - 0.03, v + 0.03, z_f0, z_f1 + 0.05, DARK, "SNEWT")
for z in (z_f0 + 0.12, z_f1 - 0.08):
    gbox(u_f - 0.02, u_f + 0.02, v0f, v1f, z, z + 0.04, DARK, "EWTD")
npk = int((v1f - v0f) / 0.13)
for k in range(1, npk):
    v = v0f + (v1f - v0f) * k / npk
    gbox(u_f - 0.008, u_f + 0.008, v - 0.008, v + 0.008, z_f0 + 0.12, z_f1, DARK, "EW")
ob = bpy.data.objects.new("F_Fence_detail", rf.mesh("F_Fence_detail"))
coll(DETAIL).objects.link(ob)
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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
