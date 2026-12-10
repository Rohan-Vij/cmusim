# 4721 Fifth Avenue (OSM way/545283494): facades and roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_4721.blend \
#       --python blender/reference/fifth_4721/src/facades.py
# 1. re-execs massing.py (rebuilds FIFTH_4721_MASSING; no verify / save), 2. rebuilds every other child collection of
# FIFTH_4721 (facades, portico, oriels, roofs, trim detail, sign), 3. box UVs, 4. lidar check, save.
#
# Method (as fifth_neville): every exposed wall gets a skin OFF proud of the massing wall (the massing walls sit on
# the lidar roof-edge lines, so the skin adds 0.18 m, well inside the lidar edge tolerance): a stone base (proud by
# a further 0.04) from below grade to the water table, buff brick above, punched openings with reveals back to the
# glass at G_W. The massing stays the shadow / collider source and its roof fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Apr 2023 (leafless), Fifth Ave pano DatNmHxY9a_j-ReFgvyzRQ at grid (u -38.06, v 242.86), heading 357,
#     the whole S face square-on, 42.5 m away. A pinhole fit to the two S corners (u -52.36 / -26.88; f 1026 px,
#     heading 2.7 deg off the grid v axis, residual 1 px) reproduces the lidar pediment ends (-45.61 / -35.34 vs
#     -45.70 / -35.19), the cornice top (15.35 vs 15.40) and the pediment apex (17.18 vs 17.10), so the measured
#     openings below are good to ~0.15 m:
#       bays (attic / floor 1 / floor 2 window centres): -50.10 -47.91 -45.64 | door -40.61 | -35.49 -33.06 -30.61,
#       i.e. symmetric about the portico axis u -40.45 at +-4.95 / 7.35 / 9.75 (the building itself is not: 2.1 m of
#       wall W of the last bay, 3.8 m E of it);
#       columns -44.23 -41.82 -39.23 -36.85 (on the porch front, v ~281.7);
#       levels: grade 4.1-4.6, basement louvres 4.53-5.73, stone base / water table top 6.22, porch + door sill 6.15,
#       floor-1 windows 6.87-9.57, door head 9.57, floor-2 windows 11.24-13.95, oriels 10.78-14.11, column base 6.38,
#       column top 13.42, architrave 13.42-13.74, frieze 13.74-14.42 (dark blue-grey with light triglyphs), portico
#       cornice top 15.04, main cornice 14.90-15.35 with a dentil course under it, attic windows 15.59-17.39,
#       parapet 18.78 with a light band just under it, a slim brick chimney behind the pediment (sight line u ~-41.1).
#     Two floor-2 three-light oriels with metal hoods, symmetric on bays 2 and 6 (the massing notes had only the E
#     one; the W one is behind a tree but its hood and lights read clearly). Stairs u -42.5..-38.5 between stone
#     cheek blocks ~1.2 m wide, three metal handrails; solid stone balustrade panels with a square relief
#     between the outer and inner columns; black glazed double door with a transom in a stone surround.
#   Street View Apr 2023 from the SE (pano l_dseGtqdnl452pR8aV7ZQ, Fifth Ave at Clyde): the E face behind Fifth and
#     Clyde, too far / blocked for counts; the S-face reading above is confirmed (portico, oriel, cornice returns).
#   E, W and N faces are not visible from any street: window columns follow the massing notes (Maps 3D: ~6 bays on
#     the E face, a floor-1 bay window toward its middle) and are otherwise assumed regular (NOTES.md "Facades").
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +5.49 deg.
# Wall frame: s along a->b (ring points, CCW), w outward (right of a->b seen from above), z = world Z;
# w = 0 is the massing wall, w = OFF the brick skin.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "fifth_4721", "FIFTH_4721"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
U_W, U_E, V_S, V_N = MS["U_W"], MS["U_E"], MS["V_S"], MS["V_N"]
U_AW, V_AN, V_AS2, U_LE = MS["U_AW"], MS["V_AN"], MS["V_AS2"], MS["U_LE"]
Z_ROOF, Z_PAR, PAR_W = MS["Z_ROOF"], MS["Z_PAR"], MS["PAR_W"]
Z_LOW, Z_LOWPAR, LOWPAR_W = MS["Z_LOW"], MS["Z_LOWPAR"], MS["LOWPAR_W"]
Z_CORN0, Z_CORN1 = MS["Z_CORN0"], MS["Z_CORN1"]
Z_NE_S, Z_NE_N = MS["Z_NE_S"], MS["Z_NE_N"]
PORT_U0, PORT_U1, PORT_V0 = MS["PORT_U0"], MS["PORT_U1"], MS["PORT_V0"]
Z_PORT_EAVE, Z_PORT_RIDGE, Z_PORT_BOT = MS["Z_PORT_EAVE"], MS["Z_PORT_RIDGE"], MS["Z_PORT_BOT"]
SHED = MS["SHED"]

OFF, G_W = 0.18, 0.03           # brick skin / glass plane, w outward of the massing wall (0.15 reveal)
BASE_P = 0.04                   # stone base proud of the brick skin
# 8 materials max (one primitive each after pack): the massing's five + glass + dark bronze (2 spare -> 1 spare)
BRICK, STONE, ROOFM = "MAT_BuffBrick", "MAT_Limestone", "MAT_RoofMembrane"
MROOF, METAL = "MAT_MetalRoof", "MAT_MetalPanel"
GLASS, DARK = "MAT_GlassDark", "MAT_DarkBronze"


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # shared: dark window glass
mat(DARK, (0.12, 0.10, 0.08), 0.5, 0.4)                  # shared: black / dark bronze sashes, doors, frieze, rails, louvres
assert all(n in bpy.data.materials for n in (BRICK, STONE, ROOFM, MROOF, METAL))   # from massing.py
# the sloped housing's top reads glazed (light blue) in Google 3D: a skylight (REVIEW.md defect 5, optional)
bpy.data.objects["M_RoofHatch"].data.materials[1] = bpy.data.materials[GLASS]

