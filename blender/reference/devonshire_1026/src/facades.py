# 1026 Devonshire Road (CMU; OSM way/544174668): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1026.blend \
#       --python blender/reference/devonshire_1026/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1026_MASSING; no verify / save), 2. rebuilds every other child collection
# of DEVONSHIRE_1026 (FACADE_E / N / S / W, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a skin (brick or white lap siding) OFF proud of its massing face, with the openings recessed back to
# the glass, so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2023, pano at 40.4464105,-79.9438038 (world 143.9, 156.6), heading 270, fov 40: the E front
#     head-on. Horizontal scale from the main block's front (11.05 m = 761 px, 68.9 px/m); heights from the eave
#     (14.27) and the grade at the wall (9.1): 72.5 px/m. Positions below are read off that view (+-0.1 m).
#   Street View Sep 2023, pano at 40.4465888,-79.9438131 (world 143.1, 176.4), heading 235: the NE corner, the N gable
#     (octagonal window E of the N chimney), the N wing (front and N windows), the front wall gable from the side.
#   Street View Sep 2023, pano at 40.4463232,-79.9437989 (world 144.3, 146.9), heading 300: the SE corner and the S
#     gable (one 2nd-floor window between the chimney and the front; the ground floor is under shrubs).
#   Not seen at street level (ASSUMED, marked below): the back (W) of the main block, the rear wing, the canopy posts,
#     the N wing's W side, the main N wall W of the chimney.
# Frames: G = building grid (massing.py): u east (toward the street), v north, TH = +1.1 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1026", "DEVONSHIRE_1026"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MAIN, ROOF, XG, WG = MS["MAIN"], MS["ROOF"], MS["XG"], MS["WG"]
UW, UF, VS, VN = MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]        # 123.75 / 131.75 / 154.95 / 166.00
Z_EAVE, SLOPE, RIDGE_U, RIDGE_Z = MS["Z_EAVE"], MS["SLOPE"], MS["RIDGE_U"], MS["RIDGE_Z"]
Z_BASE = MS["z_base"]
REAR, RW = MS["REAR"], MS["REAR_W"]
WING, WW = MS["WING"], MS["WING_W"]
CAN_W, CAN_S = MS["CAN_W"], MS["CAN_S"]
rear_roof_z, zw_s, zw_n = MS["rear_roof_z"], MS["zw_s"], MS["zw_n"]
WG_top = MS["WG_top"]
DEM = MS["dem"]

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
FF = 9.55                       # first floor (stoop top 9.52; Street View: door sill at 9.55)
Z_BT = 12.00                    # top of the brick on the front N of the cross gable (white siding above)
GR = (10.25, 11.58)             # ground-floor windows, sill / head (head-on: 10.23 / 11.58)
UP = (13.28, 14.20)             # 2nd-floor windows (13.28 / 14.24, the heads touch the frieze)
XG_PITCH = (XG["z_ridge"] - Z_EAVE) / (XG["v1"] - XG["v_ridge"])        # 0.846 (40 deg)
RT = 0.15                       # rake / overhang slab thickness (vertical)

BRICK, SHINGLE, SIDING = "MAT_Brick", "MAT_RoofShingle", "MAT_SidingWhite"
WHITE, GLASS, DARK, CONC = "MAT_TrimWhite", "MAT_Glass", "MAT_MullionDark", "MAT_Concrete"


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


def main_top(u):                # main roof planes (outer surface)
    return RIDGE_Z - SLOPE * abs(u - RIDGE_U)


def xg_top(v):                  # cross-gable planes (outer surface)
    return XG["z_ridge"] - XG_PITCH * abs(v - XG["v_ridge"])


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


# ------------------------------------------------------------------ materials (shared names / colours; 7 in all)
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


