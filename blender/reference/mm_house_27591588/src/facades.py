# Roselawn Houses, 10 Roselawn Terrace (OSM way/27591588): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mm_house_27591588.blend \
#       --python blender/reference/mm_house_27591588/src/facades.py
# 1. re-execs massing.py (rebuilds MM_HOUSE_27591588_MASSING; no verify / save), 2. rebuilds every other child
# collection of MM_HOUSE_27591588 (facades, porches, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every wall gets a brick (ground floor) / stucco (upper floor) skin OFF proud of its massing face with recessed
# openings, so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Jul 2007, pano "6 Roselawn Terrace" (40.442063, -79.938224) heading 241: the whole E front square on.
#     Two porches, each across a pair of townhouses: square dark-green posts, X-lattice rails, shed roofs; under each
#     porch a window at each outer end and the two front doors in the middle (lamp beside them); upper floor per pair:
#     twin window, single, single, twin (the two singles of the S pair sit under a small front gable with a shelf
#     under them). Dark green trim, cream stucco upper floor, dark red brick ground floor.
#   Street View Jul 2007, pano "5 Roselawn Terrace" (40.442226, -79.938332) heading 235: the N end from the NE. The
#     N porch's lattice rail, the porch raised well above the falling lawn, the N wall brick running up to the eave at
#     its E part (the N chimney's breast).
#   Street View 2019, pano "12 Roselawn Terrace" (40.441909, -79.938110) heading 300, and Jul 2007 "6 Roselawn
#     Terrace" (40.441981, -79.938162) heading 250: the S end and the same porch type on the S row: concrete steps of
#     5-6 risers with pipe handrails, lattice rails, posts on the porch deck, glazed front doors, the TV mast by the S
#     chimney.
#   Not seen: the W back (assumed: one back door with a concrete stoop, a kitchen window and a twin window per house,
#   two upper windows per house) and the S end (blank but for one small upper window, it faces the next row 0.6-1 m
#   away).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +28.55 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "mm_house_27591588", "MM_HOUSE_27591588"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
UW, UE, VS, VN = MS["WALL"]                          # 365.45 / 375.85 / -592.45 / -567.00
EAVE = MS["EAVE"]
Z_BELT, Z_SOFFIT, Z_EAVE, Z_DECK = MS["Z_BELT"], MS["Z_SOFFIT"], MS["Z_EAVE"], MS["Z_DECK"]
PORCH_U1, PORCH_PLANE, PORCH_T = MS["PORCH_U1"], MS["PORCH_PLANE"], MS["PORCH_T"]
PORCHES = [(v0, v1) for _, v0, v1 in MS["PORCHES"]]  # S porch, N porch
STACKS = MS["STACKS"]

OFF, GW = 0.10, 0.015              # skin plane / glass plane (w, metres outward of the massing wall)
FF = 23.00                         # first floor (massing NOTES: porch 3-6 risers above the walk, 22.9-23.0)
UP = (26.15, 27.55)                # upper-floor windows (sill, head): stucco band 25.65-27.90
GR = (23.85, 25.20)                # ground-floor windows under the porch roof (its underside is 25.59 at the wall)
KIT = (24.25, 25.20)               # kitchen windows at the back (higher sills, over the worktops)
DOOR_H = 2.05
TWIN, SINGLE, DOOR_W = 1.50, 0.85, 0.90

BRICK, STUCCO, SHINGLE, SOFFIT = "MAT_BrickRed", "MAT_Stucco", "MAT_RoofShingle", "MAT_Soffit"
GREEN, GLASS, CONC = "MAT_WindowFrameGreen", "MAT_Glass", "MAT_Concrete"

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


