# Roselawn Houses, 28 Roselawn Terrace (OSM way/27591593): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/roselawn_houses_28.blend \
#       --python blender/reference/roselawn_houses_28/src/facades.py
# 1. re-execs massing.py (rebuilds ROSELAWN_HOUSES_28_MASSING; no verify / save), 2. rebuilds every other child
# collection of ROSELAWN_HOUSES_28 (facades, porches, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every wall gets a skin OFF proud of its massing face with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# The row is the same design as 10 Roselawn (mm_house_27591588), whose street front also faces +u; this follows its
# post-review facades.py and the later fixes of 11 Roselawn's (roselawn_houses_11): same materials, sashes, casings,
# glazed doors, brick piers, concrete steps with pipe handrails, fascia / gutters, front gable, caps and flue pots.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View pano "12 Roselawn Terrace" (40.4419085, -79.93811; 2019 imagery, labelled Jul 2007) = local
#   (626.97, -343.26) = grid (386.68, -601.17), the only street pano at this row (the street dead-ends S of it):
#     heading 245 (fov 90) / 242 (35) / 236 (25): the N porch square on. Ground floor under the porch, S to N: twin,
#       a white panel, a glazed door, the centre post, a glazed door, a white panel, twin; the wall round them cream.
#       Three full posts (both ends and the centre), short newels where the X-lattice rails stop either side of a
#       wide flight of 4 risers split by a pair of pipe rails at the centre post; a diagonal lattice skirt between
#       brick piers under the deck. Posts, rails and lattice read light (cream), window frames dark.
#       Upper floor, S to N: a narrow multi-light twin, then two twins close together in a light framed panel under a
#       low flat-topped rise of the roof edge, then a twin at the N end.
#     heading 245-290: the porch flight lands on a level walk (DEM 24.0-24.1), and a second flight of ~5 risers with
#       a pipe handrail on its N side runs down the bank to the street (DEM 23.0).
#     heading 197-222: the porch gap and the S porch are behind a big tree; only the N porch's S-end brick pier,
#       lattice and posts show.
#   Google 3D top-down: one small front gable on the E skirt over the S porch, one on the W skirt over the S pair,
#     a white deck with four dark vents.
#   Not seen: the S pair's upper floor (assumed as at 10 Roselawn: twins at the ends, two singles under the gable with
#   a plant shelf), the W back (assumed as 10 Roselawn's W back; the 3D mesh reads cream on both floors), the N end
#   windows and the S end (assumed).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +28.55 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "roselawn_houses_28", "ROSELAWN_HOUSES_28"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
UW, UE, VS, VN = MS["WALL"]                          # 366.45 / 375.80 / -618.70 / -594.12
EAVE, DECK = MS["EAVE"], MS["DECK"]
FASCIA_W, FASCIA_E, FASCIA_D = MS["FASCIA_W"], MS["FASCIA_E"], MS["FASCIA_D"]
Z_DECK_EDGE = MS["Z_DECK_EDGE"]
Z_BELT = MS["Z_BELT"]
SA, _, SC = MS["SOFFIT_PLANE"]                       # soffit z = SA * u + SC (30.50 at the W eave, 30.30 at the E)
PORCH_U1, PORCH_PLANE, PORCH_T = MS["PORCH_U1"], MS["PORCH_PLANE"], MS["PORCH_T"]
PORCHES = [(v0, v1) for _, v0, v1 in MS["PORCHES"]]  # S porch, N porch
STACKS = MS["STACKS"]
BREAST_N = MS["BREAST_N"]


def soffit(u):
    return SA * u + SC


def fascia(u):
    """fascia top along u (the N / S fascias slope from 30.70 at the W corners to 30.50 at the E)"""
    U0, U1 = EAVE[0], EAVE[1]
    return FASCIA_W + (FASCIA_E - FASCIA_W) * (u - U0) / (U1 - U0)


OFF, GW = 0.10, 0.015              # skin plane / glass plane (w, metres outward of the massing wall)
# First floor / porch deck. Street View heading 245: from the deck to the porch-roof underside at the wall (28.28) is
# 1.69 door heights = 3.46 m, and the porch flight has 4 risers above the walk (DEM 24.05 at the N porch): 24.85
# (the massing inferred ~25.0 from 11 Roselawn's porch-roof-to-floor height). +/- 0.1.
FF = 24.85
UP = (28.65, 30.00)                # upper-floor windows (sill, head): porch roof meets the wall at 28.48, the front
#                                    soffit is 30.32, so the casing caps (head + 0.16) stop at 30.16
GR = (FF + 0.85, FF + 2.20)        # ground-floor windows under the porch roof (its underside is 28.28 at the wall)
KIT = (FF + 1.25, FF + 2.20)       # kitchen windows at the back (higher sills, over the worktops)
DOOR_H = 2.05
TWIN, SINGLE, DOOR_W = 1.40, 0.85, 0.90

BRICK, STUCCO, SHINGLE, SOFFIT = "MAT_BrickRed", "MAT_Stucco", "MAT_RoofShingle", "MAT_Soffit"
GREEN, GLASS, CONC = "MAT_WindowFrameGreen", "MAT_Glass", "MAT_Concrete"
PAINT = STUCCO                     # porch posts, rails, newels and lattice: cream-painted in the 2019 pano

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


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