# ---- levels (Street View pinhole fit, see header)
Z_PORCH = 6.15                  # porch deck = floor-1 entrance sill
Z_WT = 6.22                     # top of the stone base (water table)
F1 = (6.87, 9.57)               # floor-1 windows
F2 = (11.24, 13.95)             # floor-2 windows
AT = (15.59, 17.39)             # attic windows
BS = (4.53, 5.73)               # basement openings (front: louvres)
W1, W2, WA, WB = 1.30, 1.15, 1.15, 1.20   # widths: floor 1, floor 2, attic, basement
AXIS = -40.45                   # portico / entrance axis
S_BAYS = [AXIS + d for d in (-9.80, -7.40, -5.00, 5.00, 7.40, 9.80)]
ORIEL_BAYS = (AXIS - 7.40, AXIS + 7.40)
COLS = [AXIS + d for d in (-3.75, -1.30, 1.30, 3.75)]
V_COL = PORT_V0 + 0.34          # column centre (top face flush with the architrave face)
# E face (export pass, REVIEW.md defect 1; Google 3D square-on from the E, heading 268): 7 window columns on floor 2
#   and the attic; floor 1 has a canted three-sided bay window centred v 292.9 (3.4 m base, 2.0 m front) and flat
#   windows only on columns 1, 5, 6, 7; a wide dark basement opening (areaway / door) near the S end, v ~287-290
E_BAYS = [287.40, 290.20, 292.60, 295.00, 297.20, 299.70, 303.20]
E_F1 = [287.40, 297.20, 299.70, 303.20]
E_BAYWIN = 292.90               # canted floor-1 bay window centre
# W face (hidden by Fifth Neville): the facade pass's assumed rhythm, kept as its own list; v 305.96 is the floor-2
#   exit onto the fire escape (lidar, REVIEW.md defect 2)
W_BAYS = [287.60 + 3.06 * k for k in range(6)] + [305.96, 309.02]
W_FIREDOOR = 305.96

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
for o in list(bpy.data.objects):
    if o.name.startswith(("SIGN_", "F_")) and not o.users_collection:
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [Vector(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def obj(s, name, cname, collide=True):
        if not s.f:
            return None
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
        ob = bpy.data.objects.new(name, me)
        coll(cname).objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        return ob


def frame_box(mb, P, ex, ey, ez, a0, a1, b0, b1, c0, c1, m, sides="xXyYzZ"):
    """box a0..a1 along ex, b0..b1 along ey, c0..c1 along ez from origin P; sides: x/X = -ex/+ex faces, y/Y, z/Z"""
    if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or c1 - c0 < 1e-4:
        return
    Q = lambda a, b, c: P + ex * a + ey * b + ez * c
    F = {
        "x": ([Q(a0, b0, c0), Q(a0, b1, c0), Q(a0, b1, c1), Q(a0, b0, c1)], -ex),
        "X": ([Q(a1, b0, c0), Q(a1, b1, c0), Q(a1, b1, c1), Q(a1, b0, c1)], ex),
        "y": ([Q(a0, b0, c0), Q(a1, b0, c0), Q(a1, b0, c1), Q(a0, b0, c1)], -ey),
        "Y": ([Q(a0, b1, c0), Q(a1, b1, c0), Q(a1, b1, c1), Q(a0, b1, c1)], ey),
        "z": ([Q(a0, b0, c0), Q(a1, b0, c0), Q(a1, b1, c0), Q(a0, b1, c0)], -ez),
        "Z": ([Q(a0, b0, c1), Q(a1, b0, c1), Q(a1, b1, c1), Q(a0, b1, c1)], ez),
    }
    for k in sides:
        mb.face(*F[k], m)


O3 = Vector((0, 0, 0))
EU = Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0))
EV = Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0))
EZ = Vector((0, 0, 1))


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="xXyYzZ"):
    """axis box in grid G: x/X = W/E faces, y/Y = S/N faces, z/Z = bottom/top"""
    frame_box(mb, O3, EU, EV, EZ, u0, u1, v0, v1, z0, z1, m, sides)


def cyl(mb, u, v, r0, r1, z0, z1, m, n=12, caps=""):
    """n-sided vertical (tapered) cylinder r0 at z0 -> r1 at z1; caps 'z' / 'Z' close bottom / top"""
    C = Vector((*G(u, v), 0))
    ring = lambda r, z: [Vector((*G(u + r * math.cos(2 * math.pi * (k + 0.5) / n),
                                     v + r * math.sin(2 * math.pi * (k + 0.5) / n)), z)) for k in range(n)]
    A, B = ring(r0, z0), ring(r1, z1)
    for k in range(n):
        j = (k + 1) % n
        nrm = (A[k] + A[j]) / 2 - Vector((C.x, C.y, z0))
        nrm.z = 0
        mb.face([A[k], A[j], B[j], B[k]], nrm, m)
    if "z" in caps:
        mb.face(A, -EZ, m)
    if "Z" in caps:
        mb.face(B, EZ, m)


def slant_bar(mb, P0, P1, side, half_w, half_h, m, sides="yYzZ"):
    """bar along P0 -> P1, half width along `side` (horizontal), half height perpendicular"""
    d = (P1 - P0)
    L = d.length
    d = d / L
    up = d.cross(side).normalized()
    if up.z < 0:
        up = -up
    frame_box(mb, P0, d, side, up, 0, L, -half_w, half_w, -half_h, half_h, m, sides)


# ------------------------------------------------------------------ walls
class Wall:
    """A facade plane between grid points a and b (CCW); outward = right of a->b."""

    def __init__(s, name, a, b, side, ext0, ext1, z0=None, z1=None, coll_side=None):
        s.name, s.side, s.a, s.b = name, side, a, b
        s.p0 = Vector((*G(*a), 0.0))
        p1 = Vector((*G(*b), 0.0))
        d = p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.s0, s.s1 = -ext0, s.L + ext1
        s.mb, s.db = MB(), MB()
        s.holes = []                              # (s0, s1, z0, z1)
        s.z0, s.z1 = z0, z1
        s.cs = coll_side or side

    def sc(s, k):
        """s of a grid coordinate along the wall (u for E-W walls, v for N-S walls)"""
        (ua, va), (ub, vb) = s.a, s.b
        if abs(ub - ua) > abs(vb - va):
            return (k - ua) / (ub - ua) * s.L
        return (k - va) / (vb - va) * s.L

    def P(s, sv, w, z):
        return s.p0 + s.t * sv + s.n * w + EZ * z

    def box(s, mb, a0, a1, w0, w1, z0, z1, m, sides="xXyYzZ"):
        frame_box(mb, s.p0, s.t, s.n, EZ, a0, a1, w0, w1, z0, z1, m, sides)

    def rect_w(s, mb, a0, a1, z0, z1, w, m):
        if a1 - a0 > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(a0, w, z0), s.P(a1, w, z0), s.P(a1, w, z1), s.P(a0, w, z1)], s.n, m)

    def ground(s, sv, w=1.2):
        return gz(*(s.p0 + s.t * sv + s.n * w).xy)

    def gmin(s):
        return min(s.ground(sv) for sv in (0.3, s.L * 0.25, s.L / 2, s.L * 0.75, s.L - 0.3))


