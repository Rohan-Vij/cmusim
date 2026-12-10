# 1019 Devonshire Road (CMU; OSM way/544174655): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1019.blend \
#       --python blender/reference/devonshire_1019/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1019_MASSING; no verify / save), 2. rebuilds every other child collection
# of DEVONSHIRE_1019 (FACADE_W / N / S / E, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a brick skin OFF proud of its massing face with openings recessed back to the glass, so the massing
# stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2023, pano at 40.4466785,-79.9438183 (G ~145.0, 184.1), heading 90, fov 90 and 45: the W front
#     head-on. Scale from the facade width (13.58 m = 812 px at fov 45, ~59.8 px/m) and the soffit (15.49); every
#     position below is read off that view (+-0.1 m).
#   Street View Sep 2023, pano at 40.4467691,-79.943823 (in front of 1011), heading 125: the NW corner, the N gable
#     (attic window beside the chimney, windows near the W corner on both floors), all three front dormers.
#   Street View Sep 2023, pano at 40.4465888,-79.9438131 (in front of 1020/1021), heading 55: the SW corner (S gable
#     under shrubs and the front tree).
#   Not seen at street level (ASSUMED from the massing pass's Google 3D notes): the back of the main block, the wing,
#     the ell, the rear door / canopy.
# Frames: G = building grid (massing.py): u east (away from the street), v north, TH = +0.9 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1019", "DEVONSHIRE_1019"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, dem_at = MS["G"], MS["dem_at"]
UW, UE, VS, VN = MS["MAIN_WALL"]                    # 159.60 / 167.25 / 174.30 / 187.88
WG_U1, WV0, WV1 = MS["WING_WALL"][1], MS["WING_WALL"][2], MS["WING_WALL"][3]    # 174.45 / 179.25 / 186.30
EL_U1 = MS["ELL_WALL"][1]                           # 179.85
MAIN_PLANES, RIDGE_U = MS["MAIN_PLANES"], MS["MAIN_RIDGE_U"]
WING_PLANES, ELL_PLANES = MS["WING_PLANES"], MS["ELL_PLANES"]
FD = MS["FASCIA_D"]
Z_BASE = MS["Z_BASE"]
Z_SOF = MS["Z_MAIN_SOFFIT"]                         # 15.49
PORT = MS["PORTICO"]
RP = MS["REAR_PORCH"]


def _soffit(planes, e0, e1):
    (a0, b0), (a1, b1) = planes
    return min(a0 * e0 + b0, a1 * e1 + b1) - FD


Z_WSOF = _soffit(WING_PLANES, *MS["WING_EAVE_V"])   # 14.90
Z_ESOF = _soffit(ELL_PLANES, *MS["ELL_EAVE_V"])     # 12.44
zW = lambda u: MAIN_PLANES[0][0] * u + MAIN_PLANES[0][1]
zE = lambda u: MAIN_PLANES[1][0] * u + MAIN_PLANES[1][1]
zES = lambda v: ELL_PLANES[0][0] * v + ELL_PLANES[0][1]
zEN = lambda v: ELL_PLANES[1][0] * v + ELL_PLANES[1][1]
ELL_RIDGE_V = (ELL_PLANES[1][1] - ELL_PLANES[0][1]) / (ELL_PLANES[0][0] - ELL_PLANES[1][0])

OFF, GW = 0.10, 0.03            # brick skin / glass plane (w, m outward of the massing wall)
FF = 9.65                       # ground floor (one step over the front walk, 9.2-9.3)
GR = (10.55, 12.30)             # ground-floor windows, sill / head (Street View head-on: 10.6 / 12.31)
UP = (13.80, 15.08)             # 2nd-floor windows (13.81 / 15.15 to the frame top)
WIN_W = 1.05                    # front window opening (1.14 m over the frame)
SIDE_W = 0.90                   # gable / rear windows (ASSUMED narrower)
Z_QTOP = Z_SOF - 0.16           # quoins stop under the bed moulding
V_C = 181.10                    # front centre bay / door (the dormer symmetry axis is 181.09)
V_BAYS = (184.97, 177.21)       # outer bays (under the outer dormers; head-on 184.99 / 177.2)

BRICK, SLATE, WHITE = "MAT_BrickRed", "MAT_Slate", "MAT_TrimWhite"
GLASS, DARK, RED, CONC, GBLK = "MAT_Glass", "MAT_MullionDark", "MAT_PaintRed", "MAT_Concrete", "MAT_GlassLight"