mat(GREEN, (0.10, 0.22, 0.17), 0.5)                       # dark trim, sashes, doors, pipe rails (Baker Hall value)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)     # shared dark glazing
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # steps, porch decks, walks, stoops, chimney caps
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
        # top of the skin: the highest soffit along the wall (a N / S wall's soffit slopes 0.17 m along u; the skin
        # runs up into the closed roof volume there)
        s.ztop = max(soffit(a[0]), soffit(b[0])) + 0.01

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
    """one double-hung unit in the opening a..b: sash frames, the meeting rail, a 6-over-1 upper sash"""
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


def casing(W, a, b, za, zh, sill=True, m=GREEN):
    """flat Arts & Crafts board casing round the opening on the wall face, a cap over the head, a projecting sill"""
    cw, d0, d1 = 0.09, OFF - 0.005, OFF + 0.025
    W.db.box(a - cw, b + cw, d0, d1, zh, zh + 0.12, m, "FTLR")
    W.db.box(a - cw - 0.03, b + cw + 0.03, d0, d1 + 0.03, zh + 0.12, zh + 0.16, m, "FTDLR")     # head cap
    W.db.box(a - cw, a, d0, d1, za, zh, m, "FLR")
    W.db.box(b, b + cw, d0, d1, za, zh, m, "FLR")
    if sill:
        # top 1 cm above the reveal bottom (11 Roselawn review defect 5: no coplanar flicker)
        W.mb.box(a - cw - 0.04, b + cw + 0.04, GW, OFF + 0.06, za - 0.05, za + 0.01, GREEN, "FTDLR")


def window(W, sc, width, za, zh, n=1):
    """an opening of n double-hung units (1 single, 2 twin) split by 0.14 m mullions"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    m = 0.07
    edges = [a + (b - a) * k / n for k in range(n + 1)]
    for k in range(1, n):
        W.mb.box(edges[k] - m, edges[k] + m, GW, OFF + 0.025, za, zh, GREEN, "FLR")         # mullion
    for k in range(n):
        sash(W, edges[k] + (m if k else 0), edges[k + 1] - (m if k < n - 1 else 0), za, zh)
    casing(W, a, b, za, zh)


def door(W, sc, zs, width=DOOR_W, lamp_side=0, leaf=GREEN):
    """glazed door at floor zs: leaf, a 9-lite glass upper panel, casing, concrete threshold, optional lantern.
    `leaf` = material of the stiles, rails, muntins, lower panel and casing (the E front doors are cream in the 2019
    pano, review defect 1; the W back keeps the dark green)"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + DOOR_H
    W.holes.append((a, b, zs, zt, "stepped"))
    zg0, zg1 = zs + 1.00, zt - 0.20
    W.mb.rect_w(a, b, zs, zg0, GW, 1, leaf)
    W.mb.rect_w(a, b, zg1, zt, GW, 1, leaf)
    W.mb.rect_w(a, a + 0.14, zg0, zg1, GW, 1, leaf)
    W.mb.rect_w(b - 0.14, b, zg0, zg1, GW, 1, leaf)
    W.mb.rect_w(a + 0.14, b - 0.14, zg0, zg1, GW, 1, GLASS)
    for k in (1, 2):
        x = a + 0.14 + (b - a - 0.28) * k / 3
        W.db.box(x - 0.012, x + 0.012, GW, GW + 0.02, zg0, zg1, leaf, "FLR")
        z = zg0 + (zg1 - zg0) * k / 3
        W.db.box(a + 0.14, b - 0.14, GW, GW + 0.02, z - 0.012, z + 0.012, leaf, "FTD")
    W.db.box(a + 0.10, b - 0.10, GW, GW + 0.02, zs + 0.15, zs + 0.85, leaf, "FTDLR")      # raised lower panel
    W.db.box(b - 0.16, b - 0.10, GW, GW + 0.07, zs + 0.95, zs + 1.05, CONC, "FTDLR")       # knob
    casing(W, a, b, zs, zt, sill=False, m=leaf)
    # threshold: top 2 cm proud of the deck / stoop pad (no coplanar flicker)
    W.mb.box(a - 0.05, b + 0.05, 0.0, OFF + 0.04, zs - 0.03, zs + 0.02, CONC, "FTLR")
    if lamp_side:
        x = (b + 0.32) if lamp_side > 0 else (a - 0.32)
        W.db.box(x - 0.08, x + 0.08, OFF, OFF + 0.14, zs + 1.70, zs + 1.98, GREEN, "FTDLR")
        W.db.box(x - 0.06, x + 0.06, OFF + 0.02, OFF + 0.12, zs + 1.74, zs + 1.94, GLASS, "FLR")


def band(W, s0, s1, z, m=GREEN):
    """belt trim board between the ground and upper floors"""
    W.mb.box(s0, s1, OFF - 0.01, OFF + 0.04, z - 0.10, z + 0.06, m, "FTD")


def walls_up(W, s0, s1, zg, holes, stucco_bays=()):
    """brick below the first floor and on the ground floor, stucco upper floor; `stucco_bays` = (a, b) ranges where
    the ground floor is stucco from FF up to the belt, with a corner board on each brick / stucco seam that is not a
    wall end"""
    skin(W.mb, s0, s1, zg, FF, holes, BRICK, OFF, GW)
    u = s0
    for a, b in sorted(stucco_bays):
        skin(W.mb, u, a, FF, Z_BELT, holes, BRICK, OFF, GW)
        skin(W.mb, a, b, FF, Z_BELT, holes, STUCCO, OFF, GW)
        for x in (a, b):
            if s0 + 1e-3 < x < s1 - 1e-3:
                W.db.box(x - 0.045, x + 0.045, OFF - 0.005, OFF + 0.02, FF, Z_BELT - 0.10, GREEN, "FLR")
        u = b
    skin(W.mb, u, s1, FF, Z_BELT, holes, BRICK, OFF, GW)
    skin(W.mb, s0, s1, Z_BELT, W.ztop, holes, STUCCO, OFF, GW)
    band(W, s0, s1, Z_BELT)