mat(GREEN, (0.10, 0.22, 0.17), 0.5)                       # dark green trim, sashes, doors, posts, rails (Baker Hall)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)     # shared dark glazing
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # steps, porch decks, stoops, chimney caps, sills
assert all(n in bpy.data.materials for n in (BRICK, STUCCO, SHINGLE, SOFFIT, "MAT_RoofMembrane"))   # massing.py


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
    A hole clipped by this band continues in the next band (no reveal there); a "stepped" hole (a door) gets no
    bottom reveal."""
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
def sash(W, a, b, za, zh, lites=True):
    """one double-hung unit in the opening a..b: green sash frames, the meeting rail, a 6-over-1 upper sash
    (Street View 2007: multi-pane upper sashes, plain lower ones)"""
    d0, d1 = GW, GW + 0.05
    fw = 0.06
    W.db.box(a, b, d0, d1, zh - fw, zh, GREEN, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, GREEN, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, GREEN, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, GREEN, "FL")
    zm = za + (zh - za) * 0.5
    W.db.box(a + fw, b - fw, d0, d1 + 0.02, zm - 0.035, zm + 0.035, GREEN, "FTD")        # meeting rail
    if lites:
        z0, z1 = zm + 0.035, zh - fw
        for k in (1, 2):                                                                    # 3 x 2 lites
            x = a + fw + (b - a - 2 * fw) * k / 3
            W.db.box(x - 0.015, x + 0.015, d1, d1 + 0.015, z0, z1, GREEN, "FLR")
        zc = (z0 + z1) / 2
        W.db.box(a + fw, b - fw, d1, d1 + 0.015, zc - 0.015, zc + 0.015, GREEN, "FTD")


def casing(W, a, b, za, zh, sill=True):
    """flat Arts & Crafts board casing round the opening on the wall face, a cap over the head, a projecting sill"""
    cw, d0, d1 = 0.09, OFF - 0.005, OFF + 0.025
    W.db.box(a - cw, b + cw, d0, d1, zh, zh + 0.12, GREEN, "FTLR")
    W.db.box(a - cw - 0.03, b + cw + 0.03, d0, d1 + 0.03, zh + 0.12, zh + 0.16, GREEN, "FTDLR")     # head cap
    W.db.box(a - cw, a, d0, d1, za, zh, GREEN, "FLR")
    W.db.box(b, b + cw, d0, d1, za, zh, GREEN, "FLR")
    if sill:
        W.mb.box(a - cw - 0.04, b + cw + 0.04, GW, OFF + 0.06, za - 0.06, za, GREEN, "FTDLR")


def window(W, sc, width, za, zh, twin=False):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    if twin:
        m = 0.07
        W.mb.box(sc - m, sc + m, GW, OFF + 0.025, za, zh, GREEN, "FLR")                     # centre mullion
        sash(W, a, sc - m, za, zh)
        sash(W, sc + m, b, za, zh)
    else:
        sash(W, a, b, za, zh)
    casing(W, a, b, za, zh)


def door(W, sc, zs, width=DOOR_W, lamp_side=0):
    """glazed front / back door at floor zs: green leaf, a 9-lite glass upper panel, casing, concrete threshold,
    a wall lantern beside it (Street View: lamp beside each front door)"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + DOOR_H
    W.holes.append((a, b, zs, zt, "stepped"))
    zg0, zg1 = zs + 1.00, zt - 0.20
    W.mb.rect_w(a, b, zs, zg0, GW, 1, GREEN)
    W.mb.rect_w(a, b, zg1, zt, GW, 1, GREEN)
    W.mb.rect_w(a, a + 0.14, zg0, zg1, GW, 1, GREEN)
    W.mb.rect_w(b - 0.14, b, zg0, zg1, GW, 1, GREEN)
    W.mb.rect_w(a + 0.14, b - 0.14, zg0, zg1, GW, 1, GLASS)
    for k in (1, 2):
        x = a + 0.14 + (b - a - 0.28) * k / 3
        W.db.box(x - 0.012, x + 0.012, GW, GW + 0.02, zg0, zg1, GREEN, "FLR")
        z = zg0 + (zg1 - zg0) * k / 3
        W.db.box(a + 0.14, b - 0.14, GW, GW + 0.02, z - 0.012, z + 0.012, GREEN, "FTD")
    W.db.box(a + 0.10, b - 0.10, GW, GW + 0.02, zs + 0.15, zs + 0.85, GREEN, "FTDLR")      # raised lower panel
    W.db.box(b - 0.16, b - 0.10, GW, GW + 0.07, zs + 0.95, zs + 1.05, CONC, "FTDLR")       # knob
    casing(W, a, b, zs, zt, sill=False)
    W.mb.box(a - 0.05, b + 0.05, 0.0, OFF + 0.04, zs - 0.03, zs + 0.02, CONC, "FTLR")     # threshold, 2 cm proud
    #                                                                     of the deck / stoop (no coplanar flicker)
    if lamp_side:
        x = (b + 0.32) if lamp_side > 0 else (a - 0.32)
        W.db.box(x - 0.08, x + 0.08, OFF, OFF + 0.14, zs + 1.70, zs + 1.98, GREEN, "FTDLR")
        W.db.box(x - 0.06, x + 0.06, OFF + 0.02, OFF + 0.12, zs + 1.74, zs + 1.94, GLASS, "FLR")