mat(WHITE, (0.86, 0.86, 0.83), 0.7)                       # door surround, hood, fascias, rakes, sashes (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(DARK, (0.15, 0.16, 0.17), 0.5)                        # black shutters, the black front door, window boxes
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # stoop, chimney caps and flues (shared)
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, SIDING))     # massing.py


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
def skin(W, s0, s1, z0, top_fn, m, breaks=(), w_out=OFF, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door)
    gets no bottom reveal. Holes outside z0..top are ignored for this skin piece."""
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


def lap(W, s0, s1, z0, top_fn, exp=0.25, margin=0.07):
    """white lap-siding shadow lines (Street View: ~0.25 m exposure) on a siding skin, broken at the openings"""
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    z = z0 + exp
    zmax = max(top_fn(s0 + (s1 - s0) * k / 40) for k in range(41))
    while z < zmax - 0.04:
        ss = [s0 + 0.02 * k for k in range(int((s1 - s0) / 0.02) + 1)]
        segs, cur = [], None
        for s in ss:
            ok = top_fn(s) > z + 0.03 and not any(h[0] - margin < s < h[1] + margin and h[2] - margin < z < h[3] + margin
                                                    for h in W.holes)
            if ok and cur is None:
                cur = s
            elif not ok and cur is not None:
                segs.append((cur, s - 0.02))
                cur = None
        if cur is not None:
            segs.append((cur, ss[-1]))
        for a, b in segs:
            if b - a > 0.06:
                W.db.box(a, b, OFF, OFF + 0.014, z - 0.018, z, SIDING, "FD")
        z += exp


# ------------------------------------------------------------------ openings
def sash11(W, a, b, za, zh, d0=GW):
    """white 1-over-1 double-hung (Street View: plain sashes with a meeting rail everywhere on the front)"""
    d1 = d0 + 0.05
    fw = 0.065
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    zm = (za + zh) / 2 + 0.03
    W.db.box(a + fw, b - fw, d0, d1 + 0.02, zm - 0.035, zm + 0.035, WHITE, "FTD")


def shutters(W, a, b, za, zh, sw):
    """black louvred shutters either side (Street View: full sash height); panel + stiles + rails"""
    for x0, x1 in ((a - 0.03 - sw, a - 0.03), (b + 0.03, b + 0.03 + sw)):
        W.db.box(x0, x1, OFF, OFF + 0.03, za - 0.03, zh + 0.03, DARK, "FTDLR")
        zz = (za + zh) / 2
        W.db.box(x0 + 0.04, x1 - 0.04, OFF + 0.03, OFF + 0.045, zz - 0.04, zz + 0.04, DARK, "FTD")
        for xs in (x0, x1 - 0.05):
            W.db.box(xs, xs + 0.05, OFF + 0.03, OFF + 0.045, za - 0.03, zh + 0.03, DARK, "FLR")


def window_box(W, a, b, z_top):
    """black iron window box under the 2nd-floor front windows (Street View: planter on scroll brackets)"""
    W.db.box(a, b, OFF, OFF + 0.22, z_top - 0.22, z_top, DARK, "FTDLR")
    for x in (a + 0.12, b - 0.17):
        W.db.face([(x, OFF, z_top - 0.22), (x, OFF + 0.20, z_top - 0.22), (x, OFF, z_top - 0.45)], (-1, 0, 0), DARK)
        W.db.face([(x + 0.05, OFF, z_top - 0.22), (x + 0.05, OFF + 0.20, z_top - 0.22), (x + 0.05, OFF, z_top - 0.45)],
                  (1, 0, 0), DARK)


def window(W, sc, width, za, zh, shut=0.0, box=False, siding=False):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash11(W, a, b, za, zh)
    if siding:                                                                                    # white casing
        W.db.box(a - 0.09, b + 0.09, OFF, OFF + 0.025, zh, zh + 0.09, WHITE, "FTLR")
        W.db.box(a - 0.09, a, OFF, OFF + 0.025, za - 0.03, zh, WHITE, "FL")
        W.db.box(b, b + 0.09, OFF, OFF + 0.025, za - 0.03, zh, WHITE, "FR")
        W.mb.box(a - 0.11, b + 0.11, GW, OFF + 0.05, za - 0.07, za, WHITE, "FTDLR")             # sill
    else:
        W.mb.box(a - 0.05, b + 0.05, GW, OFF + 0.06, za - 0.10, za, BRICK, "FTDLR")             # rowlock sill
    if shut:
        shutters(W, a, b, za, zh, shut)
    if box:
        window_box(W, a - 0.03, b + 0.03, za - 0.12)


def door(W, a, b, zs, zt):
    """black panelled front door with a glazed top (Street View head-on)"""
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, DARK)
    W.db.box(a + 0.16, b - 0.16, GW, GW + 0.01, zt - 0.75, zt - 0.20, GLASS, "F")
    for z0, z1 in ((zs + 0.15, zs + 0.75), (zs + 0.85, zt - 0.85)):
        W.db.box(a + 0.14, b - 0.14, GW, GW + 0.02, z0, z1, DARK, "FTDLR")
    W.db.box(b - 0.16, b - 0.10, GW, GW + 0.07, zs + 0.95, zs + 1.02, WHITE, "FTDLR")      # knob / plate
    W.mb.box(a, b, 0.0, OFF + 0.04, zs - 0.04, zs + 0.01, CONC, "FTLR")                    # threshold


def back_door(W, sc, width, zs, zt):
    """ASSUMED white half-glazed back door"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, WHITE)
    W.db.box(a + 0.12, b - 0.12, GW, GW + 0.01, zt - 0.95, zt - 0.15, GLASS, "F")
    W.mb.box(a, b, 0.0, OFF + 0.04, zs - 0.04, zs + 0.01, CONC, "FTLR")


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, OFF + 0.02, OFF + 0.10, z0, z1, m, "FTLR")


