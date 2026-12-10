# 1008 Devonshire Road (CMU; OSM way/544174649): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1008.blend \
#       --python blender/reference/devonshire_1008/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1008_MASSING; no verify / save), 2. rebuilds every other child collection
# of DEVONSHIRE_1008 (FACADE_E / S / W / N, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a skin (brick or vertical wood boards) proud of its massing face, with the openings recessed back to
# the glass, so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2023, pano 40.4469499,-79.9438281 (local 141.83, 216.52), heading 268: the E front head-on.
#     Self-calibrated on the front face (S wall v 209.35 .. N wall v 220.50 = 715 px, 64 px/m; S eave 15.24 to the
#     lawn 9.24 = 62 px/m) and on the vestibule (its measured walls v 213.42 .. 216.98, roof front edge 12.67:
#     ~80 px/m across, 74 px/m up). Positions below are read off that view (+-0.1 m).
#   Street View Sep 2023, pano 40.447044,-79.9438304 (local 141.64, 226.97, in front of 1004), heading 235: the NE
#     corner, the N wall (tall stair window + small window near the E end), the vestibule's closed brick N side.
#   Street View Sep 2023, pano 40.4468604,-79.9438264 (local 141.98, 206.59, in front of 1016), heading 305: the S
#     side is behind the big conifer; only the wood band under the S eave shows.
#   Not seen at street level (ASSUMED, marked below): the S and W walls' openings, the N wall W of the stair window.
# Frames: G = building grid (massing.py): u east (toward the street; the front faces +u), v north, TH = +0.9 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1008", "DEVONSHIRE_1008"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MAIN, CHIM, PORCH_W, PORCH_R = MS["MAIN"], MS["CHIM"], MS["PORCH_W"], MS["PORCH_R"]
zS, zN, zSH, zP, zPH = MS["zS"], MS["zN"], MS["zSH"], MS["zP"], MS["zPH"]
Z_PSOFF = MS["Z_PSOFF"]                       # vestibule soffit (level, 12.42)
Z_E, Z_RIDGE, Z_VALLEY = MS["Z_EAVE_S"], MS["Z_RIDGE"], MS["Z_VALLEY"]
V_EAVE_S, V_RIDGE, VV, V_TOP_N = MS["V_EAVE_S"], MS["V_RIDGE"], MS["V_VALLEY"], MS["V_TOP_N"]
U_RW, U_RE = MS["U_RW"], MS["U_RE"]
Z_BASE, Z_PG = MS["z_base"], MS["z_porch_ground"]
DEM = MS["dem"]

UW, UE, VS, VN = MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]            # 118.45 / 127.40 / 209.35 / 220.50
PU1, PV0, PV1 = PORCH_W["u1"], PORCH_W["v0"], PORCH_W["v1"]                # 129.75 / 213.42 / 216.98

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
OFF_N = 0.05                    # N wall: flush with the shed roof edge (lidar v 220.55, massing wall 220.50)
OFF_P = 0.12                    # vestibule front (roof edge 0.18 out): room for the door recess
FF = 10.15                      # ground floor (head-on: door sill 10.20, landing 10.10; lawn 9.3)
ZBW = 14.85                     # S part: brick up to just over the 2nd-floor window heads, wood boards above (head-on)
ZBB = 9.50                      # N block: brick base up to 9.50 (the garage head), wood boards above (head-on, NE)
ZFAS = 12.22                    # vestibule: wood fascia band from 12.22 up to the roof (head-on)
GR = (10.66, 12.06)             # ground-floor windows of the S part (head-on picture window)
UP = (13.48, 14.80)             # 2nd-floor windows (head-on, both front windows)
GN = (10.85, 12.06)             # N block ground-floor ribbon (head-on)

