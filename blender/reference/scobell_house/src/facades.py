# Scobell House (OSM way/27591482) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/scobell_house.blend \
#       --python blender/reference/scobell_house/src/facades.py
# 1. re-execs massing.py (rebuilds SCOBELL_HOUSE_MASSING; no verify / save), 2. rebuilds every other child collection
# of SCOBELL_HOUSE (facades, roofs, trim + fire-escape detail, sign), 3. box UVs, 4. lidar check, save.
# Every facade is a skin a few cm proud of its massing wall with recessed openings, all under the 0.9-1.0 m eaves, so
# the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2022, pano A in the court 2.7 m S of the S wall (about u 237-238): headings 300 / 331 (tilted up) /
#     340 / 20; pano B at the court's E end (about u 258, v -606): headings 230 / 262 / 320; pano C on the Skibo Dr
#     path W of the W gable: heading 75 (+ zoom on the gable). The only "N side" pano is an indoor sphere (lounge).
#     Google 3D obliques: the tiles landed on the wrong place again (Donner / Gesling), not used.
#   Walls: buff / tan brick (not stone) over a rubble FIELDSTONE base with a light cast-stone water table at the First
#     floor line; the ground-floor windows sit low in the stone, almost at the walk. Brick corner strips (quoin
#     panels). Punched double-hung windows with cast-stone sills, dark green frames.
#   S face centre bay: big green multi-pane windows on the First and Second floors, a wider window on the Third,
#     small square windows either side inside outlined brick panels; downspouts flank it. Side sections: singles and a
#     pair at each end. Lidar: the wall returns have a 2 m gap at u 238.5-240.5 on both upper rows = the big windows,
#     centred on the building (u 239.43).
#   W gable: dark green steel fire escape (landings at the First / Second / Third floor doors, switchback flights down
#     to the S, last flight to grade at the SW), glazed doors behind the landings, a window column N of the centre, one
#     Third-floor window S of it, a ground window in the stone, a fan-shaped louvred vent with a brick arch under the
#     apex, a brick band at the eave line.
#   S face near the SE corner: yellow sign "ALL DRIVERS TURN OFF ENGINES / BUILDING AIR INTAKE LOCATED NEARBY".
#   Not seen: the N face (behind the lawn trees; assumed to repeat the S module, see NOTES) and the E gable (assumed
#     like the W gable without the fire escape).
#   After review (REVIEW.md, Google 3D): E gable has three window columns (ridge line +-2.2 m); the N face's W half has
#     a second pair instead of two singles (E half mirrored, assumed); short ground windows; skin() no longer leaves
#     reveal ledges where a hole is split between the stone and brick skins (N door); fire-escape mid platforms 0.55 m N.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +28.96 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "scobell_house", "SCOBELL_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
ROOF, WALL, roof_z = MS["ROOF"], MS["WALL"], MS["roof_z"]
U0, U1, V0, V1 = WALL["u0"], WALL["u1"], WALL["v0"], WALL["v1"]
UC = 0.5 * (U0 + U1)                                 # 239.425, the S centre bay axis (lidar gap 238.5-240.5)
VR = ROOF["vr"]                                      # -597.10, ridge / gable centre


def under(v):
    """roof slab underside at v"""
    return roof_z(v) - ROOF["t"]


# ---- levels. Fire-escape landings (lidar) 26.9 / 29.8 / 32.7 = First / Second / Third floors; the First-floor door
# sits on the water table in Street View. Ground floor ~24.0, its windows low in the stone base.
Z_WT0, Z_WT1 = 26.60, 26.80          # cast-stone water table (top of the fieldstone base)
FLOORS = (26.9, 29.8, 32.7)
ROW_G_HEAD = 26.45
ROW_1 = (27.75, 29.30)
ROW_2 = (30.65, 32.20)
ROW_3 = (33.55, 35.00)               # tight under the soffit (35.37 at the wall), as in Street View
ROWS = (ROW_1, ROW_2, ROW_3)
BIG = ((27.55, 29.55), (30.45, 32.45))          # centre-bay lounge windows, First + Second floor
SMALL = ((28.75, 29.35), (31.65, 32.25), (34.30, 34.85))
OFF_S, OFF_B, G_W = 0.10, 0.06, 0.03            # stone skin / brick skin / glass plane (w, m outward of the wall)
WIN_W = 1.00