def skin(W, z0, z1, m=BRICK, w=OFF):
    """skin plane at w from W.s0..W.s1, z0..z1, with W.holes cut out and reveals back to the glass (clipped to z0..z1)"""
    H = [(max(a, W.s0), min(b, W.s1), max(za, z0), min(zb, z1)) for a, b, za, zb in W.holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = W.s0
        for a, b in cut + [(W.s1, W.s1)]:
            if a - u > 1e-4:
                W.rect_w(W.mb, u, a, za, zb, w, m)
            u = max(u, b)
    for (a, b, za, zb), (_, _, oa, ob) in zip(H, [h for h in W.holes if min(h[1], W.s1) - max(h[0], W.s0) > 1e-3
                                                  and min(h[3], z1) - max(h[2], z0) > 1e-3]):
        mb = W.mb                                # reveals: jambs; head / sill only where the hole really ends
        mb.face([W.P(a, G_W, za), W.P(a, w, za), W.P(a, w, zb), W.P(a, G_W, zb)], W.t, m)
        mb.face([W.P(b, G_W, za), W.P(b, w, za), W.P(b, w, zb), W.P(b, G_W, zb)], -W.t, m)
        if abs(zb - ob) < 1e-4:
            mb.face([W.P(a, G_W, zb), W.P(b, G_W, zb), W.P(b, w, zb), W.P(a, w, zb)], -EZ, m)
        if abs(za - oa) < 1e-4:
            mb.face([W.P(a, G_W, za), W.P(b, G_W, za), W.P(b, w, za), W.P(a, w, za)], EZ, m)


def window(W, sc, z0, z1, width, sill=True, lintel=0.0, rail=True):
    """punched window centred at s = sc: hole, dark glass, black frame, a meeting rail (double-hung) and a mullion
    for wide openings; a stone sill and optionally a flat stone lintel `lintel` m tall"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1))
    W.rect_w(W.mb, a, b, z0, z1, G_W, GLASS)
    fw, d, w0 = 0.07, 0.05, G_W
    db = W.db
    W.box(db, a, b, w0, w0 + d, z1 - fw, z1, DARK, "Yz")
    W.box(db, a, b, w0, w0 + d, z0, z0 + fw, DARK, "YZ")
    W.box(db, a, a + fw, w0, w0 + d, z0 + fw, z1 - fw, DARK, "YX")
    W.box(db, b - fw, b, w0, w0 + d, z0 + fw, z1 - fw, DARK, "Yx")
    if rail:
        zm = z0 + (z1 - z0) * 0.52
        W.box(db, a + fw, b - fw, w0, w0 + d + 0.02, zm - 0.03, zm + 0.03, DARK, "YzZ")
    if sill:
        W.box(W.mb, a - 0.08, b + 0.08, OFF, OFF + 0.07, z0 - 0.11, z0, STONE, "YZzxX")
    if lintel > 0:
        W.box(W.mb, a - 0.12, b + 0.12, OFF, OFF + 0.03, z1, z1 + lintel, STONE, "YZzxX")


def louvre(W, sc, z0, z1, width):
    """basement opening filled with a dark louvre / grille (mechanical intake, S face)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1))
    W.rect_w(W.mb, a, b, z0, z1, G_W, DARK)
    n = 5
    for k in range(n):
        z = z0 + 0.10 + (z1 - z0 - 0.20) * k / (n - 1)
        W.box(W.db, a + 0.03, b - 0.03, G_W, G_W + 0.06, z - 0.03, z + 0.03, DARK, "YZ")


def door(W, sc, z0, width, height, transom=0.0, leaves=2, surround=0.0):
    """glazed door (black frame) at sill z0, optional transom light above and a stone surround"""
    a, b = sc - width / 2, sc + width / 2
    zt = z0 + height + transom
    W.holes.append((a, b, z0, zt))
    W.rect_w(W.mb, a, b, z0, zt, G_W, GLASS)
    db, fw, d, w0 = W.db, 0.10, 0.06, G_W
    W.box(db, a, b, w0, w0 + d, zt - fw, zt, DARK, "Yz")
    W.box(db, a, b, w0, w0 + d, z0, z0 + 0.25, DARK, "YZ")
    if transom:
        W.box(db, a, b, w0, w0 + d, z0 + height - 0.05, z0 + height + 0.05, DARK, "YzZ")
    for k in range(leaves + 1):
        s = a + width * k / leaves
        W.box(db, s - fw / 2, s + fw / 2, w0, w0 + d, z0, z0 + height, DARK, "YxX")
    for k in range(leaves):                       # mid rail of each leaf
        s0, s1 = a + width * k / leaves, a + width * (k + 1) / leaves
        W.box(db, s0, s1, w0, w0 + d, z0 + height * 0.45, z0 + height * 0.45 + 0.08, DARK, "YzZ")
    if surround:
        sw = surround
        W.box(W.mb, a - sw, a, OFF, OFF + 0.06, z0, zt, STONE, "YxX")
        W.box(W.mb, b, b + sw, OFF, OFF + 0.06, z0, zt, STONE, "YxX")
        W.box(W.mb, a - sw, b + sw, OFF, OFF + 0.06, zt, zt + sw, STONE, "YzxX")
        W.box(W.mb, a - sw - 0.10, b + sw + 0.10, OFF, OFF + 0.16, zt + sw, zt + sw + 0.14, STONE, "YzZxX")


def bay_column(W, k, floors, basement="win", lint=(0.28, 0.25), sill2=None):
    """one window column at grid coordinate k: floors from {'b', 1, 2, 'a'}"""
    s = W.sc(k)
    if 1 in floors:
        window(W, s, F1[0], F1[1], W1, lintel=lint[0])
    if 2 in floors:
        window(W, s, sill2 or F2[0], F2[1], W2, lintel=lint[1])
    if "a" in floors:
        window(W, s, AT[0], AT[1], WA)
    if "b" in floors:
        g = max(W.ground(s, 0.6), W.ground(s))
        z0 = max(BS[0], g + 0.20)
        if BS[1] - z0 > 0.35:
            if basement == "louvre":
                louvre(W, s, z0, BS[1], WB)
            else:
                window(W, s, z0, BS[1], WB, sill=False, rail=False)


