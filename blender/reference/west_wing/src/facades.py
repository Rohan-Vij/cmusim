# West Wing (CMU residence hall, OSM way/27591351) facades + roofs for CMU Sim. Re-runnable:
#   blender -b blender/west_wing.blend --python blender/reference/west_wing/src/facades.py
# 1. re-execs massing.py with INSET = 0.30 (masonry cores 0.30 m behind the measured lines; no verify / save),
# 2. rebuilds every other child collection of WEST_WING (facades, roofs, trim detail), 3. box UVs,
# 4. lidar check, save.
#
# Imagery (reference only, nothing saved):
#   Street View Nov 2017, S walk pano at (u 447.2, v -151.8): headings 16 (head-on), 60, 290, 332; W wing S end pano
#   (u ~428, v -156); E gap panos Nov 2017 (u ~481, v -140, h 286) and Jun 2013 (u ~482, v -118, h 220), SE corner
#   Jun 2013 (u ~472, v -157). Google Maps 3D obliques from the S (u 450, v -240), N (u 450, v -40), W (u 375).
#   - Pale cream-buff brick everywhere, the attic storey included (brick, not metal), cast-stone trim:
#     a plinth, a belt course over the tall ground floor, a string course that is also the 4th-floor sill line,
#     the cornice at the ledge (30.5) and a coping on the attic.
#   - Main bar S and N faces: 9 bays (window pitch 3.89 m, first/last 2.14 m from the end projections; 3D S view).
#     Ground floor: tall white French windows (2 leaves, 3 panes each + transom) between brick pilasters;
#     the centre bay is the entrance (door pair + transom). Floors 2-4: one white window per bay (centre mullion,
#     transom), cast-stone sill and flat head; the centre bay is a triple (window + two narrow sidelights).
#     Attic: one wide 3-lite window per bay.
#   - Tall glazed stair bays (white mullion grid, narrow/wide/wide/narrow) project from the belt course to the cornice
#     on the W wing S end, N gable end and W face and on the E end S face, and to just under the eave on the
#     E pavilion N face. Each stands over a glazed entrance door with wall lamps (S walk and E gap panos).
#   - W wing W face: 3 windows each side of the central bay; court (E) face 3 windows.
#   - E end E face (gap to Resnik House): a door pair and a single door, two window columns.
#     Low brick screen walls with cast-stone caps (top 21.4 = the lidar strips) run E from the SE corner and
#     along the E pavilion's E face.
#   - E pavilion: hip roof with a projecting eave fascia (Jun 2013 pano); the W wing has a grey metal gable roof
#     between cast-stone-coped gable ends.
# Levels: grade 16.85 (flat, DEM). Belt 21.2-21.6, floors 2-4 at 3.03 m, string 28.10-28.30, cornice 30.15-30.55,
#   attic windows 31.00-32.55, coping 33.10-33.32 (membrane 33.21), pavilion eave 34.505 (massing / NOTES.md).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, th = -16.1 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the measured line.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "west_wing", "WEST_WING"
SRC = ROOT + "/blender/reference/west_wing/src/"
CORE = 0.30

MS = {"__name__": "__v__", "INSET": CORE}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing with inset cores (no verify / save)
G = MS["G"]
z_ww_w, z_ww_e, ridge_u = MS["z_ww_w"], MS["z_ww_e"], MS["ridge_u"]
WW_W, WW_E, WW_S, WW_N = (MS[k] for k in ("WW_W", "WW_E", "WW_S", "WW_N"))
MN_S, MN_N = MS["MN_S"], MS["MN_N"]
EE_W, EE_E, EE_S = MS["EE_W"], MS["EE_E"], MS["EE_S"]
L_WW_W, L_WW_E, L_WW_S, L_WW_N = (MS[k] for k in ("L_WW_W", "L_WW_E", "L_WW_S", "L_WW_N"))
L_MN_S, L_MN_N = MS["L_MN_S"], MS["L_MN_N"]
L_EE_W, L_EE_S, L_EE_E = MS["L_EE_W"], MS["L_EE_S"], MS["L_EE_E"]
EP_W, EP_E, EP_S, EP_N, EP_EAVE = (MS[k] for k in ("EP_W", "EP_E", "EP_S", "EP_N", "EP_EAVE"))
Z_FLAT = MS["Z_FLAT"]

ZG = 16.85                                       # grade (flat all round)
ZSK = ZG - 0.50                                  # skin bottom (below grade)
PLINTH = (ZSK, 17.30, 0.06)                      # cast-stone water table (z0, z1, projection)
BELT = (21.20, 21.60, 0.12)
STRING = (28.10, 28.30, 0.05)
CORN1, CORN2 = (30.15, 30.32, 0.10), (30.32, 30.55, 0.22)
ZCB = 30.15                                      # cornice bottom = body skin top
R1 = (17.35, 20.30)                              # ground floor French windows / doors (head)
R2, R3, R4 = (22.30, 23.90), (25.33, 26.93), (28.31, 29.80)   # R4 1 cm over the string top (no coplanar strip)
RA = (31.00, 32.55)                              # attic row
Z_COP = (33.10, 33.32)                           # attic coping
W_GL, W_FR = -0.20, -0.14                        # glass plane / frame front behind the wall face
W_IN = -0.25                                     # reveal depth
BRICK, STONE, GLASS, WHITE = "MAT_BuffBrick", "MAT_CastStone", "MAT_Glass", "MAT_WhiteSteel"
METAL, ROOFM = "MAT_MetalPanel", "MAT_MetalRoof"