def downspout(W, s, z0):
    W.db.box(s - 0.05, s + 0.05, OFF, OFF + 0.10, z0, W.ztop - 0.01, SOFFIT, "FLR")


# ================================================================== layout (grid v, S to N)
# Party walls (massing NOTES): the middle one fixed by the two flues and the porch gap (-606.35); the outer two at the
# porch centres. Each porch serves a pair of houses; the pair's doors sit either side of the porch centre.
PAIRS = []
for v0, v1 in PORCHES:
    vc = 0.5 * (v0 + v1)
    PAIRS.append(dict(vc=vc, v0=v0, v1=v1,
                      doors=(vc - 1.00, vc + 1.00),            # either side of the centre post (heading 245)
                      panels=(vc - 2.25, vc + 2.25),           # the white panels between the doors and the twins
                      twins=(vc - 3.90, vc + 3.90)))           # ground-floor twins at the outer ends
vS, vN = PAIRS[0]["vc"], PAIRS[1]["vc"]                         # -612.22 / -600.45
PARTY = (vS, -606.35, vN)
GAP = (PORCHES[0][1], PORCHES[1][0])                            # porch gap v -607.15 .. -605.55
# Upper groups (v centre, width, units) S to N. N pair from Street View 242 / 236; S pair hidden by the tree, assumed
# as 10 Roselawn's (the 3D top-down puts the small front gable over it).
# Roof features measured on the skirts (residuals of the lidar returns against the fitted skirt planes, NOTES.md):
#   front gable: +0.88 m at v -614..-612, centre -613.0, half-width ~1.75, ridge ~31.75 (fascia + 1.25);
#   front rise:  +0.2..+0.38 m over v -603..-599 from the fascia to the deck edge, centre -600.9 (the raised eave
#                segment over the N pair's framed windows, Street View 236);
#   back gable:  +1.28 m at v -610..-608, centre -609.0, half-width ~1.3, ridge ~31.85 (fascia + 1.15).
GABLE_V, GABLE_HW = -613.0, 1.75
RISE_V = -600.9
BACK_GABLE_V, BACK_GABLE_HW = -609.0, 1.30
UPPER = [
    (vS - 3.90, TWIN, 2),
    (GABLE_V - 0.65, SINGLE, 1), (GABLE_V + 0.65, SINGLE, 1),   # the close pair under the gable (as at 10 / 11)
    (vS + 3.90, TWIN, 2),
    (vN - 3.90, 1.25, 2),                                       # the narrow multi-light twin
    (vN - 0.90, TWIN, 2), (vN + 0.90, TWIN, 2),                 # the framed pair under the raised eave
    (vN + 3.90, TWIN, 2),
]


# ================================================================== E FRONT (Roselawn Terrace, outward +u)
def facade_e():
    w = Wall("E", (UE, VS), (UE, VN))                          # s = v - VS
    S = lambda v: v - VS
    for k, P in enumerate(PAIRS):
        for vd in P["doors"]:
            door(w, S(vd), FF, leaf=PAINT)                      # cream leaves and casings, no lanterns (2019 pano)
        for vt in P["twins"]:
            window(w, S(vt), TWIN, *GR, n=2)
        # white panels (boards) between each door and the twin, FF + 0.80 .. 2.15 (heading 242)
        for vp in P["panels"]:
            a, b = S(vp) - 0.28, S(vp) + 0.28
            w.db.box(a, b, OFF, OFF + 0.03, FF + 0.80, FF + 2.15, PAINT, "FTDLR")
    for vc_, wd, n in UPPER:
        window(w, S(vc_), wd, *UP, n=n)
    # plant shelf on brackets under the two singles beneath the S pair's gable (as at 10 Roselawn)
    a, b = S(GABLE_V - 0.65) - SINGLE / 2 - 0.25, S(GABLE_V + 0.65) + SINGLE / 2 + 0.25
    w.mb.box(a, b, OFF, OFF + 0.28, UP[0] - 0.20, UP[0] - 0.10, GREEN, "FTDLR")
    for x in (a + 0.15, (a + b) / 2, b - 0.15):
        w.db.box(x - 0.04, x + 0.04, OFF, OFF + 0.22, UP[0] - 0.45, UP[0] - 0.20, GREEN, "FDLR")
    # the light framed panel round the N pair's two centre twins (heading 236): side and centre boards, a head board
    # under the soffit and a sill board, 0.06 m proud of the stucco
    a, b = S(vN - 0.90) - TWIN / 2 - 0.22, S(vN + 0.90) + TWIN / 2 + 0.22
    d0, d1 = OFF - 0.005, OFF + 0.06
    for x0, x1 in ((a, a + 0.12), (b - 0.12, b)):
        w.mb.box(x0, x1, d0, d1, UP[0] - 0.22, w.ztop - 0.03, PAINT, "FTLR")
    w.mb.box(a, b, d0, d1, UP[1] + 0.18, w.ztop - 0.03, PAINT, "FDLR")
    w.mb.box(a, b, d0, d1 + 0.02, UP[0] - 0.22, UP[0] - 0.07, PAINT, "FTDLR")
    zg = w.ground(w=1.0) - 0.30
    # cream ground floor from the porch floor up over the middle of the row: round both entrances, the inner porch
    # ends and the gap (heading 245 / 272 show cream round the doors; as at 11 Roselawn); brick at the two outer porch
    # ends and below the porch floor
    walls_up(w, -OFF, w.L + OFF, zg, w.holes, stucco_bays=[(S(vS - 2.9), S(vN + 2.9))])
    downspout(w, S(GAP[0] + 0.12), w.ground(w=1.0) - 0.05)
    emit(w, "E")


