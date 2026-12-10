# 1016 Devonshire Road (CMU; OSM way/544174660): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1016.blend \
#       --python blender/reference/devonshire_1016/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1016_MASSING; no verify / save), 2. rebuilds every other child collection
# of DEVONSHIRE_1016 (FACADE_E / N / S / W, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a skin (brick or white lap siding) OFF proud of its massing face, with the openings recessed back to
# the glass, so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2023, pano 1wc_m4cRlclaZUnocZJ81w (40.4467691,-79.943823; fitted world ~(142.7, 195.5)), heading 270:
#     the E front head-on. Widths scaled from the S wing's siding (v 189.50-195.85 = 298 px at 50y) and the north
#     block front (v 195.8-203.15 = 452 px); heights from the S wing eave (14.42).
#   Street View Sep 2023, pano iXpqAYIyeWvDyfsk4i16Nw (40.4468604,-79.9438264; fitted ~(146.2, 206.2)), heading 235-240:
#     the NE corner, front quoins and the N wall: the FRONT DOOR is on the N wall (white door, white pilasters and a
#     pointed pediment, lantern E of it, two concrete steps; the walk from the street steps runs to it), with a
#     shuttered window either side and three shuttered windows upstairs.
#   Street View Sep 2023, pano BFR7Jaqn-nftC1xxLv6EtQ (40.4466785,-79.9438183; fitted ~(141.4, 188.3)), heading 295-300:
#     the SE oblique: the S wing's garrison overhang over the recessed garage, the side door + small 6-light window +
#     narrow 2nd-floor window on the north block's S wall E of the wing, the S-facing dormer.
#   Google Maps 3D from the W / SW: the back entry is an enclosed light-coloured room with a W window (not an open porch).
#   Not seen (ASSUMED, marked below): the S wing's S and W windows, the back entry's door, the north block's W windows.
# Frames: G = building grid (massing.py): u east (toward the street), v north, TH = +0.9 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1016", "DEVONSHIRE_1016"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
NB, NBW, SR, SWW = MS["NB"], MS["NBW"], MS["SW_"], MS["SWW"]
CHIM, BACK, DORM = MS["CHIM"], MS["BACK"], MS["DORM"]
Z_FLOOR2, GAR_U, FASCIA = MS["Z_FLOOR2"], MS["GAR_U"], MS["FASCIA"]
Z_BASE = MS["z_base"]
V_EAVE_N = MS["v_eave_n"]                           # S wing W / E eaves end here (195.61)
DEM = MS["dem"]

UW, UE, VS, VN = NBW["u0"], NBW["u1"], NBW["v0"], NBW["v1"]          # north block walls 121.35 / 131.15 / 195.80 / 203.15
SU0, SU1, SV0, SV1 = SWW["u0"], SWW["u1"], SWW["v0"], SWW["v1"]      # S wing walls 120.50 / 128.12 / 189.50 / 195.85
N_SOF = NB["ze"] - FASCIA                                            # 14.20 north block soffit
S_SOF = SR["ze"] - FASCIA                                            # 14.24 S wing soffit

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
SV1F = VS - OFF                 # S wing front skins stop at the north block's S skin (v 195.70)
GR = (10.15, 11.53)             # north block ground windows, sill / head (NE pano, 30y: 1.38 m tall)
GRW = (10.15, 11.20)            # S wing ground windows (ASSUMED; under the 11.40 floor line)
UP = (12.59, 13.95)             # north block 2nd-floor windows
UPS = (12.70, 14.00)            # S wing 2nd-floor windows (head-on: 12.76 / 14.04)
WIN_W = 0.86                    # 6/6 double-hung width (head-on: 0.81-0.85 glass + sash)
SHUT = 0.42                     # black louvred shutters (head-on: 0.45 m incl. the gap)
Z_GAR = 11.12                   # garage door head (head-on 20y: 2.0 m doors)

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


# ------------------------------------------------------------------ materials (shared names / colours; 8 in all with massing.py's MAT_RoofMembraneDark)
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


mat(WHITE, (0.86, 0.86, 0.83), 0.7)                       # sashes, door surrounds, fascias, gutters (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(DARK, (0.15, 0.16, 0.17), 0.5)                        # black shutters, the dark garage doors, lanterns
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # steps, chimney cap and flue (shared)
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