BRICK, WOOD, SHINGLE, DARK = "MAT_Brick", "MAT_WoodRedBrown", "MAT_RoofShingle", "MAT_TrimDark"
GLASS, CONC, RED = "MAT_Glass", "MAT_Concrete", "MAT_DoorRed"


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # steps, landing cap, stone landing base, chimney cap (shared)
mat(RED, (0.55, 0.20, 0.17), 0.5)                         # the coral-red front door and the rust-red garage door
assert all(n in bpy.data.materials for n in (BRICK, WOOD, SHINGLE, DARK))       # massing.py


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

    def __init__(s, name, a, b, off=OFF):
        s.name = name
        s.a, s.b = a, b
        s.off = off
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []
        s.keep_out = []                  # (s0, s1, z0, z1) where no battens go (fixtures, frames)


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
def skin(W, s0, s1, z0, top_fn, m, breaks=(), w_out=None, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door)
    gets no bottom reveal. A hole whose top reaches the skin top gets no top reveal."""
    w_out = W.off if w_out is None else w_out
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
                   zb > ztop - 1e-6]))
    xs = sorted({s0, s1} | {h[0] for h in H} | {h[1] for h in H} | {x for x in breaks if s0 < x < s1})
    mb = W.mb
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in H if h[0] <= sm <= h[1])
        open_top = any(h[4][3] for h in H if h[0] <= sm <= h[1])     # a hole cut up to a sloped top: refilled by caller
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                mb.rect_w(sa, sb, z, za, w_out, 1, m)
            z = max(z, zb)
        ta, tb = top_fn(sa), top_fn(sb)
        if max(ta, tb) - z > 1e-4 and not open_top:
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


def battens(W, s0, s1, z0, top_fn, w=None, pitch=0.30, bw=0.025, d=0.012):
    """vertical board joints of the rust-brown cladding (head-on: tongue-and-groove boards ~0.3 m wide): a thin raised
    batten every `pitch`, stopped around the wall's holes and keep-out boxes. Non-colliding detail."""
    w = W.off if w is None else w
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    k0 = math.ceil((s0 + 0.08) / pitch)
    s = k0 * pitch
    while s < s1 - 0.08:
        a, b = s - bw / 2, s + bw / 2
        zt = min(top_fn(a), top_fn(b)) - 0.01
        cuts = sorted((h[2] - 0.06, h[3] + 0.06) for h in (W.holes + W.keep_out) if h[0] - 0.06 < b and h[1] + 0.06 > a)
        z = z0 + 0.01
        for za, zb in cuts + [(zt, zt)]:
            za = min(za, zt)
            if za - z > 0.05:
                W.db.box(a, b, w, w + d, z, za, WOOD, "FLR")
            z = max(z, zb)
        s += pitch


# ------------------------------------------------------------------ openings
def frame(W, a, b, za, zh, splits=(), fw=0.05, d0=GW, dep=0.045, transom=None):
    """dark-bronze window frame (head-on: dark frames on every window) with vertical mullions at fractions `splits`"""
    d1 = d0 + dep
    W.db.box(a, b, d0, d1, zh - fw, zh, DARK, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, DARK, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, DARK, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, DARK, "FL")
    for f in splits:
        x = a + (b - a) * f
        W.db.box(x - 0.03, x + 0.03, d0, d1, za + fw, zh - fw, DARK, "FLR")
    if transom:
        W.db.box(a + fw, b - fw, d0, d1, transom - 0.025, transom + 0.025, DARK, "FTD")


def window(W, sc, width, za, zh, splits=(0.5,), sill=BRICK, transom=None):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    frame(W, a, b, za, zh, splits, transom=transom)
    if sill == BRICK:                                       # brick rowlock sill (head-on: under every brick window)
        W.mb.box(a - 0.06, b + 0.06, GW, W.off + 0.05, za - 0.10, za, BRICK, "FTDLR")
        W.keep_out.append((a - 0.06, b + 0.06, za - 0.10, za))
    elif sill:                                              # thin dark sill on the board walls; it starts at the
        # skin plane so its top does not lie on the reveal bottom (review defect 5: coplanar z-fighting)
        W.db.box(a - 0.03, b + 0.03, W.off, W.off + 0.04, za - 0.05, za, DARK, "FTDLR")


def door_leaf(W, a, b, zs, zt, leaf=RED, d=GW):
    """flush-panelled leaf (head-on: coral-red door with raised panels, brass knob)"""
    W.mb.rect_w(a, b, zs, zt, d, 1, leaf)
    for z0, z1 in ((zs + 0.15, zs + 0.85), (zs + 1.00, zt - 0.15)):
        for x0, x1 in ((a + 0.10, (a + b) / 2 - 0.05), ((a + b) / 2 + 0.05, b - 0.10)):
            W.db.box(x0, x1, d, d + 0.02, z0, z1, leaf, "FTDLR")
    W.db.box(b - 0.13, b - 0.07, d, d + 0.07, zs + 0.95, zs + 1.02, DARK, "FTDLR")         # knob