# ================================================================== W BACK (outward -u): ASSUMED layout
def facade_w():
    w = Wall("W", (UW, VN), (UW, VS))                          # s = VN - v
    S = lambda v: VN - v
    stoops = []
    for pc in (PARTY[0], PARTY[2]):                            # pair centres at the back = the porch-centre party walls
        for sg in (-1, 1):
            vd = pc + sg * 1.10
            door(w, S(vd), FF, width=0.85, lamp_side=-sg)      # lamp toward the party wall, as at 10 Roselawn
            stoops.append(vd)
            window(w, S(pc + sg * 2.45), SINGLE, *KIT)             # kitchen window
            window(w, S(pc + sg * 4.35), TWIN, *GR, n=2)          # back room
            window(w, S(pc + sg * 1.55), SINGLE, *UP)
            window(w, S(pc + sg * 4.35), TWIN, *UP, n=2)
    zg = w.ground(w=1.0) - 0.30
    # the Google 3D mesh reads cream on both floors at the back: stucco from FF up along the whole wall
    walls_up(w, -OFF, w.L + OFF, zg, w.holes, stucco_bays=[(-OFF, w.L + OFF)])
    for v in (-608.95, PARTY[1]):                              # clear of the casings either side
        downspout(w, S(v), w.ground(w=1.0) - 0.05)
    emit(w, "W")
    return stoops


# ================================================================== N END (10 Roselawn side, 1.6 m gap, outward +v)
def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))                          # s = UE - u
    S = lambda u: UE - u
    # windows in the front half (the measured breast M_Breast_N takes u 367.35-369.85 of the back half): ASSUMED
    window(w, S(374.55), SINGLE, *UP)
    window(w, S(371.55), SINGLE, *UP)
    window(w, S(373.05), SINGLE, *GR)
    zg = w.ground(w=1.0) - 0.30
    walls_up(w, -OFF, w.L + OFF, zg, w.holes)
    # the breast itself is the massing (brick, 0.28 m proud); a corbel course at the belt and a top course under the
    # soffit, as at 10 / 11 Roselawn
    a, b = sorted((S(BREAST_N[0]), S(BREAST_N[1])))
    dw = BREAST_N[3] - VN
    w.mb.box(a - 0.05, b + 0.05, dw - 0.02, dw + 0.06, Z_BELT - 0.10, Z_BELT + 0.02, BRICK, "FTDLR")
    zs = soffit(BREAST_N[0])
    w.mb.box(a - 0.03, b + 0.03, dw - 0.02, dw + 0.04, zs - 0.30, zs - 0.18, BRICK, "FTDLR")
    emit(w, "N")


# ================================================================== S END (faces the bank and big trees)
def facade_s():
    w = Wall("S", (UW, VS), (UE, VS))                          # s = u - UW
    S = lambda u: u - UW
    # grade 25.7-26.5 is above FF here (the ground floor is partly sunk): no ground windows; one small upper window
    # at the centre (ASSUMED, as at 10 / 11 Roselawn)
    window(w, S(0.5 * (UW + UE)), 0.70, UP[0] + 0.30, UP[1])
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


TREAD, RISER = 0.28, 0.18


def stair(mb, u_edge, sgn, v0, v1, z_top, n, rise, z_base, tread=TREAD):
    """n risers of equal rise from a landing edge u_edge, stepping out along sgn*u (n-1 treads; the last riser lands
    on grade)"""
    for j in range(1, n):
        d0, d1 = (j - 1) * tread, j * tread
        ua, ub = sorted((u_edge + sgn * d0, u_edge + sgn * d1))
        gbox(mb, ua, ub, v0, v1, z_base - 0.25, z_top - j * rise, CONC, "SNEWT")
    return (n - 1) * tread


def sloped_slab(mb, u0, u1, v0, v1, z0, z1, zb, m):
    """slab over a grid rectangle whose top falls linearly from z0 at u0 to z1 at u1, sides down to zb"""
    c = [(u0, v0, z0), (u1, v0, z1), (u1, v1, z1), (u0, v1, z0)]
    fxyz(mb, [W3(p) for p in c], (0, 0, 1), m)
    for i in range(4):
        p, q = c[i], c[(i + 1) % 4]
        out = W3(((p[0] + q[0]) / 2 - (u0 + u1) / 2, (p[1] + q[1]) / 2 - (v0 + v1) / 2, 0))
        fxyz(mb, [W3((p[0], p[1], zb)), W3((q[0], q[1], zb)), W3(q), W3(p)], tuple(out), m)


def fit_flight(u_e, sgn, vd, half, zt):
    """Grow n until the foot of n risers (n-1 treads) is no more than one riser + 0.02 below the last tread and every
    tread stands clear of the DEM under it (10 Roselawn review defect 2). Returns (n, foot grade) or (0, grade)."""
    g_f = gz_strip(u_e + sgn * 0.10, vd, half)
    for n in range(1, 14):
        g_f = gz_strip(u_e + sgn * ((n - 1) * TREAD + 0.10), vd, half)
        rise = (zt - g_f) / n
        ok = all(zt - j * rise >= gz_strip(u_e + sgn * (j - 0.5) * TREAD, vd, half) + 0.03 for j in range(1, n))
        if rise <= RISER + 0.02 and ok:
            return n, g_f
    return 0, g_f


