# Forbes-Craig Apartments (4531 Forbes Ave, OSM way/810153981): facades and roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_craig_apartments.blend \
#       --python blender/reference/forbes_craig_apartments/src/facades.py
# 1. re-execs massing.py (rebuilds FORBES_CRAIG_APARTMENTS_MASSING; no verify / save) and notches M_Main for the
#    recessed Forbes entrance (a lintel block above keeps the roof / lidar fit unchanged),
# 2. rebuilds every other child collection of FORBES_CRAIG_APARTMENTS, 3. box UVs, 4. lidar check, save.
#
# Method (as fairfax_apartments): every exposed face of M_Main gets a brick skin OFF proud of the massing with the
# openings cut out; glass sits G_W proud of the massing (0.10 m reveal). The massing stays the shadow / collider source.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026, Forbes Ave pano XkT5645eNJPRT-E7wUwUew (40.4443567, -79.9490285; ~G (-305.5, 26.5), 13.6 m
#     in front of the S face), headings 337/341, fov 25-100, pitch 0/5/22: 12 bays x 6 rows on the S face, the
#     white portal + 8-riser recessed stair + glazed door in bay 7 from the W (k = 6), the "4531" numerals, two
#     window AC units on floor 1, small vents under the parapet. Bay pitch / sizes from the frame scale
#     (bay pitch 3.00 m from the 36.25 m lidar face width); heights from a pitch / eye-height fit (eye ~6.3).
#   Street View Sep 2026, Forbes Ave pano h-lfrfTpN2-L6zvVWGezWA (40.4442591, -79.9493863), heading 10: the W face
#     (plain brick, one column of 7 narrow stair windows at the stair B bulkhead, the top one in the bulkhead) and
#     the light-grey basement service door at the low W end of the Forbes face (bay k = 0) with a lamp above.
#   Street View Nov 2020, rear alley pano MSayeFhRKL_DCG2T1BjB8Q (40.4447631, -79.949308), heading 161: the N face
#     (8 window columns, 6 rows, the chimney between columns 6 and 7 from the E), 3 window columns on the NW
#     chamfer, the grey rear door under the westmost N column, a downpipe at the N face's W end.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = 18.7 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_craig_apartments", "FORBES_CRAIG_APARTMENTS"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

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


BRICK, ROOF = "MAT_BrickRed", "MAT_RoofMembraneDark"
GLASS, WHITE, STONE, CONC = "MAT_GlassDark", "MAT_WhitePanel", "MAT_CastStone", "MAT_Concrete"
COPING, LOUVRE, METAL, SILVER = "MAT_WhiteMetal", "MAT_Louvre", "MAT_MetalPanel", "MAT_MullionSilver"
BRONZE, RAIL = "MAT_DarkBronze", "MAT_RailSteel"
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # dark residential windows (shared)
mat(WHITE, (0.86, 0.85, 0.81), 0.6)                     # off-white window frames / sashes (shared)
mat(STONE, (0.80, 0.77, 0.69), 0.85)                    # sills, entrance portal, planters (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                      # entrance steps, recess lining, stoop, lintels (shared)
mat(COPING, (0.88, 0.88, 0.86), 0.45, 0.3)              # pale metal parapet coping (shared)
mat(LOUVRE, (0.30, 0.31, 0.31), 0.6, 0.3)               # parapet vents, AC grilles (shared)
mat(METAL, (0.70, 0.71, 0.71), 0.5, 0.3)                # AC units, grey service / rear doors (shared)
mat(SILVER, (0.62, 0.64, 0.66), 0.35, 0.7)              # aluminium entrance door frame (shared)
mat(BRONZE, (0.12, 0.10, 0.08), 0.45, 0.6)              # wall lamps, sidelight panel (shared)
mat(RAIL, (0.16, 0.17, 0.18), 0.5, 0.6)                 # handrail (shared)

# ------------------------------------------------------------------ fresh massing + entrance notch
MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # rebuilds the massing collection (no verify / save)
G = MS["G"]
S_, N_, E_, W_ = MS["S_"], MS["N_"], MS["E_"], MS["W_"]
MAIN_RING = MS["MAIN_RING"]
Z_ROOF, Z_PARAPET, PARAPET_W = MS["Z_ROOF"], MS["Z_PARAPET"], MS["PARAPET_W"]
MCOLL = bpy.data.collections[TOP + "_MASSING"]

OFF, G_W = 0.12, 0.02           # skin plane / glass plane, w outward of the massing wall (0.10 m reveal)