def downspout(W, sc, z0, z1, m=DARK):
    W.db.box(sc - 0.04, sc + 0.04, W.off + 0.02, W.off + 0.10, z0, z1, m, "FTLR")
    W.keep_out.append((sc - 0.04, sc + 0.04, z0, z1))


def sconce(W, sc, zc, m=GLASS):
    """square wall lantern (head-on: two light-coloured square sconces on the vestibule front)"""
    W.db.box(sc - 0.09, sc + 0.09, W.off, W.off + 0.03, zc - 0.11, zc + 0.11, DARK, "FTDLR")
    W.db.box(sc - 0.08, sc + 0.08, W.off + 0.03, W.off + 0.14, zc - 0.09, zc + 0.09, CONC, "FTDLR")
    W.db.box(sc - 0.06, sc + 0.06, W.off + 0.14, W.off + 0.145, zc - 0.07, zc + 0.07, DARK, "F")


# ================================================================== E FRONT (Devonshire Rd, outward +u)
def facade_e():
    # --- S gable bay (s = v - VS): 3-light picture window, 2-light window over it; brick to 14.85, boards to the eave
    w = Wall("E_S", (UE, VS), (UE, PV0))
    S = lambda v: v - VS
    window(w, S(211.30), 2.23, *GR, splits=(0.247, 0.753))       # head-on: x 83..226, mullions at 118 / 190
    window(w, S(211.32), 1.28, *UP)                               # head-on: x 115..197, two casements
    skin(w, -OFF, w.L, Z_BASE, ZBW, BRICK)
    skin(w, -OFF, w.L, ZBW, Z_E, WOOD)
    w.db.box(-OFF, w.L, OFF, OFF + 0.02, ZBW - 0.02, ZBW + 0.02, WOOD, "FTD")         # board base trim
    battens(w, -OFF, w.L, ZBW + 0.02, Z_E)
    emit(w, "E")

    # --- middle strip over the vestibule roof (s = v - PV0): one 2-light window; downspout down the valley line
    w = Wall("E_M", (UE, PV0), (UE, VV))
    S = lambda v: v - PV0
    window(w, S(215.57), 1.25, 13.56, 14.80)                      # head-on: x 388..468
    z_pr = Z_PSOFF                                                # hipped vestibule roof: skin down to its soffit
    skin(w, 0.0, w.L, z_pr, ZBW, BRICK)
    skin(w, 0.0, w.L, ZBW, Z_E, WOOD)
    w.db.box(0.0, w.L, OFF, OFF + 0.02, ZBW - 0.02, ZBW + 0.02, WOOD, "FTD")
    downspout(w, S(VV) - 0.06, zPH(UE + OFF + 0.06, VV - 0.06) - 0.03, Z_E + 0.20)   # head-on: valley to porch roof
    battens(w, 0.0, w.L, ZBW + 0.02, Z_E)
    emit(w, "E")

    # --- N block (s = v - VV): brick base with the garage door; boards from 9.50 with the 3-light ribbon window and
    #     the sloped clerestory under the shed roof edge. The block's skin top follows the shed slab underside.
    w = Wall("E_N", (UE, VV), (UE, VN))
    S = lambda v: v - VV
    top_n = lambda s: zSH(VV + s) - 0.20
    s_p = PV1 - VV + 0.01                                         # the vestibule's N side wall (v 216.98)
    ga, gb, gt, gb0 = S(217.44), S(219.90), 9.40, 7.70            # head-on: garage x 548..705, head 9.40; drive ~7.7
    w.holes.append((ga, gb, gb0, gt, "stepped"))
    w.mb.rect_w(ga, gb, gb0, gt, GW, 1, RED)
    for k in range(1, 4):                                         # sectional door: 4 sections, raised panels
        z = gb0 + (gt - gb0) * k / 4
        w.db.box(ga, gb, GW, GW + 0.01, z - 0.012, z + 0.012, DARK, "F")
    for k in range(4):
        z0 = gb0 + (gt - gb0) * k / 4 + 0.08
        z1 = gb0 + (gt - gb0) * (k + 1) / 4 - 0.08
        for j in range(4):
            x0 = ga + 0.10 + (gb - ga - 0.20) * j / 4
            x1 = ga + 0.10 + (gb - ga - 0.20) * (j + 1) / 4 - 0.08
            w.db.box(x0, x1, GW, GW + 0.02, z0, z1, RED, "FTDLR")
    # head-on: x 540..705; review defect 4 (1004 zoom): lights ~0.21 / 0.55 / 0.24 -> mullions at v 217.86 / 219.28
    window(w, S(218.61), 2.58, *GN, splits=(0.209, 0.760), sill=DARK)
    # sloped clerestory (head-on: v 218.10 .. 219.85, sill 15.21, top parallel to the roof 0.30 under it; NE view: its
    # W edge leans N, a parallelogram)
    ca, cb, cz0, ck = S(218.10), S(219.85), 15.21, 0.0           # review defect 7: S edge vertical (right trapezoid)
    wt = lambda s: zSH(VV + s) - 0.30
    w.holes.append((ca, cb, cz0, 99.0))                           # cut up to the skin top, refilled below
    glass = [(ca, GW, cz0), (cb, GW, cz0), (cb, GW, wt(cb)), (ca + ck, GW, wt(ca + ck))]
    w.mb.face(glass, (0, 1, 0), GLASS)
    w.mb.face([(ca, OFF, wt(ca + ck)), (ca + ck, OFF, wt(ca + ck)), (cb, OFF, wt(cb)), (cb, OFF, top_n(cb)),
               (ca, OFF, top_n(ca))], (0, 1, 0), WOOD)
    w.mb.face([(ca, OFF, cz0), (ca + ck, OFF, wt(ca + ck)), (ca, OFF, wt(ca + ck))], (0, 1, 0), WOOD)
    zr0 = top_n(ca)                                               # skin() reveals the E jamb only up to here
    w.mb.face([(cb, GW, zr0), (cb, GW, wt(cb)), (cb, OFF, wt(cb)), (cb, OFF, zr0)], (-1, 0, 0), WOOD)
    w.mb.face([(ca + ck, GW, wt(ca + ck)), (cb, GW, wt(cb)), (cb, OFF, wt(cb)), (ca + ck, OFF, wt(ca + ck))],
              (0, 0, -1), WOOD)
    if ck > 1e-4:                                                 # leaning jamb (skin() reveals a vertical one)
        w.mb.face([(ca, GW, cz0), (ca + ck, GW, wt(ca + ck)), (ca + ck, OFF, wt(ca + ck)), (ca, OFF, cz0)],
                  (1, 0, -0.15), WOOD)
    for (s0, z0), (s1, z1) in (((ca, cz0), (cb, cz0)), ((cb, cz0), (cb, wt(cb))), ((ca + ck, wt(ca + ck)), (cb, wt(cb))),
                               ((ca, cz0), (ca + ck, wt(ca + ck)))):
        dx, dz = s1 - s0, z1 - z0
        L = math.hypot(dx, dz)
        nx, nz = -dz / L * 0.05, dx / L * 0.05                    # 5 cm frame band inside the edge
        c = ((s0 + s1) / 2, (z0 + z1) / 2)
        mid = ((ca + cb) / 2, (cz0 + wt((ca + cb) / 2)) / 2)
        if (mid[0] - c[0]) * nx + (mid[1] - c[1]) * nz < 0:
            nx, nz = -nx, -nz
        w.db.face([(s0, GW + 0.04, z0), (s1, GW + 0.04, z1), (s1 + nx, GW + 0.04, z1 + nz), (s0 + nx, GW + 0.04, z0 + nz)],
                  (0, 1, 0), DARK)
    # skins: brick base and boards N of the vestibule; boards only above the vestibule roof in its 0.10 m overlap
    skin(w, s_p, w.L + OFF_N, Z_BASE, ZBB, BRICK)
    skin(w, s_p, w.L + OFF_N, ZBB, top_n, WOOD)
    skin(w, 0.0, s_p, Z_PSOFF, top_n, WOOD)
    w.db.box(s_p, w.L + OFF_N, OFF, OFF + 0.03, ZBB - 0.03, ZBB + 0.03, DARK, "FTD")   # head-on: dark sill board
    w.db.box(ga - 0.08, gb + 0.08, OFF, OFF + 0.03, gt, gt + 0.08, DARK, "FTDLR")      # garage head trim
    # outdoor light by the garage (head-on: small round fixture at x 616, y 415)
    w.db.box(S(218.50) - 0.07, S(218.50) + 0.07, OFF, OFF + 0.10, 10.38, 10.52, CONC, "FTDLR")
    w.keep_out.append((S(218.50) - 0.07, S(218.50) + 0.07, 10.38, 10.52))
    w.keep_out.append((ca, cb, cz0, 99.0))
    battens(w, s_p, w.L + OFF_N - 0.02, ZBB + 0.03, top_n)
    battens(w, 0.0, s_p, zPH(UE + OFF, VV + s_p / 2), top_n)
    emit(w, "E")
    return top_n


