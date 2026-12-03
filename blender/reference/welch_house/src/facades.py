# Welch House (OSM way/27591484) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/welch_house.blend \
#       --python blender/reference/welch_house/src/facades.py
# 1. re-execs massing.py (rebuilds WELCH_HOUSE_MASSING; no verify / save), 2. rebuilds every other child collection of
# WELCH_HOUSE (facades, roofs, detail, sign), 3. box UVs, 4. lidar check, save.
# Every facade is a skin proud of its massing wall with recessed openings, so the massing stays the shadow / collider
# source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Google Street View, Sep 2022 captures along Skibo Drive (N side and round the W end):
#     - pano 11 m off the N wall, heading 151 (square-on to the N face), 100 and 210 (along it);
#     - NE corner, heading 200 (E part of the N face, the corner pilaster, basement windows);
#     - W lane between Scobell and Welch, heading 75 (NW corner, fence, fire escape) and from the NW, heading 150
#       (the W gable with its fire escape and the mechanical yard).
#   N face: pale buff brick over a rubble-fieldstone base with a cast-stone water table; three storeys of dark-bronze
#   punched windows (1-over-1) in a symmetric layout about a central entrance; per side, from the centre: a triplet,
#   a narrow single, a pair, then a plain corner. The entrance: a cast-stone round-arched surround with a fanlight
#   (radial tracery), "WELCH HOUSE" cut in the lintel, a pair of glazed green doors with sidelights, two globe lamps,
#   steps with green handrails. Above it a horizontal oval window with a stone ring in the top row. Corner pilasters
#   and a frieze band of patterned brick under the eave; two dark downspouts; a deep dark-brown eave.
#   Basement windows in the stone base. W gable: a green steel fire escape (three landings) and one window column;
#   a buff louvred fence enclosure (mechanical yard) NW of the gable. The S face (behind the tree belt) and the E gable
#   (1.5-3 m from Hamerschlag House's corner) were not seen: modelled on the N face's rules (see NOTES.md).
#   Window columns and heights: measured on the square-on N pano (horizontal scale from the W corner and the entrance
#   axis, vertical from a pinhole solve, 0.1-0.2 m).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +29.0 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "welch_house", "WELCH_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
ROOF, WALL, CHIM, roof_z = MS["ROOF"], MS["WALL"], MS["CHIM"], MS["roof_z"]
for m in list(bpy.data.materials):                 # the old placeholder (MAT_BrickRed) is orphaned by massing.py
    if m.users == 0:
        bpy.data.materials.remove(m)

U0, U1, V0, V1 = WALL["u0"], WALL["u1"], WALL["v0"], WALL["v1"]
UC = 0.5 * (U0 + U1)              # 238.96: the N entrance axis (the N face is symmetric about it) and the S chimney axis

# ---- levels (Street View pinhole solve on the square-on N pano; CMU: ground floor + First/Second/Third)
ROW_1 = (28.68, 30.38)            # first floor (floor ~27.8)
ROW_2 = (31.70, 33.38)            # second (~30.8)
ROW_3 = (34.62, 36.33)            # third (~33.8), heads 0.6 under the soffit
ROW_G_HEAD = 27.40                # basement windows in the stone base, heads just under the water table
FLOORS = (27.80, 30.82, 33.76)    # fire-escape landings / door sills on the W gable
Z_WT = 27.64                      # water table (cast-stone cap 27.56-27.72 on the fieldstone base)
Z_FRIEZE = 36.40                  # patterned-brick frieze band from here to the soffit
OFF_S, OFF_B, G_W = 0.16, 0.12, 0.02   # stone skin / brick skin / glass plane (w, metres outward of the massing wall)
WIN_W, WIN_N, WIN_E = 1.30, 0.62, 1.10  # regular / narrow / gable window widths
# mechanical enclosure (an L, review defect 1): W leg u 215.0-220.0 x v -619.9..-610.8, E leg along the N face
# u 220.0-231.0 x v -616.70 (behind the N brick skin) .. -610.8; top 28.00
YU0, YUM, YU1, YV0, YVM, YV1, YT = 215.0, 220.0, 231.0, -619.9, -616.70, -610.8, 28.00
in_yard_e = lambda u: YUM - 0.2 < u < YU1 + 0.2       # N-face u range hidden by the E leg

# N/S window columns as offsets from the axis UC (both sides): triplet, narrow, pair (Street View, 0.1 m)
OFF_REG = [3.0, 5.3, 7.4, 12.7, 14.8]
OFF_NAR = [10.05]
OFF_DOWNSPOUT = 9.13

STONE_M, BRICK, CAST, GLASS = "MAT_Fieldstone", "MAT_BuffBrick", "MAT_CastStone", "MAT_GlassDark"
FRAME, DOOR, STEEL = "MAT_DarkBronze", "MAT_DoorGreen", "MAT_DoorGreen"      # rails / fire escape share the door green
LOUVRE_B, LOUVRE, LAMP = "MAT_CastStone", "MAT_DarkBronze", "MAT_CastStone"  # 7 materials in all (draw budget)

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzG(u, v):
    return gz(*G(u, v))


def under(v):
    """roof-slab underside at v (the soffit), so skins stop just below it"""
    return roof_z(v) - ROOF["t"]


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


