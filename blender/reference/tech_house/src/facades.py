# Tech House (CMU housing, 31 Roselawn Terrace; OSM way/27591602): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/tech_house.blend \
#       --python blender/reference/tech_house/src/facades.py
# 1. re-execs massing.py (rebuilds TECH_HOUSE_MASSING; no verify / save), 2. rebuilds every other child collection of
# TECH_HOUSE (facades, entry, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every wall with openings gets a skin OFF proud of its massing face with recessed openings, so the massing stays the
# shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Jul 2007, pano "12 Roselawn Terrace" (40.4419085, -79.93811) heading 80: the W front. Cream lap siding
#     on both floors, white corner boards; ground floor: a group of three double-hung windows (narrow / wide / narrow)
#     N of centre, the front door near the S corner under a white arched hood on slim columns; upper floor: three single
#     double-hungs (N, middle, over the door); the shed dormer above.
#   Street View Jul 2007, pano "6 Roselawn Terrace" (40.4419805, -79.9381621) heading 125: the NW corner, the N face,
#     the E wing's low hip and single N window, the white flat-roofed garage beyond.
#   Google 3D (recent) from the N (camera 40.44226, -79.93805, heading 160) and NNE: the N face has a RED-BROWN BRICK
#     ground floor with two wide multi-light window groups (about 4 x 2 lites each) and a light upper floor with two
#     windows; the main E upper wall shows windows over the wing roof. The 2007 pano shows the N ground floor light, so
#     the brick is taken as the current state (newer source); the W front keeps the 2007 clapboard (no newer view: it
#     is under the canopy in 3D). Flagged in NOTES.md.
#   Not seen (ASSUMED): the S side, the wing's E / S faces, the garage E / S faces, the garage door count (2 doors).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +28.55 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "tech_house", "TECH_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MAIN, ROOF, DORMER, CHIM = MS["MAIN"], MS["ROOF"], MS["DORMER"], MS["CHIM"]
WING, WROOF, GAR, HOOD = MS["WING"], MS["WING_ROOF"], MS["GARAGE"], MS["HOOD"]
UW, UE, VS, VN = MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]      # 397.10 / 405.60 / -614.80 / -605.15
Z_SOFFIT = ROOF["z_soffit"]                                          # 30.60

OFF, GW = 0.10, 0.015              # skin plane / glass plane (w, metres outward of the massing wall)
FF = 25.15                         # first floor: W grade 24.6-24.8 + two risers (massing NOTES)
Z_FOUND = 24.95                    # top of the parged foundation band under the siding
Z_BELT = 27.90                     # second-floor line: top of the N brick, belt board
GR = (25.95, 27.35)                # ground-floor windows (sill, head)
UP = (28.55, 30.05)                # upper-floor windows
UPE = (28.95, 30.05)               # main E upper windows (over the wing roof, which meets the wall at 28.64)
WGR = (25.95, 27.30)               # wing windows (wing soffit 27.65)
DOOR_W, DOOR_H = 0.95, 2.10
SINGLE = 0.85

CREAM, SHINGLE, BRICK, WHITE = "MAT_SidingCream", "MAT_RoofShingle", "MAT_BrickRed", "MAT_WhitePanel"
MEMB, GLASS, CONC, WOOD = "MAT_RoofMembraneDark", "MAT_Glass", "MAT_Concrete", "MAT_WoodRedBrown"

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # foundation band, steps, landing, sills, chimney cap
mat(WOOD, (0.30, 0.13, 0.08), 0.6)                        # the red-brown front door (Street View 2007)
assert all(n in bpy.data.materials for n in (CREAM, SHINGLE, BRICK, WHITE, MEMB))     # massing.py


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

    def ground(s, w=1.0, fn=min, s0=0.0, s1=None):
        s1 = s.L if s1 is None else s1
        n = max(2, int(s1 - s0) + 1)
        return fn(gz(*s.xy(s0 + (s1 - s0) * k / (n - 1), w)) for k in range(n))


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


def caps(W, s0, s1, z0, z1, m, ends="LR", bottom=False):
    """close the OFF-thick skin edge where it does not meet another skin"""
    if "L" in ends:
        W.mb.rect_s(s0, 0.0, OFF, z0, z1, -1, m)
    if "R" in ends:
        W.mb.rect_s(s1, 0.0, OFF, z0, z1, 1, m)
    if bottom:
        W.mb.rect_z(s0, s1, 0.0, OFF, z0, -1, m)