# ---- the walls (CCW grid points; ext = +OFF at a convex corner, -OFF at a concave one). z0 None = from the ground.
P_SW, P_SE = (U_W, V_S), (U_E, V_S)
WALLS = {
    "S": Wall("S", P_SW, P_SE, "S", OFF, OFF, None, Z_PAR),
    "E": Wall("E", P_SE, (U_E, V_AN), "E", OFF, OFF, None, Z_PAR),
    "E_WING": Wall("E_WING", (U_E, V_AN), (U_E, V_N), "E", -OFF, OFF, None, Z_NE_N, "E"),
    "N_WING": Wall("N_WING", (U_E, V_N), (U_LE, V_N), "N", OFF, 0.0, None, Z_NE_N),
    "N_REAR": Wall("N_REAR", (U_LE, V_N), (U_W, V_N), "N", 0.0, OFF, None, Z_LOWPAR),
    "W_REAR": Wall("W_REAR", (U_W, V_N), (U_W, V_AS2), "W", OFF, 0.0, None, Z_LOWPAR),
    "W": Wall("W", (U_W, V_AS2), P_SW, "W", 0.0, OFF, None, Z_PAR),
    "N_ATTIC": Wall("N_ATTIC", (U_E, V_AN), (U_AW, V_AN), "N", OFF, OFF, 10.95, Z_PAR),
    "E_LOWBLOCK": Wall("E_LOWBLOCK", (U_LE, V_AN), (U_LE, V_N), "N", -OFF, OFF, 10.60, Z_LOWPAR),
    "N_ATTICSTEP": Wall("N_ATTICSTEP", (U_AW, V_AS2), (U_W, V_AS2), "N", -OFF, OFF, Z_LOW - 0.05, Z_PAR),
    "W_ATTIC": Wall("W_ATTIC", (U_AW, V_AN), (U_AW, V_AS2), "W", OFF, -OFF, Z_LOW - 0.05, Z_PAR),
}
WS, WE = WALLS["S"], WALLS["E"]

# ---- S face (Fifth Ave): 7 bays, the portico on the middle three (see header)
for k in S_BAYS:
    flo = ["b", 1, "a"] + ([] if k in ORIEL_BAYS else [2])
    bay_column(WS, k, flo, basement="louvre")
window(WS, WS.sc(AXIS), F2[0], F2[1], W2, lintel=0.25)                    # floor 2 over the entrance
door(WS, WS.sc(AXIS), Z_PORCH, 1.70, 2.60, transom=0.82, surround=0.22)   # head 9.57
# ---- E face: 7 columns; floor-1 flat windows on 4 of them, the canted bay window over the 2nd-4th (built below)
for k in E_BAYS:
    bay_column(WE, k, ([] if k < 291.0 else ["b"]) + [2, "a"] + ([1] if k in E_F1 else []))
_ge = max(WE.ground(WE.sc(288.8), 0.6), WE.ground(WE.sc(288.8)))
louvre(WE, WE.sc(288.8), max(BS[0] - 0.40, _ge + 0.10), BS[1], 2.60)      # wide dark basement opening (Google E)
# ---- W face (6 m from Fifth Neville): same rhythm; the attic only over the front range
for k in W_BAYS:
    if k < V_AS2:
        bay_column(WALLS["W"], k, ["b", 1, 2, "a"])
    elif k == W_FIREDOOR:          # floor-2 door out onto the fire-escape landing (11.20), lintel like the windows
        WR = WALLS["W_REAR"]
        bay_column(WR, k, ["b", 1])
        sd = WR.sc(k)
        door(WR, sd, 11.20, 1.00, 2.30, transom=0.45, leaves=1)         # head 13.95 = floor-2 window heads
        WR.box(WR.mb, sd - 0.62, sd + 0.62, OFF, OFF + 0.03, 13.95, 14.20, STONE, "YZzxX")
    else:
        bay_column(WALLS["W_REAR"], k, ["b", 1, 2])
# ---- rear: NE one-storey wing (basement + floor 1), W-rear block N face (the shed covers its E part at grade)
for k in (-39.40, -36.00, -32.60):
    bay_column(WALLS["N_WING"], k, ["b", 1])
WN = WALLS["N_WING"]
door(WN, WN.sc(-29.40), WN.ground(WN.sc(-29.4)) + 0.10, 1.00, 2.20, leaves=1)       # rear service door (assumed)
bay_column(WALLS["E_WING"], 308.60, ["b", 1])
for k in (-50.30, -47.10, -43.90):
    bay_column(WALLS["N_REAR"], k, ["b", 1, 2] if k < SHED[0] - 0.8 else [2])
# ---- upper rear faces over the wing roof and the low W-rear roof (terrace)
for k in (-29.80, -33.00, -36.20, -39.40):
    bay_column(WALLS["N_ATTIC"], k, [2, "a"], sill2=11.60)
bay_column(WALLS["E_LOWBLOCK"], 308.60, [2], sill2=11.60)
for k in (296.78, 299.84, 302.90):
    bay_column(WALLS["W_ATTIC"], k, ["a"])
bay_column(WALLS["N_ATTICSTEP"], AXIS - 9.80, ["a"])
bay_column(WALLS["N_ATTICSTEP"], AXIS - 7.40, ["a"])

# ---- skins: stone base to the water table, brick above; copings, attic band, dentils under the main cornice
CORNICE_WALLS = {"S", "E", "W", "W_REAR", "N_REAR", "N_ATTIC", "E_LOWBLOCK"}
ATTIC_WALLS = {"S", "E", "W", "N_ATTIC", "N_ATTICSTEP", "W_ATTIC"}
for nm, W in WALLS.items():
    zt = W.z1
    if W.z0 is None:
        zb = W.gmin() - 0.40
        skin(W, zb, Z_WT, STONE, OFF + BASE_P)
        W.box(W.mb, W.s0 - (0.08 if W.s0 < 0 else -0.08), W.s1 + (0.08 if W.s1 > W.L else -0.08),
              OFF - 0.02, OFF + BASE_P + 0.08, Z_WT - 0.20, Z_WT, STONE, "yYZzxX")        # water table cap
        skin(W, Z_WT, zt)
    else:
        skin(W, W.z0, zt)
    # coping on the parapet / skin (attic and low parapets), the wing gets a stone cornice band instead
    cw = PAR_W if zt == Z_PAR else LOWPAR_W
    if nm in ("E_WING", "N_WING"):
        W.box(W.mb, W.s0 - 0.10 * (W.s0 < 0), W.s1 + 0.10 * (W.s1 > W.L), -0.02, OFF + 0.22, zt - 0.30, zt, STONE,
              "yYZzxX")
    else:
        W.box(W.mb, W.s0 - (0.06 if W.s0 < 0 else -0.06), W.s1 + (0.06 if W.s1 > W.L else -0.06),
              -cw - 0.03, OFF + 0.06, zt, zt + 0.08, STONE, "yYZzxX")
    if nm in ATTIC_WALLS:          # light band just under the parapet top (Street View)
        W.box(W.mb, W.s0, W.s1, OFF - 0.02, OFF + 0.05, Z_ROOF - 0.12, Z_ROOF + 0.06, STONE, "YZzxX")
    if nm in CORNICE_WALLS:        # bed moulding + dentil course under the main cornice (Street View)
        W.box(W.db, W.s0, W.s1, OFF - 0.02, OFF + 0.22, Z_CORN0 - 0.10, Z_CORN0, STONE, "YzxX")
        n = int((W.s1 - W.s0 - 0.3) / 0.30)
        for k in range(n + 1):
            s = W.s0 + 0.15 + k * (W.s1 - W.s0 - 0.30) / n
            W.box(W.db, s - 0.07, s + 0.07, OFF, OFF + 0.16, Z_CORN0 - 0.30, Z_CORN0 - 0.10, STONE, "YzxX")
        W.box(W.mb, W.s0, W.s1, OFF - 0.02, OFF + 0.04, Z_CORN0 - 0.62, Z_CORN0 - 0.45, STONE, "YZzxX")   # architrave
    W.mb.obj(f"F_{nm}_skin", f"FACADE_{W.cs}")
    W.db.obj(f"F_{nm}_detail", "TRIM_DETAIL", collide=False)