# ---- bays and rows (Street View fits, see header). 12 bays on the Forbes face, pitch 3.00 m, first centre 1.50 m
# from the W corner (last 1.75 m from the E party wall). 6 rows: window 1.40 x 1.29, row centres 6.80 + 2.71 k.
BAY_U = [W_ + 1.50 + 3.00 * k for k in range(12)]
WIN_W, WIN_H = 1.40, 1.29
ROW_C = [6.80 + 2.71 * k for k in range(6)]
ROWS = [(c - WIN_H / 2, c + WIN_H / 2) for c in ROW_C]
# ---- entrance (bay k = 6): white portal 2.80 wide x to 7.88, opening 1.84 x to 7.40, recess 3.00 deep;
# 8 risers (0.176) from the Forbes sidewalk (DEM 3.99) to the landing 5.40; glazed door + dark sidelight at the back.
DOOR_U = BAY_U[6]
REC_A, REC_B = DOOR_U - 0.92, DOOR_U + 0.92
REC_D = 3.00
Z_SW = 3.99
Z_LAND = 5.40
N_RISERS = 8
TREAD = 0.28
Z_REC_TOP = 7.40
PORTAL_W, Z_PORTAL_TOP, PORTAL_P = 0.48, 7.88, 0.15

# notched M_Main + the block above the recess (top = the roof, bottom = the recess ceiling)
old = MCOLL.objects.get("M_Main")
zg_main = old["z_base"]
bpy.data.objects.remove(old, do_unlink=True)
NOTCHED = [(W_, S_), (REC_A, S_), (REC_A, S_ + REC_D), (REC_B, S_ + REC_D), (REC_B, S_)] + MAIN_RING[1:]
MS["prism"]("M_Main", NOTCHED, zg_main, Z_ROOF, BRICK, ROOF)
MS["prism"]("M_EntryLintel", MS["rect"](REC_A, REC_B, S_, S_ + REC_D), Z_REC_TOP, Z_ROOF, BRICK, ROOF, CONC)

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
    return gz(*G(u, v))


def W3(u, v, z):
    return Vector((*G(u, v), z))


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
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [Vector(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def obox(s, o, ex, ey, ez, m, sides="FBTDLR"):
        """oriented box: origin corner o, edge vectors ex (s, 'L'/'R' ends), ey (w, 'B'/'F'), ez (z, 'D'/'T')"""
        o, ex, ey, ez = Vector(o), Vector(ex), Vector(ey), Vector(ez)
        c = [o + ex * i + ey * j + ez * k for k in (0, 1) for j in (0, 1) for i in (0, 1)]
        # c index = i + 2 j + 4 k
        if "F" in sides: s.face([c[2], c[3], c[7], c[6]], ey, m)
        if "B" in sides: s.face([c[0], c[1], c[5], c[4]], -ey, m)
        if "T" in sides: s.face([c[4], c[5], c[7], c[6]], ez, m)
        if "D" in sides: s.face([c[0], c[1], c[3], c[2]], -ez, m)
        if "L" in sides: s.face([c[0], c[2], c[6], c[4]], -ex, m)
        if "R" in sides: s.face([c[1], c[3], c[7], c[5]], ex, m)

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


COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


def put(mb, name, cname, collide=True, props=None):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


# ------------------------------------------------------------------ walls
class Wall:
    """massing wall from grid point a to b (outward = right of a->b); the skin runs s0..s1 (offset-ring corners)."""

    def __init__(s, name, a, b, oa, ob, z1):
        s.name, s.a, s.b = name, a, b
        s.pa, s.pb = W3(*a, 0), W3(*b, 0)
        d = s.pb - s.pa
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0))
        s.s0 = (W3(*oa, 0) - s.pa).dot(s.t)
        s.s1 = (W3(*ob, 0) - s.pa).dot(s.t)
        s.z1 = z1
        s.zg = min(gz(*(s.pa + s.t * (s.L * f) + s.n * 1.0).xy) for f in (0, 0.25, 0.5, 0.75, 1.0)) - 0.30
        s.holes = []          # (s0, s1, z0, z1, kind)
        s.mb, s.db = MB(), MB()

    def P(s, sv, w, z):
        return s.pa + s.t * sv + s.n * w + Vector((0, 0, z))

    def ground(s, sv, w=0.8):
        return gz(*(s.pa + s.t * sv + s.n * w).xy)

    def s_of_u(s, u):
        return (W3(u, s.a[1], 0) - s.pa).dot(s.t)

    def box(s, mb, a, b, w0, w1, z0, z1, m, sides="FBTDLR"):
        mb.obox(s.P(a, w0, z0), s.t * (b - a), s.n * (w1 - w0), Vector((0, 0, z1 - z0)), m, sides)

    def rect_w(s, mb, a, b, z0, z1, w, m):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(a, w, z0), s.P(b, w, z0), s.P(b, w, z1), s.P(a, w, z1)], s.n, m)


