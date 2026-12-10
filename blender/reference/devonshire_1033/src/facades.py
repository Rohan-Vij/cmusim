# 1033 Devonshire Road (CMU; OSM way/544174651): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1033.blend \
#       --python blender/reference/devonshire_1033/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1033_MASSING; no verify / save), 2. rebuilds every other child collection
# of DEVONSHIRE_1033 (FACADE_W / N / S / E, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall with openings gets a brick skin OFF proud of its massing face (OFF_G on the main gables, whose rakes overhang
# only 0.07 m), with the openings recessed back to the glass, so the massing stays the shadow / collider source and the
# lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View May 2008, pano 0GLNuZL-EkysXk7aedYdUA at 40.4462645,-79.9438174 (world 142.7, 140.4), heading 85,
#     vfov 40: the W front almost head-on, before the front-lawn tree grew. Positions read off with a pinhole model
#     (yaw corrected +2.6 deg so the NW corner lands on the lidar N wall v 145.38; zcam 11.4 = road + 2.5).
#   Street View Sep 2023, pano at 40.4464105,-79.9438038, heading 110: the front from the NW (current paint: the giant
#     pilasters and the door surround are taupe now, white in 2008), the N wall's front ground window.
#   Street View Nov 2017, pano at 40.4460062,-79.9437228, heading 60: the S gable from the SW (2nd-floor and attic
#     windows flanking the chimney, the light-roofed SE addition with a white-framed window, the open S strip).
#   Nov 2020 (40.4462428,-79.9437816): the front through the tree, confirms the 2008 layout and the slate roof.
#   Not seen at street level (ASSUMED, marked below): the E side, the wing, the NE entry, the S gable's ground floor.
# Frames: G = building grid (massing.py): u east (away from the street), v north, TH = +0.9 deg. Z = NAVD88 - 272.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1033", "DEVONSHIRE_1033"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, DEM = MS["G"], MS["dem"]
UW, UE, VS, VN = MS["MAIN_WALL"]                    # 162.50 / 170.95 / 133.22 / 145.38
MAIN_PLANES, XG_PLANES, WING_PLANES = MS["MAIN_PLANES"], MS["XG_PLANES"], MS["WING_PLANES"]
FASCIA_D, Z_BASE = MS["FASCIA_D"], MS["Z_BASE"]
Z_SOF = MS["Z_MAIN_SOFFIT"]                         # 14.54: main eave soffit = top of the eave walls
WING_WALL, WING_EAVE_V, WING_RAKE_U = MS["WING_WALL"], MS["WING_EAVE_V"], MS["WING_RAKE_U"]
XG_WALL_V, XG_EAVE_V = MS["XG_WALL_V"], MS["XG_EAVE_V"]
LEANTO, LEANTO_S = MS["LEANTO"], MS["LEANTO_S"]
PL_E, PL_S = MS["LEANTO_PLANE_E"], MS["LEANTO_PLANE_S"]
CANOPY, CANOPY_PLANE, CANOPY_T, WING_RECESS = MS["CANOPY"], MS["CANOPY_PLANE"], MS["CANOPY_T"], MS["WING_RECESS"]
STACKS = {s[0]: s for s in MS["STACKS"]}
plane_z, ridge_of = MS["plane_z"], MS["ridge_of"]

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
OFF_G, GW_G = 0.045, 0.012      # main gables: the rakes overhang the gable walls by only 0.07 m
FF = 9.72                       # front door sill (2008 head-on: threshold 9.67, brick landing)
GR = (9.83, 11.62)              # front ground windows (head-on: 9.78 / 11.65; 1.05 wide, 6/6)
UP = (13.02, 14.34)             # 2nd-floor windows (13.01-14.46; heads just under the frieze)
FRIEZE = 14.36                  # bottom of the white frieze board under the boxed cornice (soffit 14.54)
VC = 139.50                     # centre of the front composition (head-on: door 139.55, pilasters 139.57)
Z_WSOF = min(plane_z((WING_PLANES[0][1], 0, WING_PLANES[0][0]), 0, WING_EAVE_V[0]),
             plane_z((WING_PLANES[1][1], 0, WING_PLANES[1][0]), 0, WING_EAVE_V[1])) - FASCIA_D   # wing soffit 12.77