# ================================================================== entry vestibule (closed brick box, recessed door)
def facade_porch():
    zr = lambda u: Z_PSOFF                                       # hipped roof: level soffit on all three sides
    # front (s = v - PV0): small window + house number + mailbox on the S pier, the recessed red door, two sconces
    w = Wall("P_E", (PU1, PV0), (PU1, PV1), off=OFF_P)
    S = lambda v: v - PV0
    window(w, S(214.27), 0.42, 11.32, 11.93, splits=())          # head-on: x 313..347
    da, db_ = S(214.95), S(216.05)                               # recess opening, head 12.40 (fascia over it)
    w.holes.append((da, db_, FF, 12.40, "stepped"))
    door_leaf(w, S(215.05), S(215.95), FF, 12.13, d=0.02)       # head-on: door x 398..462, head 12.13
    w.mb.rect_w(da, S(215.05), FF, 12.40, 0.02, 1, DARK)          # jambs + transom panel in the recess shadow
    w.mb.rect_w(S(215.95), db_, FF, 12.40, 0.02, 1, DARK)
    w.mb.rect_w(S(215.05), S(215.95), 12.13, 12.40, 0.02, 1, DARK)
    w.mb.box(da, db_, 0.0, OFF_P + 0.03, FF - 0.05, FF, CONC, "FTLR")                 # threshold
    # house number: black plaque, white numerals "1008" (head-on, legible), on the brick right of the small window
    sg = MB()
    sg.box(S(214.58), S(214.87), OFF_P, OFF_P + 0.015, 11.48, 11.64, DARK, "FTDLR")
    ob_ = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = w.M
    ob_["text"] = "1008"
    ob_["cm_collide"] = 0
    w.db.box(S(214.56), S(214.86), OFF_P, OFF_P + 0.10, 11.12, 11.34, DARK, "FTDLR")   # black mailbox under it
    sconce(w, S(214.75), 11.92)
    sconce(w, S(216.29), 11.92)
    skin(w, -OFF_P, w.L + OFF_P, Z_PG, ZFAS, BRICK)
    skin(w, -OFF_P, w.L + OFF_P, ZFAS, zr(PU1 + OFF_P), WOOD)
    battens(w, -OFF_P, w.L + OFF_P, ZFAS + 0.01, zr(PU1 + OFF_P), pitch=0.25)
    emit(w, "E")
    # N side (s = PU1 - u; NE view: plain brick, the fascia band wraps round) and S side (ASSUMED the same)
    w = Wall("P_N", (PU1, PV1), (UE, PV1), off=0.08)
    skin(w, -OFF_P, w.L, Z_PG, ZFAS, BRICK)
    skin(w, -OFF_P, w.L, ZFAS, lambda s: zr(PU1 - s), WOOD)
    battens(w, -OFF_P, w.L - OFF, ZFAS + 0.01, lambda s: zr(PU1 - s), pitch=0.25)
    emit(w, "N")
    w = Wall("P_S", (UE, PV0), (PU1, PV0), off=0.08)
    skin(w, 0.0, w.L + OFF_P, Z_PG, ZFAS, BRICK)
    skin(w, 0.0, w.L + OFF_P, ZFAS, lambda s: zr(UE + s), WOOD)
    battens(w, OFF, w.L + OFF_P, ZFAS + 0.01, lambda s: zr(UE + s), pitch=0.25)
    emit(w, "S")