# ================================================================== portico: porch, stairs, columns, entablature
po, po_d = MB(), MB()
V_SKIN = V_S - OFF                       # S skin plane (grid v)
PU0, PU1, PV0 = AXIS - 4.25, AXIS + 4.25, PORT_V0 - 0.41      # porch deck (to the outer plinths; bay 3 / 5
#   floor-1 windows sit just outside it in Street View)
g_po = min(gzu(u, PV0 - 0.5) for u in (PU0, AXIS, PU1))
gbox(po, PU0, PU1, PV0, V_SKIN, g_po - 0.30, Z_PORCH, STONE, "xXyZ")
# columns: square plinth, torus, tapered shaft, echinus, abacus (Tuscan, ~0.72 m at the foot)
for u in COLS:
    gbox(po, u - 0.475, u + 0.475, V_COL - 0.475, V_COL + 0.475, Z_PORCH, Z_PORCH + 0.25, STONE, "xXyYZ")
    cyl(po, u, V_COL, 0.44, 0.44, Z_PORCH + 0.25, Z_PORCH + 0.40, STONE, 16, "Z")
    cyl(po, u, V_COL, 0.36, 0.31, Z_PORCH + 0.40, Z_PORT_BOT - 0.42, STONE, 16)
    cyl(po, u, V_COL, 0.33, 0.41, Z_PORT_BOT - 0.42, Z_PORT_BOT - 0.27, STONE, 16, "z")
    gbox(po, u - 0.45, u + 0.45, V_COL - 0.45, V_COL + 0.45, Z_PORT_BOT - 0.27, Z_PORT_BOT, STONE, "xXyYz")
# solid stone balustrade panels between the outer and inner plinths (square relief) and along the porch sides
for ua, ub in ((COLS[0] + 0.475, COLS[1] - 0.475), (COLS[2] + 0.475, COLS[3] - 0.475)):
    gbox(po, ua, ub, PV0 + 0.05, PV0 + 0.35, Z_PORCH, Z_PORCH + 0.95, STONE, "xXyYZ")
    um = (ua + ub) / 2
    gbox(po_d, um - 0.28, um + 0.28, PV0 + 0.01, PV0 + 0.05, Z_PORCH + 0.20, Z_PORCH + 0.76, STONE, "xXyZz")
    gbox(po_d, um - 0.16, um + 0.16, PV0 - 0.01, PV0 + 0.01, Z_PORCH + 0.32, Z_PORCH + 0.64, STONE, "xXyZz")
for u0 in (PU0, PU1 - 0.30):
    gbox(po, u0, u0 + 0.30, PV0 + 0.35, V_SKIN, Z_PORCH, Z_PORCH + 0.95, STONE, "xXZ")
# stairs (Street View: u -42.5..-38.5) between stone cheek blocks, three handrails
SU0, SU1, TREAD = AXIS - 2.00, AXIS + 2.00, 0.32
g_st = gzu(AXIS, PV0 - 3.2)
n_r = max(2, round((Z_PORCH - g_st) / 0.172))
rise = (Z_PORCH - g_st) / n_r
for k in range(n_r - 1):                 # step k top = Z_PORCH - (k + 1) * rise
    v1 = PV0 - k * TREAD
    gbox(po, SU0, SU1, v1 - TREAD, v1, g_st - 0.30, Z_PORCH - (k + 1) * rise, STONE, "xXyZ")
v_bot = PV0 - (n_r - 1) * TREAD
for ua, ub in ((SU0 - 1.20, SU0), (SU1, SU1 + 1.20)):
    gbox(po, ua, ub, v_bot, PV0, g_st - 0.30, Z_PORCH + 0.15, STONE, "xXyZ")
    gbox(po, ua - 0.05, ub + 0.05, v_bot - 0.05, PV0, Z_PORCH + 0.15, Z_PORCH + 0.27, STONE, "xXyZz")
for u in (SU0 + 0.12, AXIS, SU1 - 0.12):
    for vv, zz in ((PV0 + 0.30, Z_PORCH), (v_bot + 0.15, g_st)):
        gbox(po_d, u - 0.025, u + 0.025, vv - 0.025, vv + 0.025, zz, zz + 0.90, DARK, "xXyY")
    slant_bar(po_d, Vector((*G(u, PV0 + 0.30), Z_PORCH + 0.90)), Vector((*G(u, v_bot + 0.15), g_st + 0.90)),
              EU, 0.025, 0.025, DARK)
# entablature on the massing's pediment volume: dark frieze with light triglyphs, cornice, raking cornices
ZF0, ZF1 = 13.74, 14.42
V_FR = PORT_V0 - 0.02
gbox(po, PORT_U0, PORT_U1, V_FR, PORT_V0, ZF0, ZF1, DARK, "yzZ")
for uu, sgn in ((PORT_U0, -1), (PORT_U1, 1)):
    u0, u1 = (uu - 0.02, uu) if sgn < 0 else (uu, uu + 0.02)
    gbox(po, u0, u1, V_FR, V_SKIN, ZF0, ZF1, DARK, "xX"[sgn > 0] + "zZ")
NTRI = 14
for k in range(NTRI):
    u = PORT_U0 + 0.30 + (PORT_U1 - PORT_U0 - 0.60) * k / (NTRI - 1)
    gbox(po_d, u - 0.17, u + 0.17, V_FR - 0.05, V_FR, ZF0, ZF1, STONE, "xXyZ")