BRICK, SLATE, WHITE, SHING, MEMB = "MAT_BrickRed", "MAT_Slate", "MAT_TrimWhite", "MAT_RoofShingleBrown", "MAT_RoofMembrane"
GLASS, GREEN, TAUPE = "MAT_Glass", "MAT_WindowFrameGreen", "MAT_TrimTaupe"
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




def roof_top(planes, s):        # outer surface of a two-plane gable roof (planes as (a, b): z = a s + b)
    return min(a * s + b for a, b in planes)


def lean_top(u, v):             # SE addition roof (convex hull of the two fitted planes = their minimum)
    return min(plane_z(PL_E, u, v), plane_z(PL_S, u, v))


# ------------------------------------------------------------------ materials (8: shared names / values)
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
mat(GREEN, (0.10, 0.22, 0.17), 0.6)                       # shutters, gutters, downspouts, lantern (shared value)
mat(TAUPE, (0.55, 0.52, 0.45), 0.7)                       # giant pilasters and door surround (2023 paint)
assert all(n in bpy.data.materials for n in (BRICK, SLATE, WHITE, SHING, MEMB))     # massing.py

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




def mkwall(name, a, b, off=OFF, gw=GW):
    w = Wall(name, a, b)
    w.off, w.gw = off, gw
    return w


# ------------------------------------------------------------------ openings
MUNTINS = False     # review: Sep 2023 Street View shows 1/1 two-sash windows (frame + meeting rail, no grids)


def sash(W, a, b, za, zh, cols=3, rows=2):
    """white double-hung sash: frame + meeting rail; with MUNTINS also cols x rows lights in each sash (6/6 = 3 x 2)"""
    d0 = W.gw
    d1 = d0 + 0.05
    fw = 0.06
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    zm = (za + zh) / 2
    W.db.box(a + fw, b - fw, d0, d1 + 0.02, zm - 0.035, zm + 0.035, WHITE, "FTD")
    mt = 0.022
    if not MUNTINS:
        return
    for z0, z1 in ((za + fw, zm - 0.035), (zm + 0.035, zh - fw)):
        for k in range(1, cols):
            x = a + fw + (b - a - 2 * fw) * k / cols
            W.db.box(x - mt / 2, x + mt / 2, d0, d0 + 0.03, z0, z1, WHITE, "FLR")
        for k in range(1, rows):
            z = z0 + (z1 - z0) * k / rows
            W.db.box(a + fw, b - fw, d0, d0 + 0.03, z - mt / 2, z + mt / 2, WHITE, "FTD")


def shutters(W, a, b, za, zh, sw):
    """dark green louvred shutters either side (Street View 2008 / 2023: full sash height): panel, stiles, mid rail"""
    o = W.off
    for x0, x1 in ((a - 0.04 - sw, a - 0.04), (b + 0.04, b + 0.04 + sw)):
        W.db.box(x0, x1, o, o + 0.03, za - 0.02, zh + 0.02, GREEN, "FTDLR")
        zz = (za + zh) / 2
        W.db.box(x0 + 0.04, x1 - 0.04, o + 0.03, o + 0.045, zz - 0.04, zz + 0.04, GREEN, "FTD")
        for xs in (x0, x1 - 0.05):
            W.db.box(xs, xs + 0.05, o + 0.03, o + 0.045, za - 0.02, zh + 0.02, GREEN, "FLR")


def window(W, sc, width, za, zh, shut=0.0, cols=3, rows=2, sill=True):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, W.gw, 1, GLASS)
    sash(W, a, b, za, zh, cols, rows)
    if sill:                                                                                    # rowlock brick sill
        W.mb.box(a - 0.05, b + 0.05, W.gw, W.off + 0.06, za - 0.10, za, BRICK, "FTDLR")
    if shut:
        shutters(W, a, b, za, zh, shut)