def octagon(W, sc, zc, r=0.32):
    """octagonal attic window in the N gable (Street View NE oblique): glass, a white frame ring, cross muntins"""
    P = [(sc + r * math.cos(math.pi / 8 + k * math.pi / 4), zc + r * math.sin(math.pi / 8 + k * math.pi / 4))
         for k in range(8)]
    W.db.face([(s, OFF + 0.005, z) for s, z in P], (0, 1, 0), GLASS)
    R = r + 0.09
    Q = [(sc + R * math.cos(math.pi / 8 + k * math.pi / 4), zc + R * math.sin(math.pi / 8 + k * math.pi / 4))
         for k in range(8)]
    for k in range(8):
        k2 = (k + 1) % 8
        W.db.face([(P[k][0], OFF + 0.03, P[k][1]), (P[k2][0], OFF + 0.03, P[k2][1]), (Q[k2][0], OFF + 0.03, Q[k2][1]),
                   (Q[k][0], OFF + 0.03, Q[k][1])], (0, 1, 0), WHITE)
    W.db.box(sc - r, sc + r, OFF, OFF + 0.025, zc - 0.015, zc + 0.015, WHITE, "FTD")
    W.db.box(sc - 0.015, sc + 0.015, OFF, OFF + 0.025, zc - r, zc + r, WHITE, "FLR")


def brick_arch(W, sc, span, z_spring, band=0.11):
    """semicircular rowlock arch over the cross-gable ground window (Street View: a blind brick arch, crown 12.48)"""
    r0 = span / 2
    n = 10
    for k in range(n):
        t0, t1 = math.pi * k / n, math.pi * (k + 1) / n
        q = [(sc + r0 * math.cos(t0), z_spring + r0 * math.sin(t0)), (sc + r0 * math.cos(t1), z_spring + r0 * math.sin(t1)),
             (sc + (r0 + band) * math.cos(t1), z_spring + (r0 + band) * math.sin(t1)),
             (sc + (r0 + band) * math.cos(t0), z_spring + (r0 + band) * math.sin(t0))]
        W.db.face([(s, OFF + 0.018, z) for s, z in q], (0, 1, 0), BRICK)
        W.db.face([(q[0][0], OFF, q[0][1]), (q[1][0], OFF, q[1][1]), (q[1][0], OFF + 0.018, q[1][1]),
                   (q[0][0], OFF + 0.018, q[0][1])], (sc - (q[0][0] + q[1][0]) / 2, 0, z_spring - (q[0][1] + q[1][1]) / 2),
                  BRICK)


# ================================================================== E FRONT (Devonshire Rd, outward +u)
V_XGW = 157.54                  # cross-gable windows (head-on: glass 156.78-158.30 / 156.74-158.23)
V_DOOR = (160.40, 161.40)       # door leaf (head-on 160.33-161.34), surround 160.12-161.68
V_SUR = (160.12, 161.68)
V_NW = 163.62                   # N ground window (glass 162.95-164.36)
V_SQ = 160.77                   # small square 2nd-floor window (160.48-161.05)