mat(STONE_M, (0.47, 0.45, 0.42), 0.95)                    # rubble fieldstone base (Henderson's name + colour)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # water table, sills, arch surround, oval ring, lintel
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(FRAME, (0.12, 0.10, 0.08), 0.45, 0.6)                 # dark-bronze window frames, gutters, downspouts, eave, vents
mat(DOOR, (0.12, 0.24, 0.19), 0.5)                        # green entrance doors, fanlight tracery, handrails, fire escape
assert all(n in bpy.data.materials for n in (BRICK, "MAT_RoofShingle"))   # from massing.py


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
        s.holes, s.sholes = [], []       # holes in the brick skin / in the stone skin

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
    """Flat skin face at w_out with rectangular holes (s0,s1,za,zb[,noreveal]); each hole gets reveals back to w_in
    unless it is flagged (the arched entrance and the oval fill their own holes)."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            H.append((a, b, za, zb, len(h) > 4))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb, nr) in H:
        if nr:
            continue
        mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, za, 1, m)


def window(W, sc, width, za, zh, off=OFF_B, stone=False, sash=True):
    """punched window centred at s = sc: hole in the skin, dark glass, a dark-bronze frame with a meeting rail
    (1-over-1 in Street View), a cast-stone sill. stone=True punches the fieldstone skin (basement windows)."""
    a, b = sc - width / 2, sc + width / 2
    (W.sholes if stone else W.holes).append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
    fw, d = 0.06, 0.05
    W.db.box(a, b, G_W, G_W + d, zh - fw, zh, FRAME, "FD")
    W.db.box(a, b, G_W, G_W + d, za, za + fw, FRAME, "FT")
    W.db.box(a, a + fw, G_W, G_W + d, za, zh, FRAME, "FR")
    W.db.box(b - fw, b, G_W, G_W + d, za, zh, FRAME, "FL")
    if sash:
        zr = za + (zh - za) * 0.5
        W.db.box(a, b, G_W, G_W + d, zr - 0.03, zr + 0.03, FRAME, "FTD")
    if not stone:
        # sill; its top sits 1 cm over the opening's bottom reveal so the two faces are not coplanar
        W.db.box(a - 0.05, b + 0.05, 0.0, off + 0.05, za - 0.07, za + 0.01, CAST, "FTLR")


def door(W, sc, width, zs, height=2.1):
    """a single dark service / fire-exit door (W gable landings)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, zs, zs + height))
    W.mb.rect_w(a, b, zs, zs + height, G_W, 1, FRAME)
    W.db.box(b - 0.18, b - 0.10, G_W, G_W + 0.06, zs + 0.95, zs + 1.05, "MAT_CastStone", "FTDLR")   # push bar


def base_and_cap(W, s0, s1, gaps=(), ends=False):
    """fieldstone skin from below grade to the water table, and the cast-stone cap; gaps = (sa, sb) ranges kept open
    (the chimney breast, the entrance). The N/S caps run past the corners; the E/W caps stop 5 mm short of them, so no
    two cap tops overlap coplanar."""
    zg = W.ground(w=1.0) - 0.6
    cuts = sorted(gaps)
    segs, s = [], s0
    for a, b in cuts:
        segs.append((s, a))
        s = b
    segs.append((s, s1))
    for a, b in segs:
        skin(W.mb, a, b, zg, Z_WT - 0.08, W.sholes, STONE_M, OFF_S, G_W)
    ca, cb = (0.105, W.L - 0.105) if ends else (-OFF_S - 0.06, W.L + OFF_S + 0.06)
    segs, s = [], ca
    for a, b in cuts:
        segs.append((s, a))
        s = b
    segs.append((s, cb))
    for a, b in segs:
        W.db.box(a, b, -0.10, OFF_S + 0.06, Z_WT - 0.08, Z_WT + 0.08, CAST, "FTDLR")


def pilasters_and_frieze(W, z_top, ends=(True, True), corner_ext=True, gaps=()):
    """patterned-brick corner pilasters (0.9 m) from the water table to the frieze, and the frieze band to the soffit,
    0.03 proud of the brick skin. N/S runs cover the corners; E/W runs stop at the N/S runs' back faces."""
    p, pw = OFF_B + 0.03, 0.9
    e = OFF_B + 0.03 if corner_ext else OFF_B
    sides0 = "FTDL" if corner_ext else "FTD"
    sides1 = "FTDR" if corner_ext else "FTD"
    if ends[0]:
        W.mb.box(-e, pw, OFF_B, p, Z_WT + 0.08, Z_FRIEZE, BRICK, sides0 + "R")
    if ends[1]:
        W.mb.box(W.L - pw, W.L + e, OFF_B, p, Z_WT + 0.08, Z_FRIEZE, BRICK, sides1 + "L")
    segs, s0 = [], -e
    for a, b in sorted(gaps):
        segs.append((s0, a))
        s0 = b
    segs.append((s0, W.L + e))
    for k, (a, b) in enumerate(segs):
        sd = "FD" + ("L" if corner_ext and k == 0 or k > 0 else "") + ("R" if corner_ext and k == len(segs) - 1 or k < len(segs) - 1 else "")
        W.mb.box(a, b, OFF_B, p, Z_FRIEZE, z_top, BRICK, sd)


def downspout(W, s, z0, z1):
    # 0.08 wide, inside the 0.10 downspout head (F_Roof_detail), so their side faces are not coplanar
    W.db.box(s - 0.04, s + 0.04, OFF_S + 0.02, OFF_S + 0.12, z0, z1, FRAME, "FLR")


# ---- arch / oval helpers (wall-local s, z at a plane w)
def arch_outline(sc, r, zs, zb, n=12):
    pts = [(sc - r, zb), (sc - r, zs)]
    pts += [(sc + r * math.cos(math.pi - math.pi * k / n), zs + r * math.sin(math.pi - math.pi * k / n)) for k in range(1, n)]
    return pts + [(sc + r, zs), (sc + r, zb)]


