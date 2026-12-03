# Henderson House (OSM way/27591488) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/henderson_house.blend \
#       --python blender/reference/henderson_house/src/facades.py
# 1. re-execs massing.py (rebuilds HENDERSON_HOUSE_MASSING incl. the eave notches; no verify / save), 2. rebuilds every
# other child collection of HENDERSON_HOUSE (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every facade is a skin OFF proud of its massing wall with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Google 3D obliques, Dec 2026: heading 150/151 from over Welch House (N face, twice), 331 (S face, mostly trees),
#     75 (W end + annex), 255 (E end: hidden by a tree and Hamerschlag House), 165 (N face, NE canopy + steps), top-down.
#     N face: two storeys of grey rubble fieldstone with two rows of windows (mostly in pairs), a light ledge at the
#     stone top, two storeys of red brick above it set back from the stone (a row under the soffit + a row below),
#     2 gabled wall dormers rising off the wall through the eave near each end with one window each, 2 thin dark vertical
#     lines (downspouts) splitting the long face in three, a white gutter line along every eave.
#     Window columns (u, from the obliques, symmetric about u 245.85): end singles 227.8 / 264.0, dormer axes 231.1 /
#     260.85, singles 234.4 / 257.3, pairs 238.2+240.4, 244.9+246.7, 251.2+253.4.
#     W end: brick over stone; the low annex is a mechanical enclosure with a white coping and two condenser fans showing
#     in its top. SE box: brick, white cap, no windows. Roof: grey shingle, white hatch on the W hip, two white stacks.
#     Street View: no coverage between Welch, Henderson and Hamerschlag House (requests snap to nothing).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +29.2 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "henderson_house", "HENDERSON_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
STONE, UPPER, ROOF, DORM, DORMERS = MS["STONE"], MS["UPPER"], MS["ROOF"], MS["DORM"], MS["DORMERS"]
SEBOX, ANNEX, STACKS = MS["SEBOX"], MS["ANNEX"], MS["STACKS"]
LANDING, STAIR = MS["LANDING"], MS["STAIR"]

# ---- levels (CMU Housing: ground, first, second, third floor; the obliques show 2 window rows in the stone and 2 in
# the brick). Floors ~28.6 / 31.4 / 34.5 / 37.1; window rows (sill, head):
ROW_G = (29.45, 30.85)
ROW_1 = (32.15, 33.75)
ROW_2 = (35.30, 36.75)
ROW_3 = (38.05, 39.30)            # heads just under the 39.55 soffit (the obliques: windows tight under the eave)
ROW_D = (38.45, 40.25)            # the dormer windows (one per dormer, a little taller than ROW_3)
Z_LEDGE = STONE["top"]            # 34.5 stone top
Z_SOFFIT = ROOF["soffit"]         # 39.55
OFF_S, OFF_B, G_W = 0.15, 0.12, 0.03   # stone skin / brick skin / glass plane (w, metres outward of the massing wall)
WIN_W_S, WIN_W_B = 0.85, 0.95          # window widths in the stone / brick

STONE_M, BRICK, CAST, GLASS = "MAT_Fieldstone", "MAT_BrickRed", "MAT_CastStone", "MAT_GlassDark"
FRAME, WHITE, MEMB, SOFFIT = "MAT_MullionDark", "MAT_WhiteMetal", "MAT_RoofMembrane", "MAT_Soffit"

# window columns along the long faces (u), see the header
U_DORM = [0.5 * (u0 + u1) for _, u0, u1 in DORMERS]            # 231.1, 260.85
U_PAIRS = [238.2, 240.4, 244.9, 246.7, 251.2, 253.4]
U_SINGLE = [227.8, 234.4, 257.3, 264.0]
U_COLS = sorted(U_PAIRS + U_SINGLE + U_DORM)
U_DOWNSPOUT = [236.4, 255.5]

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzG(u, v):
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


mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # stone ledge coping, sills, lintels (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows in the obliques (shared)
mat(FRAME, (0.15, 0.16, 0.17), 0.45, 0.5)                 # window / door frames, downspouts, canopy posts (shared)
assert all(n in bpy.data.materials for n in (STONE_M, BRICK, WHITE, MEMB, SOFFIT))   # from massing.py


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

    def ground(s, u0=0.0, u1=None, w=1.5, fn=min):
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
    """Flat skin face at w_out with rectangular holes (s0,s1,za,zb); each hole gets reveals back to w_in."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            H.append((a, b, za, zb))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb) in H:
        mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, za, 1, m)


def window(W, sc, width, za, zh, off, stone=False, w0=0.0):
    """punched window centred at s = sc: hole in the skin, dark glass, dark frame with a meeting rail and a centre
    mullion on the wide ones, a cast-stone sill (and, in the fieldstone, a cast-stone lintel). w0 = the wall plane's w
    (non-zero for the dormer bays, which stand proud of the massing wall)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    gw = w0 + G_W
    W.mb.rect_w(a, b, za, zh, gw, 1, GLASS)
    fw, d = 0.05, 0.05
    W.db.box(a, b, gw, gw + d, zh - fw, zh, FRAME, "FD")
    W.db.box(a, b, gw, gw + d, za, za + fw, FRAME, "FT")
    W.db.box(a, a + fw, gw, gw + d, za, zh, FRAME, "FR")
    W.db.box(b - fw, b, gw, gw + d, za, zh, FRAME, "FL")
    zr = za + (zh - za) * 0.52
    W.db.box(a, b, gw, gw + d, zr - 0.025, zr + 0.025, FRAME, "FTD")             # meeting rail (double hung)
    W.db.box(a - 0.06, b + 0.06, w0 + 0.0, w0 + off + 0.05, za - 0.07, za + 0.01, CAST, "FTLR")   # sill
    if stone:
        # lintel; its underside starts 1 cm above the opening head so the two faces are not coplanar (review defect 4)
        W.mb.box(a - 0.12, b + 0.12, w0 + off - 0.01, w0 + off + 0.03, zh + 0.01, zh + 0.23, CAST, "FTDLR")


def door(W, sc, width, zs, off, height=2.25, w0=0.0, transom=0.55):
    """glazed entrance door(s) with a dark frame, a transom and a cast-stone threshold"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height + transom
    W.holes.append((a, b, zs, zt))
    gw = w0 + G_W
    W.mb.rect_w(a, b, zs, zt, gw, 1, GLASS)
    d = 0.06
    W.db.box(a, b, gw, gw + d, zt - 0.06, zt, FRAME, "FD")
    W.db.box(a, b, gw, gw + d, zs + height - 0.03, zs + height + 0.05, FRAME, "FTD")     # transom bar
    W.db.box(a, a + 0.08, gw, gw + d, zs, zt, FRAME, "FR")
    W.db.box(b - 0.08, b, gw, gw + d, zs, zt, FRAME, "FL")
    W.db.box(a, b, gw, gw + d, zs, zs + 0.25, FRAME, "FT")                               # kick rail
    if width > 1.3:
        W.db.box(sc - 0.04, sc + 0.04, gw, gw + d, zs, zs + height, FRAME, "FLR")
    for x in ((sc - 0.25, sc - 0.1) if width > 1.3 else (b - 0.3,)):
        W.db.box(x, x + 0.06, gw + d, gw + d + 0.05, zs + 0.85, zs + 1.25, "MAT_WhiteMetal", "FTDLR")   # pull
    # threshold / step; its top sits 5 mm over the opening's bottom face so the two don't z-fight
    W.mb.box(a - 0.1, b + 0.1, w0, w0 + off + 0.3, zs - 0.35, zs + 0.005, CAST, "FTLR")


def stone_coping(W, ext=0.0, ends=False):
    """light ledge on the stone top (the obliques: a pale line along the 34.5 ledge under both eaves). The N/S caps run
    past the corners; the E/W caps (ends=True) stop 5 mm short of the N/S caps' inner faces (review defect 5), so the
    cap tops don't overlap coplanar at the corners"""
    s0, s1 = (0.485, W.L - 0.485) if ends else (-ext - OFF_S - 0.03, W.L + ext + OFF_S + 0.03)
    W.db.box(s0, s1, -0.48, OFF_S + 0.05, Z_LEDGE - 0.08, Z_LEDGE + 0.08, CAST, "FTDLR")


def downspout(W, s, z0, z1, off):
    W.db.box(s - 0.05, s + 0.05, off, off + 0.10, z0, z1, FRAME, "FLR")


