# Greek Quad house, OSM way/27630031 (Delta Delta Delta + Alpha Chi Omega, 1069 / 1071 Morewood Ave): facades + roofs
# for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630031.blend \
#       --python blender/reference/greek_house_27630031/src/facades.py
# 1. re-execs massing.py (rebuilds GREEK_HOUSE_27630031_MASSING; no verify / save), 2. rebuilds every other child
# collection of GREEK_HOUSE_27630031 (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
# Every facade is a brick (or cream panel) skin OFF proud of its massing wall with recessed openings, so the massing stays
# the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2020, pano in the front lot (40.44490, -79.94194), heading 23: the whole S-SW front, nearly square on.
#     Scale from the coping (28.55) to the lot grade (17.9): ~31 px/m. Rows (sill-head): 3rd 26.36-27.32, 2nd 23.65-24.68,
#     1st 20.65-21.71, basement 18.07-18.94. Aluminium sliders (white frames, one centre mullion), ~1.45 x 1.0 m; window AC
#     units in several. Upper floors: per half 1 + pair + 1, the last window tight against the chimney; 1st floor 3 per
#     half + a narrow window by each end bay behind a round wall exhaust cap. End bays: one narrow stair window on two
#     half-landings (24.9-26.1, 22.1-23.4). Basement: small windows and dark louvres just over the lot. Dark thin coping.
#     Two electrical service masts on the wall with meter boxes at their feet. Chimney with a dark conduit on its E edge.
#   Street View Nov 2020, pano on Morewood Pl (40.44499, -79.94143), heading 280: the E end wall (blank brick, one small
#     window on the 2nd and 3rd floors in the S third, 24.05-25.1 / 26.75-27.7), the E lean-to with a timber gate on its
#     S face, the rear block's E side: the neck has cream panels from ~21.6 up with one window per floor (AC units) and a
#     dark-framed glazed storefront at grade; the wider N part (brick) has a full-height narrow stair glass strip at its
#     S end with the dark entrance canopy at its foot.
#   Google 3D, cameras N (heading 204) and NE (heading 225) of the house: the main bar's N face E of the rear block is
#     cream with two window columns; the W half is behind trees (modelled as the mirror image, the house is a duplex).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -24.3 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "greek_house_27630031", "GREEK_HOUSE_27630031"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, MAIN, REAR, REAR_N, CHIM, Z_ROOF = MS["G"], MS["MAIN"], MS["REAR"], MS["REAR_N"], MS["CHIM"], MS["Z_ROOF"]
SHED_W, SHED_E, DUCTS = MS["SHED_W"], MS["SHED_E"], MS["DUCTS"]

# ---- levels (Street View, front lot, Nov 2020; see header)
R3, R2, R1, RB = (26.36, 27.32), (23.65, 24.68), (20.65, 21.71), (18.07, 18.94)
RN3, RN2 = (26.10, 27.20), (23.20, 24.30)           # rear neck rows (Morewood Pl view: ~0.4 m lower than the front)
SU, SL = (24.90, 26.10), (22.10, 23.40)             # stair half-landing windows in the end bays
EW3, EW2 = (26.75, 27.70), (24.05, 25.10)           # small windows in the end walls
Z_CREAM = 21.60                                      # cream panels above this on the rear recess faces
Z_TOP = Z_ROOF - 0.11                                # skins stop under the coping
COP_Z0, COP_Z1, COP_IN = Z_ROOF - 0.12, 28.56, 0.30  # coping box: lidar coping 28.45-28.6
OFF, G_W = 0.12, 0.03                                # skin / glass plane (w, metres outward of the massing wall)
WW = 1.45                                            # standard slider width

BRICK, CREAM, GLASS = "MAT_BrickRed", "MAT_CastStone", "MAT_GlassDark"
WHITE, DARK, LIGHT, TIMBER = "MAT_WhiteMetal", "MAT_MetalDark", "MAT_MetalPanel", "MAT_RoofShingle"