def opening(W, sc, width, za, zh):
    """porch opening (screened / glazed, dark) with a white frame"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, W.gw, 1, GLASS)
    fw = 0.05
    for x0, x1, z0, z1, s in ((a, b, zh - fw, zh, "FD"), (a, b, za, za + fw, "FT"), (a, a + fw, za, zh, "FR"),
                              (b - fw, b, za, zh, "FL")):
        W.db.box(x0, x1, W.gw, W.gw + 0.05, z0, z1, WHITE, s)


def door(W, sc, width, zs, zt, glass_top=True):
    """wood panelled door (2008 head-on: stained wood with a small light high up); white back doors elsewhere"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, W.gw, 1, SHING)
    if glass_top:
        W.db.box(a + 0.22, b - 0.22, W.gw, W.gw + 0.01, zt - 0.62, zt - 0.25, GLASS, "F")
    for z0, z1 in ((zs + 0.15, zs + 0.80), (zs + 0.90, zt - 0.72)):
        W.db.box(a + 0.13, b - 0.13, W.gw, W.gw + 0.02, z0, z1, SHING, "FTDLR")
    W.db.box(b - 0.15, b - 0.10, W.gw, W.gw + 0.07, zs + 0.95, zs + 1.02, GREEN, "FTDLR")      # knob
    W.db.box(a - 0.06, a, W.gw, W.gw + 0.05, zs, zt + 0.06, WHITE, "FL")                       # frame
    W.db.box(b, b + 0.06, W.gw, W.gw + 0.05, zs, zt + 0.06, WHITE, "FR")
    W.db.box(a, b, W.gw, W.gw + 0.05, zt, zt + 0.06, WHITE, "FD")


def downspout(W, sc, z0, z1, m=GREEN):
    W.db.box(sc - 0.04, sc + 0.04, W.off + 0.02, W.off + 0.10, z0, z1, m, "FTLR")


def cornice_return(W, s_corner, sign, z_top, length=0.45):
    """short return of the boxed front cornice onto the gable (Street View 2017 S gable: white returns at the corners)"""
    a, b = sorted((s_corner, s_corner + sign * length))
    W.db.box(a, b, W.off, W.off + 0.20, FRIEZE, z_top, WHITE, "FTDLR")
    W.db.box(a, b, W.off + 0.20, W.off + 0.30, z_top - 0.10, z_top, WHITE, "FTDLR")


def fascia_band(W, s0, s1, top_fn, breaks=(), h=0.17):
    """white fascia along a sloping roof edge drawn by top_fn(s) (SE addition, which has no boxed overhang)"""
    xs = sorted({s0, s1} | {x for x in breaks if s0 < x < s1})
    w1 = W.off + 0.04
    for sa, sb in zip(xs, xs[1:]):
        ta, tb = top_fn(sa) + 0.01, top_fn(sb) + 0.01
        W.db.face([(sa, w1, ta - h), (sb, w1, tb - h), (sb, w1, tb), (sa, w1, ta)], (0, 1, 0), WHITE)
        W.db.face([(sa, 0.0, ta), (sa, w1, ta), (sb, w1, tb), (sb, 0.0, tb)], (0, 0, 1), WHITE)
        W.db.face([(sa, W.off, ta - h), (sb, W.off, tb - h), (sb, w1, tb - h), (sa, w1, ta - h)], (0, 0, -1), WHITE)
    for s, sg in ((s0, -1), (s1, 1)):
        t = top_fn(s) + 0.01
        W.db.face([(s, W.off, t - h), (s, w1, t - h), (s, w1, t), (s, W.off, t)], (sg, 0, 0), WHITE)


# ================================================================== W FRONT (Devonshire Rd, outward -u)
V_SIDE = 3.33                   # side-bay windows at VC +- 3.33 (head-on: 142.95 / 136.27)
V_PIL = 1.17                    # giant pilasters at VC +- 1.17, 0.30 wide (head-on 140.74 / 138.40)