def lap(W, s0, s1, z0, z1, exp=0.20, margin=0.07):
    """white lap-siding shadow lines (Street View: ~0.2 m exposure), broken at the openings"""
    z = z0 + exp
    while z < z1 - 0.04:
        ss = [s0 + 0.02 * k for k in range(int((s1 - s0) / 0.02) + 1)]
        segs, cur = [], None
        for s in ss:
            ok = not any(h[0] - margin < s < h[1] + margin and h[2] - margin < z < h[3] + margin for h in W.holes)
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
def sash66(W, a, b, za, zh, d0=GW, lites=(3, 2)):
    """white 6-over-6 double-hung (Street View: all front / N windows): sash frames, meeting rail and muntins"""
    d1 = d0 + 0.05
    fw = 0.06
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    zm = (za + zh) / 2
    W.db.box(a + fw, b - fw, d0, d1 + 0.01, zm - 0.03, zm + 0.03, WHITE, "FTD")
    nx, ny = lites
    mw = 0.018
    for k in range(1, nx):
        x = a + fw + (b - a - 2 * fw) * k / nx
        W.db.box(x - mw, x + mw, d0, d0 + 0.03, za + fw, zh - fw, WHITE, "FLR")
    for (z0, z1) in ((za + fw, zm - 0.03), (zm + 0.03, zh - fw)):
        for k in range(1, ny):
            z = z0 + (z1 - z0) * k / ny
            W.db.box(a + fw, b - fw, d0, d0 + 0.03, z - mw, z + mw, WHITE, "FTD")


def shutters(W, a, b, za, zh, sw=SHUT):
    """black louvred shutters either side (Street View: full sash height); panel + stiles + mid rail"""
    for x0, x1 in ((a - 0.04 - sw, a - 0.04), (b + 0.04, b + 0.04 + sw)):
        W.db.box(x0, x1, OFF, OFF + 0.03, za - 0.03, zh + 0.03, DARK, "FTDLR")
        zz = (za + zh) / 2
        W.db.box(x0 + 0.04, x1 - 0.04, OFF + 0.03, OFF + 0.045, zz - 0.04, zz + 0.04, DARK, "FTD")
        for xs in (x0, x1 - 0.05):
            W.db.box(xs, xs + 0.05, OFF + 0.03, OFF + 0.045, za - 0.03, zh + 0.03, DARK, "FLR")


def window(W, sc, width, za, zh, shut=True, siding=False, lites=(3, 2)):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash66(W, a, b, za, zh, lites=lites)
    if siding:                                                                                    # white casing
        W.db.box(a - 0.09, b + 0.09, OFF, OFF + 0.025, zh, zh + 0.09, WHITE, "FTLR")
        W.db.box(a - 0.09, a, OFF, OFF + 0.025, za - 0.03, zh, WHITE, "FL")
        W.db.box(b, b + 0.09, OFF, OFF + 0.025, za - 0.03, zh, WHITE, "FR")
        W.mb.box(a - 0.11, b + 0.11, GW, OFF + 0.05, za - 0.07, za, WHITE, "FTDLR")             # sill
    else:
        W.mb.box(a - 0.05, b + 0.05, GW, OFF + 0.06, za - 0.10, za, BRICK, "FTDLR")             # rowlock sill
        W.db.box(a - 0.02, b + 0.02, OFF, OFF + 0.02, zh, zh + 0.07, WHITE, "FTLR")             # white head trim
    if shut:
        shutters(W, a, b, za, zh)