def band(W, s0, s1, z, m=GREEN):
    """belt trim board where the brick ground floor meets the stucco upper floor"""
    W.mb.box(s0, s1, OFF - 0.01, OFF + 0.04, z - 0.10, z + 0.06, m, "FTD")


def walls_up(W, s0, s1, zg, holes, stucco_bays=()):
    """brick ground floor, stucco upper floor; `stucco_bays` = (a, b) ranges where the ground floor is stucco from
    the porch floor FF up to the belt (review 2026-12: the wall round the paired entrances is cream, pano 241/262)"""
    if not stucco_bays:
        skin(W.mb, s0, s1, zg, Z_BELT, holes, BRICK, OFF, GW)
    else:
        skin(W.mb, s0, s1, zg, FF, holes, BRICK, OFF, GW)
        u = s0
        for a, b in sorted(stucco_bays):
            skin(W.mb, u, a, FF, Z_BELT, holes, BRICK, OFF, GW)
            skin(W.mb, a, b, FF, Z_BELT, holes, STUCCO, OFF, GW)
            for x in (a, b):                                       # corner board on the brick / stucco seam
                W.db.box(x - 0.045, x + 0.045, OFF - 0.005, OFF + 0.02, FF, Z_BELT - 0.10, GREEN, "FLR")
            u = b
        skin(W.mb, u, s1, FF, Z_BELT, holes, BRICK, OFF, GW)
    skin(W.mb, s0, s1, Z_BELT, Z_SOFFIT + 0.01, holes, STUCCO, OFF, GW)
    band(W, s0, s1, Z_BELT)


# ================================================================== layout (grid v, S to N)
# Party walls (massing NOTES, the roof flues): v -586.0 / -579.5 / -573.2. Each porch serves a pair of houses; the
# pair's two doors sit either side of the porch centre, the windows at its outer ends (Street View 241).
PAIRS = []
for v0, v1 in PORCHES:
    vc = 0.5 * (v0 + v1)
    PAIRS.append(dict(vc=vc, v0=v0, v1=v1,
                      doors=(vc - 0.75, vc + 0.75),
                      twins=(vc - 3.90, vc + 3.90),            # ground-floor and upper twin windows at the outer ends
                      singles=(vc - 1.05, vc + 1.05)))         # upper singles over the doors
GABLE_PAIR = 0                                                  # the small front gable is over the S pair
PARTY = (-586.0, -579.5, -573.2)