# ================================================================== S (eave side, behind the conifer: openings ASSUMED)
def facade_s():
    w = Wall("S", (UW, VS), (UE, VS))                          # s = u - UW
    S = lambda u: u - UW
    for u in (120.30, 122.90):                                  # ASSUMED two bays a floor W of the chimney
        window(w, S(u), 1.25, *GR)
        window(w, S(u), 1.25, *UP)
    s_c0, s_c1 = S(CHIM["u0"]), S(CHIM["u1"])
    for a, b in ((-OFF, s_c0), (s_c1, w.L + OFF)):
        skin(w, a, b, Z_BASE, ZBW, BRICK)
        skin(w, a, b, ZBW, Z_E, WOOD)                           # SE view: boards in the band under the eave
        w.db.box(a, b, OFF, OFF + 0.02, ZBW - 0.02, ZBW + 0.02, WOOD, "FTD")
        battens(w, a, b, ZBW + 0.02, Z_E)
    emit(w, "S")


# ================================================================== W (rear, WQED lot side: never seen, ASSUMED)
def facade_w():
    w = Wall("W", (UW, VN), (UW, VS))                          # s = VN - v
    S = lambda v: VN - v
    sv = S(VV)
    top_n = lambda s: zSH(VN - s) - 0.20
    window(w, S(218.70), 1.60, *GN, splits=(0.5,), sill=DARK)   # N block: ground and upper window
    window(w, S(218.70), 1.25, *UP, sill=DARK)
    window(w, S(211.40), 1.60, *GR, splits=(0.5,))              # S part: ground window, back door, two upper windows
    window(w, S(211.30), 1.25, *UP)
    window(w, S(215.30), 1.25, *UP)
    da, db_ = S(215.45), S(214.55)
    w.holes.append((da, db_, FF, FF + 2.03, "stepped"))
    door_leaf(w, da, db_, FF, FF + 2.03)
    w.db.box(da - 0.06, db_ + 0.06, OFF, OFF + 0.03, FF, FF + 2.09, DARK, "FTLR")      # casing
    skin(w, -OFF_N, sv, Z_BASE, ZBB, BRICK)
    skin(w, -OFF_N, sv, ZBB, top_n, WOOD)
    w.db.box(-OFF_N, sv, OFF, OFF + 0.03, ZBB - 0.03, ZBB + 0.03, DARK, "FTD")
    battens(w, -OFF_N, sv, ZBB + 0.03, top_n)
    skin(w, sv, w.L + OFF, Z_BASE, ZBW, BRICK)
    skin(w, sv, w.L + OFF, ZBW, Z_E, WOOD)
    w.db.box(sv, w.L + OFF, OFF, OFF + 0.02, ZBW - 0.02, ZBW + 0.02, WOOD, "FTD")
    battens(w, sv, w.L + OFF, ZBW + 0.02, Z_E)
    emit(w, "W")