def door(W, a, b, zs, zt, leaf=WHITE, glass_top=0.0, storm=False):
    """panelled door leaf; `storm`: a white storm door with a big glass panel (the side door)"""
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, leaf)
    if storm:
        W.db.box(a + 0.10, b - 0.10, GW, GW + 0.01, zs + 0.85, zt - 0.12, GLASS, "F")
        W.db.box(a + 0.10, b - 0.10, GW, GW + 0.02, zs + 0.12, zs + 0.75, leaf, "FTDLR")
    else:
        for z0, z1 in ((zs + 0.15, zs + 0.85), (zs + 0.95, zt - 0.15)):
            for x0, x1 in ((a + 0.12, (a + b) / 2 - 0.05), ((a + b) / 2 + 0.05, b - 0.12)):
                W.db.box(x0, x1, GW, GW + 0.02, z0, z1, leaf, "FTDLR")
    W.db.box(b - 0.16, b - 0.10, GW, GW + 0.07, zs + 0.95, zs + 1.02, DARK, "FTDLR")      # knob / plate
    W.mb.box(a, b, 0.0, OFF + 0.04, zs - 0.04, zs + 0.01, CONC, "FTLR")                    # threshold


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, OFF + 0.02, OFF + 0.10, z0, z1, m, "FTLR")


def lantern(W, sc, zc):
    """black coach lantern on a wall plate (Street View: beside the N door and the side door)"""
    W.db.box(sc - 0.07, sc + 0.07, OFF + 0.08, OFF + 0.22, zc - 0.15, zc + 0.15, GLASS, "FTDLR")
    W.db.box(sc - 0.09, sc + 0.09, OFF + 0.06, OFF + 0.24, zc + 0.15, zc + 0.22, DARK, "FTDLR")
    W.db.box(sc - 0.09, sc + 0.09, OFF + 0.06, OFF + 0.24, zc - 0.21, zc - 0.15, DARK, "FTDLR")
    W.db.box(sc - 0.03, sc + 0.03, OFF, OFF + 0.08, zc - 0.05, zc + 0.05, DARK, "FTDLR")


def quoins(W, s_corner, sgn, z0, z1, first_long=True):
    """raised brick quoins at a corner (Street View: alternating long / short blocks up both front corners, ~0.33 m
    courses with sunk joints). s_corner = corner position on this wall (the skin's end), sgn = +1 if the wall runs
    from the corner toward +s."""
    k, z = 0, z0
    while z + 0.25 < z1:
        ln = 0.58 if (k % 2 == 0) == first_long else 0.36
        a, b = sorted((s_corner, s_corner + sgn * ln))
        W.db.box(a, b, OFF, OFF + 0.03, z, z + 0.28, BRICK, "FTDLR")
        z += 0.335
        k += 1


def garage_door(W, a, b, z0, z1, depth=0.06):
    """dark panelled sectional garage door (Street View head-on: 4 rows of raised panels), recessed in the brick"""
    W.holes.append((a, b, z0, z1, "stepped"))
    W.mb.rect_w(a, b, z0, z1, OFF - depth, 1, DARK)
    W.mb.box(a, b, OFF - depth, OFF, z1 - 0.01, z1, BRICK, "D")                             # soffit of the opening
    nr, nc = 4, 5
    ph, pw = (z1 - z0) / nr, (b - a) / nc
    for r in range(nr):
        for c in range(nc):
            W.db.box(a + c * pw + 0.06, a + (c + 1) * pw - 0.06, OFF - depth, OFF - depth + 0.02,
                     z0 + r * ph + 0.07, z0 + (r + 1) * ph - 0.07, DARK, "FTDLR")
    for r in range(1, nr):                  # section joints: dark groove strip (export pass: was MAT_Glass, lit at night)
        W.db.box(a, b, OFF - depth, OFF - depth + 0.005, z0 + r * ph - 0.01, z0 + r * ph + 0.01, DARK, "F")


# ================================================================== north block E front (Devonshire Rd, outward +u)
V_FW = (198.07, 200.88)          # the two window bays (head-on: S window glass 197.65-198.49; N mirrored about 199.475)


def facade_e():
    w = Wall("E", (UE, VS), (UE, VN))                          # s = v - VS
    S = lambda v: v - VS
    for v in V_FW:
        window(w, S(v), WIN_W, *GR)
        window(w, S(v), WIN_W, *UP)
    s0, s1 = -OFF, w.L + OFF
    skin(w, s0, s1, Z_BASE, N_SOF, BRICK)
    zq = w.ground(0.3) - 0.05
    quoins(w, s0, 1, zq, N_SOF - 0.05, True)                  # SE corner
    quoins(w, s1, -1, zq, N_SOF - 0.05, True)                 # NE corner
    print("E grade S/N", round(w.ground(0.3), 2), round(w.ground(w.L - 0.3), 2))
    emit(w, "E")