def gzu(u, v):
    return dem_at(*G(u, v))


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(DARK, (0.15, 0.16, 0.17), 0.5)                        # black shutters, downspouts, lanterns (shared name)
mat(RED, (0.62, 0.17, 0.12), 0.55, 0.3)                   # the red front door (shared with Alumni House)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # stoop, steps, sills, chimney caps (shared)
mat(GBLK, (0.38, 0.50, 0.52), 0.15, 0.1, cull=False)      # glass-block basement windows (shared value)
assert all(n in bpy.data.materials for n in (BRICK, SLATE, WHITE))     # massing.py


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
        P = [Vector(p) for p in P]
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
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
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(u1, w0, w1, z0, z1, 1, m)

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

    def uv(s, sc, w=0.0):
        """grid (u, v) of a wall-local point"""
        a, b = s.a, s.b
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        tu, tv = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        return a[0] + tu * sc + tv * w, a[1] + tv * sc - tu * w

    def ground(s, sc, w=1.0):
        return gzu(*s.uv(sc, w))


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
def skin(mb, s0, s1, z0, z1, holes, m, w_out=OFF, w_in=GW):
    """Flat skin face at w_out with rectangular holes (a, b, za, zb[, "stepped"]); each hole gets reveals back to w_in.
    A "stepped" hole (a door) gets no bottom reveal."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            clip = [h[0] < s0 - 1e-6, h[1] > s1 + 1e-6, h[2] < z0 - 1e-6, h[3] > z1 + 1e-6]
            if len(h) > 4 and h[4] == "stepped":
                clip[2] = True
            H.append((a, b, za, zb, clip, len(h) > 4 and h[4] == "arch"))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb, clip, arch) in H:
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zb if not arch else arch_spring(a, b, zb), 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zb if not arch else arch_spring(a, b, zb), -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3] and not arch:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)


def arch_spring(a, b, zc):
    """springing z of a semicircular head of width b - a whose crown is zc"""
    return zc - (b - a) / 2


# ------------------------------------------------------------------ openings
def sash66(W, a, b, za, zh, lites=(3, 2)):
    """white double-hung, 6-over-6 (Street View: 6/6 sashes throughout): frame, meeting rail, muntins"""
    d0, d1 = GW, GW + 0.05
    fw = 0.07
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    zm = (za + zh) / 2
    W.db.box(a + fw, b - fw, d0, d1 + 0.02, zm - 0.04, zm + 0.04, WHITE, "FTD")          # meeting rail
    nx, nz = lites
    for k in range(1, nx):
        x = a + fw + (b - a - 2 * fw) * k / nx
        W.db.box(x - 0.012, x + 0.012, d0, d0 + 0.03, za + fw, zh - fw, WHITE, "FLR")
    for z0s, z1s in ((za + fw, zm - 0.04), (zm + 0.04, zh - fw)):
        for k in range(1, nz):
            z = z0s + (z1s - z0s) * k / nz
            W.db.box(a + fw, b - fw, d0, d0 + 0.03, z - 0.012, z + 0.012, WHITE, "FTD")


def shutters(W, a, b, za, zh, sw=None):
    """black panelled shutters either side (Street View: full height of the sash, about 0.37 m each)"""
    sw = sw or min(0.42, (b - a) * 0.36)
    for x0, x1 in ((a - 0.04 - sw, a - 0.04), (b + 0.04, b + 0.04 + sw)):
        W.db.box(x0, x1, OFF, OFF + 0.035, za - 0.02, zh + 0.02, DARK, "FTDLR")
        for zz in (za + (zh - za) * 0.33, za + (zh - za) * 0.66):                          # panel rails
            W.db.box(x0 + 0.03, x1 - 0.03, OFF + 0.035, OFF + 0.045, zz - 0.025, zz + 0.025, DARK, "FTD")


def window(W, sc, width, za, zh, shut=False, lites=(3, 2), lintel=True):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash66(W, a, b, za, zh, lites)
    W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.05, za - 0.08, za, CONC, "FTDLR")                 # stone sill
    if lintel:                                                                                    # soldier course
        W.db.box(a - 0.10, b + 0.10, OFF, OFF + 0.015, zh, zh + 0.22, BRICK, "FTDLR")
    if shut:
        shutters(W, a, b, za, zh)


def glass_block(W, sc, width, za, zh):
    """glass-block basement light at grade (Street View: under the outer front windows)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW + 0.02, 1, GBLK)
    for k in range(1, 4):
        x = a + (b - a) * k / 4
        W.db.box(x - 0.01, x + 0.01, GW + 0.02, GW + 0.03, za, zh, WHITE, "F")
    W.db.box(a, b, GW + 0.02, GW + 0.03, (za + zh) / 2 - 0.01, (za + zh) / 2 + 0.01, WHITE, "F")
    W.mb.box(a - 0.04, b + 0.04, GW, OFF + 0.03, za - 0.06, za, CONC, "FTLR")