BRICK, STONE_M, CAST, GLASS = "MAT_BuffBrick", "MAT_Fieldstone", "MAT_CastStone", "MAT_GlassDark"
FRAME, DARK, WHITE = "MAT_WindowFrameGreen", "MAT_MullionDark", "MAT_WhiteMetal"

# window columns on the long faces (u), symmetric about UC: end pairs, three singles per side, the centre bay
U_PAIRS = [223.16, 224.56, 254.30, 255.70]
U_SINGLES = [228.36, 231.46, 234.56, 244.30, 247.40, 250.50]
U_SMALL = [UC - 2.3, UC + 2.3]
U_DOWNSPOUT = [226.30, 233.40, 245.45, 252.55]     # Street View: outboard of the singles next to the centre bay
U_N_CENTRE = [238.10, 240.75]        # N face centre: assumed two singles (not seen)
U_DOOR_N = 253.9                     # N face: assumed entrance under the lidar object at u 252.1-255.7

V_GABLE_N, V_GABLE_S = -594.6, -599.6   # gable window columns (W gable photo: N column; one Third-floor S window)
V_GABLE_E = (VR + 2.2, VR, VR - 2.2)    # (after review) E gable: three columns, Google 3D heading 240
# (after review) N face, Google 3D close views of the W half (heading 151): end pair, downspout, then a second pair
# where the S face has two singles; the E half is mirrored about UC (assumed, behind the lawn crown)
U_N_PAIRS = [229.2, 230.6, 2 * UC - 230.6, 2 * UC - 229.2]
U_N_SINGLES = [234.56, 244.30]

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
for m in list(bpy.data.materials):
    if m.users == 0:
        bpy.data.materials.remove(m)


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


mat(STONE_M, (0.47, 0.45, 0.42), 0.95)                    # rubble fieldstone base (shared with Henderson / Boss)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # water table, sills, arch ring (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(FRAME, (0.10, 0.22, 0.17), 0.5)                       # dark green sashes, doors, fire escape (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                  # gutters, downspouts (shared)
mat(WHITE, (0.88, 0.88, 0.86), 0.45, 0.3)                 # roof vents, hatch curb, entrance hood (shared)
mat("MAT_SignYellow", (0.86, 0.70, 0.12), 0.5)            # the yellow engine-off sign (sign node only)
assert all(n in bpy.data.materials for n in (BRICK, "MAT_RoofShingle", "MAT_Soffit"))   # from massing.py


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

    def v_at(s, sc):
        """grid v at wall position s (gable walls only)"""
        (ua, va), (ub, vb) = s.a, s.b
        return va + (vb - va) * sc / s.L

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
            # (after review, Boss House fix) a hole clipped by this skin's band continues in the next skin: no sill /
            # soffit / jamb reveal at a clipped edge, otherwise the stacked stone + brick skins leave a ledge across
            # the opening (N door at the water table)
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
        if not clip[3]:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)


def window(W, sc, width, za, zh, off, rail=True, sill=True):
    """punched double-hung window centred at s = sc: hole in the skin, dark glass, dark green frame with a meeting rail,
    a cast-stone sill"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    gw = G_W
    W.mb.rect_w(a, b, za, zh, gw, 1, GLASS)
    fw, d = 0.06, 0.05
    W.db.box(a, b, gw, gw + d, zh - fw, zh, FRAME, "FD")
    W.db.box(a, b, gw, gw + d, za, za + fw, FRAME, "FT")
    W.db.box(a, a + fw, gw, gw + d, za, zh, FRAME, "FR")
    W.db.box(b - fw, b, gw, gw + d, za, zh, FRAME, "FL")
    if rail:
        zr = za + (zh - za) * 0.52
        W.db.box(a, b, gw, gw + d, zr - 0.03, zr + 0.03, FRAME, "FTD")             # meeting rail (double hung)
    if width > 1.3:
        W.db.box(sc - 0.04, sc + 0.04, gw, gw + d, za, zh, FRAME, "FLR")          # centre mullion
    if sill:
        W.db.box(a - 0.06, b + 0.06, 0.0, off + 0.06, za - 0.08, za + 0.005, CAST, "FTLR")


def big_window(W, sc, width, za, zh, off):
    """the centre-bay lounge windows: a heavy green frame, two mullions, a transom at 70 % and small upper lights"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    gw = G_W
    W.mb.rect_w(a, b, za, zh, gw, 1, GLASS)
    fw, d = 0.09, 0.06
    W.db.box(a, b, gw, gw + d, zh - fw, zh, FRAME, "FD")
    W.db.box(a, b, gw, gw + d, za, za + fw, FRAME, "FT")
    W.db.box(a, a + fw, gw, gw + d, za, zh, FRAME, "FR")
    W.db.box(b - fw, b, gw, gw + d, za, zh, FRAME, "FL")
    zt = za + (zh - za) * 0.70
    W.db.box(a, b, gw, gw + d, zt - 0.04, zt + 0.04, FRAME, "FTD")                    # transom
    for k in (1, 2):                                                                    # two mullions (3 lights)
        x = a + (b - a) * k / 3
        W.db.box(x - 0.04, x + 0.04, gw, gw + d, za, zh, FRAME, "FLR")
    for k in range(1, 9):                                                               # upper muntins (9 small lights)
        if k % 3 == 0:
            continue
        x = a + (b - a) * k / 9
        W.db.box(x - 0.015, x + 0.015, gw, gw + 0.03, zt, zh, FRAME, "FLR")
    for k in (1, 2):                                                                    # lower muntins (casements)
        z = za + (zt - za) * k / 3
        W.db.box(a, b, gw, gw + 0.03, z - 0.015, z + 0.015, FRAME, "FTD")
    W.db.box(a - 0.08, b + 0.08, 0.0, off + 0.07, za - 0.10, za + 0.005, CAST, "FTLR")   # sill


