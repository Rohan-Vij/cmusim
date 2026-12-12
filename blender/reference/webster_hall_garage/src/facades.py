# Webster Hall Parking Garage (OSM way/103686985) facades, roofs, entrances and signs. Not CMU (cmu:false).
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/webster_hall_garage.blend \
#       --python blender/reference/webster_hall_garage/src/facades.py
# 1. re-execs massing.py (rebuilds WEBSTER_HALL_GARAGE_MASSING; no verify / save) and swaps the penthouse well walls
#    for open brick frames, 2. rebuilds every other child collection of WEBSTER_HALL_GARAGE, 3. box UVs,
# 4. lidar check against ref_masked.json, save.
#
# Imagery (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, 130 N Bellefield Ave (across from the block, headings 40 / 68 / 110): the Bellefield face is a
#     plain white (painted) wall with three rows of tall single-hung windows (a pair next to the brick tower), carried on
#     a transfer beam whose underside is three shallow segmental arches between round concrete columns. Under it three
#     open parking levels (dark interior, slab edges, two dark steel guard rails per level). The middle bay holds the
#     vehicle entrance (raised gate arms, clearance bar); the north bay holds the glass lobby under a barrel-vaulted grey
#     metal canopy on dark posts, with steps and a handrail down to the sidewalk. North of it a brown-brick stair tower
#     rises full height to a brick frame with a large open rectangle at the top (the sunken well of the penthouse).
#     There is no brick bay at the south end: the tan wall seen there is Bellefield Towers' low wing.
#   Street View Nov 2024, 125 N Dithridge St: cream glazed-brick stair tower at the south (Webster Hall) corner with a blue
#     "LEASES ONLY" plate; white roll-up door under a cream board "WEBSTER HALL • PARKING GARAGE •" and a small
#     "PERMIT PARKING ONLY" plate; above, three open deck levels with concrete slab edges and pipe rails; the ground
#     level north of the door is open (columns, equipment behind).
#   Google Maps 3D (headings 60 / 248): rust-brown roof with grey units, white parapet coping; the block's east face is
#     plain white with two small windows and a brown-brick bay at its north end; the roof deck is grey with white stall
#     lines along both long sides and a drive aisle down the middle.
# Frame G (massing.py): x = Ox + u cos - v sin, y = Oy + u sin + v cos; u along 22.25 deg (ENE), v towards NNW.
import json
import math
import os

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.environ.get("CMUSIM_ROOT", r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "webster_hall_garage", "WEBSTER_HALL_GARAGE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
CG, SG = MS["CG"], MS["SG"]
B_W, B_E, B_S, B_N, B_NW, B_STEP = MS["B_W"], MS["B_E"], MS["B_S"], MS["B_N"], MS["B_NW"], MS["B_STEP"]
Z_BLOCK, Z_BLOCK_PAR = MS["Z_BLOCK"], MS["Z_BLOCK_PAR"]
PH, WELL, Z_PH, Z_PH_PAR, Z_WELL = MS["PH"], MS["WELL"], MS["Z_PH"], MS["Z_PH_PAR"], MS["Z_WELL"]
D_W, D_E, D_N_W, D_N_E, D_N_STEP = MS["D_W"], MS["D_E"], MS["D_N_W"], MS["D_N_E"], MS["D_N_STEP"]
v_south, STAIR, STAIR_LOW, Z_STAIR, Z_STAIR_LOW = MS["v_south"], MS["STAIR"], MS["STAIR_LOW"], MS["Z_STAIR"], MS["Z_STAIR_LOW"]
UHAT = Vector((CG, SG, 0.0))
VHAT = Vector((-SG, CG, 0.0))
_d = MS["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzG(u, v):
    return gz(*G(u, v))


def gzb(x, y):
    """bilinear DEM (cell centres at x0 + i * cell), as the sim's terrain surface interpolates it"""
    fx = min(max((x - _d["x0"]) / _d["cell"], 0.0), _d["nx"] - 1.001)
    fy = min(max((y - _d["y0"]) / _d["cell"], 0.0), _d["ny"] - 1.001)
    i, j = int(fx), int(fy)
    tx, ty = fx - i, fy - j
    z = _d["z"]
    nx = _d["nx"]
    return ((z[j * nx + i] * (1 - tx) + z[j * nx + i + 1] * tx) * (1 - ty)
            + (z[(j + 1) * nx + i] * (1 - tx) + z[(j + 1) * nx + i + 1] * tx) * ty)


def gzbG(u, v):
    return gzb(*G(u, v))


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


STUCCO, CONC, DECK = "MAT_Stucco", "MAT_Concrete", "MAT_ParkingDeckGrey"
BRICK, CREAM, STONE = "MAT_BrickTan", "MAT_CreamBrick", "MAT_CastStone"
STEEL = "MAT_SteelDark"
VOID, GLASS, WHITE = "MAT_Void", "MAT_GlassDark", "MAT_WhiteMetal"
RAIL, BRONZE, CANOPY = "MAT_RailSteel", "MAT_DarkBronze", "MAT_MetalRoof"
DOOR, LOUVRE, YELLOW = "MAT_MetalPanelDark", "MAT_Louvre", "MAT_SafetyYellow"
SIGNC, SIGNB, SIGND = "MAT_SignCream", "MAT_SignBlue", "MAT_SignPanel"
mat(BRICK, (0.36, 0.22, 0.12), 0.85)                  # warm tan-brown brick stair tower (Street View 2024; review:
#                                                       MAT_BrownBrick was too dark, and tcs_hall shares that name)
mat(STEEL, (0.09, 0.07, 0.06), 0.55, 0.5)             # dark brown-grey steel spandrels / posts on N Dithridge St
mat(CREAM, (0.80, 0.76, 0.66), 0.8)                   # cream glazed brick, Dithridge stair tower; shared value
mat(STONE, (0.80, 0.77, 0.69), 0.85)                  # parapet coping, sills (shared value)
mat(VOID, (0.035, 0.035, 0.04), 0.9)                  # open parking levels (shared value)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3)             # punched windows read dark in every pano (shared value)
mat(WHITE, (0.88, 0.88, 0.86), 0.45, 0.3)             # window frames, roll-up door, stall lines (shared value)
mat(RAIL, (0.16, 0.17, 0.18), 0.5, 0.6)               # dark steel guard rails (shared value)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)             # canopy posts, lobby frames (shared value)
mat(CANOPY, (0.60, 0.61, 0.58), 0.6, 0.2)             # grey metal barrel canopy (shared value)
mat(DOOR, (0.30, 0.31, 0.32), 0.5, 0.3)               # steel doors (shared value)
mat(LOUVRE, (0.30, 0.31, 0.31), 0.6, 0.3)             # rooftop unit louvres (shared value)
mat(YELLOW, (0.85, 0.66, 0.08), 0.5)                  # gate posts, bollards (shared value)
mat(SIGNC, (0.78, 0.72, 0.58), 0.6)                   # cream sign board over the Dithridge door
mat(SIGNB, (0.06, 0.16, 0.42), 0.5)                   # blue lease plates
mat(SIGND, (0.10, 0.10, 0.11), 0.4)                   # dark plates (shared value)

# ------------------------------------------------------------------ massing tweaks: penthouse well walls as open frames
# Street View (Bellefield, headings 40 / 68): the brick top of the stair tower is a frame with a large open rectangle
# facing west (and south, Google 3D); the sky shows through. The lidar sees only the frame tops (37.2).
MC = bpy.data.collections[TOP + "_MASSING"]
# review defect 2: the N Dithridge St roof edge is a dark steel spandrel beam with a two-pipe rail (Street View 2024),
# not a solid 1.1 m parapet: M_DeckPar_E goes (its south end is inside M_Stair_SE anyway); the beam and the rail are
# built with the Dithridge face below
for n in ("M_PenthouseWall_W", "M_PenthouseWall_S", "M_DeckPar_E"):
    o = MC.objects.get(n)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)

# ------------------------------------------------------------------ deck surface (ray cast onto the fresh massing)
_mv, _mp = [], []
for o in MC.objects:
    mw = o.matrix_world
    base = len(_mv)
    _mv += [mw @ v.co for v in o.data.vertices]
    _mp += [[base + i for i in p.vertices] for p in o.data.polygons]
BVH = BVHTree.FromPolygons(_mv, _mp)


def surf(u, v, z0=60.0):
    x, y = G(u, v)
    hit = BVH.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else None


def deck(u):
    """roof-deck top at u (mid-aisle, the deck is flat across v)"""
    return surf(min(max(u, D_W + 0.6), D_E - 0.6), 8.0, 21.95)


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


# ------------------------------------------------------------------ world-space mesh builder
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def hexa(s, P, m, skip=()):
        """8 corners: bottom ring CCW from above (0-3), top ring above it (4-7)"""
        i = len(s.v)
        s.v += [tuple(p) for p in P]
        faces = {"D": (3, 2, 1, 0), "T": (4, 5, 6, 7), "0": (0, 1, 5, 4), "1": (1, 2, 6, 5), "2": (2, 3, 7, 6),
                 "3": (3, 0, 4, 7)}
        for k, f in faces.items():
            if k not in skip:
                s.f.append(tuple(i + j for j in f))
                s.m.append(s._mi(m))

    def gbox(s, u0, u1, v0, v1, z0, z1, m, skip=()):
        u0, u1 = min(u0, u1), max(u0, u1)
        v0, v1 = min(v0, v1), max(v0, v1)
        if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
            return
        R = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
        s.hexa([(*p, z0) for p in R] + [(*p, z1) for p in R], m, skip)

    def poly(s, P, m, outward=None):
        """one flat face; flipped if needed so its normal points along `outward`"""
        P = [Vector(p) for p in P]
        if outward is not None:
            n = (P[1] - P[0]).cross(P[2] - P[0])
            if n.dot(Vector(outward)) < 0:
                P = P[::-1]
        i = len(s.v)
        s.v += [tuple(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def beam(s, p0, p1, w, h, m):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        if d.length < 1e-4:
            return
        d.normalize()
        sd = Vector((0, 0, 1)).cross(d)
        if sd.length < 1e-4:
            sd = Vector((1, 0, 0))
        sd.normalize()
        up = d.cross(sd)
        up.normalize()
        Q = []
        for hh in (-h / 2, h / 2):
            for (a, b) in ((p0, -1), (p1, -1), (p1, 1), (p0, 1)):
                Q.append(a + sd * (b * w / 2) + up * hh)
        s.hexa(Q, m)

    def cyl(s, x, y, z0, z1, r, m, n=10):
        """vertical n-sided column (sides + top cap)"""
        i = len(s.v)
        for z in (z0, z1):
            for k in range(n):
                a = 2 * math.pi * k / n
                s.v.append((x + r * math.cos(a), y + r * math.sin(a), z))
        for k in range(n):
            k1 = (k + 1) % n
            s.f.append((i + k, i + k1, i + n + k1, i + n + k))
            s.m.append(s._mi(m))
        s.f.append(tuple(i + n + k for k in range(n)))
        s.m.append(s._mi(m))

    def obj(s, name, cname, collide=True, props=None):
        if not s.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll(cname).objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        for k, v in (props or {}).items():
            ob[k] = v
        return ob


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


# ------------------------------------------------------------------ faces: a runs along the face, d outward, z up
class Face:
    def __init__(s, kind, c, sgn, s0, s1):
        s.kind, s.c, s.sgn, s.s0, s.s1 = kind, c, sgn, s0, s1
        s.out = (VHAT if kind == "v" else UHAT) * sgn
        s.back = {("v", 1): "0", ("v", -1): "2", ("u", -1): "1", ("u", 1): "3"}[(kind, sgn)]

    def uv(s, a, d):
        return (a, s.c + s.sgn * d) if s.kind == "v" else (s.c + s.sgn * d, a)

    def P(s, a, d, z):
        return (*G(*s.uv(a, d)), z)

    def box(s, mb, a0, a1, d0, d1, z0, z1, m, skip="B"):
        sk = tuple(s.back if k == "B" else k for k in skip)
        (u0, v0), (u1, v1) = s.uv(a0, d0), s.uv(a1, d1)
        mb.gbox(u0, u1, v0, v1, z0, z1, m, sk)

    def quad(s, mb, a0, a1, d, z0, z1, m):
        mb.poly([s.P(a0, d, z0), s.P(a1, d, z0), s.P(a1, d, z1), s.P(a0, d, z1)], m, s.out)

    def quadz(s, mb, a0, a1, d, zb0, zb1, zt0, zt1, m):
        """quad with its own bottom / top heights at both ends (arches, ramps)"""
        mb.poly([s.P(a0, d, zb0), s.P(a1, d, zb1), s.P(a1, d, zt1), s.P(a0, d, zt0)], m, s.out)

    def grade(s, a, d=0.8):
        return gzG(*s.uv(a, d))


# block faces
F_BW = Face("u", B_W, -1, B_S, B_NW)            # N Bellefield Ave
F_BS = Face("v", B_S, -1, B_W, B_E)             # south (over Bellefield Towers' wing and the deck)
F_BE = Face("u", B_E, 1, B_S, B_N)              # east (over the deck / the brick building)
F_BN = Face("v", B_N, 1, B_STEP, B_E)           # north, east part
F_BNW = Face("v", B_NW, 1, B_W, B_STEP)         # north wing
F_STEP = Face("u", B_STEP, 1, B_N, B_NW)        # the step in the north face
F_PHS = Face("v", PH[2], -1, WELL[1], PH[1])    # penthouse south face (east of the well)
F_PHE = Face("u", PH[1], 1, PH[2], PH[3])       # penthouse east face
# deck faces
V_SE = v_south(D_E)
F_DE = Face("u", D_E, 1, V_SE, D_N_E)           # N Dithridge St
F_DW = Face("u", D_W, -1, v_south(D_W), D_N_W)  # alley side (over the alley roof)
F_DS = Face("v", v_south(D_E), -1, 43.67, STAIR[0])   # south, exposed east of Webster Hall's rear block

fac_W, fac_O, win, dtl, rails, roofs, roofd, dith, entr = (MB() for _ in range(9))


def rail_run(mb, face, a0, a1, d, z, h=(0.55, 1.05), post=3.0, pipe=0.06):
    """dark steel guard rail: horizontal pipes at z + h, posts every ~post m"""
    for hh in h:
        mb.beam(face.P(a0, d, z + hh), face.P(a1, d, z + hh), pipe, pipe, RAIL)
    n = max(1, int(round((a1 - a0) / post)))
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        mb.beam(face.P(a, d, z), face.P(a, d, z + max(h)), pipe, pipe, RAIL)


# =====================================================================================================
# WINDOWS: tall single-hung windows (dark glass, white frame and meeting rail), a stucco reveal frame standing 0.12 m
# proud of the wall (reads as the recess) and a cast-stone sill
# =====================================================================================================
WIN_W, WIN_H = 0.80, 1.75


def window(face, a, z0, w=WIN_W, h=WIN_H, wall=STUCCO):
    a0, a1 = a - w / 2, a + w / 2
    face.quad(win, a0, a1, 0.01, z0, z0 + h, GLASS)
    f = 0.05                                                                  # white frame + meeting rail
    face.box(win, a0, a1, 0.0, 0.05, z0, z0 + f, WHITE)
    face.box(win, a0, a1, 0.0, 0.05, z0 + h - f, z0 + h, WHITE)
    face.box(win, a0, a0 + f, 0.0, 0.05, z0 + f, z0 + h - f, WHITE)
    face.box(win, a1 - f, a1, 0.0, 0.05, z0 + f, z0 + h - f, WHITE)
    face.box(win, a0 + f, a1 - f, 0.0, 0.07, z0 + h * 0.52 - 0.03, z0 + h * 0.52 + 0.03, WHITE)
    r = 0.10                                                                  # reveal
    face.box(win, a0 - r, a0, 0.0, 0.12, z0, z0 + h + r, wall)
    face.box(win, a1, a1 + r, 0.0, 0.12, z0, z0 + h + r, wall)
    face.box(win, a0, a1, 0.0, 0.12, z0 + h, z0 + h + r, wall)
    face.box(win, a0 - r - 0.04, a1 + r + 0.04, 0.0, 0.16, z0 - 0.09, z0, STONE)   # sill


# rows (Street View: three rows, windows about 1.7-1.9 m tall; Google 3D shows the same rows on every face)
ROWS = [23.30, 26.75, 30.20]

# =====================================================================================================
# N BELLEFIELD AVE FACE (west, u = B_W)
# =====================================================================================================
# brown-brick stair tower v 35.75..42.8, full height; the brick runs on round the NW corner for 7 m
BR0 = PH[2]                                    # 35.75: south edge of the brick tower (= penthouse south face)
zgW = {a: F_BW.grade(a) for a in (18.5, 21.0, 24.0, 27.0, 30.0, 33.0, 36.0, 39.0, 42.0)}
F_BW.box(fac_W, BR0, B_NW + 0.06, 0.0, 0.06, F_BW.grade(39.0) - 0.4, Z_BLOCK_PAR, BRICK)
F_BW.box(fac_W, WELL[3], B_NW + 0.06, 0.0, 0.06, Z_BLOCK_PAR, Z_PH_PAR, BRICK)       # penthouse part of the tower
F_BNW.box(fac_O, B_W, B_W + 7.0, 0.0, 0.06, F_BNW.grade(-23.0) - 0.4, Z_PH_PAR, BRICK)
# open brick frame round the sunken well (replaces massing.py's solid well walls; kept in the MASSING collection)
wu0, wu1, wv0, wv1 = WELL
Z_OP0, Z_OP1 = 34.60, 36.75
frame = MB()
z_fb = Z_BLOCK - 0.2
for (u0, u1, v0, v1) in ((B_W, wu0, PH[2], 36.30), (B_W, wu0, 39.30, wv1)):            # west wall piers
    frame.gbox(u0, u1, v0, v1, z_fb, Z_PH_PAR, BRICK)
frame.gbox(B_W, wu0, 36.30, 39.30, z_fb, Z_OP0, BRICK)                                   # sill wall
frame.gbox(B_W, wu0, 36.30, 39.30, Z_OP1, Z_PH_PAR, BRICK)                               # lintel
for (u0, u1) in ((wu0, -25.80), (-22.10, wu1)):                                        # south wall piers
    frame.gbox(u0, u1, PH[2], wv0, z_fb, Z_PH_PAR, BRICK)
frame.gbox(-25.80, -22.10, PH[2], wv0, z_fb, Z_OP0, BRICK)
frame.gbox(-25.80, -22.10, PH[2], wv0, Z_OP1, Z_PH_PAR, BRICK)
_fo = frame.obj("M_PenthouseWellFrame", "MASSING")
_fo["z_base"], _fo["z_top"] = round(z_fb, 2), Z_PH_PAR
# brick coping on the tower top
roofs.gbox(B_W - 0.1, -19.75, B_NW - 0.4, B_NW + 0.1, Z_PH_PAR, Z_PH_PAR + 0.08, STONE, skip=("D",))
roofs.gbox(B_W - 0.1, B_W + 0.45, PH[2] - 0.1, B_NW - 0.4, Z_PH_PAR, Z_PH_PAR + 0.08, STONE, skip=("D",))

# transfer beam + arches over three open bays; round columns; slab edges and rails on two upper parking levels
Z_SPRING, Z_CROWN, Z_BEAM_TOP = 21.00, 21.75, 22.40
Z_L2, Z_L3, SLAB = 15.30, 18.30, 0.40
PIER_S = (B_S, 18.90)                          # plain south corner pier
COLS = [23.75, 29.75]
COL_R = 0.32
BEAM_D = 0.40                                  # the beam and the columns stand 0.4 m proud of the wall
BAYS = [(PIER_S[1], COLS[0] - COL_R), (COLS[0] + COL_R, COLS[1] - COL_R), (COLS[1] + COL_R, BR0)]


def arch_z(a, a0, a1):
    t = (a - a0) / (a1 - a0) * 2 - 1                                          # -1..1
    return Z_SPRING + (Z_CROWN - Z_SPRING) * (1 - t * t)


for bi, (a0, a1) in enumerate(BAYS):
    zg = min(F_BW.grade(a0 + 0.3), F_BW.grade(a1 - 0.3))
    n = 8
    lobby = bi == 2
    # dark interior: L1 (except the lobby bay), L2, L3 up to the arch
    if not lobby:
        F_BW.quad(fac_W, a0, a1, 0.01, zg - 0.2, Z_L2 - SLAB, VOID)
    F_BW.quad(fac_W, a0, a1, 0.01, Z_L2, Z_L3 - SLAB, VOID)
    for k in range(n):
        s0, s1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        F_BW.quadz(fac_W, s0, s1, 0.01, Z_L3, Z_L3, arch_z(s0, a0, a1), arch_z(s1, a0, a1), VOID)
        # arch soffit lip (0.25 m deep) so the curve reads in raking light
        P = [F_BW.P(s0, 0.0, arch_z(s0, a0, a1)), F_BW.P(s1, 0.0, arch_z(s1, a0, a1)),
             F_BW.P(s1, BEAM_D, arch_z(s1, a0, a1)), F_BW.P(s0, BEAM_D, arch_z(s0, a0, a1))]
        fac_W.poly(P, STUCCO, (0, 0, -1))
        fac_W.poly([F_BW.P(s0, BEAM_D, arch_z(s0, a0, a1)), F_BW.P(s1, BEAM_D, arch_z(s1, a0, a1)),
                    F_BW.P(s1, BEAM_D, Z_BEAM_TOP), F_BW.P(s0, BEAM_D, Z_BEAM_TOP)], STUCCO, F_BW.out)
    # slab edges (L2, L3) and rails
    for zl in (Z_L2, Z_L3):
        F_BW.box(fac_W, a0, a1, 0.0, 0.08, zl - SLAB, zl, CONC)
        rail_run(rails, F_BW, a0 + 0.1, a1 - 0.1, 0.12, zl)
# beam band across the whole face (the slight projection Street View shows at the beam top)
F_BW.box(fac_W, B_S, BR0, 0.0, BEAM_D + 0.06, Z_BEAM_TOP - 0.02, Z_BEAM_TOP + 0.12, STUCCO)
# south pier (full height under the beam)
F_BW.box(fac_W, PIER_S[0], PIER_S[1], 0.0, BEAM_D, zgW[18.5] - 0.3, Z_BEAM_TOP, STUCCO)
# round columns, their front on the beam face; the beam runs on over each column (capital)
for a in COLS:
    zg = F_BW.grade(a)
    x, y = G(B_W - (BEAM_D - COL_R), a)
    fac_W.cyl(x, y, zg - 0.3, Z_SPRING + 0.02, COL_R, CONC)
    F_BW.box(fac_W, a - COL_R, a + COL_R, 0.0, BEAM_D, Z_SPRING, Z_BEAM_TOP, STUCCO)
F_BW.box(fac_W, BR0 - 0.02, BR0, 0.0, BEAM_D, Z_SPRING, Z_BEAM_TOP, STUCCO)         # north end plate

# windows: a pair next to the brick tower, singles to the south (Street View + Google 3D: 7 columns)
WCOLS_W = [(33.45, 1), (34.55, 1), (31.90, 0), (29.70, 0), (27.40, 0), (25.00, 0), (22.50, 0), (20.10, 0)]
for z in ROWS:
    for a, _ in WCOLS_W:
        window(F_BW, a, z)

# vehicle entrance (middle bay, L1): clearance bar, gate posts with raised arms, the drive at grade
e0, e1 = BAYS[1]
zg_e = F_BW.grade((e0 + e1) / 2, 0.5)
F_BW.box(entr, e0, e1, 0.10, 0.25, 14.55, 14.85, YELLOW, skip="")            # clearance bar
for a in (e0 + 0.8, e1 - 0.8):
    F_BW.box(entr, a - 0.15, a + 0.15, 1.2, 1.5, zg_e, zg_e + 1.05, YELLOW, skip="D")        # gate post
    p = Vector(F_BW.P(a, 1.35, zg_e + 1.0))
    dtl.beam(p, p + Vector((0, 0, 3.0)), 0.07, 0.07, WHITE)                    # raised arm
F_BW.box(entr, e0 + 1.6, e0 + 2.1, 1.0, 1.4, zg_e, zg_e + 1.45, DOOR, skip="D")              # ticket column

# lobby (north bay, L1): glass storefront with a double door, stucco wall south of it
l0, l1 = BAYS[2]
zg_l = F_BW.grade(34.5, 0.3)
Z_LOB = zg_l + 0.05
g0, g1 = 32.60, BR0 - 0.15
F_BW.quad(fac_W, g0, g1, 0.02, Z_LOB, Z_L2 - SLAB - 0.1, GLASS)
for a in (g0, 33.60, 34.30, 34.55, g1):                                        # storefront mullions
    F_BW.box(fac_W, a - 0.04, a + 0.04, 0.0, 0.10, Z_LOB, Z_L2 - SLAB - 0.1, BRONZE)
F_BW.box(fac_W, g0, g1, 0.0, 0.10, Z_LOB + 2.25, Z_LOB + 2.35, BRONZE)        # transom bar
F_BW.box(fac_W, g0, g1, 0.0, 0.10, Z_L2 - SLAB - 0.15, Z_L2 - SLAB - 0.05, BRONZE)
F_BW.box(fac_W, 33.62, 34.28, 0.03, 0.06, Z_LOB, Z_LOB + 2.2, GLASS)          # door leaves (glass)
F_BW.box(fac_W, 34.32, 34.98, 0.03, 0.06, Z_LOB, Z_LOB + 2.2, GLASS)
for a in (33.95, 34.65):
    F_BW.box(dtl, a - 0.01, a + 0.01, 0.06, 0.12, Z_LOB + 0.9, Z_LOB + 1.3, WHITE)   # pulls

# canopy: grey barrel vault on four dark posts from the lobby to the top of the entrance steps
C0, C1 = 32.75, 36.45                         # v extent
CU_OUT = B_W - 4.85                           # outer end (u)
Z_EAVE, Z_CR = Z_LOB + 2.35, Z_LOB + 2.80
nseg = 8
cw = (C1 - C0) / 2
for k in range(nseg):
    t0, t1 = -1 + 2 * k / nseg, -1 + 2 * (k + 1) / nseg
    v0, v1 = (C0 + C1) / 2 + t0 * cw, (C0 + C1) / 2 + t1 * cw
    z0, z1 = Z_EAVE + (Z_CR - Z_EAVE) * (1 - t0 * t0), Z_EAVE + (Z_CR - Z_EAVE) * (1 - t1 * t1)
    for zz, sgn in ((0.0, 1), (-0.04, -1)):                                     # top and soffit
        P = [(*G(B_W, v0), z0 + zz), (*G(CU_OUT, v0), z0 + zz), (*G(CU_OUT, v1), z1 + zz), (*G(B_W, v1), z1 + zz)]
        entr.poly(P, CANOPY, (0, 0, sgn))
# end arch (fascia) and edge beams
for k in range(nseg):
    t0, t1 = -1 + 2 * k / nseg, -1 + 2 * (k + 1) / nseg
    v0, v1 = (C0 + C1) / 2 + t0 * cw, (C0 + C1) / 2 + t1 * cw
    z0, z1 = Z_EAVE + (Z_CR - Z_EAVE) * (1 - t0 * t0), Z_EAVE + (Z_CR - Z_EAVE) * (1 - t1 * t1)
    entr.poly([(*G(CU_OUT, v0), z0 - 0.15), (*G(CU_OUT, v1), z1 - 0.15), (*G(CU_OUT, v1), z1 + 0.02),
               (*G(CU_OUT, v0), z0 + 0.02)], BRONZE, -UHAT)
for v in (C0, C1):
    entr.beam((*G(B_W, v), Z_EAVE - 0.08), (*G(CU_OUT, v), Z_EAVE - 0.08), 0.12, 0.16, BRONZE)
    for u in (CU_OUT + 0.15, B_W - 2.4):
        x, y = G(u, v + (0.12 if v == C0 else -0.12))
        entr.cyl(x, y, F_BW.grade(v, B_W - u) - 0.05, Z_EAVE - 0.08, 0.07, BRONZE, n=8)

# entrance landing under the canopy and three treads down to the walk. Review defect 4: the bilinear DEM under the
# treads is 12.63-12.69 (the old nearest-cell 12.4 foot buried the outer tread), so the outer tread sits just above the
# highest terrain under it and the treads step evenly up to the landing (risers <= 0.12 m)
Z_LAND = Z_LOB
entr.gbox(CU_OUT, B_W, C0 + 0.15, C1 - 0.15, Z_LAND - 0.5, Z_LAND, CONC, skip=("D",))
TREAD, NT = 0.40, 3
STEP_END = CU_OUT - NT * TREAD


def dem_max(u0, u1, v0, v1, n=6):
    return max(gzbG(u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * j / n) for i in range(n + 1) for j in range(n + 1))


Z_FOOT = dem_max(STEP_END - 0.6, STEP_END, C0 + 0.15, C1 - 0.15)
Z_OUTER = math.ceil((max(dem_max(STEP_END, STEP_END + TREAD, C0 + 0.15, C1 - 0.15), Z_FOOT) + 0.03) * 100) / 100
RISE = (Z_LAND - Z_OUTER) / (NT - 1)
TREADS = []
for k in range(NT):
    u1 = CU_OUT - k * TREAD
    zt = Z_LAND - k * RISE
    TREADS.append((round(zt, 3), round(dem_max(u1 - TREAD, u1, C0 + 0.15, C1 - 0.15), 3)))
    entr.gbox(u1 - TREAD, u1, C0 + 0.15, C1 - 0.15, Z_FOOT - 0.5, zt, CONC, skip=("D",))
for v in (C0 + 0.2, C1 - 0.2):                                                 # handrails
    pts = [(*G(CU_OUT + 0.2, v), Z_LAND + 0.9), (*G(STEP_END + 0.15, v), Z_OUTER + 0.9)]
    dtl.beam(pts[0], pts[1], 0.05, 0.05, RAIL)
    for p in pts:
        dtl.beam((p[0], p[1], p[2] - 0.9), p, 0.05, 0.05, RAIL)

# coping on the block parapet (white, Google 3D)
for (u0, u1, v0, v1) in ((B_W - 0.05, B_E + 0.05, B_S - 0.05, B_S + 0.5), (B_E - 0.5, B_E + 0.05, B_S, B_N + 0.05),
                         (B_STEP, B_E, B_N - 0.5, B_N + 0.05), (B_STEP - 0.5, B_STEP + 0.05, B_N - 0.5, B_NW + 0.05),
                         (PH[1], B_STEP, B_NW - 0.5, B_NW + 0.05), (B_W - 0.05, B_W + 0.5, B_S, PH[2])):
    roofs.gbox(u0, u1, v0, v1, Z_BLOCK_PAR, Z_BLOCK_PAR + 0.06, STONE, skip=("D",))

# =====================================================================================================
# OTHER BLOCK FACES: windows above the deck / the neighbours, brick bays
# =====================================================================================================
# south face (v 17.7): the open L3 level shows over Bellefield Towers' wing (18.05) west of the alley
F_BS.quad(fac_O, B_W + 1.2, D_W - 4.4, 0.01, 18.55, Z_SPRING, VOID)
F_BS.box(fac_O, B_W + 1.2, D_W - 4.4, 0.0, 0.08, Z_L3 - SLAB + 0.25, Z_L3 + 0.25, CONC)
rail_run(rails, F_BS, B_W + 1.3, D_W - 4.5, 0.12, Z_L3 + 0.25, h=(0.55,), post=3.5)
for z in ROWS:
    for a in [-24.5 + 3.6 * k for k in range(13)]:
        if a < B_E - 1.0:
            window(F_BS, a, z)
# east face (u 21.95): plain, two small windows, brown-brick bay at the north end (Google 3D h248)
F_BE.box(fac_O, 32.4, B_N + 0.06, 0.0, 0.06, 22.2, Z_BLOCK_PAR, BRICK)
for z in (23.6, 27.05):
    window(F_BE, 30.6, z, w=0.7, h=1.2)
# north faces: window rows (Google 3D: regular single windows on the north wing), brick on the first 7 m
for z in ROWS:
    for a in [-17.5 + 3.4 * k for k in range(6)]:
        window(F_BNW, a, z)
    for a in [3.6 + 3.4 * k for k in range(6)]:
        window(F_BN, a, z)
    window(F_STEP, 39.85, z)
# penthouse: steel door onto the roof (south face) and a louvre; east face louvre
zd = Z_BLOCK
F_PHS.box(fac_O, -15.6, -14.6, 0.0, 0.05, zd, zd + 2.2, DOOR, skip="B")
F_PHS.box(fac_O, -15.75, -14.45, 0.0, 0.08, zd + 2.2, zd + 2.32, STONE)
F_PHS.quad(fac_O, -13.4, -11.8, 0.02, zd + 1.3, zd + 2.3, LOUVRE)
F_PHE.quad(fac_O, 38.0, 40.0, 0.02, zd + 1.2, zd + 2.4, LOUVRE)
roofs.gbox(-15.9, -14.3, PH[2] - 1.2, PH[2], zd - 0.1, zd + 0.05, CONC, skip=("D",))       # door pad
# rooftop units: louvre band round each unit
for name, ((u0, u1, v0, v1), zt) in MS["RTUS"].items():
    zb = Z_BLOCK
    hmid = zb + (zt - zb) * 0.35
    roofd.gbox(u0 - 0.02, u1 + 0.02, v0 - 0.02, v1 + 0.02, hmid, hmid + (zt - zb) * 0.35, LOUVRE, skip=("T", "D"))

# =====================================================================================================
# PARKING DECK FACES
# =====================================================================================================
LV = 3.15                                       # level spacing (roof 21.65 at Dithridge -> L3 18.5, L2 15.35)


def open_levels(face, a0, a1, zroof, z_from, cols=(), lvls=(1, 2), col_from=None, edge=CONC, col_w=0.22,
                roof_up=0.0):
    """open deck levels: dark interior between slab edges, two pipe rails per level, columns. edge = slab-edge and
    column material; roof_up lifts the roof-level edge above the deck (a spandrel beam instead of a slab edge)"""
    tops = sorted([zroof - LV * k for k in lvls])                   # L2, L3 slab tops
    bands = []
    lo = z_from
    for zt in tops + [zroof]:
        if zt - SLAB > lo + 0.3:
            bands.append((lo, zt - SLAB))
        lo = zt
    for b0, b1 in bands:
        face.quad(fac_O if face is not F_DE else dith, a0, a1, 0.01, b0, b1, VOID)
    mb = dith if face is F_DE else fac_O
    for zt in tops + [zroof]:
        if zt - SLAB >= z_from - 0.05:
            face.box(mb, a0, a1, 0.0, 0.10, zt - SLAB, zt + (roof_up if zt == zroof else 0.0), edge)
    for zt in tops:
        if zt > z_from:
            rail_run(rails, face, a0 + 0.1, a1 - 0.1, 0.14, zt)
    for a in cols:
        face.box(mb, a - col_w, a + col_w, 0.0, 0.14, (z_from if col_from is None else col_from) - 0.3, zroof - SLAB, edge)


# N Dithridge St face: cream-brick stair tower (south corner), roll-up door, open levels; the ground level north of the
# door is open. Review defect 2 (Street View 125 N Dithridge St, Nov 2024): the open levels are framed by dark brown-grey
# steel spandrel beams and thin steel posts, and the roof edge is a 0.5 m steel spandrel beam with a two-pipe rail
zr_E = deck(D_E)
zg_D = F_DE.grade(8.0, 1.0)
DOOR_V = (5.70, 10.40)
Z_DOOR_TOP = zg_D + 2.35
Z_L2E = zr_E - 2 * LV - SLAB                   # underside of the L2 slab edge on Dithridge
ROOF_UP = 0.10                                 # roof spandrel beam: deck - 0.4 .. deck + 0.1 (0.5 m)
open_levels(F_DE, STAIR[3], D_N_E, zr_E, Z_L2E, cols=(DOOR_V[1] + 0.25, 14.0, D_N_E - 0.3), col_from=zg_D,
            edge=STEEL, col_w=0.12, roof_up=ROOF_UP)
# roof-level pipe rail on the spandrel beam: collidable (FACADE_E, not a _DETAIL collection) so the roof-deck edge
# still stops the player now that the solid parapet is gone
droof = MB()
RA0, RA1 = STAIR[3] + 0.03, D_N_E - MS["PARAPET_T"] - 0.03
for hh in (0.55, 1.07):
    droof.beam(F_DE.P(RA0, 0.05, zr_E + hh), F_DE.P(RA1, 0.05, zr_E + hh), 0.05, 0.05, RAIL)
_np = max(1, int(round((RA1 - RA0) / 1.6)))
for k in range(_np + 1):
    a = RA0 + (RA1 - RA0) * k / _np
    droof.beam(F_DE.P(a, 0.05, zr_E + ROOF_UP), F_DE.P(a, 0.05, zr_E + 1.095), 0.05, 0.05, RAIL)
# L1 north of the door: open, dark
F_DE.quad(dith, DOOR_V[1] + 0.5, D_N_E - 0.55, 0.01, F_DE.grade(14.0, 1.0) - 0.2, zr_E - 2 * LV - SLAB, VOID)
rail_run(rails, F_DE, DOOR_V[1] + 0.6, D_N_E - 0.65, 0.14, F_DE.grade(14.0, 1.0), h=(1.0,), post=3.0)
# solid concrete between the stair tower and the door, door head band
F_DE.box(dith, STAIR[3], DOOR_V[0] - 0.05, 0.0, 0.10, zg_D - 0.3, zr_E - 2 * LV, CONC)
F_DE.box(dith, DOOR_V[0] - 0.05, DOOR_V[1] + 0.05, 0.0, 0.10, Z_DOOR_TOP, zr_E - 2 * LV - SLAB, CONC)
# door sill (review defect 1): the bilinear DEM rises to ~11.93 at the face, so the sill is the highest terrain across
# the door width (and 0.3 m either side) within 0.3 m of the face, + 0.03. The door head stays where it was (the
# sign board and the plate above it are fixed), so the curtain is ~2.15 m tall.
_sa = [DOOR_V[0] - 0.3 + (DOOR_V[1] - DOOR_V[0] + 0.6) * i / 16 for i in range(17)]
Z_SILL_D = math.ceil((max(gzbG(*F_DE.uv(a, d)) for a in _sa for d in (0.0, 0.15, 0.3)) + 0.03) * 100) / 100
# roll-up door: white ribbed curtain in a steel frame
F_DE.box(dith, DOOR_V[0], DOOR_V[1], 0.0, 0.04, Z_SILL_D - 0.02, Z_DOOR_TOP, WHITE, skip="B")
for k in range(1, 18):
    z = Z_SILL_D + (Z_DOOR_TOP - Z_SILL_D) * k / 18
    F_DE.box(dtl, DOOR_V[0] + 0.05, DOOR_V[1] - 0.05, 0.04, 0.06, z - 0.012, z + 0.012, WHITE, skip="BD")
for a in DOOR_V:
    F_DE.box(dith, a - 0.12, a + 0.12, 0.0, 0.14, Z_SILL_D - 0.05, Z_DOOR_TOP + 0.1, DOOR)
F_DE.box(dith, DOOR_V[0] - 0.12, DOOR_V[1] + 0.12, 0.0, 0.18, Z_DOOR_TOP, Z_DOOR_TOP + 0.25, DOOR)   # coil box
# apron: a wedge from the sill at the face down to the terrain (+ 0.03) at its front edge 1.7 m out, never below the
# terrain (+ 0.03) anywhere, so the step off it onto the street is a few cm
APR_A = [DOOR_V[0] - 0.3 + (DOOR_V[1] - DOOR_V[0] + 0.6) * i / 10 for i in range(11)]
APR_D = [0.0, 0.425, 0.85, 1.275, 1.7]


def apron_top(a, d):
    zf = gzbG(*F_DE.uv(a, APR_D[-1])) + 0.03
    return max(Z_SILL_D + (zf - Z_SILL_D) * d / APR_D[-1], gzbG(*F_DE.uv(a, d)) + 0.03)


_AT = [[apron_top(a, d) for d in APR_D] for a in APR_A]
_zb = min(min(r) for r in _AT) - 0.3
APRON_RISE = {"face": round(max(r[0] for r in _AT), 3),
              "front_max_riser": round(max(r[-1] - gzbG(*F_DE.uv(a, APR_D[-1])) for a, r in zip(APR_A, _AT)), 3)}
for i in range(len(APR_A) - 1):
    for j in range(len(APR_D) - 1):
        q = [F_DE.P(APR_A[i], APR_D[j], _AT[i][j]), F_DE.P(APR_A[i + 1], APR_D[j], _AT[i + 1][j]),
             F_DE.P(APR_A[i + 1], APR_D[j + 1], _AT[i + 1][j + 1]), F_DE.P(APR_A[i], APR_D[j + 1], _AT[i][j + 1])]
        dith.poly([q[0], q[1], q[2]], CONC, (0, 0, 1))
        dith.poly([q[0], q[2], q[3]], CONC, (0, 0, 1))
for j in range(len(APR_D) - 1):                # sides at both ends of the apron
    for i, sgn in ((0, -1), (len(APR_A) - 1, 1)):
        a = APR_A[i]
        dith.poly([F_DE.P(a, APR_D[j], _zb), F_DE.P(a, APR_D[j + 1], _zb), F_DE.P(a, APR_D[j + 1], _AT[i][j + 1]),
                   F_DE.P(a, APR_D[j], _AT[i][j])], CONC, VHAT * sgn)
for i in range(len(APR_A) - 1):                # front edge
    dith.poly([F_DE.P(APR_A[i], APR_D[-1], _zb), F_DE.P(APR_A[i + 1], APR_D[-1], _zb),
               F_DE.P(APR_A[i + 1], APR_D[-1], _AT[i + 1][-1]), F_DE.P(APR_A[i], APR_D[-1], _AT[i][-1])], CONC, F_DE.out)
# the cream-brick stair tower: skin on its street face and on the exposed south face over the yard
zst = F_DE.grade(2.0, 1.0)
F_DE.box(dith, V_SE - 0.06, STAIR[3] + 0.06, 0.0, 0.06, min(zst, 10.6) - 0.4, Z_STAIR, CREAM)
F_DE.box(roofs, V_SE - 0.1, STAIR[3] + 0.1, 0.0, 0.14, Z_STAIR, Z_STAIR + 0.08, STONE, skip="D")
F_DS.box(fac_O, STAIR[0], D_E, 0.0, 0.06, 9.7, Z_STAIR, CREAM)       # ends at the face: F_DE's skin wraps the corner
# stair tower: steel door onto the roof deck from the lower box (north face, v 5.4)
F_LOWN = Face("v", STAIR_LOW[3], 1, STAIR_LOW[0], STAIR_LOW[1])
zdk = surf(47.6, STAIR_LOW[3] + 1.0, 21.95) or 21.45
# door and lintel stop under the coping lip (zt - 0.25), so the two STONE faces are not coplanar (review defect 5)
F_LOWN.box(fac_O, 47.1, 48.1, 0.0, 0.05, zdk, zdk + 2.0, DOOR, skip="B")
F_LOWN.box(fac_O, 46.95, 48.25, 0.0, 0.08, zdk + 2.0, min(zdk + 2.12, Z_STAIR_LOW - 0.25), STONE)
F_STN = Face("v", STAIR[3], 1, STAIR[0], D_E)
F_STN.quad(fac_O, 50.0, 51.4, 0.02, zdk + 1.4, zdk + 2.4, LOUVRE)
for f, a0, a1, zt in ((F_STN, STAIR[0], D_E, Z_STAIR), (F_LOWN, STAIR_LOW[0], STAIR_LOW[1], Z_STAIR_LOW)):
    f.box(roofs, a0 - 0.06, a1 + 0.06, 0.0, 0.08, zt - 0.25, zt + 0.06, STONE)                    # coping lip

# alley face (u -0.3, over the covered alley roof at 12.75)
zr_W = deck(D_W)
open_levels(F_DW, v_south(D_W) + 0.3, D_N_W - 0.2, zr_W, MS["Z_PASS"] + 0.45, cols=(5.5, 11.0))
# south face exposed over the yard east of Webster Hall's rear block
zr_S = deck(46.0)
open_levels(F_DS, 43.75, STAIR[0], zr_S, F_DS.grade(46.0, 1.5) + 0.3)

# =====================================================================================================
# ROOF DECK: white stall lines along both long sides, drive arrows left out (not seen), wheel stops left out
# =====================================================================================================
STALL_W, LINE_W = 2.75, 0.10
n_lines = 0


def stripe(u, v0, v1):
    global n_lines
    pts = [(u, v0 + (v1 - v0) * t / 3) for t in range(4)]
    zs = [surf(uu, vv, 21.95) for uu, vv in pts]
    if any(z is None or z > 21.9 for z in zs):
        return
    L = [(*G(uu - LINE_W / 2, vv), z + 0.02) for (uu, vv), z in zip(pts, zs)]
    R = [(*G(uu + LINE_W / 2, vv), z + 0.02) for (uu, vv), z in zip(pts, zs)]
    for i in range(3):
        roofd.poly([L[i], R[i], R[i + 1], L[i + 1]], WHITE, (0, 0, 1))
    n_lines += 1


for k in range(17):                            # south row: v from the parapet to 5.0 (u 0.5 .. 46)
    u = 0.6 + k * STALL_W
    if u < STAIR_LOW[0] - 0.4:
        stripe(u, v_south(u) + 0.45, 5.0)
for k in range(19):                            # north row: v 11.4 to the north parapet
    u = 0.6 + k * STALL_W
    if u > D_E - 1.0:
        break
    vn = (D_N_W if u < D_N_STEP else D_N_E) - 0.4
    stripe(u, 11.4, vn)
print("STALL_LINES", n_lines)

# ------------------------------------------------------------------ objects
fac_W.obj("F_Bellefield_bays_brick_lobby", "FACADE_W")
entr.obj("F_Bellefield_entrance_canopy_steps", "FACADE_W")
fac_O.obj("F_Block_faces_deck_sides", "FACADE_O")
dith.obj("F_Dithridge_door_levels_stair", "FACADE_E")
droof.obj("F_Dithridge_roof_rail", "FACADE_E")
roofs.obj("F_Roof_copings_pads", "ROOFS")
win.obj("F_Windows_detail", "WINDOW_DETAIL", collide=False)
rails.obj("F_Rails_detail", "RAIL_DETAIL", collide=False)
dtl.obj("F_Small_parts_detail", "RAIL_DETAIL", collide=False)
roofd.obj("F_Roof_stripes_louvres_detail", "ROOF_DETAIL", collide=False)


# signs: flat panels with the real wording (src/render/text.ts draws it on the largest outward face)
def sign(name, face, a0, a1, d, z0, z1, text, m, cname):
    mb = MB()
    face.box(mb, a0, a1, d, d + 0.04, z0, z1, m, skip="")
    ob = mb.obj(name, cname, collide=False)
    ob["text"] = text
    return ob


sign("SIGN_1", F_DE, DOOR_V[0] + 0.05, DOOR_V[1] - 0.05, 0.10, Z_L2E - 0.36, Z_L2E - 0.04, "WEBSTER HALL • PARKING GARAGE •",
     SIGNC, "FACADE_E")
sign("SIGN_2", F_DE, 7.40, 8.70, 0.10, Z_DOOR_TOP + 0.08, Z_L2E - 0.40, "PERMIT PARKING ONLY", SIGNC, "FACADE_E")
sign("SIGN_3", F_DE, 4.45, 5.05, 0.06, zg_D + 1.25, zg_D + 1.85, "LEASES\nONLY", SIGNB, "FACADE_E")
sign("SIGN_4", F_BW, e0 + 0.05, e1 - 0.05, 0.25, 14.58, 14.82, "(clearance bar: illegible in Street View)", YELLOW, "FACADE_W")
sign("SIGN_5", F_BW, COLS[1] - 0.25, COLS[1] + 0.25, BEAM_D + 0.02, zg_e + 1.3, zg_e + 2.0,
     "(blue monthly-parking / leases plate, too small to read)", SIGNB, "FACADE_W")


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
print("LEVELS", json.dumps({"deck_E": round(zr_E, 2), "deck_W": round(zr_W, 2), "deck_S": round(zr_S, 2),
                            "grade_dith": round(zg_D, 2), "grade_bell_entry": round(zg_e, 2),
                            "lobby": round(Z_LOB, 2), "treads_top_demmax": TREADS, "rise": round(RISE, 3), "sill_dith": round(Z_SILL_D, 3),
                            "step_foot_ground": round(Z_FOOT, 2),
                            "roof_door": round(zdk, 2), "apron": APRON_RISE}))

# ------------------------------------------------------------------ report, verify (masked reference), save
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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref_masked.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
