# 1020 Devonshire Road (private house, NOT CMU-owned; OSM way/544174662): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1020.blend \
#       --python blender/reference/devonshire_1020/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1020_MASSING; no verify / save) and swaps the closed porch box for the
#    open porch canopy (same lidar-fitted top, flat ceiling, so the front door is reachable), 2. rebuilds every other
#    child collection of DEVONSHIRE_1020 (FACADE_E / N / S / W, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs,
#    4. lidar check, save.
# Every wall gets a painted-brick skin OFF proud of its massing face, with the openings recessed back to the glass, so
# the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2023, pano fTR7OptvncF3b8640nxy4g (40.4465888,-79.9438131; world ~(142.9, 176.4)), heading 270:
#     the front head-on from the driveway mouth. Main block: rusticated quoin strips (stacked equal blocks, ~0.6 m wide)
#     up both front corners, two bays of 1/1 double-hung windows a floor with dark plum louvred shutters. Link: one
#     narrow 1/1 window upstairs; a second narrow window on the main block's S wall E of the link (seen obliquely).
#     Porch: a flared standing-seam canopy in light grey metal on two white scrolled-iron lattice posts, a white fascia
#     beam with the house number "1020" (legible), under it the dark green door behind a glass storm door, a lantern and
#     a small 4-light window S of the door. Wing: a white 4 x 8 raised-panel double garage door, a black lantern above
#     it, a gabled dormer with a pair of 1/1 windows and siding cheeks. E hip dormer: a small 4-light window.
#     Ridge chimney: white, corbelled, dark cap, TV antenna (not modelled).
#   Street View Sep 2023, pano BFR7Jaqn-nftC1xxLv6EtQ (40.4466785,-79.9438183; world ~(141.4, 188.3)), heading 278:
#     the NE oblique of the main block: window bay positions (v 181.45 / 184.65), heights (ground 9.80-11.25, upper
#     12.75-14.15, heads just under the soffit), shutter width (~0.45 m), the NE quoins.
#   Google Maps 3D (massing pass): N wall three windows up and two down without shutters, N shed dormer with a band of
#     windows, W addition glazed on its W face, W chimney stack from grade. Not seen (ASSUMED, marked below): the S
#     gable windows, the W windows of the main block and link, the W dormer windows, the W addition's openings.
# Frames: G = building grid (massing.py): u east (toward the street), v north, TH = +0.9 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1020", "DEVONSHIRE_1020"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MBR, MBW, LK, WG, WGW = MS["MB"], MS["MBW"], MS["LK"], MS["WG"], MS["WGW"]
PO, WA, CW, CR = MS["PO"], MS["WA"], MS["CW"], MS["CR"]
ND, HD, ED, WD, LD = MS["ND"], MS["HD"], MS["ED"], MS["WD"], MS["LD"]
FASCIA = MS["FASCIA"]
Z_BASE = MS["z_base"]
DEM = MS["dem"]

UW, UE, VS, VN = MBW["u0"], MBW["u1"], MBW["v0"], MBW["v1"]      # main block walls 120.10 / 131.30 / 179.15 / 186.77
KU0, KU1 = WGW["u0"], WGW["u1"]                                   # link + wing walls 121.45 / 128.45
KV0 = LK["v0"] + 0.25                                             # link S wall 176.50 (inside the wing roof)
WV0 = WGW["v0"]                                                   # wing S wall 170.20
N_SOF = MBR["ze"] - FASCIA                                        # 14.57 main / link soffit
W_SOF = WG["ze"] - FASCIA                                         # 12.32 wing soffit

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
GR = (9.80, 11.25)              # ground-floor sashes (NE oblique: sill / head)
UP = (12.75, 14.15)             # 2nd-floor sashes (heads just under the soffit, gutter right above)
WIN_W = 1.00                    # front 1/1 double-hung (NE oblique: 57 px of 57 px/m)
SIDE_W = 0.86                   # side / back windows (Google 3D; ASSUMED width)
SHUT = 0.45                     # dark plum louvred shutters
ZF = 9.20                       # front-door sill (one riser up from the porch grade ~8.98)
Z_GAR = 11.25                   # garage door head (head-on: 2.2 m door)

BRICK, SHINGLE, METAL, MEMB = "MAT_PaintedMasonry", "MAT_RoofShingleBrown", "MAT_MetalRoof", "MAT_RoofMembraneDark"
WHITE, GLASS, CONC, PLUM = "MAT_TrimWhite", "MAT_Glass", "MAT_Concrete", "MAT_ShutterPlum"
DARK = MEMB                     # black lanterns, the dark door leaf: share the near-black membrane (8-material budget)