# ================================================================== N (driveway side: the high wall of the shed)
def facade_n():
    w = Wall("N", (UE, VN), (UW, VN), off=OFF_N)               # s = UE - u
    S = lambda u: UE - u
    zt = zSH(VN + OFF_N) - 0.20
    # NE view (1004 pano + zooms): tall stair window, two lights side by side under a transom, and a small window
    # under it. Review defect 3: both ~1.3 m wide (pano width/height 0.31 and 0.75-0.9), E edges ~0.4 m in from the NE
    # corner -> u 125.70 .. 127.00.
    window(w, S(126.35), 1.30, 12.80, 15.30, splits=(0.5,), sill=DARK, transom=14.05)
    window(w, S(126.35), 1.30, 11.10, 11.80, splits=(), sill=DARK)
    window(w, S(121.50), 1.25, *UP, sill=DARK)                                         # ASSUMED (hidden by the hedge)
    skin(w, -OFF, w.L + OFF, Z_BASE, ZBB, BRICK)
    skin(w, -OFF, w.L + OFF, ZBB, zt, WOOD)
    w.db.box(-OFF, w.L + OFF, OFF_N, OFF_N + 0.03, ZBB - 0.03, ZBB + 0.03, DARK, "FTD")
    battens(w, -OFF + 0.02, w.L + OFF - 0.02, ZBB + 0.03, zt)
    emit(w, "N")


facade_e()
facade_porch()
facade_s()
facade_w()
facade_n()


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