def pipe_rail(mb, u0, z0, u1, z1, v, posts=True):
    """pipe handrail 0.90 m over the nosing line from (u0, z0) to (u1, z1) at v, with posts at both ends"""
    if posts:
        for u, z in ((u0, z0), (u1, z1)):
            gbox(mb, u - 0.02, u + 0.02, v - 0.02, v + 0.02, z, z + 0.90, GREEN, "SNEWT")
    if abs(u1 - u0) > 1e-3:
        bar3(mb, (u0, v, z0 + 0.90), (u1, v, z1 + 0.90), (0, 1, 0), 0.02, 0.02, GREEN, caps=True)


def lattice(mb, plane, c, s0, s1, z0, z1, m, pitch=0.30, h=0.018):
    """diagonal lattice of square strips in a vertical rectangle: plane "u" = the face u = c spanning v s0..s1, plane
    "v" = the face v = c spanning u s0..s1"""
    H = z1 - z0
    pt = (lambda s, z: (c, s, z)) if plane == "u" else (lambda s, z: (s, c, z))
    side = (1, 0, 0) if plane == "u" else (0, 1, 0)
    a = s0 - H
    while a < s1:
        for up in (True, False):
            # line z = z0 + (s - a) (up) or z = z1 - (s - a) (down), for s in [a, a + H], clipped to [s0, s1]
            sa, sb = max(a, s0), min(a + H, s1)
            if sb - sa > 0.02:
                za = z0 + (sa - a) if up else z1 - (sa - a)
                zb = z0 + (sb - a) if up else z1 - (sb - a)
                bar3(mb, pt(sa, za), pt(sb, zb), side, h, h, m)
        a += pitch


def porch_under(u):
    a, b, c = PORCH_PLANE
    return a * u + c - PORCH_T


pc_, pd_, rf, rd = MB(), MB(), MB(), MB()     # porch (collides), porch detail, roof (collides), roof detail