for uu, sgn in ((PORT_U0, -1), (PORT_U1, 1)):
    for k in range(5):
        v = V_FR + 0.30 + (V_SKIN - V_FR - 0.60) * k / 4
        u0, u1 = (uu - 0.07, uu - 0.02) if sgn < 0 else (uu + 0.02, uu + 0.07)
        gbox(po_d, u0, u1, v - 0.17, v + 0.17, ZF0, ZF1, STONE, "xXyYZ")
gbox(po, PORT_U0, PORT_U1, V_FR - 0.02, PORT_V0, ZF0 - 0.06, ZF0, STONE, "yz")        # taenia
# horizontal cornice (front + returns), 0.42 out, top at the measured 15.04, soffit 14.62
ZC0, ZC1 = 14.62, 15.04
gbox(po, PORT_U0 - 0.42, PORT_U1 + 0.42, PORT_V0 - 0.42, PORT_V0, ZC0, ZC1, STONE, "xXyzZ")
gbox(po, PORT_U0 - 0.42, PORT_U0, PORT_V0, V_SKIN, ZC0, ZC1, STONE, "xzZ")
gbox(po, PORT_U1, PORT_U1 + 0.42, PORT_V0, V_SKIN, ZC0, ZC1, STONE, "XzZ")
gbox(po, PORT_U0 - 0.30, PORT_U1 + 0.30, PORT_V0 - 0.30, PORT_V0, ZC0 - 0.20, ZC0, STONE, "xXyz")   # bed moulding
# raking cornices along both pediment slopes, proud of the tympanum
pu_mid = 0.5 * (PORT_U0 + PORT_U1)
for ue in (PORT_U0 - 0.30, PORT_U1 + 0.30):
    t = (ue - PORT_U0) / (pu_mid - PORT_U0) if ue < pu_mid else (PORT_U1 - ue) / (PORT_U1 - pu_mid)
    ze = Z_PORT_EAVE + (Z_PORT_RIDGE - Z_PORT_EAVE) * t
    A = Vector((*G(ue, PORT_V0 - 0.21), ze - 0.18))
    B = Vector((*G(pu_mid, PORT_V0 - 0.21), Z_PORT_RIDGE - 0.12))
    slant_bar(po, A, B, EV, 0.21, 0.24, STONE, "xyYzZ")
po.obj("F_Portico", "FACADE_S")
po_d.obj("F_Portico_detail", "TRIM_DETAIL", collide=False)

# ================================================================== oriels (S floor 2, bays 2 and 6) + E bay window
ob, ob_d = MB(), MB()


def oriel_s(uc):
    """three-light oriel, light painted frame, glass inset 0.06, metal hood, corbelled base (S face)"""
    hw, dep = 1.25, 0.60
    u0, u1, v0, v1 = uc - hw, uc + hw, V_SKIN - dep, V_SKIN
    gbox(ob, u0, u1, v0, v1, 10.85, 11.30, STONE, "xXyz")                    # apron
    gbox(ob, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1, 11.30, 11.38, STONE, "xXyzZ")   # sill
    gbox(ob, u0, u1, v0, v1, 13.72, 14.08, STONE, "xXy")                     # frieze
    gbox(ob, u0 + 0.01, u1 - 0.01, v0 + 0.06, v1, 11.38, 13.72, GLASS, "xXy")  # glass box (sides inset off the posts)
    for u in (u0, u0 + 0.62, u1 - 0.62, u1 - 0.10):                          # posts (front)
        gbox(ob, u, u + 0.10, v0, v0 + 0.10, 11.38, 13.72, STONE, "xXyY")
    for vv in (v0 + 0.10, v1 - 0.12):                                        # side posts
        for u in (u0, u1 - 0.10):
            gbox(ob, u, u + 0.10, vv, vv + 0.10, 11.38, 13.72, STONE, "xXyY")
    gbox(ob_d, u0 + 0.05, u1 - 0.05, v0 + 0.02, v0 + 0.06, 13.05, 13.11, STONE, "yzZ")
    gbox(ob, u0 - 0.10, u1 + 0.10, v0 - 0.10, v1, 14.08, 14.24, MROOF, "xXyzZ")   # hood
    gbox(ob, u0 + 0.05, u1 - 0.05, v0 + 0.05, v1, 10.55, 10.85, STONE, "xXyz")    # corbel
    for u in (u0 + 0.25, u1 - 0.25):                                              # brackets
        gbox(ob, u - 0.10, u + 0.10, v0 + 0.15, v1, 10.15, 10.55, STONE, "xXyz")


for uc in ORIEL_BAYS:
    oriel_s(uc)
# E face floor-1 bay window (Google 3D from the E): canted, three-sided, 3.4 m base on the skin, 2.0 m front plane
#   0.70 m out, 45-degree side lights; corbelled stone base, stone head, metal hood
U_SK = U_E + OFF
vc = E_BAYWIN
R2 = math.sqrt(2.0)


def bay_ring(d, uw=U_SK - 0.02):
    """CCW plan ring of the canted bay offset outward by d (wall edge kept at uw)"""
    uf = U_SK + 0.70 + d
    return [(uw, vc - 1.70 + (uw - U_SK) - d * R2), (uf, vc - 1.00 + d * (1 - R2)),
            (uf, vc + 1.00 - d * (1 - R2)), (uw, vc + 1.70 - (uw - U_SK) + d * R2)]


def plan_prism(mb, ring, z0, z1, m, edges=(0, 1, 2), top=False, bottom=False):
    P = lambda u, v, z: Vector((*G(u, v), z))
    n = len(ring)
    for i in edges:
        (ua, va), (ub, vb) = ring[i], ring[(i + 1) % n]
        nrm = EU * (vb - va) - EV * (ub - ua)
        mb.face([P(ua, va, z0), P(ub, vb, z0), P(ub, vb, z1), P(ua, va, z1)], nrm, m)
    if top:
        mb.face([P(u, v, z1) for u, v in ring], EZ, m)
    if bottom:
        mb.face([P(u, v, z0) for u, v in ring], -EZ, m)


plan_prism(ob, bay_ring(-0.10), 5.90, 6.30, STONE, bottom=True)            # corbel
plan_prism(ob, bay_ring(0.0), 6.30, 6.90, STONE, top=True, bottom=True)     # base / apron
plan_prism(ob, bay_ring(-0.06), 6.90, 9.62, GLASS)                         # three lights
plan_prism(ob, bay_ring(0.0), 9.62, 10.00, STONE, bottom=True)             # head
plan_prism(ob, bay_ring(0.10), 10.00, 10.16, MROOF, top=True, bottom=True)  # hood
for u, v in bay_ring(-0.04, U_SK + 0.06):                                  # corner posts
    gbox(ob, u - 0.06, u + 0.06, v - 0.06, v + 0.06, 6.90, 9.62, STONE, "xXyY")
