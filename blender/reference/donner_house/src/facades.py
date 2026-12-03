# Donner House (5115 Margaret Morrison St, OSM way/27591346) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/donner_house.blend \
#       --python blender/reference/donner_house/src/facades.py
# 1. re-execs massing.py (rebuilds DONNER_HOUSE_MASSING; no verify / save), 2. rebuilds every other child collection of
# DONNER_HOUSE (facades, roofs, detail), 3. box UVs, 4. lidar check, save. DONNER_HOUSE_MASSING is never edited here:
# every facade is a skin OFF proud of its massing wall with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"). The model follows the CURRENT building:
#   Street View Nov 2024 (Margaret Morrison St at 5172 and 5120, looking N / NW): everything painted white; long faces
#     = white fins on a ~1.46 m bay (~25 bays on the west bar's south face), one 1.35 m window per bay per floor (teal
#     curtains behind the upper lite, a lower sash), tall white spandrels; green-tinted glass stairs at the west end and
#     the SE corner (door + entry steps); teal glass strip on the step face; pavilion = white fascia, glazed west front
#     with the doors at its north end, solid pale mint-green glazed brick on its south end and the south 6 m of its east
#     side, both lettered "DONNER HOUSE", storefront + door on the north part of the east side.
#   User photosphere May 2018 (Resnik House plaza, looking SE at the rear): 4 room floors over a recessed colonnade
#     storey (square pale green-grey columns every ~6 bays, lit clerestory under the soffit, doors), and a fully glazed
#     4-storey lounge / stair stack at the NE end of the west bar's rear face.
#   CMU Archives GPC_0000000181 "Donner House" (b/w, 1950s, from the Margaret Morrison St walk SW of the pavilion,
#     looking NE): long face = continuous aluminium verticals on a ~1.07 m module, 2-cell glazed window units with a
#     low hopper band alternating with pairs of light stucco cells, stacked in vertical strips; end / step faces in
#     light glazed Roman brick with full-height 2-column glass strips; the one-storey pavilion = 5 glazed bays on its
#     west front (tall pane over a band of 3 small lites over a kick panel; double door + 3-lite transom in the north
#     bay), thin dark roof fascia, and a solid brick south end carrying applied letters ("DONNER HALL" then) and lamps.
#   CMU Housing floor plans G / 1 / 2 / 3 (cmu.edu/housing): double rooms ~4.3 m (= 4 cells) on both sides of a central
#     corridor; west glass stair projecting past the west end (u 182.7-185.25, north half = the massing's SW notch);
#     east stair in the SE corner (u ~269.5-273.6, v ~-525..-520.5); pavilion = lounge on floor 1 over a billiards room
#     on floor G; entrance doors at the north end of the pavilion's west face.
#   CMU Housing room photo (traditional double): a wide 3-lite aluminium window with a low hopper band, sill ~0.8 m.
#   Architect magazine (Betsky): green-glazed Roman-bond brick on the short ends, aluminium windows alternating with
#     stucco panels on the long faces, all-glass stairs at each end, rear on a colonnade of green-painted columns.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +28.9 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "donner_house", "DONNER_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
Z_ROOF, WB, EB, PV = MS["Z_ROOF"], MS["WB"], MS["EB"], MS["PV"]

# ---- levels (4 room floors G..3 at 2.95 m; rear colonnade under G; see NOTES.md "Facades") ----
LV = (17.60, 20.55, 23.50, 26.45)       # floor G, 1, 2, 3
WIN = (1.10, 2.45)                       # window sill / head above a floor line (Street View: 1.35 m tall openings)
HOP = 0.55                               # lower sash height above the sill (teal-curtained upper lite above it)
Z_COL_TOP, Z_BEAM = 17.60, 17.15         # rear colonnade: beam 17.15-17.60 under floor G
Z_PV_GL = 23.20                          # pavilion glazing head / fascia bottom
OFF, G_W = 0.12, 0.04                    # skin face / glass plane (w, metres outward of the massing wall)

STUCCO, BRICK, GLASS, ALU = "MAT_Stucco", "MAT_GreenGlazedBrick", "MAT_GlassTeal", "MAT_MullionSilver"
GREEN, METAL, MEMB = "MAT_PaintPaleGreen", "MAT_MetalPanel", "MAT_RoofMembrane"
TEAL = "MAT_TealGlazedBrick"             # review defect 4: the bar ends, stair plinths and SW entry are a darker teal
SWE = MS["SWE"]                          # SW entry landing (massing.py, review defect 6)
BAY = 1.46                               # fin module along the long faces (Street View Nov 2024: ~25 bays on WB_S)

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


