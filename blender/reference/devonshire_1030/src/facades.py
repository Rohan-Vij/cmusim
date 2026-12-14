# 1030 Devonshire Road (private house, not CMU-owned; OSM way/544174653): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1030.blend \
#       --python blender/reference/devonshire_1030/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1030_MASSING; no verify / save), 2. rebuilds every other child collection
# of DEVONSHIRE_1030 (FACADE_E / N / S / W, ENTRY, ROOFS, TRIM_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a brick skin OFF proud of its massing face, with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2023, pano 40.4462308,-79.9437605 (world 147.6, 136.7), heading 270 / 300: the E front head-on and
#     from the SE: steel casement pairs (dark frames, 4 lights a leaf) with brick rowlock sills, the natural-oak front
#     door in a light stone surround under a scalloped bell-cast copper hood, a leaded diamond-pane sidelight N of the
#     door, a black lantern S of it, a narrow 2nd-floor window in the front gable's S return, dark-brown gutters,
#     fascias and downspouts, the dark-brown garage door with a row of lights and a green coach lantern over it.
#   Street View Sep 2023, pano 40.4464105,-79.9438038 (world 143.9, 156.6), heading 235: the NE oblique: the N gable
#     with two stacked casement windows under the ridge and a narrow attic light, a round-headed opening at the W end,
#     the NE notch (brick end wall flush with the long front slope), the front chimney.
#   Not seen (ASSUMED, marked below): the back (W) elevations, the garage S and W walls, the S gable.
# Frames: G = building grid (massing.py): u east (toward the street), v north, TH = +1.0 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1030", "DEVONSHIRE_1030"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MAIN, ROOF, XG, WG, WING, BAY, LEAN, GAR, NE = (MS[k] for k in ("MAIN", "ROOF", "XG", "WG", "WING", "BAY", "LEAN",
                                                                 "GAR", "NE"))
CHIM_S, CHIM_F = MS["CHIM_S"], MS["CHIM_F"]
RIDGE_U, RIDGE_Z, SLOPE, T = MS["RIDGE_U"], MS["RIDGE_Z"], MS["SLOPE"], MS["T"]
Z_W, Z_ES, Z_EN = MS["Z_W"], MS["Z_ES"], MS["Z_EN"]
Z_BASE = MS["z_base"]
z_ne, zb_ne, z_in, zws, zwn = MS["z_ne"], MS["zb_ne"], MS["z_in"], MS["zws"], MS["zwn"]
kw_s, kw_n, k_n = MS["kw_s"], MS["kw_n"], MS["k_n"]
DEM = MS["dem"]

OFF, GW = 0.12, 0.03            # skin / glass plane (w, m outward of the massing wall)
RT = 0.15                       # rake slab thickness (vertical)
Z_TH = 9.20                     # front door threshold (Street View: one stone step above the walk)
GR = (10.00, 11.30)             # ground-floor casements, sill / head (NOTES.md elevations)
UP = (12.95, 14.25)             # 2nd-floor casements

BRICK, SHINGLE = "MAT_Brick", "MAT_RoofShingle"
DARK, GLASS, STONE, OAK, COPPER = "MAT_TrimDark", "MAT_Glass", "MAT_CastStone", "MAT_DoorOak", "MAT_CopperPatina"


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


# roof outer surfaces (massing.py planes)
def main_top(u):
    return RIDGE_Z - SLOPE * abs(u - RIDGE_U)


XGP = (XG["z_r"] - XG["z_e"]) / (XG["v_r"] - XG["v0"])          # 1.0 (45 deg)


def xg_top(v):
    return XG["z_r"] - XGP * abs(v - XG["v_r"])


BG_KS = (WG["z_r"] - WG["z_s"]) / (WG["v_r"] - WG["v_s"])


def bg_top(v):
    return WG["z_r"] - (BG_KS * (WG["v_r"] - v) if v <= WG["v_r"] else k_n * (v - WG["v_r"]))


def wing_top(v):
    return WING["z_r"] - (kw_s * (WING["v_r"] - v) if v <= WING["v_r"] else kw_n * (v - WING["v_r"]))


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


mat(DARK, (0.12, 0.10, 0.09), 0.8)                        # dark-brown casements, fascias, gutters, downspouts,
                                                          # garage door, lantern (shared value with 1011 / 1094)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(STONE, (0.80, 0.77, 0.69), 0.85)                      # light stone door surround, step, chimney caps (shared)