# ================================================================== NORTH (outward +v)
# stone base, v -642.1, u 265.45 -> 226.2
w = Wall("Stone_N", (STONE["u1"], STONE["v1"]), (STONE["u0"], STONE["v1"]))
zg = w.ground(w=1.0) - 0.5
DOOR_NE, DOOR_NW = U_DORM[1], U_DORM[0]
for u in U_COLS:
    sc = w.s_of(u=u)
    behind_landing = u + WIN_W_S / 2 > LANDING["u0"] - 0.1 and u - WIN_W_S / 2 < LANDING["u1"] + 0.1
    if u == DOOR_NE:
        # review defect 1: the NE entrance is on the first floor, opening onto the raised landing (top 31.45); the
        # ground row behind the solid landing is hidden, so it gets no opening
        door(w, sc, 1.75, LANDING["top"] + 0.02, OFF_S, height=2.25, transom=0.0)
        continue
    if u == DOOR_NW:
        gr = max(w.g(sc - 0.6, 1.0), w.g(sc + 0.6, 1.0)) + 0.17
        door(w, sc, 1.05, gr, OFF_S, height=2.0, transom=0.0)
    elif ROW_G[0] > w.g(sc, 1.0) + 0.3 and not behind_landing:
        window(w, sc, WIN_W_S, *ROW_G, OFF_S, stone=True)
    window(w, sc, WIN_W_S, *ROW_1, OFF_S, stone=True)
skin(w.mb, -OFF_S, w.L + OFF_S, zg, Z_LEDGE - 0.08, w.holes, STONE_M, OFF_S, G_W)
stone_coping(w)
for u in U_DOWNSPOUT:
    downspout(w, w.s_of(u=u), w.g(w.s_of(u=u), 0.5) - 0.1, Z_LEDGE - 0.08, OFF_S)
# NW entrance hood (lidar: a small flat surface at 30.6-30.8 in front of the NW dormer bay, u 230.5-232.5 to v -640)
sc = w.s_of(u=DOOR_NW)
w.mb.box(sc - 1.1, sc + 1.1, OFF_S, 1.9, 30.62, 30.80, WHITE, "FTDLR")
for x in (sc - 0.95, sc + 0.95):                                                   # brackets under the hood
    w.db.box(x - 0.03, x + 0.03, OFF_S, OFF_S + 0.55, 30.30, 30.62, FRAME, "FTDLR")
emit(w, "N")

# brick upper storeys, v -642.55, u 265.1 -> 226.6; the dormer bays (u 229.5-232.7, 259.25-262.45) stand 0.35 m proud
# (flush with the dormer gables at v -642.2) from the ledge up into the dormers: wall dormers rising through the eave
w = Wall("Upper_N", (UPPER["u1"], UPPER["v1"]), (UPPER["u0"], UPPER["v1"]))
DPROJ = DORM["v_front"] - UPPER["v1"]        # 0.35: the bay face stands this far out of the brick wall
bays = [(w.s_of(u=u1), w.s_of(u=u0)) for _, u0, u1 in DORMERS]       # s increases toward the west
for u in U_COLS:
    if u in U_DORM:
        continue
    sc = w.s_of(u=u)
    window(w, sc, WIN_W_B, *ROW_2, OFF_B)
    window(w, sc, WIN_W_B, *ROW_3, OFF_B)
z0b = Z_LEDGE + 0.08
segs = [(-OFF_B, bays[1][0] - OFF_B), (bays[1][1] + OFF_B, bays[0][0] - OFF_B), (bays[0][1] + OFF_B, w.L + OFF_B)]
for s0, s1 in segs:
    skin(w.mb, s0, s1, z0b, Z_SOFFIT, w.holes, BRICK, OFF_B, G_W)
for u in U_DOWNSPOUT:
    downspout(w, w.s_of(u=u), Z_LEDGE, Z_SOFFIT + 0.1, OFF_B)
emit(w, "N")