mat(STUCCO, (0.86, 0.86, 0.83), 0.85)                     # white painted panels, fins, spandrels (Street View 2024)
mat(BRICK, (0.70, 0.81, 0.75), 0.35)                      # pale mint green glazed Roman brick (glossy), new shared name
mat(GLASS, (0.16, 0.29, 0.30), 0.06, 0.3, cull=False)     # blue-green glass (teal curtains / tinted stairs), shared
mat(ALU, (0.62, 0.64, 0.66), 0.35, 0.6)                   # aluminium frames, mullions, coping (shared)
mat(GREEN, (0.62, 0.72, 0.66), 0.6)                       # pale green painted colonnade columns (photo May 2018)
mat(TEAL, (0.28, 0.52, 0.50), 0.35)                       # saturated teal glazed brick (Street View 2017 SE, 2024 5119)
mat(MEMB, (0.74, 0.72, 0.68), 0.85)                       # off-white / light grey membrane (satellite; review defect 9)
assert all(n in bpy.data.materials for n in (STUCCO, METAL, MEMB))   # from massing.py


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

    def prism(s, cs, cw, r, z0, z1, m, n=8, caps="T"):
        """vertical n-gon (column) centred at (cs, cw)"""
        P = [(cs + r * math.cos(2 * math.pi * (k + .5) / n), cw + r * math.sin(2 * math.pi * (k + .5) / n)) for k in range(n)]
        for k in range(n):
            a, b = P[k], P[(k + 1) % n]
            mid = ((a[0] + b[0]) / 2 - cs, (a[1] + b[1]) / 2 - cw)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        if "T" in caps:
            s.face([(p[0], p[1], z1) for p in P], (0, 0, 1), m)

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
        """wall coordinate s of a grid line u (walls along u) or v (walls along v)"""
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


DETAIL = "ALU_DETAIL"