BAY_FR = (0.0, 0.33, 0.67, 1.0)                  # review: 3 glazed columns between glazed returns
BAY_U = [433.64 + 3.89 * k for k in range(9)]   # main bar S + N bays (3D S view), centre = BAY_U[4] = 449.2
WWV = -131.17                                    # W wing W face centre (its glazed bay)
WW_WIN_V = [WWV + d for d in (-11.2, -7.4, -3.6, 3.6, 7.4, 11.2)]
WW_CT = 427.75                                   # W wing centre line (S / N bays)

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


# ------------------------------------------------------------------ materials (7 in all: pack budget 8 meshes)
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


mat(BRICK, (0.80, 0.72, 0.56), 0.85)                       # pale cream-buff brick (as Baker / Doherty)
mat(STONE, (0.80, 0.77, 0.69), 0.85)                       # cast-stone belts, sills, heads, copings (shared colour)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)      # dark reflective glazing (shared name)
mat(WHITE, (0.86, 0.86, 0.84), 0.4, 0.1)                   # white window / door frames, bay mullions (shared name)
assert all(n in bpy.data.materials for n in (METAL, ROOFM, "MAT_RoofMembrane"))   # from massing.py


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

    def face(s, pts, nrm, m):
        P = [V(*p) for p in pts]
        N = V(*nrm)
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

    def slope_bar(s, s0, z0, s1, z1, h, w0, w1, m):
        """a bar of height h along the line (s0,z0)->(s1,z1) (gable rake coping), w0..w1 deep"""
        A, B = (s0, z0), (s1, z1)
        s.face([(A[0], w1, A[1]), (B[0], w1, B[1]), (B[0], w1, B[1] + h), (A[0], w1, A[1] + h)], (0, 1, 0), m)
        s.face([(A[0], w0, A[1]), (B[0], w0, B[1]), (B[0], w0, B[1] + h), (A[0], w0, A[1] + h)], (0, -1, 0), m)
        dz, ds = z1 - z0, s1 - s0
        s.face([(A[0], w0, A[1] + h), (B[0], w0, B[1] + h), (B[0], w1, B[1] + h), (A[0], w1, A[1] + h)], (-dz, 0, ds), m)
        s.face([(A[0], w0, A[1]), (B[0], w0, B[1]), (B[0], w1, B[1]), (A[0], w1, A[1])], (dz, 0, -ds), m)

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

    def __init__(s, name, a, b, side):
        s.name, s.side, s.a, s.b = name, side, a, b
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.ax = 0 if abs(b[0] - a[0]) > abs(b[1] - a[1]) else 1       # grid axis along the wall (0 = u, 1 = v)
        s.sg = 1.0 if b[s.ax] > a[s.ax] else -1.0
        s.mb, s.db = MB(), MB()          # facade, non-colliding detail
        s.holes = []

    def s(s, c):
        """s of the grid coordinate c (u for walls along u, v for walls along v)"""
        return (c - s.a[s.ax]) * s.sg

    def span(s, c, width):
        x = s.s(c)
        return x - width / 2, x + width / 2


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