# ================================================================== north block N wall (the front door, outward +v)
U_NWIN = (129.90, 124.20)        # NE pano 30y: shuttered windows either side of the door, three upstairs
U_NDOOR = 126.80
NDOOR_W = 0.92


def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))                          # s = UE - u
    S = lambda u: UE - u
    g = gz(U_NDOOR, VN + 1.2)
    zs = max(9.47, g + 0.30)                                  # NE pano: door sill ~9.47, two steps up from the walk
    for u in U_NWIN:
        window(w, S(u), WIN_W, *GR)
        window(w, S(u), WIN_W, *UP)
    window(w, S(U_NDOOR), WIN_W, *UP)
    a, b = S(U_NDOOR) - NDOOR_W / 2, S(U_NDOOR) + NDOOR_W / 2
    zt = zs + 2.08
    door(w, a, b, zs, zt)
    # white pilaster surround with an entablature and a pointed pediment (NE pano zoom)
    pa, pb = a - 0.20, b + 0.20
    for x0, x1 in ((pa, a), (b, pb)):
        w.mb.box(x0, x1, OFF, OFF + 0.07, zs - 0.02, zt + 0.22, WHITE, "FLR")
    w.mb.box(pa - 0.05, pb + 0.05, OFF, OFF + 0.10, zt + 0.22, zt + 0.34, WHITE, "FTDLR")
    w.mb.box(a, b, OFF, OFF + 0.05, zt, zt + 0.22, WHITE, "F")
    pc, zp = (pa + pb) / 2, zt + 0.34
    for wf, sg in ((OFF + 0.10, 1),):
        w.db.face([(pa - 0.05, wf, zp), (pb + 0.05, wf, zp), (pc, wf, zp + 0.42)], (0, sg, 0), WHITE)
    for (x0, z0), (x1, z1) in (((pa - 0.05, zp), (pc, zp + 0.42)), ((pc, zp + 0.42), (pb + 0.05, zp))):
        w.db.face([(x0, OFF, z0), (x1, OFF, z1), (x1, OFF + 0.10, z1), (x0, OFF + 0.10, z0)],
                  (-(z1 - z0), 0, x1 - x0) if x1 > x0 else (z1 - z0, 0, x0 - x1), WHITE)
    lantern(w, a - 0.45, zs + 1.75)                           # E of the door (NE pano: lantern left of the door)
    s0, s1 = -OFF, w.L + OFF
    skin(w, s0, s1, Z_BASE, N_SOF, BRICK)
    zq = w.ground(0.3) - 0.05
    quoins(w, s0, 1, zq, N_SOF - 0.05, False)                 # NE corner (other face of the E-front quoins)
    quoins(w, s1, -1, zq, N_SOF - 0.05, False)                # NW corner
    downspout(w, w.L - 0.12, w.ground(w.L - 0.12) - 0.05, N_SOF)   # ASSUMED (NW corner)
    print("N door sill", round(zs, 2), "walk grade", round(g, 2))
    emit(w, "N")
    return zs, g


# ================================================================== north block S wall E of the wing (outward -v)
def facade_s_nb():
    w = Wall("S_NB", (GAR_U, VS), (UE, VS))                    # s = u - GAR_U
    S = lambda u: u - GAR_U
    zs = gz(127.95, VS - 1.0) + 0.12
    door(w, S(127.57), S(128.37), zs, zs + 2.03, storm=True)  # SE oblique: white storm door at the inside corner
    window(w, S(130.07), 0.76, 10.55, 11.53, shut=False, lites=(3, 1))      # small 6-light window (SE oblique)
    window(w, S(128.92), 0.62, UP[0] + 0.1, UP[1], shut=False, lites=(2, 2))  # narrow 2nd-floor window (SE oblique)
    lantern(w, S(128.62), 11.55)
    skin(w, OFF, S(SU1) + OFF, Z_BASE, Z_FLOOR2, BRICK)                       # under the wing's overhang
    skin(w, S(SU1) + OFF, w.L + OFF, Z_BASE, N_SOF, BRICK)
    zq = w.ground(w.L - 0.3) - 0.05
    quoins(w, w.L + OFF, -1, zq, N_SOF - 0.05, False)          # SE corner (other face)
    downspout(w, w.L - 0.15, w.ground(w.L - 0.15) - 0.05, N_SOF)   # SE oblique / head-on: white downspout at the corner
    emit(w, "S")