# front window columns (grid u). Upper floors: per half 1 + pair + 1, the last one tight against the chimney.
U_UP = [272.95, 276.45, 278.45, 282.05, 285.75, 289.00, 291.00, 294.55]
U_1ST = [274.77, 278.43, 282.08, 285.80, 289.30, 292.90]
U_NARROW_1 = [272.35, 295.05]                         # narrow 1st-floor windows behind the round exhaust caps
U_STAIR = [269.75, 298.10]                            # end-bay stair windows (W bay, E bay)
# basement: (u, width, kind) kind 'w' window / 'l' louvre
BASEMENT = [(272.40, 0.80, "l"), (275.10, 0.90, "w"), (276.80, 0.80, "w"), (279.20, 1.15, "w"), (282.10, 1.20, "l"),
            (286.30, 1.10, "w"), (289.00, 0.60, "w"), (290.90, 1.10, "w"), (293.00, 0.90, "w")]
# window AC units seen on the front (u, row)
AC_FRONT = [(282.05, R3), (272.95, R2), (282.05, R2), (289.00, R3), (285.75, R2), (289.00, R2)]
V_END_WIN = 130.40                                    # end-wall small windows (S third)
U_N_E, U_N_W = [297.40, 294.30], [270.30, 273.40]     # main-bar N face windows in the recesses
V_NECK_WIN = 140.40
STORE = (139.10, 143.70)                              # storefront span on the neck faces (v)
STAIR_GLASS = (144.25, 145.35)                        # stair glass strip on the REAR_N E / W faces (v)
U_REAR_N = [279.50, 283.80, 288.10]                   # rear N face columns (assumed, behind trees)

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


mat(CREAM, (0.80, 0.77, 0.69), 0.85)                      # cream panels of the rear recesses (shared cast-stone tone)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared)
mat(WHITE, (0.88, 0.88, 0.86), 0.35, 0.2)                 # white aluminium slider frames, AC units, W lean-to door
assert all(n in bpy.data.materials for n in (BRICK, DARK, LIGHT, TIMBER))   # from massing.py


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

    def ground(s, u0=0.0, u1=None, w=1.0, fn=min):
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
    """Flat skin face at w_out with rectangular holes (a, b, za, zb); each hole gets reveals back to w_in. A hole clipped
    by this skin's band continues in the next band: no reveal at a clipped edge."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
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
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)


def spans_without(cuts, s0, s1):
    """[s0, s1] minus the (a, b) cuts"""
    out, u = [], s0
    for a, b in sorted(cuts):
        if a > u:
            out.append((u, a))
        u = max(u, b)
    if s1 > u:
        out.append((u, s1))
    return out


# ------------------------------------------------------------------ openings
def slider(W, sc, width, za, zh, ac=False):
    """punched aluminium slider: hole, dark glass, white frame with one centre mullion (Street View), brick rowlock sill;
    optionally a window AC unit sitting in the lower half"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    gw = G_W
    W.mb.rect_w(a, b, za, zh, gw, 1, GLASS)
    fw, d = 0.05, 0.04
    W.db.box(a, b, gw, gw + d, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, gw, gw + d, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, gw, gw + d, za, zh, WHITE, "FR")
    W.db.box(b - fw, b, gw, gw + d, za, zh, WHITE, "FL")
    if width > 0.9:
        W.db.box(sc - 0.03, sc + 0.03, gw, gw + d, za, zh, WHITE, "FLR")
    W.db.box(a - 0.04, b + 0.04, 0.0, OFF + 0.04, za - 0.10, za + 0.02, BRICK, "FTLR")       # rowlock sill
    if ac:
        x0 = a + 0.08
        W.db.box(x0, x0 + 0.60, gw - 0.05, OFF + 0.28, za + 0.01, za + 0.40, WHITE, "FTDLR")