gbox(ob, U_SK + 0.58, U_SK + 0.70, vc - 0.05, vc + 0.05, 6.90, 9.62, STONE, "xXyY")   # front mullion
rr = bay_ring(-0.05)
for i in range(3):                                                         # meeting rails
    (ua, va), (ub, vb) = rr[i], rr[i + 1]
    A3, B3 = Vector((*G(ua, va), 0)), Vector((*G(ub, vb), 0))
    t = (B3 - A3).normalized()
    nrm = Vector((t.y, -t.x, 0))
    frame_box(ob_d, A3, t, nrm, EZ, 0.06, (B3 - A3).length - 0.06, 0.0, 0.03, 8.40, 8.46, DARK, "YzZ")
ob.obj("F_Oriels", "FACADE_S")
ob_d.obj("F_Oriels_detail", "TRIM_DETAIL", collide=False)

# ================================================================== roofs: chimney, terrace housing + railing, units
rf, rf_d = MB(), MB()
# (no chimney: the facade pass's slim stack behind the pediment was contradicted by 24 raw returns at roof level over
#   its footprint and by the pano sight line, which clears the parapet only at ~20.3 m there; REVIEW.md defect 3)
# terrace access / exhaust housing on the low W-rear roof against the attic step (lidar returns 16.5-17.0)
HU0, HU1, HV0, HV1, HZ = -47.00, -44.50, V_AS2 + OFF, 297.00, 16.80
gbox(rf, HU0, HU1, HV0, HV1, Z_LOW - 0.05, HZ, METAL, "xXYZ")
gbox(rf, HU0 - 0.05, HU1 + 0.05, HV0, HV1 + 0.05, HZ, HZ + 0.06, METAL, "xXYZz")
gbox(rf, HU0 - 0.04, HU0, HV1 - 1.60, HV1 - 0.60, Z_LOW, Z_LOW + 2.10, DARK, "xyYZ")       # door to the terrace
# terrace railing (lidar line of 15.5 returns at u ~-50.3, v 294-310) + paving on the low roof
RU, RV0, RV1 = -50.30, 294.00, 310.20
gbox(rf_d, RU - 0.025, RU + 0.025, RV0, RV1, Z_LOW + 0.88, Z_LOW + 0.93, DARK, "xXyYZz")
gbox(rf_d, RU - 0.02, RU + 0.02, RV0, RV1, Z_LOW + 0.45, Z_LOW + 0.48, DARK, "xXZz")
for k in range(int((RV1 - RV0) / 1.5) + 1):
    v = RV0 + min(k * 1.5, RV1 - RV0)
    gbox(rf_d, RU - 0.025, RU + 0.025, v - 0.025, v + 0.025, Z_LOW, Z_LOW + 0.88, DARK, "xXyY")
gbox(rf, RU + 0.05, U_LE - LOWPAR_W - 0.02, V_AS2 + OFF, V_N - LOWPAR_W - 0.02, Z_LOW, Z_LOW + 0.04, STONE, "Z")
# rooftop units: louvre slats on the S sides, fans on top of the big one
UNITS = {r[0]: r[1:] for r in MS["UNITS"]}
for nm, (u0, u1, v0, v1, zt) in UNITS.items():
    if nm in ("M_RoofDuct", "M_RoofPipe"):
        continue
    for k in range(4):
        z = Z_ROOF + 0.35 + k * 0.22
        gbox(rf_d, u0 + 0.15, u1 - 0.15, v0 - 0.04, v0, z, z + 0.08, DARK, "yZz")
u0, u1, v0, v1, zt = UNITS["M_RoofUnit2"]
for uu in (u0 + 1.2, u1 - 1.2):
    cyl(rf_d, uu, (v0 + v1) / 2, 0.45, 0.45, zt, zt + 0.35, DARK, 10, "Z")
rf.obj("F_Roof", "ROOFS")
rf_d.obj("F_Roof_detail", "TRIM_DETAIL", collide=False)

# ---- NE wing roof: limestone coping on its exposed E and N edges, following the roof slope (Google 3D N / NE)
wc = MB()


def wbox(mb, u0, u1, v0, v1, z0, ztop, m, sides="xXyYzZ"):
    """grid box with a planar sloped top ztop(u, v)"""
    P = lambda u, v, z: Vector((*G(u, v), z))
    F = {"x": ([P(u0, v0, z0), P(u0, v1, z0), P(u0, v1, ztop(u0, v1)), P(u0, v0, ztop(u0, v0))], -EU),
         "X": ([P(u1, v0, z0), P(u1, v1, z0), P(u1, v1, ztop(u1, v1)), P(u1, v0, ztop(u1, v0))], EU),
         "y": ([P(u0, v0, z0), P(u1, v0, z0), P(u1, v0, ztop(u1, v0)), P(u0, v0, ztop(u0, v0))], -EV),
         "Y": ([P(u0, v1, z0), P(u1, v1, z0), P(u1, v1, ztop(u1, v1)), P(u0, v1, ztop(u0, v1))], EV),
         "z": ([P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0)], -EZ),
         "Z": ([P(u0, v0, ztop(u0, v0)), P(u1, v0, ztop(u1, v0)), P(u1, v1, ztop(u1, v1)), P(u0, v1, ztop(u0, v1))],
               EZ)}
    for k in sides:
        mb.face(*F[k], m)


_cop = lambda u, v: MS["ne_top"](u, v) + 0.15
wbox(wc, U_E - 0.30, U_E + OFF + 0.08, V_AN + OFF, V_N - 0.30, Z_NE_N, _cop, STONE, "xXyZz")      # E edge
wbox(wc, U_LE + OFF, U_E + OFF + 0.08, V_N - 0.30, V_N + OFF + 0.08, Z_NE_N, _cop, STONE, "xXyYZz")  # N edge
wc.obj("F_WingCoping", "ROOFS")