def pointed_outline(sc, a, R, zs, zb, n=12):
    """two-centred (pointed) arch of half-width a and arc radius R > a, springing at zs: the left arc is centred at
    (sc - a + R, zs), the right at (sc + a - R, zs); n/2 segments each, the apex at index n/2 + 1 (as arch_outline's top)"""
    h = n // 2
    t_ap = math.acos((R - a) / R)                     # arc angle from the springing to the apex
    pts = [(sc - a, zb), (sc - a, zs)]
    for k in range(1, h + 1):
        t = t_ap * k / h
        pts.append((sc - a + R - R * math.cos(t), zs + R * math.sin(t)))
    for k in range(h - 1, 0, -1):
        t = t_ap * k / h
        pts.append((sc + a - R + R * math.cos(t), zs + R * math.sin(t)))
    return pts + [(sc + a, zs), (sc + a, zb)]


def ellipse(sc, zc, a, b, n=16):
    return [(sc + a * math.cos(2 * math.pi * k / n), zc + b * math.sin(2 * math.pi * k / n)) for k in range(n)]


def strip(mb, O, I, w, m, closed=False):
    """quad strip between two outlines of equal length at plane w (facing +w)"""
    n = len(O)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        P = [(O[i][0], w, O[i][1]), (O[j][0], w, O[j][1]), (I[j][0], w, I[j][1]), (I[i][0], w, I[i][1])]
        if math.dist(O[i], I[i]) < 1e-5:
            P = P[:3]
        elif math.dist(O[j], I[j]) < 1e-5:
            P = [P[0], P[1], P[3]]
        mb.face(P, (0, 1, 0), m)


def returns(mb, O, w0, w1, c, m, inward=False, closed=False):
    """side faces along an outline from w0 to w1; normals point away from (or toward) the centre c=(s,z)"""
    n = len(O)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        ms, mz = (O[i][0] + O[j][0]) / 2 - c[0], (O[i][1] + O[j][1]) / 2 - c[1]
        if inward:
            ms, mz = -ms, -mz
        mb.face([(O[i][0], w0, O[i][1]), (O[j][0], w0, O[j][1]), (O[j][0], w1, O[j][1]), (O[i][0], w1, O[i][1])],
                (ms, 0, mz), m)


def square_proj(c, pts, ax, az):
    """radial projection of outline points onto the rectangle |ds| <= ax, |dz| <= az around c"""
    out = []
    for s_, z_ in pts:
        ds, dz = (s_ - c[0]) / ax, (z_ - c[1]) / az
        k = max(abs(ds), abs(dz))
        out.append((c[0] + ds / k * ax, c[1] + dz / k * az) if k > 1e-9 else (s_, z_))
    return out


# ================================================================== NORTH (outward +v): the Skibo Drive front
w = Wall("N", (U1, V1), (U0, V1))
SC = w.s_of(u=UC)
Z_SILL = 26.62                     # entrance sill = stoop top (door bottom 26.3-26.6 in the pano solve; DEM 26.45)
for o in OFF_REG:
    for sgn in (-1, 1):
        sc = SC + sgn * o
        for row in (ROW_1, ROW_2, ROW_3):
            window(w, sc, WIN_W, *row)
        gr = max(w.g(sc - 0.6, 1.0), w.g(sc + 0.6, 1.0)) + 0.2
        if ROW_G_HEAD - gr >= 0.45 and not in_yard_e(U1 - sc):     # basement windows inside the enclosure dropped
            window(w, sc, WIN_W, gr, ROW_G_HEAD, stone=True)
for o in OFF_NAR:
    for sgn in (-1, 1):
        for row in (ROW_1, ROW_2, ROW_3):
            window(w, SC + sgn * o, WIN_N, *row, sash=False)
for sgn in (-1, 1):
    zt = under(V1 + OFF_B) - 0.005
    s_ = SC + sgn * OFF_DOWNSPOUT
    downspout(w, s_, YT - 0.02 if in_yard_e(U1 - s_) else w.g(s_, 0.5) - 0.1, zt)   # the W one ends on the enclosure

# ---- entrance: cast-stone round-arched surround (outer r 2.15, spring 30.65, top 32.80) round an opening (r 1.30,
# spring 29.95, fanlight top 31.25); doors 26.62-28.90, "WELCH HOUSE" lintel 28.95-29.45, fanlight above
# Review defect 2 (Street View heading 151, fov 50): the outer surround is a two-centred POINTED arch rising to
# ~32.7-32.8; half-width 2.15, arc radius 2.7, apex kept at 32.80, so it springs at 32.80 - 2.64 = 30.16.
RO, RI, ZSI = 2.15, 1.30, 29.95
R_PT, ZTOP = 2.70, 32.80
RISE = math.sqrt(R_PT ** 2 - (R_PT - RO) ** 2)
ZSO = ZTOP - RISE
WP = OFF_B + 0.08                                  # the surround stands 0.08 proud of the brick
w.holes.append((SC - RO, SC + RO, Z_SILL, ZTOP, 1))
w.sholes.append((SC - RO, SC + RO, Z_SILL, Z_WT + 0.08, 1))
O = pointed_outline(SC, RO, R_PT, ZSO, Z_SILL)
I = arch_outline(SC, RI, ZSI, Z_SILL)
strip(w.mb, O, I, WP, CAST)                                        # the surround
returns(w.mb, O, OFF_B - 0.01, WP, (SC, ZSO), CAST)                # its outer edge
returns(w.mb, I, G_W, WP, (SC, ZSI), CAST, inward=True)            # the opening's reveal
arc = O[1:-1]
hA = len(arc) // 2                                 # arc[hA] is the apex
for cs_, seg in ((SC - RO, arc[:hA + 1]), (SC + RO, arc[hA:])):      # brick spandrels: a fan from each top corner
    for p, q in zip(seg, seg[1:]):
        w.mb.face([(cs_, OFF_B, ZTOP), (p[0], OFF_B, p[1]), (q[0], OFF_B, q[1])], (0, 1, 0), BRICK)