# ================================================================== north block W wall (back, outward -u)
def facade_w_nb():
    w = Wall("W_NB", (UW, VN), (UW, VS))                       # s = VN - v
    S = lambda v: VN - v
    window(w, S(201.60), WIN_W, *UP)                           # Google 3D from W: one window each side of the chimney
    window(w, S(197.20), WIN_W, *UP)
    window(w, S(201.60), WIN_W, *GR)                           # ASSUMED
    sc0, sc1 = S(CHIM["v1"]), S(CHIM["v0"])                   # chimney (massing brick) hides the wall behind it
    sb0, sb1 = S(BACK["v1"]), w.L
    skin(w, -OFF, sc0, Z_BASE, N_SOF, BRICK)
    quoins(w, -OFF, 1, w.ground(0.3) - 0.05, N_SOF - 0.05, True)                # NW corner (other face)
    skin(w, sc1, sb0, Z_BASE, N_SOF, BRICK)
    skin(w, sb0, sb1 + OFF, BACK["z1"], N_SOF, BRICK)          # above the back entry
    emit(w, "W")


# ================================================================== S wing (garage ground floor recessed under a garrison overhang)
V_GAR = ((190.40, 192.72), (193.24, 195.56))     # head-on: two ~2.3 m doors split by a 0.5 m brick pier
V_SW = (191.33, 194.00)                           # upper windows (head-on: 190.93-191.74; the N one mirrored)


def facade_wing():
    # E upper (siding) over the overhang
    w = Wall("Wing_E", (SU1, SV0), (SU1, SV1))                 # s = v - SV0
    S = lambda v: v - SV0
    for v in V_SW:
        window(w, S(v), 0.82, *UPS, siding=True)
    s1 = S(SV1F)
    skin(w, -OFF, s1, Z_FLOOR2, S_SOF, SIDING)
    lap(w, -OFF + 0.02, s1, Z_FLOOR2, S_SOF)
    w.db.box(-OFF - 0.03, 0.02, OFF, OFF + 0.035, Z_FLOOR2 - 0.24, S_SOF, WHITE, "FLR")      # SE corner board
    w.db.box(-OFF - 0.03, s1, OFF, OFF + 0.05, Z_FLOOR2 - 0.24, Z_FLOOR2 + 0.02, WHITE, "FTDLR")  # overhang fascia
    # house number on the lowest siding course near the N end (head-on 20y: "1016", black numerals)
    sg = MB()
    sg.box(S(194.93), S(195.43), OFF + 0.015, OFF + 0.03, Z_FLOOR2 + 0.05, Z_FLOOR2 + 0.20, SIDING, "FTDLR")
    ob = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = w.M
    ob["text"] = "1016"
    ob["cm_collide"] = 0
    emit(w, "E")
    # E ground (brick, garage doors), recessed to GAR_U
    w = Wall("Wing_GE", (GAR_U, SV0), (GAR_U, VS))             # s = v - SV0
    gg = gz(129.0, 192.9)
    for va, vb in V_GAR:
        garage_door(w, S(va), S(vb), gg - 0.03, Z_GAR)
    skin(w, -OFF, S(VS) - OFF, Z_BASE, Z_FLOOR2, BRICK)
    emit(w, "E")
    print("garage grade", round(gg, 2))
    # S face: brick ground, siding upper. Export pass (review): the SE pano (heading 300) shows the upper siding plain,
    # so no upper window; the ground-floor window stays ASSUMED (hidden by the shrub in every view)
    w = Wall("Wing_S", (SU0, SV0), (SU1, SV0))                 # s = u - SU0
    S2 = lambda u: u - SU0
    window(w, S2(124.30), 0.82, *GRW)
    skin(w, -OFF, S2(GAR_U) + OFF, Z_BASE, Z_FLOOR2, BRICK)
    skin(w, -OFF, w.L + OFF, Z_FLOOR2, S_SOF, SIDING)
    lap(w, -OFF, w.L + OFF, Z_FLOOR2, S_SOF)
    w.db.box(-OFF - 0.03, 0.02, OFF, OFF + 0.035, Z_FLOOR2, S_SOF, WHITE, "FLR")              # corner boards
    w.db.box(w.L - 0.02, w.L + OFF + 0.03, OFF, OFF + 0.035, Z_FLOOR2 - 0.24, S_SOF, WHITE, "FLR")
    w.db.box(-OFF, w.L + OFF, OFF, OFF + 0.03, Z_FLOOR2 - 0.03, Z_FLOOR2 + 0.06, WHITE, "FTDLR")  # band at the floor line
    downspout(w, 0.12, w.ground(0.12) - 0.05, S_SOF)          # ASSUMED (SW corner)
    emit(w, "S")
    # W face (back; ASSUMED one window a floor S of the back entry)
    w = Wall("Wing_W", (SU0, SV1), (SU0, SV0))                 # s = SV1 - v
    S3 = lambda v: SV1 - v
    window(w, S3(191.50), 0.82, *UPS, siding=True)
    window(w, S3(191.50), 0.82, *GRW)
    sb = S3(BACK["v0"])
    skin(w, sb, w.L + OFF, Z_BASE, Z_FLOOR2, BRICK)
    skin(w, -OFF, sb, BACK["z1"], S_SOF, SIDING)               # above the back entry
    skin(w, sb, w.L + OFF, Z_FLOOR2, S_SOF, SIDING)
    lap(w, -OFF, w.L + OFF, Z_FLOOR2, S_SOF)
    w.db.box(sb, w.L + OFF, OFF, OFF + 0.03, Z_FLOOR2 - 0.03, Z_FLOOR2 + 0.06, WHITE, "FTDLR")
    emit(w, "W")
    # N face W of the north block (0.85 m, above the back entry, under the wing's W eave)
    w = Wall("Wing_N", (UW, SV1), (SU0, SV1))                  # s = UW - u
    skin(w, -0.0, w.L + OFF, BACK["z1"], S_SOF, SIDING)
    emit(w, "N")