# ================================================================== E FRONT (Roselawn Terrace, outward +u)
def facade_e():
    w = Wall("E", (UE, VS), (UE, VN))                          # s = v - VS
    S = lambda v: v - VS
    for k, P in enumerate(PAIRS):
        for i, vd in enumerate(P["doors"]):
            door(w, S(vd), FF, lamp_side=(-1 if i == 0 else 1))
        for vt in P["twins"]:
            window(w, S(vt), TWIN, *GR, twin=True)
            window(w, S(vt), TWIN, *UP, twin=True)
        for vs in P["singles"]:
            window(w, S(vs), SINGLE, *UP)
        if k == GABLE_PAIR:
            # plant shelf on brackets under the two singles beneath the gable (Street View 241)
            a, b = S(P["singles"][0]) - SINGLE / 2 - 0.25, S(P["singles"][1]) + SINGLE / 2 + 0.25
            w.mb.box(a, b, OFF, OFF + 0.28, UP[0] - 0.20, UP[0] - 0.10, GREEN, "FTDLR")
            for x in (a + 0.15, (a + b) / 2, b - 0.15):
                w.db.box(x - 0.04, x + 0.04, OFF, OFF + 0.22, UP[0] - 0.45, UP[0] - 0.20, GREEN, "FDLR")
    zg = w.ground(w=1.0) - 0.30
    walls_up(w, -OFF, w.L + OFF, zg, w.holes, stucco_bays=[(S(P["vc"] - 2.9), S(P["vc"] + 2.9)) for P in PAIRS])
    # downspout in the gap between the porches (Street View 241)
    x = S(-579.35)
    w.db.box(x - 0.05, x + 0.05, OFF, OFF + 0.10, w.ground(w=1.0) - 0.05, Z_SOFFIT, SOFFIT, "FLR")
    emit(w, "E")


# ================================================================== W BACK (outward -u): ASSUMED layout
def facade_w():
    w = Wall("W", (UW, VN), (UW, VS))                          # s = VN - v
    S = lambda v: VN - v
    stoops = []
    for pc in (PARTY[0], PARTY[2]):                            # pair centres at the back = the shared party walls
        for sg in (-1, 1):
            vd = pc + sg * 1.10
            zs = FF
            door(w, S(vd), zs, width=0.85, lamp_side=sg)
            stoops.append(vd)
            window(w, S(pc + sg * 2.45), SINGLE, *KIT)             # kitchen window
            window(w, S(pc + sg * 4.35), TWIN, *GR, twin=True)    # back room
            window(w, S(pc + sg * 1.55), SINGLE, *UP)
            window(w, S(pc + sg * 4.35), TWIN, *UP, twin=True)
    zg = w.ground(w=1.0) - 0.30
    walls_up(w, -OFF, w.L + OFF, zg, w.holes)
    for v in (-582.75, -579.5):
        x = S(v)
        w.db.box(x - 0.05, x + 0.05, OFF, OFF + 0.10, w.ground(w=1.0) - 0.05, Z_SOFFIT, SOFFIT, "FLR")
    emit(w, "W")
    return stoops


# ================================================================== N END (Margaret Morrison side, outward +v)
CHIM_N = (372.45, 374.35)          # the N stack (massing M_Chimney_N u 372.55-374.25) runs down the wall as a breast


def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))                          # s = UE - u
    S = lambda u: UE - u
    window(w, S(370.0), SINGLE, *UP)
    window(w, S(367.4), SINGLE, *UP)
    window(w, S(368.7), SINGLE, *GR)
    zg = w.ground(w=1.0) - 0.30
    walls_up(w, -OFF, w.L + OFF, zg, w.holes)
    a, b = S(CHIM_N[1]), S(CHIM_N[0])
    w.mb.box(a, b, 0.0, OFF + 0.12, zg, Z_SOFFIT + 0.02, BRICK, "FTLR")                 # chimney breast
    w.mb.box(a - 0.04, b + 0.04, OFF, OFF + 0.17, Z_BELT - 0.10, Z_BELT + 0.02, BRICK, "FTDLR")  # corbel course
    emit(w, "N")