def laps(W, s0, s1, z0, z1, pitch=0.20, floor=None):
    """lap-siding shadow lines: a 12 mm drip edge at every course, broken round the openings (detail, no collide).
    floor(s) = the skin's sloped bottom (a roof line - 0.03): a course is dropped where the roof is above it."""
    z = z0 + pitch
    while z < z1 - 0.05:
        cut = sorted((h[0] - 0.11, h[1] + 0.11) for h in W.holes if h[2] - 0.12 <= z <= h[3] + 0.20)
        if floor is not None:
            n = max(2, int((s1 - s0) / 0.02) + 1)
            bad = [floor(s0 + (s1 - s0) * k / (n - 1)) + 0.03 > z - 0.035 for k in range(n)]
            k = 0
            while k < n:
                if bad[k]:
                    k1 = k
                    while k1 + 1 < n and bad[k1 + 1]:
                        k1 += 1
                    cut.append((s0 + (s1 - s0) * (k - 1) / (n - 1), s0 + (s1 - s0) * (k1 + 1) / (n - 1)))
                    k = k1 + 1
                else:
                    k += 1
            cut.sort()
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 0.05:
                W.db.box(u, a, OFF, OFF + 0.012, z - 0.028, z, CREAM, "FD")
            u = max(u, b)
        z += pitch


def corner_boards(W, s0, s1, z0, z1, zl=None):
    """white corner boards at both skin ends; zl = (bottom at s0, bottom at s1) overrides z0 per end"""
    for k, a in enumerate((s0, s1 - 0.14)):
        z0 = zl[k] if zl else z0
        W.db.box(a, a + 0.14, OFF, OFF + 0.025, z0, z1, WHITE, "FTLR")


def frieze(W, s0, s1, z1):
    W.mb.box(s0, s1, OFF - 0.01, OFF + 0.025, z1 - 0.22, z1, WHITE, "FD")


# ------------------------------------------------------------------ openings
def sash(W, a, b, za, zh, upper_lites=0):
    """one white double-hung unit in the opening a..b: frame, meeting rail; optional vertical muntins in the upper sash"""
    d0, d1 = GW, GW + 0.05
    fw = 0.06
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    zm = za + (zh - za) * 0.5
    W.db.box(a + fw, b - fw, d0, d1 + 0.02, zm - 0.035, zm + 0.035, WHITE, "FTD")        # meeting rail
    for k in range(1, upper_lites):
        x = a + fw + (b - a - 2 * fw) * k / upper_lites
        W.db.box(x - 0.015, x + 0.015, d1, d1 + 0.015, zm + 0.035, zh - fw, WHITE, "FLR")


def casement_group(W, a, b, za, zh, units=4):
    """multi-light casement group (the N ground floor, Google 3D: about 4 x 2 lites): white frame, mullions between the
    units, one horizontal muntin in each"""
    d0, d1 = GW, GW + 0.05
    fw = 0.07
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    for k in range(1, units):
        x = a + (b - a) * k / units
        W.mb.box(x - 0.04, x + 0.04, GW, OFF - 0.02, za + fw, zh - fw, WHITE, "FLR")            # mullion
    zm = za + (zh - za) * 0.55
    W.db.box(a + fw, b - fw, d0, d1, zm - 0.02, zm + 0.02, WHITE, "FTD")                       # muntin


def casing(W, a, b, za, zh, sill=True):
    """flat white board casing round the opening on the siding, a cap over the head, a projecting sill"""
    cw, d0, d1 = 0.10, OFF, OFF + 0.025          # flush on the skin (export pass: no coplanar slivers in the reveals)
    W.db.box(a - cw, b + cw, d0, d1, zh, zh + 0.12, WHITE, "FTDLR")
    W.db.box(a - cw - 0.03, b + cw + 0.03, d0, d1 + 0.03, zh + 0.12, zh + 0.16, WHITE, "FTDLR")     # head cap
    W.db.box(a - cw, a, d0, d1, za, zh, WHITE, "FLR")
    W.db.box(b, b + cw, d0, d1, za, zh, WHITE, "FLR")
    if sill:
        W.mb.box(a - cw - 0.04, b + cw + 0.04, GW, OFF + 0.06, za - 0.06, za, WHITE, "FTDLR")


def brick_trim(W, a, b, za, zh):
    """windows in the brick: a concrete sill and a soldier-course lintel (brick, a touch proud)"""
    W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.05, za - 0.07, za, CONC, "FTDLR")
    W.db.box(a - 0.05, b + 0.05, OFF, OFF + 0.015, zh, zh + 0.22, BRICK, "FTDLR")


def window(W, sc, width, za, zh, units=1, brick=False, lites=0):
    """double-hung opening (units side by side with 0.12 m mullions), or a casement group on the brick (units > 1)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    if brick:
        casement_group(W, a, b, za, zh, units)
        brick_trim(W, a, b, za, zh)
        return
    if units == 1:
        sash(W, a, b, za, zh, lites)
    else:
        m = 0.06
        cuts = [a] + [a + (b - a) * k / units for k in range(1, units)] + [b]
        for k in range(units):
            x0 = cuts[k] + (m if k else 0)
            x1 = cuts[k + 1] - (m if k < units - 1 else 0)
            sash(W, x0, x1, za, zh, lites)
            if k:
                W.mb.box(cuts[k] - m, cuts[k] + m, GW, OFF + 0.025, za, zh, WHITE, "FLR")   # mullion
    casing(W, a, b, za, zh)


def triple(W, sc, za, zh, widths=(0.75, 1.05, 0.75)):
    """the W front's grouped double-hungs (narrow / wide / narrow, Street View 2007), one casing round the group"""
    m = 0.12
    tot = sum(widths) + m * (len(widths) - 1)
    a = sc - tot / 2
    W.holes.append((a, a + tot, za, zh))
    W.mb.rect_w(a, a + tot, za, zh, GW, 1, GLASS)
    x = a
    for k, wd in enumerate(widths):
        sash(W, x, x + wd, za, zh)
        x += wd
        if k < len(widths) - 1:
            W.mb.box(x, x + m, GW, OFF + 0.025, za, zh, WHITE, "FLR")
            x += m
    casing(W, a, a + tot, za, zh)