# the two dormer bays + gables (wall frame on the dormer face v -642.2)
for (nm, u0, u1) in DORMERS:
    w = Wall(f"Dormer_{nm[-2:]}", (u1, DORM["v_front"]), (u0, DORM["v_front"]))
    sc = w.L / 2
    window(w, sc, WIN_W_B, *ROW_2, OFF_B)
    window(w, sc, WIN_W_B, *ROW_D, OFF_B)
    skin(w.mb, -OFF_B, w.L + OFF_B, z0b, DORM["eave"], w.holes, BRICK, OFF_B, G_W)
    w.mb.face([(-OFF_B, OFF_B, DORM["eave"]), (w.L + OFF_B, OFF_B, DORM["eave"]), (sc, OFF_B, DORM["ridge"])],
              (0, 1, 0), BRICK)
    for s_ in (-OFF_B, w.L + OFF_B):                                         # bay cheeks, ledge to the dormer eave
        sg = 1 if s_ > 0 else -1
        w.mb.rect_s(s_, -DPROJ + OFF_B - 0.01, OFF_B, z0b, DORM["eave"], sg, BRICK)
    # white rake boards + a short eave return on each side of the gable
    rk = 0.18
    for sa, sb in ((-OFF_B - 0.1, sc), (w.L + OFF_B + 0.1, sc)):
        za_, zb_ = DORM["eave"] - 0.02, DORM["ridge"] + 0.04
        P = [(sa, OFF_B + 0.02, za_), (sb, OFF_B + 0.02, zb_), (sb, OFF_B + 0.02, zb_ + rk), (sa, OFF_B + 0.02, za_ + rk)]
        w.db.face(P, (0, 1, 0), WHITE)
    w.db.box(-OFF_B - 0.15, w.L + OFF_B + 0.15, -0.3, OFF_B + 0.12, DORM["eave"] - 0.12, DORM["eave"], WHITE, "FDLR")
    emit(w, "N")

# ================================================================== SOUTH (outward -v); trees hide most of it in the
# obliques: brick over fieldstone like the N face, the same window columns (no dormers on this side); the ground floor
# is below the 29.9-30.1 grade here, so only rows 1-3
w = Wall("Stone_S", (STONE["u0"], STONE["v0"]), (STONE["u1"], STONE["v0"]))
zg = w.ground(w=1.0) - 0.5
for u in U_COLS:
    sc = w.s_of(u=u)
    if ROW_G[0] > w.g(sc, 1.0) + 0.3:
        window(w, sc, WIN_W_S, *ROW_G, OFF_S, stone=True)
    window(w, sc, WIN_W_S, *ROW_1, OFF_S, stone=True)
skin(w.mb, -OFF_S, w.L + OFF_S, zg, Z_LEDGE - 0.08, w.holes, STONE_M, OFF_S, G_W)
stone_coping(w)
for u in U_DOWNSPOUT:
    downspout(w, w.s_of(u=u), w.g(w.s_of(u=u), 0.5) - 0.1, Z_LEDGE - 0.08, OFF_S)
emit(w, "S")

w = Wall("Upper_S", (UPPER["u0"], UPPER["v0"]), (UPPER["u1"], UPPER["v0"]))
sbox = w.s_of(u=SEBOX["u0"])
for u in U_COLS:
    sc = w.s_of(u=u)
    if sc + WIN_W_B / 2 > sbox - 0.3:
        continue
    window(w, sc, WIN_W_B, *ROW_2, OFF_B)
    window(w, sc, WIN_W_B, *ROW_3, OFF_B)
skin(w.mb, -OFF_B, sbox, z0b, Z_SOFFIT, w.holes, BRICK, OFF_B, G_W)
skin(w.mb, sbox, w.L + OFF_B, z0b, SEBOX["top"] - 0.12, [], BRICK, OFF_B, G_W)        # the SE box, flush, to its cap
for u in U_DOWNSPOUT:
    downspout(w, w.s_of(u=u), Z_LEDGE, Z_SOFFIT + 0.1, OFF_B)
emit(w, "S")

# ================================================================== EAST (outward +u), 1.5-2.5 m from Hamerschlag House
w = Wall("Stone_E", (STONE["u1"], STONE["v0"]), (STONE["u1"], STONE["v1"]))
zg = w.ground(w=1.0) - 0.5
for v in (-649.6, -646.6, -644.2):
    sc = w.s_of(v=v)
    if ROW_G[0] > w.g(sc, 1.0) + 0.3:
        window(w, sc, WIN_W_S, *ROW_G, OFF_S, stone=True)
    window(w, sc, WIN_W_S, *ROW_1, OFF_S, stone=True)
skin(w.mb, -OFF_S, w.L + OFF_S, zg, Z_LEDGE - 0.08, w.holes, STONE_M, OFF_S, G_W)
stone_coping(w, ends=True)
emit(w, "E")