# ================================================================== back entry (enclosed, one storey, flat roof)
def facade_back():
    Z1 = BACK["z1"] - 0.20                                     # under the fascia band
    w = Wall("Back_W", (BACK["u0"], BACK["v1"]), (BACK["u0"], BACK["v0"]))   # s = v1 - v
    S = lambda v: BACK["v1"] - v
    window(w, S(195.60), 0.82, 10.25, 11.55, shut=False, siding=True)       # Google 3D from SW: a W window
    skin(w, -OFF, w.L + OFF, Z_BASE, Z1, SIDING)
    lap(w, -OFF, w.L + OFF, w.ground(1.0) - 0.05, Z1)
    emit(w, "W")
    w = Wall("Back_S", (BACK["u0"], BACK["v0"]), (SU0, BACK["v0"]))         # s = u - u0
    zs = w.ground(0.45, 1.0) + 0.18
    door(w, 0.08, 0.88, zs, zs + 2.0, storm=True)             # ASSUMED back door (the S face is 0.95 m wide)
    skin(w, -OFF, w.L, Z_BASE, Z1, SIDING)
    emit(w, "S")
    w = Wall("Back_N", (UW, BACK["v1"]), (BACK["u0"], BACK["v1"]))          # s = UW - u
    skin(w, 0.0, w.L + OFF, Z_BASE, Z1, SIDING)
    lap(w, 0.0, w.L + OFF, w.ground(0.5) - 0.05, Z1)
    emit(w, "N")
    return zs


facade_e()
ZN_DOOR, G_NWALK = facade_n()
facade_s_nb()
facade_w_nb()
facade_wing()
Z_BACKDOOR = facade_back()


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