def door(W, sc, width, zs, zt, leaf=RED, glazed_top=False):
    """panelled door in a recess: leaf, raised panels, knob, threshold"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, leaf)
    if glazed_top:
        W.db.box(a + 0.12, b - 0.12, GW, GW + 0.01, zt - 0.85, zt - 0.20, GLASS, "F")
    for z0, z1 in ((zs + 0.15, zs + 0.85), (zs + 0.95, zt - (0.95 if glazed_top else 0.15))):
        for x0, x1 in ((a + 0.10, (a + b) / 2 - 0.05), ((a + b) / 2 + 0.05, b - 0.10)):
            W.db.box(x0, x1, GW, GW + 0.02, z0, z1, leaf, "FTDLR")
    W.db.box(b - 0.16, b - 0.10, GW, GW + 0.07, zs + 0.95, zs + 1.02, "MAT_TrimWhite" if leaf != WHITE else DARK,
             "FTDLR")
    W.mb.box(a, b, 0.0, OFF + 0.04, zs - 0.04, zs + 0.01, CONC, "FTLR")                      # threshold


def quoins(W, s_corner, sgn, z0, z1, long=0.58, short=0.36, h=0.30, gap=0.04, phase=0, ext=0.0):
    """raised brick quoins (Street View: alternating long / short blocks, ~4 courses each, at every front corner and
    both edges of the centre bay). From s_corner into the wall along sgn; ext extends the block past the corner (to
    wrap the adjacent face's quoin thickness)."""
    k = 0
    z = z0
    while z + h <= z1 + 1e-6:
        ln = long if (k + phase) % 2 == 0 else short
        x0, x1 = sorted((s_corner - sgn * ext, s_corner + sgn * ln))
        W.db.box(x0, x1, OFF, OFF + 0.03, z, z + h, BRICK, "FTDLR")
        z += h + gap
        k += 1


def centre_quoins(W, sc, z0, z1, long=0.52, short=0.34, h=0.30, gap=0.04):
    k = 0
    z = z0
    while z + h <= z1 + 1e-6:
        ln = long if k % 2 == 0 else short
        W.db.box(sc - ln / 2, sc + ln / 2, OFF, OFF + 0.03, z, z + h, BRICK, "FTDLR")
        z += h + gap
        k += 1


def downspout(W, sc, z0, z1, m=DARK):
    W.db.box(sc - 0.045, sc + 0.045, OFF + 0.02, OFF + 0.11, z0, z1, m, "FTLR")


def bed_moulding(W, s0, s1, z1=Z_SOF, h=0.16):
    """white bed moulding / frieze strip under the boxed cornice"""
    W.mb.box(s0, s1, OFF - 0.01, OFF + 0.05, z1 - h, z1, WHITE, "FD")


def poly_skin(W, pts, m=BRICK, w=OFF):
    """one flat polygon of skin at w (the gable triangles); pts = [(s, z), ...]"""
    W.mb.face([(s, w, z) for s, z in pts], (0, 1, 0), m)


def attic_quarter(W, s_vert, sgn, zb, r=0.52, n=6):
    """quarter-round attic window: straight jamb at s_vert (against the chimney), sill zb, arc away along sgn.
    Glass and a white frame on the skin (detail; too small to recess)."""
    P = [(s_vert, zb)] + [(s_vert + sgn * r * math.cos(math.pi / 2 * k / n), zb + r * math.sin(math.pi / 2 * k / n))
                          for k in range(n + 1)]
    W.db.face([(s, OFF + 0.005, z) for s, z in P], (0, 1, 0), GLASS)
    # white frame: radial bars and an arc band
    for k in range(n):
        a0, a1 = math.pi / 2 * k / n, math.pi / 2 * (k + 1) / n
        for rr0, rr1 in ((r, r + 0.08),):
            q = [(s_vert + sgn * rr0 * math.cos(a0), zb + rr0 * math.sin(a0)),
                 (s_vert + sgn * rr0 * math.cos(a1), zb + rr0 * math.sin(a1)),
                 (s_vert + sgn * rr1 * math.cos(a1), zb + rr1 * math.sin(a1)),
                 (s_vert + sgn * rr1 * math.cos(a0), zb + rr1 * math.sin(a0))]
            W.db.face([(s, OFF + 0.025, z) for s, z in q], (0, 1, 0), WHITE)
    x0, x1 = sorted((s_vert - sgn * 0.06, s_vert + sgn * (r + 0.08)))
    W.db.box(x0, x1, OFF, OFF + 0.05, zb - 0.07, zb, WHITE, "FTDLR")                          # sill
    for ang in (math.pi / 6, math.pi / 3):
        x, z = s_vert + sgn * r * math.cos(ang), zb + r * math.sin(ang)
        W.db.face([(s_vert, OFF + 0.02, zb), (s_vert, OFF + 0.02, zb + 0.03), (x, OFF + 0.02, z + 0.02),
                   (x, OFF + 0.02, z - 0.02)], (0, 1, 0), WHITE)
    x0, x1 = sorted((s_vert - sgn * 0.06, s_vert))
    W.db.box(x0, x1, OFF, OFF + 0.04, zb, zb + r + 0.08, WHITE, "FTLR")                       # straight jamb


# ================================================================== W FRONT (Devonshire Rd, outward -u)
def facade_w():
    w = Wall("W", (UW, VN), (UW, VS))                          # s = VN - v
    S = lambda v: VN - v
    L = w.L
    for v in V_BAYS:
        window(w, S(v), WIN_W, *GR, shut=True)
        window(w, S(v), WIN_W, *UP, shut=True)
        glass_block(w, S(v), 0.62, gzu(UW - 0.5, v) + 0.06, gzu(UW - 0.5, v) + 0.40)
    # --- centre bay: red panelled door in a white surround, "1019" over it, the portico; arched window above.
    sd = S(V_C)
    DW, DT = 1.02, 11.75                                        # leaf 9.65..11.75 (head-on: 1.93-2.1 m)
    door(w, sd, DW, FF, DT)
    a, b = sd - DW / 2, sd + DW / 2
    w.holes[-1] = (a, b, FF, 12.15, "stepped")                  # the recess includes the number panel
    w.mb.rect_w(a, b, DT, 12.15, GW, 1, WHITE)                  # white panel over the door (house number)
    w.db.box(a - 0.02, b + 0.02, GW, GW + 0.05, DT, DT + 0.05, WHITE, "FTDLR")
    for x0, x1 in ((a - 0.24, a), (b, b + 0.24)):               # door-surround pilasters (white, fluted look)
        w.mb.box(x0, x1, OFF, OFF + 0.06, FF - 0.02, 12.15, WHITE, "FLR")
    w.mb.box(a - 0.30, b + 0.30, OFF, OFF + 0.09, 12.05, 12.20, WHITE, "FDLR")               # lintel band
    # arched window over the portico (head-on: glass 1.10 wide, sill on the portico top, crown ~15.0)
    aw, z_s, z_c = 1.10, 12.95, 15.00
    a, b = sd - aw / 2, sd + aw / 2
    z_sp = arch_spring(a, b, z_c)
    w.holes.append((a, b, z_s, z_c, "arch"))
    w.mb.rect_w(a, b, z_s, z_sp, GW, 1, GLASS)
    sash66(w, a, b, z_s, z_sp, lites=(3, 2))
    r = aw / 2
    NA = 10
    arc = [(sd + r * math.cos(math.pi * k / NA), z_sp + r * math.sin(math.pi * k / NA)) for k in range(NA + 1)]
    w.mb.face([(s, GW, z) for s, z in arc], (0, 1, 0), GLASS)                                  # fanlight glass
    for k in range(NA):                                                                        # brick reveal (intrados)
        (s0, z0), (s1, z1) = arc[k], arc[k + 1]
        w.mb.face([(s0, GW, z0), (s1, GW, z1), (s1, OFF, z1), (s0, OFF, z0)], (sd - (s0 + s1) / 2, 0, z_sp - (z0 + z1) / 2),
                  BRICK)
    # skin spandrels between the arch and the rectangular hole's top corners
    for k in range(NA):
        (s0, z0), (s1, z1) = arc[k], arc[k + 1]
        cs = b if (s0 + s1) / 2 > sd else a
        w.mb.face([(s0, OFF, z0), (s1, OFF, z1), (cs, OFF, z_c)], (0, 1, 0), BRICK)
    for k in range(1, 4):                                                                      # fan muntins
        ang = math.pi * k / 4
        w.db.face([(sd - 0.015, GW + 0.02, z_sp), (sd + 0.015, GW + 0.02, z_sp),
                   (sd + r * math.cos(ang) + 0.015, GW + 0.02, z_sp + r * math.sin(ang)),
                   (sd + r * math.cos(ang) - 0.015, GW + 0.02, z_sp + r * math.sin(ang))], (0, 1, 0), WHITE)
    w.db.box(a, b, GW, GW + 0.05, z_sp - 0.03, z_sp + 0.03, WHITE, "FTD")                    # transom bar
    # white arched architrave with a keystone (head-on: ~0.15 m band, sill on the entablature)
    ra, rb = r + 0.02, r + 0.17
    for k in range(NA):
        t0, t1 = math.pi * k / NA, math.pi * (k + 1) / NA
        q = [(sd + ra * math.cos(t0), z_sp + ra * math.sin(t0)), (sd + ra * math.cos(t1), z_sp + ra * math.sin(t1)),
             (sd + rb * math.cos(t1), z_sp + rb * math.sin(t1)), (sd + rb * math.cos(t0), z_sp + rb * math.sin(t0))]
        w.db.face([(s, OFF + 0.04, z) for s, z in q], (0, 1, 0), WHITE)
        w.db.face([(q[3][0], OFF, q[3][1]), (q[2][0], OFF, q[2][1]), (q[2][0], OFF + 0.04, q[2][1]),
                   (q[3][0], OFF + 0.04, q[3][1])], (q[3][0] + q[2][0] - 2 * sd, 0, q[3][1] + q[2][1] - 2 * z_sp), WHITE)
    for x0, x1 in ((a - 0.15, a - 0.02), (b + 0.02, b + 0.15)):
        w.db.box(x0, x1, OFF, OFF + 0.04, z_s, z_sp, WHITE, "FLR")
    w.db.box(sd - 0.11, sd + 0.11, OFF, OFF + 0.07, z_c - 0.02, z_c + 0.26, WHITE, "FTDLR")          # keystone
    w.db.box(a - 0.20, b + 0.20, OFF, OFF + 0.08, z_s - 0.10, z_s, WHITE, "FTDLR")                   # sill
    # brick skin, quoins at both front corners and on both edges of the centre bay
    s0, s1 = -OFF, L + OFF
    skin(w.mb, s0, s1, Z_BASE, Z_SOF + 0.01, w.holes, BRICK)
    bed_moulding(w, s0, s1)
    zq = min(gzu(UW - 0.5, VN), gzu(UW - 0.5, VS)) - 0.05
    quoins(w, -OFF, 1, zq, Z_QTOP, ext=0.03)
    quoins(w, L + OFF, -1, zq, Z_QTOP, ext=0.03)
    for v in (V_C + 1.98, V_C - 1.98):                       # head-on: quoin strips at 765 / 1005 px
        centre_quoins(w, S(v), gzu(UW - 0.5, v) - 0.05, Z_QTOP)
    for v in (V_C + 2.35, V_C - 2.35):                       # dark downspouts just outside the strips
        downspout(w, S(v), gzu(UW - 0.5, v) - 0.05, Z_SOF - 0.02)
    # lanterns either side of the door (head-on: black carriage lanterns at ~11.3)
    for v in (V_C + 1.27, V_C - 1.27):
        sc = S(v)
        w.db.box(sc - 0.09, sc + 0.09, OFF + 0.10, OFF + 0.26, 11.05, 11.45, GLASS, "FTDLR")
        w.db.box(sc - 0.11, sc + 0.11, OFF + 0.08, OFF + 0.28, 11.45, 11.55, DARK, "FTDLR")
        w.db.box(sc - 0.11, sc + 0.11, OFF + 0.08, OFF + 0.28, 10.98, 11.05, DARK, "FTDLR")
        w.db.box(sc - 0.03, sc + 0.03, OFF, OFF + 0.12, 11.20, 11.30, DARK, "FTDLR")
    # house number over the door (head-on: "1019" on the white panel)
    sg = MB()
    sg.box(sd - 0.30, sd + 0.30, GW, GW + 0.02, DT + 0.08, 12.07, WHITE, "FTDLR")
    ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = w.M
    ob["text"] = "1019"
    ob["cm_collide"] = 0
    print("W grade N/S", round(gzu(UW - 0.5, VN), 2), round(gzu(UW - 0.5, VS), 2), "door", round(gzu(UW - 1.5, V_C), 2))
    emit(w, "W")


# ================================================================== N and S gables
def gable_top(W, Sfun, u_lo, u_hi, z_sof):
    """gable triangle on the skin plane, under the rake plate (its soffit is FD under the roof planes)"""
    pts = [(Sfun(u_hi), z_sof), (Sfun(u_hi), zE(u_hi) - FD), (Sfun(RIDGE_U), zW(RIDGE_U) - FD),
           (Sfun(u_lo), zW(u_lo) - FD), (Sfun(u_lo), z_sof)]
    poly_skin(W, pts)


def cornice_return(W, s_corner, sgn, depth, z_sof=Z_SOF):
    """white boxed cornice returning ~0.9 m along the gable at each eave corner (Street View, NW corner)"""
    x0, x1 = sorted((s_corner - sgn * depth, s_corner + sgn * 0.95))
    W.mb.box(x0, x1, 0.0, OFF + 0.30, z_sof - 0.18, z_sof + 0.22, WHITE, "FTDLR")
    W.db.box(x0 - 0.02, x1 + 0.02, 0.0, OFF + 0.33, z_sof + 0.22, z_sof + 0.27, SLATE, "FTLR")


def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))                          # s = UE - u
    S = lambda u: UE - u
    L = w.L
    # NW oblique: one window near the W corner on each floor; ASSUMED a second one toward the E corner
    for u in (161.05, 165.80):
        window(w, S(u), SIDE_W, *GR, shut=True)
        window(w, S(u), SIDE_W, *UP, shut=True)
    s0, s1 = -OFF, L + OFF
    skin(w.mb, s0, s1, Z_BASE, Z_SOF + 0.01, w.holes, BRICK)
    gable_top(w, S, UW - OFF, UE + OFF, Z_SOF + 0.01)
    # quarter-round attic windows flanking the chimney (u 162.30..164.45)
    attic_quarter(w, S(162.20), 1, 16.35)
    attic_quarter(w, S(164.55), -1, 16.35)
    bed_moulding(w, s0, s1)
    cornice_return(w, L + OFF, -1, UW - MS["MAIN_EAVE_U"][0])       # front (W) corner
    cornice_return(w, -OFF, 1, MS["MAIN_EAVE_U"][1] - UE)          # back (E) corner
    zq = gzu(UW + 0.5, VN + 0.6) - 0.05
    quoins(w, L + OFF, -1, zq, Z_QTOP, phase=1, ext=0.03)
    quoins(w, -OFF, 1, gzu(UE - 0.5, VN + 0.6) - 0.05, Z_QTOP, phase=1, ext=0.03)
    downspout(w, 0.35, gzu(UE - 0.3, VN + 0.6) - 0.05, Z_SOF - 0.02)
    emit(w, "N")