# ================================================================== PORCHES (E front)
POST_U = (PORCH_U1 - 0.38, PORCH_U1 - 0.12)            # 0.26 m square posts set in 0.12 from the roof edge
DECK_U1 = PORCH_U1 - 0.05
RAIL = (FF + 0.10, FF + 0.84)                          # bottom / top rail
STEP_HW = 1.85                                          # the porch flight spans vc +/- 1.85 (heading 245)
WALK_U1 = 381.55                                        # the level walk ends here; the bank falls to the street
U_CURB = 385.20                                         # street edge (DEM flattens at 23.0-23.1 from u 385)
for P in PAIRS:
    v0, v1, vc = P["v0"], P["v1"], P["vc"]
    g_lo = min(gzb(u, v) for u in (376.5, 378.0, 379.5) for v in (v0, vc, v1))
    pv = [v0 + 0.14, vc, v1 - 0.14]                     # full posts: both ends and the centre (heading 245)
    nv = [vc - STEP_HW - 0.10, vc + STEP_HW + 0.10]     # rail-height newels where the X rails stop
    # foundation under the deck: 0.45 m brick piers under the posts and newels, cream diagonal lattice in the recessed
    # panels between them over a dark void (heading 222 / 245)
    RC, z_f0, z_f1 = 0.10, g_lo - 0.30, FF - 0.10
    gbox(pc_, UE, DECK_U1 - RC, v0, v1, z_f0, z_f1, BRICK, "SNWD")
    gbox(pc_, UE, DECK_U1 - RC, v0, v1, z_f0, z_f1, SOFFIT, "E")
    piers = sorted(pv + nv)
    for v in piers:
        gbox(pc_, DECK_U1 - RC, DECK_U1, max(v0, v - 0.225), min(v1, v + 0.225), z_f0, z_f1, BRICK, "SNED")
    for va, vb in zip(piers, piers[1:]):
        # review defect 3: the lattice runs down to 0.10 under the lower end of its panel where the bank falls away
        # (N end of the N porch), so no dark recessed panel shows under it; the piers / panel already reach z_f0
        la, lb = max(v0, va + 0.225), min(v1, vb - 0.225)
        g_p = min(gzb(DECK_U1 - RC + 0.03, v) for v in (la, 0.5 * (la + lb), lb))
        lattice(pd_, "u", DECK_U1 - RC + 0.03, la, lb, max(z_f0 + 0.05, min(FF - 0.85, g_p - 0.10)), z_f1 - 0.02,
                PAINT)
    gbox(pc_, UE, DECK_U1 + 0.04, v0 - 0.04, v1 + 0.04, FF - 0.10, FF, CONC, "SNEWTD")
    z_beam = porch_under(POST_U[1]) - 0.15              # the porch roof falls outward (+u); 0.15 deep beam
    assert z_beam - FF >= 2.2 and z_beam > FF + DOOR_H, (z_beam, FF)   # a player (1.8 m) walks under it
    for v in pv:
        gbox(pc_, POST_U[0], POST_U[1], v - 0.13, v + 0.13, FF, z_beam, PAINT, "SNEWD")
        gbox(pd_, POST_U[0] - 0.04, POST_U[1] + 0.04, v - 0.17, v + 0.17, FF, FF + 0.18, PAINT, "SNEWT")   # base
    for v in nv:
        gbox(pc_, POST_U[0] + 0.03, POST_U[1] - 0.03, v - 0.10, v + 0.10, FF, RAIL[1] + 0.12, PAINT, "SNEWTD")
    # beam under the porch roof along the post line, and a fascia board + gutter on the roof edge
    gbox(pc_, POST_U[0], POST_U[1], v0 + 0.01, v1 - 0.01, z_beam, porch_under(POST_U[0]) + 0.02, PAINT, "SNEWD")
    gbox(pd_, PORCH_U1, PORCH_U1 + 0.03, v0 - 0.03, v1 + 0.03, porch_under(PORCH_U1) - 0.04,
         porch_under(PORCH_U1) + PORCH_T + 0.01, PAINT, "SNEWTD")
    gbox(pd_, PORCH_U1 + 0.03, PORCH_U1 + 0.15, v0 - 0.03, v1 + 0.03, porch_under(PORCH_U1) + PORCH_T - 0.12,
         porch_under(PORCH_U1) + PORCH_T - 0.02, SOFFIT, "SNEWTD")                                    # gutter
    # X-lattice rails: end posts to the newels along the front, and wall to post at both porch ends
    uc_r = 0.5 * (POST_U[0] + POST_U[1])
    runs = [("v", uc_r, pv[0] + 0.13, nv[0] - 0.10), ("v", uc_r, nv[1] + 0.10, pv[2] - 0.13),
            ("u", v0 + 0.14, UE + OFF + 0.02, POST_U[0]), ("u", v1 - 0.14, UE + OFF + 0.02, POST_U[0])]
    for kind, c, s0, s1 in runs:
        def pt(s, z):
            return (c, s, z) if kind == "v" else (s, c, z)
        side = (1, 0, 0) if kind == "v" else (0, 1, 0)
        if kind == "v":
            gbox(pc_, c - 0.05, c + 0.05, s0, s1, RAIL[1], RAIL[1] + 0.07, PAINT, "SNEWTD")
            gbox(pd_, c - 0.04, c + 0.04, s0, s1, RAIL[0] - 0.05, RAIL[0], PAINT, "EWTD")
        else:
            gbox(pc_, s0, s1, c - 0.05, c + 0.05, RAIL[1], RAIL[1] + 0.07, PAINT, "SNEWTD")
            gbox(pd_, s0, s1, c - 0.04, c + 0.04, RAIL[0] - 0.05, RAIL[0], PAINT, "SNTD")
        n = max(1, round((s1 - s0) / 0.70))
        for k in range(n):
            a, b = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
            bar3(pd_, pt(a, RAIL[0]), pt(b, RAIL[1]), side, 0.022, 0.022, PAINT)
            bar3(pd_, pt(a, RAIL[1]), pt(b, RAIL[0]), side, 0.022, 0.022, PAINT)
            if k:
                bar3(pd_, pt(a, RAIL[0]), pt(a, RAIL[1]), side, 0.025, 0.025, PAINT)
    # porch flight: vc +/- 1.85 down to the level walk, a pair of pipe rails either side of the centre post
    z_w = max(gz_strip(u, vc, 0.9) for u in (380.3, 380.8, 381.3)) + 0.02          # walk top
    n = max(1, round((FF - z_w) / RISER))
    rise = (FF - z_w) / n
    run = stair(pc_, DECK_U1, +1, vc - STEP_HW, vc + STEP_HW, FF, n, rise, z_w)
    for sv in (vc - 0.20, vc + 0.20):
        pipe_rail(pd_, DECK_U1 + 0.05, FF, DECK_U1 + max(run, 0.10), FF - (run / TREAD) * rise if run else FF, sv)
    # the level walk out to the head of the bank, 1.8 m wide
    u_w0 = DECK_U1 + run
    g_wl = min(gzb(u, vc + dv) for u in (u_w0, WALK_U1) for dv in (-0.9, 0.0, 0.9))
    gbox(pc_, u_w0, WALK_U1, vc - 0.90, vc + 0.90, min(g_wl, z_w) - 0.30, z_w, CONC, "SNEWTD")
    # down the bank to the street edge (U_CURB), 1.5 m wide. N porch (heading 245): a flight of ~5-6 risers with a
    # pipe handrail on its N side. The 1 m DEM smears the bank, so the risers are spread evenly from the walk to the
    # curb and the treads follow the slope; where the drop is small (S porch) the walk just slopes down.
    g_c = gz_strip(U_CURB + 0.10, vc, 0.75)
    drop = z_w - g_c
    if drop <= 0.35:
        sloped_slab(pc_, WALK_U1, U_CURB, vc - 0.75, vc + 0.75, z_w, g_c + 0.02, g_c - 0.30, CONC)
        print("PORCH", round(vc, 2), "walk", round(z_w, 2), "porch risers", n, round(rise, 3),
              "| sloped walk to", round(g_c, 2))
    else:
        n2 = max(2, round(drop / 0.175))
        tr2 = (U_CURB - WALK_U1) / (n2 - 1)
        rise2 = drop / n2
        g_min = min(gz_strip(WALK_U1 + (j - 0.5) * tr2, vc, 0.75) for j in range(1, n2))
        clear = min(z_w - j * rise2 - gz_strip(WALK_U1 + (j - 0.5) * tr2, vc, 0.75) for j in range(1, n2))
        stair(pc_, WALK_U1, +1, vc - 0.75, vc + 0.75, z_w, n2, rise2, min(g_c, g_min), tread=tr2)
        bar3(pd_, (WALK_U1 - 0.10, vc + 0.68, z_w + 0.90), (U_CURB, vc + 0.68, g_c + rise2 + 0.90), (0, 1, 0),
             0.02, 0.02, GREEN, caps=True)
        ua_, ub_, za_, zb_ = WALK_U1 - 0.10, U_CURB - 0.05, z_w + 0.90, g_c + rise2 + 0.90
        for f in (0.0, 0.5, 1.0):                                  # posts on the walk, mid-flight and the last tread
            u = ua_ + (ub_ - ua_) * f
            j = max(0, min(n2 - 1, math.ceil((u - WALK_U1) / tr2)))
            gbox(pd_, u - 0.02, u + 0.02, vc + 0.66, vc + 0.70, z_w - j * rise2, za_ + (zb_ - za_) * f, GREEN, "SNEWT")
        print("PORCH", round(vc, 2), "walk", round(z_w, 2), "porch risers", n, round(rise, 3),
              "| bank risers", n2, round(rise2, 3), "tread", round(tr2, 2), "curb grade", round(g_c, 2),
              "min tread clearance", round(clear, 2))