# ================================================================== S END (faces the next row 0.6-1 m away)
def facade_s():
    w = Wall("S", (UW, VS), (UE, VS))                          # s = u - UW
    S = lambda u: u - UW
    window(w, S(370.65), 0.70, UP[0] + 0.30, UP[1])
    zg = w.ground(w=1.0) - 0.30
    walls_up(w, -OFF, w.L + OFF, zg, w.holes)
    emit(w, "S")


facade_e()
STOOPS = facade_w()
facade_n()
facade_s()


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
    """square bar between grid points p0 and p1 (u, v, z); `side` (grid) fixes the roll; half sizes h1 (along side),
    h2 (across)"""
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


def stair(mb, u_edge, sgn, vc, width, z_top, z_ground, m, tread=0.28, n=None, z_base=None):
    """concrete steps from a landing edge u_edge (stepping out along sgn*u) down to grade; n risers of equal rise"""
    n = n or max(1, round((z_top - z_ground) / 0.18))
    rise = (z_top - z_ground) / n
    zb = (z_ground if z_base is None else z_base) - 0.25
    for j in range(1, n):
        d0, d1 = (j - 1) * tread, j * tread
        ua, ub = sorted((u_edge + sgn * d0, u_edge + sgn * d1))
        gbox(mb, ua, ub, vc - width / 2, vc + width / 2, zb, z_top - j * rise, m, "SNEWT")
    return n, rise, (n - 1) * tread


def porch_under(u):
    a, b, c = PORCH_PLANE
    return a * u + c - PORCH_T


pc_, pd_, rf, rd = MB(), MB(), MB(), MB()     # porch (collides), porch detail, roof (collides), roof detail