def facade_s():
    w = Wall("S", (UW, VS), (UE, VS))                          # s = u - UW
    S = lambda u: u - UW
    L = w.L
    # SW oblique: a shuttered window near the W corner on each floor; the E one under the shrubs (ASSUMED)
    for u in (161.05, 165.80):
        window(w, S(u), SIDE_W, *GR, shut=True)
        window(w, S(u), SIDE_W, *UP, shut=True)
    s0, s1 = -OFF, L + OFF
    skin(w.mb, s0, s1, Z_BASE, Z_SOF + 0.01, w.holes, BRICK)
    gable_top(w, S, UW - OFF, UE + OFF, Z_SOF + 0.01)
    attic_quarter(w, S(162.20), -1, 16.35)
    attic_quarter(w, S(164.55), 1, 16.35)
    bed_moulding(w, s0, s1)
    cornice_return(w, -OFF, 1, UW - MS["MAIN_EAVE_U"][0])
    cornice_return(w, L + OFF, -1, MS["MAIN_EAVE_U"][1] - UE)
    quoins(w, -OFF, 1, gzu(UW + 0.5, VS - 0.6) - 0.05, Z_QTOP, phase=1, ext=0.03)
    quoins(w, L + OFF, -1, gzu(UE - 0.5, VS - 0.6) - 0.05, Z_QTOP, phase=1, ext=0.03)
    downspout(w, L - 0.35, gzu(UE - 0.3, VS - 0.6) - 0.05, Z_SOF - 0.02)
    emit(w, "S")