def gprism(mb, top_pts, t, a0, a1, axis, m):
    """slab of vertical thickness t under the polyline top_pts [(s, z), ...] (s = v for axis 'u', u for axis 'v'),
    extruded along `axis` from a0 to a1"""
    P = (lambda a, s, z: (a, s, z)) if axis == "u" else (lambda a, s, z: (s, a, z))
    ax = (1, 0, 0) if axis == "u" else (0, 1, 0)
    poly = list(top_pts) + [(s, z - t) for s, z in reversed(top_pts)]
    for k in range(len(top_pts) - 1):
        (s0, z0), (s1, z1) = top_pts[k], top_pts[k + 1]
        ns, nzz = -(z1 - z0), s1 - s0
        if nzz < 0:
            ns, nzz = -ns, -nzz
        n3 = (0, ns, nzz) if axis == "u" else (ns, 0, nzz)
        fxyz(mb, [P(a0, s0, z0), P(a0, s1, z1), P(a1, s1, z1), P(a1, s0, z0)], n3, m)
        n3b = (0, -ns, -nzz) if axis == "u" else (-ns, 0, -nzz)
        fxyz(mb, [P(a0, s0, z0 - t), P(a0, s1, z1 - t), P(a1, s1, z1 - t), P(a1, s0, z0 - t)], n3b, m)
    for s, z, sg in ((top_pts[0][0], top_pts[0][1], -1), (top_pts[-1][0], top_pts[-1][1], 1)):
        n3 = (0, sg, 0) if axis == "u" else (sg, 0, 0)
        fxyz(mb, [P(a0, s, z - t), P(a1, s, z - t), P(a1, s, z), P(a0, s, z)], n3, m)
    fxyz(mb, [P(a0, s, z) for s, z in poly], tuple(-c for c in ax), m)
    fxyz(mb, [P(a1, s, z) for s, z in poly], ax, m)