mat(OAK, (0.42, 0.27, 0.14), 0.6)                         # natural-wood front door (shared value)
mat(COPPER, (0.36, 0.52, 0.45), 0.5, 0.4)                 # verdigris copper door hood, garage lantern (shared)
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE))     # massing.py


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
        s.top = lambda sc: 99.0

    def uv(s, sc, w=0.0):
        a, b = s.a, s.b
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        tu, tv = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        return a[0] + tu * sc + tv * w, a[1] + tv * sc - tu * w

    def s_of(s, c):
        """along-wall coordinate of grid coordinate c (u for a wall running along u, v for one along v)"""
        if abs(s.a[0] - s.b[0]) > abs(s.a[1] - s.b[1]):
            return (c - s.a[0]) * (1 if s.b[0] > s.a[0] else -1)
        return (c - s.a[1]) * (1 if s.b[1] > s.a[1] else -1)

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
def casement(W, sc, width, za, zh, rows=4, cols=None, sill=True, head=True):
    """steel casement window (Street View: dark frames, leaves of 3-4 lights stacked, a mullion between leaves),
    brick rowlock sill and a soldier-course head"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    d0, d1, fw = GW, GW + 0.045, 0.05
    W.db.box(a, b, d0, d1, zh - fw, zh, DARK, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, DARK, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, DARK, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, DARK, "FL")
    cols = cols or (1 if width < 0.6 else 2 if width < 1.6 else 3)
    for k in range(1, cols):
        x = a + width * k / cols
        W.db.box(x - 0.03, x + 0.03, d0, d1 + 0.005, za + fw, zh - fw, DARK, "FLR")
    for r in range(1, rows):
        z = za + fw + (zh - za - 2 * fw) * r / rows
        W.db.box(a + fw, b - fw, d0, d0 + 0.025, z - 0.011, z + 0.011, DARK, "FTD")
    if sill:
        W.mb.box(a - 0.06, b + 0.06, GW, OFF + 0.05, za - 0.11, za, BRICK, "FTDLR")
    if head:
        hb = min(0.22, W.top(a) - zh - 0.03, W.top(b) - zh - 0.03)
        if hb > 0.08:
            W.db.box(a - 0.05, b + 0.05, OFF, OFF + 0.012, zh, zh + hb, BRICK, "FTLR")


def strip(W, p0, p1, w, wd, m, d=0.012):
    """thin strip (width wd) from p0 to p1 = (s, z) on the plane w (lead cames, scallops)"""
    ds, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(ds, dz)
    if L < 1e-4:
        return
    ns, nz = -dz / L * wd / 2, ds / L * wd / 2
    W.db.face([(p0[0] + ns, w + d, p0[1] + nz), (p1[0] + ns, w + d, p1[1] + nz), (p1[0] - ns, w + d, p1[1] - nz),
               (p0[0] - ns, w + d, p0[1] - nz)], (0, 1, 0), m)


def clip_line(a, b, za, zb, c, sgn):
    """segment of the line z = sgn*s + c inside the rectangle [a,b] x [za,zb]"""
    P = []
    for s in (a, b):
        z = sgn * s + c
        if za - 1e-6 <= z <= zb + 1e-6:
            P.append((s, z))
    for z in (za, zb):
        s = (z - c) * sgn
        if a - 1e-6 <= s <= b + 1e-6:
            P.append((s, z))
    P = sorted(set((round(p[0], 5), round(p[1], 5)) for p in P))
    return (P[0], P[-1]) if len(P) >= 2 and (P[0] != P[-1]) else None


def leaded(W, sc, width, za, zh, pitch=0.16):
    """narrow leaded sidelight with a diamond lattice (Street View head-on: dark diamond panes N of the door)"""
    casement(W, sc, width, za, zh, rows=1, cols=1, head=False)
    a, b = sc - width / 2 + 0.05, sc + width / 2 - 0.05
    z0, z1 = za + 0.05, zh - 0.05
    for sgn in (1, -1):
        c = z0 - sgn * b - 2 * width
        while c < z1 - sgn * a + 2 * width:
            seg = clip_line(a, b, z0, z1, c, sgn)
            if seg:
                strip(W, seg[0], seg[1], GW, 0.016, DARK)
            c += pitch


def oak_door(W, a, b, zs, zt):
    """natural-wood front door (Street View head-on): two columns of raised panels, a small grilled light high up"""
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, OAK)
    pw = (b - a - 0.30) / 2
    for k in range(2):
        x0 = a + 0.12 + k * (pw + 0.06)
        for z0, z1 in ((zs + 0.15, zs + 0.80), (zs + 0.90, zs + 1.45)):
            W.db.box(x0, x0 + pw, GW, GW + 0.02, z0, z1, OAK, "FTDLR")
    cx = (a + b) / 2
    W.db.box(cx - 0.16, cx + 0.16, GW, GW + 0.008, zt - 0.62, zt - 0.30, GLASS, "F")
    W.db.box(cx - 0.18, cx + 0.18, GW, GW + 0.02, zt - 0.64, zt - 0.62, OAK, "FTD")
    W.db.box(cx - 0.18, cx + 0.18, GW, GW + 0.02, zt - 0.30, zt - 0.28, OAK, "FTD")
    W.db.box(cx - 0.012, cx + 0.012, GW, GW + 0.02, zt - 0.62, zt - 0.30, DARK, "FLR")
    W.db.box(cx - 0.16, cx + 0.16, GW, GW + 0.02, zt - 0.47, zt - 0.45, DARK, "FTD")
    W.db.box(cx - 0.05, cx + 0.05, GW, GW + 0.05, zt - 0.85, zt - 0.72, DARK, "FTDLR")         # knocker
    W.db.box(b - 0.14, b - 0.08, GW, GW + 0.07, zs + 0.95, zs + 1.05, DARK, "FTDLR")          # handle
    W.mb.box(a, b, 0.0, OFF + 0.03, zs - 0.04, zs + 0.01, STONE, "FTLR")                       # threshold


def plain_door(W, sc, width, zs, zt, m=DARK, glazed=True):
    """ASSUMED back / side door: dark leaf, glazed upper half"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, m)
    if glazed:
        W.db.box(a + 0.12, b - 0.12, GW, GW + 0.01, zt - 0.95, zt - 0.15, GLASS, "F")
    W.mb.box(a, b, 0.0, OFF + 0.03, zs - 0.04, zs + 0.01, STONE, "FTLR")


