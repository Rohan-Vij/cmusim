# 4914 Fifth Avenue (CMU; OSM way/544174658): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_4914.blend \
#       --python blender/reference/fifth_4914/src/facades.py
# 1. re-execs massing.py (rebuilds FIFTH_4914_MASSING; no verify / save), 2. rebuilds every other child collection of
# FIFTH_4914 (FACADE_W / S / N / E, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a brick skin OFF proud of its massing face with the openings recessed back to the glass, so the massing
# stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2023, pano 40.4472394,-79.9438363 (G u 145.16, v 246.35; Fifth / Devonshire corner), heading 118,
#     pitch 12, 35y: the W gable nearly head-on. Calibrated on the W chimney (2.27 m wide measured vs 2.30 lidar; ray
#     shift 1.5 m) and the S rake foot (eye ~7.5 = DEM 5.48 + 2.0).
#   Street View Sep 2023, pano 40.447044,-79.9438304 (G u 145.30, v 224.64; Devonshire, SW), heading 45 / 62: the S half
#     of the W gable and the S face at a grazing angle. Heading calibrated on the SW corner downpipe (+5.3 deg); the W
#     chimney's S edge then lands at v 232.86 (lidar 232.85).
#   Not seen (ASSUMED, marked below): the N face (behind the Fifth Ave hedge; Google 3D is all tree crowns there), the E
#     end, the E section's S wall, the cross gable's S face below the tree, the ground floor of the W gable (shrubs).
# Frames: G = building grid (massing.py): u east, v north, TH = +0.93 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "fifth_4914", "FIFTH_4914"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MW, EW, XW, NWW = MS["MAIN_WALL"], MS["EAST_WALL"], MS["X_WALL"], MS["NW_WALL"]
MAIN_PLANES, MAIN_EAVE_V, MAIN_END_U = MS["MAIN_PLANES"], MS["MAIN_EAVE_V"], MS["MAIN_END_U"]
MAIN_RIDGE_V = MS["MAIN_RIDGE_V"]
X_PLANES, X_EAVE_U, X_END_V, X_RIDGE_U, X_EAVE_Z = MS["X_PLANES"], MS["X_EAVE_U"], MS["X_END_V"], MS["X_RIDGE_U"], \
    MS["X_EAVE_Z"]
NG_PL, NG_RIDGE_U, ng_e0, ng_e1, ng_eave_z = MS["NG_PL"], MS["NG_RIDGE_U"], MS["ng_e0"], MS["ng_e1"], MS["ng_eave_z"]
NW_PL, NW_RIDGE_V, NW_EAVE_V, NW_END_U, NW_EAVE_Z = MS["NW_PL"], MS["NW_RIDGE_V"], MS["NW_EAVE_V"], MS["NW_END_U"], \
    MS["NW_EAVE_Z"]
EAST_EAVE_V, EAST_EAVE_U, EAST_EAVE_Z = MS["EAST_EAVE_V"], MS["EAST_EAVE_U"], MS["EAST_EAVE_Z"]
N_PORCH, STACKS, FD = MS["N_PORCH"], MS["STACKS"], MS["FASCIA_D"]
Z_BASE, Z_MAIN_SOFFIT = MS["Z_BASE"], MS["Z_MAIN_SOFFIT"]
DEM = MS["ref"]["dem"]

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
FF = 8.45                       # ground floor (S door threshold; grade at the S wall 8.0-8.4)
GRW = (8.85, 10.25)             # ground-floor windows (SW view: big S window 8.85-10.2)
UPW = (11.55, 12.95)            # W gable 2nd-floor casements (NW view 11.6-13.0, SW view 11.5-12.86)
UPS = (11.85, 12.80)            # main S face 2nd-floor casements, just under the 13.02 soffit (SW view 11.85-12.76)
UPE = (11.45, 12.40)            # E section 2nd floor under its 12.60 soffit (ASSUMED)
UPX = (11.60, 12.80)            # cross-gable 2nd floor (ASSUMED)
ATX = (13.85, 14.70)            # cross-gable attic window (massing notes: 2nd-floor and attic windows in the S gable)
CH_W = [s for s in STACKS if s[0] == "M_Chimney_W"][0]
CH_S = [s for s in STACKS if s[0] == "M_Chimney_S"][0]
SH_W, SH_TOP, SH_OUT = 0.50, 11.30, 9.90     # W chimney shoulders: width beyond the stack, weathering top / outer foot