def dem_at(x, y):
    nx, ny, x0, y0, c, z = DEM["nx"], DEM["ny"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
    fx, fy = (x - x0) / c, (y - y0) / c
    i, j = max(0, min(nx - 2, int(fx))), max(0, min(ny - 2, int(fy)))
    tx, ty = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    a, b = z[j * nx + i], z[j * nx + i + 1]
    cc, d = z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty


def gz(u, v):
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


# ------------------------------------------------------------------ materials (8 in all with massing.py's five)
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


mat(WHITE, (0.86, 0.86, 0.83), 0.7)                       # sashes, garage door, fascias, downspouts (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # porch slab, chimney caps (shared)
mat(PLUM, (0.22, 0.12, 0.14), 0.7)                        # dark plum / aubergine louvred shutters (Street View)
mat(METAL, (0.60, 0.60, 0.58), 0.45, 0.4)                 # porch canopy: light grey standing seam (Street View)
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, MEMB))     # massing.py

# ------------------------------------------------------------------ porch: open canopy instead of the closed box
# Review (Street View head-on): a steep concave curved hood that meets the link wall just under the upstairs sill,
# above the wing eave. Profile through the raw returns (129.0, 12.36) and (130.5, 11.95), the E edge (130.95, 11.90)
# and the wall (128.45, 12.75, 0.10 m under the link sill): z = 11.90 + 0.85 (1 - t)^2.4, t = (u - 128.45) / 2.5,
# in 8 segments. Flat white ceiling at 11.62, a 0.28 m white fascia beam (frieze) on the E edge with a dark plum cornice
# strip on top (facade detail below). Stays in the MASSING collection (shadow caster, lidar-verified volume).
_old = bpy.data.objects.get("M_Porch")
if _old is not None:
    _me = _old.data
    bpy.data.objects.remove(_old, do_unlink=True)
    if _me.users == 0:
        bpy.data.meshes.remove(_me)
P_CEIL = 11.62


P_WALL, P_EXP = 12.75, 2.4      # canopy top at the wall; concavity exponent
NSEG = 8


def porch_z(u):
    t = min(1.0, max(0.0, (u - PO["u0"]) / (PO["u1"] - PO["u0"])))
    return PO["z_out"] + (P_WALL - PO["z_out"]) * (1 - t) ** P_EXP


_curve = [PO["u0"] + (PO["u1"] - PO["u0"]) * k / NSEG for k in range(NSEG + 1)]
_curve = [(u, porch_z(u)) for u in _curve]
_poly = [(PO["u0"], P_CEIL), (PO["u1"], P_CEIL)] + _curve[::-1]
MS["add_extrude"]("M_Porch_Roof", _poly, PO["v0"], PO["v1"], "v", [WHITE, METAL], cap_mat=0,
                  side_mats=[0, 0] + [1] * NSEG + [0])


# ------------------------------------------------------------------ mesh builder (wall-local coords; shared with the devonshire_1016 kit)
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
        Q = []
        for p in P:
            p = Vector(p)
            if not Q or (p - Q[-1]).length > 1e-5:
                Q.append(p)
        if len(Q) > 2 and (Q[0] - Q[-1]).length < 1e-5:
            Q.pop()
        if len(Q) < 3:
            return
        c = Vector((0, 0, 0))
        for i in range(1, len(Q) - 1):
            c += (Q[i] - Q[0]).cross(Q[i + 1] - Q[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            Q = Q[::-1]
        i = len(s.v)
        s.v += Q
        s.f.append(tuple(range(i, i + len(Q))))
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
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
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
        a, b = s.a, s.b
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        tu, tv = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        return a[0] + tu * sc + tv * w, a[1] + tv * sc - tu * w

    def ground(s, sc, w=0.8):
        return gz(*s.uv(sc, w))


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
def skin(W, s0, s1, z0, z1, m, w_out=OFF, w_in=GW):
    """Flat skin face at w_out over s0..s1, z0..z1, with the wall's rectangular holes (a, b, za, zb[, "stepped"])
    cut out and revealed back to w_in. A "stepped" hole (a door) gets no bottom reveal."""
    H = []
    for h in W.holes:
        a, b, za, zb = h[:4]
        if b <= s0 + 1e-4 or a >= s1 - 1e-4 or zb <= z0 + 1e-4 or za >= z1 - 1e-4:
            continue
        H.append((max(a, s0), min(b, s1), max(za, z0), min(zb, z1),
                  [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or (len(h) > 4 and h[4] == "stepped"),
                   zb > z1 + 1e-6]))
    xs = sorted({s0, s1} | {h[0] for h in H} | {h[1] for h in H})
    mb = W.mb
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in H if h[0] <= sm <= h[1])
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                mb.rect_w(sa, sb, z, za, w_out, 1, m)
            z = max(z, zb)
        if z1 - z > 1e-4:
            mb.rect_w(sa, sb, z, z1, w_out, 1, m)
    for (a, b, za, zb, clip) in H:
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)