def louvre(W, sc, width, za, zh):
    """dark basement louvre: hole with a dark back face and three slats"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, DARK)
    for k in range(3):
        z = za + (zh - za) * (k + 0.5) / 3
        W.db.box(a, b, G_W, G_W + 0.06, z - 0.03, z + 0.03, DARK, "FTD")


def entrance_stair(W, a, b, zs):
    """E entrance (review fix): a solid landing at the threshold and risers of ~0.17 m stepping down onto the plaza
    (outward, +w), from DEM - 0.2 up; two steel handrails (detail, no collision). Morewood Pl Street View: steps with
    steel handrails rise from the plaza to the entrance."""
    top = zs + 0.02
    a, b = a - 0.25, b + 0.25
    wl, tread = 1.00, 0.30
    zfoot = sum(W.g(a + (b - a) * k / 4, wl + 0.9) for k in range(5)) / 5
    nr = max(2, min(5, round((top - zfoot) / 0.17)))            # risers, the last one lands on the plaza
    h = (top - zfoot) / nr
    zbot = min(min(W.g(a + (b - a) * k / 4, ww) for k in range(5)) for ww in (0.3, wl, wl + tread * (nr - 1))) - 0.20
    steps = [(0.0, wl, top)] + [(wl + tread * (i - 1), wl + tread * i, top - h * i) for i in range(1, nr)]
    for i, (w0, w1, zt) in enumerate(steps):
        zn = steps[i + 1][2] if i + 1 < len(steps) else zbot
        W.mb.rect_z(a, b, w0, w1, zt, 1, CREAM)                    # tread
        W.mb.rect_w(a, b, zn, zt, w1, 1, CREAM)                    # riser (down to the next tread)
        W.mb.rect_s(a, w0, w1, zbot, zt, -1, CREAM)                # cheeks
        W.mb.rect_s(b, w0, w1, zbot, zt, 1, CREAM)
    w_end = steps[-1][1]
    for sr in (a + 0.06, b - 0.06):                                 # handrails: posts + sloped rail
        r = 0.02
        for wp, zp in ((0.25, top), (wl - 0.05, top), (w_end - 0.10, steps[-1][2])):
            W.db.box(sr - r, sr + r, wp - r, wp + r, zp, zp + 0.92, DARK, "FBTLR")
        pts = [(0.25, top + 0.92), (wl - 0.05, top + 0.92), (w_end - 0.10, steps[-1][2] + 0.92)]
        for (w0, z0), (w1, z1) in zip(pts, pts[1:]):
            for dw, dz, nn in ((0, r, (0, 0, 1)), (0, -r, (0, 0, -1))):
                W.db.face([(sr - r, w0, z0 + dz), (sr + r, w0, z0 + dz), (sr + r, w1, z1 + dz), (sr - r, w1, z1 + dz)],
                          (0, -(z1 - z0) * (1 if dz > 0 else -1), nn[2] * (w1 - w0)), DARK)
            for ds in (-r, r):
                W.db.face([(sr + ds, w0, z0 - r), (sr + ds, w1, z1 - r), (sr + ds, w1, z1 + r), (sr + ds, w0, z0 + r)],
                          (1 if ds > 0 else -1, 0, 0), DARK)
    return nr


def door(W, sc, width, zs, height=2.10, transom=0.0, double=True, step=True):
    """dark-framed glazed aluminium door(s), optional transom, a concrete step"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height + transom
    W.holes.append((a, b, zs, zt))
    gw = G_W
    W.mb.rect_w(a, b, zs, zt, gw, 1, GLASS)
    d = 0.06
    W.db.box(a, b, gw, gw + d, zt - 0.07, zt, DARK, "FD")
    W.db.box(a, a + 0.08, gw, gw + d, zs, zt, DARK, "FR")
    W.db.box(b - 0.08, b, gw, gw + d, zs, zt, DARK, "FL")
    W.db.box(a, b, gw, gw + d, zs, zs + 0.22, DARK, "FT")
    if transom:
        W.db.box(a, b, gw, gw + d, zs + height - 0.03, zs + height + 0.04, DARK, "FTD")
    if double:
        W.db.box(sc - 0.04, sc + 0.04, gw, gw + d, zs, zs + height, DARK, "FLR")
    if step:
        W.mb.box(a - 0.20, b + 0.20, 0.0, OFF + 0.40, zs - 0.30, zs + 0.02, CREAM, "FTLR")   # step


def storefront(W, s0, s1, zs, zt, bays):
    """ground-floor glazed storefront with dark frames: mullions per bay, a transom bar, kick rail"""
    W.holes.append((s0, s1, zs, zt))
    gw = G_W
    W.mb.rect_w(s0, s1, zs, zt, gw, 1, GLASS)
    d = 0.07
    W.db.box(s0, s1, gw, gw + d, zt - 0.08, zt, DARK, "FD")
    W.db.box(s0, s1, gw, gw + d, zs, zs + 0.25, DARK, "FT")
    zr = zt - 0.55
    W.db.box(s0, s1, gw, gw + d, zr - 0.04, zr + 0.04, DARK, "FTD")
    for k in range(bays + 1):
        x = s0 + (s1 - s0) * k / bays
        W.db.box(max(s0, x - 0.05), min(s1, x + 0.05), gw, gw + d, zs, zt, DARK, "FLR")


