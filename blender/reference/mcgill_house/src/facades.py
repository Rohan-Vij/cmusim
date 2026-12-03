# McGill House (OSM way/27591456) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mcgill_house.blend \
#       --python blender/reference/mcgill_house/src/facades.py
# 1. re-execs massing.py (rebuilds MCGILL_HOUSE_MASSING incl. the E chimney eave notch; no verify / save), 2. rebuilds
# every other child collection of MCGILL_HOUSE (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every facade is a skin OFF proud of its massing wall with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# McGill is Boss House's mirror twin across their shared courtyard (blender/reference/boss_house/src/facades.py is the
# template): the chimney breast is on McGill's E wall and the courtyard (stair-hall) face is its W face.
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, pano A on Margaret Morrison St at world (540.5, -332.7) (G u 307.6, v -555.2), heading 155: the
#     N gable straight on behind a street tree. Grey rough-stone ground storey with windows, red brick above, 3 window
#     columns close round the ridge line with blank brick outboard, 3 brick rows, the top row at the eave line, a
#     round-headed louvred vent with a brick arch under the apex. Light sashes, dark glass, stone sills. No sign.
#   Street View Nov 2024, pano B at (522.4, -342.8) (G u 286.9, v -555.1, at the foot of the stair between Boss and
#     McGill), headings 60 / 115 / 130: the N gable and the W (courtyard) face from the NW. The same 3 x 3 brick grid +
#     3 stone-storey windows on the gable; a window AC box in the E column, second row from the top; the W face recedes
#     with regular rows of singles and pairs and a stone base at its N end, which drops into the rising grade.
#   Massing-pass Google 3D obliques (headings 290 / 110): the E chimney breast through the notched eave, two stacks
#     with light caps and a lower saddle, and a small white box on the E slope near the ridge by the S stack.
#   No eye-level view of the E or S faces exists (Street View snaps back to Margaret Morrison St; DTD House hides the
#     E face from the street), so they follow Boss mirrored.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +29.4 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "mcgill_house", "MCGILL_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, ROOF, WALL, CHIM, roof_z = MS["G"], MS["ROOF"], MS["WALL"], MS["CHIM"], MS["roof_z"]
T_SLAB = ROOF["t"]

# ---- levels (CMU Housing: Ground, First, Second, Third). Street View on the N gable: 1 window row in the stone
# storey and 3 in the brick, the top one right at the eave line. Floors ~21.0 / 24.2 / 27.4 / 30.6; rows (sill, head):
ROW_G = (21.85, 23.45)
ROW_1 = (25.00, 26.75)
ROW_2 = (28.20, 29.95)
ROW_3 = (31.30, 32.95)
ROWS_B = (ROW_1, ROW_2, ROW_3)
Z_STONE = 24.00                   # top of the grey stone storey (the first-floor line; buried at the uphill S end)
OFF_S, OFF_B, G_W = 0.15, 0.12, 0.03   # stone skin / brick skin / glass plane (w, metres outward of the massing wall)
WIN_W_S, WIN_W_B = 0.90, 0.95

STONE_M, BRICK, CAST, GLASS = "MAT_Fieldstone", "MAT_BrickRed", "MAT_CastStone", "MAT_GlassDark"
FRAME, WHITE, SOFFIT, SHINGLE = "MAT_MullionDark", "MAT_WhiteMetal", "MAT_Soffit", "MAT_RoofShingle"

# window columns. Gables: 3 columns about the ridge line (Street View: ~2 m apart, blank brick outboard).
U_RIDGE = ROOF["ur"]
U_GABLE = [U_RIDGE - 2.0, U_RIDGE, U_RIDGE + 2.0]
# long faces (v): symmetric about the chimney breast (centre -587.20): a single beside it, then two pairs per half.
# Boss's measured rhythm (its Google 3D heading 60), mirrored: McGill's E (chimney) face takes Boss's W columns and
# its W (courtyard) face Boss's E columns. Street View pano B shows pairs and singles on the W face consistent with it.
V_MID = 0.5 * (CHIM["v0"] + CHIM["v1"])
_half = [3.225, 6.125, 7.925, 11.425, 13.525]          # offsets from V_MID
V_SOUTH = [round(V_MID - d, 3) for d in _half]
V_NORTH = [round(V_MID + d, 3) for d in _half]
V_COLS = sorted(V_SOUTH + V_NORTH)
V_DOWN = [WALL["v0"] + 0.45, WALL["v1"] - 0.45]          # downspouts at the ends of both long faces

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