# ================================================================== ENTRY: N stoop, overhang soffit, back step
# N stoop: concrete landing + one step down to the walk (NE pano: two risers from the walk to the sill)
gbox(ent, U_NDOOR - 0.80, U_NDOOR + 0.80, VN + OFF, VN + 1.15, G_NWALK - 0.30, ZN_DOOR - 0.03, CONC, "NEWT")
gbox(ent, U_NDOOR - 0.65, U_NDOOR + 0.65, VN + 1.15, VN + 1.45, G_NWALK - 0.30, (ZN_DOOR + G_NWALK) / 2, CONC, "NEWT")
# overhang soffit: white boards under the upper storey between the recessed garage face and the siding
gbox(ent_d, GAR_U + OFF, SU1 + OFF, SV0 - OFF, VS - OFF, Z_FLOOR2 - 0.02, Z_FLOOR2, WHITE, "D")
# back step (ASSUMED) at the back-entry door
gbox(ent, BACK["u0"] - 0.05, SU0, BACK["v0"] - 0.95, BACK["v0"] - OFF, gz(120.0, 192.5) - 0.25, Z_BACKDOOR - 0.03,
     CONC, "SEWT")
print("N stoop grade", round(G_NWALK, 2), "door", round(ZN_DOOR, 2), "back door", round(Z_BACKDOOR, 2))

# ================================================================== ROOFS
# W chimney cap: corbelled brick course, concrete cap (SE oblique: plain stack with a cap). Export pass: no flue tile;
# the cap top (z1 + 0.06 = 18.01) is the highest lidar return over the stack
u0, u1, v0, v1, z1 = CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], CHIM["z1"]
gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.40, z1 - 0.28, BRICK, "SNEWTD")
gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, z1, z1 + 0.06, CONC, "SNEWT")


# roof vents (export pass, review: round caps seen in the satellite top-down, +-0.5 m): 8-sided stack + cap
def roof_z(u, v):
    """top of the modelled hip roofs at (u, v) (min over the roof planes, as massing.py builds them)"""
    if v >= V_EAVE_N:
        n = NB
        zs = [n["ze"] + (v - n["v0"]) * (n["zr"] - n["ze"]) / (n["vr"] - n["v0"]),
              n["ze"] + (n["v1"] - v) * (n["zr"] - n["ze"]) / (n["v1"] - n["vr"]),
              n["ze"] + (u - n["u0"]) * (n["zr"] - n["ze"]) / (n["ur0"] - n["u0"]),
              n["ze"] + (n["u1"] - u) * (n["zr"] - n["ze"]) / (n["u1"] - n["ur1"])]
    else:
        n = SR
        zs = [n["ze"] + (v - n["v0"]) * (n["zr"] - n["ze"]) / (n["vr0"] - n["v0"]),
              n["ze"] + (u - n["u0"]) * (n["zr"] - n["ze"]) / (n["ur"] - n["u0"]),
              n["ze"] + (n["u1"] - u) * (n["zr"] - n["ze"]) / (n["u1"] - n["ur"])]
    return min(zs + [n["zr"]])


def octo(mb, u, v, r, z0, z1, m, top=True):
    P = [(u + r * math.cos(math.pi / 8 + k * math.pi / 4), v + r * math.sin(math.pi / 8 + k * math.pi / 4))
         for k in range(8)]
    for k in range(8):
        (a0, b0), (a1, b1) = P[k], P[(k + 1) % 8]
        fxyz(mb, [(a0, b0, z0), (a1, b1, z0), (a1, b1, z1), (a0, b0, z1)],
             ((a0 + a1) / 2 - u, (b0 + b1) / 2 - v, 0), m)
    if top:
        fxyz(mb, [(a, b, z1) for a, b in P], (0, 0, 1), m)


for (vu, vv) in ((123.8, 199.6), (126.0, 200.0), (124.2, 192.2)):
    zr_ = roof_z(vu, vv)
    octo(rd, vu, vv, 0.06, zr_ - 0.15, zr_ + 0.22, DARK, top=False)          # stack, foot buried in the roof
    octo(rd, vu, vv, 0.12, zr_ + 0.20, zr_ + 0.30, DARK)                     # cap (+ underside below)
    fxyz(rd, [(vu + 0.12 * math.cos(math.pi / 8 + k * math.pi / 4), vv + 0.12 * math.sin(math.pi / 8 + k * math.pi / 4),
               zr_ + 0.20) for k in range(8)], (0, 0, -1), DARK)
    print("vent", vu, vv, "roof z", round(zr_, 2))