def facade_e():
    w = Wall("E", (UF, VS), (UF, VN))                         # s = v - VS
    S = lambda v: v - VS
    # cross gable: shuttered ground window under a blind brick arch, window-boxed 2nd-floor window
    window(w, S(V_XGW), 1.48, *GR, shut=0.62)
    brick_arch(w, S(V_XGW), 1.74, 11.62)
    window(w, S(V_XGW), 1.45, UP[0], UP[1], box=True)
    # N part: shuttered ground window, small square window, the window-boxed window in the wall gable
    window(w, S(V_NW), 1.40, *GR, shut=0.60)
    window(w, S(V_SQ), 0.56, 13.40, 14.06, siding=True)
    window(w, S(WG["vc"]), 0.85, 13.25, 14.13, box=True, siding=True)
    # front door in a white pilaster surround (entablature 11.58-12.07; the hood is in ENTRY)
    a, b = S(V_DOOR[0]), S(V_DOOR[1])
    door(w, a, b, FF, GR[1])
    w.db.box(a, b, GW, GW + 0.05, GR[1] - 0.05, GR[1], WHITE, "FTD")
    sa, sb = S(V_SUR[0]), S(V_SUR[1])
    for x0, x1 in ((sa, a), (b, sb)):
        w.mb.box(x0, x1, OFF, OFF + 0.06, FF - 0.02, 12.07, WHITE, "FLR")
    w.mb.box(sa, sb, OFF, OFF + 0.06, GR[1], 12.07, WHITE, "FD")
    # skins: brick to 12.0 everywhere; brick above in the cross gable (to its rake underside); siding N of it
    L = w.L
    s0, s1 = -OFF, L + OFF
    skin(w, s0, s1, Z_BASE, Z_BT, BRICK)
    xg_und = lambda s: max(Z_EAVE, xg_top(VS + s) - RT - 0.06)
    skin(w, s0, S(XG["v1"]), Z_BT, xg_und, BRICK,
         breaks=[S(XG["v_ridge"]), S(XG["v_ridge"] + (XG["z_ridge"] - RT - 0.06 - Z_EAVE) / XG_PITCH)])
    # review fix: the wall-gable siding runs up into the rake slab (no brick wedge at the rake feet)
    wg_und = lambda s: max(Z_EAVE, WG_top(VS + s) - RT + 0.02) if WG["v0"] <= VS + s <= WG["v1"] else Z_EAVE
    _dk = (WG["zp"] - RT + 0.02 - Z_EAVE) / WG["k"]                  # where the skin top leaves the eave line
    wg_br = [S(WG["v0"]), S(WG["v1"]), S(WG["vc"]), S(WG["vc"] - _dk), S(WG["vc"] + _dk)]
    skin(w, S(XG["v1"]), s1, Z_BT, wg_und, SIDING, breaks=wg_br)
    lap(w, S(XG["v1"]) + 0.02, s1, Z_BT, wg_und)
    # white trim: frieze under the soffit N of the cross gable (broken by the wall gable), corner board, water table
    for va, vb in ((XG["v1"], WG["v0"] - 0.02), (WG["v1"] + 0.02, VN + OFF + 0.03)):
        w.db.box(S(va), S(vb), OFF, OFF + 0.035, Z_EAVE - 0.16, Z_EAVE, WHITE, "FDLR")
    w.db.box(S(VN) - 0.02, S(VN) + OFF + 0.03, OFF, OFF + 0.035, Z_BT, Z_EAVE - 0.16, WHITE, "FLR")
    w.db.box(S(XG["v1"]), s1 + 0.03, OFF, OFF + 0.04, Z_BT - 0.02, Z_BT + 0.07, WHITE, "FTDLR")
    downspout(w, S(VS) + 0.10, w.ground(S(VS) + 0.1) - 0.05, Z_EAVE + 0.10)
    downspout(w, S(VN) - 0.12, w.ground(S(VN) - 0.1) - 0.05, Z_EAVE - 0.02)
    # coach lantern on the brick N of the door (head-on: x 1193, z 10.9-11.3)
    sc = S(162.00)
    w.db.box(sc - 0.08, sc + 0.08, OFF + 0.08, OFF + 0.24, 10.95, 11.28, GLASS, "FTDLR")
    w.db.box(sc - 0.10, sc + 0.10, OFF + 0.06, OFF + 0.26, 11.28, 11.36, DARK, "FTDLR")
    w.db.box(sc - 0.06, sc + 0.06, OFF + 0.10, OFF + 0.22, 11.36, 11.44, DARK, "FTDLR")
    w.db.box(sc - 0.10, sc + 0.10, OFF + 0.06, OFF + 0.26, 10.89, 10.95, DARK, "FTDLR")
    w.db.box(sc - 0.03, sc + 0.03, OFF, OFF + 0.10, 11.10, 11.20, DARK, "FTDLR")
    # house number, vertical on the N pilaster (head-on: "1026" reading down the pilaster at z 11.0-11.3)
    sg = MB()
    pc = (b + sb) / 2
    sg.box(pc - 0.07, pc + 0.07, OFF + 0.06, OFF + 0.075, 10.86, 11.34, WHITE, "FTDLR")
    ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = w.M
    ob["text"] = "1\n0\n2\n6"
    ob["cm_collide"] = 0
    print("E grade S/N/door", round(w.ground(0.3), 2), round(w.ground(L - 0.3), 2), round(gz(UF + 1.5, 160.9), 2))
    emit(w, "E")


# ================================================================== N and S gables of the main block
def gable_und(u):
    return max(Z_EAVE, main_top(u) - RT - 0.06)