def build_skin(W, m=BRICK):
    cuts = sorted({W.s0, W.s1} | {c for h in W.holes for c in (h[0], h[1]) if W.s0 < c < W.s1})
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-5:
            continue
        mid = (a + b) / 2
        hs = sorted((h for h in W.holes if h[0] <= mid <= h[1]), key=lambda h: h[2])
        z = W.zg
        for h in hs:
            if h[2] > z:
                W.rect_w(W.mb, a, b, z, h[2], OFF, m)
            z = max(z, h[3])
        if W.z1 > z:
            W.rect_w(W.mb, a, b, z, W.z1, OFF, m)
    for (a, b, z0, z1, kind) in W.holes:
        if kind == "open":            # export pass (review 1): the portal jambs / lintel cover these edges
            continue
        w0 = G_W
        mb = W.mb
        mb.face([W.P(a, w0, z0), W.P(a, OFF, z0), W.P(a, OFF, z1), W.P(a, w0, z1)], W.t, m)
        mb.face([W.P(b, w0, z0), W.P(b, OFF, z0), W.P(b, OFF, z1), W.P(b, w0, z1)], -W.t, m)
        if kind != "door_lintel":     # export pass (review 5): the concrete lintel's underside is the head
            mb.face([W.P(a, w0, z1), W.P(b, w0, z1), W.P(b, OFF, z1), W.P(a, OFF, z1)], Vector((0, 0, -1)), m)
        if kind not in ("door", "door_lintel"):
            mb.face([W.P(a, w0, z0), W.P(b, w0, z0), W.P(b, OFF, z0), W.P(a, OFF, z0)], Vector((0, 0, 1)), m)


def window(W, sc, row, width=WIN_W, sill=True, rail=True):
    """punched opening: dark glass, off-white frame and meeting rail (detail), cast-stone sill"""
    z0, z1 = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1, "win"))
    W.rect_w(W.mb, a, b, z0, z1, G_W, GLASS)
    fw, fd = 0.07, G_W + 0.05
    d = W.db
    W.box(d, a, b, G_W, fd, z0, z0 + fw, WHITE, "FT")
    W.box(d, a, b, G_W, fd, z1 - fw, z1, WHITE, "FD")
    W.box(d, a, a + fw, G_W, fd, z0 + fw, z1 - fw, WHITE, "FR")
    W.box(d, b - fw, b, G_W, fd, z0 + fw, z1 - fw, WHITE, "FL")
    if rail:                                      # double-hung: meeting rail + the upper sash's stiles
        zm = (z0 + z1) / 2 + 0.03
        W.box(d, a + fw, b - fw, G_W, fd - 0.01, zm - 0.035, zm + 0.035, WHITE, "FTD")
        for x in (a + fw, b - fw - 0.045):
            W.box(d, x, x + 0.045, G_W, G_W + 0.03, zm + 0.035, z1 - fw, WHITE, "F")
    if sill:                                      # projecting sill, 0.12 tall, 0.06 past the jambs
        W.box(W.mb, a - 0.06, b + 0.06, 0.0, OFF + 0.05, z0 - 0.12, z0 + 0.01, STONE, "FTLRD")


def ac_unit(W, sc, row):
    """through-window AC unit on the sill of the lower sash (Street View: floor 1, bays k = 2 and 4)"""
    z0 = row[0]
    a, b = sc - 0.33, sc + 0.33
    W.box(W.db, a, b, G_W - 0.0, OFF + 0.38, z0 + 0.01, z0 + 0.42, METAL, "FTDLR")
    W.rect_w(W.db, a + 0.05, b - 0.05, z0 + 0.06, z0 + 0.36, OFF + 0.385, LOUVRE)


def louvre(W, sc, zc):
    """small vent grille under the parapet, one per top-row window (Street View)"""
    W.holes.append((sc - 0.20, sc + 0.20, zc - 0.09, zc + 0.09, "vent"))
    W.rect_w(W.mb, sc - 0.20, sc + 0.20, zc - 0.09, zc + 0.09, G_W + 0.06, LOUVRE)


def lamp(W, sc, z):
    """small black wall lamp on a bracket"""
    d = W.db
    W.box(d, sc - 0.03, sc + 0.03, OFF, OFF + 0.22, z + 0.30, z + 0.35, BRONZE, "FTDLR")
    W.box(d, sc - 0.10, sc + 0.10, OFF + 0.12, OFF + 0.32, z, z + 0.30, BRONZE, "FTDLR")