# ------------------------------------------------------------------ openings
def sash(W, a, b, za, zh, d0=GW, lites=(1, 1), double=True, casement=False):
    """white sash window: frame, meeting rail (double-hung) and muntins; lites = (columns, rows per sash).
    casement: a pair of casements, central vertical mullion and no meeting rail (review: the front windows)."""
    d1 = d0 + 0.05
    fw = 0.06
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    zm = (za + zh) / 2
    if double:
        W.db.box(a + fw, b - fw, d0, d1 + 0.01, zm - 0.03, zm + 0.03, WHITE, "FTD")
        bands = ((za + fw, zm - 0.03), (zm + 0.03, zh - fw))
    else:
        bands = ((za + fw, zh - fw),)
    if casement:
        xm = (a + b) / 2
        W.db.box(xm - 0.035, xm + 0.035, d0, d1 + 0.01, za + fw, zh - fw, WHITE, "FLR")
    nx, ny = lites
    mw = 0.016
    for k in range(1, nx):
        x = a + fw + (b - a - 2 * fw) * k / nx
        W.db.box(x - mw, x + mw, d0, d0 + 0.03, za + fw, zh - fw, WHITE, "FLR")
    for (z0, z1) in bands:
        for k in range(1, ny):
            z = z0 + (z1 - z0) * k / ny
            W.db.box(a + fw, b - fw, d0, d0 + 0.03, z - mw, z + mw, WHITE, "FTD")


def shutters(W, a, b, za, zh, sw=SHUT):
    """dark plum louvred shutters either side (Street View: full sash height, iron shutter dogs at the sill)"""
    for x0, x1 in ((a - 0.05 - sw, a - 0.05), (b + 0.05, b + 0.05 + sw)):
        W.db.box(x0, x1, OFF, OFF + 0.03, za - 0.04, zh + 0.04, PLUM, "FTDLR")
        zz = (za + zh) / 2
        W.db.box(x0 + 0.05, x1 - 0.05, OFF + 0.03, OFF + 0.045, zz - 0.04, zz + 0.04, PLUM, "FTD")
        for xs in (x0, x1 - 0.05):
            W.db.box(xs, xs + 0.05, OFF + 0.03, OFF + 0.045, za - 0.04, zh + 0.04, PLUM, "FLR")
        for k in range(1, 9):                                     # louvre shadow lines
            z = za + (zh - za) * k / 9
            if abs(z - zz) > 0.06:
                W.db.box(x0 + 0.05, x1 - 0.05, OFF + 0.03, OFF + 0.04, z - 0.012, z + 0.012, PLUM, "FTD")
        xd = x0 + 0.06 if x0 < a else x1 - 0.10                    # shutter dog
        W.db.box(xd, xd + 0.04, OFF + 0.03, OFF + 0.06, za - 0.16, za - 0.10, DARK, "FTDLR")