def bar(mb, p0, p1, r, m):
    """square bar of half-width r between two grid points (u, v, z)"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized() * r
    e2 = d.cross(e1).normalized() * r
    C = [e1 + e2, e1 - e2, -e1 - e2, -e1 + e2]
    for k in range(4):
        c0, c1 = C[k], C[(k + 1) % 4]
        fxyz(mb, [tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple((c0 + c1)), m)
    fxyz(mb, [tuple(b + c) for c in C], tuple(d), m)
    fxyz(mb, [tuple(a + c) for c in C], tuple(-d), m)


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roofs (collide), roof detail

# ================================================================== ENTRY: stone landing + concrete steps down to the S
# head-on: a cut-stone landing in front of the vestibule (top 10.10), concrete steps falling S to the front walk (9.3),
# black iron rails (top rail + mid rail + posts) round the landing's open edge and down the steps.
U_P = PU1 + OFF_P                                              # vestibule skin face
LU1, LV0, LV1 = 131.05, 214.25, PV1 + 0.08
ZL = FF - 0.05
g_l = min(gz(LU1, LV0), gz(LU1, LV1), gz(U_P, LV0))
gbox(ent, U_P, LU1, LV0, LV1, g_l - 0.30, ZL - 0.06, CONC, "SNET")           # stone base
gbox(ent, U_P, LU1 + 0.04, LV0 - 0.04, LV1 + 0.04, ZL - 0.06, ZL, CONC, "SNETD")  # concrete cap
n_r = 4
rise = (ZL - gz(130.4, 213.2)) / n_r
for k in range(1, n_r):
    v1 = LV0 - 0.30 * (k - 1)
    gbox(ent, U_P, LU1, LV0 - 0.30 * k, v1, g_l - 0.30, ZL - rise * k, CONC, "SNET")
print("ENTRY landing", round(ZL, 2), "rise", round(rise, 3), "walk", round(gz(130.4, 213.2), 2))
ur = LU1 - 0.10                                                 # rail posts 0.10 m in from the landing edge
zt = ZL + 0.90
v_low = LV0 - 0.30 * (n_r - 1)
bar(ent_d, (ur, LV1 - 0.05, ZL), (ur, LV1 - 0.05, zt), 0.02, DARK)           # posts
bar(ent_d, (ur, LV0, ZL), (ur, LV0, zt), 0.02, DARK)
bar(ent_d, (ur, (LV0 + LV1) / 2, ZL), (ur, (LV0 + LV1) / 2, zt), 0.015, DARK)
bar(ent_d, (ur, v_low + 0.05, ZL - rise * (n_r - 1)), (ur, v_low + 0.05, ZL - rise * (n_r - 1) + 0.90), 0.02, DARK)
for dz, r in ((0.90, 0.022), (0.45, 0.012)):                                 # top rail, mid rail
    bar(ent_d, (ur, LV1 - 0.05, ZL + dz), (ur, LV0, ZL + dz), r, DARK)
    bar(ent_d, (ur, LV0, ZL + dz), (ur, v_low + 0.05, ZL - rise * (n_r - 1) + dz), r, DARK)
bar(ent_d, (ur, LV1 - 0.05, zt), (U_P + 0.02, LV1 - 0.05, zt), 0.022, DARK)  # N return to the vestibule

# back door stoop (ASSUMED: FF 10.15 over the rear yard ~9.1): concrete stoop + a flight of ~0.19 m risers falling W
# (review defect 6: the old single step left two 0.50 m risers)
g_b = gz(117.6, 215.0)
n_b = max(1, round((FF - 0.05 - g_b) / 0.19))
r_b = (FF - 0.05 - g_b) / n_b
gbox(ent, 117.30, UW - OFF, 214.30, 215.70, g_b - 0.25, FF - 0.05, CONC, "SNWT")
for k in range(1, n_b):
    gbox(ent, 117.30 - 0.28 * k, 117.30 - 0.28 * (k - 1), 214.40, 215.60, g_b - 0.25 - 0.02 * k, FF - 0.05 - r_b * k,
         CONC, "SNWT")
print("STOOP yard", round(g_b, 2), "risers", n_b, round(r_b, 3))

# ================================================================== ROOFS
# chimney (head-on: plain brick stack): a corbel course, a concrete cap, a flue tile
u0, u1, v0, v1, z1 = CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], CHIM["z1"]
gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1, z1 - 0.30, z1 - 0.22, BRICK, "SNEWTD")
gbox(rf, u0 - 0.02, u1 + 0.02, v0 - 0.02, v1, z1, z1 + 0.05, CONC, "SNEWT")
uc, vc = (u0 + u1) / 2, (v0 + v1) / 2 - 0.05
gbox(rd, uc - 0.13, uc + 0.13, vc - 0.13, vc + 0.13, z1 + 0.05, z1 + 0.22, CONC, "SNEWT")

# S eave: dark fascia + K-gutter (SE view), broken at the chimney
for a, b in ((U_RW, u0 - 0.03), (u1 + 0.03, U_RE)):
    gbox(rd, a, b, V_EAVE_S - 0.03, V_EAVE_S, Z_E - 0.18, Z_E + 0.02, DARK, "SNEWD")
    gbox(rd, a, b, V_EAVE_S - 0.15, V_EAVE_S - 0.03, Z_E - 0.15, Z_E - 0.01, DARK, "SNEWTD")

# gable rake boards (head-on: thin dark boards along both rakes), front and rear
rake = [(V_EAVE_S - 0.03, Z_E + 0.03), (V_RIDGE, Z_RIDGE + 0.04), (VV, Z_VALLEY + 0.03)]
gprism(rd, rake, 0.22, U_RE - 0.01, U_RE + 0.03, "u", DARK)
gprism(rd, rake, 0.22, U_RW - 0.03, U_RW + 0.01, "u", DARK)
# shed roof: dark fascia on its high N edge and rakes (massing notes; NE view shows a thin dark edge)
gbox(rd, U_RW, U_RE, V_TOP_N, V_TOP_N + 0.03, zSH(V_TOP_N) - 0.20, zSH(V_TOP_N) + 0.02, DARK, "SNEWTD")
# valley gutter (drains to the front downspout)
gbox(rd, U_RW, U_RE, VV - 0.08, VV + 0.08, Z_VALLEY - 0.02, Z_VALLEY + 0.04, DARK, "SNEWT")


# gable triangles (massing caps, wood): board joints and the louvred vent under the apex
def gable_cap(u, out):
    w = Wall("Gable_E" if out > 0 else "Gable_W", (u, V_EAVE_S), (u, VV)) if out > 0 else \
        Wall("Gable_W", (u, VV), (u, V_EAVE_S))
    S = (lambda v: v - V_EAVE_S) if out > 0 else (lambda v: VV - v)
    rk = lambda s: (zS(V_EAVE_S + s) if V_EAVE_S + s <= V_RIDGE else zN(V_EAVE_S + s)) if out > 0 else \
        (zS(VV - s) if VV - s <= V_RIDGE else zN(VV - s))
    tf = lambda s: rk(s) - 0.24
    sc = S(V_RIDGE)
    w.db.box(sc - 0.14, sc + 0.14, 0.0, 0.03, 16.32, 16.72, DARK, "FTDLR")           # head-on: vent x 270..283
    for k in range(5):
        z = 16.38 + 0.07 * k
        w.db.box(sc - 0.11, sc + 0.11, 0.03, 0.05, z - 0.012, z + 0.012, DARK, "FTD")
    w.keep_out.append((sc - 0.14, sc + 0.14, 16.32, 16.72))
    battens(w, 0.0, w.L, Z_E + 0.01, tf, w=0.0)
    emit(w, "E" if out > 0 else "W")


gable_cap(U_RE, 1)
gable_cap(U_RW, -1)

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