U_CL = (RIDGE_Z - RT - 0.06 - Z_EAVE) / SLOPE           # half-width where the rake underside meets the soffit
G_BR = (RIDGE_U - U_CL, RIDGE_U, RIDGE_U + U_CL)


def facade_n():
    w = Wall("N", (UF, VN), (UW, VN))                          # s = UF - u
    S = lambda u: UF - u
    octagon(w, S(130.20), 13.70)                              # NE oblique: E of the chimney, 2nd-floor level
    window(w, S(125.05), 0.85, *UP)                           # ASSUMED (W of the chimney, over the gap to the wing)
    window(w, S(125.05), 0.85, *GR)                           # ASSUMED
    s0, s1 = -OFF, w.L + OFF
    skin(w, s0, s1, Z_BASE, lambda s: gable_und(UF - s), BRICK, breaks=[S(u) for u in G_BR])
    emit(w, "N")


def facade_s():
    w = Wall("S", (UW, VS), (UF, VS))                          # s = u - UW
    S = lambda u: u - UW
    window(w, S(129.65), 0.80, *UP)                           # SE oblique: between the chimney and the front
    window(w, S(129.65), 1.00, *GR)                           # ASSUMED (under the shrubs)
    window(w, S(125.20), 0.80, *UP)                           # ASSUMED (W of the chimney)
    window(w, S(125.20), 1.00, *GR)                           # ASSUMED
    s0, s1 = -OFF, w.L + OFF
    skin(w, s0, s1, Z_BASE, lambda s: gable_und(UW + s), BRICK, breaks=[S(u) for u in G_BR])
    downspout(w, 0.15, w.ground(0.15) - 0.05, Z_EAVE - 0.02)   # back corner
    emit(w, "S")


# ================================================================== main block W (back), S of the rear wing
def facade_w_main():
    w = Wall("W_Main", (UW, RW["v0"]), (UW, VS))              # s = RW_v0 - v
    S = lambda v: RW["v0"] - v
    zd = gz(UW - 0.8, 159.75) + 0.20
    back_door(w, S(159.75), 0.90, zd, zd + 2.05)              # ASSUMED, under the canopy
    window(w, S(156.80), 1.00, *GR)                           # ASSUMED
    window(w, S(156.80), 0.90, *UP)                           # ASSUMED
    window(w, S(159.75), 0.90, *UP)                           # ASSUMED
    skin(w, 0.0, w.L + OFF, Z_BASE, Z_EAVE, BRICK)
    emit(w, "W")
    return zd


# ================================================================== rear (W) two-storey wing
R_SOF_S = rear_roof_z(RW["v0"]) - 0.14                    # S eave soffit at the wall
z_rear_und = lambda v: (zw_s - 0.12 + (REAR["z_r"] - 0.42 - zw_s + 0.12) * (v - RW["v0"]) / (REAR["v_r"] - RW["v0"])
                        if v <= REAR["v_r"] else
                        REAR["z_r"] - 0.42 + (zw_n - 0.12 - REAR["z_r"] + 0.42) * (v - REAR["v_r"]) / (RW["v1"] - REAR["v_r"]))
Z_RN_SOF = REAR["z_n"] - 0.14                              # N eave soffit (11.61)


def facade_rear():
    # S face (along the canopy's S leg; ASSUMED: two windows a floor)
    w = Wall("Rear_S", (RW["u0"], RW["v0"]), (UW, RW["v0"]))  # s = u - RW_u0
    S = lambda u: u - RW["u0"]
    for u in (119.10, 121.40):
        window(w, S(u), 0.90, *GR)
        window(w, S(u), 0.85, 13.25, 13.98)
    skin(w, -OFF, w.L, Z_BASE, R_SOF_S, BRICK)
    emit(w, "S")
    # W end (asymmetric gable; ASSUMED: one window a floor under the ridge side)
    w = Wall("Rear_W", (RW["u0"], RW["v1"]), (RW["u0"], RW["v0"]))   # s = RW_v1 - v
    S = lambda v: RW["v1"] - v
    window(w, S(163.40), 0.90, *GR)
    window(w, S(163.40), 0.85, 13.25, 14.05)
    window(w, S(166.70), 0.80, *GR)
    skin(w, -OFF, w.L + OFF, Z_BASE, lambda s: z_rear_und(RW["v1"] - s) - 0.02, BRICK, breaks=[S(REAR["v_r"])])
    downspout(w, 0.12, w.ground(0.12) - 0.05, Z_RN_SOF)
    emit(w, "W")
    # N face (one storey under the catslide; ASSUMED two windows)
    w = Wall("Rear_N", (UW + 0.05, RW["v1"]), (RW["u0"], RW["v1"]))  # s = UW + 0.05 - u
    S = lambda u: UW + 0.05 - u
    for u in (119.40, 122.00):
        window(w, S(u), 0.85, GR[0], 11.40)
    skin(w, 0.0, w.L + OFF, Z_BASE, Z_RN_SOF, BRICK)
    emit(w, "N")
    # E face N of the main block (into the gap beside the N wing; ASSUMED one window)
    w = Wall("Rear_E", (UW + 0.05, VN), (UW + 0.05, RW["v1"]))       # s = v - VN
    S = lambda v: v - VN
    window(w, S(167.05), 0.80, GR[0], 11.40)
    skin(w, -0.05, w.L + OFF, Z_BASE, lambda s: z_rear_und(VN + s) - 0.02, BRICK)
    emit(w, "E")