def facade_w():
    w = mkwall("W", (UW, VN), (UW, VS))                       # s = VN - v
    S = lambda v: VN - v
    L = w.L
    for v in (VC + V_SIDE, VC - V_SIDE):
        window(w, S(v), 1.05, *GR, shut=0.50)
        window(w, S(v), 1.05, *UP, shut=0.50)
    window(w, S(VC), 0.75, 13.30, 14.30, shut=0.36)           # centre window over the door
    # door in a pedimented surround (2008: white; 2023: taupe like the pilasters)
    door(w, S(VC), 0.80, FF, 11.68)
    o = w.off
    sc = S(VC)
    for x0, x1 in ((sc - 0.64, sc - 0.46), (sc + 0.46, sc + 0.64)):              # surround pilasters
        w.mb.box(x0, x1, o, o + 0.08, FF - 0.02, 11.72, TAUPE, "FLR")
        w.mb.box(x0 - 0.02, x1 + 0.02, o, o + 0.10, FF - 0.02, FF + 0.20, TAUPE, "FTLR")
    w.mb.box(sc - 0.46, sc + 0.46, o, o + 0.04, 11.68, 11.72, TAUPE, "FD")
    w.mb.box(sc - 0.70, sc + 0.70, o, o + 0.12, 11.72, 12.04, TAUPE, "FTDLR")                 # entablature
    w.mb.box(sc - 0.76, sc + 0.76, o, o + 0.17, 12.04, 12.10, TAUPE, "FTDLR")                 # cornice
    pk, wb, d = 12.48, 0.76, o + 0.17
    w.mb.face([(sc - wb + 0.10, o + 0.12, 12.10), (sc + wb - 0.10, o + 0.12, 12.10), (sc, o + 0.12, pk - 0.09)],
              (0, 1, 0), TAUPE)                                                               # tympanum
    for sg in (-1, 1):                                                                        # raking cornices
        p0, p1 = (sc + sg * wb, 12.10), (sc, pk)
        w.mb.face([(p0[0], d, p0[1]), (p1[0], d, p1[1]), (p1[0], d, p1[1] - 0.10), (p0[0], d, p0[1] - 0.0)],
                  (0, 1, 0), TAUPE)
        w.mb.face([(p0[0], o, p0[1]), (p1[0], o, p1[1]), (p1[0], d, p1[1]), (p0[0], d, p0[1])], (0, 0, 1), TAUPE)
        w.mb.face([(p0[0], o, p0[1]), (p0[0], d, p0[1]), (p0[0], d, p0[1] - 0.06), (p0[0], o, p0[1] - 0.06)],
                  (sg, 0, 0), TAUPE)
    # house number on the entablature frieze (2008 head-on: "1033" centred over the door)
    sg_ = MB()
    sg_.box(sc - 0.26, sc + 0.26, o + 0.12, o + 0.135, 11.79, 11.97, WHITE, "FTDLR")
    ob = bpy.data.objects.new("SIGN_1", sg_.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = w.M
    ob["text"] = "1033"
    ob["cm_collide"] = 0
    # coach lantern between the pediment and the centre window (head-on 12.50-12.87)
    w.db.box(sc - 0.09, sc + 0.09, o + 0.10, o + 0.28, 12.64, 12.96, GLASS, "FTDLR")
    w.db.box(sc - 0.12, sc + 0.12, o + 0.07, o + 0.31, 12.96, 13.04, GREEN, "FTDLR")
    w.db.box(sc - 0.06, sc + 0.06, o + 0.13, o + 0.25, 13.04, 13.12, GREEN, "FTDLR")
    w.db.box(sc - 0.11, sc + 0.11, o + 0.08, o + 0.30, 12.58, 12.64, GREEN, "FTDLR")
    w.db.box(sc - 0.03, sc + 0.03, o, o + 0.10, 12.82, 12.90, GREEN, "FTDLR")
    # two-storey giant pilasters framing the centre bay: plinth, shaft, capital (2008 white, fluted; 2023 taupe)
    for v in (VC + V_PIL, VC - V_PIL):
        s = S(v)
        g = w.ground(s, 0.5)
        w.mb.box(s - 0.19, s + 0.19, o, o + 0.13, g - 0.10, g + 0.32, TAUPE, "FTLR")
        w.mb.box(s - 0.15, s + 0.15, o, o + 0.09, g + 0.32, FRIEZE - 0.20, TAUPE, "FLR")
        for k in (-1, 0, 1):                                                                   # flutes
            w.db.box(s + k * 0.075 - 0.012, s + k * 0.075 + 0.012, o + 0.09, o + 0.102, g + 0.45, FRIEZE - 0.35,
                     TAUPE, "FTLR")                                               # 0.012 proud (review: was coplanar)
        w.mb.box(s - 0.20, s + 0.20, o, o + 0.14, FRIEZE - 0.20, FRIEZE, TAUPE, "FTDLR")
    skin(w, -OFF_G, L + OFF_G, Z_BASE, Z_SOF, BRICK)
    w.db.box(-OFF_G, L + OFF_G, o, o + 0.03, FRIEZE, Z_SOF, WHITE, "FDLR")                    # frieze board
    downspout(w, 0.14, w.ground(0.14) - 0.05, Z_SOF + 0.08)
    downspout(w, L - 0.14, w.ground(L - 0.14) - 0.05, Z_SOF + 0.08)
    print("W grade N/door/S", round(w.ground(0.5), 2), round(gz(UW - 1.5, VC), 2), round(w.ground(L - 0.5), 2))
    emit(w, "W")


# ================================================================== main gables (N and S)
def gable_und(u):
    return max(Z_SOF, roof_top(MAIN_PLANES, u) - FASCIA_D - 0.01)


G_BR = [MS["MAIN_RIDGE_U"]]


def facade_n():
    w = mkwall("N", (UE, VN), (UW, VN), OFF_G, GW_G)          # s = UE - u
    S = lambda u: UE - u
    window(w, S(164.10), 0.90, GR[0], 11.45)                  # Sep 2023 NW oblique: W of the chimney, ground floor
    window(w, S(169.30), 0.90, GR[0], 11.45)                  # ASSUMED (E of the chimney)
    window(w, S(164.85), 0.85, *UP)                           # ASSUMED (mirrors the S gable)
    window(w, S(168.60), 0.85, *UP)                           # ASSUMED
    window(w, S(165.55), 0.50, 15.60, 16.45, cols=2, rows=2)  # ASSUMED attic lights flanking the chimney
    window(w, S(168.10), 0.50, 15.60, 16.45, cols=2, rows=2)
    skin(w, -OFF, w.L + OFF, Z_BASE, lambda s: gable_und(UE - s), BRICK, breaks=[S(u) for u in G_BR],
         w_out=OFF_G, w_in=GW_G)
    cornice_return(w, w.L + OFF, -1, Z_SOF + 0.20)            # front (W) corner
    cornice_return(w, -OFF, 1, Z_SOF + 0.20)                  # back (E) corner
    emit(w, "N")


def facade_s():
    w = mkwall("S", (UW, VS), (UE, VS), OFF_G, GW_G)          # s = u - UW
    S = lambda u: u - UW
    window(w, S(165.23), 0.90, *UP)                           # Nov 2017 SW oblique: 2nd floor, W of the chimney
    window(w, S(168.47), 0.90, *UP)                           # E of the chimney
    window(w, S(165.78), 0.55, 15.55, 16.50, cols=2, rows=2)  # attic lights hard against the chimney
    window(w, S(167.92), 0.55, 15.55, 16.50, cols=2, rows=2)
    window(w, S(165.23), 0.90, GR[0], 11.45)                  # ASSUMED (behind the S hedge)
    skin(w, -OFF, w.L + OFF, Z_BASE, lambda s: gable_und(UW + s), BRICK, breaks=[S(u) for u in G_BR],
         w_out=OFF_G, w_in=GW_G)
    cornice_return(w, -OFF, 1, Z_SOF + 0.20)
    cornice_return(w, w.L + OFF, -1, Z_SOF + 0.20)
    emit(w, "S")


# ================================================================== E side: main block, rear cross gable face
XG_R = ridge_of(XG_PLANES)


def facade_e():
    w = mkwall("E", (UE, VS), (UE, VN))                       # s = v - VS
    S = lambda v: v - VS
    window(w, S(134.35), 0.80, *UP)                           # ASSUMED, above the SE addition
    window(w, S(136.05), 0.75, *UP)                           # ASSUMED, cross gable 2nd floor
    for vc in (137.2, 139.7):                                  # Google 3D close E view: two windows side by side
        window(w, S(vc), 0.75, 15.45, 16.50, sill=False)
        w.db.box(S(vc) - 0.43, S(vc) + 0.43, w.gw, w.off + 0.05, 15.39, 15.45, WHITE, "FTDLR")   # white sill
    window(w, S(143.85), 0.80, *UP)                           # ASSUMED, above the NE canopy
    window(w, S(144.25), 0.80, 10.40, 11.75)                  # ASSUMED, under the NE canopy
    xg_und = lambda s: max(Z_SOF, roof_top(XG_PLANES, VS + s) - FASCIA_D - 0.01)
    a, b = S(XG_WALL_V[0]), S(XG_WALL_V[1])
    skin(w, -OFF, a, Z_BASE, Z_SOF, BRICK)
    skin(w, a, b, Z_BASE, Z_SOF, BRICK)
    skin(w, a, b, Z_SOF, xg_und, SLATE, breaks=[S(XG_R)])     # dark grey cladding above the eave (Google 3D E/SE/NE)
    w.db.box(a, b, w.off, w.off + 0.03, Z_SOF - 0.02, Z_SOF + 0.12, WHITE, "FTDLR")             # band board
    skin(w, b, w.L + OFF, Z_BASE, Z_SOF, BRICK)
    emit(w, "E")


# ================================================================== rear wing
def facade_wing():
    u0, u1, v0, v1 = WING_RECESS[1], WING_WALL[1], WING_WALL[2], WING_WALL[3]
    wr = ridge_of(WING_PLANES)
    # E gable
    w = mkwall("Wing_E", (u1, v0), (u1, v1))                  # s = v - v0
    S = lambda v: v - v0
    window(w, S(138.55), 0.85, 10.45, 11.85)                  # ASSUMED (Google 3D SE oblique: windows in the E gable)
    window(w, S(142.45), 0.85, 10.45, 11.85)                  # ASSUMED
    window(w, S(wr), 0.70, 13.45, 14.55, sill=False)          # ASSUMED attic light (in the grey cladding)
    w.db.box(S(wr) - 0.40, S(wr) + 0.40, w.gw, w.off + 0.05, 13.39, 13.45, WHITE, "FTDLR")      # white sill
    und = lambda s: max(Z_WSOF, roof_top(WING_PLANES, v0 + s) - FASCIA_D - 0.01)
    skin(w, -OFF, w.L + OFF, Z_BASE, Z_WSOF, BRICK)
    skin(w, -OFF, w.L + OFF, Z_WSOF, und, SLATE, breaks=[S(wr)])   # gable triangle: dark grey cladding (Google 3D)
    w.db.box(-OFF, w.L + OFF, w.off, w.off + 0.03, Z_WSOF + 0.02, Z_WSOF + 0.16, WHITE, "FTDLR")  # band board
    downspout(w, 0.12, w.ground(0.12) - 0.05, Z_WSOF)
    downspout(w, w.L - 0.12, w.ground(w.L - 0.12) - 0.05, Z_WSOF)
    emit(w, "E")
    # N side
    w = mkwall("Wing_N", (u1, v1), (u0, v1))                  # s = u1 - u
    S = lambda u: u1 - u
    window(w, S(176.30), 0.85, 10.45, 11.85)                  # ASSUMED
    window(w, S(173.70), 0.85, 10.45, 11.85)                  # ASSUMED
    skin(w, -OFF, w.L, Z_BASE, Z_WSOF, BRICK)
    emit(w, "N")
    # S side, E of the SE addition
    w = mkwall("Wing_S", (u0, v0), (u1, v0))                  # s = u - u0
    S = lambda u: u - u0
    window(w, S(176.75), 0.80, 10.45, 11.85)                  # ASSUMED
    skin(w, S(LEANTO[1]), w.L + OFF, Z_BASE, Z_WSOF, BRICK)
    skin(w, 0.0, S(LEANTO[1]), 11.50, Z_WSOF, BRICK)          # band above the addition's roof
    emit(w, "S")
    # recessed NE entry: the wing W bay's N wall under the canopy (door ASSUMED here: faces the N driveway)
    w = mkwall("Wing_Recess", (WING_RECESS[1], WING_RECESS[2]), (WING_RECESS[0], WING_RECESS[2]))   # s = 172.3 - u
    zd = gz(171.62, 143.2) + 0.15
    door(w, WING_RECESS[1] - 171.62, 0.88, zd, zd + 2.03, glass_top=True)
    skin(w, 0.0, w.L, Z_BASE, Z_WSOF, BRICK)
    emit(w, "N")
    return zd


# ================================================================== SE one-storey addition (light low roof)
def facade_leanto():
    # S face along v 131: the open-fronted S strip (u 168-170.95) and the E part's S wall
    w = mkwall("Lean_S", (LEANTO_S[0], LEANTO[2]), (LEANTO[1], LEANTO[2]))      # s = u - 168.0
    S = lambda u: u - LEANTO_S[0]
    top = lambda s: lean_top(LEANTO_S[0] + s, LEANTO[2]) - 0.17
    xb = (49.873 - 19.979) / (0.2178 - 0.0469)                                 # where the two roof planes cross
    for uc in (168.55, 169.50, 170.45):                       # Nov 2017: dark under the light roof (porch; ASSUMED glazed)
        opening(w, S(uc), 0.82, 10.00, 11.55)
    window(w, S(173.30), 1.00, 10.35, 11.45, cols=3, rows=1)  # Nov 2017: white-framed window in the S end
    skin(w, -OFF, w.L + OFF, Z_BASE, top, BRICK, breaks=[S(xb)])
    fascia_band(w, -OFF, w.L + OFF, lambda s: top(s) + 0.17, breaks=[S(xb)])
    emit(w, "S")
    # W face of the S strip
    w = mkwall("Lean_W", (LEANTO_S[0], LEANTO_S[3] - 0.10), (LEANTO_S[0], LEANTO[2]))        # s = 133.22 - v
    top = lambda s: lean_top(LEANTO_S[0], LEANTO_S[3] - 0.10 - s) - 0.17
    opening(w, 1.10, 1.30, 10.00, 11.55)
    skin(w, 0.0, w.L, Z_BASE, top, BRICK)
    fascia_band(w, 0.0, w.L + OFF, lambda s: top(s) + 0.17)
    emit(w, "W")
    # E face
    w = mkwall("Lean_E", (LEANTO[1], LEANTO[2]), (LEANTO[1], LEANTO[3]))        # s = v - 131.0
    top = lambda s: lean_top(LEANTO[1], LEANTO[2] + s) - 0.17
    window(w, 2.40, 0.90, 10.45, 11.30, cols=3, rows=1)       # ASSUMED
    window(w, 4.50, 0.90, 10.45, 11.30, cols=3, rows=1)       # ASSUMED
    skin(w, -OFF, w.L, Z_BASE, top, BRICK)
    fascia_band(w, -OFF, w.L, lambda s: top(s) + 0.17)
    emit(w, "E")


# ================================================================== wing S dormer: window on the white face
def dormer():
    name, cen, wid, face, zr = MS["DORMERS"][0]
    w = mkwall("Dormer", (cen - wid / 2, face), (cen + wid / 2, face), 0.0, 0.012)   # s = u - (cen - wid/2)
    w.db.rect_w(wid / 2 - 0.36, wid / 2 + 0.36, 13.45, 14.38, 0.012, 1, GLASS)
    sash(w, wid / 2 - 0.36, wid / 2 + 0.36, 13.45, 14.38, cols=3, rows=2)
    emit(w, "S")


facade_w()
facade_n()
facade_s()
facade_e()
Z_BACKDOOR = facade_wing()
facade_leanto()
dormer()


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

# ================================================================== ENTRY: brick landing at the front door, NE entry
g_door = gz(UW - 1.5, VC)
gbox(ent, UW - 1.15, UW - OFF, VC - 0.95, VC + 0.95, g_door - 0.25, FF - 0.03, BRICK, "SNWT")          # 2008: brick landing
gbox(ent_d, UW - 1.17, UW - OFF, VC - 0.97, VC + 0.97, FF - 0.07, FF - 0.02, SLATE, "SNWT")          # bluestone-ish cap
g_ne = gz(171.62, 143.6)
gbox(ent, 171.12, 172.12, WING_RECESS[2] + OFF, WING_RECESS[2] + 0.95, g_ne - 0.25, Z_BACKDOOR - 0.03, BRICK, "SNEWT")
# NE canopy: one white post at its free corner and a white edge beam (ASSUMED; the canopy slab is in the massing)
cu0, cu1, cv0, cv1 = CANOPY
z_can = lambda v: CANOPY_PLANE[0] + CANOPY_PLANE[1] * v
gp = gz(cu1 - 0.10, cv1 - 0.10)
gbox(ent, cu1 - 0.16, cu1 - 0.04, cv1 - 0.16, cv1 - 0.04, gp - 0.05, z_can(cv1 - 0.10) - CANOPY_T, WHITE, "SNEW")
gbox(ent_d, cu1 - 0.17, cu1 - 0.03, WING_WALL[3], cv1 - 0.03, z_can(cv1) - CANOPY_T - 0.16, z_can(cv1) - CANOPY_T, WHITE,
     "SNEWD")
print("door grade", round(g_door, 2), "NE door", round(Z_BACKDOOR, 2), "post grade", round(gp, 2))

# ================================================================== ROOFS
# chimney caps: a corbelled brick course and a stone cap; the S stack carries a clay flue pot (lidar max 20.20)
for key, pot in (("M_Chimney_S", True), ("M_Chimney_N", False)):
    _, u0, u1, v0, v1, _z0, z1 = STACKS[key]
    gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.42, z1 - 0.30, BRICK, "SNEWTD")
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, z1, z1 + 0.07, SLATE, "SNEWT")
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    if pot:
        gbox(rd, uc - 0.14, uc + 0.14, vc - 0.14, vc + 0.14, z1 + 0.07, 20.10, SHING, "SNEWT")
    else:
        for k in (-1, 1):
            gbox(rd, uc + k * 0.35 - 0.12, uc + k * 0.35 + 0.12, vc - 0.12, vc + 0.12, z1 + 0.07, z1 + 0.22, SLATE,
                 "SNEWT")