def arch_door(W, sc, width, zs, z_spring, n=8):
    """round-headed doorway (NE pano: a dark arched opening at the W end of the N gable): rectangular cut to the crown,
    brick spandrels and a curved soffit fill the corners, a dark plank door at the glass plane"""
    r = width / 2
    a, b, zc = sc - r, sc + r, z_spring + r
    W.holes.append((a, b, zs, zc, "stepped"))
    W.mb.rect_w(a, b, zs, zc, GW, 1, DARK)
    arc = [(sc + r * math.cos(math.pi * k / n), z_spring + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    for k in range(n):
        (s0, z0), (s1, z1) = arc[k], arc[k + 1]
        corner = (b, zc) if s0 > sc - 1e-6 and s1 > sc - 1e-6 else (a, zc)
        W.mb.face([(s0, OFF, z0), (s1, OFF, z1), (corner[0], OFF, corner[1])], (0, 1, 0), BRICK)
        W.mb.face([(s0, GW, z0), (s1, GW, z1), (s1, OFF, z1), (s0, OFF, z0)],
                  (sc - (s0 + s1) / 2, 0, z_spring - (z0 + z1) / 2), BRICK)
    W.mb.face([(sc, OFF, zc), (b, OFF, zc), (arc[n // 2][0], OFF, arc[n // 2][1])], (0, 1, 0), BRICK)
    for k in range(n):                                                           # brick header ring (rowlock arch)
        (s0, z0), (s1, z1) = arc[k], arc[k + 1]
        q = [(s0, z0), (s1, z1), (sc + (s1 - sc) * 1.25, z_spring + (z1 - z_spring) * 1.25 + 0.0),
             (sc + (s0 - sc) * 1.25, z_spring + (z0 - z_spring) * 1.25)]
        W.db.face([(s, OFF + 0.015, z) for s, z in q], (0, 1, 0), BRICK)
    W.mb.box(a, b, 0.0, OFF + 0.03, zs - 0.04, zs + 0.01, STONE, "FTLR")


def garage_door(W, a, b, zs, zt):
    """dark-brown sectional garage door (Street View head-on): four sections, a row of lights in the top one"""
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, DARK)
    h = (zt - zs) / 4
    for k in range(1, 4):
        z = zs + h * k
        W.db.box(a + 0.03, b - 0.03, GW, GW + 0.02, z - 0.012, z + 0.012, DARK, "FTD")
    n = 8
    lw = (b - a - 0.24) / n
    for k in range(n):
        x0 = a + 0.12 + k * lw
        W.db.box(x0 + 0.03, x0 + lw - 0.03, GW, GW + 0.006, zt - h + 0.12, zt - 0.12, GLASS, "F")
    for k in range(n):                                                           # lower raised panels
        x0 = a + 0.12 + k * lw
        for j in range(3):
            z0 = zs + h * j
            W.db.box(x0 + 0.04, x0 + lw - 0.04, GW, GW + 0.015, z0 + 0.10, z0 + h - 0.10, DARK, "FTDLR")


def downspout(W, sc, z0, z1):
    W.db.box(sc - 0.04, sc + 0.04, OFF + 0.02, OFF + 0.10, z0, z1 - 0.22, DARK, "FTLR")
    W.db.box(sc - 0.09, sc + 0.09, OFF + 0.01, OFF + 0.15, z1 - 0.22, z1, DARK, "FTDLR")      # leader head


def lantern(W, sc, zb, cap=DARK, size=1.0):
    k = size
    W.db.box(sc - 0.08 * k, sc + 0.08 * k, OFF + 0.10, OFF + 0.26, zb, zb + 0.30 * k, GLASS, "FTDLR")
    W.db.box(sc - 0.10 * k, sc + 0.10 * k, OFF + 0.08, OFF + 0.28, zb + 0.30 * k, zb + 0.36 * k, cap, "FTDLR")
    W.db.box(sc - 0.05 * k, sc + 0.05 * k, OFF + 0.13, OFF + 0.23, zb + 0.36 * k, zb + 0.44 * k, cap, "FTDLR")
    W.db.box(sc - 0.10 * k, sc + 0.10 * k, OFF + 0.08, OFF + 0.28, zb - 0.06, zb, cap, "FTDLR")
    W.db.box(sc - 0.03, sc + 0.03, OFF, OFF + 0.12, zb + 0.15, zb + 0.22, DARK, "FTDLR")      # wall arm


def wall(name, side, a, b, ext, top_fn, build=None, brk=(), z0=None):
    """one elevation: top_fn(u, v) = skin top; ext = (start, end) extension (+OFF at convex corners, -OFF at concave
    ones, as the along-wall offset), brk = grid coordinates of the top line's kinks"""
    W = Wall(name, a, b)
    W.top = (lambda s, f=top_fn: f(*W.uv(s))) if callable(top_fn) else (lambda s, c=top_fn: c)
    if build:
        build(W)
    skin(W, -ext[0], W.L + ext[1], Z_BASE if z0 is None else z0, W.top, BRICK, breaks=[W.s_of(c) for c in brk])
    emit(W, side)
    return W


# ================================================================== E FRONT (Devonshire Rd)
def b_garage_e(W):
    g = W.ground(1.5)
    S = W.s_of
    garage_door(W, S(131.65), S(134.15), g + 0.02, g + 2.20)
    lantern(W, S(132.75), g + 2.32, cap=COPPER, size=0.9)                      # green coach lantern over the door
    downspout(W, S(134.25) - 0.02, g - 0.05, GAR["z_e"] - 0.02)
    print("garage door grade", round(g, 2))


def b_s_front(W):
    S = W.s_of
    casement(W, S(137.95), 1.10, UP[0], 14.12)                                 # tight under the eave (head-on)
    casement(W, S(137.55), 1.30, 9.85, 11.25)
    downspout(W, S(134.55), W.ground(0.2) - 0.05, MAIN_ES_SOF)


def b_xg_s(W):
    casement(W, W.s_of(131.50), 0.42, 13.00, 14.00, rows=4, cols=1)           # narrow light in the S return (SE view)


DOOR = (142.00, 143.00)
SUR = 0.16                                                                    # stone jamb width


def b_xg_e(W):
    S = W.s_of
    a, b = S(DOOR[0]), S(DOOR[1])
    oak_door(W, a, b, Z_TH, 11.40)
    # light stone surround: jambs + lintel, 0.07 proud of the brick
    for x0, x1 in ((a - SUR, a), (b, b + SUR)):
        W.mb.box(x0, x1, OFF, OFF + 0.07, Z_TH - 0.02, 11.42, STONE, "FTLR")
    W.mb.box(a - SUR - 0.03, b + SUR + 0.03, OFF, OFF + 0.08, 11.40, 11.62, STONE, "FTDLR")
    leaded(W, S(143.60), 0.40, 10.00, 11.25)
    casement(W, S(142.45), 1.10, 12.90, 14.40)                                # rises into the gable
    lantern(W, S(141.42), 10.90)                                              # black lantern S of the door
    downspout(W, 0.10, W.ground(0.10) - 0.05, XG["z_e"] - 0.05)
    downspout(W, W.L - 0.10, W.ground(W.L - 0.10) - 0.05, XG["z_e"] - 0.05)


def b_n_front(W):
    S = W.s_of
    casement(W, S(145.80), 1.00, 11.70, 12.68, rows=3)                        # high stair / landing window
    g = W.ground(S(145.8))
    casement(W, S(145.80), 0.80, g + 0.08, g + 0.42, rows=1, sill=False, head=False)   # basement light
    downspout(W, S(149.45), W.ground(W.L - 0.15) - 0.05, Z_EN - 0.05)


MAIN_ES_SOF = Z_ES - T


def facade_e():
    wall("Garage_E", "E", (GAR["w_u1"], GAR["w_v0"]), (GAR["w_u1"], GAR["v1"]), (OFF, -OFF - 0.05), GAR["z_e"],
         b_garage_e)
    wall("S_Front", "E", (MAIN["u1_s"], MAIN["v0"]), (MAIN["u1_s"], XG["w_v0"]), (OFF, -OFF), MAIN_ES_SOF, b_s_front)
    wall("XG_S", "S", (MAIN["u1_s"], XG["w_v0"]), (XG["u_face"], XG["w_v0"]), (-OFF, OFF), XG["z_e"] - T, b_xg_s)
    xg_und = lambda u, v: max(XG["z_e"] - T, xg_top(v) - RT - 0.02)
    wall("XG_E", "E", (XG["u_face"], XG["w_v0"]), (XG["u_face"], XG["w_v1"]), (OFF, OFF), xg_und, b_xg_e,
         brk=[XG["v_r"]])
    wall("XG_N", "N", (XG["u_face"], XG["w_v1"]), (XG["w_u0"], XG["w_v1"]), (OFF, 0.0), XG["z_e"] - T)
    wall("N_Front", "E", (MAIN["u1_n"], XG["w_v1"]), (MAIN["u1_n"], NE["v"]), (-OFF, OFF), Z_EN - T, b_n_front)


# ================================================================== N side
def b_n_gable(W):
    S = W.s_of
    casement(W, S(127.85), 0.95, UP[0], UP[1])
    casement(W, S(127.85), 0.95, *GR)
    casement(W, S(127.75), 0.34, 15.55, 16.25, rows=3, cols=1, head=False)     # narrow attic light under the ridge
    g = W.ground(S(126.45))
    arch_door(W, S(126.45), 0.90, g + 0.05, g + 1.80)
    downspout(W, W.L - 0.12, W.ground(W.L - 0.12) - 0.05, Z_W - 0.05)
    print("N arch door grade", round(g, 2))


def facade_n():
    wall("NE_N", "N", (MAIN["u1_n"], NE["v"]), (NE["u"], NE["v"]), (OFF, -OFF), lambda u, v: main_top(u) - 0.01)
    wall("NE_E", "E", (NE["u"], NE["v"]), (NE["u"], MAIN["v1"]), (-OFF, OFF), z_ne - 0.02)
    wall("N_Gable", "N", (NE["u"], MAIN["v1"]), (MAIN["u0"], MAIN["v1"]), (OFF, OFF),
         lambda u, v: main_top(u) - RT - 0.04, b_n_gable, brk=[RIDGE_U])


# ================================================================== S gable (above the garage; never seen, no openings)
def facade_s():
    wall("S_Gable", "S", (MAIN["u0"], MAIN["v0"]), (MAIN["u1_s"], MAIN["v0"]), (OFF, OFF),
         lambda u, v: main_top(u) - RT - 0.04, brk=[RIDGE_U])

    def b(W):                                                                  # ASSUMED small window to the lot
        g = W.ground(W.L / 2)
        casement(W, W.s_of(GAR["u_r"]), 0.90, g + 1.10, g + 2.00, rows=3)
    wall("Garage_S", "S", (GAR["w_u0"], GAR["w_v0"]), (GAR["w_u1"], GAR["w_v0"]), (OFF, OFF), GAR["z_e"], b)


# ================================================================== W (back): all openings ASSUMED (never seen)
def facade_w():
    def b_main_wn(W):
        casement(W, W.s_of(149.00), 0.80, 13.05, 14.20, rows=3)
    wall("Main_W_N", "W", (MAIN["u0"], MAIN["v1"]), (MAIN["u0"], WG["w_v1"]), (OFF, 0.0), Z_W - T, b_main_wn)

    def b_wing_n(W):
        for u in (122.30, 124.00):
            casement(W, W.s_of(u), 0.90, GR[0], 11.20, rows=3)
        downspout(W, W.L - 0.12, W.ground(W.L - 0.12) - 0.05, WING["z_e"] - 0.05)
    wall("Wing_N", "N", (MAIN["u0"], WING["w_v1"]), (WING["w_u0"], WING["w_v1"]), (-OFF, OFF), zwn, b_wing_n)

    def b_wing_w(W):
        casement(W, W.s_of(WING["v_r"]), 1.20, GR[0], 11.20, rows=3)
    wall("Wing_W", "W", (WING["w_u0"], WING["w_v1"]), (WING["w_u0"], WING["w_v0"]), (OFF, OFF),
         lambda u, v: wing_top(v) - RT - 0.04, b_wing_w, brk=[WING["v_r"]])
    wall("Wing_S", "S", (WING["w_u0"], WING["w_v0"]), (BAY["u0"], WING["w_v0"]), (OFF, -OFF), zws)

    def b_bay_w(W):
        casement(W, W.s_of((BAY["v0"] + WING["w_v0"]) / 2), 1.90, GR[0], 11.35, rows=4, cols=3)
    wall("Bay_W", "W", (BAY["u0"], WING["w_v0"]), (BAY["u0"], BAY["v0"]), (-OFF, OFF), BAY["z1"], b_bay_w)

    def b_bay_s(W):
        casement(W, W.s_of(122.10), 0.70, GR[0], 11.35, rows=4)
    wall("Bay_S", "S", (BAY["u0"], BAY["v0"]), (WG["w_u0"], BAY["v0"]), (OFF, -OFF), BAY["z1"], b_bay_s)

    def b_bg_w(W):
        casement(W, W.s_of(WG["v_r"]), 0.90, UP[0], 14.15)
    wall("BG_W", "W", (WG["w_u0"], WG["v_n"]), (WG["w_u0"], WG["w_v0"]), (0.0, OFF),
         lambda u, v: bg_top(v) - RT - 0.04, b_bg_w, brk=[WG["v_r"]])
    wall("BG_S", "S", (WG["w_u0"], WG["w_v0"]), (MAIN["u0"], WG["w_v0"]), (OFF, 0.0), WG["z_s"] - T)

    uw_l = LEAN["u0"] + 0.20
    lean_top = LEAN["z_out"] + LEAN["slope"] * 0.20 - T - 0.06

    def b_lean_w(W):
        g = W.ground(W.s_of(140.55))
        plain_door(W, W.s_of(140.55), 0.90, g + 0.15, g + 2.20)
        for v in (138.30, 136.00):
            casement(W, W.s_of(v), 1.00, GR[0], 11.20, rows=3)
        downspout(W, W.L - 0.12, W.ground(W.L - 0.12) - 0.05, lean_top)
        LEAN_DOOR.append((g, g + 0.15))
    wall("Lean_W", "W", (uw_l, LEAN["v1"]), (uw_l, LEAN["v0"]), (-OFF, OFF), lean_top, b_lean_w)
    wall("Lean_S", "S", (uw_l, LEAN["v0"]), (GAR["w_u0"], LEAN["v0"]), (OFF, 0.0), lean_top)

    def b_main_ws(W):
        for v in (139.60, 136.60):
            casement(W, W.s_of(v), 0.90, 13.05, 14.20, rows=3)
    wall("Main_W_S", "W", (MAIN["u0"], WG["w_v0"]), (MAIN["u0"], MAIN["v0"]), (-OFF, OFF), Z_W - T, b_main_ws)

    def b_garage_w(W):
        g = W.ground(W.s_of(133.10))
        plain_door(W, W.s_of(133.10), 0.85, g + 0.08, g + 2.08, glazed=True)
    wall("Garage_W", "W", (GAR["w_u0"], GAR["v1"]), (GAR["w_u0"], GAR["w_v0"]), (-OFF, OFF), GAR["z_e"], b_garage_w)


LEAN_DOOR = []
facade_e()
facade_n()
facade_s()
facade_w()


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
    up = lambda s0, z0, s1, z1: (-(z1 - z0), s1 - s0)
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
    for s, z, sg in ((top_pts[0][0], top_pts[0][1], -1), (top_pts[-1][0], top_pts[-1][1], 1)):
        n3 = (0, sg, 0) if axis == "u" else (sg, 0, 0)
        fxyz(mb, [P(a0, s, z - t), P(a1, s, z - t), P(a1, s, z), P(a0, s, z)], n3, m_bot)
    fxyz(mb, [P(a0, s, z) for s, z in poly], tuple(-c for c in ax), m_cap0)
    fxyz(mb, [P(a1, s, z) for s, z in poly], ax, m_cap1)


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roofs (collide), roof detail

# ================================================================== ENTRY: front step, copper hood
U_SKIN = XG["u_face"] + OFF
g_door = gz(XG["u_face"] + 1.2, sum(DOOR) / 2)
n_st = max(1, math.ceil((Z_TH - 0.02 - g_door) / 0.18 - 0.05))
rise = (Z_TH - 0.02 - g_door) / n_st
for k in range(n_st):                                    # stone step(s) out from the door (Street View: one step)
    gbox(ent, U_SKIN, U_SKIN + 0.62 + 0.30 * k, DOOR[0] - SUR - 0.12, DOOR[1] + SUR + 0.12,
         g_door - 0.30, Z_TH - 0.02 - rise * k, STONE, "SNET")
print("FRONT STEP grade", round(g_door, 2), "steps", n_st, "rise", round(rise, 3))

# copper hood (Street View: bell-cast, peaked in the middle, flaring at the sides, scalloped valance; lidar returns
# z 11.65-11.79 at u 132.66-132.79 = its lower flanks): v 141.6-143.7, 0.5 m out from the brick. Review fix: scaled on
# the door, the valance comes down onto the lintel (top z 11.62) and the peak is at ~12.45, so the hood is ~0.9 m tall
# (ratio ~0.5) with steeper flanks; the flank ends sit at z 11.64 and the scallops hang just in front of the lintel.
HV0, HV1 = 141.62, 143.68
HC = (HV0 + HV1) / 2
HU1 = U_SKIN + 0.50
H_END, H_PEAK = 11.64, 12.45
prof = []
for d in (-1.0, -0.82, -0.62, -0.42, -0.22, 0.0, 0.22, 0.42, 0.62, 0.82, 1.0):
    zz = H_END + (H_PEAK - H_END) * (1 - abs(d)) ** 1.35          # concave (bell-cast) flanks
    prof.append((HC + d * (HV1 - HV0) / 2, zz))
gprism(ent_d, prof, 0.035, U_SKIN - 0.02, HU1, "u", COPPER, COPPER, COPPER, COPPER)
# closed underside: copper tympanum on the brick from the lintel top (z 11.62) up to the hood's underside, so no brick
# shows between the lintel and the hood
Z_LIN = 11.62
tym = [(U_SKIN + 0.004, v, max(z - 0.035, Z_LIN)) for v, z in prof]
fxyz(ent_d, [(U_SKIN + 0.004, HV0, Z_LIN), (U_SKIN + 0.004, HV1, Z_LIN)] + tym[::-1], (1, 0, 0), COPPER)
# scalloped valance under the flared ends and along the front rim
for vs, sgn in ((HV0, 1), (HV1, -1)):
    v0, v1 = sorted((vs, vs + 0.012 * sgn))
    gbox(ent_d, U_SKIN, HU1, v0, v1, H_END - 0.035 - 0.07, H_END - 0.035, COPPER, "SNEWD")
    n = 4
    for k in range(n):
        uc = U_SKIN + (HU1 - U_SKIN) * (k + 0.5) / n
        r = (HU1 - U_SKIN) / n / 2
        z0 = H_END - 0.035 - 0.07
        pts = [(uc + r * math.cos(math.pi + math.pi * j / 4), (vs + vs + 0.012 * sgn) / 2, z0 + r * 0.8 *
                math.sin(math.pi + math.pi * j / 4)) for j in range(5)]
        fxyz(ent_d, pts, (0, -sgn, 0), COPPER)
for k in range(len(prof) - 1):
    (v0, z0), (v1, z1) = prof[k], prof[k + 1]
    zb0, zb1 = z0 - 0.035, z1 - 0.035
    fxyz(ent_d, [(HU1 + 0.012, v0, zb0), (HU1 + 0.012, v1, zb1), (HU1 + 0.012, v1, zb1 - 0.06),
                 (HU1 + 0.012, v0, zb0 - 0.06)], (1, 0, 0), COPPER)
    vm, zm = (v0 + v1) / 2, (zb0 + zb1) / 2 - 0.06
    fxyz(ent_d, [(HU1 + 0.012, v0, zb0 - 0.06), (HU1 + 0.012, v1, zb1 - 0.06), (HU1 + 0.012, vm, zm - 0.05)],
         (1, 0, 0), COPPER)
# ridge roll on the hood
gbox(ent_d, U_SKIN, HU1 + 0.02, HC - 0.025, HC + 0.025, prof[5][1] - 0.01, prof[5][1] + 0.035, COPPER, "SNEWT")

# back door and garage side door steps (ASSUMED)
if LEAN_DOOR:
    g, zs = LEAN_DOOR[0]
    ul = LEAN["u0"] + 0.20 - OFF
    gbox(ent, ul - 0.75, ul, 140.55 - 0.65, 140.55 + 0.65, g - 0.25, zs - 0.02, STONE, "SNWT")

# ================================================================== ROOFS
# chimney caps (Street View: plain stacks with a corbelled course and a thin stone cap; no pots visible). The cap sits
# on the stack top so it never z-fights the massing top.
for ch in (CHIM_S, CHIM_F):
    u0, u1, v0, v1, z1 = ch["u0"], ch["u1"], ch["v0"], ch["v1"], ch["z1"]
    gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.42, z1 - 0.28, BRICK, "SNEWTD")
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, z1, z1 + 0.07, STONE, "SNEWT")

# front chimney cricket (NOTES.md, both panos: a small shingled saddle on the stack's uphill (W) side with metal
# flashing where the stack meets the slope): level ridge along u from the stack's W face back to where it dies into
# the slope, two shingle faces down to the slope at the stack's S and N corners
cu0, cv0, cv1 = CHIM_F["u0"], CHIM_F["v0"], CHIM_F["v1"]
cvm = (cv0 + cv1) / 2
cz = main_top(cu0) + 0.36                                      # ridge height at the stack face
cua = RIDGE_U + (RIDGE_Z - cz) / SLOPE                          # where that level meets the slope (u ~129.6)
fxyz(rd, [(cua, cvm, cz + 0.01), (cu0 + 0.01, cv0, main_top(cu0) + 0.01), (cu0 + 0.01, cvm, cz)], (0, -1, 1),
     SHINGLE)
fxyz(rd, [(cua, cvm, cz + 0.01), (cu0 + 0.01, cvm, cz), (cu0 + 0.01, cv1, main_top(cu0) + 0.01)], (0, 1, 1),
     SHINGLE)
# dark metal step flashing round the stack where it meets the slope (S/N faces following the slope, apron on the E
# face; the W face is covered by the cricket)
for vf, sg in ((cv0, -1), (cv1, 1)):
    va, vb = sorted((vf, vf + 0.03 * sg))
    pts = [(cu0, main_top(cu0) + 0.12), (CHIM_F["u1"] + 0.03, main_top(CHIM_F["u1"] + 0.03) + 0.12)]
    gprism(rd, pts, 0.16, va, vb, "v", DARK, DARK, DARK, DARK)
gbox(rd, CHIM_F["u1"], CHIM_F["u1"] + 0.03, cv0 - 0.03, cv1 + 0.03, main_top(CHIM_F["u1"]) - 0.04,
     main_top(CHIM_F["u1"]) + 0.12, DARK, "SNEWT")

# main gable rakes out to the lidar verges (v 134.20 / 150.45), dark rake boards
# S rake: stops against the E and W sides of the S chimney breast (review: the breast stands proud of the verge)
SB = MS["CHIM_SB"]
gprism(rf, [(ROOF["u0"], Z_W), (SB["u0"], main_top(SB["u0"]))], RT, ROOF["v0"], MAIN["v0"], "v",
       SHINGLE, DARK, DARK, BRICK)
gprism(rf, [(SB["u1"], main_top(SB["u1"])), (ROOF["u1_s"], Z_ES)], RT, ROOF["v0"], MAIN["v0"], "v",
       SHINGLE, DARK, DARK, BRICK)
# breast shoulder: thin sloped stone weathering on the step-in, and a corbelled brick course under the shaft cap
# matches the stack; the coping overhangs the breast's S and side faces by 0.04 m
gprism(rf, [(SB["v0"] - 0.04, SB["z_out"] + 0.05), (CHIM_S["v0"], SB["z_out"] + 0.05 + (SB["z_in"] - SB["z_out"]) *
            (CHIM_S["v0"] - SB["v0"] + 0.04) / (SB["v1"] - SB["v0"] + 0.04))], 0.07, SB["u0"] - 0.04, SB["u1"] + 0.04,
       "u", STONE, STONE, STONE, STONE)
gprism(rf, [(ROOF["u0"], Z_W), (RIDGE_U, RIDGE_Z), (NE["u"], z_ne)], RT, MAIN["v1"], ROOF["v1"], "v",
       SHINGLE, DARK, BRICK, DARK)
# front cross gable rake (0.2 m over the gable face), back gable rake (u 122.55), wing rake (u 120.60)
gprism(rf, [(XG["v0"], XG["z_e"]), (XG["v_r"], XG["z_r"]), (XG["v1"], XG["z_e"])], RT, XG["u_face"],
       XG["u_face"] + 0.20, "u", SHINGLE, DARK, BRICK, DARK)
gprism(rf, [(WG["v_s"], WG["z_s"]), (WG["v_r"], WG["z_r"]), (WG["v_n"], WG["z_n"])], RT, WG["u0"], WG["w_u0"], "u",
       SHINGLE, DARK, DARK, BRICK)
gprism(rf, [(WING["v0"], WING["z_e"]), (WING["v_r"], WING["z_r"]), (WING["v1"], WING["z_e"])], RT, WING["u0"],
       WING["w_u0"], "u", SHINGLE, DARK, DARK, BRICK)
# NE notch: the N-section slope ends flush on the brick notch wall (no verge): metal flashing along its top; the NW
# roof piece's cut edge at u 130.30 gets a fascia
pts = [(u, main_top(u) + 0.03) for u in (NE["u"], 131.2, MAIN["u1_n"] + OFF)]
gprism(rd, pts, 0.07, NE["v"] - 0.03, NE["v"] + OFF + 0.03, "v", DARK, DARK, DARK, DARK)
gbox(rd, NE["u"], NE["u"] + OFF + 0.04, NE["v"], ROOF["v1"], z_ne - 0.20, z_ne + 0.01, DARK, "SNEWD")


def eave(u_e, z_e, v0, v1, sgn, gutter=True):
    """dark fascia at an eave edge running along v (sgn = outward u direction) and a K-style gutter"""
    a, b = sorted((u_e, u_e + sgn * 0.03))
    gbox(rd, a, b, v0, v1, z_e - 0.17, z_e + 0.01, DARK, "SNEWD")
    if gutter:
        a, b = sorted((u_e + sgn * 0.03, u_e + sgn * 0.15))
        gbox(rd, a, b, v0, v1, z_e - 0.16, z_e - 0.01, DARK, "SNEWTD")


def eave_v(v_e, z_e, u0, u1, sgn, gutter=True):
    a, b = sorted((v_e, v_e + sgn * 0.03))
    gbox(rd, u0, u1, a, b, z_e - 0.17, z_e + 0.01, DARK, "SNEWD")
    if gutter:
        a, b = sorted((v_e + sgn * 0.03, v_e + sgn * 0.15))
        gbox(rd, u0, u1, a, b, z_e - 0.16, z_e - 0.01, DARK, "SNEWTD")


eave(ROOF["u0"], Z_W, ROOF["v0"], WG["v_s"], -1)                                   # main W eave S of the back gable
eave(ROOF["u0"], Z_W, WG["v_n"], ROOF["v1"], -1)                                   # and N of its catslide
eave(ROOF["u1_s"], Z_ES, ROOF["v0"], XG["v0"], 1)                                  # S-section front eave
eave(ROOF["u1_n"], Z_EN, XG["w_v1"], NE["v"], 1)                                   # N-section low front eave
u_xs = RIDGE_U + (RIDGE_Z - XG["z_e"]) / SLOPE                                      # front gable eave meets the slope
eave_v(XG["v0"], XG["z_e"], ROOF["u1_s"], XG["u_face"] + 0.20, -1)
eave_v(XG["v1"], XG["z_e"], u_xs, XG["u_face"] + 0.20, 1)
u_bs = RIDGE_U - (RIDGE_Z - WG["z_s"]) / SLOPE
eave_v(WG["v_s"], WG["z_s"], WG["u0"], u_bs, -1)                                   # back gable S eave
eave_v(WING["v1"], WING["z_e"], WING["u0"], MAIN["u0"], 1)                         # wing N eave
eave_v(WING["v0"], WING["z_e"], WING["u0"], BAY["u0"] - OFF - 0.02, -1)            # wing S eave W of the bay
eave(LEAN["u0"], LEAN["z_out"], LEAN["v0"], LEAN["v1"], -1)                        # lean-to eave
eave(GAR["u1"], GAR["z_e"], GAR["v0"], GAR["v1"] - 0.05, 1)                        # garage hip eaves
eave(GAR["u0"], GAR["z_e"], GAR["v0"], GAR["v1"] - 0.05, -1)
eave_v(GAR["v0"], GAR["z_e"], GAR["u0"], GAR["u1"], -1)
# bay: flat roof with a dark metal coping
gbox(rf, BAY["u0"] - OFF - 0.05, WG["w_u0"], BAY["v0"] - OFF - 0.05, WING["w_v0"], BAY["z1"] - 0.10, BAY["z1"] + 0.05,
     DARK, "SNEWTD")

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