# ================================================================== PORCHES (E front)
POST_U = (PORCH_U1 - 0.38, PORCH_U1 - 0.12)            # 0.26 m square posts set in 0.12 from the roof edge
DECK_U1 = PORCH_U1 - 0.05
RAIL = (FF + 0.10, FF + 0.84)                          # bottom / top rail
for P in PAIRS:
    v0, v1, vc = P["v0"], P["v1"], P["vc"]
    g_lo = min(gzu(u, v) for u in (376.5, 378.0, 379.5) for v in (v0, vc, v1))
    # brick foundation wall closed under the deck; painted deck on top (Street View: the porch floor stands 0.9-1.5 m
    # above the falling lawn, on brick)
    # posts: both ends, and either side of the steps in the middle
    pv = [v0 + 0.14, vc - 1.30, vc + 1.30, v1 - 0.14]
    # brick piers (0.45 m) under the posts, the panels between them recessed 0.10 m and in shadow (review 2026-12:
    # pano "5 Roselawn Terrace" heading 215)
    RC, z_f0, z_f1 = 0.10, g_lo - 0.30, FF - 0.10
    gbox(pc_, UE, DECK_U1 - RC, v0, v1, z_f0, z_f1, BRICK, "SNWD")
    gbox(pc_, UE, DECK_U1 - RC, v0, v1, z_f0, z_f1, SOFFIT, "E")
    for v in pv:
        gbox(pc_, DECK_U1 - RC, DECK_U1, max(v0, v - 0.225), min(v1, v + 0.225), z_f0, z_f1, BRICK, "SNED")
    gbox(pc_, UE, DECK_U1 + 0.04, v0 - 0.04, v1 + 0.04, FF - 0.10, FF, CONC, "SNEWTD")
    z_beam = porch_under(POST_U[1]) - 0.22
    for v in pv:
        gbox(pc_, POST_U[0], POST_U[1], v - 0.13, v + 0.13, FF, z_beam, GREEN, "SNEWD")
        gbox(pd_, POST_U[0] - 0.04, POST_U[1] + 0.04, v - 0.17, v + 0.17, FF, FF + 0.18, GREEN, "SNEWT")   # base
    # beam under the porch roof along the post line, and a fascia board on the roof edge
    gbox(pc_, POST_U[0], POST_U[1], v0 + 0.01, v1 - 0.01, z_beam, porch_under(POST_U[0]) + 0.02, GREEN, "SNEWD")
    gbox(pd_, PORCH_U1, PORCH_U1 + 0.03, v0 - 0.03, v1 + 0.03, porch_under(PORCH_U1) - 0.04,
         porch_under(PORCH_U1) + PORCH_T + 0.01, GREEN, "SNEWTD")
    gbox(pd_, PORCH_U1 + 0.03, PORCH_U1 + 0.15, v0 - 0.03, v1 + 0.03, porch_under(PORCH_U1) + PORCH_T - 0.12,
         porch_under(PORCH_U1) + PORCH_T - 0.02, SOFFIT, "SNEWTD")                                    # gutter
    # X-lattice rails between the posts (Street View: one X per ~0.7 m panel between a top and a bottom rail)
    uc_r = 0.5 * (POST_U[0] + POST_U[1])
    runs = [("v", uc_r, pv[0] + 0.13, pv[1] - 0.13), ("v", uc_r, pv[2] + 0.13, pv[3] - 0.13),
            ("u", v0 + 0.14, UE + OFF + 0.02, POST_U[0]), ("u", v1 - 0.14, UE + OFF + 0.02, POST_U[0])]
    for kind, c, s0, s1 in runs:
        def pt(s, z):
            return (c, s, z) if kind == "v" else (s, c, z)
        side = (1, 0, 0) if kind == "v" else (0, 1, 0)
        if kind == "v":
            gbox(pc_, c - 0.05, c + 0.05, s0, s1, RAIL[1], RAIL[1] + 0.07, GREEN, "SNEWTD")
            gbox(pd_, c - 0.04, c + 0.04, s0, s1, RAIL[0] - 0.05, RAIL[0], GREEN, "EWTD")
        else:
            gbox(pc_, s0, s1, c - 0.05, c + 0.05, RAIL[1], RAIL[1] + 0.07, GREEN, "SNEWTD")
            gbox(pd_, s0, s1, c - 0.04, c + 0.04, RAIL[0] - 0.05, RAIL[0], GREEN, "SNTD")
        n = max(1, round((s1 - s0) / 0.70))
        for k in range(n):
            a, b = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
            bar3(pd_, pt(a, RAIL[0]), pt(b, RAIL[1]), side, 0.022, 0.022, GREEN)
            bar3(pd_, pt(a, RAIL[1]), pt(b, RAIL[0]), side, 0.022, 0.022, GREEN)
            if k:
                bar3(pd_, pt(a, RAIL[0]), pt(a, RAIL[1]), side, 0.025, 0.025, GREEN)
    # concrete steps down to the walk in front of the doors, with pipe handrails (Street View 2019, S row)
    g_st = gzu(PORCH_U1 + 1.2, vc)
    n, rise, run = stair(pc_, DECK_U1, +1, vc, 2.30, FF, g_st, CONC)
    print("PORCH", round(vc, 2), "grade", round(g_st, 2), "risers", n, "rise", round(rise, 3))
    for sv in (vc - 1.08, vc + 1.08):
        for d in (0.0, run):
            gbox(pd_, DECK_U1 + d - 0.02, DECK_U1 + d + 0.02, sv - 0.02, sv + 0.02,
                 FF - (d / 0.28) * rise if d else FF, (FF - (d / 0.28) * rise if d else FF) + 0.90, GREEN, "SNEWT")
        bar3(pd_, (DECK_U1, sv, FF + 0.90), (DECK_U1 + run, sv, FF - (run / 0.28) * rise + 0.90), (0, 1, 0),
             0.02, 0.02, GREEN, caps=True)