def front_door(W, sc, zs):
    """red-brown front door with three small lites high up, a 4-lite transom, white casing, concrete threshold"""
    a, b = sc - DOOR_W / 2, sc + DOOR_W / 2
    zt = zs + DOOR_H
    ztr = zt + 0.38
    W.holes.append((a, b, zs, ztr, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, WOOD)
    W.mb.rect_w(a, b, zt + 0.06, ztr, GW, 1, GLASS)
    W.db.box(a, b, GW, GW + 0.04, zt, zt + 0.06, WHITE, "FTD")                                   # transom bar
    for k in (1, 2, 3):
        x = a + (b - a) * k / 4
        W.db.box(x - 0.012, x + 0.012, GW, GW + 0.02, zt + 0.06, ztr, WHITE, "FLR")
    for k in range(3):                                                                         # three lites
        x0 = a + 0.14 + k * (b - a - 0.28) / 3
        W.db.box(x0 + 0.02, x0 + (b - a - 0.28) / 3 - 0.02, GW, GW + 0.005, zt - 0.55, zt - 0.25, GLASS, "F")
    for z0, z1 in ((zs + 0.15, zs + 0.85), (zs + 0.95, zt - 0.65)):                               # raised panels
        W.db.box(a + 0.12, b - 0.12, GW, GW + 0.02, z0, z1, WOOD, "FTDLR")
    W.db.box(b - 0.16, b - 0.10, GW, GW + 0.07, zs + 0.95, zs + 1.02, WHITE, "FTDLR")            # knob
    casing(W, a, b, zs, ztr, sill=False)
    W.mb.box(a - 0.05, b + 0.05, 0.0, OFF + 0.04, zs - 0.03, zs + 0.02, CONC, "FTLR")           # threshold


# ================================================================== MAIN W FRONT (Roselawn Terrace, outward -u)
V_DOOR = -612.90
def facade_w():
    w = Wall("W", (UW, VN), (UW, VS))                          # s = VN - v
    S = lambda v: VN - v
    triple(w, S(-608.70), *GR)
    front_door(w, S(V_DOOR), FF)
    for v in (-607.45, -609.90, V_DOOR):
        window(w, S(v), SINGLE, *UP)
    zg = w.ground(w=1.0) - 0.30
    s0, s1 = -OFF, w.L + OFF
    skin(w.mb, s0, s1, zg, Z_FOUND, w.holes, CONC, OFF, GW)
    skin(w.mb, s0, s1, Z_FOUND, Z_SOFFIT + 0.01, w.holes, CREAM, OFF, GW)
    w.mb.box(s0, s1, OFF, OFF + 0.03, Z_FOUND - 0.02, Z_FOUND + 0.10, WHITE, "FTD")              # water table
    laps(w, s0 + 0.14, s1 - 0.14, Z_FOUND + 0.10, Z_SOFFIT - 0.22)
    corner_boards(w, s0, s1, Z_FOUND, Z_SOFFIT - 0.22)
    frieze(w, s0, s1, Z_SOFFIT)
    print("W grade at door", round(gzu(UW - 1.0, V_DOOR), 2), "FF", FF, "skin base", round(zg, 2))
    emit(w, "W")


# ================================================================== MAIN N (drive / parking court, outward +v)
def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))                          # s = UE - u
    S = lambda u: UE - u
    for uc in (403.50, 399.40):
        window(w, S(uc), 2.20, 25.85, 27.30, units=4, brick=True)
    for uc in (403.60, 399.60):
        window(w, S(uc), SINGLE, *UP)
    zg = w.ground(w=1.0) - 0.30
    s0, s1 = -OFF, w.L + OFF
    skin(w.mb, s0, s1, zg, Z_BELT, w.holes, BRICK, OFF, GW)
    skin(w.mb, s0, s1, Z_BELT, Z_SOFFIT + 0.01, w.holes, CREAM, OFF, GW)
    w.mb.box(s0, s1, OFF - 0.01, OFF + 0.04, Z_BELT - 0.08, Z_BELT + 0.08, WHITE, "FTD")         # belt board
    laps(w, s0 + 0.14, s1 - 0.14, Z_BELT + 0.08, Z_SOFFIT - 0.22)
    corner_boards(w, s0, s1, Z_BELT + 0.08, Z_SOFFIT - 0.22)
    frieze(w, s0, s1, Z_SOFFIT)
    emit(w, "N")