def stair_strip(W, s0, s1, za, zt, floors):
    """tall narrow stair glass strip, dark frame, a horizontal bar at each floor"""
    W.holes.append((s0, s1, za, zt))
    gw = G_W
    W.mb.rect_w(s0, s1, za, zt, gw, 1, GLASS)
    d = 0.06
    for z in [za, zt - 0.06] + floors:
        W.db.box(s0, s1, gw, gw + d, z, z + 0.06, DARK, "FTD")
    W.db.box(s0, s0 + 0.06, gw, gw + d, za, zt, DARK, "FR")
    W.db.box(s1 - 0.06, s1, gw, gw + d, za, zt, DARK, "FL")
    W.db.box(s0 - 0.04, s1 + 0.04, 0.0, OFF + 0.04, za - 0.10, za + 0.02, BRICK, "FTLR")


# ================================================================== the outline (CCW seen from above; outward = right)
P = [(268.30, 125.95), (271.95, 125.95), (271.95, MAIN["v0"]), (295.45, MAIN["v0"]), (295.45, 125.95),
     (MAIN["u1"], 125.95), (MAIN["u1"], MAIN["v1"]), (REAR["u1"], MAIN["v1"]), (REAR["u1"], REAR_N["v0"]),
     (REAR_N["u1"], REAR_N["v0"]), (REAR_N["u1"], REAR_N["v1"]), (REAR_N["u0"], REAR_N["v1"]),
     (REAR_N["u0"], REAR_N["v0"]), (REAR["u0"], REAR_N["v0"]), (REAR["u0"], MAIN["v1"]), (MAIN["u0"], MAIN["v1"])]
NP = len(P)


def convex(i):
    """vertex i: left turn (convex corner) for a CCW outline"""
    a, b, c = P[i - 1], P[i], P[(i + 1) % NP]
    return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0


# each edge: name, facade side
EDGES = ["BayW_S", "BayW_ret", "Front_S", "BayE_ret", "BayE_S", "End_E", "NorthE_N", "NeckE_E", "StepE_S", "RearE_E",
         "Rear_N", "RearW_W", "StepW_S", "NeckW_W", "NorthW_N", "End_W"]
SIDES = ["S", "S", "S", "S", "S", "E", "N", "E", "S", "E", "N", "W", "S", "W", "N", "W"]
CHIM_CUT = (CHIM["u0"], CHIM["u1"])