def door(W, sc, width, zs, height, off, step=True):
    """glazed door: dark green frame, glass upper part, solid lower panel"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    gw = G_W
    zp = zs + 0.95
    W.mb.rect_w(a, b, zp, zt, gw, 1, GLASS)
    W.mb.rect_w(a, b, zs, zp, gw, 1, FRAME)
    d = 0.06
    W.db.box(a, b, gw, gw + d, zt - 0.08, zt, FRAME, "FD")
    W.db.box(a, a + 0.08, gw, gw + d, zs, zt, FRAME, "FR")
    W.db.box(b - 0.08, b, gw, gw + d, zs, zt, FRAME, "FL")
    W.db.box(a, b, gw, gw + d, zp - 0.04, zp + 0.04, FRAME, "FTD")
    W.db.box(b - 0.25, b - 0.19, gw + d, gw + d + 0.05, zs + 0.9, zs + 1.15, WHITE, "FTDLR")   # handle
    if step:   # threshold / step; its top 5 mm over the opening bottom so the two faces don't z-fight
        W.mb.box(a - 0.1, b + 0.1, 0.0, off + 0.3, zs - 0.30, zs + 0.005, CAST, "FTLR")


def downspout(W, s, z0, z1, off):
    W.db.box(s - 0.05, s + 0.05, off, off + 0.10, z0, z1, DARK, "FLR")


def corner_strips(W, z0, z1, off, w_strip=0.55):
    """brick quoin strips at both corners (Street View: a vertical brick panel at each corner), 3 cm proud"""
    for s0, s1 in ((-off, w_strip - off), (W.L + off - w_strip, W.L + off)):
        W.mb.box(s0, s1, off, off + 0.03, z0, z1, BRICK, "FLR")


WT_GAPS = []


def water_table(W, ext):
    cuts = sorted(WT_GAPS)
    s = -ext
    for a, b in cuts + [(W.L + ext, W.L + ext)]:
        W.mb.box(s, a, -0.02, OFF_S + 0.06, Z_WT0, Z_WT1, CAST, "FTDLR")
        s = b
    WT_GAPS.clear()


def ground_row(W, sc, width=WIN_W):
    """a ground-floor window low in the stone (Street View: almost at the walk); left out when grade leaves < 0.4 m"""
    gr = max(W.g(sc - width / 2, 1.0), W.g(sc + width / 2, 1.0))
    # (after review) at most 0.95 m tall, like the S row and the short N ground windows in Google 3D (the N grade
    # is ~0.7 m lower, so grade + 0.12 made 1.5-1.7 m openings that read as doors)
    za = round(max(gr + 0.12, ROW_G_HEAD - 0.95), 2)
    if ROW_G_HEAD - za >= 0.40:
        window(W, sc, width, za, ROW_G_HEAD, OFF_S, rail=False)


# ================================================================== LONG FACES
def long_face(side):
    if side == "S":
        w = Wall("S", (U0, V0), (U1, V0))
        vw = V0
    else:
        w = Wall("N", (U1, V1), (U0, V1))
        vw = V1
    z_soff = under(vw + (-OFF_B if side == "S" else OFF_B)) + 0.01     # soffit at the skin plane
    zg = w.ground(w=1.0) - 0.5
    stone = Wall(f"Stone_{side}", w.a, w.b)

    # ---- columns
    for u in U_PAIRS + (U_SINGLES if side == "S" else U_N_PAIRS + U_N_SINGLES):
        sc = w.s_of(u=u)
        if side == "N" and abs(u - U_DOOR_N) < 1.2:
            pass
        else:
            ground_row(stone, sc)
        for za, zh in ROWS:
            window(w, sc, WIN_W, za, zh, OFF_B)
    if side == "S":
        sc = w.s_of(u=UC)
        for za, zh in BIG:
            big_window(w, sc, 2.30, za, zh, OFF_B)
        window(w, sc, 1.50, *ROW_3, OFF_B)
        ground_row(stone, sc, 1.5)
        for u in U_SMALL:
            sc = w.s_of(u=u)
            for za, zh in SMALL:
                window(w, sc, 0.55, za, zh, OFF_B, rail=False)
            # outlined brick panel round the small-window column (First sill to Second head), 2.5 cm proud
            a, b, z0, z1, t = sc - 0.55, sc + 0.55, 27.45, 32.55, 0.08
            for (s0, s1, za, zb) in ((a, a + t, z0, z1), (b - t, b, z0, z1), (a, b, z0, z0 + t), (a, b, z1 - t, z1)):
                w.db.box(s0, s1, OFF_B, OFF_B + 0.025, za, zb, BRICK, "FTDLR")
    else:
        for u in U_N_CENTRE:
            sc = w.s_of(u=u)
            ground_row(stone, sc)
            for za, zh in ROWS:
                window(w, sc, WIN_W, za, zh, OFF_B)
        # assumed entrance (not seen): a glazed door at grade under a small flat hood, where the lidar shows a 3.5 x
        # 3.3 m surface falling from 27.3 at the wall (hood / canopy or clipped shrubs, NOTES)
        sc = w.s_of(u=U_DOOR_N)
        gr = max(stone.g(sc - 0.6, 1.0), stone.g(sc + 0.6, 1.0)) + 0.15
        door(stone, sc, 1.10, gr, 2.20, OFF_S)
        zt = gr + 2.20
        w.holes.append((sc - 0.55, sc + 0.55, Z_WT1 - 0.01, zt))                       # the door head is above the WT
        WT_GAPS.append((sc - 0.55, sc + 0.55))
        stone.mb.box(sc - 1.0, sc + 1.0, OFF_S, 1.30, zt + 0.06, zt + 0.24, WHITE, "FTDLR")
        for x in (sc - 0.85, sc + 0.85):                                               # brackets under the hood
            stone.db.box(x - 0.03, x + 0.03, OFF_S, OFF_S + 0.6, zt - 0.30, zt + 0.06, DARK, "FTDLR")

    # ---- skins
    skin(stone.mb, -OFF_S, w.L + OFF_S, zg, Z_WT0, stone.holes, STONE_M, OFF_S, G_W)
    water_table(stone, OFF_S + 0.06)
    skin(w.mb, -OFF_B, w.L + OFF_B, Z_WT1, z_soff, w.holes, BRICK, OFF_B, G_W)
    corner_strips(w, Z_WT1, z_soff - 0.02, OFF_B)
    for u in U_DOWNSPOUT:
        sc = w.s_of(u=u)
        downspout(w, sc, Z_WT1, z_soff + 0.05, OFF_B)
        downspout(stone, sc, w.g(sc, 0.5) - 0.1, Z_WT0, OFF_S)
    if side == "S":
        # the yellow engine-off sign on the brick just over the water table, under the E window of the SE pair
        sc = w.s_of(u=255.70)
        sb = MB()
        sb.box(sc - 0.23, sc + 0.23, OFF_B, OFF_B + 0.02, 26.95, 27.27, "MAT_SignYellow")
        ob = bpy.data.objects.new("SIGN_1", sb.mesh("SIGN_1"))
        coll("FACADE_S").objects.link(ob)
        ob.matrix_world = w.M
        ob["text"] = "ALL DRIVERS\nTURN OFF ENGINES\n^BUILDING AIR INTAKE\n^LOCATED NEARBY"
        ob["cm_collide"] = 0
    emit(stone, side)
    emit(w, side)


long_face("S")
long_face("N")


# ================================================================== GABLES
def gable(side):
    if side == "W":
        w = Wall("W", (U0, V1), (U0, V0))
    else:
        w = Wall("E", (U1, V0), (U1, V1))
    stone = Wall(f"Stone_{side}", w.a, w.b)
    zg = w.ground(w=1.0) - 0.5
    ze = min(under(V1 + OFF_B), under(V0 - OFF_B)) + 0.01            # eave line (rect top), 35.34
    s_r = w.s_of(v=VR)
    z_apex = under(VR) + 0.01

    if side == "W":
        sN, sS, sC = w.s_of(v=V_GABLE_N), w.s_of(v=V_GABLE_S), w.s_of(v=VR)
        ground_row(stone, sN)
        ground_row(stone, sC, 0.9)
        for k, (za, zh) in enumerate(ROWS):
            window(w, sN, WIN_W, za, zh, OFF_B)
            door(w, sC, 0.95, FLOORS[k] + 0.01, 2.10, OFF_B, step=False)          # fire-escape doors
        window(w, sS, WIN_W, *ROW_3, OFF_B)
    else:
        # (after review) Google 3D from over Boss House (heading 240, near square on): three window columns, one on
        # the ridge line and one about 2.2 m either side, on every row; the ground floor is not seen (assumed windows)
        for v in V_GABLE_E:
            sc = w.s_of(v=v)
            ground_row(stone, sc)
            for za, zh in ROWS:
                window(w, sc, WIN_W, za, zh, OFF_B)

    skin(stone.mb, -OFF_S, w.L + OFF_S, zg, Z_WT0, stone.holes, STONE_M, OFF_S, G_W)
    water_table(stone, OFF_S + 0.06)
    skin(w.mb, -OFF_B, w.L + OFF_B, Z_WT1, ze, w.holes, BRICK, OFF_B, G_W)
    # gable triangle up to the roof underside (its top edges run 1-3 cm into the slab)
    w.mb.face([(-OFF_B, OFF_B, ze), (w.L + OFF_B, OFF_B, ze), (s_r, OFF_B, z_apex)], (0, 1, 0), BRICK)
    corner_strips(w, Z_WT1, ze - 0.30, OFF_B)
    # brick band at the eave line across the gable (W gable photo), 3 cm proud
    w.db.box(-OFF_B + 0.55, w.L + OFF_B - 0.55, OFF_B, OFF_B + 0.03, ze - 0.30, ze - 0.05, BRICK, "FTDLR")
    # fan-shaped louvred vent with a cast-stone arch ring under the apex (W gable photo; E assumed the same)
    zb, r, n = 36.35, 0.78, 8
    P = [(s_r + r * math.cos(math.pi * k / n), OFF_B + 0.02, zb + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    w.db.face(P, (0, 1, 0), FRAME)
    for k in range(n):                                     # arch ring: n trapezoids, 4 cm proud
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        ri, ro = r, r + 0.16
        Q = [(s_r + ri * math.cos(a0), OFF_B + 0.04, zb + ri * math.sin(a0)),
             (s_r + ro * math.cos(a0), OFF_B + 0.04, zb + ro * math.sin(a0)),
             (s_r + ro * math.cos(a1), OFF_B + 0.04, zb + ro * math.sin(a1)),
             (s_r + ri * math.cos(a1), OFF_B + 0.04, zb + ri * math.sin(a1))]
        w.db.face(Q, (0, 1, 0), CAST)
    for k in range(1, 4):                                  # louvre slats
        z = zb + k * 0.18
        h = math.sqrt(max(r * r - (z - zb) ** 2, 0.0)) - 0.04
        w.db.box(s_r - h, s_r + h, OFF_B + 0.02, OFF_B + 0.06, z - 0.025, z + 0.025, FRAME, "FTD")
    w.db.box(s_r - r - 0.1, s_r + r + 0.1, 0.0, OFF_B + 0.07, zb - 0.08, zb, CAST, "FTLR")     # sill
    emit(stone, side)
    emit(w, side)


gable("W")
gable("E")

# ================================================================== ROOFS + FIRE ESCAPE (world-space builders)
rf = MB()
fe = MB()


def fxyz(mb, P, N, m):
    mb.face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        fxyz(mb, [(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m)
    if "T" in sides:
        fxyz(mb, [(p.x, p.y, z1) for p in c], (0, 0, 1), m)
    if "D" in sides:
        fxyz(mb, [(p.x, p.y, z0) for p in c], (0, 0, -1), m)


R = ROOF
# gutters along both eaves (dark, as the downspouts), downspout heads back to the wall
GT = 0.14
gbox(rf, R["u0"], R["u1"], R["v1"], R["v1"] + GT, roof_z(R["v1"]) - 0.22, roof_z(R["v1"]) - 0.04, DARK)
gbox(rf, R["u0"], R["u1"], R["v0"] - GT, R["v0"], roof_z(R["v0"]) - 0.22, roof_z(R["v0"]) - 0.04, DARK)
for u in U_DOWNSPOUT:
    for va, vb, ve in ((V1 + OFF_B, R["v1"] + 0.05, R["v1"]), (R["v0"] - 0.05, V0 - OFF_B, R["v0"])):
        zt = roof_z(ve) - ROOF["t"] - 0.02
        gbox(rf, u - 0.05, u + 0.05, va, vb, zt - 0.10, zt, DARK)
# ridge cap
gbox(rf, R["u0"], R["u1"], VR - 0.14, VR + 0.14, R["ridge"] - 0.10, R["ridge"] + 0.04, "MAT_RoofShingle", "SNEWT")
# roof vents (src/roofbumps.py, S slope just below the ridge; Google 3D: two white boxes)
for (u0, u1, v0, v1, ztop) in ((229.9, 230.6, -598.6, -597.5, 38.60), (234.9, 236.5, -598.6, -597.8, 38.50)):
    gbox(rf, u0, u1, v0, v1, roof_z(v0) - 0.05, ztop, WHITE, "SNEWT")
    gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, ztop - 0.06, ztop + 0.02, WHITE, "SNEWTD")   # cap
# glazed roof hatch (u 239.0-239.6, v -598.3..-597.9, 0.2 m proud): white curb, dark glass top on the slope
hu0, hu1, hv0, hv1 = 239.0, 239.6, -598.35, -597.85
gbox(rf, hu0, hu1, hv0, hv1, roof_z(hv0) - 0.05, roof_z(hv1) + 0.16, WHITE, "SNEW")
Pt = [(*G(u, v), roof_z(v) + 0.18) for u, v in ((hu0, hv0), (hu1, hv0), (hu1, hv1), (hu0, hv1))]
fxyz(rf, Pt, (0, 0, 1), GLASS)
ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)
ob["cm_collide"] = 0

# ---- W-gable fire escape (lidar: landings at 26.9 / 29.8 / 32.7, u 220.4-221.5, v -596.3..-597.9; flights at
# v -598..-599.6; Street View: switchback flights descending S, mid-level platforms at the S end, the last flight to grade)
FU0, FU1 = 220.35, U0 - OFF_B - 0.02                  # outer edge .. 2 cm off the brick skin
FUM = 0.5 * (FU0 + FU1)
LV0, LV1 = -598.0, -596.25                            # door landings (v)
MV0, MV1 = -600.1, -599.3                             # mid platforms (v); (after review) lidar flat returns at
#   28.3 in v -599.5..-599.0 and 31.3 in v -600.0..-599.0, flight returns 28.6 @ -599.0, 29.1 @ -598.5, 30.0 @ -598.0
GRATE = 0.06
STEEL = FRAME


def platform(v0, v1, z):
    gbox(fe, FU0, FU1, v0, v1, z - GRATE, z, STEEL)
    for vv in (v0, v1):                                                          # edge channels
        gbox(fe, FU0, FU1, vv - 0.03, vv + 0.03, z - 0.18, z - GRATE, STEEL, "SNEWD")
    gbox(fe, FU0, FU0 + 0.06, v0, v1, z - 0.18, z - GRATE, STEEL, "SNEWD")


def flight(ua, ub, va, za, vb, zb):
    """straight flight between (va, za) and (vb, zb) (za > zb) across ua..ub: two stringers + treads"""
    rise = za - zb
    n = max(2, round(rise / 0.20))
    for k in range(1, n):
        t = k / n
        v = va + (vb - va) * t
        z = za + (zb - za) * t
        dv = 0.13 if vb < va else -0.13
        gbox(fe, ua + 0.04, ub - 0.04, min(v, v + dv), max(v, v + dv), z - 0.035, z, STEEL, "SNEWT")
    for uu in (ua, ub - 0.04):                                                    # stringers (sloped plates)
        A0, B0 = G(uu, va), G(uu, vb)
        A1, B1 = G(uu + 0.04, va), G(uu + 0.04, vb)
        for (P, Q, s_) in ((A0, B0, -1), (A1, B1, 1)):
            nx, ny = G(s_, 0)[0] - G(0, 0)[0], G(s_, 0)[1] - G(0, 0)[1]
            fxyz(fe, [(P[0], P[1], za - 0.22), (Q[0], Q[1], zb - 0.22), (Q[0], Q[1], zb + 0.02), (P[0], P[1], za + 0.02)],
                 (nx, ny, 0), STEEL)


def rail(u0, v0, za, u1, v1, zb, h=1.0, step=1.3):
    """posts + a top rail from (u0, v0, foot za) to (u1, v1, foot zb)"""
    L = math.hypot(u1 - u0, v1 - v0)
    n = max(1, round(L / step))
    for k in range(n + 1):
        t = k / n
        u, v, z = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, za + (zb - za) * t
        gbox(fe, u - 0.02, u + 0.02, v - 0.02, v + 0.02, z, z + h, STEEL, "SNEW")
    nu, nv = -(v1 - v0) / L * 0.025, (u1 - u0) / L * 0.025
    A0, A1 = G(u0 - nu, v0 - nv), G(u1 - nu, v1 - nv)
    B0, B1 = G(u0 + nu, v0 + nv), G(u1 + nu, v1 + nv)
    for hh in (h, h * 0.5):
        z0t, z1t = za + hh, zb + hh
        fxyz(fe, [(A0[0], A0[1], z0t), (A1[0], A1[1], z1t), (B1[0], B1[1], z1t), (B0[0], B0[1], z0t)], (0, 0, 1), STEEL)
        fxyz(fe, [(A0[0], A0[1], z0t - 0.04), (A1[0], A1[1], z1t - 0.04), (A1[0], A1[1], z1t), (A0[0], A0[1], z0t)],
             (A0[0] - B0[0], A0[1] - B0[1], 0), STEEL)
        fxyz(fe, [(B0[0], B0[1], z0t - 0.04), (B1[0], B1[1], z1t - 0.04), (B1[0], B1[1], z1t), (B0[0], B0[1], z0t)],
             (B0[0] - A0[0], B0[1] - A0[1], 0), STEEL)


g_sw = gzG(FUM, -600.4)                               # grade at the foot of the last flight
for k, zf in enumerate(FLOORS):
    platform(LV0, LV1, zf)
    rail(FU0 + 0.03, LV1 + 0.03, zf, FU0 + 0.03, LV0, zf)                                      # outer edge
    rail(FU0 + 0.03, LV1 + 0.03, zf, FU1 - 0.03, LV1 + 0.03, zf)                               # N end, to the wall
    if k > 0:                                                                                   # storey below
        zm = 0.5 * (zf + FLOORS[k - 1])
        platform(MV0, MV1, zm)
        rail(FU0 + 0.03, MV0 + 0.03, zm, FU1 - 0.03, MV0 + 0.03, zm)                           # S end
        rail(FU0 + 0.03, MV1, zm, FU0 + 0.03, MV0 + 0.03, zm)                                  # outer edge
        flight(FU0, FUM, LV0, zf, MV1, zm)                                                      # outer: down to S
        rail(FU0 + 0.03, LV0, zf, FU0 + 0.03, MV1, zm)
        flight(FUM, FU1, MV1, zm, LV0, FLOORS[k - 1])                                           # inner: back down N
    else:                                                                                       # last flight to grade
        flight(FU0, FUM, LV0, zf, -600.6, g_sw + 0.02)
        rail(FU0 + 0.03, LV0, zf, FU0 + 0.03, -600.6, g_sw)
# hangers: diagonal-free simple brackets under each platform's outer edge back to the wall
for zf in FLOORS:
    for vv in (LV1 + 0.1, LV0 - 0.1):
        gbox(fe, FU0 + 0.05, FU1, vv - 0.03, vv + 0.03, zf - 0.55, zf - 0.18, STEEL, "SNEWD")
ob = bpy.data.objects.new("F_FireEscape", fe.mesh("F_FireEscape"))
coll("FIRE_ESCAPE_DETAIL").objects.link(ob)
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