def emit(wall, side):
    for mb, cname, suf in ((wall.mb, side if side == "ROOFS" else f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


SIGNS = []


def sign(wall, s0, s1, z0, z1, text, m=BRICK, side="S", w0=OFF, t=0.03):
    n = len(SIGNS) + 1
    mb = MB()
    mb.box(s0, s1, w0, w0 + t, z0, z1, m, "FTDLR")
    ob = bpy.data.objects.new(f"SIGN_{n}", mb.mesh(f"SIGN_{n}"))
    ob["text"] = text
    ob["cm_collide"] = 0
    coll(f"FACADE_{side}").objects.link(ob)
    ob.matrix_world = wall.M
    SIGNS.append(ob.name)


# ------------------------------------------------------------------ skin with holes
def skin(mb, s0, s1, z0, z1, holes, m, w_out, w_in):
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


def coping(W, ext=OFF):
    e = ext + 0.06
    W.db.box(-e, W.L + e, -0.30, OFF + 0.06, Z_ROOF - 0.10, Z_ROOF + 0.25, ALU, "FBTDLR")   # lidar ring 29.6-29.7


# ------------------------------------------------------------------ long faces: aluminium grid of glass + stucco cells
def cells_along(W, u_start, u_end, step, u_lo, u_hi):
    """cell boundaries (as s) of a grid starting at u_start stepping toward u_end, clipped to the wall's u range"""
    out = []
    k = 0
    while True:
        u = u_start + k * step * (1 if u_end > u_start else -1)
        if (u_end > u_start and u > u_end + 1e-6) or (u_end < u_start and u < u_end - 1e-6):
            break
        if u_lo - 1e-6 <= u <= u_hi + 1e-6:
            out.append((k, W.s_of(u=u)))
        k += 1
    return out


def long_face(W, side, bounds, glazed, levels, zb, zt=Z_ROOF, skip=(), blank=()):
    """bounds: [(k, s)] cell boundaries; glazed(k) -> True for a glass cell (cell k between boundary k and k+1);
    levels: floor lines with windows; zb: skin bottom; skip: [(s0, s1[, ztop])] ranges with no grid up to ztop (default
    the whole height: glass stairs; a door keeps the grid above it); blank: [(s0, s1, zmin)] ranges whose windows at or
    above zmin are blank panels (the fins stay)"""
    skip = [(t[0], t[1], t[2] if len(t) > 2 else 1e9) for t in skip]
    bs = sorted(bounds, key=lambda t: t[1])
    for (k0, s0), (k1, s1) in zip(bs, bs[1:]):
        k = min(k0, k1)
        if not glazed(k):
            continue
        for L in levels:
            za, zh = L + WIN[0], L + WIN[1]
            if za < zb + 0.25:
                za = zb + 0.25
            if zh - za < 0.6:
                continue
            if any(a + 0.05 < s1 and s0 < b - 0.05 and za < zt_ for a, b, zt_ in skip):
                continue
            if any(a + 0.05 < s1 and s0 < b - 0.05 and za >= zm_ for a, b, zm_ in blank):
                continue
            a, b = s0 + 0.10, s1 - 0.10
            if b - a < 0.4:
                continue
            W.holes.append((a, b, za, zh))
            W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS)
            fw, d = 0.05, 0.06                                                                  # aluminium frame
            W.db.box(a, b, G_W, G_W + d, za + HOP - 0.03, za + HOP + 0.03, ALU, "FTD")          # sash rail
            W.db.box(a, b, G_W, G_W + d, zh - fw, zh, ALU, "FD")
            W.db.box(a, a + fw, G_W, G_W + d, za, zh, ALU, "FR")
            W.db.box(b - fw, b, G_W, G_W + d, za, zh, ALU, "FL")
            W.db.box((a + b) / 2 - 0.025, (a + b) / 2 + 0.025, G_W, G_W + d, za, za + HOP, ALU, "FLR")
            W.db.box(a - 0.02, b + 0.02, G_W, OFF + 0.06, za - 0.05, za + 0.01, ALU, "FTDLR")  # sill (top 1 cm over
            # the reveal bottom, so the two never share a plane: review defect 8)
    # white fins on every bay line, from the skin bottom to the coping
    for _, s in bs:
        z0 = max([zb] + [zt_ for a, b, zt_ in skip if a - 0.1 < s < b + 0.1])
        if z0 < zt - 0.5:
            W.db.box(s - 0.09, s + 0.09, OFF - 0.01, OFF + 0.26, z0, zt - 0.10, STUCCO, "FLR")


def glass_curtain(W, s0, s1, z0, z1, cols=2, row=0.98, frame_m=ALU, door=None):
    """full-height gridded glass (the glass stairs): glass at G_W in a hole of the skin, aluminium grid"""
    W.holes.append((s0, s1, z0, z1))
    W.mb.rect_w(s0, s1, z0, z1, G_W, 1, GLASS)
    w0, w1 = G_W, G_W + 0.07
    W.db.box(s0, s1, w0, w1, z1 - 0.08, z1, frame_m, "FD")
    W.db.box(s0, s1, w0, w1, z0, z0 + 0.08, frame_m, "FT")
    W.db.box(s0, s0 + 0.08, w0, w1, z0, z1, frame_m, "FR")
    W.db.box(s1 - 0.08, s1, w0, w1, z0, z1, frame_m, "FL")
    for k in range(1, cols):
        x = s0 + (s1 - s0) * k / cols
        W.db.box(x - 0.035, x + 0.035, w0, w1, z0, z1, frame_m, "FLR")
    n = max(1, round((z1 - z0) / row))
    for k in range(1, n):
        z = z0 + (z1 - z0) * k / n
        W.db.box(s0, s1, w0, w1 - 0.01, z - 0.03, z + 0.03, frame_m, "FTD")
    if door:                                                                # (s0, s1) of a door pair at the bottom
        a, b = door
        W.db.box(a, b, w0, w1 + 0.01, z0 + 2.15, z0 + 2.23, frame_m, "FTD")
        W.db.box((a + b) / 2 - 0.03, (a + b) / 2 + 0.03, w0, w1 + 0.01, z0, z0 + 2.15, frame_m, "FLR")
        for x in ((a + b) / 2 - 0.18, (a + b) / 2 + 0.18):
            W.db.box(x - 0.02, x + 0.02, w1, w1 + 0.05, z0 + 0.95, z0 + 1.05, METAL, "FTDLR")


def finish(W, side, ztop=Z_ROOF, z0=None, m=STUCCO, ext=OFF, cope=True):
    if z0 is None:
        z0 = W.ground(w=1.0) - 0.5
    skin(W.mb, -ext, W.L + ext, z0, ztop, W.holes, m, OFF, G_W)
    if cope:
        coping(W, ext)
    emit(W, side)


def back_wall(W, s0, s1, zg):
    """the colonnade's recessed back wall, painted pale green like the columns (Street View Nov 2017, rear parking
    court; review defect 7): a skin 1.5 cm proud of the massing below the clerestory and in the strip above it"""
    W.db.rect_w(s0, s1, zg, Z_BEAM - 0.90, 0.015, 1, GREEN)
    W.db.rect_w(s0, s1, Z_BEAM - 0.10, Z_BEAM, 0.015, 1, GREEN)


def colonnade(W, s_cols, s0, s1, doors=()):
    """rear colonnade under floor G (photo May 2018): square pale-green columns on the face line every 6 bays, the
    slab edge over them, and on the massing wall behind (the recessed back wall) a lit clerestory band under the soffit
    and a few doors"""
    zg = W.ground(s0, s1, w=1.0) - 0.4
    back_wall(W, s0, s1, zg)
    W.mb.box(s0 - OFF - 0.01, s1 + OFF + 0.01, 0.0, OFF + 0.06, Z_BEAM, Z_COL_TOP, STUCCO, "FTDLR")  # slab edge
    W.db.box(s0, s1, 0.0, 0.03, Z_BEAM - 0.85, Z_BEAM - 0.10, GLASS, "F")                         # clerestory
    W.db.box(s0, s1, 0.0, 0.05, Z_BEAM - 0.90, Z_BEAM - 0.85, ALU, "FTD")
    for s in s_cols:
        W.mb.box(s - 0.20, s + 0.20, 0.02, 0.42, zg, Z_BEAM, GREEN, "FLR")
    for s in doors:
        zd = W.g(s, 1.2) + 0.02
        W.db.box(s - 0.9, s + 0.9, 0.0, 0.03, zd, zd + 2.2, GLASS, "F")
        W.db.box(s - 0.95, s + 0.95, 0.0, 0.07, zd + 2.2, zd + 2.28, ALU, "FTDLR")
        W.db.box(s - 0.03, s + 0.03, 0.0, 0.07, zd, zd + 2.2, ALU, "FLR")


def grid(W, u_start, u_dir, step, u_lo, u_hi):
    """bay lines (as (k, s)) of a fin grid starting at u_start, stepping u_dir*step, clipped to [u_lo, u_hi], plus the
    two wall ends"""
    bd = cells_along(W, u_start, u_start + u_dir * 200, step, u_lo, u_hi)
    ss = [s for _, s in bd]
    for s in (0.0, W.L):
        if all(abs(s - x) > 0.3 for x in ss):
            bd.append((-1, s))
    return bd


ALL = lambda k: True

# ================================================================== WEST BAR
WB_STEP = (233.4 - 185.25) / 33                     # 33 bays of 1.459 m over the bar (u 185.25 .. 233.4)
LOUNGE_U = 223.25                                   # glazed lounge / stair stack at the NE end of the rear face

# north face (outward +v): 4 room floors over the rear colonnade; the lounge stack u 223.25..233.4 is all glass
w = Wall("WB_N", (233.4, WB["v1"]), (185.25, WB["v1"]))
bd = grid(w, 185.25, 1, WB_STEP, 185.25, 233.4)
sl = w.s_of(u=LOUNGE_U)
long_face(w, "N", bd, ALL, LV, Z_COL_TOP, skip=[(-OFF, sl)])
glass_curtain(w, 0.05, sl - 0.05, Z_COL_TOP + 0.10, Z_ROOF - 0.35, cols=7, row=(Z_ROOF - Z_COL_TOP) / 8)
colonnade(w, [s for k, s in bd if k >= 0 and k % 6 == 0 and 0.3 < s < w.L - 0.3] + [0.2, w.L - 0.2], 0.0, w.L,
          doors=(w.s_of(u=212.0), w.s_of(u=197.4)))
skin(w.mb, -OFF, w.L + OFF, Z_COL_TOP, Z_ROOF, w.holes, STUCCO, OFF, G_W)
coping(w)
emit(w, "N")

# south face (outward -v), u 185.25..222.3 (the pavilion covers u 221.1..222.3 below its roof)
w = Wall("WB_S", (185.25, WB["v0"]), (WB["step_u"], WB["v0"]))
bd = grid(w, 185.25, 1, WB_STEP, 185.25, WB["step_u"])
zg = w.ground(w=1.0) - 0.5
# entrance door beside the pavilion (archive photo + Street View 2024: glazed door at the pavilion's NW corner)
ds0, ds1 = w.s_of(u=219.30), w.s_of(u=221.00)
zd = w.g((ds0 + ds1) / 2, 1.2) + 0.05
long_face(w, "S", bd, ALL, LV, zg,
          skip=[(ds0 - 0.05, w.L + OFF, zd + 2.75), (w.s_of(u=PV["u0"]) - 0.05, w.L + OFF, PV["top"] + 0.1)])
glass_curtain(w, ds0, ds1, zd, zd + 2.65, cols=2, row=2.2, door=(ds0 + 0.1, ds1 - 0.1))
finish(w, "S", z0=zg)

# ---- west glass stair (u 182.7..185.25, v -513.2..-505.15): green-tinted glass, ground to under the coping
for nm, a, b, side in (("Stair_N", (185.25, WB["v1"]), (WB["u0"], WB["v1"]), "N"),
                       ("Stair_W", (WB["u0"], WB["v1"]), (WB["u0"], WB["notch_v"]), "W"),
                       ("Stair_S", (WB["u0"], WB["notch_v"]), (185.25, WB["notch_v"]), "S")):
    w = Wall(nm, a, b)
    zg = w.ground(w=1.0) - 0.5
    z0 = w.ground(w=1.0, fn=max) + 0.15
    door = None
    if nm == "Stair_S":
        # the stair's entry is off the SW entry landing in front of its S face (review defects 2 and 6); the W face
        # door could not be confirmed (trees hide that face in every pano) and is gone
        z0 = SWE["top"] + 0.02
        door = (w.L / 2 - 0.9, w.L / 2 + 0.9)
    glass_curtain(w, 0.10, w.L - 0.10, z0, Z_ROOF - 0.35, cols=max(1, round(w.L / 1.3)), row=0.98, door=door)
    finish(w, side, z0=zg, m=TEAL)

# west end of the bar proper, south of the stair (u 185.25, v -513.2..-517.85): teal glazed brick
w = Wall("WB_W", (185.25, WB["notch_v"]), (185.25, WB["v0"]))
finish(w, "W", m=TEAL)

# ---- SW entry landing (u 182.45..185.25, v -519.6..-513.2, top 19.70; massing M_SW_Entry): teal glazed-brick walls,
# a white coping, a pipe rail round its open W and S edges, and steps down to the street walk on its S side (the rail
# and steps follow Street View Nov 2024 from 5119; the step position is inferred: the walk is 1.1 m below the landing)
ST0, ST1 = 183.35, 184.95                                    # steps (u) on the S face
for nm, a, b, side in (("SWE_W", (SWE["u0"], SWE["v1"]), (SWE["u0"], SWE["v0"]), "W"),
                       ("SWE_S", (SWE["u0"], SWE["v0"]), (SWE["u1"], SWE["v0"]), "S"),
                       ("SWE_E", (SWE["u1"], SWE["v0"]), (SWE["u1"], WB["v0"]), "E")):
    w = Wall(nm, a, b)
    skin(w.mb, -OFF, w.L + OFF, w.ground(w=1.0) - 0.5, SWE["top"], [], TEAL, OFF, G_W)
    w.db.box(-OFF - 0.03, w.L + OFF + 0.03, -0.25, OFF + 0.05, SWE["top"] - 0.04, SWE["top"] + 0.08, STUCCO)
    if nm != "SWE_E":
        gaps = [(w.s_of(u=ST0), w.s_of(u=ST1))] if nm == "SWE_S" else []
        zr = SWE["top"] + 0.08
        posts = [0.15 + k * (w.L - 0.30) / max(1, round((w.L - 0.3) / 1.5)) for k in range(round((w.L - 0.3) / 1.5) + 1)]
        runs = [(0.15, w.L - 0.15)]
        for g0, g1 in gaps:
            runs = [(0.15, g0 - 0.05), (g1 + 0.05, w.L - 0.15)]
            posts = [p for p in posts if not (g0 - 0.2 < p < g1 + 0.2)] + [g0 - 0.05, g1 + 0.05]
        for p in posts:
            w.db.box(p - 0.025, p + 0.025, -0.15, -0.10, zr, zr + 1.05, ALU, "FBLR")
        for r0, r1 in runs:
            for zz in (zr + 1.00, zr + 0.50):
                w.db.box(r0, r1, -0.155, -0.095, zz, zz + 0.05, ALU, "FBTD")
    if nm == "SWE_S":                                       # 7 risers down to the walk (w outward = south)
        s0_, s1_ = w.s_of(u=ST0), w.s_of(u=ST1)
        zw = w.g((s0_ + s1_) / 2, 2.2)
        n = max(2, round((SWE["top"] - zw) / 0.16))
        rh = (SWE["top"] - zw) / n
        for k in range(n - 1):
            w.db.box(s0_, s1_, OFF, OFF + 0.30 * (n - 1 - k), zw - 0.3, zw + rh * (k + 1), STUCCO, "FTLR")
    emit(w, side)

# ---- the step at the pavilion: west-facing step face (glass strip) and south face (brick + glass strip), above the
# pavilion roof; the pavilion hides them below 23.9 (archive photo; Street View 2024: teal glass strip on white)
ZP = PV["top"] - 0.3
w = Wall("Step_W", (WB["step_u"], WB["v0"]), (WB["step_u"], WB["step_v"]))
glass_curtain(w, 0.08, w.L - 0.08, PV["top"] + 0.15, Z_ROOF - 0.35, cols=2, row=0.98)
finish(w, "W", z0=ZP)                     # white painted, not brick (Street View Nov 2024 at 5115; review defect 4)
w = Wall("Step_S", (WB["step_u"], WB["step_v"]), (EB["u0"], WB["step_v"]))
glass_curtain(w, w.s_of(u=228.85), w.s_of(u=230.85), PV["top"] + 0.15, Z_ROOF - 0.35, cols=2, row=0.98)
finish(w, "S", z0=ZP)                     # white painted (review defect 4)

# east end of the west bar, facing east over the east bar's rear (u 233.4, v -512.2..-505.15): finned like the long
# faces (photo May 2018), over the colonnade storey
w = Wall("WB_E", (WB["u1"], EB["v1"]), (WB["u1"], WB["v1"]))
bd = [(k, k * w.L / 5) for k in range(6)]
long_face(w, "E", bd, ALL, LV, Z_COL_TOP)
back_wall(w, 0.0, w.L, w.ground(w=1.0) - 0.4)                # pale green colonnade back wall (review defect 7)
w.mb.box(-OFF, w.L + OFF, 0.0, OFF + 0.06, Z_BEAM, Z_COL_TOP, STUCCO, "FTDLR")
skin(w.mb, -OFF, w.L + OFF, Z_COL_TOP, Z_ROOF, w.holes, STUCCO, OFF, G_W)
coping(w)
emit(w, "E")

# ================================================================== EAST BAR
EB_STEP = (273.6 - 231.0) / 29                       # 29 bays of 1.469 m over the bar, from the east end

w = Wall("EB_N", (EB["u1"], EB["v1"]), (WB["u1"], EB["v1"]))
bd = grid(w, EB["u1"], -1, EB_STEP, WB["u1"], EB["u1"])
long_face(w, "N", bd, ALL, LV, Z_COL_TOP)
colonnade(w, [s for k, s in bd if k >= 0 and k % 6 == 0 and 0.3 < s < w.L - 0.3] + [0.2, w.L - 0.2], 0.0, w.L,
          doors=(w.s_of(u=250.0),))
skin(w.mb, -OFF, w.L + OFF, Z_COL_TOP, Z_ROOF, w.holes, STUCCO, OFF, G_W)
coping(w)
emit(w, "N")

# south face (outward -v), u 234.6..273.6; the east glass stair is its last 4.2 m (plans; Street View 2024)
ES0 = 269.4
w = Wall("EB_S", (PV["u1"], EB["v0"]), (EB["u1"], EB["v0"]))
bd = grid(w, EB["u1"], -1, EB_STEP, PV["u1"], EB["u1"])
zg = w.ground(w=1.0) - 0.5
sk = [(w.s_of(u=ES0) - 0.1, w.L + OFF)]
# the first 3 bays east of the pavilion (u 234.6..239.0) are blank white panels on floors 2-3 (5115 pano, Nov 2024)
long_face(w, "S", bd, ALL, LV, zg, skip=sk, blank=[(0.0, w.s_of(u=239.0), LV[2])])
z0 = w.ground(w.s_of(u=ES0), w.L, w=1.0, fn=max) + 0.15
sa, sb = w.s_of(u=ES0) + 0.1, w.L - 0.1                  # the SE stair: glazed on this S face only, door at its base
glass_curtain(w, sa, sb, z0, Z_ROOF - 0.35, cols=3, row=0.98, door=((sa + sb) / 2 - 0.9, (sa + sb) / 2 + 0.9))
finish(w, "S", z0=zg)
# over the pavilion: 2 finned window bays on floors 2-3 (5115 pano, Nov 2024; review defect 5)
w = Wall("EB_S_up", (EB["u0"], EB["v0"]), (PV["u1"], EB["v0"]))
long_face(w, "S", grid(w, EB["u1"], -1, EB_STEP, EB["u0"], PV["u1"]), lambda k: k >= 0, LV[2:], ZP)
finish(w, "S", z0=ZP)

# east end (u 273.6): solid teal glazed brick with one door at the low grade about mid-face and a wall lamp over it
# (Street View Nov 2017 from the SE corner; review defect 3). The SE stair is glazed on EB_S only.
w = Wall("EB_E", (EB["u1"], EB["v0"]), (EB["u1"], EB["v1"]))
da, db_ = 6.0, 7.0
zd = w.g((da + db_) / 2, 0.6) + 0.02
w.holes.append((da, db_, zd, zd + 2.2))
w.mb.rect_w(da, db_, zd, zd + 2.2, G_W, 1, METAL)                                   # door leaf
w.db.box(da, db_, G_W, G_W + 0.06, zd + 2.15, zd + 2.2, ALU, "FD")                  # frame
w.db.box(da, da + 0.05, G_W, G_W + 0.06, zd, zd + 2.2, ALU, "FR")
w.db.box(db_ - 0.05, db_, G_W, G_W + 0.06, zd, zd + 2.2, ALU, "FL")
w.db.box(db_ - 0.22, db_ - 0.12, G_W + 0.06, G_W + 0.11, zd + 0.98, zd + 1.06, ALU, "FTDLR")   # handle
w.db.box(6.35, 6.65, OFF, OFF + 0.18, zd + 2.55, zd + 2.85, METAL, "FTDLR")         # wall lamp
finish(w, "E", m=TEAL)

# west end of the east bar over the pavilion (u 231.0, v -519.75..-524.95): white painted (review defect 4)
w = Wall("EB_W", (EB["u0"], WB["step_v"]), (EB["u0"], EB["v0"]))
finish(w, "W", z0=ZP)


# ================================================================== ENTRANCE PAVILION (one storey, roof 23.9)
Z_PV_CAP = 23.62                                    # thin white coping on the S / E walls (5115 pano; review defect 10)


def pav_fascia(W, ext, canopy=False):
    """S / E: a thin white coping 23.62-23.98 projecting 0.08 m past the brick face; W: a thin canopy slab
    23.65-23.95 projecting 1.0 m over the storefront and doors (5172 pano, Nov 2024)"""
    if canopy:
        W.mb.box(-ext[0], W.L + ext[1], -0.20, 1.0, 23.65, 23.95, STUCCO, "FBTDLR")
        W.mb.box(-ext[0], W.L + ext[1], -0.20, 0.0, 23.95, PV["top"] + 0.08, STUCCO, "FTLR")
    else:
        W.mb.box(-ext[0], W.L + ext[1], -0.20, OFF + 0.08, Z_PV_CAP, PV["top"] + 0.08, STUCCO, "FBTDLR")


def pav_bay(W, s0, s1, zg, zlo, door=False):
    """storefront bay (archive photo): kick panel, band of 3 small lites, tall pane; or doors + 3-lite transom.
    zg = the bay's floor (its own walk level); zlo = the lowest grade under the bay (kick panels run down to it)"""
    zk = zg + 0.35                                   # kick panel top
    zb = zk + 0.50                                   # small-lite band top
    zg_ = zg
    W.mb.rect_w(s0, s1, zg_, Z_PV_GL, G_W, 1, GLASS)
    W.mb.box(s0, s1, 0.0, G_W + 0.06, Z_PV_GL, Z_PV_CAP + 0.04, STUCCO, "FD")           # white head band to the coping
    zg = zlo + 0.3                                   # kick panels / thresholds go from zg - 0.3 = zlo
    w0, w1 = G_W, G_W + 0.08
    if door:
        zt = zg_ + 2.30
        W.db.box(s0, s1, w0, w1, zt - 0.04, zt + 0.04, ALU, "FTD")
        for k in (1, 2):
            x = s0 + (s1 - s0) * k / 3
            W.db.box(x - 0.04, x + 0.04, w0, w1, zg_, Z_PV_GL, ALU, "FLR")
        W.mb.box(s0, s0 + (s1 - s0) / 3, w0, w0 + 0.06, zg - 0.3, zk, STUCCO, "FTLR")
        W.mb.box(s0 + (s1 - s0) / 3, s1, w0, w0 + 0.06, zg - 0.3, zg_, STUCCO, "FTLR")      # threshold under the doors
        for x in (s0 + (s1 - s0) * 1.5 / 3 - 0.15, s0 + (s1 - s0) * 2.5 / 3 - 0.15):
            W.db.box(x, x + 0.30, w1, w1 + 0.05, zg_ + 0.95, zg_ + 1.03, METAL, "FTDLR")    # push bars
    else:
        W.mb.box(s0, s1, w0, w0 + 0.06, zg - 0.3, zk, STUCCO, "FTLR")
        W.db.box(s0, s1, w0, w1, zb - 0.04, zb + 0.04, ALU, "FTD")
        W.db.box(s0, s1, w0, w1, zk, zk + 0.06, ALU, "FTD")
        for k in (1, 2):
            x = s0 + (s1 - s0) * k / 3
            W.db.box(x - 0.03, x + 0.03, w0, w1, zk, zb, ALU, "FLR")


def pav_glazed(W, s0, s1, nbays, door_bay):
    """per-bay ground (review defect 1): each bay's floor is the highest walk level just outside it, so no glass or
    door ends up below the walk where the grade falls into the areaway / sunken lawn beside the pavilion"""
    bw = (s1 - s0) / nbays
    lows = []
    for k in range(nbays):
        a, b = s0 + k * bw, s0 + (k + 1) * bw
        smp = [W.g(x, 0.6) for x in (a + 0.1, (a + b) / 2, b - 0.1)]
        zf = max(smp) + (0.02 if k == door_bay else 0.05)
        zlo = min(W.ground(a, b, w=1.0), min(smp)) - 0.3
        lows.append(zlo)
        pav_bay(W, a, b, zf, zlo, door=(k == door_bay))
    for k in range(nbays + 1):                                       # light painted posts between the bays
        s = min(max(s0 + k * bw, 0.07), W.L - 0.07)
        zp = min(lows[max(0, min(k, nbays - 1))], lows[max(0, min(k - 1, nbays - 1))])
        W.mb.box(s - 0.08, s + 0.08, 0.0, 0.16, zp, Z_PV_GL, ALU, "FLR")


def pav_solid(W, s0, s1, lamps=()):
    zg = W.ground(s0, s1, w=1.0) - 0.4
    W.mb.rect_w(s0 - 0.02, s1 + 0.02, zg, Z_PV_CAP, OFF, 1, BRICK)
    W.mb.box(s0 - 0.02, s1 + 0.02, 0.0, OFF, zg, Z_PV_CAP, BRICK, "LR")
    for s in lamps:
        W.db.box(s - 0.10, s + 0.10, OFF, OFF + 0.16, 22.35, 22.62, METAL, "FTDLR")


# west front (u 221.1, from the west bar to the street end), 5 bays, entrance doors in the north bay
w = Wall("PV_W", (PV["u0"], WB["v0"]), (PV["u0"], PV["v0"]))
pav_glazed(w, 0.0, w.L, 5, 0)
pav_fascia(w, (0.0, 0.20), canopy=True)
emit(w, "W")
# east side (u 234.6, street end to the east bar): solid pale green brick on the south 6 m with the letters, storefront
# + door on the north 4 m (Street View Nov 2024 from the SE)
w = Wall("PV_E", (PV["u1"], PV["v0"]), (PV["u1"], EB["v0"]))
pav_solid(w, 0.0, 6.0)
pav_glazed(w, 6.0, w.L, 2, 1)
pav_fascia(w, (0.20, 0.0))
emit(w, "E")
sign(w, 0.8, 3.4, 22.15, 22.60, "DONNER HOUSE", side="E")
# street end (v -535.0): solid pale green brick with the applied letters, two wall lamps and a small plaque
w = Wall("PV_S", (PV["u0"], PV["v0"]), (PV["u1"], PV["v0"]))
pav_solid(w, 0.0, w.L, lamps=(0.9, w.L - 0.9))
pav_fascia(w, (0.20, 0.20))
emit(w, "S")
sign(w, 2.8, 6.3, 22.15, 22.60, "DONNER HOUSE", side="S")
sign(w, 12.0, 12.6, 21.25, 21.75, "(small plaque by the SE corner; wording not legible in Street View Nov 2024)",
     m=METAL, side="S")


# ================================================================== ROOFS (world-space builder)
rf = MB()


def fxyz(P, N, m):
    rf.face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox_w(u0, u1, v0, v1, z0, z1, m):
    c = [Vector((*G(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i in range(4):
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        fxyz([(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m)
    fxyz([(p.x, p.y, z1) for p in c], (0, 0, 1), m)


# lidar roof bumps (single 0.5 m cells in the raw points, src/zgrid.py): three vent pipes; curbs and louvre bands on the
# two rooftop units. Nothing else on the roof rises > 0.15 m above the membrane in the lidar.
for u, v, t in ((201.25, -508.25, 30.30), (203.25, -509.25, 31.00), (240.25, -521.25, 30.50)):
    gbox_w(u - 0.12, u + 0.12, v - 0.12, v + 0.12, Z_ROOF - 0.05, t, METAL)
    gbox_w(u - 0.20, u + 0.20, v - 0.20, v + 0.20, t - 0.06, t, METAL)                         # rain cap
for nm, u0, u1, v0, v1, t in MS["RTU"]:
    gbox_w(u0 - 0.15, u1 + 0.15, v0 - 0.15, v1 + 0.15, Z_ROOF - 0.05, Z_ROOF + 0.20, METAL)
    for k in range(1, 4):                                            # louvre bands on the long sides
        z = Z_ROOF + 0.25 + (t - Z_ROOF - 0.4) * k / 4
        gbox_w(u0 - 0.03, u1 + 0.03, v0 - 0.03, v0 + 0.02, z - 0.03, z + 0.03, ALU)
        gbox_w(u0 - 0.03, u1 + 0.03, v1 - 0.02, v1 + 0.03, z - 0.03, z + 0.03, ALU)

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
print("SIGNS", SIGNS)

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
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