# back entry: white fascia band round the flat roof (W, S, N)
ZB = BACK["z1"]
BO = OFF + 0.03
gbox(rf, BACK["u0"] - BO, BACK["u0"], BACK["v0"] - BO, BACK["v1"] + BO, ZB - 0.20, ZB + 0.03, WHITE, "SNWTD")
gbox(rf, BACK["u0"], SU0 - OFF, BACK["v0"] - BO, BACK["v0"], ZB - 0.20, ZB + 0.03, WHITE, "SETD")
gbox(rf, BACK["u0"], UW - OFF, BACK["v1"], BACK["v1"] + BO, ZB - 0.20, ZB + 0.03, WHITE, "NETD")


def gutter_u(u_e, z_e, v0, v1, sgn):
    """K-style gutter outside an eave fascia running along v (sgn = outward u direction)"""
    a, b = sorted((u_e, u_e + sgn * 0.13))
    gbox(rd, a, b, v0, v1, z_e - 0.15, z_e - 0.01, WHITE, "SNEWTD")


def gutter_v(v_e, z_e, u0, u1, sgn):
    a, b = sorted((v_e, v_e + sgn * 0.13))
    gbox(rd, u0, u1, a, b, z_e - 0.15, z_e - 0.01, WHITE, "SNEWTD")


ze, zs_ = NB["ze"], SR["ze"]
gutter_u(NB["u1"], ze, NB["v0"], NB["v1"] + 0.13, 1)                   # north block E
gutter_v(NB["v1"], ze, NB["u0"] - 0.13, NB["u1"], 1)                   # north block N
gutter_u(NB["u0"], ze, CHIM["v1"] + 0.02, NB["v1"], -1)                # north block W, N of the chimney
gutter_u(NB["u0"], ze, V_EAVE_N, CHIM["v0"] - 0.02, -1)                # ... S of the chimney
gutter_v(NB["v0"], ze, SR["u1"], NB["u1"] + 0.13, -1)                  # north block S, E of the wing
gutter_u(SR["u1"], zs_, SR["v0"] - 0.13, V_EAVE_N, 1)                  # S wing E
gutter_u(SR["u0"], zs_, SR["v0"] - 0.13, V_EAVE_N, -1)                 # S wing W
gutter_v(SR["v0"], zs_, SR["u0"] - 0.13, SR["u1"] + 0.13, -1)          # S wing S

# dormer: S-facing 6-light window, white corner boards and rake trim (Google 3D from S, SE oblique)
D = DORM
dw = Wall("Dormer_S", (D["u0"], D["v0"]), (D["u1"], D["v0"]))          # s = u - u0
dsc = D["uc"] - D["u0"]
dw.db.box(dsc - 0.34, dsc + 0.34, 0.0, 0.02, 15.40, 16.02, GLASS, "F")
for x0, x1 in ((dsc - 0.40, dsc - 0.34), (dsc + 0.34, dsc + 0.40)):
    dw.db.box(x0, x1, 0.0, 0.05, 15.34, 16.08, WHITE, "FLR")
dw.db.box(dsc - 0.40, dsc + 0.40, 0.0, 0.05, 16.02, 16.08, WHITE, "FTD")
dw.db.box(dsc - 0.44, dsc + 0.44, 0.0, 0.07, 15.34, 15.40, WHITE, "FTDLR")
for k in (-1, 1):
    dw.db.box(dsc + k * 0.115 - 0.015, dsc + k * 0.115 + 0.015, 0.02, 0.04, 15.40, 16.02, WHITE, "FLR")
dw.db.box(dsc - 0.34, dsc + 0.34, 0.02, 0.04, 15.695, 15.725, WHITE, "FTD")
L = D["u1"] - D["u0"]
for (x0, z0), (x1, z1) in (((0.0, D["zc"]), (dsc, D["zp"])), ((dsc, D["zp"]), (L, D["zc"]))):
    dw.db.face([(x0, 0.03, z0 - 0.14), (x1, 0.03, z1 - 0.14), (x1, 0.03, z1 + 0.04), (x0, 0.03, z0 + 0.04)],
               (0, 1, 0), WHITE)
emit(dw, "S")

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