def features(k, w):
    """openings and wall-mounted detail of edge k; returns (cream_from_z or None, extra skin cuts)"""
    cuts = []
    cream = None
    if k in (0, 4):                                  # end-bay fronts: stair half-landing windows
        for u in U_STAIR:
            sc = w.s_of(u=u)
            if 0.3 < sc < w.L - 0.3:
                for row in (SU, SL):
                    slider(w, sc, 0.65, *row)
    elif k == 2:                                     # main front
        cuts.append(tuple(sorted((w.s_of(u=CHIM_CUT[0]), w.s_of(u=CHIM_CUT[1])))))
        ac = {(round(u, 2), r) for u, r in AC_FRONT}
        for u in U_UP:
            for row in (R3, R2):
                slider(w, w.s_of(u=u), WW, *row, ac=(round(u, 2), row) in ac)
        for u in U_1ST:
            slider(w, w.s_of(u=u), WW, *R1)
        for u in U_NARROW_1:
            slider(w, w.s_of(u=u), 0.55, *R1)
        for u, wd, kind in BASEMENT:
            sc = w.s_of(u=u)
            za = max(RB[0], w.g(sc, 0.8) + 0.08)
            if RB[1] - za < 0.35:
                continue
            if kind == "l":
                louvre(w, sc, wd, za, RB[1])
            else:
                slider(w, sc, wd, za, RB[1])
        # electrical service masts with meter boxes at their feet (Street View)
        for u, ztop in ((273.60, 25.80), (293.80, 25.60)):
            sc = w.s_of(u=u)
            zg = w.g(sc, 0.5)
            w.db.box(sc - 0.045, sc + 0.045, OFF, OFF + 0.09, zg + 1.10, ztop, LIGHT, "FTLR")
            w.db.box(sc - 0.30, sc + 0.30, OFF, OFF + 0.22, zg + 0.70, zg + 1.30, LIGHT, "FTDLR")
        # round wall exhaust caps over the narrow 1st-floor windows (Street View: white cylinder with a flared lip)
        for u in U_NARROW_1:
            sc = w.s_of(u=u)
            zc = 22.20
            n = 8
            for r, w0, w1 in ((0.34, OFF, OFF + 0.80), (0.44, OFF + 0.80, OFF + 0.95)):
                pts = [(sc + r * math.cos(2 * math.pi * j / n), zc + r * math.sin(2 * math.pi * j / n)) for j in range(n)]
                for j in range(n):
                    (s1_, z1_), (s2_, z2_) = pts[j], pts[(j + 1) % n]
                    w.db.face([(s1_, w0, z1_), (s2_, w0, z2_), (s2_, w1, z2_), (s1_, w1, z1_)],
                              ((s1_ + s2_) / 2 - sc, 0, (z1_ + z2_) / 2 - zc), LIGHT)
                w.db.face([(s_, w1, z_) for s_, z_ in pts], (0, 1, 0), DARK if r > 0.4 else LIGHT)
    elif k in (5, 15):                               # end walls: one small window on the 2nd and 3rd floors
        sc = w.s_of(v=V_END_WIN)
        for row in (EW3, EW2):
            slider(w, sc, 0.75, *row)
    elif k in (6, 14):                               # main-bar N face in the rear recesses: cream panels, two columns
        cream = Z_CREAM
        for u in (U_N_E if k == 6 else U_N_W):
            for row in (R3, R2, R1):
                slider(w, w.s_of(u=u), 1.20, *row, ac=row is R2)
    elif k in (7, 13):                               # rear neck faces: cream panels, one window per floor, storefront
        cream = Z_CREAM
        sc = w.s_of(v=V_NECK_WIN)
        for row in (RN3, RN2):
            slider(w, sc, 1.20, *row, ac=True)
        s0, s1 = sorted((w.s_of(v=STORE[0]), w.s_of(v=STORE[1])))
        zs = w.ground(s0, s1, 1.0, max) + 0.10
        storefront(w, s0, s1, zs, 21.35, 3)
    elif k in (9, 11):                               # REAR_N side faces: stair glass strip + entrance under it
        s0, s1 = sorted((w.s_of(v=STAIR_GLASS[0]), w.s_of(v=STAIR_GLASS[1])))
        stair_strip(w, s0, s1, 21.75, 27.90, [23.00, 25.90])
        if k == 9:                                   # E: glazed double door under the canopy (Street View)
            sc = w.s_of(v=145.25)
            zs = max(w.g(sc - 0.8, 1.0), w.g(sc + 0.8, 1.0)) + 0.15
            door(w, sc, 1.80, zs, height=2.10, transom=0.0, step=False)
            print("E_STAIR risers", entrance_stair(w, sc - 0.90, sc + 0.90, zs), "threshold", round(zs, 2))
        else:                                        # W: single door (assumed mirror; no canopy in the lidar)
            sc = w.s_of(v=144.80)
            zs = max(w.g(sc - 0.5, 1.0), w.g(sc + 0.5, 1.0)) + 0.15
            door(w, sc, 1.00, zs, height=2.10, double=False)
    elif k == 10:                                    # rear N face (quad): three columns (assumed, behind trees)
        for u in U_REAR_N:
            for row in (R3, R2, R1):
                slider(w, w.s_of(u=u), WW, *row)
    return cream, cuts