# ------------------------------------------------------------------ main ring walls (skin to the parapet top)
OUT = MS["inset"](MAIN_RING, -OFF)                  # skin corners (outward offset ring)
WALLS = {}
_names = ["S", "E", "N", "Notch1", "Notch2", "NW", "W"]
for k, nm in enumerate(_names):
    a, b = MAIN_RING[k], MAIN_RING[(k + 1) % 7]
    WALLS[nm] = Wall(nm, a, b, OUT[k], OUT[(k + 1) % 7], Z_PARAPET)
WS, WE, WN, WNW, WW = WALLS["S"], WALLS["E"], WALLS["N"], WALLS["NW"], WALLS["W"]

# ---- S (Forbes Ave) face: 12 bays x 6 rows; floor 1: entrance at k = 6, service door below the k = 0 bay
for k, u in enumerate(BAY_U):
    sc = WS.s_of_u(u)
    for r, row in enumerate(ROWS):
        if r == 0 and k in (0, 6):
            continue
        window(WS, sc, row)
    louvre(WS, sc, ROWS[5][1] + 0.45)
for k in (2, 4):
    ac_unit(WS, WS.s_of_u(BAY_U[k]), ROWS[0])

# entrance recess (open hole in the skin; the portal covers its edges)
sa, sb = WS.s_of_u(REC_A), WS.s_of_u(REC_B)
WS.holes.append((sa, sb, WS.zg, Z_REC_TOP, "open"))
# basement service door (light grey, panelled overhead-type), sidewalk level at the low W end, k = 0
_sd = WS.s_of_u(BAY_U[0])
Z_SD = WS.ground(_sd, 0.6)
SD_A, SD_B, SD_T = _sd - 1.25, _sd + 1.25, Z_SD + 2.20
WS.holes.append((SD_A, SD_B, Z_SD - 0.30, SD_T, "door_lintel"))
WS.rect_w(WS.mb, SD_A, SD_B, Z_SD - 0.30, SD_T, G_W, METAL)
for j in range(1, 5):                                # panel joints
    zj = Z_SD + 2.20 * j / 5
    WS.box(WS.db, SD_A + 0.03, SD_B - 0.03, G_W, G_W + 0.015, zj - 0.015, zj + 0.015, LOUVRE, "F")
WS.box(WS.mb, SD_A - 0.15, SD_B + 0.15, 0.0, OFF + 0.06, SD_T, SD_T + 0.22, CONC, "FTDLR")   # concrete lintel
lamp(WS, _sd, SD_T + 0.55)

# ---- W face: one column of narrow stair-B windows at the bulkhead (v 49.3), rows 1-6 (row 7 is in the bulkhead)
STAIR_V = 49.30
STAIR_W, STAIR_H = 0.55, 1.10
_ss = (W3(W_, STAIR_V, 0) - WW.pa).dot(WW.t)
for c in ROW_C:
    window(WW, _ss, (c - STAIR_H / 2, c + STAIR_H / 2), width=STAIR_W)

# ---- N (rear) face: 8 columns (3.0 m pitch, the chimney between columns 6 and 7 from the E), 6 rows;
# the grey rear door (stair exit) under the westmost column, with a concrete stoop and a lamp
N_COLS_U = [-293.30, -296.30, -299.30, -302.30, -305.30, -308.00, -312.00, -315.00]
for i, u in enumerate(N_COLS_U):
    sc = WN.s_of_u(u)
    for r, row in enumerate(ROWS):
        if r == 0 and i == 7:
            continue
        window(WN, sc, row)
    louvre(WN, sc, ROWS[5][1] + 0.45)
_rd = WN.s_of_u(N_COLS_U[7])
Z_RD = 5.40                                          # floor 1 (rear ground 5.15-5.20)
WN.holes.append((_rd - 0.48, _rd + 0.48, Z_RD, Z_RD + 2.10, "door"))
WN.rect_w(WN.mb, _rd - 0.48, _rd + 0.48, Z_RD, Z_RD + 2.10, G_W, METAL)
WN.box(WN.db, _rd + 0.30, _rd + 0.36, G_W, G_W + 0.06, Z_RD + 0.95, Z_RD + 1.05, SILVER, "FTDLR")   # push bar / handle
WN.box(WN.mb, _rd - 0.80, _rd + 0.80, 0.0, OFF + 1.10, WN.ground(_rd) - 0.20, Z_RD, CONC, "FTLR")  # stoop
lamp(WN, _rd, Z_RD + 2.45)
# downpipe at the N face's W end (Street View Nov 2020)
_dp = WN.s_of_u(-316.05)
WN.box(WN.db, _dp - 0.05, _dp + 0.05, OFF + 0.03, OFF + 0.13, WN.zg + 0.3, Z_PARAPET - 0.2, LOUVRE, "FLR")