# ================================================================== main block E (back), S and N of the wing
def facade_e_main():
    w = Wall("E_MainS", (UE, VS), (UE, WV0))                   # s = v - VS
    S = lambda v: v - VS
    window(w, S(176.88), SIDE_W, *GR, shut=True)               # aligned with the S back dormer (ASSUMED)
    window(w, S(176.88), SIDE_W, *UP, shut=True)
    skin(w.mb, -OFF, w.L - OFF, Z_BASE, Z_SOF + 0.01, w.holes, BRICK)
    bed_moulding(w, -OFF, w.L - OFF)
    quoins(w, -OFF, 1, gzu(UE + 0.5, VS + 0.5) - 0.05, Z_QTOP, ext=0.03)
    emit(w, "E")
    # N of the wing: the back door under the NE-corner canopy (M_RearCanopy, slab 12.80-13.05; ASSUMED door)
    w = Wall("E_MainN", (UE, WV1), (UE, VN))                   # s = v - WV1
    S = lambda v: v - WV1
    zd = gzu(UE + 0.6, 187.0) + 0.18
    door(w, S(186.95), 0.86, zd, zd + 2.05, leaf=WHITE, glazed_top=True)
    w.db.box(S(186.95) - 0.55, S(186.95) + 0.55, OFF, OFF + 0.05, zd + 2.05, zd + 2.20, WHITE, "FTDLR")
    window(w, S(186.95), 0.80, *UP)
    skin(w.mb, OFF, w.L + OFF, Z_BASE, Z_SOF + 0.01, w.holes, BRICK)
    bed_moulding(w, OFF, w.L + OFF)
    emit(w, "E")
    return zd