w = Wall("Upper_E", (UPPER["u1"], UPPER["v0"]), (UPPER["u1"], UPPER["v1"]))
sbox = w.s_of(v=SEBOX["v1"])
for v in (-646.6, -644.2):
    sc = w.s_of(v=v)
    window(w, sc, WIN_W_B, *ROW_2, OFF_B)
    window(w, sc, WIN_W_B, *ROW_3, OFF_B)
skin(w.mb, -OFF_B, sbox, z0b, SEBOX["top"] - 0.12, [], BRICK, OFF_B, G_W)            # SE box, flush
skin(w.mb, sbox, w.L + OFF_B, z0b, Z_SOFFIT, w.holes, BRICK, OFF_B, G_W)
emit(w, "E")

# ================================================================== SE BOX above the roof (N and W faces) + white cap
for nm, a, b, side in (("SEBox_N", (SEBOX["u1"], SEBOX["v1"]), (SEBOX["u0"], SEBOX["v1"]), "N"),
                       ("SEBox_W", (SEBOX["u0"], SEBOX["v1"]), (SEBOX["u0"], SEBOX["v0"]), "W")):
    w = Wall(nm, a, b)
    skin(w.mb, -OFF_B, w.L + OFF_B, Z_SOFFIT, SEBOX["top"] - 0.12, [], BRICK, OFF_B, G_W)
    emit(w, side)
w = Wall("SEBox_S", (SEBOX["u0"], SEBOX["v0"]), (SEBOX["u1"], SEBOX["v0"]))
cap = SEBOX["top"] - 0.15
w.mb.box(-OFF_B - 0.05, w.L + OFF_B + 0.05, -(SEBOX["v1"] - SEBOX["v0"]) - OFF_B - 0.05, OFF_B + 0.05,
         cap, SEBOX["top"] + 0.05, WHITE, "FBTDLR")                       # white metal cap (Google 3D)
emit(w, "S")

# ================================================================== WEST (outward -u)
w = Wall("Stone_W", (STONE["u0"], STONE["v1"]), (STONE["u0"], STONE["v0"]))
zg = w.ground(w=1.0) - 0.5
for v in (-644.4, -646.6):                       # north of the annex (v > -648.0)
    sc = w.s_of(v=v)
    if ROW_G[0] > w.g(sc, 1.0) + 0.3:
        window(w, sc, WIN_W_S, *ROW_G, OFF_S, stone=True)
    window(w, sc, WIN_W_S, *ROW_1, OFF_S, stone=True)
skin(w.mb, -OFF_S, w.L + OFF_S, zg, Z_LEDGE - 0.08, w.holes, STONE_M, OFF_S, G_W)
stone_coping(w, ends=True)
emit(w, "W")

w = Wall("Upper_W", (UPPER["u0"], UPPER["v1"]), (UPPER["u0"], UPPER["v0"]))
for v in (-644.4, -647.1, -649.8):
    sc = w.s_of(v=v)
    window(w, sc, WIN_W_B, *ROW_2, OFF_B)
    window(w, sc, WIN_W_B, *ROW_3, OFF_B)
skin(w.mb, -OFF_B, w.L + OFF_B, z0b, Z_SOFFIT, w.holes, BRICK, OFF_B, G_W)
emit(w, "W")

# ---- west annex = mechanical enclosure (Google 3D heading 75: white coping, two condenser fans in its top): stone
# walls to the 32.2 top, a white coping; the fans are drawn as dark discs on the top
AX = ANNEX
OA = 0.05                        # thin skin: the annex edge cells are already at the lidar mask limit
for nm, a, b in (("Annex_N", (STONE["u0"], AX["v1"]), (AX["u0"], AX["v1"])),
                 ("Annex_W", (AX["u0"], AX["v1"]), (AX["u0"], AX["v0"])),
                 ("Annex_S", (AX["u0"], AX["v0"]), (STONE["u0"], AX["v0"]))):
    w = Wall(nm, a, b)
    zg = w.ground(w=1.0) - 0.5
    skin(w.mb, -OA, w.L + OA, zg, AX["top"] - 0.12, [], STONE_M, OA, G_W)
    w.db.box(-OA, w.L + OA, -0.25, OA + 0.01, AX["top"] - 0.14, AX["top"] + 0.04, WHITE)
    if nm == "Annex_W":                                                    # louvred service door to the yard
        sc = w.L / 2
        zd = w.g(sc, 1.0) + 0.05
        w.holes.append((sc - 0.5, sc + 0.5, zd, zd + 2.1))
        w.mb = MB()
        skin(w.mb, -OA, w.L + OA, zg, AX["top"] - 0.12, w.holes, STONE_M, OA, G_W)
        w.mb.rect_w(sc - 0.5, sc + 0.5, zd, zd + 2.1, G_W, 1, FRAME)
        for k in range(1, 8):
            z = zd + 0.2 + k * 0.22
            w.db.box(sc - 0.42, sc + 0.42, G_W, G_W + 0.04, z, z + 0.05, "MAT_WhiteMetal", "FTD")
    emit(w, "W")