# ---- NW chamfer: 3 columns (Street View Nov 2020: 1.75, 4.9 and 10.1 m from the notch end), 6 rows
for sv in (1.75, 4.90, 10.10):
    sc = sv
    for row in ROWS:
        window(WNW, sc, row)
    louvre(WNW, sc, ROWS[5][1] + 0.45)

for W in WALLS.values():
    build_skin(W)

# ------------------------------------------------------------------ entrance: portal, recess lining, stair, door
eb, ed = MB(), MB()
uS = WS.t                                            # along the S face (+u in world)
nS = WS.n                                            # outward (-v)
Zb = Z_SW - 0.15


def Ps(u, w, z):
    """point on the S face frame by grid u, w outward of the massing line v = S_"""
    return W3(u, S_, z) + nS * w


def sbox(mb, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
    mb.obox(Ps(u0, w0, z0), uS * (u1 - u0), nS * (w1 - w0), Vector((0, 0, z1 - z0)), m, sides)


# portal: jambs + lintel, PORTAL_P proud of the skin, returns into the opening
PF = OFF + PORTAL_P
# (export pass, review 1: from w 0.0, so the inner faces no longer overlap the M_Main notch sides)
sbox(eb, REC_A - PORTAL_W, REC_A, 0.0, PF, Zb, Z_PORTAL_TOP, STONE, "FTLR")
sbox(eb, REC_B, REC_B + PORTAL_W, 0.0, PF, Zb, Z_PORTAL_TOP, STONE, "FTLR")
sbox(eb, REC_A, REC_B, 0.0, PF, Z_REC_TOP, Z_PORTAL_TOP, STONE, "FTD")
# recess lining (light concrete / plaster), just inside the massing notch
for u, sgn in ((REC_A + 0.01, 1), (REC_B - 0.01, -1)):
    eb.face([Ps(u, 0.0, Zb), Ps(u, -REC_D, Zb), Ps(u, -REC_D, Z_REC_TOP), Ps(u, 0.0, Z_REC_TOP)], uS * sgn, CONC)
eb.face([Ps(REC_A, -REC_D + 0.01, Z_LAND), Ps(REC_B, -REC_D + 0.01, Z_LAND), Ps(REC_B, -REC_D + 0.01, Z_REC_TOP),
         Ps(REC_A, -REC_D + 0.01, Z_REC_TOP)], nS, CONC)
# stair: 8 risers from the sidewalk to the landing, inside the portal (side profile extruded across the opening)
w_first = OFF + 0.05                                 # first riser just behind the portal front
rise = (Z_LAND - Z_SW) / N_RISERS
poly = [(w_first, Zb)]                               # staircase side profile (w, z), risers vertical
for i in range(N_RISERS):
    w = w_first - TREAD * i
    zt = Z_SW + rise * (i + 1)
    poly.append((w, zt))
    poly.append((w - TREAD if i < N_RISERS - 1 else -REC_D, zt))
poly.append((-REC_D, Zb))
L_ = [Ps(REC_A + 0.01, w, zz) for w, zz in poly]
R_ = [Ps(REC_B - 0.01, w, zz) for w, zz in poly]
eb.face(L_, -uS, CONC)
eb.face(R_, uS, CONC)
n = len(poly)
for i in range(n):
    j = (i + 1) % n
    (wa, za), (wb, zb2) = poly[i], poly[j]
    if abs(za - zb2) < 1e-6:                          # horizontal edge: tread (up) or bottom (down)
        nrm = Vector((0, 0, 1)) if i != n - 1 else Vector((0, 0, -1))
    else:                                            # vertical edge: riser faces outward (+w) or back (-w)
        nrm = nS if zb2 > za else -nS
    eb.face([L_[i], L_[j], R_[j], R_[i]], nrm, CONC)
# door unit at the back: dark sidelight (W) + single glazed aluminium door (E), frame to 7.30
DU1 = REC_B - 0.04
DU0 = DU1 - 0.95
SL0 = DU0 - 0.28
wd = -REC_D + 0.02
eb.face([Ps(SL0, wd, Z_LAND), Ps(DU1, wd, Z_LAND), Ps(DU1, wd, 7.30), Ps(SL0, wd, 7.30)], nS, GLASS)
sbox(ed, SL0, DU0, wd, wd + 0.03, Z_LAND, 7.30, BRONZE, "F")         # sidelight (dark panel)
for u0, u1 in ((SL0 - 0.06, SL0), (DU0 - 0.03, DU0 + 0.05), (DU1 - 0.06, DU1)):
    sbox(ed, u0, u1, wd, wd + 0.06, Z_LAND, 7.30, SILVER, "FLR")
sbox(ed, SL0 - 0.06, DU1, wd, wd + 0.06, 7.24, 7.30, SILVER, "FD")
sbox(ed, DU0 + 0.05, DU1 - 0.06, wd, wd + 0.05, Z_LAND, Z_LAND + 0.20, SILVER, "FT")     # kick rail
sbox(ed, DU0 + 0.05, DU1 - 0.06, wd, wd + 0.05, 7.12, 7.18, SILVER, "FTD")               # top rail
sbox(ed, DU0 + 0.12, DU0 + 0.15, wd + 0.05, wd + 0.12, Z_LAND + 0.80, Z_LAND + 1.20, SILVER, "FTDLR")  # pull
# ceiling light panel in the recess soffit
sbox(ed, DOOR_U - 0.35, DOOR_U + 0.35, -1.60, -1.15, Z_REC_TOP - 0.03, Z_REC_TOP - 0.005, COPING, "D")
# handrail on the W side wall of the recess (wall-mounted, 0.90 above the nosings)
hr = MB()
_u = REC_A + 0.07
pts = [(w_first - 0.05, Z_SW + 0.90 + rise), (w_first - TREAD * (N_RISERS - 1), Z_LAND + 0.90),
       (-REC_D + 0.30, Z_LAND + 0.90)]
for (wa, za), (wb, zb2) in zip(pts, pts[1:]):
    p0, p1 = Ps(_u, wa, za), Ps(_u, wb, zb2)
    hr.obox(p0 - uS * 0.02 - Vector((0, 0, 0.02)), p1 - p0, uS * 0.04, Vector((0, 0, 0.04)), RAIL, "FBTD")
# flanking planters (white concrete boxes against the facade, Street View)
for u0, u1 in ((REC_A - PORTAL_W - 1.75, REC_A - PORTAL_W), (REC_B + PORTAL_W, REC_B + PORTAL_W + 1.30)):
    zt = max(gz_uv(u0, 39.6), gz_uv(u1, 39.6)) + 0.47
    sbox(eb, u0, u1, OFF, OFF + 0.62, Zb, zt, STONE, "FTLR")
    sbox(eb, u0 + 0.08, u1 - 0.08, OFF + 0.08, OFF + 0.54, zt - 0.10, zt - 0.09, CONC, "T")   # soil level

# "4531" numerals above the portal (silver metal numerals on the brick: panel in brick so only the letters show)
sg = MB()
sbox(sg, DOOR_U - 0.32, DOOR_U + 0.32, OFF, OFF + 0.02, 8.25, 8.49, BRICK, "FTDLR")

# ------------------------------------------------------------------ W bulkhead + N penthouse: flush brick skins
# Export pass (review 4): the stair B bulkhead (W) and the elevator penthouse (N) rise flush from the wall as one
# brick face (W pano, Google 3D), so the skin carries on up their outer faces at OFF from the parapet top and the
# main coping ring skips those two spans. The 7th stair window is cut into the bulkhead skin like the others.
zc7 = ROW_C[5] + 2.71
Z_BULK_W = MS["zBulk"](W_, 0.0)                      # bulkhead roof line on the W face (the plane falls east)
bu0, bu1, bv0, bv1 = MS["BULK"]
WB = Wall("Bulk", (W_, bv1), (W_, bv0), (W_, bv1), (W_, bv0), Z_BULK_W)
WB.zg = Z_PARAPET
_s7 = (W3(W_, STAIR_V, 0) - WB.pa).dot(WB.t)
window(WB, _s7, (zc7 - STAIR_H / 2, zc7 + STAIR_H / 2), width=STAIR_W)
build_skin(WB)
pu0, pu1, pv0, pv1 = MS["PENT"]
WP = Wall("Pent", (pu1, N_), (pu0, N_), (pu1, N_), (pu0, N_), MS["Z_PENT_RIM"])
WP.zg = Z_PARAPET
build_skin(WP)
for W in (WB, WP):                                   # skin end returns (w 0..OFF) under the copings
    for sv, sg_ in ((0.0, -1), (W.L, 1)):
        W.mb.face([W.P(sv, 0.0, Z_PARAPET + 0.06), W.P(sv, OFF, Z_PARAPET + 0.06), W.P(sv, OFF, W.z1 - 0.04),
                   W.P(sv, 0.0, W.z1 - 0.04)], W.t * sg_, BRICK)

# ------------------------------------------------------------------ roofs: copings, chimney cap
rf = MB()


def coping_ring(mb, ring, outer, inner, z0, z1, m, skips=None):
    """coping band between the outer and inner rings (edges parallel to ring's); skips = {edge: [(s0, s1)]}
    leaves gaps (s = distance along the massing edge from ring[i]) closed with end caps."""
    n = len(ring)
    ctr = sum((W3(u, v, 0) for u, v in ring), Vector()) / n
    for i in range(n):
        j = (i + 1) % n
        (ua, va), (ub, vb) = ring[i], ring[j]
        L = math.hypot(ub - ua, vb - va)
        tu, tv = (ub - ua) / L, (vb - va) / L
        so = (outer[i][0] - ua) * tu + (outer[i][1] - va) * tv
        si = (inner[i][0] - ua) * tu + (inner[i][1] - va) * tv

        def at(base, s0, sv):
            return (base[0] + tu * (sv - s0), base[1] + tv * (sv - s0))

        cuts = [None] + [c for ab in sorted((skips or {}).get(i, [])) for c in ab] + [None]
        tw = W3(ub, vb, 0) - W3(ua, va, 0)
        tw.normalize()
        for a, b in zip(cuts[::2], cuts[1::2]):
            oa = outer[i] if a is None else at(outer[i], so, a)
            ia = inner[i] if a is None else at(inner[i], si, a)
            ob = outer[j] if b is None else at(outer[i], so, b)
            ib = inner[j] if b is None else at(inner[i], si, b)
            O0, O1 = W3(*oa, z0), W3(*ob, z0)
            I0, I1 = W3(*ia, z0), W3(*ib, z0)
            dz = Vector((0, 0, z1 - z0))
            mid = (O0 + O1) / 2
            out = Vector(((mid - ctr).x, (mid - ctr).y, 0))
            nrm = Vector((tw.y, -tw.x, 0))
            if nrm.dot(out) < 0:
                nrm = -nrm
            mb.face([O0, O1, O1 + dz, O0 + dz], nrm, m)
            mb.face([I0, I1, I1 + dz, I0 + dz], -nrm, m)
            mb.face([O0 + dz, O1 + dz, I1 + dz, I0 + dz], Vector((0, 0, 1)), m)
            mb.face([O0, O1, I1, I0], Vector((0, 0, -1)), m)
            if a is not None:
                mb.face([O0, I0, I0 + dz, O0 + dz], -tw, m)
            if b is not None:
                mb.face([O1, I1, I1 + dz, O1 + dz], tw, m)


# main ring: 3 cm inner overhang past the parapet's inner face (review 2); gaps over the penthouse (N edge) and
# the bulkhead (W edge), whose skins rise flush (review 4)
_wv = MAIN_RING[6][1]
coping_ring(rf, MAIN_RING, MS["inset"](MAIN_RING, -(OFF + 0.04)), MS["inset"](MAIN_RING, PARAPET_W + 0.03),
            Z_PARAPET - 0.06, Z_PARAPET + 0.06, COPING,
            skips={2: [(E_ - pu1, E_ - pu0)], 6: [(_wv - bv1, _wv - bv0)]})
# penthouse: outer 0.03 off its massing, but over the flush N skin (OFF + 0.04); inner 3 cm past the rim (review 2)
_pr = MS["rect"](pu0, pu1, pv0, pv1)
coping_ring(rf, _pr, [(pu0 - 0.03, pv0 - 0.03), (pu1 + 0.03, pv0 - 0.03), (pu1 + 0.03, pv1 + OFF + 0.04),
                      (pu0 - 0.03, pv1 + OFF + 0.04)], MS["inset"](_pr, MS["PENT_RIM_W"] + 0.03),
            MS["Z_PENT_RIM"] - 0.04, MS["Z_PENT_RIM"] + 0.04, COPING)
cu0, cu1, cv0, cv1 = MS["CHIM"]
Zc = MS["Z_CHIM"]
rf.obox(W3(cu0 - 0.06, cv0 - 0.06, Zc - 0.12), Vector((*G(cu1 - cu0 + 0.12, 0), 0)) - Vector((*G(0, 0), 0)),
        Vector((*G(0, cv1 - cv0 + 0.12), 0)) - Vector((*G(0, 0), 0)), Vector((0, 0, 0.18)), STONE)
# bulkhead coping on its exposed top edges (sloped roof plane)
for (ua, va, ub, vb) in ((bu0, bv0, bu1, bv0), (bu1, bv0, bu1, bv1), (bu1, bv1, bu0, bv1), (bu0, bv1 + 0.05, bu0, bv0 - 0.05)):
    pa = W3(ua, va, MS["zBulk"](ua, va))
    pb = W3(ub, vb, MS["zBulk"](ub, vb))
    e = (pb - pa)
    e2 = Vector((e.x, e.y, 0)).normalized()
    side = Vector((e2.y, -e2.x, 0))
    wo = OFF + 0.04 if ua == ub == bu0 else 0.05     # the W edge covers the flush bulkhead skin
    rf.obox(pa - side * 0.25 + Vector((0, 0, -0.06)), e, side * (0.25 + wo), Vector((0, 0, 0.12)), COPING, "FBTLR")

# ---- roof vents (review 3): each massing curb carries a pair of tan 8-sided mushroom hoods (Google 3D SE oblique),
# caps at the lidar hood tops; plus the light roof hatch mid-roof
VENT_TAN = "MAT_VentTan"
mat(VENT_TAN, (0.72, 0.62, 0.45), 0.6, 0.3)
vh = MB()


def oct_ring(u, v, r, z):
    return [W3(u + r * math.cos(math.radians(22.5 + 45 * k)), v + r * math.sin(math.radians(22.5 + 45 * k)), z)
            for k in range(8)]


def hood(mb, u, v, R):
    zc0, zc1, zt = MS["Z_VENT"] - 0.22, MS["Z_VENT"] - 0.10, MS["Z_VENT"] + 0.05
    rings = [oct_ring(u, v, 0.10, MS["Z_VENT_CURB"] - 0.02), oct_ring(u, v, 0.10, zc0)]   # neck
    cap = [oct_ring(u, v, R, zc0), oct_ring(u, v, R, zc1), oct_ring(u, v, 0.07, zt)]
    c = W3(u, v, 0)
    for A, B in ((rings[0], rings[1]), (cap[0], cap[1]), (cap[1], cap[2])):
        for k in range(8):
            q = [A[k], A[(k + 1) % 8], B[(k + 1) % 8], B[k]]
            rad = (q[0] + q[1]) / 2 - c
            rad.z = 0
            nz = 0.0 if A is not cap[1] else 0.6
            mb.face(q, rad.normalized() + Vector((0, 0, nz)), VENT_TAN)
    mb.face(cap[0], Vector((0, 0, -1)), VENT_TAN)
    mb.face(cap[2], Vector((0, 0, 1)), VENT_TAN)


for (a0, a1, b0, b1) in MS["VENTS"]:
    du, dv = a1 - a0, b1 - b0
    if du >= dv:
        cs = [(a0 + du / 4, (b0 + b1) / 2), (a0 + 3 * du / 4, (b0 + b1) / 2)]
        R = min(0.25, du / 4 - 0.03, dv / 2 - 0.05)
    else:
        cs = [((a0 + a1) / 2, b0 + dv / 4), ((a0 + a1) / 2, b0 + 3 * dv / 4)]
        R = min(0.25, dv / 4 - 0.03, du / 2 - 0.05)
    for (u, v) in cs:
        hood(vh, u, v, R)
# roof hatch 0.9 x 0.9 x 0.15, light grey, near G (-300, 54)
rf.obox(W3(-300.45, 53.55, Z_ROOF), Vector((*G(0.9, 0), 0)), Vector((*G(0, 0.9), 0)), Vector((0, 0, 0.15)), METAL,
        "FBTLR")

# ------------------------------------------------------------------ emit objects
for nm, W in WALLS.items():
    side = {"S": "S", "E": "E", "N": "N", "Notch1": "N", "Notch2": "N", "NW": "N", "W": "W"}[nm]
    put(W.mb, f"F_{nm}", f"FACADE_{side}")
    put(W.db, f"F_{nm}_detail", "WINDOW_DETAIL", collide=False)
put(WB.mb, "F_Bulk", "FACADE_W")
put(WB.db, "F_Bulk_detail", "WINDOW_DETAIL", collide=False)
put(WP.mb, "F_Pent", "FACADE_N")
put(vh, "R_VentHoods", "VENT_DETAIL", collide=False)
put(eb, "F_Entrance", "FACADE_S")
put(ed, "F_Entrance_door", "FACADE_S")
put(hr, "F_Entrance_handrail", "RAIL_DETAIL", collide=False)
put(rf, "R_Copings", "ROOFS")
sob = put(sg, "SIGN_1", "FACADE_S", props={"text": "4531"})

# ------------------------------------------------------------------ box UVs (1 unit = 1 m) on every model mesh
def box_uv(me):
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for p in me.polygons:
        nx, ny, nz = (abs(c) for c in p.normal)
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if nz >= nx and nz >= ny:
                uv[li].uv = (co.x, co.y)
            elif nx >= ny:
                uv[li].uv = (co.y, co.z)
            else:
                uv[li].uv = (co.x, co.z)


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


tris = 0
for o in all_objs(top):
    if o.type == "MESH":
        box_uv(o.data)
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
print("FACADES TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