# ================================================================== one-storey N wing (white siding)
Z_WSOF = WING["z_e"] - 0.02


def facade_wing():
    w = Wall("Wing_E", (WW["u1"], VN), (WW["u1"], WW["v1"]))         # s = v - VN
    S = lambda v: v - VN
    window(w, S(167.45), 1.05, 10.25, 11.35, siding=True)            # NE oblique / head-on: no shutters
    skin(w, 0.0, w.L + OFF, Z_BASE, Z_WSOF, SIDING)
    lap(w, 0.02, w.L + OFF, w.ground(1.5) - 0.05, Z_WSOF)
    w.db.box(w.L - 0.02, w.L + OFF + 0.03, OFF, OFF + 0.035, Z_BASE, Z_WSOF, WHITE, "FLR")    # corner board
    emit(w, "E")
    w = Wall("Wing_N", (WW["u1"], WW["v1"]), (WW["u0"], WW["v1"]))  # s = u1 - u
    S = lambda u: WW["u1"] - u
    window(w, S(129.90), 0.80, 10.30, 11.30, siding=True)            # NE oblique
    skin(w, -OFF, w.L + OFF, Z_BASE, Z_WSOF, SIDING)
    lap(w, -OFF, w.L + OFF, w.ground(1.5) - 0.05, Z_WSOF)
    w.db.box(-OFF - 0.03, 0.02, OFF, OFF + 0.035, Z_BASE, Z_WSOF, WHITE, "FLR")
    downspout(w, 0.12, w.ground(0.12) - 0.05, Z_WSOF)
    emit(w, "N")
    w = Wall("Wing_W", (WW["u0"], WW["v1"]), (WW["u0"], VN))         # s = v1 - v
    S = lambda v: WW["v1"] - v
    window(w, S(167.50), 0.80, 10.30, 11.30, siding=True)            # ASSUMED
    skin(w, -OFF, w.L, Z_BASE, Z_WSOF, SIDING)
    lap(w, -OFF, w.L, w.ground(1.5) - 0.05, Z_WSOF)
    emit(w, "W")


facade_e()
facade_n()
facade_s()
Z_BACKDOOR = facade_w_main()
facade_rear()
facade_wing()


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


def gprism(mb, top_pts, t, a0, a1, axis, m_top, m_bot, m_cap0, m_cap1):
    """slab of vertical thickness t under the polyline top_pts [(s, z), ...] (s = v for axis 'u', u for axis 'v'),
    extruded along `axis` from a0 to a1. Top faces m_top, underside m_bot, end caps m_cap0 (at a0) / m_cap1 (at a1)."""
    P = (lambda a, s, z: (a, s, z)) if axis == "u" else (lambda a, s, z: (s, a, z))
    ax = (1, 0, 0) if axis == "u" else (0, 1, 0)
    up = lambda s0, z0, s1, z1: (-(z1 - z0), s1 - s0)         # 2D normal (s, z) of the top segment, pointing up
    poly = list(top_pts) + [(s, z - t) for s, z in reversed(top_pts)]
    for k in range(len(top_pts) - 1):
        (s0, z0), (s1, z1) = top_pts[k], top_pts[k + 1]
        ns, nzz = up(s0, z0, s1, z1)
        if nzz < 0:
            ns, nzz = -ns, -nzz
        n3 = (0, ns, nzz) if axis == "u" else (ns, 0, nzz)
        fxyz(mb, [P(a0, s0, z0), P(a0, s1, z1), P(a1, s1, z1), P(a1, s0, z0)], n3, m_top)
        n3b = (0, -ns, -nzz) if axis == "u" else (-ns, 0, -nzz)
        fxyz(mb, [P(a0, s0, z0 - t), P(a0, s1, z1 - t), P(a1, s1, z1 - t), P(a1, s0, z0 - t)], n3b, m_bot)
    for s, z, sg in ((top_pts[0][0], top_pts[0][1], -1), (top_pts[-1][0], top_pts[-1][1], 1)):     # end edges
        n3 = (0, sg, 0) if axis == "u" else (sg, 0, 0)
        fxyz(mb, [P(a0, s, z - t), P(a1, s, z - t), P(a1, s, z), P(a0, s, z)], n3, m_bot)
    fxyz(mb, [P(a0, s, z) for s, z in poly], tuple(-c for c in ax), m_cap0)
    fxyz(mb, [P(a1, s, z) for s, z in poly], ax, m_cap1)


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roofs (collide), roof detail