for k in range(NP):
    a, b = P[k], P[(k + 1) % NP]
    w = Wall(EDGES[k], a, b)
    c0, c1 = convex(k), convex((k + 1) % NP)
    s0 = -OFF if c0 else OFF
    s1 = w.L + (OFF if c1 else -OFF)
    cream, cuts = features(k, w)
    zg = w.ground(w=1.0) - 0.35
    for a_, b_ in spans_without(cuts, s0, s1):
        if cream is None:
            skin(w.mb, a_, b_, zg, Z_TOP, w.holes, BRICK, OFF, G_W)
        else:
            skin(w.mb, a_, b_, zg, cream, w.holes, BRICK, OFF, G_W)
            skin(w.mb, a_, b_, cream, Z_TOP, w.holes, CREAM, OFF, G_W)
    # coping (dark metal cap, Street View): convex end runs to the outer corner, convex start stops at the inner face of
    # the previous run; concave corners the other way round, so no two coping tops overlap
    e0 = -COP_IN if c0 else COP_IN
    e1 = (OFF + 0.04) if c1 else -(OFF + 0.04)
    for a_, b_ in spans_without(cuts, e0, w.L + e1):
        zc = COP_Z1 + (0.002 if k % 2 else 0.0)
        w.db.box(a_, b_, -COP_IN, OFF + 0.04, COP_Z0, zc, DARK, "FBTDLR")
    emit(w, SIDES[k])


# ================================================================== ROOFS + roof / free-standing detail (world builder)
rf = MB()


def fxyz(P_, N, m):
    rf.face_xyz([Vector(p) for p in P_], Vector(N), m)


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


# exhaust ducts: hood turning down over the front coping (lidar: duct tops 29.1-29.4 out to the coping)
for nm, u0, u1, v0, v1, zt in DUCTS:
    gbox(u0, u1, 125.95 - OFF - 0.25, v0 + 0.02, zt - 0.70, zt, LIGHT, "SEWTD")
# chimney: dark metal cap (top 29.88 lidar p50 29.80) and the dark conduit on its front E edge (Street View)
gbox(CHIM["u0"] - 0.04, CHIM["u1"] + 0.04, CHIM["v0"] - 0.04, CHIM["v1"] - 0.30, CHIM["z1"] - 0.08, CHIM["z1"] + 0.02,
     DARK)
zg_ch = gz(*G(284.6, 124.5))
gbox(284.55, 284.66, CHIM["v0"] - 0.10, CHIM["v0"], zg_ch + 0.4, CHIM["z1"] - 0.40, DARK, "SEWT")
# small roof vents near the rear block (lidar 28.9-29.0)
for u in (281.5, 285.0):
    gbox(u - 0.25, u + 0.25, 133.75, 134.25, Z_ROOF - 0.02, 28.95, LIGHT, "SNEWT")
# W lean-to: white door on its S face, at its E end against the W bay corner (Street View, front lot; review fix:
# was ~2 m too far W and floated 0.21 m at one corner)
zg_ = min(gz(*G(u, SHED_W["v0"] - dv)) for u in (267.0, 267.5, 268.0) for dv in (0.2, 0.6)) - 0.02
gbox(267.00, 268.00, SHED_W["v0"] - 0.04, SHED_W["v0"], zg_, zg_ + 2.05, WHITE, "SEWT")
# ground AC condensers against the basement wall on the front lot (review: Street View, front lot)
for u in (279.0, 289.4, 290.6):
    zg_ = min(gz(*G(u + du, 125.4)) for du in (-0.35, 0.35))
    gbox(u - 0.38, u + 0.38, 125.05, 125.80, zg_ - 0.05, zg_ + 0.85, LIGHT, "SNEWT")
# E lean-to: the vertical-board timber gate is on its E face (Morewood Pl), at the N end (review: Street View
# Morewood Pl, Nov 2020, heading 280), not on the S face
zg_ = gz(*G(SHED_E["u1"] + 0.5, 131.30))
gbox(SHED_E["u1"], SHED_E["u1"] + 0.04, 130.70, 131.90, zg_ - 0.05, min(zg_ + 1.95, SHED_E["z_out"] - 0.10), TIMBER,
     "SNET")

ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)
ob["cm_collide"] = 0

# free-standing brick screen wall N of the E lean-to, in line with its E face (same pano; ~1.9 m, under the lidar's
# 2.5 m structure mask). A real wall: collides.
rf = MB()
zg_ = min(gz(*G(301.80, v)) for v in (132.1, 132.9, 133.7))
gbox(301.70, 301.95, SHED_E["v1"], 133.70, zg_ - 0.30, zg_ + 1.90, BRICK, "SNEWT")
ob = bpy.data.objects.new("F_ShedE_screen", rf.mesh("F_ShedE_screen"))
coll("FACADE_E").objects.link(ob)
rf = None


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