# ================================================================== MAIN S (under the tree belt; ASSUMED layout)
def facade_s():
    w = Wall("S", (UW, VS), (UE, VS))                          # s = u - UW
    S = lambda u: u - UW
    window(w, S(399.30), 1.55, *GR, units=2)
    window(w, S(403.50), SINGLE, *GR)
    window(w, S(399.30), SINGLE, *UP)
    window(w, S(401.55), 0.60, UP[0] + 0.45, UP[1])               # small bathroom window
    window(w, S(403.50), SINGLE, *UP)
    zg = w.ground(w=1.0) - 0.30
    s0, s1 = -OFF, w.L + OFF
    skin(w.mb, s0, s1, zg, Z_FOUND, w.holes, CONC, OFF, GW)
    skin(w.mb, s0, s1, Z_FOUND, Z_SOFFIT + 0.01, w.holes, CREAM, OFF, GW)
    w.mb.box(s0, s1, OFF, OFF + 0.03, Z_FOUND - 0.02, Z_FOUND + 0.10, WHITE, "FTD")
    laps(w, s0 + 0.14, s1 - 0.14, Z_FOUND + 0.10, Z_SOFFIT - 0.22)
    corner_boards(w, s0, s1, Z_FOUND, Z_SOFFIT - 0.22)
    frieze(w, s0, s1, Z_SOFFIT)
    emit(w, "S")


# ================================================================== MAIN E upper (over the wing roof, outward +u)
_wr = bpy.data.objects["M_Wing_Roof"]
_wr.data.calc_loop_triangles()
_WR_BVH = BVHTree.FromPolygons([_wr.matrix_world @ v.co for v in _wr.data.vertices],
                               [tuple(t.vertices) for t in _wr.data.loop_triangles])