w.mb.face([(x, G_W, z) for x, z in I], (0, 1, 0), GLASS)          # doors + fanlight glazing
# lintel band with the lettering (SIGN_1 below), door frames, fanlight tracery
w.mb.box(SC - RI, SC + RI, G_W, G_W + 0.10, 28.95, 29.45, CAST, "FTD")
for xa, xb in ((SC - RI, SC - RI + 0.08), (SC - 0.79, SC - 0.71), (SC - 0.025, SC + 0.025), (SC + 0.71, SC + 0.79),
               (SC + RI - 0.08, SC + RI)):                                     # jambs, sidelight stiles, meeting stile
    w.db.box(xa, xb, G_W, G_W + 0.06, Z_SILL, 28.95, DOOR, "FLR")
w.db.box(SC - RI, SC + RI, G_W, G_W + 0.06, 28.85, 28.95, DOOR, "FD")                # door head
w.db.box(SC - RI, SC + RI, G_W, G_W + 0.06, Z_SILL, Z_SILL + 0.25, DOOR, "FT")        # kick rail
# muntins (review defect 2: small panes, ~3 x 5 per door leaf, 1 x 5 per sidelight), 0.03 bars on the glass
MZ0, MZ1 = Z_SILL + 0.25, 28.85
for k in range(1, 5):                                                                   # 4 horizontal bars
    z = MZ0 + (MZ1 - MZ0) * k / 5
    for xa, xb in ((SC - RI + 0.08, SC - 0.79), (SC - 0.71, SC - 0.025), (SC + 0.025, SC + 0.71),
                   (SC + 0.79, SC + RI - 0.08)):
        w.db.box(xa, xb, G_W, G_W + 0.04, z - 0.015, z + 0.015, DOOR, "FTD")
for xa, xb in ((SC - 0.71, SC - 0.025), (SC + 0.025, SC + 0.71)):                     # 2 vertical bars per leaf
    for k in (1, 2):
        x = xa + (xb - xa) * k / 3
        w.db.box(x - 0.015, x + 0.015, G_W, G_W + 0.04, MZ0, MZ1, DOOR, "FLR")
for x in (SC - 0.12, SC + 0.06):                                                       # pulls
    w.db.box(x, x + 0.04, G_W + 0.06, G_W + 0.10, 27.5, 28.1, "MAT_CastStone", "FTDLR")
hub = (SC, ZSI)
for k in range(1, 6):                                                                  # radial fanlight bars
    a = math.pi * k / 6
    ex, ez = SC + RI * math.cos(a), ZSI + RI * math.sin(a)
    nx, nz = -math.sin(a) * 0.025, math.cos(a) * 0.025
    w.db.face([(hub[0] - nx, G_W + 0.05, hub[1] - nz), (ex - nx, G_W + 0.05, ez - nz),
               (ex + nx, G_W + 0.05, ez + nz), (hub[0] + nx, G_W + 0.05, hub[1] + nz)], (0, 1, 0), DOOR)
w.db.box(SC - RI, SC + RI, G_W, G_W + 0.05, ZSI - 0.03, ZSI + 0.03, DOOR, "FTD")      # spring bar
HUB = ellipse(SC, ZSI + 0.02, 0.28, 0.28, 8)[:5]                                        # half-round hub
w.db.face([(x, G_W + 0.055, max(z, ZSI + 0.02)) for x, z in HUB] , (0, 1, 0), DOOR)
# globe lamps on brackets either side of the doors (Street View: two white globes at the impost line)
lamps = MB()


def globe(mb, c, r, m, nlat=4, nlon=8):
    P = [[c + Vector((r * math.sin(math.pi * i / nlat) * math.cos(2 * math.pi * j / nlon),
                      r * math.sin(math.pi * i / nlat) * math.sin(2 * math.pi * j / nlon),
                      r * math.cos(math.pi * i / nlat))) for j in range(nlon)] for i in range(nlat + 1)]
    for i in range(nlat):
        for j in range(nlon):
            q = [P[i][j], P[i][(j + 1) % nlon], P[i + 1][(j + 1) % nlon], P[i + 1][j]]
            if i == 0:
                q = [P[0][0], P[1][(j + 1) % nlon], P[1][j]]
            elif i == nlat - 1:
                q = [P[i][j], P[i][(j + 1) % nlon], P[nlat][0]]
            ctr = sum(q, Vector()) / len(q)
            mb.face_xyz(q, ctr - c, m)


for sgn in (-1, 1):
    s_ = SC + sgn * 1.85
    w.db.box(s_ - 0.03, s_ + 0.03, WP, WP + 0.30, 28.42, 28.48, FRAME)                  # bracket arm
    w.db.box(s_ - 0.04, s_ + 0.04, WP, WP + 0.02, 28.30, 28.60, FRAME, "FTDLR")         # wall plate
    globe(w.db, V(s_, WP + 0.30, 28.70), 0.19, LAMP)
# stoop + steps down to the walk (DEM 26.3 at v -613) and green handrails (detail)
# Review defect 3 (Street View heading 151): the landing plus 3 steps (4 risers) down to the walk.
SW, TREAD = 1.9, 0.33
w.mb.box(SC - SW, SC + SW, OFF_S, 2.2, 25.8, Z_SILL, CAST, "FTLR")
z_walk = w.g(SC, 2.2 + 3 * TREAD + 0.3)
RISER = (Z_SILL - z_walk) / 4
print("STOOP walk", round(z_walk, 3), "riser", round(RISER, 3))
zs_, ws_ = Z_SILL, 2.2
for k in range(3):
    zs_ -= RISER
    w.mb.box(SC - SW, SC + SW, ws_, ws_ + TREAD, 25.8, zs_, CAST, "FTLR")
    ws_ += TREAD