# ================================================================== ENTRY: front stoop, gabled door hood
U_SKIN = UF + OFF
g_door = gz(UF + 1.6, 160.9)
Z_STOOP = FF - 0.03
gbox(ent, U_SKIN, UF + 1.15, 159.98, 161.82, g_door - 0.30, Z_STOOP, CONC, "SNET")                  # landing
gbox(ent, UF + 1.15, UF + 1.45, 160.13, 161.67, g_door - 0.30, (Z_STOOP + g_door) / 2, CONC, "SNET")  # step
# hood (head-on: a small gabled pediment v ~160.0-161.8, cornice at 12.07, peak 12.89; white tympanum, black shingle)
HV0, HV1, HVC, HU1 = 159.97, 161.83, 160.90, UF + 0.62
gbox(ent_d, U_SKIN, HU1, HV0 + 0.04, HV1 - 0.04, 12.07, 12.19, WHITE, "SNETD")                       # cornice
fxyz(ent_d, [(HU1 - 0.04, HV0 + 0.10, 12.19), (HU1 - 0.04, HV1 - 0.10, 12.19), (HU1 - 0.04, HVC, 12.72)], (1, 0, 0),
     WHITE)                                                                                         # tympanum
gprism(ent, [(HV0, 12.24), (HVC, 12.89), (HV1, 12.24)], 0.10, U_SKIN, HU1 + 0.04, "u", SHINGLE, WHITE, WHITE, WHITE)
print("STOOP grade", round(g_door, 2), "top", Z_STOOP)

# ================================================================== back canopy posts and step (ASSUMED)
for (u, v) in ((CAN_W["u0"] + 0.08, CAN_W["v0"] + 0.08), (CAN_W["u0"] + 0.08, CAN_S["v0"] + 0.08),
               (CAN_S["u0"] + 0.10, CAN_S["v0"] + 0.08), (120.0, CAN_S["v0"] + 0.08)):
    g = gz(u, v)
    zt = CAN_W["z_out"] - 0.15 if u > CAN_S["u1"] - 0.5 else CAN_S["z_out"] - 0.15
    gbox(ent, u - 0.05, u + 0.05, v - 0.05, v + 0.05, g - 0.05, zt + 0.02, WHITE, "SNEW")
gbox(ent_d, CAN_W["u0"] - 0.03, CAN_W["u0"], CAN_W["v0"], CAN_S["v0"], CAN_W["z_out"] - 0.20, CAN_W["z_out"] + 0.01,
     WHITE, "SNWT")
gbox(ent_d, CAN_S["u0"], CAN_W["u0"], CAN_S["v0"] - 0.03, CAN_S["v0"], CAN_S["z_out"] - 0.20, CAN_S["z_out"] + 0.01,
     WHITE, "SNEWT")
g_back = gz(UW - 0.8, 159.75)
gbox(ent, UW - 0.95, UW, 159.15, 160.35, g_back - 0.25, Z_BACKDOOR - 0.03, CONC, "SNWT")

# ================================================================== ROOFS
# chimney caps: a corbelled brick course and a concrete cap with flue tiles (Street View: two flues on the N stack, one
# pot on the S stack). Review fix: the cap sits ON the stack (z1..z1+0.06), so its top no longer z-fights the massing top.
for ch, nflue in ((MS["CHIM_S"], 1), (MS["CHIM_N"], 2)):
    u0, u1, v0, v1, z1 = ch["u0"], ch["u1"], ch["v0"], ch["v1"], ch["z1"]
    gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.40, z1 - 0.28, BRICK, "SNEWTD")
    gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, z1, z1 + 0.06, CONC, "SNEWT")
    vc = (v0 + v1) / 2
    for k in range(nflue):
        uc = u0 + (u1 - u0) * (k + 1) / (nflue + 1)
        gbox(rd, uc - 0.12, uc + 0.12, vc - 0.12, vc + 0.12, z1 + 0.06, z1 + 0.22, CONC, "SNEWT")