def wing_roof_z(u, v):
    x, y = G(u, v)
    h = _WR_BVH.ray_cast(Vector((x, y, 40.0)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else WROOF["z_eave"]


def roof_line(v):
    """the wing roof's top against the main E wall: lowest of the massing face (UE) and the skin plane (UE + OFF)"""
    return min(wing_roof_z(UE + 0.001, v), wing_roof_z(UE + OFF, v))


S_inv_e = lambda s: s + VS
# breaks of the roof line along the skin: the S hip, the level ridge (where each hip meets it at UE and UE + OFF), N hip
E_BREAKS = [v - VS for v in (VS - OFF, -610.50, WROOF["v_r0"], WROOF["v_r1"], -608.40, VN + OFF)]


def facade_e():
    w = Wall("E", (UE, VS), (UE, VN))                          # s = v - VS
    S = lambda v: v - VS
    for v in (-612.75, -609.45, -606.95):
        window(w, S(v), 0.80, *UPE)
    z0 = WROOF["z_ridge"] + 0.02
    s0, s1 = -OFF, w.L + OFF
    skin(w.mb, s0, s1, z0, Z_SOFFIT + 0.01, w.holes, CREAM, OFF, GW)
    # below z0 the skin follows the wing roof down its two hip slopes (review defect 1): one cream quad per roof
    # segment from the roof line - 0.03 (buried in the roof, so no bottom cap) up to z0
    rl = lambda s: roof_line(S_inv_e(s)) - 0.03
    for sa, sb in zip(E_BREAKS, E_BREAKS[1:]):
        za, zb = rl(sa), rl(sb)
        if z0 - min(za, zb) > 1e-3:
            w.mb.face([(sa, OFF, za), (sb, OFF, zb), (sb, OFF, z0), (sa, OFF, z0)], (0, 1, 0), CREAM)
    laps(w, s0 + 0.14, s1 - 0.14, WROOF["z_eave"], Z_SOFFIT - 0.22, floor=rl)
    corner_boards(w, s0, s1, z0, Z_SOFFIT - 0.22, zl=(rl(s0), rl(s1)))
    frieze(w, s0, s1, Z_SOFFIT)
    emit(w, "E")


# ================================================================== W DORMER face (outward -u)
def facade_dormer():
    D = DORMER
    w = Wall("Dormer", (D["u0"], D["v1"]), (D["u0"], D["v0"]))
    z0 = 31.06                                                   # the W roof plane at the skin (31.03)
    zt = D["z_face"]
    a, b = 0.40, w.L - 0.40
    za, zh = 31.40, 32.12
    w.holes.append((a, b, za, zh))
    w.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    mid = (a + b) / 2
    for x0, x1 in ((a, mid - 0.04), (mid + 0.04, b)):             # two casement lites
        w.db.box(x0, x1, GW, GW + 0.05, zh - 0.06, zh, WHITE, "FD")
        w.db.box(x0, x1, GW, GW + 0.05, za, za + 0.06, WHITE, "FT")
        w.db.box(x0, x0 + 0.06, GW, GW + 0.05, za, zh, WHITE, "FR")
        w.db.box(x1 - 0.06, x1, GW, GW + 0.05, za, zh, WHITE, "FL")
    w.mb.box(mid - 0.04, mid + 0.04, GW, OFF, za, zh, WHITE, "FLR")
    casing(w, a, b, za, zh)
    s0, s1 = -0.02, w.L + 0.02
    skin(w.mb, s0, s1, z0, zt, w.holes, CREAM, OFF, GW)
    caps(w, s0, s1, z0, zt, CREAM)
    w.mb.box(s0 - 0.03, s1 + 0.03, -0.05, OFF + 0.06, zt - 0.16, zt + 0.02, WHITE, "FTDLR")     # fascia
    laps(w, s0 + 0.10, s1 - 0.10, z0, zt - 0.16)
    emit(w, "W")


# ================================================================== E WING (one storey, walls to 27.67)
WU0, WU1, WV0, WV1 = WING["u0"], WING["u1"], WING["v0"], WING["v1"]
Z_WTOP = WROOF["z_soffit"] + 0.01


def facade_wing():
    # N face (brick like the main N ground floor; single window, Street View 2007 / 3D)
    w = Wall("Wing_N", (WU1, WV1), (WU0, WV1))
    S = lambda u: WU1 - u
    window(w, S(407.40), 1.30, *WGR, units=3, brick=True)
    zg = w.ground(w=1.0) - 0.30
    skin(w.mb, -OFF, w.L + OFF, zg, Z_WTOP, w.holes, BRICK, OFF, GW)
    emit(w, "N")
    # the 0.45 m stub of the wing's W wall N of the main N wall
    w = Wall("Wing_Wstub", (WU0, WV1), (WU0, VN))
    zg = w.ground(w=1.0) - 0.30
    skin(w.mb, -OFF, w.L, zg, Z_WTOP, [], BRICK, OFF, GW)
    emit(w, "N")
    # S face (ASSUMED: one twin window)
    w = Wall("Wing_S", (WU0, WV0), (WU1, WV0))
    S = lambda u: u - WU0
    window(w, S(407.40), 1.55, *WGR, units=2)
    zg = w.ground(w=1.0) - 0.30
    s0, s1 = -OFF, w.L + OFF
    skin(w.mb, s0, s1, zg, Z_FOUND, w.holes, CONC, OFF, GW)
    skin(w.mb, s0, s1, Z_FOUND, Z_WTOP, w.holes, CREAM, OFF, GW)
    w.mb.box(s0, s1, OFF, OFF + 0.03, Z_FOUND - 0.02, Z_FOUND + 0.10, WHITE, "FTD")
    laps(w, s0 + 0.14, s1 - 0.14, Z_FOUND + 0.10, Z_WTOP - 0.05)
    corner_boards(w, s0, s1, Z_FOUND, Z_WTOP)
    emit(w, "S")
    # E face S of the garage (ASSUMED: two windows to the side yard)
    w = Wall("Wing_E", (WU1, WV0), (WU1, GAR["v0"]))
    S = lambda v: v - WV0
    for v in (-613.75, -612.05):
        window(w, S(v), SINGLE, *WGR)
    zg = w.ground(w=1.0) - 0.30
    s0, s1 = -OFF, w.L + OFF
    skin(w.mb, s0, s1, zg, Z_FOUND, w.holes, CONC, OFF, GW)
    skin(w.mb, s0, s1, Z_FOUND, Z_WTOP, w.holes, CREAM, OFF, GW)
    w.mb.box(s0, s1, OFF, OFF + 0.03, Z_FOUND - 0.02, Z_FOUND + 0.10, WHITE, "FTD")
    laps(w, s0 + 0.14, s1 - 0.24, Z_FOUND + 0.10, Z_WTOP - 0.05)
    corner_boards(w, s0, s1 - 0.10, Z_FOUND, Z_WTOP)
    emit(w, "E")


# ================================================================== GARAGE (white, flat roof 26.36, doors N)
GU0, GU1, GV0, GV1, GZ1 = GAR["u0"], GAR["u1"], GAR["v0"], GAR["v1"], GAR["z1"]
GDOORS = ((410.22, 412.82), (413.42, 416.02))       # two 2.6 m doors (count ASSUMED; the face is 7.85 m)


def facade_garage():
    w = Wall("Garage_N", (GU1, GV1), (GU0, GV1))
    S = lambda u: GU1 - u
    slab = round(min(gzu(0.5 * (a + b), GV1 + 0.8) for a, b in GDOORS) + 0.03, 2)
    for a, b in GDOORS:
        s0d, s1d = S(b), S(a)
        zt = slab + 2.15
        w.holes.append((s0d, s1d, slab, zt, "stepped"))
        w.mb.rect_w(s0d, s1d, slab, zt, GW, 1, WHITE)
        for k in range(1, 4):                                                        # sectional door joints
            z = slab + 2.15 * k / 4
            w.db.box(s0d + 0.03, s1d - 0.03, GW, GW + 0.02, z - 0.025, z + 0.025, WHITE, "FTD")
        for k in range(1, 4):                                                        # panel stiles
            x = s0d + (s1d - s0d) * k / 4
            w.db.box(x - 0.02, x + 0.02, GW, GW + 0.015, slab + 0.05, zt - 0.05, WHITE, "FLR")
        w.db.box(s0d - 0.08, s1d + 0.08, OFF - 0.005, OFF + 0.025, zt, zt + 0.12, WHITE, "FTDLR")    # head trim
        zj = slab + 2.15 * 3 / 4                                                     # top-section joint
        for k in range(4):                                                           # top-section lites
            x0 = s0d + (s1d - s0d) * k / 4 + 0.08
            x1 = s0d + (s1d - s0d) * (k + 1) / 4 - 0.08
            w.db.box(x0, x1, GW + 0.03, GW + 0.032, zj + 0.06, zt - 0.10, GLASS, "F")
    zg = w.ground(w=1.0) - 0.30
    s0, s1 = -OFF, w.L + OFF
    skin(w.mb, s0, s1, zg, GZ1 - 0.06, w.holes, WHITE, OFF, GW)
    print("GARAGE slab", slab, "door head", round(slab + 2.15, 2), "skin base", round(zg, 2))
    emit(w, "N")
    # W stub between the wing's N wall and the garage's N face
    w = Wall("Garage_Wstub", (GU0, GV1), (GU0, WV1))
    zg = w.ground(w=1.0) - 0.30
    skin(w.mb, -OFF, w.L, zg, GZ1 - 0.06, [], WHITE, OFF, GW)
    emit(w, "N")
    # E and S: blank (ASSUMED), plain skins so the coping and the corners read the same all round
    for name, a, b, side in (("Garage_E", (GU1, GV0), (GU1, GV1), "E"), ("Garage_S", (GU0, GV0), (GU1, GV0), "S")):
        w = Wall(name, a, b)
        zg = w.ground(w=1.0) - 0.30
        s0, s1 = (-OFF, w.L + OFF) if side == "E" else (0.0, w.L + OFF)
        skin(w.mb, s0, s1, zg, GZ1 - 0.06, [], WHITE, OFF, GW)
        emit(w, side)


facade_w()
facade_n()
facade_s()
facade_e()
facade_dormer()
facade_wing()
facade_garage()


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


def prism_v(mb, u, v, r, z0, z1, m, n=8):
    """n-sided vertical column centred on grid (u, v)"""
    P = [(u + r * math.cos(2 * math.pi * (k + 0.5) / n), v + r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        mid = ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - v, 0)
        mb.face_xyz([W3((a[0], a[1], z0)), W3((b[0], b[1], z0)), W3((b[0], b[1], z1)), W3((a[0], a[1], z1))],
                    W3(mid) - W3((0, 0, 0)), m)


def stair(mb, u_edge, sgn, vc, width, z_top, z_ground, m, tread=0.28, n=None):
    """concrete steps from a landing edge u_edge (stepping out along sgn*u) down to grade; n risers of equal rise"""
    n = n or max(1, round((z_top - z_ground) / 0.18))
    rise = (z_top - z_ground) / n
    zb = z_ground - 0.25
    for j in range(1, n):
        d0, d1 = (j - 1) * tread, j * tread
        ua, ub = sorted((u_edge + sgn * d0, u_edge + sgn * d1))
        gbox(mb, ua, ub, vc - width / 2, vc + width / 2, zb, z_top - j * rise, m, "SNEWT")
    return n, rise


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roof (collides), roof detail

# ================================================================== ENTRY (W front door: arched hood on two columns)
H = HOOD
VC = 0.5 * (H["v0"] + H["v1"])                  # -612.90, the door
U_LAND = H["u0"] - 0.10                          # landing edge 396.00
g_land = min(gzu(u, v) for u in (U_LAND - 0.3, U_LAND + 0.5) for v in (H["v0"], VC, H["v1"]))
gbox(ent, U_LAND, UW, H["v0"] + 0.05, H["v1"] - 0.05, g_land - 0.30, FF - 0.03, CONC)
g_st = gzu(U_LAND - 0.7, VC)
n, rise = stair(ent, U_LAND, -1, VC, 1.40, FF - 0.03, g_st, CONC)
print("ENTRY landing grade", round(g_land, 2), "step foot grade", round(g_st, 2), "risers", n, "rise", round(rise, 3))
# columns: slim round (octagonal) shafts with square base and cap blocks, under the hood's outer corners
U_SKIN = UW - OFF                                # the W wall's skin plane (outward is -u)
Z_HOOD0 = H["z0"]
z_spring, z_crown = Z_HOOD0 - 0.45, Z_HOOD0 - 0.05
CV = (H["v0"] + 0.18, H["v1"] - 0.18)
CU = H["u0"] + 0.16
for v in CV:
    gbox(ent_d, CU - 0.12, CU + 0.12, v - 0.12, v + 0.12, FF - 0.03, FF + 0.17, WHITE, "SNEWT")        # base
    prism_v(ent, CU, v, 0.085, FF + 0.17, z_spring - 0.14, WHITE)
    gbox(ent_d, CU - 0.13, CU + 0.13, v - 0.13, v + 0.13, z_spring - 0.14, z_spring, WHITE, "SNEWD")  # cap
    gbox(ent_d, U_SKIN - 0.05, U_SKIN, v - 0.10, v + 0.10, FF, z_spring, WHITE, "SNW")              # pilaster
# segmental arch under the flat-topped hood (Street View 2007): front spandrel plate + barrel soffit back to the wall
va, vb = CV[0] + 0.12, CV[1] - 0.12
half, rise_a = 0.5 * (vb - va), z_crown - z_spring
Rr = (half * half + rise_a * rise_a) / (2 * rise_a)
NSEG = 10
arch = []
for k in range(NSEG + 1):
    v = va + (vb - va) * k / NSEG
    x = v - 0.5 * (va + vb)
    arch.append((v, z_spring + math.sqrt(max(0.0, Rr * Rr - x * x)) - (Rr - rise_a)))
uf0, uf1 = H["u0"], H["u0"] + 0.10                # spandrel plate
NRM = lambda d: tuple(W3(d) - W3((0, 0, 0)))
for (v0, z0), (v1, z1) in zip(arch, arch[1:]):
    for uu, nrm in ((uf0, (-1, 0, 0)), (uf1, (1, 0, 0))):
        fxyz(ent, [W3((uu, v0, z0)), W3((uu, v1, z1)), W3((uu, v1, Z_HOOD0)), W3((uu, v0, Z_HOOD0))], NRM(nrm), WHITE)
    fxyz(ent, [W3((uf0, v0, z0)), W3((U_SKIN, v0, z0)), W3((U_SKIN, v1, z1)), W3((uf0, v1, z1))],
         NRM((0, 0, -1)), WHITE)                                                     # barrel soffit to the wall
# solid ends over the columns, from the springing up to the hood
gbox(ent, H["u0"], U_SKIN, H["v0"], va, z_spring, Z_HOOD0, WHITE, "SNWD")
gbox(ent, H["u0"], U_SKIN, vb, H["v1"], z_spring, Z_HOOD0, WHITE, "SNWD")
# gabled hood top (review defect 2): crown moulding along the eaves (S, N and across the W gable), and rake boards up
# the two sloped edges of the W gable to the peak
def hexa(mb, P, m):
    """closed 6-face solid from 8 world corners: P[0:4] one end loop, P[4:8] the other in the same order"""
    c = sum((Vector(p) for p in P), Vector((0, 0, 0))) / 8
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        Q = [Vector(P[i]) for i in f]
        fc = sum(Q, Vector((0, 0, 0))) / 4
        mb.face_xyz(Q, fc - c, m)


ZE, ZP = H["z_eave"], H["z1"]
# (three strips round the hood, no faces buried inside it)
gbox(ent_d, H["u0"] - 0.05, H["u0"], H["v0"] - 0.05, H["v1"] + 0.05, ZE - 0.10, ZE + 0.01, WHITE, "SNWTD")
gbox(ent_d, H["u0"], U_SKIN, H["v0"] - 0.05, H["v0"], ZE - 0.10, ZE + 0.01, WHITE, "STD")
gbox(ent_d, H["u0"], U_SKIN, H["v1"], H["v1"] + 0.05, ZE - 0.10, ZE + 0.01, WHITE, "NTD")
slope = (ZP - ZE) / (VC - H["v0"])
for ve in (H["v0"] - 0.05, H["v1"] + 0.05):
    zt_e = ZE + 0.02 - slope * 0.05                                  # rake top 0.02 m over the roof plane
    zt_p = ZP + 0.02
    P = []
    for uu in (H["u0"] - 0.05, H["u0"] + 0.06):
        P += [W3((uu, ve, zt_e - 0.10)), W3((uu, VC, zt_p - 0.10)), W3((uu, VC, zt_p)), W3((uu, ve, zt_e))]
    hexa(ent_d, P, WHITE)

# ================================================================== ROOFS
# main eave: white fascia boards over the massing's cream fascia band, and gutters all round
R = ROOF
o = 0.02
gbox(rd, R["u0"] - o, R["u1"] + o, R["v0"] - o, R["v1"] + o, R["z_soffit"] - 0.02, R["z_eave"] + 0.02, WHITE, "SNEW")
for (ua, ub, va_, vb_) in ((R["u1"] + 0.03, R["u1"] + 0.15, R["v0"], R["v1"]),
                           (R["u0"] - 0.15, R["u0"] - 0.03, R["v0"], R["v1"]),
                           (R["u0"] - 0.15, R["u1"] + 0.15, R["v1"] + 0.03, R["v1"] + 0.15),
                           (R["u0"] - 0.15, R["u1"] + 0.15, R["v0"] - 0.15, R["v0"] - 0.03)):
    gbox(rd, ua, ub, va_, vb_, R["z_eave"] - 0.12, R["z_eave"] - 0.01, WHITE, "SNEWTD")
# wing eave (S, E, N; the W side is against the main wall)
WR = WROOF
gbox(rd, WR["u0"], WR["u1"] + o, WR["v0"] - o, WR["v1"] + o, WR["z_soffit"] - 0.02, WR["z_eave"] + 0.02, WHITE, "SNE")
for (ua, ub, va_, vb_) in ((WR["u1"] + 0.03, WR["u1"] + 0.15, WR["v0"] - 0.15, WR["v1"] + 0.15),
                           (WR["u0"] + 0.05, WR["u1"] + 0.03, WR["v1"] + 0.03, WR["v1"] + 0.15),
                           (WR["u0"] + 0.05, WR["u1"] + 0.03, WR["v0"] - 0.15, WR["v0"] - 0.03)):
    gbox(rd, ua, ub, va_, vb_, WR["z_eave"] - 0.12, WR["z_eave"] - 0.01, WHITE, "SNEWTD")
# step flashing where the wing roof meets the main E wall: up the S hip, along the 28.64 ridge, down the N hip
# (review defect 1). A 0.04 m strip proud of the E skin, from inside the roof to 0.06 m over it.
_fu0, _fu1 = UE + OFF, UE + 0.14              # outer face 0.015 m proud of the corner boards (no coplanar overlap)
_fv = [S_inv_e(sv) for sv in E_BREAKS]
_ftop = [max(wing_roof_z(_fu0, v), wing_roof_z(_fu1, v)) + 0.06 for v in _fv]
_fbot = [roof_line(v) - 0.03 for v in _fv]
for k in range(len(_fv) - 1):
    va_, vb_ = _fv[k], _fv[k + 1]
    fxyz(rd, [W3((_fu1, va_, _fbot[k])), W3((_fu1, vb_, _fbot[k + 1])), W3((_fu1, vb_, _ftop[k + 1])),
              W3((_fu1, va_, _ftop[k]))], NRM((1, 0, 0)), WHITE)                             # outer face
    fxyz(rd, [W3((_fu0, va_, _ftop[k])), W3((_fu1, va_, _ftop[k])), W3((_fu1, vb_, _ftop[k + 1])),
              W3((_fu0, vb_, _ftop[k + 1]))], NRM((0, 0, 1)), WHITE)                         # top
for k, sg in ((0, -1), (len(_fv) - 1, 1)):                                                   # S and N ends
    fxyz(rd, [W3((_fu0, _fv[k], _fbot[k])), W3((_fu1, _fv[k], _fbot[k])), W3((_fu1, _fv[k], _ftop[k])),
              W3((_fu0, _fv[k], _ftop[k]))], NRM((0, sg, 0)), WHITE)

# downspouts on the wall corners, with a leg out to the gutter under the soffit: main NW and SW (W front), wing SE,
# garage NE
def downspout(u, v, z_top):
    zb = gzu(u, v) - 0.05
    gbox(rd, u - 0.05, u + 0.05, v - 0.05, v + 0.05, zb, z_top, WHITE, "SNEWT")


for v in (VN - 0.25, VS + 0.25):
    u = UW - OFF - 0.07
    downspout(u, v, R["z_soffit"] - 0.17)
    gbox(rd, R["u0"] - 0.13, u + 0.05, v - 0.04, v + 0.04, R["z_soffit"] - 0.25, R["z_soffit"] - 0.17, WHITE)
u, v = WU1 + OFF + 0.07, WV0 + 0.25
downspout(u, v, WR["z_soffit"] - 0.12)
gbox(rd, u - 0.05, WR["u1"] + 0.13, v - 0.04, v + 0.04, WR["z_soffit"] - 0.20, WR["z_soffit"] - 0.12, WHITE)
downspout(GU1 + OFF + 0.07, GV1 - 0.30, GZ1 + 0.02)

# garage: dark coping round the flat roof (the 2007 pano shows a dark band at the roof edge) (N, E, S; W runs under the wing eave)
c0, c1 = GZ1 - 0.08, GZ1 + 0.05
gbox(rf, GU0, GU1 + OFF + 0.05, GV1 - 0.10, GV1 + OFF + 0.05, c0, c1, MEMB)
gbox(rf, GU0, GU1 + OFF + 0.05, GV0 - OFF - 0.05, GV0 + 0.10, c0, c1, MEMB)
gbox(rf, GU1 - 0.10, GU1 + OFF + 0.05, GV0 + 0.10, GV1 - 0.10, c0, c1, MEMB)

# chimney: concrete cap with a drip and a corbelled brick course under it
C = CHIM
gbox(rf, C["u0"] - 0.04, C["u1"] + 0.04, C["v0"] - 0.04, C["v1"] + 0.04, C["z1"] - 0.32, C["z1"] - 0.22, BRICK,
     "SNEWTD")
gbox(rf, C["u0"] - 0.06, C["u1"] + 0.06, C["v0"] - 0.06, C["v1"] + 0.06, C["z1"] - 0.06, C["z1"] + 0.04, CONC)
gbox(rd, (C["u0"] + C["u1"]) / 2 - 0.11, (C["u0"] + C["u1"]) / 2 + 0.11, C["v0"] + 0.20, C["v0"] + 0.42,
     C["z1"] + 0.04, C["z1"] + 0.10, CONC, "SNEWT")                                                  # flue tile

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roof_caps", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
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