def window(W, sc, width, za, zh, shut=False, lites=(1, 1), kind="cas"):
    """kind: "cas" casement pair (Street View: the front windows; used on the assumed sides too), "single" one tall
    casement (the narrow link / S-wall windows), "dh" 1/1 double-hung"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash(W, a, b, za, zh, lites=lites, double=(kind == "dh"), casement=(kind == "cas"))
    W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.06, za - 0.09, za, BRICK, "FTDLR")             # painted rowlock sill
    if shut:
        shutters(W, a, b, za, zh)


def door(W, a, b, zs, zt, leaf=DARK, storm=True):
    """door leaf in a recess; `storm`: a white-framed full-glass storm door in front (Street View, front door)"""
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, leaf)
    if storm:
        d = GW + 0.04
        W.db.box(a, b, GW + 0.03, d, zt - 0.08, zt, leaf, "FD")
        W.db.box(a, b, GW + 0.03, d, zs, zs + 0.20, leaf, "FT")
        W.db.box(a, a + 0.07, GW + 0.03, d, zs + 0.20, zt - 0.08, leaf, "FR")
        W.db.box(b - 0.07, b, GW + 0.03, d, zs + 0.20, zt - 0.08, leaf, "FL")
        W.db.box(a + 0.07, b - 0.07, GW + 0.03, GW + 0.035, zs + 0.20, zt - 0.08, GLASS, "F")
        W.db.box(b - 0.15, b - 0.10, d, d + 0.06, zs + 0.95, zs + 1.05, WHITE, "FTDLR")     # handle
    W.mb.box(a, b, 0.0, OFF + 0.04, zs - 0.04, zs + 0.01, CONC, "FTLR")                    # threshold


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, OFF + 0.02, OFF + 0.10, z0, z1, m, "FTLR")


def lantern(W, sc, zc):
    """black coach lantern on a wall plate (Street View: over the garage door and beside the front door)"""
    W.db.box(sc - 0.08, sc + 0.08, OFF + 0.08, OFF + 0.24, zc - 0.17, zc + 0.17, GLASS, "FTDLR")
    W.db.box(sc - 0.10, sc + 0.10, OFF + 0.06, OFF + 0.26, zc + 0.17, zc + 0.25, DARK, "FTDLR")
    W.db.box(sc - 0.10, sc + 0.10, OFF + 0.06, OFF + 0.26, zc - 0.24, zc - 0.17, DARK, "FTDLR")
    W.db.box(sc - 0.03, sc + 0.03, OFF, OFF + 0.08, zc - 0.05, zc + 0.05, DARK, "FTDLR")


def quoins(W, s_corner, sgn, z0, z1, ln=0.60):
    """rusticated quoin strip (Street View: equal stacked blocks ~0.6 m wide, sunk joints every ~0.30 m, painted
    with the wall). s_corner = corner position on this wall, sgn = +1 if the strip runs from it toward +s."""
    z = z0
    a, b = sorted((s_corner, s_corner + sgn * ln))
    while z + 0.20 < z1:
        W.db.box(a, b, OFF, OFF + 0.05, z, min(z + 0.26, z1), BRICK, "FTDLR")
        z += 0.30


def dormer_window(W, sc, width, za, zh, w0=0.0, lites=(1, 1), double=True):
    """window on a dormer face (massing face, no hole): glass + sash proud of the face, white casing and sill"""
    a, b = sc - width / 2, sc + width / 2
    W.db.box(a, b, w0, w0 + 0.02, za, zh, GLASS, "F")
    sash(W, a, b, za, zh, d0=w0 + 0.02, lites=lites, double=double)
    W.db.box(a - 0.07, a, w0, w0 + 0.05, za - 0.04, zh + 0.07, WHITE, "FLR")
    W.db.box(b, b + 0.07, w0, w0 + 0.05, za - 0.04, zh + 0.07, WHITE, "FLR")
    W.db.box(a - 0.07, b + 0.07, w0, w0 + 0.05, zh, zh + 0.07, WHITE, "FTD")
    W.db.box(a - 0.10, b + 0.10, w0, w0 + 0.07, za - 0.07, za, WHITE, "FTDLR")


def garage_door(W, a, b, z0, z1, depth=0.06):
    """white raised-panel double sectional garage door (review, Street View zoom: 4 sections x 4 long panels)"""
    W.holes.append((a, b, z0, z1, "stepped"))
    W.mb.rect_w(a, b, z0, z1, OFF - depth, 1, WHITE)
    nr, nc = 4, 4
    ph, pw = (z1 - z0) / nr, (b - a) / nc
    for r in range(nr):
        for c in range(nc):
            W.db.box(a + c * pw + 0.07, a + (c + 1) * pw - 0.07, OFF - depth, OFF - depth + 0.025,
                     z0 + r * ph + 0.08, z0 + (r + 1) * ph - 0.08, WHITE, "FTDLR")
    for r in range(1, nr):                  # section joints
        W.db.box(a, b, OFF - depth, OFF - depth + 0.006, z0 + r * ph - 0.008, z0 + r * ph + 0.008, SHINGLE, "F")
    W.db.box(a - 0.10, b + 0.10, OFF, OFF + 0.03, z1, z1 + 0.10, WHITE, "FTDLR")             # head casing
    for x0, x1 in ((a - 0.10, a), (b, b + 0.10)):
        W.db.box(x0, x1, OFF, OFF + 0.03, z0, z1, WHITE, "FLR")


# ================================================================== main block E front (Devonshire Rd, outward +u)
V_FW = (181.45, 184.65)          # the two bays (NE oblique: 2.42 / 5.53 m from the SE corner)


def facade_e():
    w = Wall("E", (UE, VS), (UE, VN))                          # s = v - VS
    S = lambda v: v - VS
    for v in V_FW:
        window(w, S(v), WIN_W, *GR, shut=True)
        window(w, S(v), WIN_W, *UP, shut=True)
    s0, s1 = -OFF, w.L + OFF
    skin(w, s0, s1, Z_BASE, N_SOF, BRICK)
    zq = min(w.ground(0.3), w.ground(w.L - 0.3)) - 0.10
    quoins(w, s0, 1, zq, N_SOF - 0.04)                         # SE corner
    quoins(w, s1, -1, zq, N_SOF - 0.04)                        # NE corner
    print("E grade S/N", round(w.ground(0.3), 2), round(w.ground(w.L - 0.3), 2))
    emit(w, "E")


# ================================================================== main block N wall (toward 1016, outward +v)
def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))                          # s = UE - u
    S = lambda u: UE - u
    for u in (129.10, 125.60, 122.20):                         # Google 3D from N: three windows up (+-0.5 m)
        window(w, S(u), SIDE_W, *UP)
    for u in (129.10, 122.20):                                 # ... and two down
        window(w, S(u), SIDE_W, *GR)
    s0, s1 = -OFF, w.L + OFF
    skin(w, s0, s1, Z_BASE, N_SOF, BRICK)
    zq = min(w.ground(0.3), w.ground(w.L - 0.3)) - 0.10
    quoins(w, s0, 1, zq, N_SOF - 0.04, ln=0.45)                # NE corner return
    downspout(w, w.L - 0.15, w.ground(w.L - 0.15) - 0.05, N_SOF)   # ASSUMED (NW corner)
    downspout(w, 0.60, w.ground(0.6) - 0.05, N_SOF)                 # ASSUMED (NE corner, inside the quoin)
    emit(w, "N")


# ================================================================== main block S wall E of the link (into the porch, outward -v)
def facade_s_main():
    w = Wall("S_Main", (KU1, VS), (UE, VS))                    # s = u - KU1
    S = lambda u: u - KU1
    window(w, S(129.75), 0.62, 12.85, UP[1], kind="single")    # head-on: narrow casement seen obliquely over the porch
    skin(w, OFF, w.L + OFF, Z_BASE, N_SOF, BRICK)
    quoins(w, w.L + OFF, -1, w.ground(w.L - 0.3) - 0.10, N_SOF - 0.04, ln=0.45)   # SE corner return
    downspout(w, S(131.10), w.ground(w.L - 0.2) - 0.05, N_SOF)                    # head-on: white, down the corner
    emit(w, "S")


# ================================================================== main block S wall W of the link (above the W addition)
def facade_s_main_w():
    w = Wall("S_MainW", (UW, VS), (KU0, VS))                   # s = u - UW
    skin(w, -OFF, w.L - OFF, 11.80, N_SOF, BRICK)
    emit(w, "S")


# ================================================================== main block W wall (back, outward -u)
def facade_w_main():
    w = Wall("W_Main", (UW, VN), (UW, VS))                     # s = VN - v
    S = lambda v: VN - v
    for v in (185.20, 180.70):                                 # ASSUMED one window a floor either side of the stack
        window(w, S(v), SIDE_W, *UP)
        window(w, S(v), SIDE_W, *GR)
    sc0, sc1 = S(CW["v1"]), S(CW["v0"])
    skin(w, -OFF, sc0, Z_BASE, N_SOF, BRICK)
    skin(w, sc1, w.L + OFF, Z_BASE, N_SOF, BRICK)
    emit(w, "W")


# ================================================================== link + wing E face (porch, front door, garage; outward +u)
V_DOOR = 177.45                  # head-on: door between the posts (NOTES +-0.4)
DOOR_W = 0.92
GAR = (170.60, 175.40)           # head-on: the door fills nearly the whole wing face


def facade_front():
    w = Wall("Front", (KU1, WV0), (KU1, VS))                   # s = v - WV0
    S = lambda v: v - WV0
    gg = gz(129.0, 173.0)
    garage_door(w, S(GAR[0]), S(GAR[1]), gg - 0.03, Z_GAR)
    lantern(w, S(173.05), 11.80)                               # head-on: black lantern over the door's middle
    a, b = S(V_DOOR) - DOOR_W / 2, S(V_DOOR) + DOOR_W / 2
    zt = ZF + 2.05
    door(w, a, b, ZF, zt)
    w.db.box(a - 0.12, b + 0.12, OFF, OFF + 0.03, zt, zt + 0.12, PLUM, "FTDLR")             # plum casing (review)
    for x0, x1 in ((a - 0.12, a), (b, b + 0.12)):
        w.db.box(x0, x1, OFF, OFF + 0.03, ZF, zt, PLUM, "FLR")
    window(w, S(176.05), 0.45, 10.15, 11.05, kind="dh")        # narrow 2-light window S of the door (review)
    lantern(w, S(176.48), 10.95)                               # lantern between the window and the door
    window(w, S(177.80), 0.62, 12.85, UP[1], kind="single")    # link: narrow casement over the porch canopy
    skin(w, -OFF, S(KV0), Z_BASE, W_SOF, BRICK)                # wing (one storey)
    skin(w, S(KV0), w.L - OFF, Z_BASE, N_SOF, BRICK)           # link (two storeys)
    downspout(w, 0.12, w.ground(0.12) - 0.05, W_SOF)                          # ASSUMED wing SE corner
    downspout(w, w.L - OFF - 0.08, porch_z(KU1) - 0.02, N_SOF)                # head-on: link eave to the canopy
    sd = S(PO["v0"]) - 0.10                                                   # review: wing gutter to grade at the
    w.db.box(sd - 0.04, sd + 0.04, OFF + 0.17, OFF + 0.25, w.ground(sd) - 0.05, W_SOF + 0.02, WHITE, "FTLR")  # porch S edge
    print("garage grade", round(gg, 2), "door sill", ZF, "porch grade", round(gz(129.7, 177.4), 2))
    emit(w, "E")


# ================================================================== wing S gable (toward 1026, outward -v)
def facade_wing_s():
    w = Wall("Wing_S", (KU0, WV0), (KU1, WV0))                 # s = u - KU0
    S = lambda u: u - KU0
    window(w, S(124.95), SIDE_W, *GR)                          # ASSUMED (trees hide the S face)
    skin(w, -OFF, w.L + OFF, Z_BASE, W_SOF, BRICK)
    downspout(w, 0.12, w.ground(0.12) - 0.05, W_SOF)           # ASSUMED SW corner
    emit(w, "S")
    # gable window on the roof's painted end cap (v 169.95, the rake plane): ASSUMED small 1/1
    g = Wall("Wing_Gable", (KU0, WG["v0"]), (KU1, WG["v0"]))
    dormer_window(g, S(124.95), 0.70, 13.35, 14.45)
    emit(g, "S")


# ================================================================== wing W face S of the W addition (outward -u)
def facade_wing_w():
    w = Wall("Wing_W", (KU0, WA["v0"]), (KU0, WV0))            # s = WA.v0 - v
    skin(w, OFF, w.L + OFF, Z_BASE, W_SOF, BRICK)
    emit(w, "W")


# ================================================================== link W wall above the W addition (outward -u)
def facade_link_w():
    w = Wall("Link_W", (KU0, VS), (KU0, KV0))                  # s = VS - v
    S = lambda v: VS - v
    window(w, S(178.55), 0.75, 12.75, 14.05)                   # ASSUMED (trees on the W)
    skin(w, OFF, w.L, 12.05, N_SOF, BRICK)
    emit(w, "W")


# ================================================================== W addition (sunroom, near-flat roof falling W)
def wa_z(u):                     # roof top at u (12.12 at the wing, 11.62 at the W face)
    return WA["z_out"] + (u - WA["u0"]) * (WA["z_in"] - WA["z_out"]) / (WA["u1"] - WA["u0"])


WA_TOP = WA["z_out"] - 0.24      # skins stop under the white fascia band


def facade_wa():
    w = Wall("WA_W", (WA["u0"], WA["v1"]), (WA["u0"], WA["v0"]))   # s = v1 - v
    S = lambda v: WA["v1"] - v
    for v in (178.40, 177.05, 173.65, 172.75):                  # Google 3D from W / NW: a row of windows (ASSUMED count)
        window(w, S(v), 0.80, 9.85, 11.10, lites=(1, 1))
    da, db_ = S(175.95), S(174.75)                              # ASSUMED French doors to the garden terrace
    zs = max(ZF, w.ground(S(175.35), 1.0) + 0.17)
    w.holes.append((da, db_, zs, 11.10, "stepped"))
    w.mb.rect_w(da, db_, zs, 11.10, GW, 1, GLASS)
    sash(w, da, (da + db_) / 2, zs, 11.10, lites=(1, 3), double=False)
    sash(w, (da + db_) / 2, db_, zs, 11.10, lites=(1, 3), double=False)
    w.mb.box(da, db_, 0.0, OFF + 0.04, zs - 0.04, zs + 0.01, CONC, "FTLR")
    skin(w, -OFF, w.L + OFF, Z_BASE, WA_TOP, BRICK)
    emit(w, "W")
    w = Wall("WA_N", (UW, WA["v1"]), (WA["u0"], WA["v1"]))     # s = UW - u (into the terrace; ASSUMED glazed)
    window(w, UW - 119.20, 0.80, 9.85, 11.10)
    skin(w, OFF, w.L + OFF, Z_BASE, WA_TOP, BRICK)
    emit(w, "N")
    w = Wall("WA_S", (WA["u0"], WA["v0"]), (KU0, WA["v0"]))    # s = u - u0 (ASSUMED one window)
    window(w, 119.85 - WA["u0"], 0.80, 9.85, 11.10)
    skin(w, -OFF, w.L, Z_BASE, WA_TOP, BRICK)
    emit(w, "S")
    return zs


facade_e()
facade_n()
facade_s_main()
facade_s_main_w()
facade_w_main()
facade_front()
facade_wing_s()
facade_wing_w()
facade_link_w()
Z_WA_DOOR = facade_wa()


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


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roofs (collide), roof detail

# ================================================================== ENTRY: porch slab, lattice posts, house number, WA step
G_PORCH = min(gz(129.7, 177.4), gz(130.9, 177.4))
# concrete porch floor under the canopy, one 0.2 m riser up from the walk (head-on: low stoop with pots)
gbox(ent, KU1 + OFF, PO["u1"] + 0.10, PO["v0"], VS - OFF, G_PORCH - 0.30, ZF - 0.03, CONC, "SNEWT")
# white scrolled-iron lattice posts at the canopy's E corners (head-on: flat ~0.3 m panels facing E)
U_POST = PO["u1"] - 0.15
for vc in (PO["v0"] + 0.18, PO["v1"] - 0.20):
    z0, z1 = ZF - 0.03, P_CEIL
    for dv in (-0.14, 0.12):                                                         # stiles
        gbox(ent_d, U_POST - 0.02, U_POST + 0.02, vc + dv, vc + dv + 0.02, z0, z1, WHITE)
    for zz in (z0, z1 - 0.04, z0 + 0.25):                                            # rails
        gbox(ent_d, U_POST - 0.015, U_POST + 0.015, vc - 0.14, vc + 0.14, zz, zz + 0.03, WHITE, "SNEWTD")
    n = 9                                                                            # diamond lattice
    zs_ = [z0 + 0.28 + (z1 - 0.04 - z0 - 0.28) * k / n for k in range(n + 1)]
    for k in range(n):
        za, zb = zs_[k], zs_[k + 1]
        for (va, vb) in ((vc - 0.12, vc + 0.12), (vc + 0.12, vc - 0.12)):
            for uu, sg in ((U_POST + 0.012, 1), (U_POST - 0.012, -1)):
                dz = 0.018
                fxyz(ent_d, [(uu, va, za - dz), (uu, vb, zb - dz), (uu, vb, zb + dz), (uu, va, za + dz)], (sg, 0, 0),
                     WHITE)
# house number on the canopy's fascia beam (head-on: "1020" in dark numerals, centred over the door)
sg = MB()
gbox(sg, PO["u1"], PO["u1"] + 0.015, V_DOOR - 0.22, V_DOOR + 0.22, P_CEIL + 0.07, P_CEIL + 0.21, WHITE, "SNETD")
ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
coll("SIGN_DETAIL").objects.link(ob)
ob["text"] = "1020"
ob["cm_collide"] = 0
# canopy cornice (review: a dark plum cornice over the white frieze): 0.08 m strip on top of the E fascia beam, and
# along the S end following the hood's curve (the N end is against the main block)
ZC0 = PO["z_out"] - 0.06
gbox(rd, PO["u1"], PO["u1"] + 0.03, PO["v0"] - 0.03, PO["v1"], ZC0, PO["z_out"] + 0.02, PLUM, "SNETD")
for (ua, za), (ub, zb) in zip(_curve, _curve[1:]):
    fxyz(rd, [(ua, PO["v0"] - 0.03, za - 0.06), (ub, PO["v0"] - 0.03, zb - 0.06), (ub, PO["v0"] - 0.03, zb + 0.02),
              (ua, PO["v0"] - 0.03, za + 0.02)], (0, -1, 0), PLUM)
    fxyz(rd, [(ua, PO["v0"] - 0.03, za + 0.02), (ub, PO["v0"] - 0.03, zb + 0.02), (ub, PO["v0"], zb + 0.02),
              (ua, PO["v0"], za + 0.02)], (0, 0, 1), PLUM)
# canopy: standing seams on the metal sheet (detail) following the flare
for k in range(1, 12):
    v = PO["v0"] + (PO["v1"] - PO["v0"]) * k / 12
    pts = _curve
    for (ua, za), (ub, zb) in zip(pts, pts[1:]):
        fxyz(rd, [(ua, v - 0.012, za), (ub, v - 0.012, zb), (ub, v - 0.012, zb + 0.025), (ua, v - 0.012, za + 0.025)],
             (0, -1, 0), METAL)
        fxyz(rd, [(ua, v + 0.012, za), (ub, v + 0.012, zb), (ub, v + 0.012, zb + 0.025), (ua, v + 0.012, za + 0.025)],
             (0, 1, 0), METAL)
        fxyz(rd, [(ua, v - 0.012, za + 0.025), (ub, v - 0.012, zb + 0.025), (ub, v + 0.012, zb + 0.025),
                  (ua, v + 0.012, za + 0.025)], (0, 0, 1), METAL)
# step at the W addition's French doors (ASSUMED; the terrace itself is landscape)
gbox(ent, WA["u0"] - 0.60, WA["u0"] - OFF, 174.65, 176.05, gz(117.8, 175.35) - 0.25, Z_WA_DOOR - 0.03, CONC, "SNWT")
print("porch grade", round(G_PORCH, 2), "WA door", round(Z_WA_DOOR, 2))

# ================================================================== ROOFS
# chimney tops: corbelled course + concrete cap (head-on: the ridge stack is white with a corbel and a dark cap);
# W stack also gets its flue tile (raw return 19.88)
for C_ in (CW, CR):
    u0, u1, v0, v1, z1 = C_["u0"], C_["u1"], C_["v0"], C_["v1"], C_["z1"]
    gbox(rf, u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, z1 - 0.45, z1 - 0.30, BRICK)
    gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, z1, z1 + 0.06, CONC, "SNEWT")
gbox(rf, 119.80, 120.10, 182.80, 183.10, CW["z1"] + 0.06, 19.88, CONC, "SNEWT")
# W stack: wider base with sloped shoulders (Google 3D from the NW; ASSUMED shoulder height)
ub0, vb0, vb1, zsh = CW["u0"] - 0.12, CW["v0"] - 0.15, CW["v1"] + 0.15, 11.70
gbox(rf, ub0, UW - OFF, vb0, vb1, Z_BASE, zsh, BRICK, "SNWD")
fxyz(rf, [(ub0, vb0, zsh), (ub0, vb1, zsh), (CW["u0"], CW["v1"], zsh + 0.35), (CW["u0"], CW["v0"], zsh + 0.35)],
     (-1, 0, 1), BRICK)
fxyz(rf, [(ub0, vb0, zsh), (CW["u0"], CW["v0"], zsh + 0.35), (UW - OFF, CW["v0"], zsh + 0.35), (UW - OFF, vb0, zsh)],
     (0, -1, 1), BRICK)
fxyz(rf, [(ub0, vb1, zsh), (UW - OFF, vb1, zsh), (UW - OFF, CW["v1"], zsh + 0.35), (CW["u0"], CW["v1"], zsh + 0.35)],
     (0, 1, 1), BRICK)

# W addition: white fascia band round the near-flat roof (W, N, S)
BO = OFF + 0.03
zW = WA["z_out"]
gbox(rf, WA["u0"] - BO, WA["u0"], WA["v0"] - BO, WA["v1"] + BO, zW - 0.24, zW + 0.03, WHITE, "SNWTD")
for vv, sgn in ((WA["v1"], 1), (WA["v0"], -1)):
    ua, ub = WA["u0"], (UW - OFF) if sgn > 0 else (KU0 - OFF)
    va, vb = (vv, vv + BO) if sgn > 0 else (vv - BO, vv)
    vf = vb if sgn > 0 else va
    fxyz(rf, [(ua, vf, zW - 0.24), (ub, vf, wa_z(ub) - 0.24), (ub, vf, wa_z(ub) + 0.03), (ua, vf, zW + 0.03)],
         (0, sgn, 0), WHITE)
    fxyz(rf, [(ua, va, zW + 0.03), (ub, va, wa_z(ub) + 0.03), (ub, vb, wa_z(ub) + 0.03), (ua, vb, zW + 0.03)],
         (0, 0, 1), WHITE)
    fxyz(rf, [(ua, va, zW - 0.24), (ub, va, wa_z(ub) - 0.24), (ub, vb, wa_z(ub) - 0.24), (ua, vb, zW - 0.24)],
         (0, 0, -1), WHITE)


def gutter_u(u_e, z_e, v0, v1, sgn):
    """K-style gutter outside an eave fascia running along v (sgn = outward u); dark brown (Street View)"""
    a, b = sorted((u_e, u_e + sgn * 0.13))
    gbox(rd, a, b, v0, v1, z_e - 0.16, z_e - 0.01, SHINGLE, "SNEWTD")


def gutter_v(v_e, z_e, u0, u1, sgn):
    a, b = sorted((v_e, v_e + sgn * 0.13))
    gbox(rd, u0, u1, a, b, z_e - 0.16, z_e - 0.01, SHINGLE, "SNEWTD")


ze, zw = MBR["ze"], WG["ze"]
gutter_u(MBR["u1"], ze, MBR["v0"] - 0.13, MBR["v1"] + 0.13, 1)          # main E
gutter_v(MBR["v1"], ze, MBR["u0"] - 0.13, MBR["u1"], 1)                 # main N
gutter_u(MBR["u0"], ze, CW["v1"] + 0.02, MBR["v1"], -1)                 # main W, N of the stack
gutter_u(MBR["u0"], ze, MBR["v0"], CW["v0"] - 0.02, -1)                 # ... S of the stack
gutter_v(MBR["v0"], ze, LK["u1"], MBR["u1"], -1)                        # main S, E of the link
gutter_u(LK["u1"], ze, LK["v0"] - 0.13, MBR["v0"], 1)                   # link E (over the porch)
gutter_u(WG["u1"], zw, WG["v0"], PO["v0"] - 0.05, 1)                    # wing E (to the porch canopy)
gutter_u(WG["u0"], zw, WG["v0"], WD["v0"] - 0.02, -1)                   # wing W, S of the shed dormer


# box-dormer caps (review: both front dormers are flat-topped boxes with a dark cap): a 0.10 m dark cap / fascia over
# the flat top, overhanging the face and both cheeks by 0.08 m, its back end buried in the roof slope.
def dormer_cap(D, u_back, ov=0.08, th=0.10):
    zt = D["zt"]
    gbox(rd, u_back, D["u1"] + ov, D["v0"] - ov, D["v1"] + ov, zt - th + 0.02, zt + 0.02, DARK, "SNETD")


# E wing box dormer (face u 128.20): a pair of tall sashes, siding cheeks, dark cap (head-on, review)
D = ED
dw = Wall("Dormer_WingE", (D["u1"], D["v0"]), (D["u1"], D["v1"]))       # s = v - v0
dsc = D["vc"] - D["v0"]
dormer_window(dw, dsc - 0.29, 0.54, 13.15, 14.25)
dormer_window(dw, dsc + 0.29, 0.54, 13.15, 14.25)
emit(dw, "E")
dormer_cap(D, 126.40)            # wing E slope reaches z 14.5 at u ~126.6
# E hip box dormer (face u 130.60): small 4-light window, dark flared cap (head-on, review)
D = HD
dw = Wall("Dormer_HipE", (D["u1"], D["v0"]), (D["u1"], D["v1"]))
dsc = D["vc"] - D["v0"]
dormer_window(dw, dsc, 0.66, 15.90, 16.48, lites=(2, 2), double=False)
emit(dw, "E")
dormer_cap(D, 129.20)            # main E hip reaches z 17.0 at u ~129.5
# N shed dormer (face v 186.20): band of three windows (Google 3D from N: light box with a dark face; count ASSUMED)
D = ND
dw = Wall("Dormer_N", (D["u1"], D["v1"]), (D["u0"], D["v1"]))          # s = u1 - u
for u in (126.50, 125.50, 124.50):
    dormer_window(dw, D["u1"] - u, 0.86, 15.72, 16.68)
emit(dw, "N")
# link W shed dormer (face u 122.05): one window (ASSUMED)
D = LD
dw = Wall("Dormer_LinkW", (D["u0"], D["v1"]), (D["u0"], D["v0"]))       # s = v1 - v
dormer_window(dw, D["v1"] - 179.10, 0.68, 15.86, 16.52)
emit(dw, "W")
# wing W shed dormer (face u 121.35): two windows (ASSUMED)
D = WD
dw = Wall("Dormer_WingW", (D["u0"], D["v1"]), (D["u0"], D["v0"]))       # s = v1 - v
for v in (175.40, 173.70):
    dormer_window(dw, D["v1"] - v, 0.80, 12.75, 13.92)
emit(dw, "W")

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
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