# main gable rakes: 0.2 m shingle slabs out to the lidar verges (v 154.75 / 166.20) with white rake boards; the S one
# stops at the cross gable's front rake (u 131.95), the N one runs out to the front eave
for va, vb, cap_out, u_end in ((ROOF["v0"], VS, 0, UF + 0.20), (VN, ROOF["v1"], 1, ROOF["u1"])):
    pts = [(ROOF["u0"], Z_EAVE), (RIDGE_U, RIDGE_Z), (u_end, main_top(u_end))]
    gprism(rf, pts, RT, va, vb, "v", SHINGLE, WHITE, WHITE if cap_out == 0 else BRICK, WHITE if cap_out else BRICK)
# cross-gable front rake (0.2 m over the brick gable face) and the wall gable's rakes / overhang
v_a, v_b = ROOF["v0"], XG["v1"] + 0.10
gprism(rf, [(v_a, xg_top(v_a)), (XG["v_ridge"], XG["z_ridge"]), (v_b, xg_top(v_b))], RT, UF - 0.02, UF + 0.20, "u",
       SHINGLE, WHITE, WHITE, WHITE)
v_a, v_b = WG["v0"] - 0.13, WG["v1"] + 0.13
gprism(rf, [(v_a, WG_top(v_a)), (WG["vc"], WG["zp"]), (v_b, WG_top(v_b))], RT, UF - 0.02, UF + 0.20, "u",
       SHINGLE, WHITE, WHITE, WHITE)


def eave(u_e, z_e, v0, v1, sgn, gutter=True):
    """white fascia at an eave edge running along v (sgn = outward u direction) and a K-style gutter"""
    a, b = sorted((u_e, u_e + sgn * 0.03))
    gbox(rd, a, b, v0, v1, z_e - 0.16, z_e + 0.01, WHITE, "SNEWD")
    if gutter:
        a, b = sorted((u_e + sgn * 0.03, u_e + sgn * 0.15))
        gbox(rd, a, b, v0, v1, z_e - 0.15, z_e - 0.01, WHITE, "SNEWTD")


def eave_v(v_e, z_e, u0, u1, sgn, gutter=True):
    """same for an eave edge running along u (sgn = outward v direction)"""
    a, b = sorted((v_e, v_e + sgn * 0.03))
    gbox(rd, u0, u1, a, b, z_e - 0.16, z_e + 0.01, WHITE, "SNEWD")
    if gutter:
        a, b = sorted((v_e + sgn * 0.03, v_e + sgn * 0.15))
        gbox(rd, u0, u1, a, b, z_e - 0.15, z_e - 0.01, WHITE, "SNEWTD")


eave(ROOF["u1"], Z_EAVE, XG["v1"] + 0.10, WG["v0"] - 0.13, 1)          # front, between the gables
eave(ROOF["u1"], Z_EAVE, WG["v1"] + 0.13, ROOF["v1"], 1)
eave(ROOF["u0"], Z_EAVE, ROOF["v0"], REAR["v_s"], -1)                   # back, S of the rear wing
eave(ROOF["u0"], Z_EAVE, 165.40, ROOF["v1"], -1, gutter=False)          # back NW corner over the catslide
eave_v(REAR["v_s"], REAR["z_s"], REAR["u0"], ROOF["u0"], -1)            # rear wing S eave
eave_v(REAR["v_n"], REAR["z_n"], REAR["u0"], REAR["u1"], 1)             # rear wing N (catslide) eave
eave(WING["u1"], WING["z_e"], VN, WING["v1"], 1)                        # N wing E / W eaves
eave(WING["u0"], WING["z_e"], VN, WING["v1"], -1)
# rake boards on the rear wing's W gable (asymmetric) and the N wing's N gable (the massing caps)
rpts = [(REAR["v_s"], REAR["z_s"] + 0.02), (REAR["v_r"], REAR["z_r"] + 0.02), (REAR["v_n"], REAR["z_n"] + 0.02)]
gprism(rd, rpts, 0.20, REAR["u0"] - 0.03, REAR["u0"], "u", WHITE, WHITE, WHITE, WHITE)
wpts = [(WING["u0"], WING["z_e"] + 0.02), (WING["u_r"], WING["z_r"] + 0.02), (WING["u1"], WING["z_e"] + 0.02)]
gprism(rd, wpts, 0.20, WING["v1"], WING["v1"] + 0.03, "v", WHITE, WHITE, WHITE, WHITE)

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
print("back door", round(Z_BACKDOOR, 2), "rear S soffit", round(R_SOF_S, 2), "Z_BASE", round(Z_BASE, 2))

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