# ================================================================== rear wing (two storeys) and ell (1.5 storeys)
def facade_wing_ell():
    # wing S (patio side; Google 3D SE oblique: three 2nd-floor windows; ground floor ASSUMED: two windows + a door)
    w = Wall("Wing_S", (UE, WV0), (WG_U1, WV0))                # s = u - UE
    S = lambda u: u - UE
    for u in (168.55, 170.85, 173.15):
        window(w, S(u), SIDE_W, 13.55, 14.72, shut=True)
    for u in (168.55, 173.15):
        window(w, S(u), SIDE_W, *GR, shut=True)
    zd = gzu(170.85, WV0 - 0.8) + 0.18
    door(w, S(170.85), 0.90, zd, zd + 2.10, leaf=WHITE, glazed_top=True)
    skin(w.mb, OFF, w.L, Z_BASE, Z_WSOF + 0.01, w.holes, BRICK)
    w.mb.rect_s(w.L, 0.0, OFF, Z_ESOF, Z_WSOF + 0.01, 1, BRICK)
    bed_moulding(w, OFF, w.L, Z_WSOF + 0.01, 0.12)
    emit(w, "S")
    # wing N (drive side; ASSUMED: two upper windows, one ground window E of the canopy)
    w = Wall("Wing_N", (WG_U1, WV1), (UE, WV1))                # s = WG_U1 - u
    S = lambda u: WG_U1 - u
    for u in (170.30, 172.90):
        window(w, S(u), SIDE_W, 13.55, 14.72, shut=True)
    window(w, S(171.60), SIDE_W, *GR, shut=True)
    skin(w.mb, 0.0, w.L - OFF, Z_BASE, Z_WSOF + 0.01, w.holes, BRICK)
    w.mb.rect_s(0.0, 0.0, OFF, Z_ESOF, Z_WSOF + 0.01, -1, BRICK)
    bed_moulding(w, 0.0, w.L - OFF, Z_WSOF + 0.01, 0.12)
    downspout(w, 0.30, gzu(WG_U1 - 0.3, WV1 + 0.6) - 0.05, Z_WSOF - 0.02)
    emit(w, "N")
    # ell S (ASSUMED: two windows to the patio)
    w = Wall("Ell_S", (WG_U1, WV0), (EL_U1, WV0))              # s = u - WG_U1
    S = lambda u: u - WG_U1
    for u in (175.70, 178.35):
        window(w, S(u), SIDE_W, 10.65, 12.05, shut=True)
    skin(w.mb, 0.0, w.L + OFF, Z_BASE, Z_ESOF + 0.01, w.holes, BRICK)
    downspout(w, w.L - 0.30, gzu(EL_U1 - 0.3, WV0 - 0.6) - 0.05, Z_ESOF - 0.02)
    emit(w, "S")
    # ell N (ASSUMED: two windows)
    w = Wall("Ell_N", (EL_U1, WV1), (WG_U1, WV1))              # s = EL_U1 - u
    S = lambda u: EL_U1 - u
    for u in (175.70, 178.35):
        window(w, S(u), SIDE_W, 10.65, 12.05, shut=True)
    skin(w.mb, -OFF, w.L, Z_BASE, Z_ESOF + 0.01, w.holes, BRICK)
    emit(w, "N")
    # ell E gable (back garden; ASSUMED: a door and a window, an attic window in the gable)
    w = Wall("Ell_E", (EL_U1, WV0), (EL_U1, WV1))              # s = v - WV0
    S = lambda v: v - WV0
    zd = gzu(EL_U1 + 0.8, 181.4) + 0.18
    door(w, S(181.40), 0.90, zd, zd + 2.10, leaf=WHITE, glazed_top=True)
    window(w, S(184.40), SIDE_W, 10.65, 12.05, shut=True)
    window(w, S(ELL_RIDGE_V), 0.70, 13.55, 14.55)
    s0, s1 = -OFF, w.L + OFF
    skin(w.mb, s0, s1, Z_BASE, Z_ESOF + 0.01, w.holes, BRICK)
    # gable triangle under the ell's rake plate: its own holes (the attic window) cut by horizontal bands
    za = Z_ESOF + 0.01
    top_at = lambda v: (zES(v) if v <= ELL_RIDGE_V else zEN(v)) - FD
    hole = [h for h in w.holes if h[2] > za - 0.01]
    skin(w.mb, S(ELL_RIDGE_V) - 0.75, S(ELL_RIDGE_V) + 0.75, za, 13.55 + 1.00 + 0.30, hole, BRICK)
    zr = top_at(ELL_RIDGE_V)
    # the rest of the gable: two side polygons + the apex over the window band (the band top 14.85 is under the
    # rake soffit everywhere in sl..sr: 15.66 at its edges)
    zb_band = 14.85
    sl, sr = S(ELL_RIDGE_V) - 0.75, S(ELL_RIDGE_V) + 0.75
    T = lambda s: top_at(WV0 + s)
    poly_skin(w, [(s0, za), (sl, za), (sl, T(sl)), (s0, T(s0))])
    poly_skin(w, [(sr, za), (s1, za), (s1, T(s1)), (sr, T(sr))])
    poly_skin(w, [(sl, zb_band), (sr, zb_band), (sr, T(sr)), (S(ELL_RIDGE_V), zr), (sl, T(sl))])
    downspout(w, w.L + 0.05 - 0.30, gzu(EL_U1 + 0.3, WV1 - 0.3) - 0.05, Z_ESOF - 0.02)
    emit(w, "E")


facade_w()
facade_n()
facade_s()
Z_BACKDOOR = facade_e_main()
facade_wing_ell()


# ================================================================== world-space builders (grid G)
def W3(p):
    x, y = G(p[0], p[1])
    return Vector((x, y, p[2]))


def NRM(d):
    return tuple(W3(d) - W3((0, 0, 0)))


def fxyz(mb, P, N, m):
    mb.face_xyz([W3(p) for p in P], NRM(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    if "S" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], (0, -1, 0), m)
    if "N" in sides: fxyz(mb, [(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], (0, 1, 0), m)
    if "E" in sides: fxyz(mb, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], (1, 0, 0), m)
    if "W" in sides: fxyz(mb, [(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)], (-1, 0, 0), m)
    if "T" in sides: fxyz(mb, [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], (0, 0, 1), m)
    if "D" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)], (0, 0, -1), m)