# ---- exterior steel stair (fire escape) on the W-rear wall, from the raw lidar (REVIEW.md defect 2): a landing at
#   11.20 against the wall (u -53.65..-52.54, v 304.3..306.8, the floor-2 door at v 305.96 opens onto it), one 42-degree
#   flight N down to a landing at 7.75 (v 310.4..311.6), then an assumed last flight N to grade under the tree crown
#   (lidar can't see it). Landings, treads and stringers collide; rails are trim detail.
fe, fe_d = MB(), MB()
FU0, FU1 = -53.65, U_W - OFF                  # outer edge, skin plane
FZ1, FZ2 = 11.20, 7.75
FV0, FV1, FV2, FV3 = 304.30, 306.80, 310.40, 311.60
SU_0, SU_1 = FU0 + 0.08, FU1 - 0.06            # flight width between the stringers
g_fe = gzu(0.5 * (FU0 + FU1), 315.0)


def flight(v0, z0, v1, z1):
    """straight flight down N from (v0, z0) to (v1, z1): stringers + treads (bar grating), returns the tread count"""
    n_r = max(2, round((z0 - z1) / 0.18))
    rise, run = (z0 - z1) / n_r, (v1 - v0) / (n_r - 1)
    for k in range(1, n_r):
        zt = z0 - k * rise
        gbox(fe, SU_0, SU_1, v0 + (k - 1) * run, v0 + k * run + 0.02, zt - 0.04, zt, DARK, "yYzZ")
    for u in (SU_0 - 0.03, SU_1 + 0.03):
        slant_bar(fe, Vector((*G(u, v0), z0 - 0.12)), Vector((*G(u, v1), z1 - 0.12)), EU, 0.03, 0.12, DARK,
                  "yYzZ")
    return n_r


gbox(fe, FU0, FU1, FV0, FV1, FZ1 - 0.08, FZ1, DARK, "xyYzZ")                 # upper landing (grating)
gbox(fe, FU0, FU1, FV2, FV3, FZ2 - 0.08, FZ2, DARK, "xyYzZ")                 # lower landing
for vb in (FV0 + 0.25, FV1 - 0.25):                                          # brackets under the landings
    slant_bar(fe, Vector((*G(FU1, vb), FZ1 - 0.90)), Vector((*G(FU0 + 0.05, vb), FZ1 - 0.10)), EV, 0.03, 0.04, DARK)
for vb in (FV2 + 0.25, FV3 - 0.25):
    slant_bar(fe, Vector((*G(FU1, vb), FZ2 - 0.90)), Vector((*G(FU0 + 0.05, vb), FZ2 - 0.10)), EV, 0.03, 0.04, DARK)
n1 = flight(FV1, FZ1, FV2, FZ2)
v_foot = FV3 + (FZ2 - g_fe) / math.tan(math.radians(42))
n2 = flight(FV3, FZ2, v_foot, g_fe)
for u in (SU_0 - 0.03, SU_1 + 0.03):                                         # posts under the last flight's top
    gbox(fe, u - 0.04, u + 0.04, FV3 - 0.06, FV3 + 0.02, g_fe - 0.10, FZ2 - 0.08, DARK, "xXyY")
# rails 1.07 m: landings' outer edges and S end, along both flights (outer side; both sides past the building corner)
RH = 1.07
for v0, v1, z in ((FV0, FV1, FZ1), (FV2, FV3, FZ2)):
    gbox(fe_d, FU0, FU0 + 0.05, v0, v1, z + RH - 0.05, z + RH, DARK, "xXyYzZ")
    gbox(fe_d, FU0, FU0 + 0.04, v0, v1, z + 0.50, z + 0.54, DARK, "xXzZ")
    for vv in (v0, 0.5 * (v0 + v1), v1 - 0.05):
        gbox(fe_d, FU0, FU0 + 0.05, vv, vv + 0.05, z, z + RH - 0.05, DARK, "xXyY")
gbox(fe_d, FU0, FU1, FV0, FV0 + 0.05, FZ1 + RH - 0.05, FZ1 + RH, DARK, "yYzZ")
gbox(fe_d, FU0, FU1, FV0, FV0 + 0.04, FZ1 + 0.50, FZ1 + 0.54, DARK, "yYzZ")
for (v0, z0, v1, z1), us in (((FV1, FZ1, FV2, FZ2), (FU0 + 0.025,)),
                             ((FV3, FZ2, v_foot, g_fe), (FU0 + 0.025, FU1 - 0.04))):
    for u in us:
        slant_bar(fe_d, Vector((*G(u, v0), z0 + RH - 0.03)), Vector((*G(u, v1), z1 + RH - 0.03)), EU, 0.025, 0.025,
                  DARK)
        gbox(fe_d, u - 0.025, u + 0.025, v1 - 0.05, v1, z1, z1 + RH - 0.03, DARK, "xXyY")
fe.obj("F_FireEscape", "FACADE_W")
fe_d.obj("F_FireEscape_rails", "TRIM_DETAIL", collide=False)
print("FIRE ESCAPE risers", n1, n2, "foot v", round(v_foot, 2), "grade", round(g_fe, 2))

# ---- rear shed (bike storage per the 2016 renovation): coping, dark doors on its N and W faces
sh = MB()
hu0, hu1, hv0, hv1, hz = SHED
gbox(sh, hu0 - 0.05, hu1 + 0.05, V_N + OFF, hv1 + 0.05, hz, hz + 0.08, STONE, "xXyYZ")
gbox(sh, (hu0 + hu1) / 2 - 1.50, (hu0 + hu1) / 2 + 1.50, hv1, hv1 + 0.03,
     gzu((hu0 + hu1) / 2, hv1 + 1) + 0.02, gzu((hu0 + hu1) / 2, hv1 + 1) + 2.60, DARK, "xXYZ")
gbox(sh, hu0 - 0.03, hu0, hv1 - 2.0, hv1 - 1.0, gzu(hu0 - 1, hv1 - 1.5) + 0.02, gzu(hu0 - 1, hv1 - 1.5) + 2.20, DARK,
     "xyYZ")
sh.obj("F_RearShed", "FACADE_N")

# ---- sign: dark plaque on the base near the SE corner (Street View; wording not legible)
sb = MB()
sgu = -27.60
gbox(sb, sgu - 0.40, sgu + 0.40, V_SKIN - BASE_P - 0.05, V_SKIN - BASE_P, 5.00, 5.45, DARK)
sign = sb.obj("SIGN_1", "SIGNS", collide=False)
sign["text"] = "(dark plaque on the stone base by the SE corner; wording not legible in Street View)"


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all_objs(c):
    out = list(c.objects)
    for chl in c.children:
        out += _all_objs(chl)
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
mats = sorted({s.material.name for o in _all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("MATS", len(mats), mats)
print("GRADES porch", round(g_po, 2), "stair", round(g_st, 2), "risers", n_r, "rise", round(rise, 3),
      "stair foot v", round(v_bot, 2))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