# ---- back stoops (ASSUMED: a concrete pad and steps at each back door; back grade 24.0-24.6, 25.4 at the S end)
for vd in STOOPS:
    zt = FF - 0.02
    u_e = UW - 1.20
    # where the grade climbs back towards the floor, run the pad out until the grade is at most one riser below it
    for k in range(0, 33):
        uk = UW - 1.20 - 0.05 * k
        if gz_strip(uk - 0.10, vd, 0.55) >= zt - (RISER + 0.02):
            u_e = uk
            break
    g_b = min(gzb(u, vd + dv) for u in (u_e, UW - 1.20, UW) for dv in (-0.6, 0.0, 0.6))
    gbox(pc_, u_e, UW, vd - 0.65, vd + 0.65, g_b - 0.30, zt, CONC, "SNEWTD")
    if u_e < UW - 1.20 - 1e-6:
        print("STOOP", round(vd, 2), "pad out to u", round(u_e, 2), "single riser",
              round(zt - gz_strip(u_e - 0.1, vd, 0.55), 3))
        continue
    n_use, g_f = fit_flight(u_e, -1, vd, 0.55, zt)
    if n_use == 0 or zt - g_f < 0.10:
        print("STOOP", round(vd, 2), "landing only, grade", round(g_f, 2))
        continue
    g_lo_b = min(gz_strip(u_e - (j - 0.5) * TREAD, vd, 0.55) for j in range(1, n_use + 1))
    stair(pc_, u_e, -1, vd - 0.55, vd + 0.55, zt, n_use, (zt - g_f) / n_use, min(g_f, g_lo_b, g_b))
    print("STOOP", round(vd, 2), "risers", n_use, "rise", round((zt - g_f) / n_use, 3), "foot grade", round(g_f, 2))

# ================================================================== ROOFS
U0, U1, V0, V1 = EAVE
# fascia board round the main eave, following the sloped N / S fascias, and gutters (dark, as on the other rows)
o = 0.05
ring = [(U0 - o, V0 - o), (U1 + o, V0 - o), (U1 + o, V1 + o), (U0 - o, V1 + o)]
for i in range(4):
    (ua, va), (ub, vb) = ring[i], ring[(i + 1) % 4]
    za, zb = fascia(min(max(ua, U0), U1)), fascia(min(max(ub, U0), U1))
    P = [W3((ua, va, za - FASCIA_D - 0.02)), W3((ub, vb, zb - FASCIA_D - 0.02)), W3((ub, vb, zb + 0.02)),
         W3((ua, va, za + 0.02))]
    nrm = W3((0.5 * (ua + ub) - 0.5 * (U0 + U1), 0.5 * (va + vb) - 0.5 * (V0 + V1), 0)) - W3((0, 0, 0))
    fxyz(rd, [tuple(p) for p in P], tuple(nrm), SOFFIT)
gz_e, gz_w = fascia(U1), fascia(U0)
gbox(rd, U1 + 0.05, U1 + 0.17, V0, V1, gz_e - 0.14, gz_e - 0.02, SOFFIT, "SNEWTD")
gbox(rd, U0 - 0.17, U0 - 0.05, V0, V1, gz_w - 0.14, gz_w - 0.02, SOFFIT, "SNEWTD")
for v in (V1 + 0.11, V0 - 0.11):
    bar3(rd, (U0 - 0.17, v, gz_w - 0.08), (U1 + 0.17, v, gz_e - 0.08), (0, 0, 1), 0.06, 0.06, SOFFIT, caps=True)