for sgn in (-1, 1):
    x = SC + sgn * (SW - 0.12)
    w.db.box(x - 0.025, x + 0.025, 1.0, 1.05, Z_SILL, Z_SILL + 0.95, STEEL, "FBLRT")
    w.db.box(x - 0.025, x + 0.025, ws_ - 0.15, ws_ - 0.10, zs_, zs_ + 0.95, STEEL, "FBLRT")
    w.db.face([(x - 0.025, 1.0, Z_SILL + 0.95), (x - 0.025, ws_ - 0.10, zs_ + 0.95),
               (x + 0.025, ws_ - 0.10, zs_ + 0.95), (x + 0.025, 1.0, Z_SILL + 0.95)], (0, 0, 1), STEEL)
    w.db.face([(x - 0.025, 1.0, Z_SILL + 0.90), (x - 0.025, ws_ - 0.10, zs_ + 0.90),
               (x + 0.025, ws_ - 0.10, zs_ + 0.90), (x + 0.025, 1.0, Z_SILL + 0.90)], (0, 0, -1), STEEL)

# ---- oval window centred over the entrance in the top row (horizontal oval, cast-stone ring)
ZO = 0.5 * (ROW_3[0] + ROW_3[1])                      # 35.47 (oval 34.81-36.13 in the pano)
OA, OB, IA, IB = 1.15, 0.66, 0.92, 0.44
w.holes.append((SC - OA, SC + OA, ZO - OB, ZO + OB, 1))
EO, EI = ellipse(SC, ZO, OA, OB), ellipse(SC, ZO, IA, IB)
WO = OFF_B + 0.05
strip(w.mb, EO, EI, WO, CAST, closed=True)
returns(w.mb, EO, OFF_B - 0.01, WO, (SC, ZO), CAST, closed=True)
returns(w.mb, EI, G_W, WO, (SC, ZO), CAST, inward=True, closed=True)
strip(w.mb, square_proj((SC, ZO), EO, OA, OB), EO, OFF_B, BRICK, closed=True)
w.mb.face([(x, G_W, z) for x, z in EI], (0, 1, 0), GLASS)
w.db.box(SC - 0.025, SC + 0.025, G_W, G_W + 0.04, ZO - IB, ZO + IB, FRAME, "FLR")
w.db.box(SC - IA, SC + IA, G_W, G_W + 0.04, ZO - 0.025, ZO + 0.025, FRAME, "FTD")

zt_n = under(V1 + OFF_B) - 0.005
skin(w.mb, -OFF_B, w.L + OFF_B, Z_WT, zt_n, w.holes, BRICK, OFF_B, G_W)
base_and_cap(w, -OFF_S, w.L + OFF_S, gaps=[(SC - RO, SC + RO)])
pilasters_and_frieze(w, under(V1 + OFF_B + 0.03) - 0.005)
emit(w, "N")

# SIGN_1: the lettering cut in the entrance lintel (a flat panel; the runtime draws the wording on it)
sg = MB()
sg.box(SC - 1.0, SC + 1.0, G_W + 0.10, G_W + 0.115, 29.02, 29.38, CAST)
ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
coll("SIGN_DETAIL").objects.link(ob)
ob.matrix_world = w.M
ob["text"] = "WELCH HOUSE"
ob["cm_collide"] = 0

# SIGN_2 (review defect 4): the maroon "Welch House" plaque E of the door (Street View heading 151, fov 50: centre
# u ~241.6, 0.95 m wide, z 28.05-28.45; second line unreadable). A box panel 0.02 proud of the brick skin.
SC_N = SC
sg = MB()
s2 = SC_N - (241.6 - UC)
sg.box(s2 - 0.475, s2 + 0.475, OFF_B, OFF_B + 0.02, 28.05, 28.45, FRAME, "FTDLR")
ob = bpy.data.objects.new("SIGN_2", sg.mesh("SIGN_2"))
coll("SIGN_DETAIL").objects.link(ob)
ob.matrix_world = w.M
ob["text"] = "Welch House"
ob["cm_collide"] = 0

# ================================================================== SOUTH (outward -v): behind the tree belt, not seen;
# the N face's columns and rows, the chimney breast at the centre instead of the entrance
w = Wall("S", (U0, V0), (U1, V0))
SC = w.s_of(u=UC)
cs0, cs1 = w.s_of(u=CHIM["u0"]) - 0.06, w.s_of(u=CHIM["u1"]) + 0.06
for o in OFF_REG:
    for sgn in (-1, 1):
        wd = WIN_W if o > 4 else 1.0                       # the two next to the chimney are narrower
        sc = SC + sgn * (o if o > 4 else 3.25)
        for row in (ROW_1, ROW_2, ROW_3):
            window(w, sc, wd, *row)
        gr = max(w.g(sc - 0.6, 1.0), w.g(sc + 0.6, 1.0)) + 0.2
        if ROW_G_HEAD - gr >= 0.45:
            window(w, sc, wd, gr, ROW_G_HEAD, stone=True)
for o in OFF_NAR:
    for sgn in (-1, 1):
        for row in (ROW_1, ROW_2, ROW_3):
            window(w, SC + sgn * o, WIN_N, *row, sash=False)
zt_s = under(V0 - OFF_B) - 0.005
for sgn in (-1, 1):
    downspout(w, SC + sgn * OFF_DOWNSPOUT, w.g(SC + sgn * OFF_DOWNSPOUT, 0.5) - 0.1, zt_s)