# possible skylight on the main E slope S of the cross gable (Google 3D close E view: a dark rectangle; uncertain)
def main_e_slope(u):
    return MAIN_PLANES[1][0] * u + MAIN_PLANES[1][1] + 0.02


fxyz(rd, [(168.15, 134.2, main_e_slope(168.15)), (168.85, 134.2, main_e_slope(168.85)),
          (168.85, 134.8, main_e_slope(168.85)), (168.15, 134.8, main_e_slope(168.15))],
     (-MAIN_PLANES[1][0], 0, 1), GLASS)


def gutter_u(u_e, z_e, v0, v1, sgn):
    """dark green K gutter on the fascia of an eave running along v (sgn = outward u)"""
    a, b = sorted((u_e + sgn * 0.01, u_e + sgn * 0.14))
    gbox(rd, a, b, v0, v1, z_e - 0.16, z_e - 0.02, GREEN, "SNEWTD")


def gutter_v(v_e, z_e, u0, u1, sgn):
    a, b = sorted((v_e + sgn * 0.01, v_e + sgn * 0.14))
    gbox(rd, u0, u1, a, b, z_e - 0.16, z_e - 0.02, GREEN, "SNEWTD")


EU = MS["MAIN_EAVE_U"]
EV = MS["MAIN_END_V"]
gutter_u(EU[0], roof_top(MAIN_PLANES, EU[0]), EV[0], EV[1], -1)                   # front (2008: dark green gutter)
gutter_u(EU[1], roof_top(MAIN_PLANES, EU[1]), EV[0], XG_EAVE_V[0], 1)             # back, S of the cross gable
gutter_u(EU[1], roof_top(MAIN_PLANES, EU[1]), XG_EAVE_V[1], EV[1], 1)             # back, N of it
gutter_v(WING_EAVE_V[0], roof_top(WING_PLANES, WING_EAVE_V[0]), WING_RECESS[1], WING_RAKE_U, -1)
gutter_v(WING_EAVE_V[1], roof_top(WING_PLANES, WING_EAVE_V[1]), WING_RECESS[1], WING_RAKE_U, 1)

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