BRICK, SLATE, TRIM = "MAT_BrickRed", "MAT_Slate", "MAT_TrimDark"
GLASS, FRAME, STONE, CONC = "MAT_Glass", "MAT_WindowFrameGreen", "MAT_CastStone", "MAT_Concrete"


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


def plane2(pl, s):
    (a0, b0), (a1, b1) = pl
    return min(a0 * s + b0, a1 * s + b1)


main_top = lambda v: plane2(MAIN_PLANES, v)
x_top = lambda u: plane2(X_PLANES, u)
ng_top = lambda u: plane2(NG_PL, u)
nw_top = lambda v: plane2(NW_PL, v)
_zs = MAIN_PLANES[0][0] * MAIN_EAVE_V[0] + MAIN_PLANES[0][1]
_zn = MAIN_PLANES[1][0] * MAIN_EAVE_V[1] + MAIN_PLANES[1][1]
main_soffit = lambda v: _zs - FD + (v - MAIN_EAVE_V[0]) / (MAIN_EAVE_V[1] - MAIN_EAVE_V[0]) * (_zn - _zs)
X_SOF, E_SOF, NW_SOF = X_EAVE_Z - FD, EAST_EAVE_Z - FD, NW_EAVE_Z - FD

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


# ------------------------------------------------------------------ materials (shared names / values; 7 in all)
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
mat(FRAME, (0.10, 0.22, 0.17), 0.5)                       # green-grey casement frames (Street View; shared name/value)
mat(STONE, (0.80, 0.77, 0.69), 0.85)                      # light stone surround of the arched S door (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # stoops, chimney caps and pots (shared)
assert all(n in bpy.data.materials for n in (BRICK, SLATE, TRIM))     # massing.py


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


# ------------------------------------------------------------------ skin with holes under an arbitrary top line
def skin(W, s0, s1, z0, top_fn, m=BRICK, breaks=(), w_out=OFF, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door)
    gets no bottom reveal."""
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    H = []
    for h in (W.holes if holes is None else holes):
        a, b, za, zb = h[:4]
        if b <= s0 + 1e-4 or a >= s1 - 1e-4:
            continue
        ztop = min(top_fn(max(a, s0)), top_fn(min(b, s1)))
        if zb <= z0 + 1e-4 or za >= ztop - 1e-4:
            continue
        H.append((max(a, s0), min(b, s1), max(za, z0), min(zb, ztop),
                  [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or (len(h) > 4 and h[4] == "stepped"),
                   zb > ztop + 1e-6]))
    xs = sorted({s0, s1} | {h[0] for h in H} | {h[1] for h in H} | {x for x in breaks if s0 < x < s1})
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
        ta, tb = top_fn(sa), top_fn(sb)
        if max(ta, tb) - z > 1e-4:
            P = [(sa, w_out, z), (sb, w_out, z), (sb, w_out, max(tb, z)), (sa, w_out, max(ta, z))]
            mb.face(P, (0, 1, 0), m)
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
def casement(W, a, b, za, zh, leaves=2, transom=False):
    """green-grey casement window (Street View: a frame, a mullion between the leaves, one light per leaf)"""
    d0, d1, fw = GW, GW + 0.05, 0.06
    W.db.box(a, b, d0, d1, zh - fw, zh, FRAME, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, FRAME, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, FRAME, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, FRAME, "FL")
    lw = (b - a) / leaves
    for k in range(1, leaves):
        x = a + k * lw
        W.db.box(x - 0.035, x + 0.035, d0, d1, za + fw, zh - fw, FRAME, "FLR")
    if transom:
        zt = zh - 0.42
        W.db.box(a + fw, b - fw, d0, d1, zt - 0.03, zt + 0.03, FRAME, "FTD")


def window(W, sc, width, za, zh, leaves=2, transom=False, sill=True):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    casement(W, a, b, za, zh, leaves, transom)
    if sill:                                                                     # brick rowlock sill (Street View)
        W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.06, za - 0.10, za, BRICK, "FTDLR")


def plain_door(W, sc, width, zs, zt):
    """ASSUMED dark plank door with a small light"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, TRIM)
    W.db.box(a + 0.25, b - 0.25, GW, GW + 0.01, zt - 0.70, zt - 0.30, GLASS, "F")
    W.mb.box(a, b, 0.0, OFF + 0.04, zs - 0.04, zs + 0.01, CONC, "FTLR")