for a, b in ((-OFF_B, cs0), (cs1, w.L + OFF_B)):
    skin(w.mb, a, b, Z_WT, zt_s, w.holes, BRICK, OFF_B, G_W)
base_and_cap(w, -OFF_S, w.L + OFF_S, gaps=[(cs0, cs1)])
pilasters_and_frieze(w, under(V0 - OFF_B - 0.03) - 0.005, gaps=[(cs0, cs1)])     # the frieze stops at the chimney
emit(w, "S")

# ================================================================== GABLES
VR = ROOF["vr"]


def gable_top(W, v_of_s, s0, s1, s_r, w_):
    """pentagon above the rectangular skin, following the roof underside at plane w_"""
    za, zb = under(v_of_s(s0)) - 0.005, under(v_of_s(s1)) - 0.005
    ze = min(za, zb)
    zr = under(VR) - 0.005
    W.mb.face([(s0, w_, ze), (s1, w_, ze), (s1, w_, zb), (s_r, w_, zr), (s0, w_, za)], (0, 1, 0), BRICK)
    return ze


# ---- WEST (outward -u): one window column near the N corner, the fire-escape doors on the landings, the yard in front
w = Wall("W", (U0, V1), (U0, V0))
v_of = lambda s_: V1 - s_
S_WIN, S_FE = w.s_of(v=-619.3), w.s_of(v=-622.0)
for row in (ROW_1, ROW_2, ROW_3):
    window(w, S_WIN, WIN_E, *row)
gr = max(w.g(S_WIN - 0.6, 1.0), w.g(S_WIN + 0.6, 1.0)) + 0.2
if ROW_G_HEAD - gr >= 0.45:
    window(w, S_WIN, WIN_E, gr, ROW_G_HEAD, stone=True)
for zf in FLOORS:
    door(w, S_FE, 0.95, zf + 0.02)
ze = gable_top(w, v_of, -OFF_B, w.L + OFF_B, w.s_of(v=VR), OFF_B)
skin(w.mb, -OFF_B, w.L + OFF_B, Z_WT, ze, w.holes, BRICK, OFF_B, G_W)
base_and_cap(w, -OFF_S, w.L + OFF_S, ends=True)
pilasters_and_frieze(w, ze, corner_ext=False)
emit(w, "W")

# ---- EAST (outward +u), 1.5-3 m from Hamerschlag House: not seen; two window columns (assumed)
w = Wall("E", (U1, V0), (U1, V1))
v_of = lambda s_: V0 + s_
for v in (-624.2, -619.3):
    sc = w.s_of(v=v)
    for row in (ROW_1, ROW_2, ROW_3):
        window(w, sc, WIN_E, *row)
    gr = max(w.g(sc - 0.6, 1.0), w.g(sc + 0.6, 1.0)) + 0.2
    if ROW_G_HEAD - gr >= 0.45:
        window(w, sc, WIN_E, gr, ROW_G_HEAD, stone=True)
ze = gable_top(w, v_of, -OFF_B, w.L + OFF_B, w.s_of(v=VR), OFF_B)
skin(w.mb, -OFF_B, w.L + OFF_B, Z_WT, ze, w.holes, BRICK, OFF_B, G_W)
base_and_cap(w, -OFF_S, w.L + OFF_S, ends=True)
pilasters_and_frieze(w, ze, corner_ext=False)
emit(w, "E")


# ================================================================== world-space builders (grid G boxes)
def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        mb.face_xyz([Vector((A.x, A.y, z0)), Vector((B.x, B.y, z0)), Vector((B.x, B.y, z1)), Vector((A.x, A.y, z1))],
                    nn, m)
    if "T" in sides:
        mb.face_xyz([Vector((p.x, p.y, z1)) for p in c], Vector((0, 0, 1)), m)
    if "D" in sides:
        mb.face_xyz([Vector((p.x, p.y, z0)) for p in c], Vector((0, 0, -1)), m)