def column(mb, u, v, r, z0, z1, m, n=12):
    P = [(u + r * math.cos(2 * math.pi * (k + 0.5) / n), v + r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        fxyz(mb, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
             ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - v, 0), m)


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roofs (collide), roof detail

# ================================================================== ENTRY: portico, stoop, step (W front)
# Street View head-on: two white round (Tuscan) columns at the entablature's outer corners, flat pilasters on the wall
# behind them, a plain white entablature with a projecting cornice (massing slab 12.20-12.70), brick-edged walk.
U_SKIN = UW - OFF
pu0, pu1, pv0, pv1, pz0, pz1 = PORT
g_st = gzu(pu0 - 0.6, V_C)
Z_STOOP = FF - 0.03
gbox(ent, pu0 - 0.10, U_SKIN, pv0 - 0.10, pv1 + 0.10, g_st - 0.30, Z_STOOP, CONC, "SNWT")            # stoop
n_r = max(1, round((Z_STOOP - g_st) / 0.18))
rise = (Z_STOOP - g_st) / n_r
for j in range(1, n_r):
    gbox(ent, pu0 - 0.10 - j * 0.30, pu0 - 0.10 - (j - 1) * 0.30, V_C - 0.85, V_C + 0.85, g_st - 0.30,
         Z_STOOP - j * rise, CONC, "SNWT")
CU = pu0 + 0.20
for v in (pv0 + 0.22, pv1 - 0.22):
    gbox(ent_d, CU - 0.19, CU + 0.19, v - 0.19, v + 0.19, Z_STOOP, Z_STOOP + 0.22, WHITE, "SNEWT")    # plinth
    column(ent, CU, v, 0.14, Z_STOOP + 0.22, pz0 - 0.20, WHITE)
    gbox(ent_d, CU - 0.17, CU + 0.17, v - 0.17, v + 0.17, pz0 - 0.20, pz0 - 0.06, WHITE, "SNEWTD")   # capital
    gbox(ent_d, CU - 0.20, CU + 0.20, v - 0.20, v + 0.20, pz0 - 0.06, pz0, WHITE, "SNEWTD")          # abacus
    gbox(ent_d, U_SKIN - 0.07, U_SKIN, v - 0.15, v + 0.15, Z_STOOP, pz0, WHITE, "SNW")              # pilaster
# entablature: architrave fascia + projecting cornice round the massing slab (front and both ends)
gbox(ent_d, pu0 - 0.03, U_SKIN, pv0 - 0.03, pv1 + 0.03, pz0, pz0 + 0.18, WHITE, "SNW")
gbox(ent_d, pu0 - 0.12, U_SKIN, pv0 - 0.12, pv1 + 0.12, pz1 - 0.14, pz1 + 0.02, WHITE, "SNWTD")
print("STOOP grade", round(g_st, 2), "top", Z_STOOP, "risers", n_r, "rise", round(rise, 3))

# ================================================================== REAR canopy (NE inside corner): white fascia, brackets
ru0, ru1, rv0, rv1, rz0, rz1 = RP
gbox(ent_d, ru1, ru1 + 0.04, rv0 + 0.10, rv1 + 0.04, rz0 - 0.05, rz1 + 0.02, WHITE, "SNET")
gbox(ent_d, ru0 + 0.10, ru1 + 0.04, rv1, rv1 + 0.04, rz0 - 0.05, rz1 + 0.02, WHITE, "NEWT")
# export pass (review defect 3, ASSUMED form): the slab is 3.6 m over grade (lidar 12.99-13.05), 1.4 m over the door
# head, so it is a small porch roof on two white square posts at its outer corners, over a step the canopy's size
# (the knee braces of the facade pass are dropped).
g_back = gzu(UE + 0.8, 186.95)
Z_BSTEP = Z_BACKDOOR - 0.03
gbox(ent, UE + OFF, ru1, 186.40, rv1, g_back - 0.25, Z_BSTEP, CONC, "SNET")                          # back step
for v in (186.47, 187.98):                                              # porch posts (no collision: detail)
    gbox(ent_d, ru1 - 0.13, ru1 - 0.01, v - 0.06, v + 0.06, Z_BSTEP, rz0, WHITE, "SNEW")

# export pass (review defect 4): concrete steps under the wing S patio door and the ell E door (sills ~0.2 m up)
zd_w = gzu(170.85, WV0 - 0.8) + 0.18
gbox(ent, 170.25, 171.45, WV0 - 0.45, WV0 - OFF, gzu(170.85, WV0 - 0.3) - 0.25, zd_w - 0.03, CONC, "SEWT")
zd_e = gzu(EL_U1 + 0.8, 181.4) + 0.18
gbox(ent, EL_U1 + OFF, EL_U1 + 0.45, 180.80, 182.00, gzu(EL_U1 + 0.3, 181.4) - 0.25, zd_e - 0.03, CONC, "NSET")
print("PATIO STEPS wing top", round(zd_w - 0.03, 2), "ell top", round(zd_e - 0.03, 2))

# ================================================================== ROOFS
# chimney caps: a corbelled brick course and a concrete cap with flue tiles (Street View: plain corbel + cap)
for name, u0, u1, v0, v1, z1 in MS["STACKS"]:
    gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.38, z1 - 0.26, BRICK, "SNEWTD")
    # export pass (review defect 1): the cap sits 2 cm proud of the stack top so the two tops are not coplanar
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, z1 - 0.06, z1 + 0.02, CONC, "SNEWTD")
    nflue = 2 if u1 - u0 > 1.5 else 1
    for k in range(nflue):
        uc = u0 + (u1 - u0) * (k + 1) / (nflue + 1)
        vc = (v0 + v1) / 2
        gbox(rd, uc - 0.13, uc + 0.13, vc - 0.13, vc + 0.13, z1 + 0.02, z1 + 0.15, CONC, "SNEWT")   # top 21.35

# the front cornice sweeps up over the quoined centre bay (Street View head-on: an eyebrow arch from quoin to quoin,
# rise ~0.35 m): a white raised fascia over the massing fascia and a slate eyebrow back to the main W roof plane.
E0 = MS["MAIN_EAVE_U"][0]
z_fas = zW(E0)
ARC_V0, ARC_V1, ARC_R = V_C - 2.05, V_C + 2.05, 0.35
NB = 12
hw = (ARC_V1 - ARC_V0) / 2
Rb = (hw * hw + ARC_R * ARC_R) / (2 * ARC_R)
rise_at = lambda v: max(0.0, math.sqrt(max(0.0, Rb * Rb - (v - V_C) ** 2)) - (Rb - ARC_R))
uf = E0 - 0.02
pts = [(ARC_V0 + (ARC_V1 - ARC_V0) * k / NB) for k in range(NB + 1)]
front = [(uf, v, z_fas + rise_at(v)) for v in pts]
fxyz(rf, [(uf, ARC_V1, z_fas - FD)] + front[::-1] + [(uf, ARC_V0, z_fas - FD)], (-1, 0, 0), WHITE)
for k in range(NB):
    v0, v1 = pts[k], pts[k + 1]
    zt0, zt1 = z_fas + 2 * rise_at(v0), z_fas + 2 * rise_at(v1)
    ub0, ub1 = (zt0 - MAIN_PLANES[0][1]) / MAIN_PLANES[0][0], (zt1 - MAIN_PLANES[0][1]) / MAIN_PLANES[0][0]
    fxyz(rf, [(uf, v0, z_fas + rise_at(v0)), (uf, v1, z_fas + rise_at(v1)), (ub1, v1, zt1), (ub0, v0, zt0)],
         (-1, 0, 1.2), SLATE)
    za0, za1 = z_fas + rise_at(v0), z_fas + rise_at(v1)                                 # crown moulding on the arc
    fxyz(rd, [(uf - 0.04, v0, za0 - 0.06), (uf - 0.04, v1, za1 - 0.06), (uf - 0.04, v1, za1 + 0.02),
              (uf - 0.04, v0, za0 + 0.02)], (-1, 0, 0), WHITE)
    fxyz(rd, [(uf - 0.04, v0, za0 + 0.02), (uf - 0.04, v1, za1 + 0.02), (uf, v1, za1 + 0.02), (uf, v0, za0 + 0.02)],
         (0, 0, 1), WHITE)