def arch_pts(sc, r, zsp, n=8):
    return [(sc - r * math.cos(math.pi * k / n), zsp + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def arched_door(W, a, b, zs, zsp, band=0.16):
    """round-headed entry door in a light stone surround (SW view): dark oak leaf at the glass plane, a stone arch
    ring and jambs proud of the brick, the spandrel corners filled with stone"""
    sc, r = (a + b) / 2, (b - a) / 2
    crown = zsp + r
    W.holes.append((a, b, zs, crown, "stepped"))
    P = arch_pts(sc, r, zsp)
    W.mb.face([(a, GW, zs), (b, GW, zs)] + [(s, GW, z) for s, z in reversed(P)], (0, 1, 0), TRIM)      # leaf
    W.db.box(a + 0.18, b - 0.18, GW, GW + 0.015, zs + 1.05, zsp - 0.05, TRIM, "FTDLR")           # raised panel
    W.db.box(b - 0.20, b - 0.14, GW, GW + 0.07, zs + 0.95, zs + 1.03, CONC, "FTDLR")              # latch
    ws = OFF + 0.03
    W.mb.box(a - band, a, GW, ws, zs, zsp, STONE, "FTLR")                                         # jambs
    W.mb.box(b, b + band, GW, ws, zs, zsp, STONE, "FTLR")
    R = r + band
    Q = arch_pts(sc, R, zsp)
    for k in range(len(P) - 1):                                                                   # arch ring
        W.mb.face([(P[k][0], ws, P[k][1]), (P[k + 1][0], ws, P[k + 1][1]), (Q[k + 1][0], ws, Q[k + 1][1]),
                   (Q[k][0], ws, Q[k][1])], (0, 1, 0), STONE)
        W.mb.face([(P[k][0], GW, P[k][1]), (P[k + 1][0], GW, P[k + 1][1]), (P[k + 1][0], ws, P[k + 1][1]),
                   (P[k][0], ws, P[k][1])], (sc - (P[k][0] + P[k + 1][0]) / 2, 0, zsp - (P[k][1] + P[k + 1][1]) / 2),
                  STONE)
    for side in (-1, 1):                                                                          # spandrel corners
        x0 = sc + side * R
        arc = (Q[::-1] if side > 0 else Q)[: len(Q) // 2 + 1]          # spring -> crown
        W.mb.face([(s, ws, z) for s, z in arc] + [(x0, ws, crown + band)], (0, 1, 0), STONE)
    W.mb.box(a - band, b + band, GW, ws, zsp, crown + band, STONE, "TLR")
    W.mb.box(a - band, b + band, 0.0, OFF + 0.30, zs - 0.05, zs, STONE, "FTLR")                  # stone sill / step
    return crown + band


def lantern(W, sc, zc, w0=OFF):
    """black coach lantern on a bracket"""
    W.db.box(sc - 0.08, sc + 0.08, w0 + 0.10, w0 + 0.26, zc - 0.18, zc + 0.14, GLASS, "FTDLR")
    W.db.box(sc - 0.10, sc + 0.10, w0 + 0.08, w0 + 0.28, zc + 0.14, zc + 0.22, TRIM, "FTDLR")
    W.db.box(sc - 0.10, sc + 0.10, w0 + 0.08, w0 + 0.28, zc - 0.24, zc - 0.18, TRIM, "FTDLR")
    W.db.box(sc - 0.03, sc + 0.03, w0, w0 + 0.12, zc - 0.02, zc + 0.06, TRIM, "FTDLR")


def downspout(W, sc, z0, z1, m=TRIM):
    W.db.box(sc - 0.045, sc + 0.045, OFF + 0.02, OFF + 0.11, z0, z1, m, "FTLR")


# ================================================================== W gable (Devonshire Rd, u 159.70, outward -u)
CV0, CV1 = CH_W[3], CH_W[4]                       # stack v 232.85 / 235.15
SH0, SH1 = CV0 - SH_W, CV1 + SH_W                  # shoulders v 232.35 / 235.65


def facade_w():
    u = MW[0]
    w = Wall("W", (u, MW[3]), (u, MW[2]))                      # s = 238.0 - v
    S = lambda v: MW[3] - v
    tf = lambda s: max(main_soffit(MW[3] - s), main_top(MW[3] - s) - FD)
    # 2nd floor: the two casements beside the chimney (NW + SW views)
    window(w, S(235.91), 1.02, *UPW)
    window(w, S(232.09), 1.00, *UPW)
    # ground floor N of the chimney behind the shrubs (ASSUMED; the hedge hides it in both panos). Review fix: no window
    # S of the chimney: the SW pano (heading 60) shows plain brick there down to the shrub tops.
    window(w, S(236.55), 1.10, *GRW, leaves=2)
    L = w.L
    br = [S(MAIN_RIDGE_V)]
    skin(w, -OFF, S(SH1), Z_BASE, tf, breaks=br)
    skin(w, S(SH1), S(CV1), SH_TOP, tf, breaks=br)                # above the N shoulder
    skin(w, S(CV0), S(SH0), SH_TOP, tf, breaks=br)                # above the S shoulder
    skin(w, S(SH0), L + OFF, Z_BASE, tf, breaks=br)
    # white flood light high on the SW corner (SW view, v 230.5, z ~11.5) and the corner downpipe
    w.db.box(S(230.55), S(230.40), OFF, OFF + 0.16, 11.45, 11.60, CONC, "FTDLR")
    downspout(w, L - 0.10, w.ground(L - 0.1) - 0.05, Z_MAIN_SOFFIT)
    emit(w, "W")
    emit_shoulders()


def emit_shoulders():
    """chimney breast shoulders (NW + SW views: sloped metal weatherings from ~9.9 at the outer edge to ~11.3 at the
    stack, as proud as the stack): brick prisms along u with a dark metal cap slab; plus the small metal louvre on the
    stack's N side face (NW zoom, z 12.0-12.5)"""
    rf, dd = MB(), MB()
    gbox(dd, 159.15, 159.55, CV1, CV1 + 0.05, 12.00, 12.48, TRIM, "NEWTD")
    for k in range(4):
        z = 12.06 + 0.10 * k
        gbox(dd, 159.17, 159.53, CV1 + 0.05, CV1 + 0.08, z, z + 0.04, TRIM, "NTD")
    ob = bpy.data.objects.new("F_Chimney_W_louvre", dd.mesh("F_Chimney_W_louvre"))
    coll(DETAIL).objects.link(ob)
    ob["cm_collide"] = 0
    u0, u1 = CH_W[1], MW[0]
    for (va, vb, v_out) in ((SH0, CV0, SH0), (CV1, SH1, SH1)):
        v_in = vb if v_out == va else va
        sgn = -1 if v_out == va else 1                     # outward v direction of the shoulder's free side
        # brick body: sides at u0 (front) and v_out (free side), sloped top
        top = lambda v: SH_OUT + (SH_TOP - SH_OUT) * abs(v - v_out) / SH_W
        fxyz(rf, [(u0, va, Z_BASE), (u0, vb, Z_BASE), (u0, vb, top(vb)), (u0, va, top(va))], (-1, 0, 0), BRICK)
        fxyz(rf, [(u0, v_out, Z_BASE), (u1, v_out, Z_BASE), (u1, v_out, SH_OUT), (u0, v_out, SH_OUT)], (0, sgn, 0),
             BRICK)
        # metal weathering: a 0.04 m slab on the slope, lapping 0.04 m past the front and the free side
        t = 0.04
        a, b = (u0 - 0.04, u1)
        vo = v_out + sgn * 0.04
        zo = SH_OUT - 0.04 * (SH_TOP - SH_OUT) / SH_W
        fxyz(rf, [(a, vo, zo + t), (b, vo, zo + t), (b, v_in, SH_TOP + t), (a, v_in, SH_TOP + t)], (0, sgn * 0.6, 0.8),
             TRIM)
        fxyz(rf, [(a, vo, zo), (a, v_in, SH_TOP), (a, v_in, SH_TOP + t), (a, vo, zo + t)], (-1, 0, 0), TRIM)
        fxyz(rf, [(a, vo, zo), (b, vo, zo), (b, vo, zo + t), (a, vo, zo + t)], (0, sgn, 0), TRIM)
        fxyz(rf, [(a, vo, zo), (b, vo, zo), (b, v_in, SH_TOP), (a, v_in, SH_TOP)], (0, -sgn * 0.6, -0.8), TRIM)
    ob = bpy.data.objects.new("F_Chimney_W_shoulders", rf.mesh("F_Chimney_W_shoulders"))
    coll("FACADE_W").objects.link(ob)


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


# ================================================================== S face (garden / entry side)
DOOR_S = (166.55, 167.50)                               # arched entry door (SW view; just W of the S chimney)


def facade_s():
    # main block S wall (v 230.00) from the W gable to the cross wing
    w = Wall("S_Main", (MW[0], MW[2]), (XW[0], MW[2]))       # s = u - 159.70
    S = lambda u: u - MW[0]
    window(w, S(163.20), 2.80, *GRW, leaves=4, transom=True)  # large 4-light window (SW view u 161.6-164.8)
    window(w, S(164.25), 1.00, *UPS, leaves=2)                # 2nd floor (SW view x 900-918: u 163.7-165.0)
    window(w, S(167.00), 0.70, UPS[0] + 0.05, UPS[1], leaves=1)   # small casement over the door (SW view x 955-968)
    zs = FF
    arched_door(w, S(DOOR_S[0]), S(DOOR_S[1]), zs, 9.95)
    lantern(w, S(166.15), 10.05)
    skin(w, -OFF, w.L, Z_BASE, Z_MAIN_SOFFIT)
    emit(w, "S")
    # cross wing W return S of the main wall (0.35 m)
    w = Wall("S_XWret", (XW[0], MW[2]), (XW[0], XW[2]))      # outward -u
    skin(w, 0.0, w.L + OFF, Z_BASE, X_SOF)
    emit(w, "S")
    # cross wing S gable (v 229.65) with the S chimney at its W edge (u 168.15-169.05, 0.15 m proud)
    w = Wall("S_Cross", (XW[0], XW[2]), (XW[1], XW[2]))      # s = u - 167.90
    S = lambda u: u - XW[0]
    tf = lambda s: max(X_SOF, x_top(XW[0] + s) - FD)
    br = [S(X_RIDGE_U)]
    window(w, S(171.30), 1.70, *GRW, leaves=3, transom=True)     # ASSUMED (ground floor behind the S-lawn tree)
    window(w, S(171.30), 1.30, *UPX, leaves=2)                   # massing notes / Google 3D
    window(w, S(171.25), 0.70, *ATX, leaves=1)                   # attic
    # skin at 0.12 (not OFF): the main roof's S fascia (v 229.55) runs E to u 170.6 and would be coplanar with a 0.10 skin
    skin(w, -OFF, S(CH_S[1]), Z_BASE, tf, breaks=br, w_out=0.12)
    skin(w, S(CH_S[2]), w.L + OFF, Z_BASE, tf, breaks=br, w_out=0.12)
    emit(w, "S")
    # cross wing E return (u 174.45, v 229.65-230.15)
    w = Wall("S_XEret", (XW[1], XW[2]), (XW[1], EW[2]))      # outward +u
    skin(w, -OFF, w.L, Z_BASE, X_SOF)
    emit(w, "S")
    # E section S wall (v 230.15; ASSUMED two bays)
    w = Wall("S_East", (XW[1], EW[2]), (EW[1], EW[2]))       # s = u - 174.45
    S = lambda u: u - XW[1]
    for uc in (175.90, 178.10):
        window(w, S(uc), 1.05, *GRW, leaves=2)
        window(w, S(uc), 0.90, *UPE, leaves=2)
    skin(w, 0.0, w.L + OFF, Z_BASE, E_SOF)
    downspout(w, w.L - 0.12, w.ground(w.L - 0.1) - 0.05, E_SOF)
    emit(w, "S")


# ================================================================== E end (u 179.30; ASSUMED)
def facade_e():
    w = Wall("E", (EW[1], EW[2]), (EW[1], EW[3]))            # s = v - 230.15
    S = lambda v: v - EW[2]
    window(w, S(231.75), 1.05, *GRW)
    window(w, S(235.60), 1.05, *GRW)
    window(w, S(233.70), 0.90, *UPE)
    skin(w, -OFF, w.L + OFF, Z_BASE, E_SOF)
    emit(w, "E")
    # cross wing E return N of the E section (u 174.45, v 237.20-238.85)
    w = Wall("E_XEret", (XW[1], EW[3]), (XW[1], XW[3]))      # outward +u
    skin(w, 0.0, w.L + OFF, Z_BASE, X_SOF)
    emit(w, "E")


# ================================================================== N face (Fifth Ave, behind the hedge; ASSUMED layout)
def facade_n():
    # E section N wall (v 237.20)
    w = Wall("N_East", (EW[1], EW[3]), (XW[1], EW[3]))       # s = 179.30 - u
    S = lambda u: EW[1] - u
    window(w, S(177.00), 1.05, *GRW)
    window(w, S(177.00), 0.90, *UPE)
    skin(w, -OFF, w.L, Z_BASE, E_SOF)
    downspout(w, 0.12, w.ground(0.12) - 0.05, E_SOF)
    emit(w, "N")
    # cross wing N gable (v 238.85, projecting 0.85 m)
    w = Wall("N_Cross", (XW[1], XW[3]), (XW[0], XW[3]))      # s = 174.45 - u
    S = lambda u: XW[1] - u
    tf = lambda s: max(X_SOF, x_top(XW[1] - s) - FD)
    window(w, S(171.25), 1.40, *GRW, leaves=2)
    window(w, S(171.25), 1.20, *UPX, leaves=2)
    window(w, S(171.25), 0.65, *ATX, leaves=1)
    skin(w, -OFF, w.L + OFF, Z_BASE, tf, breaks=[S(X_RIDGE_U)])
    emit(w, "N")
    # cross wing W return N of the main wall (u 167.90, v 238.00-238.85)
    w = Wall("N_XWret", (XW[0], XW[3]), (XW[0], MW[3]))      # outward -u
    skin(w, -OFF, w.L, Z_BASE, X_SOF)
    emit(w, "N")
    # main N wall (v 238.00) from the cross wing to the NW wing; N wall gable over u ng_e0..ng_e1; door under the porch
    w = Wall("N_Main", (XW[0], MW[3]), (NW_END_U[1], MW[3]))  # s = 167.90 - u
    S = lambda u: XW[0] - u
    ns = lambda s: main_soffit(MW[3] + OFF)
    tf = lambda s: max(ns(s), ng_top(XW[0] - s) - FD) if ng_e0 <= XW[0] - s <= ng_e1 else ns(s)
    window(w, S(166.00), 1.10, *GRW, leaves=2)
    window(w, S(166.05), 1.00, UPW[0], 12.85, leaves=2)          # in the N wall gable
    window(w, S(164.20), 0.60, 9.30, 10.20, leaves=1)            # small stair / hall light beside the porch
    zd = max(FF - 0.15, gz(161.4, 239.0) + 0.30)
    plain_door(w, S(161.40), 0.95, zd, zd + 2.05)
    kinks = [S(ng_e1), S(ng_e0), S(NG_RIDGE_U)]
    skin(w, 0.0, w.L, Z_BASE, tf, breaks=kinks)
    emit(w, "N")
    # the N wall gable's face E of the cross wing's W wall, above the cross roof's W slope, out to the valley (ng_e1);
    # its foot (from the cross eave height) is buried in the cross roof
    w = Wall("N_NGvalley", (ng_e1, MW[3]), (XW[0], MW[3]))   # s = ng_e1 - u (outward +v)
    skin(w, 0.0, w.L, X_EAVE_Z, lambda s: ng_top(ng_e1 - s) - FD, holes=[])
    emit(w, "N")
    return zd


# ================================================================== NW wing (one storey + attic, W gable)
def facade_nw():
    u0, u1, v0, v1 = NWW
    w = Wall("NW_W", (u0, v1), (u0, v0))                      # s = 241.10 - v (outward -u)
    S = lambda v: v1 - v
    tf = lambda s: max(NW_SOF, nw_top(v1 - s) - FD)
    window(w, S(239.55), 1.10, GRW[0], 9.85, leaves=2)        # ASSUMED (behind the NW shrub)
    window(w, S(239.60), 0.55, 10.35, 11.05, leaves=1)        # small attic light in the gable (NW view: dark spot)
    skin(w, -OFF, w.L + OFF, Z_BASE, tf, breaks=[S(NW_RIDGE_V)])
    downspout(w, 0.10, w.ground(0.10) - 0.05, NW_SOF)
    emit(w, "W")
    w = Wall("NW_N", (u1, v1), (u0, v1))                      # s = 160.00 - u
    S = lambda u: u1 - u
    window(w, S(158.45), 1.00, GRW[0], 9.85, leaves=2)        # ASSUMED
    skin(w, -OFF, w.L + OFF, Z_BASE, NW_SOF)
    emit(w, "N")
    w = Wall("NW_S", (u0, v0), (MW[0], v0))                   # s = u - 156.95
    S = lambda u: u - u0
    window(w, S(158.30), 0.90, GRW[0], 9.85, leaves=2)        # ASSUMED
    skin(w, -OFF, w.L, Z_BASE, NW_SOF)
    emit(w, "S")
    w = Wall("NW_E", (u1, v0), (u1, v1))                      # under the porch roof (outward +u)
    skin(w, 0.0, w.L + OFF, Z_BASE, N_PORCH[4])
    emit(w, "N")


facade_w()
facade_s()
facade_e()
Z_NDOOR = facade_n()
facade_nw()

ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roofs (collide), roof detail

# ================================================================== ENTRY: S door step, N porch posts and stoop
g_s = gz(167.0, 229.0)
gbox(ent, DOOR_S[0] - 0.45, DOOR_S[1] + 0.45, MW[2] - 1.10, MW[2] - OFF - 0.30, g_s - 0.25, FF - 0.20, CONC, "SNEWT")
pu0, pu1, pv0, pv1, pz0, pz1 = N_PORCH
g_n = gz(161.5, 240.5)
# porch floor; starts at u 160.12, clear of the NW wing's N skin corner (u 160.10, v 241.20; review sliver fix)
gbox(ent, pu0 + 0.12, pu1 - 0.05, pv0 + OFF, pv1 - 0.10, g_n - 0.25, Z_NDOOR - 0.03, CONC, "SNEWT")
n_st = max(1, round((Z_NDOOR - 0.03 - g_n) / 0.18))                                                  # steps down to the
rise = (Z_NDOOR - 0.03 - g_n) / (n_st + 0)                                                             # Fifth Ave grade
for k in range(1, n_st):
    v0 = pv1 - 0.10 + (k - 1) * 0.30
    gbox(ent, 160.75, 162.25, v0, v0 + 0.30, gz(161.5, v0 + 0.3) - 0.25, Z_NDOOR - 0.03 - k * rise, CONC, "NEWT")
for (u, v) in ((pu1 - 0.12, pv1 - 0.12),):                                                            # NE post (ASSUMED)
    gbox(ent, u - 0.08, u + 0.08, v - 0.08, v + 0.08, Z_NDOOR - 0.03, pz0, TRIM, "SNEW")
# N beam from v 241.08, 2 cm S of the post's S face (review sliver fix); the E beam butts it
gbox(ent_d, pu0, pu1, pv1 - 0.22, pv1, pz0 - 0.18, pz0, TRIM, "SNEWD")                                # N beam
gbox(ent_d, pu1 - 0.20, pu1, pv0 + OFF, pv1 - 0.22, pz0 - 0.18, pz0, TRIM, "EWD")                       # E beam
print("S step grade", round(g_s, 2), "N porch grade", round(g_n, 2), "N door", round(Z_NDOOR, 2))

# ================================================================== E hip dormer casement (review fix)
# The Google top-down shows a light face on the small shed dormer (massing M_Dormer_E, face u 178.25, v 233.05-234.30,
# z 14.15-15.72): a small 2-leaf casement on it. Glass 0.03 m proud of the face, green frame and mullion proud of the
# glass, a dark sill board; the massing face is the backing. Non-colliding detail.
DU = MS["DORMER_E"]["face"]
dm = MB()
DV0, DV1, DZ0, DZ1, dfw = 233.25, 234.10, 14.55, 15.45, 0.06
fxyz(dm, [(DU + 0.03, DV0, DZ0), (DU + 0.03, DV1, DZ0), (DU + 0.03, DV1, DZ1), (DU + 0.03, DV0, DZ1)], (1, 0, 0), GLASS)
gbox(dm, DU, DU + 0.08, DV0, DV1, DZ1 - dfw, DZ1, FRAME, "SNETD")
gbox(dm, DU, DU + 0.08, DV0, DV1, DZ0, DZ0 + dfw, FRAME, "SNET")
gbox(dm, DU, DU + 0.08, DV0, DV0 + dfw, DZ0 + dfw, DZ1 - dfw, FRAME, "SNE")
gbox(dm, DU, DU + 0.08, DV1 - dfw, DV1, DZ0 + dfw, DZ1 - dfw, FRAME, "SNE")
_vm = (DV0 + DV1) / 2
gbox(dm, DU + 0.03, DU + 0.07, _vm - 0.03, _vm + 0.03, DZ0 + dfw, DZ1 - dfw, FRAME, "SNE")
gbox(dm, DU, DU + 0.12, DV0 - 0.05, DV1 + 0.05, DZ0 - 0.06, DZ0, TRIM, "SNETD")
ob = bpy.data.objects.new("F_Dormer_E_window", dm.mesh("F_Dormer_E_window"))
coll(DETAIL).objects.link(ob)
ob["cm_collide"] = 0

# ================================================================== ROOFS
# chimney tops (NW zoom: a corbelled band below a flat cap with two pots on the W stack; the S stack is plain with a
# cap and one pot). Caps sit ON the stack tops.
for (name, u0, u1, v0, v1, z1), npot in ((CH_W, 2), (CH_S, 1)):
    gbox(rf, u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, z1 - 0.55, z1 - 0.40, BRICK, "SNEWTD")
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, z1, z1 + 0.06, CONC, "SNEWT")
    uc = (u0 + u1) / 2
    for k in range(npot):
        vc = v0 + (v1 - v0) * (k + 1) / (npot + 1)
        gbox(rd, uc - 0.12, uc + 0.12, vc - 0.12, vc + 0.12, z1 + 0.06, z1 + 0.30, CONC, "SNEWT")


def gutter_v(v_e, z_e, u0, u1, sgn):
    """dark half-round gutter (as a box) on a fascia running along u (sgn = outward v)"""
    a, b = sorted((v_e, v_e + sgn * 0.13))
    gbox(rd, u0, u1, a, b, z_e - 0.15, z_e - 0.02, TRIM, "SNEWD")


def gutter_u(u_e, z_e, v0, v1, sgn):
    a, b = sorted((u_e, u_e + sgn * 0.13))
    gbox(rd, a, b, v0, v1, z_e - 0.15, z_e - 0.02, TRIM, "SNEWD")


gutter_v(MAIN_EAVE_V[0], _zs, MAIN_END_U, X_EAVE_U[0], -1)                 # main S eave
gutter_v(MAIN_EAVE_V[1], _zn, MAIN_END_U, ng_e0, 1)                        # main N eave W of the N wall gable
gutter_v(EAST_EAVE_V[0], EAST_EAVE_Z, X_EAVE_U[1], EAST_EAVE_U, -1)        # E section S / N eaves, E hip eave
gutter_v(EAST_EAVE_V[1], EAST_EAVE_Z, X_EAVE_U[1], EAST_EAVE_U, 1)
gutter_u(EAST_EAVE_U, EAST_EAVE_Z, EAST_EAVE_V[0], EAST_EAVE_V[1], 1)
gutter_v(NW_EAVE_V[1], NW_EAVE_Z, NW_END_U[0], NW_END_U[1], 1)             # NW wing N eave
gutter_v(NW_EAVE_V[0], NW_EAVE_Z, NW_END_U[0], MW[0] - 0.02, -1)          # NW wing S eave (W of the main gable)
# downpipe on the main SW corner already in FACADE_W; NE corner of the cross wing
gbox(rd, XW[1] + 0.02, XW[1] + 0.11, XW[3] - 0.12, XW[3] - 0.03, gz(174.6, 239.2) - 0.05, X_SOF, TRIM, "SNEWT")

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
    if mb.f:
        ob = bpy.data.objects.new(name, mb.mesh(name))
        coll(cn).objects.link(ob)
        if not cm:
            ob["cm_collide"] = 0

# ================================================================== SIGN: "4914" lawn plaque (NW view)
# A red-brown terracotta plaque on a low base in the lawn W of the W gable, facing Devonshire Rd. "4914" in raised
# light figures; a smaller second line under it is not legible at Street View resolution, so it is left out.
sg = MB()
SU, SV = 156.40, 235.90
g_p = gz(SU, SV)
gbox(sg, SU - 0.05, SU + 0.05, SV - 0.36, SV + 0.36, g_p + 0.05, g_p + 0.47, BRICK, "SNWT")     # one face (W)
ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
coll("SIGN_DETAIL").objects.link(ob)
ob["text"] = "4914"
ob["cm_collide"] = 0
pl = MB()
gbox(pl, SU - 0.10, SU + 0.10, SV - 0.30, SV + 0.30, g_p - 0.10, g_p + 0.05, CONC, "SNEWT")
ob = bpy.data.objects.new("F_Sign_base", pl.mesh("F_Sign_base"))
coll("SIGN_DETAIL").objects.link(ob)
ob["cm_collide"] = 0
print("plaque grade", round(g_p, 2))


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