def gdisc(mb, u, v, r, z0, z1, m, n=10):
    P = [G(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    cx, cy = G(u, v)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        mb.face_xyz([Vector((a[0], a[1], z0)), Vector((b[0], b[1], z0)), Vector((b[0], b[1], z1)), Vector((a[0], a[1], z1))],
                    Vector(((a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy, 0)), m)
    mb.face_xyz([Vector((p[0], p[1], z1)) for p in P], Vector((0, 0, 1)), m)


def gslab(mb, u0, u1, va, za, vb, zb, t, m):
    """sloped plate along v (stair flight) from (va, za) to (vb, zb), thickness t, u0..u1 wide"""
    P = lambda u, v, z: Vector((*G(u, v), z))
    top = [P(u0, va, za), P(u1, va, za), P(u1, vb, zb), P(u0, vb, zb)]
    bot = [p - Vector((0, 0, t)) for p in top]
    nz = Vector((0, 0, 1))
    mb.face_xyz(top, nz, m)
    mb.face_xyz(bot, -nz, m)
    for i in range(4):
        j = (i + 1) % 4
        mid = (top[i] + top[j]) / 2
        ctr = sum(top, Vector()) / 4
        mb.face_xyz([top[i], top[j], bot[j], bot[i]], Vector(((mid - ctr).x, (mid - ctr).y, 0)), m)


def rail(mb, u0, v0, za, u1, v1, zb, h=1.0, step=1.2, m=STEEL):
    """posts + a top rail from (u0, v0, foot za) to (u1, v1, foot zb)"""
    L = math.hypot(u1 - u0, v1 - v0)
    n = max(1, round(L / step))
    for k in range(n + 1):
        t = k / n
        u, v, z = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, za + (zb - za) * t
        gbox(mb, u - 0.025, u + 0.025, v - 0.025, v + 0.025, z, z + h, m, "SNEWT")
    du, dv = (v1 - v0) / L * 0.025, -(u1 - u0) / L * 0.025
    for hh in (h, h * 0.5):
        A0, A1 = Vector((*G(u0 - du, v0 - dv), za + hh)), Vector((*G(u1 - du, v1 - dv), zb + hh))
        B0, B1 = Vector((*G(u0 + du, v0 + dv), za + hh)), Vector((*G(u1 + du, v1 + dv), zb + hh))
        d = Vector((0, 0, 0.05))
        mb.face_xyz([A0, A1, B1, B0], Vector((0, 0, 1)), m)
        mb.face_xyz([A0 - d, B0 - d, B1 - d, A1 - d], Vector((0, 0, -1)), m)
        for P, Q in ((A0, A1), (B1, B0)):
            mb.face_xyz([P - d, Q - d, Q, P], Vector(((Q - P).y, -(Q - P).x, 0)), m)


# ---- chimney (S wall breast through the eave, two stacks): fieldstone base + water table, buff brick, cast-stone caps
ch = MB()
CU0, CU1, CV0, CV1 = CHIM["u0"] - 0.05, CHIM["u1"] + 0.05, CHIM["v0"] - 0.05, CHIM["v1"] + 0.05
zgc = min(gzG(CU0, CV0 - 1), gzG(CU1, CV0 - 1)) - 0.6
gbox(ch, CU0 - 0.04, CU1 + 0.04, CV0 - 0.04, V0 - OFF_S, zgc, Z_WT - 0.08, STONE_M, "SEW")
# cap top 5 mm over the S wall's cap (they overlap 0.09 m at each side of the breast), so they are not coplanar
gbox(ch, CU0 - 0.10, CU1 + 0.10, CV0 - 0.10, V0 + 0.10, Z_WT - 0.08, Z_WT + 0.085, CAST, "SEWT")
# the saddle face sits 5 mm over M_Chimney's top (39.10), so the two are not coplanar (review defect 5)
gbox(ch, CU0, CU1, CV0, CV1, Z_WT + 0.08, CHIM["saddle"] + 0.005, BRICK, "SENWT")
for k, (a, b) in enumerate(CHIM["stacks"]):
    gbox(ch, a - 0.04, b + 0.04, CV0 + 0.01, CV1 - 0.01, CHIM["saddle"], CHIM["top"] - 0.15, BRICK, "SENW")
    gbox(ch, a - 0.10, b + 0.10, CV0 - 0.05, CV1 + 0.05, CHIM["top"] - 0.15, CHIM["top"] - 0.01, CAST)
ob = bpy.data.objects.new("F_Chimney_skin", ch.mesh("F_Chimney_skin"))
coll("FACADE_S").objects.link(ob)

# ---- W fire escape (Street View from the NW: a green steel stair with a landing at each floor on the S half of the
# gable; lidar: sparse returns 0.3-1.4 m off the gable, v -623.5..-620.5, z 29-34): landings, flights, rails. Detail.
fe = MB()
FU0, FU1 = U0 - OFF_B - 1.35, U0 - OFF_B - 0.01           # 219.74 .. 221.07
FV0, FV1 = -623.6, -620.4
for zf in FLOORS:
    gbox(fe, FU0, FU1, FV0, FV1, zf - 0.08, zf, STEEL)                                # grating landing
    rail(fe, FU0 + 0.03, FV1 - 0.03, zf, FU0 + 0.03, FV0 + 0.03, zf)                 # outer rail
    rail(fe, FU0 + 0.03, FV1 - 0.03, zf, FU1 - 0.05, FV1 - 0.03, zf, step=1.4)       # N end
gw = 0.65                                                   # flight width (outer half of the landing)
for zt, zb, va, vb in ((FLOORS[2], FLOORS[1], FV1 - 0.1, FV0 + 0.1), (FLOORS[1], FLOORS[0], FV0 + 0.1, FV1 - 0.1)):
    gslab(fe, FU0 + 0.05, FU0 + 0.05 + gw, va, zt - 0.08, vb, zb, 0.06, STEEL)
    rail(fe, FU0 + 0.03, va, zt - 0.08, FU0 + 0.03, vb, zb - 0.08, step=1.5)
zg_fe = gzG(FU0, -626.0)
gslab(fe, FU0 + 0.05, FU0 + 0.05 + gw, FV0 + 0.05, FLOORS[0] - 0.08, -626.0, zg_fe + 0.05, 0.06, STEEL)   # to grade
rail(fe, FU0 + 0.03, FV0 + 0.05, FLOORS[0] - 0.08, FU0 + 0.03, -626.0, zg_fe, step=1.5)
for v in (FV0 + 0.03, FV1 - 0.03):                                                  # columns to grade
    gbox(fe, FU0, FU0 + 0.06, v - 0.03, v + 0.03, gzG(FU0, v) - 0.1, FLOORS[2], STEEL, "SNEW")
ob = bpy.data.objects.new("F_FireEscape_detail", fe.mesh("F_FireEscape_detail"))
coll("FIRE_ESCAPE_DETAIL").objects.link(ob)
ob["cm_collide"] = 0

# ---- mechanical yard NW of the W gable (lidar: a flat 27.9-28.2 top over u 215.0-220.0, v -619.9..-610.8, 2.3 m
# over grade; Google top-down: flat top with round fan units; Street View: beige louvred fence panels on a low buff
# brick wall). Solid (collides): brick plinth, louvred panels, a grille top with four fan units.
# Review defect 1 (Street View from the N pano at headings 151 / 195 / 225; lidar p50 27.7-28.1, max 27.9-28.3 over
# u 221-231, v -615..-610.4): the enclosure is an L that also runs E along the N face to u 231.0. W leg
# u 215.0-220.0 x v -619.9..-610.8; E leg u 220.0-231.0 x v -616.70 (behind the N brick skin) .. -610.8.
def lwall(mb, z0, z1, m, d=0.0, sides="SENWX"):
    """vertical faces of the L outline, pushed out by d; S = W leg S face, E = W leg E face below the E leg plus the E
    leg's S stub (u 220-221.1, into the N skin corner), N = the N face, W = the W face, X = the E leg's E face"""
    if "S" in sides: gbox(mb, YU0 - d, YUM + d, YV0 - d, YV1 + d, z0, z1, m, "S")
    if "E" in sides:
        gbox(mb, YU0 - d, YUM + d, YV0 - d, YVM - d, z0, z1, m, "E")
        gbox(mb, YUM + d, 221.10, YVM - d, YV1 + d, z0, z1, m, "S")
    if "N" in sides: gbox(mb, YU0 - d, YU1 + d, YV0 - d, YV1 + d, z0, z1, m, "N")
    if "W" in sides: gbox(mb, YU0 - d, YU1 + d, YV0 - d, YV1 + d, z0, z1, m, "W")
    if "X" in sides: gbox(mb, YU0 - d, YU1 + d, YVM - d, YV1 + d, z0, z1, m, "E")


def ltop(mb, z, m, d=0.0):
    """the L's top as two rectangles that meet at u = YUM + d (no overlap)"""
    gbox(mb, YU0 - d, YUM + d, YV0 - d, YV1 + d, z, z, m, "T")
    gbox(mb, YUM + d, YU1 + d, YVM - d, YV1 + d, z, z, m, "T")


yd = MB()
zgy = min(gzG(u, v) for u in (YU0, YUM, YU1) for v in (YV0, YVM, YV1)) - 0.4
lwall(yd, zgy, 26.75, BRICK)                                                         # brick plinth
lwall(yd, 26.75, 26.83, CAST, d=0.04)                                                # cast-stone cap
ltop(yd, 26.83, CAST, d=0.04)
lwall(yd, 26.83, YT, LOUVRE_B)                                                       # louvred panels
ltop(yd, YT, LOUVRE)                                                                 # grille top
FANS = [(217.5, -618.0 + k * 2.3) for k in range(4)] + [(u, -613.75) for u in (223.2, 226.0, 228.8)]
for fu, fv in FANS:
    gdisc(yd, fu, fv, 0.55, YT - 0.04, YT + 0.02, FRAME, n=12)                     # fan rims, near flush
ob = bpy.data.objects.new("F_MechYard_skin", yd.mesh("F_MechYard_skin"))
coll("FACADE_W").objects.link(ob)
fb = MB()                                                                            # louvre slats (detail)
for k in range(1, 9):
    z = 26.83 + k * 0.135
    gbox(fb, YU0 - 0.04, YUM + 0.04, YV0 - 0.04, YV0, z, z + 0.035, LOUVRE_B, "ST")           # W leg S
    gbox(fb, YUM, YUM + 0.04, YV0, YVM, z, z + 0.035, LOUVRE_B, "ET")                         # W leg E
    gbox(fb, YUM + 0.04, 221.10, YVM - 0.04, YVM, z, z + 0.035, LOUVRE_B, "ST")               # E leg S stub
    gbox(fb, YU0 - 0.04, YU1 + 0.04, YV1, YV1 + 0.04, z, z + 0.035, LOUVRE_B, "NT")           # N
    gbox(fb, YU0 - 0.04, YU0, YV0, YV1, z, z + 0.035, LOUVRE_B, "WT")                         # W
    gbox(fb, YU1, YU1 + 0.04, YVM, YV1 + 0.04, z, z + 0.035, LOUVRE_B, "ET")                  # E leg E
ob = bpy.data.objects.new("F_MechYard_detail", fb.mesh("F_MechYard_detail"))
coll(DETAIL).objects.link(ob)
ob["cm_collide"] = 0

# ================================================================== ROOFS: dark-bronze gutters, downspout heads,
# ridge cap (grey shingle roof kept from the massing; the three S-slope stacks stay massing MAT_MetalGrey)
rf = MB()
R = ROOF
GT = 0.14
EN, ES = roof_z(R["v1"]), roof_z(R["v0"])                 # eave-edge tops 36.83 (N) / 36.82 (S)
gbox(rf, R["u0"], R["u1"], R["v1"], R["v1"] + GT, EN - 0.20, EN - 0.02, FRAME)        # N gutter
for a, b in ((R["u0"], CHIM["u0"] + 0.02), (CHIM["u1"] - 0.02, R["u1"])):                          # S, broken at
    gbox(rf, a, b, R["v0"] - GT, R["v0"], ES - 0.20, ES - 0.02, FRAME)                # the chimney
for sgn in (-1, 1):
    u = UC + sgn * OFF_DOWNSPOUT
    gbox(rf, u - 0.05, u + 0.05, V1 + OFF_S + 0.02, R["v1"] + 0.05, EN - 0.32, EN - 0.20, FRAME)
    gbox(rf, u - 0.05, u + 0.05, R["v0"] - 0.05, V0 - OFF_S - 0.02, ES - 0.32, ES - 0.20, FRAME)
gbox(rf, R["u0"], R["u1"], R["vr"] - 0.13, R["vr"] + 0.13, R["ridge"] - 0.10, R["ridge"] + 0.03, "MAT_RoofShingle",
     "SNEWT")
ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)
ob["cm_collide"] = 0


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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