# ---- back stoops (ASSUMED: a concrete stoop and steps at each back door; lidar shows a 24.0-24.4 level band behind
# houses 1-2 that may be landings, NOTES.md)
def gzb(u, v):
    """bilinear DEM at grid point (u, v)"""
    x, y = G(u, v)
    fx, fy = (x - _d["x0"]) / _d["cell"], (y - _d["y0"]) / _d["cell"]
    i0 = min(max(int(math.floor(fx)), 0), _d["nx"] - 2)
    j0 = min(max(int(math.floor(fy)), 0), _d["ny"] - 2)
    tx, ty = min(max(fx - i0, 0), 1), min(max(fy - j0, 0), 1)
    z = lambda i, j: _d["z"][j * _d["nx"] + i]
    return ((z(i0, j0) * (1 - tx) + z(i0 + 1, j0) * tx) * (1 - ty)
            + (z(i0, j0 + 1) * (1 - tx) + z(i0 + 1, j0 + 1) * tx) * ty)


def gz_strip(u, vc, half):
    return max(gzb(u, vc + k * half) for k in (-1, 0, 1))


# The grade behind houses 1-2 RISES to the W, so the step count comes from the DEM where the flight lands (review
# 2026-12: fixed-count steps ran 0.2-0.5 m into the slope). Grow n until the foot of n risers (n-1 treads) is no more
# than one riser + 0.10 below the last tread, and every tread stands clear of the DEM under it.
TREAD, RISER = 0.28, 0.18
for vd in STOOPS:
    zt = FF - 0.02
    u_e = UW - 1.20
    # where the grade climbs back towards the floor (houses 1-2: 23.0 by u ~363.1), run the pad out until the grade
    # is at most one riser below it and step straight off it (0 treads)
    for k in range(0, 33):
        uk = UW - 1.20 - 0.05 * k
        if gz_strip(uk - 0.10, vd, 0.55) >= zt - (RISER + 0.02):
            u_e = uk
            break
    g_b = min(gzb(u, vd + dv) for u in (u_e, UW - 1.20, UW) for dv in (-0.6, 0.0, 0.6))
    gbox(pc_, u_e, UW, vd - 0.65, vd + 0.65, g_b - 0.30, zt, CONC, "SNEWTD")
    if u_e < UW - 1.20 - 1e-6:
        print("STOOP", round(vd, 2), "pad out to u", round(u_e, 2), "single riser", round(zt - gz_strip(u_e - 0.1, vd, 0.55), 3))
        continue
    n_use, g_f = 0, gz_strip(u_e - 0.10, vd, 0.55)
    for n in range(1, 12):
        g_f = gz_strip(u_e - (n - 1) * TREAD - 0.10, vd, 0.55)        # grade just past the last tread
        rise = (zt - g_f) / n
        treads_ok = all(zt - j * rise >= gz_strip(u_e - (j - 0.5) * TREAD, vd, 0.55) + 0.03 for j in range(1, n))
        if rise <= RISER + 0.02 and treads_ok:
            n_use = n
            break
    if n_use == 0 or zt - g_f < 0.10:
        print("STOOP", round(vd, 2), "landing only, grade", round(g_f, 2))
        continue
    g_lo_b = min(gz_strip(u_e - (j - 0.5) * TREAD, vd, 0.55) for j in range(1, n_use + 1))
    stair(pc_, u_e, -1, vd, 1.10, zt, g_f, CONC, n=n_use, z_base=min(g_f, g_lo_b, g_b))
    print("STOOP", round(vd, 2), "risers", n_use, "rise", round((zt - g_f) / n_use, 3), "foot grade", round(g_f, 2))

# ================================================================== ROOFS
U0, U1, V0, V1 = EAVE
# fascia board + gutter round the main eave (Street View: dark fascia, gutter, downspouts)
o = 0.02
gbox(rd, U0 - o - 0.03, U1 + o + 0.03, V0 - o - 0.03, V1 + o + 0.03, Z_SOFFIT - 0.02, Z_EAVE + 0.02, SOFFIT, "SNEW")
for (ua, ub, va, vb) in ((U1 + 0.05, U1 + 0.17, V0 + 0.0, V1 - 0.0), (U0 - 0.17, U0 - 0.05, V0, V1)):
    gbox(rd, ua, ub, va, vb, Z_EAVE - 0.14, Z_EAVE - 0.02, SOFFIT, "SNEWTD")