def gable(vg, hw, uf, ur, zb, za, sgn):
    """small gable prism on the skirt: boarded face at uf (facing sgn*u), ridge at za running back to ur"""
    F = [(uf, vg - hw, zb), (uf, vg + hw, zb), (uf, vg, za)]
    B = [(ur, vg - hw, zb), (ur, vg + hw, zb), (ur, vg, za)]
    fxyz(rf, [W3(p) for p in F], tuple(W3((sgn, 0, 0))), SOFFIT)                     # gable face (boarded)
    fxyz(rf, [W3(F[0]), W3(B[0]), W3(B[2]), W3(F[2])], tuple(W3((0, -1, 1))), SHINGLE)
    fxyz(rf, [W3(F[1]), W3(B[1]), W3(B[2]), W3(F[2])], tuple(W3((0, 1, 1))), SHINGLE)
    fxyz(rf, [W3(F[0]), W3(F[1]), W3(B[1]), W3(B[0])], (0, 0, -1), SOFFIT)
    for sg in (-1, 1):                                                                 # verge boards
        bar3(rd, (uf + sgn * 0.04, vg + sg * (hw + 0.05), zb - 0.06), (uf + sgn * 0.04, vg, za + 0.06), (1, 0, 0),
             0.04, 0.07, GREEN, caps=True)
    a, b = sorted((uf, uf + sgn * 0.03))                                               # louvred vent
    gbox(rd, a, b, vg - 0.30, vg + 0.30, zb + 0.25, zb + 0.70, GREEN, "SNEWTD")
    a, b = sorted((uf + sgn * 0.03, uf + sgn * 0.05))
    for k in range(4):
        z = zb + 0.32 + k * 0.10
        gbox(rd, a, b, vg - 0.25, vg + 0.25, z, z + 0.03, SOFFIT, "EWTD")


# small front gable over the S pair (lidar skirt residual +0.88 at v -613; 3D top-down), built as at 10 Roselawn
gable(GABLE_V, GABLE_HW, U1 + 0.08, DECK[1] - 0.40, FASCIA_E - 0.02, FASCIA_E + 1.25, +1)
# small back gable on the W skirt (lidar +1.28 at v -609; 3D top-down)
gable(BACK_GABLE_V, BACK_GABLE_HW, U0 - 0.08, DECK[0] + 0.40, FASCIA_W - 0.02, FASCIA_W + 1.15, -1)

# raised eave segment over the N pair's framed windows (lidar: the skirt stands +0.2..+0.38 over v -603..-599 from the
# fascia to the deck edge; Street View 236: the fascia line steps up ~0.3 m there with sloped ends). A shingled plane
# 0.28 m over the skirt plane, a dark fascia board on its raised front, hipped ends falling 0.28 m to the skirt.
DH, ht, hb = 0.28, 1.80, 2.20
uf_, ub_ = U1 + 0.02, DECK[1] + 0.25                       # the deck-edge returns (31.95 +/- 0.03) show no rise
sk = lambda u: FASCIA_E + (Z_DECK_EDGE - FASCIA_E) * (U1 - u) / (U1 - DECK[1])   # the massing's E skirt line
Tf = [(uf_, RISE_V + s * ht, sk(uf_) + DH) for s in (-1, 1)]
Tb = [(ub_, RISE_V + s * ht, sk(ub_) + DH) for s in (-1, 1)]
Bf = [(uf_, RISE_V + s * hb, sk(uf_)) for s in (-1, 1)]
Bb = [(ub_, RISE_V + s * hb, sk(ub_)) for s in (-1, 1)]
fxyz(rf, [W3(Tf[0]), W3(Tf[1]), W3(Tb[1]), W3(Tb[0])], tuple(W3((0.78, 0, 1))), SHINGLE)          # top
fxyz(rf, [W3(Bf[0]), W3(Bf[1]), W3(Tf[1]), W3(Tf[0])], tuple(W3((1, 0, 0))), SOFFIT)              # raised fascia
fxyz(rf, [W3(Bb[0]), W3(Bb[1]), W3(Tb[1]), W3(Tb[0])], tuple(W3((-1, 0, 0))), SHINGLE)            # back
for s, k in ((-1, 0), (1, 1)):                                                                     # hipped ends
    fxyz(rf, [W3(Bf[k]), W3(Tf[k]), W3(Tb[k]), W3(Bb[k])], tuple(W3((0, s, 1))), SHINGLE)
fxyz(rf, [W3(Bf[0]), W3(Bf[1]), W3(Bb[1]), W3(Bb[0])], (0, 0, -1), SOFFIT)                        # underside
# its fascia board continues the main fascia's 0.2 m depth down to the soffit line
gbox(rd, uf_ + 0.03, uf_ + 0.06, RISE_V - hb, RISE_V + hb, FASCIA_E - FASCIA_D - 0.02, FASCIA_E + DH + 0.02, SOFFIT)

# concrete caps on the chimneys and flues, pots on the flues
for name, u0, u1, v0, v1, z1 in STACKS:
    e = 0.05 if name.startswith("M_Chimney") else 0.03
    gbox(rf, u0 - e, u1 + e, v0 - e, v1 + e, z1 - 0.06, z1 + 0.04, CONC)
    if name.startswith("M_Flue"):
        gbox(rd, (u0 + u1) / 2 - 0.10, (u0 + u1) / 2 + 0.10, (v0 + v1) / 2 - 0.10, (v0 + v1) / 2 + 0.10,
             z1 + 0.04, z1 + 0.22, SOFFIT, "SNEWT")

# deck vents (3D top-down: four small dark vents along the deck) and the SW-skirt vent pipe (massing NOTES: 2 returns
# at 32.27-32.29, u 367, v -616.6)
for u, v in ((369.2, -598.6), (372.4, -603.4), (369.9, -609.6), (372.0, -614.8)):
    z = 31.95 + 0.25 * (1 - abs(u - 371.08) / 3.83)
    gbox(rd, u - 0.20, u + 0.20, v - 0.20, v + 0.20, z - 0.05, z + 0.30, SOFFIT, "SNEWT")
gbox(rd, 366.95, 367.07, -616.66, -616.54, 31.0, 32.29, SOFFIT, "SNEWT")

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