mat(STONE_M, (0.47, 0.45, 0.42), 0.95)                    # grey rough-stone ground storey (shared with Henderson)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # sills, water table, stack caps (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(FRAME, (0.15, 0.16, 0.17), 0.45, 0.5)                 # louvre back, door frame, downspouts (shared)
mat(WHITE, (0.86, 0.86, 0.84), 0.4, 0.1)                  # white sashes, gutters, roof box + vents (shared)
assert all(n in bpy.data.materials for n in (BRICK, SOFFIT, SHINGLE))   # from massing.py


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

    def uv_at(s, sv):
        """grid (u, v) of wall-local s (on the massing wall plane)"""
        (ua, va), (ub, vb) = s.a, s.b
        f = sv / s.L
        return ua + (ub - ua) * f, va + (vb - va) * f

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
    """Flat skin face at w_out with rectangular holes (a, b, za, zb[, arch_r]); each hole gets reveals back to w_in.
    A hole with arch_r > 0 is round-headed: its rectangle runs to zb, the spring line is zb - r, and the two spandrels
    above the arc are filled here; its side reveals stop at the spring line and the arch soffit is added."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            # (after review) a hole clipped by this skin's band continues in the next skin: no sill / soffit / jamb
            # reveal at a clipped edge, otherwise two stacked skins leave a ledge across the opening (E door slot)
            clip = (h[0] < s0 - 1e-6, h[1] > s1 + 1e-6, h[2] < z0 - 1e-6, h[3] > z1 + 1e-6)
            # (after review, defect 5) a hole flagged "stepped" (6th element, a door on its cast-stone step) gets
            # no bottom reveal: it lay 5 mm under the step top and z-fought with it at the W courtyard door
            if len(h) > 5 and h[5] == "stepped":
                clip = clip[:2] + (True,) + clip[3:]
            H.append((a, b, za, zb, h[4] if len(h) > 4 and h[4] and not clip[3] else 0.0, clip))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb, r, clip) in H:
        zt = zb - r if r > 0 else zb
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zt, 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zt, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if r <= 0:
            if not clip[3]:
                mb.rect_z(a, b, w_in, w_out, zb, -1, m)
            continue
        c = (a + b) / 2
        n = 8
        P = [(c - r * math.cos(math.pi * k / n), zt + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
        for k in range(n):                                   # spandrels (skin plane) + arch soffit
            (s_a, z_a), (s_b, z_b) = P[k], P[k + 1]
            corner = (a, zb) if k < n // 2 else (b, zb)
            mb.face([(corner[0], w_out, corner[1]), (s_a, w_out, z_a), (s_b, w_out, z_b)], (0, 1, 0), m)
            mid_s, mid_z = (s_a + s_b) / 2, (z_a + z_b) / 2
            mb.face([(s_a, w_in, z_a), (s_b, w_in, z_b), (s_b, w_out, z_b), (s_a, w_out, z_a)],
                    (c - mid_s, 0, zt - mid_z), m)


def arch_poly(c, zt, r, n=8):
    return [(c + r * math.cos(math.pi * k / n), zt + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def window(W, sc, width, za, zh, off, stone=False):
    """punched window centred at s = sc: hole in the skin, dark glass, white double-hung sash frame with a meeting
    rail (Street View: light sashes), a cast-stone sill and, in the stone storey, a cast-stone lintel"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    gw = G_W
    W.mb.rect_w(a, b, za, zh, gw, 1, GLASS)
    fw, d = 0.06, 0.05
    W.db.box(a, b, gw, gw + d, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, gw, gw + d, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, gw, gw + d, za, zh, WHITE, "FR")
    W.db.box(b - fw, b, gw, gw + d, za, zh, WHITE, "FL")
    zr = za + (zh - za) * 0.52
    W.db.box(a, b, gw, gw + d, zr - 0.03, zr + 0.03, WHITE, "FTD")               # meeting rail (double hung)
    W.db.box(a - 0.06, b + 0.06, 0.0, off + 0.05, za - 0.07, za + 0.01, CAST, "FTLR")   # sill
    if stone:
        # lintel; its underside starts 1 cm above the opening head so the two faces are not coplanar
        W.mb.box(a - 0.12, b + 0.12, off - 0.01, off + 0.03, zh + 0.01, zh + 0.23, CAST, "FTDLR")