for (va, vb) in ((V1 + 0.05, V1 + 0.17), (V0 - 0.17, V0 - 0.05)):
    gbox(rd, U0 - 0.17, U1 + 0.17, va, vb, Z_EAVE - 0.14, Z_EAVE - 0.02, SOFFIT, "SNEWTD")

# small front gable over the S pair (Street View 241: a low pediment on the eave over the two upper singles; < 1 m
# above the skirt, not separable in the lidar, massing NOTES)
vg = PAIRS[GABLE_PAIR]["vc"]
hw, uf, ur, zb, za = 1.95, U1 + 0.08, 374.55, Z_EAVE - 0.02, Z_EAVE + 1.12
F = [(uf, vg - hw, zb), (uf, vg + hw, zb), (uf, vg, za)]
B = [(ur, vg - hw, zb), (ur, vg + hw, zb), (ur, vg, za)]
fxyz(rf, [W3(p) for p in F], tuple(W3((1, 0, 0))), SOFFIT)                                # gable face (boarded)
fxyz(rf, [W3(F[0]), W3(B[0]), W3(B[2]), W3(F[2])], tuple(W3((0, -1, 1))), SHINGLE)
fxyz(rf, [W3(F[1]), W3(B[1]), W3(B[2]), W3(F[2])], tuple(W3((0, 1, 1))), SHINGLE)
fxyz(rf, [W3(F[0]), W3(F[1]), W3(B[1]), W3(B[0])], (0, 0, -1), SOFFIT)
# verge boards and a louvred vent in the gable
for sg in (-1, 1):
    bar3(rd, (uf + 0.04, vg + sg * (hw + 0.05), zb - 0.06), (uf + 0.04, vg, za + 0.06), (1, 0, 0), 0.04, 0.07, GREEN,
         caps=True)
gbox(rd, uf, uf + 0.03, vg - 0.30, vg + 0.30, zb + 0.25, zb + 0.70, GREEN, "SNEWTD")
for k in range(4):
    z = zb + 0.32 + k * 0.10
    gbox(rd, uf + 0.03, uf + 0.05, vg - 0.25, vg + 0.25, z, z + 0.03, SOFFIT, "ETD")

# concrete caps on the chimneys and flues
for name, u0, u1, v0, v1, z1 in STACKS:
    e = 0.05 if name.startswith("M_Chimney") else 0.03
    gbox(rf, u0 - e, u1 + e, v0 - e, v1 + e, z1 - 0.06, z1 + 0.04, CONC)
    if name.startswith("M_Flue"):
        gbox(rd, (u0 + u1) / 2 - 0.10, (u0 + u1) / 2 + 0.10, (v0 + v1) / 2 - 0.10, (v0 + v1) / 2 + 0.10,
             z1 + 0.04, z1 + 0.22, SOFFIT, "SNEWT")                                            # flue pot

# TV antenna by the S chimney (massing: returns at u 372.3-372.96, v -592.3..-590.85 up to 32.4; Street View 2007)
mu, mv = 372.62, -591.55
gbox(rd, mu - 0.025, mu + 0.025, mv - 0.025, mv + 0.025, 28.60, 32.40, SOFFIT, "SNEWT")
for z, L in ((31.6, 0.75), (32.0, 0.6), (32.3, 0.45)):
    gbox(rd, mu - 0.012, mu + 0.012, mv - L, mv + L, z, z + 0.02, SOFFIT, "SNEWTD")

for mb, name, cn, cm in ((pc_, "F_Porches", "PORCHES", 1), (pd_, "F_Porch_detail", DETAIL, 0),
                         (rf, "F_Roof_gable_caps", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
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