# crown moulding along the main front and back eaves (each side of the eyebrow) and gutters on the rear eaves
for va, vb in ((MS["MAIN_END_V"][0], ARC_V0), (ARC_V1, MS["MAIN_END_V"][1])):
    gbox(rd, E0 - 0.06, E0, va, vb, z_fas - 0.08, z_fas + 0.02, WHITE, "SNWT")
E1 = MS["MAIN_EAVE_U"][1]
ze1 = zE(E1)
gbox(rd, E1, E1 + 0.13, MS["MAIN_END_V"][0], WV0 - 0.3, ze1 - 0.15, ze1 - 0.01, WHITE, "SNETD")
gbox(rd, E1, E1 + 0.13, WV1 + 0.3, MS["MAIN_END_V"][1], ze1 - 0.15, ze1 - 0.01, WHITE, "SNETD")
(wa0, wb0), (wa1, wb1) = WING_PLANES
wev0, wev1 = MS["WING_EAVE_V"]
gbox(rd, UE + 0.5, MS["WING_END_U"][1], wev0 - 0.13, wev0, wa0 * wev0 + wb0 - 0.15, wa0 * wev0 + wb0 - 0.01, WHITE)
gbox(rd, UE + 0.5, MS["WING_END_U"][1], wev1, wev1 + 0.13, wa1 * wev1 + wb1 - 0.15, wa1 * wev1 + wb1 - 0.01, WHITE)
eev0, eev1 = MS["ELL_EAVE_V"]
gbox(rd, MS["ELL_END_U"][0], MS["ELL_END_U"][1], eev0 - 0.13, eev0, zES(eev0) - 0.15, zES(eev0) - 0.01, WHITE)
gbox(rd, MS["ELL_END_U"][0], MS["ELL_END_U"][1], eev1, eev1 + 0.13, zEN(eev1) - 0.15, zEN(eev1) - 0.01, WHITE)


# dormer windows: glass, a 6-over-6 sash and a white arched (main block) or gabled (ell) trim on each massing face
def dormer_face(name, kind, cen, wid, face, zr):
    h = wid / 2
    if kind == "W":
        W = Wall(name, (face, cen + h), (face, cen - h))
        zroof = zW(face)
    elif kind == "E":
        W = Wall(name, (face, cen - h), (face, cen + h))
        zroof = zE(face)
    elif kind == "EN":
        W = Wall(name, (cen + h, face), (cen - h, face))
        zroof = zEN(face)
    else:
        W = Wall(name, (cen - h, face), (cen + h, face))
        zroof = zES(face)
    sc = W.L / 2
    if kind in ("W", "E"):
        ww, za, zh = 0.78, zroof + 0.20, zr - 0.52
    else:
        ww, za, zh = 0.66, zroof + 0.16, zr - h - 0.12
    a, b = sc - ww / 2, sc + ww / 2
    W.db.rect_w(a, b, za, zh, 0.01, 1, GLASS)
    # sash on the glass (detail frame of the same sash66 profile, shifted to the face)
    fw = 0.06
    for (x0, x1, z0, z1) in ((a, b, zh - fw, zh), (a, b, za, za + fw), (a, a + fw, za, zh), (b - fw, b, za, zh)):
        W.db.box(x0, x1, 0.01, 0.06, z0, z1, WHITE, "FTDLR")
    zm = (za + zh) / 2
    W.db.box(a + fw, b - fw, 0.01, 0.07, zm - 0.03, zm + 0.03, WHITE, "FTD")
    for k in (1, 2):
        x = a + fw + (b - a - 2 * fw) * k / 3
        W.db.box(x - 0.011, x + 0.011, 0.01, 0.035, za + fw, zh - fw, WHITE, "FLR")
    for z in ((za + zm) / 2, (zm + zh) / 2):
        W.db.box(a + fw, b - fw, 0.01, 0.035, z - 0.011, z + 0.011, WHITE, "FTD")
    # pilaster casing either side and the head trim
    for x0, x1 in ((a - 0.14, a), (b, b + 0.14)):
        W.db.box(x0, x1, 0.0, 0.05, za - 0.05, zh + 0.05, WHITE, "FTLR")
    W.db.box(a - 0.18, b + 0.18, 0.0, 0.07, za - 0.10, za - 0.03, WHITE, "FTDLR")
    if kind in ("W", "E"):                                   # arched head moulding following the roof arch
        rise = 0.30
        R = (h * h + rise * rise) / (2 * rise)
        zc = zr - R
        n = 8
        amax = math.asin(h / R)
        for k in range(n):
            t0, t1 = amax * (1 - 2 * k / n), amax * (1 - 2 * (k + 1) / n)
            q = []
            for rr, t in ((R + 0.01, t0), (R + 0.01, t1), (R - 0.13, t1), (R - 0.13, t0)):
                q.append((sc + rr * math.sin(t), 0.06, zc + rr * math.cos(t)))
            W.db.face(q, (0, 1, 0), WHITE)
        W.db.box(-0.04, W.L + 0.04, 0.0, 0.08, zr - rise - 0.16, zr - rise - 0.04, WHITE, "FTDLR")   # impost band
    else:
        W.db.box(-0.04, W.L + 0.04, 0.0, 0.06, zr - h - 0.08, zr - h, WHITE, "FTDLR")
    emit(W, "W" if kind == "W" else "E")


for d in MS["DORMERS"]:
    dormer_face(f"Dormer_{d[0][9:]}", d[1], d[2], d[3], d[4], d[5])

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roof_caps", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
    if mb.f:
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
print("Z wing soffit", round(Z_WSOF, 3), "ell soffit", round(Z_ESOF, 3), "ell ridge v", round(ELL_RIDGE_V, 2),
      "back door", round(Z_BACKDOOR, 2))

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