# ================================================================== ROOFS (world-space builder)
rf = MB()


def fxyz(P, N, m):
    rf.face_xyz([Vector(p) for p in P], Vector(N), m)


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


def gdisc(u, v, r, z0, z1, m, n=10):
    P = [G(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    cx, cy = G(u, v)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        fxyz([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
             ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0), m)
    fxyz([(p[0], p[1], z1) for p in P], (0, 0, 1), m)


R = ROOF
# white gutters along the eaves (the obliques: a white line along every eave), broken at the dormer / SE box notches
GT = 0.14
n_runs = [(R["u0"], DORMERS[0][1]), (DORMERS[0][2], DORMERS[1][1]), (DORMERS[1][2], R["u1"])]
for a, b in n_runs:
    gbox(a, b, R["v1"], R["v1"] + GT, R["eave"] - 0.20, R["eave"] - 0.02, WHITE)
gbox(R["u0"], SEBOX["u0"] + 0.05, R["v0"] - GT, R["v0"], R["eave"] - 0.20, R["eave"] - 0.02, WHITE)
gbox(R["u0"] - GT, R["u0"], R["v0"], R["v1"], R["eave"] - 0.20, R["eave"] - 0.02, WHITE)
gbox(R["u1"], R["u1"] + GT, SEBOX["v1"] - 0.05, R["v1"], R["eave"] - 0.20, R["eave"] - 0.02, WHITE)
# downspout heads at the eave over the wall downspouts (gutter outlet to the wall)
for u in U_DOWNSPOUT:
    for v0_, v1_ in ((UPPER["v1"], R["v1"] + 0.05), (R["v0"] - 0.05, UPPER["v0"])):
        gbox(u - 0.05, u + 0.05, v0_, v1_, Z_SOFFIT - 0.15, Z_SOFFIT - 0.05, FRAME)
# ridge cap
gbox(R["ru0"], R["ru1"], R["rv"] - 0.13, R["rv"] + 0.13, R["ridge"] - 0.10, R["ridge"] + 0.03, "MAT_RoofShingle", "SNEWT")


# roof hatch / skylight on the W hip (white rectangle in Google 3D and the satellite view)
def hip_w_z(u):
    return R["eave"] + (u - R["u0"]) * (R["ridge"] - R["eave"]) / (R["ru0"] - R["u0"])


hu0, hu1, hv0, hv1 = 227.1, 227.95, -647.9, -647.05
Pb = [(*G(u, v), hip_w_z(u) - 0.05) for u, v in ((hu0, hv0), (hu1, hv0), (hu1, hv1), (hu0, hv1))]
Pt = [(x, y, z + 0.2) for x, y, z in Pb]
for i in range(4):
    A, B, At, Bt = Pb[i], Pb[(i + 1) % 4], Pt[i], Pt[(i + 1) % 4]
    fxyz([A, B, Bt, At], ((B[1] - A[1]), -(B[0] - A[0]), 0), WHITE)
fxyz(Pt, (-0.4, 0, 1), WHITE)

# NE raised entrance landing (massing M_Landing_N + M_Stair_N_*, review defect 1): a 1.0 m dark metal guard rail on
# its free edges (N, W and the drop to the stair) and a sloped handrail on the stair's open east side. Detail only.
LD = LANDING
RAIL_H, RT = 1.0, 0.05


def rail_run(u0, v0, u1, v1, za, zb, step=1.4):
    """posts + top rail + mid rail from (u0, v0, foot za) to (u1, v1, foot zb); a sloped run when za != zb"""
    L = math.hypot(u1 - u0, v1 - v0)
    n = max(1, round(L / step))
    for k in range(n + 1):
        t = k / n
        u, v, z = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, za + (zb - za) * t
        gbox(u - RT / 2, u + RT / 2, v - RT / 2, v + RT / 2, z, z + RAIL_H, FRAME, "SNEWT")
    nu, nv = -(v1 - v0) / L * RT / 2, (u1 - u0) / L * RT / 2         # half-width across the run
    for h, th in ((RAIL_H, 0.05), (RAIL_H * 0.5, 0.03)):
        A0, A1 = G(u0 - nu, v0 - nv), G(u1 - nu, v1 - nv)
        B0, B1 = G(u0 + nu, v0 + nv), G(u1 + nu, v1 + nv)
        z0t, z1t = za + h, zb + h
        fxyz([(A0[0], A0[1], z0t), (A1[0], A1[1], z1t), (B1[0], B1[1], z1t), (B0[0], B0[1], z0t)], (0, 0, 1), FRAME)
        fxyz([(A0[0], A0[1], z0t - th), (B0[0], B0[1], z0t - th), (B1[0], B1[1], z1t - th), (A1[0], A1[1], z1t - th)],
             (0, 0, -1), FRAME)
        for P, Q in ((A0, A1), (B1, B0)):
            nx, ny = (Q[1] - P[1]), -(Q[0] - P[0])
            zp, zq = (z0t, z1t) if P is A0 else (z1t, z0t)
            fxyz([(P[0], P[1], zp - th), (Q[0], Q[1], zq - th), (Q[0], Q[1], zq), (P[0], P[1], zp)], (nx, ny, 0), FRAME)


ztop, e = LD["top"], 0.06
rail_run(LD["u0"] + e, LD["v1"] + e, LD["u1"] - e, LD["v1"] + e, ztop, ztop)                 # N edge
rail_run(LD["u0"] + e, LD["v1"] + e, LD["u0"] + e, LD["v0"] + OFF_S + 0.05, ztop, ztop)       # W edge, to the wall
rail_run(LD["u1"] - e, LD["v1"] + e, LD["u1"] - e, LD["sv_top"] - e, ztop, ztop)             # the drop to the stair
rail_run(LD["su1"] - e, LD["v1"] - 0.15, LD["su1"] - e, LD["sv_top"] - 0.2,                   # stair handrail (E)
         STAIR["zw"] + STAIR["rise"], ztop)
rail_run(LD["su1"] - e, LD["sv_top"] - 0.2, LD["su1"] - e, LD["v0"] + OFF_S + 0.05, ztop, ztop)   # top strip, E side
# cast-stone coping on the landing's free edges (0.06 out, 0.25 in); the side runs stop 5 mm short of the runs they
# meet, so no two coping tops overlap coplanar (cf. review defect 5)
zc0, zc1, co, ci = ztop - 0.12, ztop + 0.03, 0.06, 0.25
vw = LD["v0"] + 0.1                                                   # the stone wall plane (v -642.1)
gbox(LD["u0"] - co, LD["u1"] + co, LD["v1"] - ci, LD["v1"] + co, zc0, zc1, CAST)                        # N
gbox(LD["u0"] - co, LD["u0"] + ci, vw, LD["v1"] - ci - 0.005, zc0, zc1, CAST)                           # W
gbox(LD["u1"] - ci, LD["u1"] + co, LD["sv_top"] + co + 0.005, LD["v1"] - ci - 0.005, zc0, zc1, CAST)    # drop
gbox(LD["u1"] - ci, LD["su1"] + co, LD["sv_top"] - ci, LD["sv_top"] + co, zc0, zc1, CAST)               # strip N
gbox(LD["su1"] - ci, LD["su1"] + co, vw, LD["sv_top"] - ci - 0.005, zc0, zc1, CAST)                     # strip E
# the walk end of the stair: a cast-stone bottom step nosing so the first riser reads from the walk
gbox(LD["su0"], LD["su1"], LD["v1"], LD["v1"] + 0.03, STAIR["zw"] - 0.05, STAIR["zw"] + STAIR["rise"], CAST, "NEW")

# annex top: two condenser fan grilles
for u in (223.4, 225.1):
    gdisc(u, -649.95, 0.42, ANNEX["top"] - 0.02, ANNEX["top"] + 0.04, FRAME, n=12)

ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)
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