def door(W, sc, width, zs, off, height=2.3, transom=0.5):
    """glazed entrance door(s) with a dark frame, a transom and a cast-stone step"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height + transom
    W.holes.append((a, b, zs, zt, 0.0, "stepped"))          # the step top is the threshold: no bottom reveal
    gw = G_W
    W.mb.rect_w(a, b, zs, zt, gw, 1, GLASS)
    d = 0.06
    W.db.box(a, b, gw, gw + d, zt - 0.06, zt, FRAME, "FD")
    W.db.box(a, b, gw, gw + d, zs + height - 0.03, zs + height + 0.05, FRAME, "FTD")     # transom bar
    W.db.box(a, a + 0.08, gw, gw + d, zs, zt, FRAME, "FR")
    W.db.box(b - 0.08, b, gw, gw + d, zs, zt, FRAME, "FL")
    W.db.box(a, b, gw, gw + d, zs, zs + 0.25, FRAME, "FT")                               # kick rail
    if width > 1.3:
        W.db.box(sc - 0.04, sc + 0.04, gw, gw + d, zs, zs + height, FRAME, "FLR")
    for x in ((sc - 0.25, sc + 0.19) if width > 1.3 else (b - 0.3,)):
        W.db.box(x, x + 0.06, gw + d, gw + d + 0.05, zs + 0.85, zs + 1.25, WHITE, "FTDLR")   # pull
    # step; its top sits 5 mm over the opening's bottom face so the two don't z-fight
    W.mb.box(a - 0.25, b + 0.25, 0.0, off + 0.45, zs - 0.40, zs + 0.005, CAST, "FTLR")
    return a, b


def arched_window(W, sc, width, za, zh, off):
    """tall round-headed window (stair hall): glass rectangle + semicircular head, white frame + glazing bars"""
    r = width / 2
    a, b = sc - r, sc + r
    zt = zh - r
    W.holes.append((a, b, za, zh, r))
    gw = G_W
    W.mb.rect_w(a, b, za, zt, gw, 1, GLASS)
    P = arch_poly(sc, zt, r)
    W.mb.face([(s_, gw, z_) for s_, z_ in P], (0, 1, 0), GLASS)
    fw, d = 0.06, 0.05
    W.db.box(a, a + fw, gw, gw + d, za, zt, WHITE, "FR")
    W.db.box(b - fw, b, gw, gw + d, za, zt, WHITE, "FL")
    W.db.box(a, b, gw, gw + d, za, za + fw, WHITE, "FT")
    W.db.box(a, b, gw, gw + d, zt - 0.03, zt + 0.03, WHITE, "FTD")                  # spring-line transom
    W.db.box(sc - 0.03, sc + 0.03, gw, gw + d, za, zh - 0.02, WHITE, "FLR")         # centre bar
    zr = za + (zt - za) * 0.5
    W.db.box(a, b, gw, gw + d, zr - 0.03, zr + 0.03, WHITE, "FTD")
    W.db.box(a - 0.06, b + 0.06, 0.0, off + 0.05, za - 0.07, za + 0.01, CAST, "FTLR")   # sill
    # cast-stone keystone at the crown
    W.mb.box(sc - 0.12, sc + 0.12, off - 0.01, off + 0.04, zh - 0.02, zh + 0.28, CAST, "FTLR")


def coping(W, spans, ends=False):
    """cast-stone water table on the stone top (24.0). N/S runs pass the corners; E/W runs (ends=True) stop 5 mm
    short of the N/S runs' inner faces so the tops don't overlap coplanar at the corners"""
    for s0, s1 in spans:
        if ends:
            s0, s1 = max(s0, 0.155), min(s1, W.L - 0.155)
        W.db.box(s0, s1, -0.15, OFF_S + 0.05, Z_STONE - 0.08, Z_STONE + 0.08, CAST, "FTDLR")


def downspout(W, s, z0, z1, off):
    W.db.box(s - 0.05, s + 0.05, off, off + 0.10, z0, z1, FRAME, "FLR")


def spans_without(L, cuts, s0, s1):
    """[s0, s1] minus the (a, b) cuts"""
    out, u = [], s0
    for a, b in sorted(cuts):
        if a > u:
            out.append((u, a))
        u = max(u, b)
    if s1 > u:
        out.append((u, s1))
    return out


# ================================================================== GABLES (N: outward +v, street end; S: outward -v)
def ac_unit(W, sc, za):
    """window air-conditioner (CMU Housing: window units) sitting on the sill of the window at s = sc, sill za"""
    W.db.box(sc - 0.31, sc + 0.31, G_W, OFF_B + 0.42, za + 0.01, za + 0.40, WHITE, "FTLR")
    for k in range(4):                                                     # dark side-louvre lines on the front
        z = za + 0.08 + k * 0.08
        W.db.box(sc - 0.25, sc + 0.25, OFF_B + 0.42, OFF_B + 0.43, z, z + 0.025, FRAME, "FTD")


def gable(name, a, b, side, rows_g=True, acs=()):
    w = Wall(name, a, b)
    zg = w.ground(w=1.0) - 0.5
    for u in U_GABLE:
        sc = w.s_of(u=u)
        if rows_g and ROW_G[0] > w.g(sc, 1.0) + 0.3:
            window(w, sc, WIN_W_S, *ROW_G, OFF_S, stone=True)
        for row in ROWS_B:
            if row[0] > w.g(sc, 1.0) + 0.3:
                window(w, sc, WIN_W_B, *row, OFF_B)
                if (u, row) in acs:
                    ac_unit(w, sc, row[0])
    # stone storey + water table; (after review) skipped where the whole stone storey is below grade (S gable,
    # zg 24.58): it was buried junk feeding the collider
    if zg < Z_STONE - 0.08:
        skin(w.mb, -OFF_S, w.L + OFF_S, zg, Z_STONE - 0.08, w.holes, STONE_M, OFF_S, G_W)
        coping(w, [(-OFF_S - 0.05, w.L + OFF_S + 0.05)])
    # brick to the roof underside: a rectangle to the lower eave line, then the gable triangle to the apex
    z_rect = min(roof_z(WALL["u0"]), roof_z(WALL["u1"])) - T_SLAB
    skin(w.mb, -OFF_B, w.L + OFF_B, Z_STONE + 0.08, z_rect, w.holes, BRICK, OFF_B, G_W)
    sA = w.s_of(u=U_RIDGE - (ROOF["ridge"] - T_SLAB - z_rect) / MS["SW"])
    sB = w.s_of(u=U_RIDGE + (ROOF["ridge"] - T_SLAB - z_rect) / MS["SE"])
    sR = w.s_of(u=U_RIDGE)
    zA = ROOF["ridge"] - T_SLAB + 0.03
    w.mb.face([(sA, OFF_B, z_rect), (sB, OFF_B, z_rect), (sR, OFF_B, zA)], (0, 1, 0), BRICK)
    # round-headed louvred vent under the apex (Street View: an arched vent with a brick arch over it)
    sc, r, zv0, zv1 = sR, 0.45, 34.05, 34.95
    w.db.rect_w(sc - r, sc + r, zv0, zv1, OFF_B + 0.012, 1, FRAME)
    w.db.face([(s_, OFF_B + 0.012, z_) for s_, z_ in arch_poly(sc, zv1, r)], (0, 1, 0), FRAME)
    for k in range(6):                                                    # white louvre slats
        z = zv0 + 0.08 + k * 0.17
        hw = r - 0.06 if z < zv1 else math.sqrt(max(r * r - (z - zv1) ** 2, 0.0)) - 0.06
        w.db.box(sc - hw, sc + hw, OFF_B + 0.012, OFF_B + 0.05, z, z + 0.05, WHITE, "FTD")
    w.db.box(sc - r - 0.06, sc + r + 0.06, OFF_B, OFF_B + 0.05, zv0 - 0.07, zv0 + 0.01, CAST, "FTLR")   # sill
    P = arch_poly(sc, zv1, r + 0.12)                                        # brick arch ring (rowlock), proud
    Q = arch_poly(sc, zv1, r)
    for k in range(len(P) - 1):
        w.db.face([(P[k][0], OFF_B + 0.03, P[k][1]), (P[k + 1][0], OFF_B + 0.03, P[k + 1][1]),
                   (Q[k + 1][0], OFF_B + 0.03, Q[k + 1][1]), (Q[k][0], OFF_B + 0.03, Q[k][1])], (0, 1, 0), BRICK)
    emit(w, side)


# Street View pano B: a window AC box in the E column, second row from the top (ROW_2)
gable("Gable_N", (WALL["u1"], WALL["v1"]), (WALL["u0"], WALL["v1"]), "N", acs=[(U_GABLE[2], ROW_2)])
gable("Gable_S", (WALL["u0"], WALL["v0"]), (WALL["u1"], WALL["v0"]), "S")


# ================================================================== LONG FACES (W: outward -u; E: outward +u)
def long_face(name, a, b, side):
    w = Wall(name, a, b)
    zg = w.ground(w=1.0) - 0.5
    cuts_s, cuts_b, cuts_c = [], [], []     # s spans the stone / brick skins and the water table must skip
    band = None                             # (after review) door span: stone runs up to the brick (no slot)
    if side == "E":                  # the chimney breast (massing, brick, 0.45 m proud): skins stop at its sides
        c0, c1 = sorted((w.s_of(v=CHIM["v0"]), w.s_of(v=CHIM["v1"])))
        cuts_s.append((c0, c1))
        cuts_b.append((c0, c1))
        cuts_c.append((c0, c1))
    for v in V_COLS:
        sc = w.s_of(v=v)
        if ROW_G[0] > w.g(sc, 1.0) + 0.3:
            window(w, sc, WIN_W_S, *ROW_G, OFF_S, stone=True)
        for row in ROWS_B:
            if row[0] > w.g(sc, 1.0) + 0.3:
                window(w, sc, WIN_W_B, *row, OFF_B)
    if side == "W":
        # courtyard stair hall at mid-length, mirrored from Boss's courtyard (E) face: the tall round-headed window
        # (seen on Boss in Google 3D) + a courtyard door at grade below it (assumed on both twins)
        sc = w.s_of(v=V_MID)
        zd = max(w.g(sc - 0.8, 1.0), w.g(sc + 0.8, 1.0)) + 0.15
        da, db_ = door(w, sc, 1.5, zd, OFF_B, height=2.3, transom=0.5)
        cuts_c.append((da - 0.25, db_ + 0.25))                           # the door breaks the water table
        band = (da - 0.25, db_ + 0.25, da, db_)
        cuts_s.append(band[:2])
        arched_window(w, sc, 1.40, 27.05, 30.35, OFF_B)
        w.mb.box(da - 0.35, db_ + 0.35, OFF_B - 0.01, OFF_B + 0.10, zd + 2.85, zd + 3.05, CAST, "FTDLR")   # hood
        # (after review, defect 4) window AC units: the stair pano (heading 150) shows white window boxes under at
        # least 4 W-face windows N of the stair hall; CMU Housing lists window AC. 5 units, alternating rows.
        for v_, row in ((V_NORTH[0], ROW_1), (V_NORTH[1], ROW_2), (V_NORTH[2], ROW_1), (V_NORTH[3], ROW_2),
                        (V_NORTH[4], ROW_1)):
            if row[0] > w.g(w.s_of(v=v_), 1.0) + 0.3:
                ac_unit(w, w.s_of(v=v_), row[0])
    zt = (roof_z(WALL["u0"] - OFF_B) if side == "W" else roof_z(WALL["u1"] + OFF_B)) - T_SLAB + 0.03
    for s0, s1 in spans_without(w.L, cuts_s, -OFF_S, w.L + OFF_S):
        skin(w.mb, s0, s1, zg, Z_STONE - 0.08, w.holes, STONE_M, OFF_S, G_W)
    if band:
        # where the water table is cut for the door the stone skin runs on to the brick skin's foot (24.08), so the
        # door is one opening with continuous jambs; a stone cap closes the 3 cm step to the brick skin either side
        skin(w.mb, band[0], band[1], zg, Z_STONE + 0.08, w.holes, STONE_M, OFF_S, G_W)
        for s0, s1 in ((band[0], band[2]), (band[3], band[1])):
            w.mb.rect_z(s0, s1, OFF_B, OFF_S, Z_STONE + 0.08, 1, STONE_M)
    coping(w, spans_without(w.L, cuts_c, -OFF_S - 0.05, w.L + OFF_S + 0.05), ends=True)
    for s0, s1 in spans_without(w.L, cuts_b, -OFF_B, w.L + OFF_B):
        skin(w.mb, s0, s1, Z_STONE + 0.08, zt, w.holes, BRICK, OFF_B, G_W)
    for v in V_DOWN:
        s = w.s_of(v=v)
        downspout(w, s, w.g(s, 0.5) - 0.1, zt - 0.05, OFF_B)
    emit(w, side)


long_face("Wall_W", (WALL["u0"], WALL["v1"]), (WALL["u0"], WALL["v0"]), "W")
long_face("Wall_E", (WALL["u1"], WALL["v0"]), (WALL["u1"], WALL["v1"]), "E")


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


def gdisc(u, v, r, z0, z1, m, n=8):
    P = [G(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    cx, cy = G(u, v)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        fxyz([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
             ((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0), m)
    fxyz([(p[0], p[1], z1) for p in P], (0, 0, 1), m)


R = ROOF
ze_w, ze_e = roof_z(R["u0"]), roof_z(R["u1"])           # 33.43 / 33.43 eave tops
# white half-round gutters on both eaves (the E one broken at the chimney notch), hung on the fascia
GT = 0.14
gE = [(R["v0"], CHIM["v0"] + 0.02), (CHIM["v1"] - 0.02, R["v1"])]
for v0_, v1_ in gE:
    gbox(R["u1"], R["u1"] + GT, v0_, v1_, ze_e - T_SLAB - 0.02, ze_e - 0.06, WHITE)
gbox(R["u0"] - GT, R["u0"], R["v0"], R["v1"], ze_w - T_SLAB - 0.02, ze_w - 0.06, WHITE)
# downspout offsets: gutter outlet back to the wall over each downspout
for v in V_DOWN:
    gbox(R["u0"] - 0.05, WALL["u0"] - OFF_B, v - 0.05, v + 0.05, ze_w - T_SLAB - 0.20, ze_w - T_SLAB - 0.08, FRAME)
    gbox(WALL["u1"] + OFF_B, R["u1"] + 0.05, v - 0.05, v + 0.05, ze_e - T_SLAB - 0.20, ze_e - T_SLAB - 0.08, FRAME)
# ridge cap
gbox(R["ur"] - 0.14, R["ur"] + 0.14, R["v0"], R["v1"], R["ridge"] - 0.10, R["ridge"] + 0.03, SHINGLE, "SNEWT")

# chimney: cast-stone caps on both stacks and the saddle top's flashing line
for v0_, v1_ in CHIM["stacks"]:
    gbox(CHIM["u0"] - 0.05, CHIM["u1"] + 0.05, v0_ - 0.05, v1_ + 0.05, CHIM["top"] - 0.08, CHIM["top"] + 0.02, CAST)
gbox(CHIM["u0"] - 0.03, CHIM["u1"] + 0.03, CHIM["stacks"][1][1], CHIM["stacks"][0][0], CHIM["saddle"] - 0.06,
     CHIM["saddle"] + 0.02, CAST)


# white roof box on the E slope near the ridge, about level with the chimney's S stack (massing-pass Google 3D
# obliques, +-1 m: u ~300.5-301.5, v ~-590..-588); the mirror of Boss's box just W of its ridge. Kept 0.25 m high over
# the slope as on Boss: the 0.25 m lidar grid shows no bump there. Boss's two vent pipes were not seen on McGill.
bu0, bu1, bv0, bv1 = 300.80, 301.40, -589.00, -588.40
Pb = [(*G(u, v), roof_z(u) - 0.05) for u, v in ((bu0, bv0), (bu1, bv0), (bu1, bv1), (bu0, bv1))]
zt_box = roof_z(bu0) + 0.25                        # bu0 is the upslope (ridge-side) edge on the E slope
Pt = [(x, y, zt_box) for x, y, _ in Pb]
for i in range(4):
    A, B, At, Bt = Pb[i], Pb[(i + 1) % 4], Pt[i], Pt[(i + 1) % 4]
    fxyz([A, B, Bt, At], ((B[1] - A[1]), -(B[0] - A[0]), 0), WHITE)
fxyz(Pt, (0, 0, 1), WHITE)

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