def emit(wall):
    side = wall.side
    for mb, cname, suf in ((wall.mb, side if side == "ROOFS" else f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ elements
def skin(mb, s0, s1, z0, z1, holes, m, w_out=0.0, w_in=W_IN):
    """Flat skin face at w_out with rectangular holes (s0,s1,za,zb[,w_in]); each hole gets reveals back to w_in."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            H.append((a, b, za, zb, h[4] if len(h) > 4 else w_in))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb, wi) in H:
        if wi is None:
            continue
        mb.rect_s(a, wi, w_out, za, zb, 1, m)
        mb.rect_s(b, wi, w_out, za, zb, -1, m)
        mb.rect_z(a, b, wi, w_out, zb, -1, m)
        mb.rect_z(a, b, wi, w_out, za, 1, m)


def frame(w, a, b, z0, z1, mulls=(), trans=(), fw=0.06):
    """white frame in an opening: perimeter, vertical mullions at fractions, transoms at z"""
    d0, d1 = W_GL, W_FR
    w.db.box(a, b, d0, d1, z1 - fw, z1, WHITE, "FD")
    w.db.box(a, b, d0, d1, z0, z0 + fw, WHITE, "FT")
    w.db.box(a, a + fw, d0, d1, z0 + fw, z1 - fw, WHITE, "FR")
    w.db.box(b - fw, b, d0, d1, z0 + fw, z1 - fw, WHITE, "FL")
    for f in mulls:
        x = a + (b - a) * f
        w.db.box(x - 0.035, x + 0.035, d0, d1, z0 + fw, z1 - fw, WHITE, "FLR")
    for z in trans:
        w.db.box(a + fw, b - fw, d0, d1, z - 0.035, z + 0.035, WHITE, "FTD")


def window(w, c, width, row, mulls=(0.5,), trans_f=(0.68,), sill=True, head=True, trans_z=()):
    """punched window: opening + reveals, dark glass, white frame, cast-stone sill and flat head"""
    a, b = w.span(c, width)
    z0, z1 = row
    w.holes.append((a, b, z0, z1))
    w.mb.rect_w(a, b, z0, z1, W_GL, 1, GLASS)
    frame(w, a, b, z0, z1, mulls, [z0 + (z1 - z0) * f for f in trans_f] + list(trans_z))
    if sill:      # sills / heads start at the wall face (w 0) so they don't share planes with the reveals
        w.mb.box(a - 0.08, b + 0.08, 0.0, 0.06, z0 - 0.09, z0, STONE, "FTDLR")
    if head:
        w.mb.box(a - 0.12, b + 0.12, 0.0, 0.03, z1, z1 + 0.22, STONE, "FTDLR")


def french(w, c):
    """ground-floor French window: 2 leaves x 3 panes + transom, on the plinth, cast-stone head"""
    z0, z1 = R1
    zt = 19.55
    window(w, c, 1.55, R1, mulls=(0.5,), trans_f=(), sill=False, trans_z=(zt, z0 + (zt - z0) / 3, z0 + 2 * (zt - z0) / 3))


def upper(w, c, rows=(R2, R3, R4), triple=False, string_sill=True, width=1.15, mulls=(0.5,)):
    for row in rows:
        sill = not (string_sill and row is R4)          # the string course is the 4th-floor sill
        window(w, c, width, row, mulls=mulls, sill=sill)
        if triple:
            for d in (-1.08, 1.08):
                window(w, c + d * w.sg, 0.42, row, mulls=(), sill=sill, head=False)


def attic_win(w, c, width=2.0, lites=3):
    window(w, c, width, RA, mulls=[k / lites for k in range(1, lites)], trans_f=(), head=False)


def lamp(w, s, z):
    w.db.box(s - 0.09, s + 0.09, 0.0, 0.10, z - 0.20, z + 0.12, METAL, "FTDLR")    # wall sconce
    w.db.box(s - 0.12, s + 0.12, 0.10, 0.22, z - 0.05, z + 0.30, METAL, "FTDLR")


def door(w, c, width=1.75, z1=R1[1], lamps=True, pair=True, z0=ZG, surround=True):
    """glazed entrance: door pair (or single) + transom, at grade. z0 = threshold (local DEM + 0.02 where the
    DEM is above ZG). surround=False: plain opening with a thin 0.20 m head (no cast-stone jambs)."""
    a, b = w.span(c, width)
    w.holes.append((a, b, ZSK, z1))
    w.mb.rect_w(a, b, z0, z1, W_GL, 1, GLASS)
    w.mb.rect_z(a, b, W_IN, 0.0, z0, 1, STONE)                                   # threshold
    w.mb.rect_w(a, b, ZSK, z0, 0.0, 1, STONE)                                    # threshold riser (below grade)
    zt = z1 - 0.60
    frame(w, a, b, z0, z1, (0.5,) if pair else (), (zt,), fw=0.08)
    w.db.box(a + 0.1, b - 0.1, W_FR, W_FR + 0.03, z0 + 0.95, z0 + 1.05, WHITE, "FTDLR")   # push bar
    if surround:
        w.mb.box(a - 0.30, b + 0.30, 0.0, 0.08, z1, z1 + 0.40, STONE, "FTDLR")           # head / lintel
        for x0, x1 in ((a - 0.30, a), (b, b + 0.30)):
            w.mb.box(x0, x1, 0.0, 0.05, ZSK, z1, STONE, "FTLR")                            # jambs
    else:
        w.mb.box(a - 0.05, b + 0.05, 0.0, 0.04, z1, z1 + 0.20, STONE, "FTDLR")           # thin head
    if lamps:
        lamp(w, a - 0.65, 19.30)
        lamp(w, b + 0.65, 19.30)


def glazed_bay(w, c0, c1, P, zb, zt, cap=0.40, door_below=True, back=0.0, fr=(0.0, 0.17, 0.5, 0.83, 1.0), door_z0=ZG):
    """tall projecting stair bay: glass front + returns, white mullion grid, corbel base, cast-stone cap.
    back > 0: the bay runs past the cornice (zt above ZCB) to an attic face set back by `back`; the returns and
    the cap reach back to that face above ZCB, and the body cornice is cut at the bay (see cornice_cut)."""
    a, b = sorted((w.s(c0), w.s(c1)))
    mb, db = w.mb, w.db
    mb.rect_w(a, b, zb, zt, P, 1, GLASS)
    mb.rect_s(a, 0.0, P, zb, zt, -1, GLASS)
    mb.rect_s(b, 0.0, P, zb, zt, 1, GLASS)
    if back > 0:
        mb.rect_s(a, -back, 0.0, ZCB, zt, -1, GLASS)
        mb.rect_s(b, -back, 0.0, ZCB, zt, 1, GLASS)
        w.bay_cut = (a, b)
    for f in fr:
        x = a + (b - a) * f
        db.box(x - 0.05, x + 0.05, P - 0.02, P + 0.06, zb, zt, WHITE, "FLR")
    n = max(1, int(round((zt - zb) / 0.95)))
    for k in range(1, n):
        z = zb + (zt - zb) * k / n
        db.box(a, b, P - 0.02, P + 0.05, z - 0.04, z + 0.04, WHITE, "FTD")
        db.box(a - 0.05, a, 0.0, P, z - 0.04, z + 0.04, WHITE, "LTD")
        db.box(b, b + 0.05, 0.0, P, z - 0.04, z + 0.04, WHITE, "RTD")
    for x0, x1 in ((a - 0.06, a), (b, b + 0.06)):
        db.box(x0, x1, 0.0, P * 0.5, zb, zt, WHITE, "LR")                           # return mullions
    mb.box(a - 0.12, b + 0.12, 0.0, P + 0.10, zb - 0.38, zb, STONE)                 # corbelled base on the belt
    mb.box(a - 0.12, b + 0.12, -back, P + 0.12, zt, zt + cap, STONE, "FTDLR" if back > 0 else "FBTDLR")   # cap
    if door_below:
        door(w, (c0 + c1) / 2, 1.75, z0=door_z0)


def bands(w, s0, s1, items, ext=None):
    """horizontal cast-stone bands across the wall (extended by their projection at both ends to close corners)"""
    for z0, z1, p in items:
        e = p if ext is None else ext
        w.mb.box(s0 - e, s1 + e, -0.05, p, z0, z1, STONE, "FTDLR")


def cornice(w, s0=0.0, s1=None):
    s1 = w.L if s1 is None else s1
    cut = getattr(w, "bay_cut", None)
    if cut and s0 < cut[0] < cut[1] < s1:        # the cornice dies into the sides of a glazed bay
        _cornice_part(w, s0, cut[0], e1=0.0)
        _cornice_part(w, cut[1], s1, e0=0.0)
    else:
        _cornice_part(w, s0, s1)


def _cornice_part(w, s0, s1, e0=None, e1=None):
    for (z0, z1, p), wb in ((CORN1, -0.05), (CORN2, -CORE - 0.02)):
        w.mb.box(s0 - (p if e0 is None else e0), s1 + (p if e1 is None else e1), wb, p, z0, z1, STONE, "FTDLR")


def coping(w, s0=0.0, s1=None, z=Z_COP):
    s1 = w.L if s1 is None else s1
    w.mb.box(s0 - 0.06, s1 + 0.06, -CORE - 0.02, 0.06, z[0], z[1], STONE, "FTDLR")


def pilasters(w, cs, width=0.55, p=0.10):
    for c in cs:
        a, b = w.span(c, width)
        a, b = max(a, 0.05), min(b, w.L - 0.05)
        w.mb.box(a, b, 0.0, p, PLINTH[1], BELT[0], BRICK, "FLR")


def body_wall(name, a, b, side, z1=ZCB, base_bands=True, corn=True):
    w = Wall(name, a, b, side)
    w.z1 = z1
    w.base_bands = base_bands
    w.corn = corn
    return w


def finish_body(w):
    skin(w.mb, 0.0, w.L, ZSK, w.z1, w.holes, BRICK)
    if w.base_bands:
        bands(w, 0.0, w.L, [PLINTH, BELT, STRING])
    if w.corn:
        cornice(w)
    emit(w)


def finish_attic(w, z0=30.45, z1=Z_COP[0], cop=True):
    skin(w.mb, 0.0, w.L, z0, z1, w.holes, BRICK)
    if cop:
        coping(w)
    emit(w)


# ================================================================== BODY (ledge lines, grade -> cornice)
# ---- main bar S (S walk): 9 bays, centre entrance + triple windows
w = body_wall("Main_S", (L_WW_E - 0.65, L_MN_S), (L_EE_W, L_MN_S), "S")
for k, u in enumerate(BAY_U):
    if k == 4:
        door(w, u, 1.75, z0=17.01, surround=False, lamps=False)     # review: plain opening, DEM 16.99
        upper(w, u, triple=True)
    else:
        french(w, u)
        upper(w, u)
pilasters(w, [u + 3.89 / 2 for u in BAY_U[:-1]] + [BAY_U[0] - 1.6, BAY_U[-1] + 1.6])
finish_body(w)

# ---- main bar N (court, behind the trees): same bay grid (3D N view: 9 attic windows, centre triple)
w = body_wall("Main_N", (EP_W, L_MN_N), (L_WW_E, L_MN_N), "N")
for k, u in enumerate(BAY_U):
    if k == 4:
        door(w, u, 1.75, surround=False, lamps=False)
        upper(w, u, triple=True)
    else:
        french(w, u)
        upper(w, u)
pilasters(w, [u + 3.89 / 2 for u in BAY_U] + [BAY_U[0] - 1.2])
finish_body(w)

# ---- W wing S end (bulges 1.06 m past the main S face): glazed bay over the SW entrance
w = body_wall("WWing_S", (L_WW_W, L_WW_S), (L_WW_E - 0.65, L_WW_S), "S")
glazed_bay(w, WW_CT - 1.10, WW_CT + 1.10, 0.80, BELT[1], RA[1], back=WW_S - L_WW_S, fr=BAY_FR, door_z0=16.90)
finish_body(w)
w = body_wall("WWing_S_ret", (L_WW_E - 0.65, L_WW_S), (L_WW_E - 0.65, L_MN_S), "E")
finish_body(w)

# ---- W wing W face: 3 windows each side of the central glazed bay
w = body_wall("WWing_W", (L_WW_W, L_WW_N), (L_WW_W, L_WW_S), "W")
# ground floor: ordinary 2-leaf windows with sills ~1.6 m up over a brick dado; centre: a triple window over a
# blank light panel, no door (Jun 2013 pano); a brick planter wall runs along the face (planter() below)
for v in WW_WIN_V:
    window(w, v, 1.15, (18.55, 20.30))
    upper(w, v)
window(w, WWV, 1.15, (18.55, 20.30))
for d in (-1.08, 1.08):
    window(w, WWV + d * w.sg, 0.42, (18.55, 20.30), mulls=(), head=False)
pa, pb = w.span(WWV, 1.20)
w.db.box(pa, pb, 0.0, 0.03, 17.00, 18.45, WHITE, "FTDLR")                       # light panel under the triple
glazed_bay(w, WWV - 1.25, WWV + 1.25, 0.90, BELT[1], RA[1], back=WW_W - L_WW_W, fr=BAY_FR, door_below=False)
finish_body(w)

# ---- W wing N gable end (stadium side): glazed bay
w = body_wall("WWing_N", (L_WW_E, L_WW_N), (L_WW_W, L_WW_N), "N")
glazed_bay(w, WW_CT - 1.10, WW_CT + 1.10, 0.90, BELT[1], RA[1], back=L_WW_N - WW_N, fr=BAY_FR)
finish_body(w)

# ---- W wing E face (court): 3 window columns, aligned with the W face
w = body_wall("WWing_E", (L_WW_E, L_MN_N), (L_WW_E, L_WW_N), "E")
for v in WW_WIN_V[3:]:
    french(w, v)
    upper(w, v)
finish_body(w)

# ---- E end S (bulges 1.07 m past the main S face): glazed bay over the SE entrance
w = body_wall("EEnd_S", (L_EE_W, L_EE_S), (L_EE_E, L_EE_S), "S")
glazed_bay(w, 469.95, 472.25, 0.85, BELT[1], RA[1], back=EE_S - L_EE_S, fr=BAY_FR, door_z0=16.92)
finish_body(w)
w = body_wall("EEnd_W_ret", (L_EE_W, L_MN_S), (L_EE_W, L_EE_S), "W")
finish_body(w)

# ---- E end E face (gap to Resnik House): door pair + single door, two window columns
w = body_wall("EEnd_E", (L_EE_E, L_EE_S), (L_EE_E, EP_S), "E")
# (Nov 2017 gap pano: door pair with a narrow window column over it, single door to its N, then a normal column)
door(w, -144.20, 1.65, lamps=False, z0=16.94, surround=False)       # thresholds on the local DEM (16.92 / 16.98)
door(w, -141.90, 1.55, lamps=False, z0=17.00, surround=False)       # review: a 2-leaf French door, not a single
lamp(w, w.s(-143.02), 19.30)                                        # one lamp between the doors
for v, wd in ((-144.20, 0.70), (-140.40, 1.15)):
    for row in (R2, R3, R4):
        window(w, v, wd, row, mulls=(0.5,) if wd > 1 else (), sill=row is not R4)
finish_body(w)

# ================================================================== E PAVILION (eave line, grade -> eave)
ZPT = EP_EAVE - 0.25                       # pavilion skin top (under the eave fascia)
PAV_BANDS = [PLINTH, BELT, STRING, CORN1, (33.40, 33.62, 0.08)]     # + a frieze band under the eave


def finish_pav(w, z0=ZSK, s0=0.0, s1=None, bands_from=0):
    s1 = w.L if s1 is None else s1
    skin(w.mb, s0, s1, z0, ZPT, w.holes, BRICK)
    bands(w, s0, s1, [b for b in PAV_BANDS if b[0] >= z0 - 1e-6][bands_from:])
    w.mb.box(s0 - 0.35, s1 + 0.35, -CORE - 0.02, 0.35, ZPT, EP_EAVE + 0.03, STONE, "FTDLR")   # eave fascia + soffit
    emit(w)


w = Wall("Pav_S_proj", (L_EE_E, EP_S), (EP_E, EP_S), "S")             # projects 1.63 m E of the E end face
finish_pav(w)
w = Wall("Pav_S_upper", (EP_W, EP_S), (L_EE_E, EP_S), "S")            # over the E attic roof
finish_pav(w, z0=Z_COP[0] - 0.05)
w = Wall("Pav_E", (EP_E, EP_S), (EP_E, EP_N), "E")
for v in (-135.40, -130.60):
    upper(w, v, width=0.80, mulls=())                  # review: ~0.8 m wide, no mullion
    attic_win(w, v, 0.80, 1)
finish_pav(w)
w = Wall("Pav_N", (EP_E, EP_N), (EP_W, EP_N), "N")
glazed_bay(w, 471.90, 475.40, 1.00, BELT[1], 33.35, cap=0.30)
finish_pav(w)
w = Wall("Pav_W_court", (EP_W, EP_N), (EP_W, L_MN_N), "W")
french(w, -128.20)
upper(w, -128.20)
attic_win(w, -128.20, 1.15, 2)
finish_pav(w)
w = Wall("Pav_W_upper", (EP_W, L_MN_N), (EP_W, EP_S), "W")           # over the main attic roof
finish_pav(w, z0=Z_COP[0] - 0.05)

# ================================================================== ATTIC STOREY (attic lines, 30.45 -> coping)
w = Wall("Attic_S", (WW_E, MN_S), (EE_W, MN_S), "S")
for u in BAY_U:
    attic_win(w, u)
finish_attic(w)
w = Wall("Attic_N", (EP_W, MN_N), (WW_E, MN_N), "N")
for u in BAY_U:
    attic_win(w, u)
finish_attic(w)
w = Wall("AtticE_S", (EE_W, EE_S), (EE_E, EE_S), "S")
finish_attic(w)
w = Wall("AtticE_W", (EE_W, MN_S), (EE_W, EE_S), "W")
finish_attic(w)
w = Wall("AtticE_E", (EE_E, EE_S), (EE_E, EP_S), "E")
for v, wd in ((-144.20, 0.70), (-140.40, 1.15)):
    attic_win(w, v, wd, 2 if wd > 1 else 1)
finish_attic(w)

# ---- W wing attic: eaves on W / E, cast-stone-coped gables on S / N (gable roof: massing planes)
ZE_W = z_ww_w(WW_W, (WW_S + WW_N) / 2)
ZE_E = z_ww_e(WW_E, (WW_S + WW_N) / 2)
w = Wall("AtticWW_W", (WW_W, WW_N), (WW_W, WW_S), "W")
for v in WW_WIN_V:
    attic_win(w, v, 1.15, 2)
finish_attic(w, z1=ZE_W - 0.02, cop=False)
w = Wall("AtticWW_E_court", (WW_E, MN_N), (WW_E, WW_N), "E")
for v in WW_WIN_V[3:]:
    attic_win(w, v, 1.15, 2)
finish_attic(w, z1=ZE_E - 0.02, cop=False)
w = Wall("AtticWW_E_south", (WW_E, WW_S), (WW_E, MN_S), "E")
finish_attic(w, z1=ZE_E - 0.02, cop=False)


def gable(name, a, b, side, vline):
    w = Wall(name, a, b, side)
    ua, ub = a[0], b[0]
    ur = ridge_u(vline)
    za, zb, zr = (z_ww_w(ua, vline) if ua < ur else z_ww_e(ua, vline)), \
                 (z_ww_w(ub, vline) if ub < ur else z_ww_e(ub, vline)), z_ww_w(ur, vline)
    sa, sb, sr = 0.0, w.L, w.s(ur)
    ze = min(za, zb) - 0.05
    skin(w.mb, 0.0, w.L, 30.45, ze, w.holes, BRICK)
    w.mb.face([(sa, 0.0, ze), (sb, 0.0, ze), (sb, 0.0, zb), (sr, 0.0, zr), (sa, 0.0, za)], (0, 1, 0), BRICK)
    for (s0, z0, s1, z1) in ((sa - 0.08, za - 0.02, sr, zr), (sr, zr, sb + 0.08, zb - 0.02)):
        w.mb.slope_bar(s0, z0 + 0.06, s1, z1 + 0.06, 0.24, -CORE - 0.4, 0.08, STONE)      # raking coping
    emit(w)


gable("AtticWW_S", (WW_W, WW_S), (WW_E, WW_S), "S", WW_S)
gable("AtticWW_N", (WW_E, WW_N), (WW_W, WW_N), "N", WW_N)

# ================================================================== LOW SCREEN WALLS in the E gap (lidar tops 21.4)
w = Wall("Screen_SE", (L_EE_E, L_EE_S), (478.60, L_EE_S), "E")     # along the S line, E of the SE corner
w.mb.box(0.0, w.L, -0.60, 0.0, ZSK, 21.25, BRICK, "FBR")            # starts at the E end E face (s 0)
w.mb.box(w.L - 1.05, w.L, -1.75, 0.0, ZSK, 21.25, BRICK, "FBLR")   # end pier toward Resnik House
w.mb.box(0.0, w.L - 1.05, -0.65, 0.05, 21.25, 21.42, STONE, "FBTDLR")
w.mb.box(w.L - 1.10, w.L + 0.05, -1.80, 0.05, 21.25, 21.45, STONE, "FBTDLR")
emit(w)


def chain(mb, outer, inner, z0, z1, m, top=True, bottom=False):
    """A wall along a polyline: outer[i] / inner[i] are matched (s, w) points of its two faces; z0 is a number or
    one value per segment (a raised bottom = an opening: soffit + jamb faces are added)."""
    n = len(outer) - 1
    zz = [z0] * n if isinstance(z0, (int, float)) else list(z0)
    for i in range(n):
        O0, O1, I0, I1 = outer[i], outer[i + 1], inner[i], inner[i + 1]
        zb = zz[i]
        om = ((O0[0] + O1[0]) / 2, (O0[1] + O1[1]) / 2)
        im = ((I0[0] + I1[0]) / 2, (I0[1] + I1[1]) / 2)
        out = (om[0] - im[0], om[1] - im[1], 0)
        mb.face([(O0[0], O0[1], zb), (O1[0], O1[1], zb), (O1[0], O1[1], z1), (O0[0], O0[1], z1)], out, m)
        mb.face([(I0[0], I0[1], zb), (I1[0], I1[1], zb), (I1[0], I1[1], z1), (I0[0], I0[1], z1)], (-out[0], -out[1], 0), m)
        q = [O0, O1, I1, I0]
        if top:
            mb.face([(x, y, z1) for x, y in q], (0, 0, 1), m)
        if bottom or zb > min(zz) + 1e-6:
            mb.face([(x, y, zb) for x, y in q], (0, 0, -1), m)
        k = i + 1                          # a step in the bottom at the next cross-section = a jamb face
        if k < n and abs(zz[k] - zb) > 1e-6:
            lo, hi = sorted((zb, zz[k]))
            d = (O1[0] - O0[0], O1[1] - O0[1], 0)
            nrm = d if zz[k] > zb else (-d[0], -d[1], 0)
            P, Q = outer[k], inner[k]
            mb.face([(P[0], P[1], lo), (Q[0], Q[1], lo), (Q[0], Q[1], hi), (P[0], P[1], hi)], nrm, m)


# ---- W wing W face planter (review defect 1, Jun 2013 pano): a 0.30 m brick wall ~1.5 m out along the whole face,
# swelling into a half-round planter (r 1.75) at the centre; cast-stone base and cap; returns to the face at both ends.
w = Wall("WWing_W_planter", (L_WW_W, L_WW_N), (L_WW_W, L_WW_S), "W")
PS0, PS1, PSC = w.s(-117.0), w.s(-145.6), w.s(WWV)


def planter_line(wl, r, s0, s1, n=12):
    ds = math.sqrt(r * r - wl * wl)
    a0, a1 = math.pi - math.asin(wl / r), math.asin(wl / r)
    pts = [(s0, 0.0), (s0, wl)]
    pts += [(PSC + r * math.cos(a0 + (a1 - a0) * k / n), r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    pts += [(s1, wl), (s1, 0.0)]
    return pts


PT, PWL, PR = 0.30, 1.50, 1.75
for (z0, z1, d, m, tp, bt) in ((ZG - 0.35, 17.10, 0.03, STONE, True, False),
                               (17.10, 18.05, 0.0, BRICK, False, False),
                               (18.05, 18.15, 0.05, STONE, True, True)):
    o = planter_line(PWL + d, PR + d, PS0 - d, PS1 + d)
    i_ = planter_line(PWL - PT - d, PR - PT - d, PS0 + PT + d, PS1 - PT - d)
    chain(w.mb, o, i_, z0, z1, m, top=tp, bottom=bt)
emit(w)

# ---- E gap wing wall (review defect 2, Nov 2017 panos + lidar hag 3-4.6 at u 478-479): a curved freestanding
# 0.35 m brick wall from the pavilion E face (u 477.0, v -136.2) bowing out to u 479.2 at v -132 and back to the
# face at v -127.8, with a 1.0 x 2.3 m door at v -130.5 between two lamps; cast-stone cap 21.25-21.42.
w = Wall("Screen_E", (0.0, 0.0), (1.0, 0.0), "E")              # grid frame: s = u, w = -v
SC_H, SC_C = 2.2, 4.2
SC_R = (SC_C ** 2 + SC_H ** 2) / (2 * SC_H)
SC_U, SC_V = 479.2 - SC_R, -132.0
SC_T = 0.35
D_V0, D_V1, D_TOP = -131.0, -130.0, ZG + 2.30


def arc_pts(r, ts):
    """points on the circle of radius r (centre SC_U, SC_V) that meets the face u = EP_E, at fractions ts S -> N"""
    ph = math.acos((EP_E - SC_U) / r)
    return [(SC_U + r * math.cos(-ph + 2 * ph * t), -(SC_V + r * math.sin(-ph + 2 * ph * t))) for t in ts]


ph_o = math.acos((EP_E - SC_U) / SC_R)
t_door = [(math.asin((v - SC_V) / SC_R) + ph_o) / (2 * ph_o) for v in (D_V0, D_V1)]
TS = sorted([k / 12 for k in range(13) if min(abs(k / 12 - t) for t in t_door) > 0.02] + t_door)
mid = [(a + b) / 2 for a, b in zip(TS, TS[1:])]
zb = [D_TOP if t_door[0] < m_ < t_door[1] else ZSK for m_ in mid]
chain(w.mb, arc_pts(SC_R, TS), arc_pts(SC_R - SC_T, TS), zb, 21.25, BRICK, top=False)
chain(w.mb, arc_pts(SC_R + 0.05, TS), arc_pts(SC_R - SC_T - 0.05, TS), 21.25, 21.42, STONE, top=True, bottom=True)
dts = [t for t in TS if t_door[0] - 1e-9 <= t <= t_door[1] + 1e-9]
chain(w.mb, arc_pts(SC_R - SC_T / 2 + 0.025, dts), arc_pts(SC_R - SC_T / 2 - 0.025, dts), ZG, D_TOP, METAL)   # door leaf
emit(w)
for k, v in enumerate((D_V0 - 0.35, D_V1 + 0.35)):        # wall lamps either side of the door (tangent frames)
    (ua, wa), (ub, wb) = arc_pts(SC_R, [(math.asin((vv - SC_V) / SC_R) + ph_o) / (2 * ph_o) for vv in (v - 0.2, v + 0.2)])
    lw = Wall(f"Screen_E_lamp{k}", (ua, -wa), (ub, -wb), "E")
    lamp(lw, lw.L / 2, 18.85)
    emit(lw)

# ---- pavilion E face: round brick half-column (d 1.0) from the wing-wall top to under the frieze, cast-stone
# capital (review defect 2, Nov 2017 panos)
w = Wall("Pav_E_column", (EP_E, EP_S), (EP_E, EP_N), "E")
csc, cr, NC = w.s(-133.0), 0.50, 10
cpts = [(csc - cr * math.cos(math.pi * k / NC), cr * math.sin(math.pi * k / NC)) for k in range(NC + 1)]
for (p, q) in zip(cpts, cpts[1:]):
    mm = ((p[0] + q[0]) / 2 - csc, (p[1] + q[1]) / 2, 0)
    w.mb.face([(p[0], p[1], 21.42), (q[0], q[1], 21.42), (q[0], q[1], 33.00), (p[0], p[1], 33.00)], mm, BRICK)
w.mb.box(csc - 0.55, csc + 0.55, 0.0, 0.60, 21.20, 21.42, STONE, "FTDLR")      # corbelled base
w.mb.box(csc - 0.60, csc + 0.60, 0.0, 0.70, 33.00, 33.40, STONE, "FTDLR")      # capital
emit(w)

# ================================================================== ROOFS
rf = Wall("Roofs", (0.0, 0.0), (1.0, 0.0), "ROOFS")          # grid frame: s = u, w = -v


def gpt(u, v, z):
    return (u, -v, z)


# W wing gable roof: standing-seam grey metal laid 0.04 over the massing planes, 0.25 m eave overhang W / E,
# flush with the coped gables N / S, with an eave fascia
OV, T = 0.25, 0.04
vs, vn = WW_S, WW_N
ur_s, ur_n = ridge_u(vs), ridge_u(vn)
uw, ue = WW_W - OV, WW_E + OV
for (u0, u1, f, nrm) in ((uw, None, z_ww_w, (-0.27, 0, 1)), (None, ue, z_ww_e, (0.25, 0, 1))):
    if u1 is None:
        q = [gpt(uw, vs, f(uw, vs) + T), gpt(ur_s, vs, f(ur_s, vs) + T), gpt(ur_n, vn, f(ur_n, vn) + T), gpt(uw, vn, f(uw, vn) + T)]
    else:
        q = [gpt(ur_s, vs, f(ur_s, vs) + T), gpt(ue, vs, f(ue, vs) + T), gpt(ue, vn, f(ue, vn) + T), gpt(ur_n, vn, f(ur_n, vn) + T)]
    rf.mb.face(q, nrm, ROOFM)
for uu, f, sg in ((uw, z_ww_w, -1), (ue, z_ww_e, 1)):
    za, zb = f(uu, vs) + T, f(uu, vn) + T
    rf.mb.face([gpt(uu, vs, za - 0.22), gpt(uu, vn, zb - 0.22), gpt(uu, vn, zb), gpt(uu, vs, za)], (sg, 0, 0), ROOFM)  # fascia
    uin = WW_W - 0.02 if sg < 0 else WW_E + 0.02
    zia, zib = f(uin, vs) - 0.18, f(uin, vn) - 0.18
    rf.mb.face([gpt(uu, vs, za - 0.22), gpt(uu, vn, zb - 0.22), gpt(uin, vn, zib), gpt(uin, vs, zia)], (0, 0, -1), ROOFM)  # soffit
# standing seams (every 0.6 m, down both slopes; detail)
k = 0
while True:
    v = vs + 0.30 + 0.6 * k
    if v > vn - 0.2:
        break
    for ua, ub, f in ((uw, ridge_u(v), z_ww_w), (ridge_u(v), ue, z_ww_e)):
        rf.db.face([gpt(ua, v - 0.02, f(ua, v) + T + 0.035), gpt(ub, v - 0.02, f(ub, v) + T + 0.035),
                    gpt(ub, v + 0.02, f(ub, v) + T + 0.035), gpt(ua, v + 0.02, f(ua, v) + T + 0.035)], (0, 0, 1), ROOFM)
    k += 1
# ridge cap
rf.mb.face([gpt(ur_s - 0.12, vs, z_ww_w(ur_s - 0.12, vs) + T + 0.05), gpt(ur_s + 0.12, vs, z_ww_e(ur_s + 0.12, vs) + T + 0.05),
            gpt(ur_n + 0.12, vn, z_ww_e(ur_n + 0.12, vn) + T + 0.05), gpt(ur_n - 0.12, vn, z_ww_w(ur_n - 0.12, vn) + T + 0.05)],
           (0, 0, 1), ROOFM)
# E pavilion hip roof: hip and ridge caps (detail) over the massing faces
EPm = (EP_W + EP_E) / 2
half = (EP_E - EP_W) / 2
zr = EP_EAVE + MS["EP_K"] * half
ra, rb = (EPm, EP_S + half), (EPm, EP_N - half)
for (p, q) in (((EP_W, EP_S), ra), ((EP_E, EP_S), ra), ((EP_W, EP_N), rb), ((EP_E, EP_N), rb), (ra, rb)):
    z0_ = EP_EAVE if p not in (ra,) else zr
    a3 = Vector((p[0], -p[1], z0_ + 0.03))
    b3 = Vector((q[0], -q[1], zr + 0.03))
    d = (b3 - a3)
    side = Vector((-d.y, d.x, 0)).normalized() * 0.08
    up = Vector((0, 0, 0.05))
    pts = [a3 - side, b3 - side, b3 + side + up * 0, a3 + side]
    rf.db.face([(x.x, x.y, x.z) for x in (a3 - side, b3 - side, b3 + up, a3 + up)], (-side.x, -side.y, 0.5), ROOFM)
    rf.db.face([(x.x, x.y, x.z) for x in (a3 + up, b3 + up, b3 + side, a3 + side)], (side.x, side.y, 0.5), ROOFM)
# roof hatches / units already in the massing (M_Vent_*, M_Hatch_E); a perimeter of the membrane is under the copings
emit(rf)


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
if MS.get("__name__") == "__v__" and globals().get("__name__") != "__nosave__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
