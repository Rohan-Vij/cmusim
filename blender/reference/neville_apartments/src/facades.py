# Neville Apartments (617 N Neville St / OSM way/545283419): facades and roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/neville_apartments.blend \
#       --python blender/reference/neville_apartments/src/facades.py
# 1. re-execs massing.py (rebuilds NEVILLE_APARTMENTS_MASSING; no verify / save), 2. rebuilds every other child
# collection of NEVILLE_APARTMENTS (facades, porch, rear stair, yard wall, roofs, trim detail, signs), 3. box UVs,
# 4. lidar check, save.
#
# Method (as fifth_neville): every wall of the body ring gets a brick skin OFF proud of the massing wall with punched,
# recessed openings (glass at G_W), a rough stone base slightly prouder, a dark frieze under the green crowns and a
# coping on the N / S parapets. The massing stays the shadow / collider source and the roof fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Mar 2025, N Neville St pano EbdhVLvO_g6yHY3lnnhOlg (grid ~u -136.8, v 295.0), heading 84: the W front
#     square-on. Calibrated as a pinhole (f 440 px, centre x 698, pitch +5 deg) on the NW bay (W face u -127.40,
#     v 289.30..295.30) and the crown soffit (13.40): eye 7.49, stone-base top solves to 6.20 and the planting bed
#     to 5.38 (DEM 5.3), so the window lines below are good to ~0.1 m. Measured: bay 4-light windows v 293.67..290.32
#     (upper 10.40..11.99, lower 7.54..9.07); S section upper single v 288.2..287.45 (10.61..11.98), upper double
#     286.94..285.76, upper 4-light 284.42..280.82 (10.41..11.99); lower 4-light under it (9.04 / 7.55; its left end
#     hidden by the porch pier); canopy front edge v 289.3..283.73, fascia 9.47, top ~10.4; porch piers at the canopy
#     front (v 288.27..287.73 and 285.73..285.0); door v ~286.9..285.9 under the double window; white "FDC" panel and
#     a notice below the lower 4-light (z ~7.0), a dark plaque left of them.
#   Street View Mar 2025, pano ltHmjlYLEZs3min7rpCFKA (~u -131.8, v 275.6), heading 60: the S face from the SW. A double
#     window at u -124.9..-123.5 and a single -122.5..-121.5 under the crown return (both floors), green downspouts at
#     the SW corner and ~u -122.8, crown return ending at u -119.4 (vertical end, as the lidar says), then a pair of
#     singles (-119.3..-118.3, -117.8..-116.6) and a regular run of singles to the E end (too oblique to measure:
#     spaced evenly, 10 openings a floor in all, matching the ~8-9 counted in Google 3D); window AC units on some.
#   Street View Mar 2025, pano mPDk5WP5qou1meuMakLaOw (~u -139.1, v 304.6), heading 120: the N face, same rhythm
#     (a double near the W end, then singles), N walk with a black railing on a low wall beside the driveway ramp.
#   The E face is not visible from any street: windows assumed (two singles on the E bay, one on each E corner pier
#     per floor); the rear steel stair is placed from the lidar (rail 9.0 -> 7.4 at u -101.5, v 291.5..293.3).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +5.71 deg.
# Wall frame: s along a->b (body ring, CCW), w outward (right of a->b seen from above), z = world Z;
# w = 0 is the massing wall, w = OFF the brick skin.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "neville_apartments", "NEVILLE_APARTMENTS"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, BODY, roof_z = MS["G"], MS["BODY"], MS["roof_z"]
WS, WN, WE, WE_BAY = MS["WS"], MS["WN"], MS["WE"], MS["WE_BAY"]
BAY_V0, BAY_V1 = MS["BAY_V0"], MS["BAY_V1"]
W_SSEC, W_NWBAY, V_RECESS = MS["W_SSEC"], MS["W_NWBAY"], MS["V_RECESS"]
CROWN, PARAPET, SKY, STACKS = MS["CROWN"], MS["PARAPET"], MS["SKY"], MS["STACKS"]
U_END = CROWN["u_end"]

OFF, G_W = 0.12, 0.02           # brick skin / glass plane, w outward of the massing wall (0.10 reveal)
BRICK, STONE, SOFFIT, GREEN = "MAT_BrickRed", "MAT_StoneBase", "MAT_Soffit", "MAT_MetalRoofGreen"
GLASS, LEADED, FRAME = "MAT_Glass", "MAT_GlassLeaded", "MAT_DarkBronze"
CONC, RAIL, WHITE, SIGNW, SIGND = "MAT_Concrete", "MAT_RailSteel", "MAT_WhiteMetal", "MAT_WhitePanel", "MAT_SignPanel"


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


mat(STONE, (0.50, 0.45, 0.38), 0.95)                     # rough-cut buff / grey sandstone base (Street View 2025)
mat(GLASS, (0.10, 0.14, 0.18), 0.06, 0.25, cull=False)   # shared: plain window glass (dark)
mat(LEADED, (0.50, 0.52, 0.50), 0.25, 0.1, cull=False)   # pale leaded art glass (NW bay windows)
mat(FRAME, (0.12, 0.10, 0.08), 0.5, 0.4)                 # shared: dark-brown window frames, door, brackets
mat(CONC, (0.62, 0.61, 0.58), 0.9)                       # shared: porch landing, stairs, caps
mat(RAIL, (0.16, 0.17, 0.18), 0.5, 0.6)                  # shared: black steel stair rails, rear stair
mat(WHITE, (0.88, 0.88, 0.86), 0.45, 0.3)                # shared: window AC units
mat(SIGNW, (0.86, 0.85, 0.81), 0.8)                      # shared: white sign panels (FDC)
mat(SIGND, (0.10, 0.10, 0.11), 0.4)                      # shared: dark plaque
assert all(n in bpy.data.materials for n in (BRICK, SOFFIT, GREEN, "MAT_GlassSkylight"))   # from massing.py

# ---- levels (W-front pano, calibrated; NOTES.md): sidewalk 5.3, stone base top 6.20, floor 1 (porch) 6.35
BASE_TOP = 6.20
FL1 = 6.35
UP = (10.41, 11.99)              # upper-floor windows: sill / head
LO = (7.55, 9.06)                # lower-floor windows
UP_SMALL = (10.61, 11.98)        # the small single next to the porch
Z_SOFFIT = CROWN["z_fascia"]     # 13.40: flat crown soffit = wall top under the crowns
FRIEZE = (13.10, Z_SOFFIT)       # dark-brown frieze board under the soffit

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzu(u, v):
    return gz(*G(u, v))


def gmin(u, v, r=1.0):
    return min(gzu(u + du, v + dv) for du in (-r, 0, r) for dv in (-r, 0, r))


# ------------------------------------------------------------------ clean the previous facade pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(bpy.data.objects):
    if o.name.startswith(("SIGN_", "F_")) and not o.users_collection:
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        P = [Vector(p) for p in P]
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

    def obj(s, name, cname, collide=True):
        if not s.f:
            return None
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
        ob = bpy.data.objects.new(name, me)
        coll(cname).objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        return ob


def frame_box(mb, P, ex, ey, ez, a0, a1, b0, b1, c0, c1, m, sides="xXyYzZ"):
    """box a0..a1 along ex, b0..b1 along ey, c0..c1 along ez from origin P (orthonormal axes); sides: x/X = -ex/+ex
    faces, y/Y, z/Z likewise"""
    if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or c1 - c0 < 1e-4:
        return
    Q = lambda a, b, c: P + ex * a + ey * b + ez * c
    F = {
        "x": ([Q(a0, b0, c0), Q(a0, b1, c0), Q(a0, b1, c1), Q(a0, b0, c1)], -ex),
        "X": ([Q(a1, b0, c0), Q(a1, b1, c0), Q(a1, b1, c1), Q(a1, b0, c1)], ex),
        "y": ([Q(a0, b0, c0), Q(a1, b0, c0), Q(a1, b0, c1), Q(a0, b0, c1)], -ey),
        "Y": ([Q(a0, b1, c0), Q(a1, b1, c0), Q(a1, b1, c1), Q(a0, b1, c1)], ey),
        "z": ([Q(a0, b0, c0), Q(a1, b0, c0), Q(a1, b1, c0), Q(a0, b1, c0)], -ez),
        "Z": ([Q(a0, b0, c1), Q(a1, b0, c1), Q(a1, b1, c1), Q(a0, b1, c1)], ez),
    }
    for k in sides:
        mb.face(*F[k], m)


O3 = Vector((0, 0, 0))
EU = Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0))
EV = Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0))
EZ = Vector((0, 0, 1))


def P3(u, v, z):
    return Vector((*G(u, v), z))


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="xXyYzZ"):
    """axis box in grid G: x/X = W/E faces, y/Y = S/N faces, z/Z = bottom/top"""
    frame_box(mb, O3, EU, EV, EZ, u0, u1, v0, v1, z0, z1, m, sides)


def octo(mb, u, v, r, z0, z1, m, n=6, cap=False):
    """n-sided vertical post / pipe / vent, open ends (cap: closed top)"""
    P = [Vector((*G(u + r * math.cos(2 * math.pi * (k + 0.5) / n), v + r * math.sin(2 * math.pi * (k + 0.5) / n)), 0))
         for k in range(n)]
    C = Vector((*G(u, v), 0))
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        mb.face([a + EZ * z0, b + EZ * z0, b + EZ * z1, a + EZ * z1], (a + b) / 2 - C, m)
    if cap:
        mb.face([p + EZ * z1 for p in P], EZ, m)


def bar(mb, A, B, side, r, m):
    """square bar of half-width r from A to B (rails, stringers); side = a horizontal vector across the bar"""
    d = (B - A)
    L = d.length
    d = d / L
    s = (side - d * side.dot(d)).normalized()
    up = d.cross(s).normalized()
    frame_box(mb, A, d, s, up, 0, L, -r, r, -r, r, m, "yYzZ")


# ------------------------------------------------------------------ walls
class Wall:
    """A facade plane between grid points a and b of the CCW body ring; outward = right of a->b."""

    def __init__(s, name, a, b, side, ext0, ext1):
        s.name, s.side, s.a, s.b = name, side, a, b
        s.p0 = Vector((*G(*a), 0.0))
        p1 = Vector((*G(*b), 0.0))
        d = p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.s0, s.s1 = -ext0, s.L + ext1           # skin extent (convex corner: + OFF, concave: - OFF)
        s.mb, s.db = MB(), MB()
        s.holes = []                              # (s0, s1, z0, z1)

    def sc(s, k):
        """s of a grid coordinate along the wall (u for E-W walls, v for N-S walls)"""
        (ua, va), (ub, vb) = s.a, s.b
        if abs(ub - ua) > abs(vb - va):
            return (k - ua) / (ub - ua) * s.L
        return (k - va) / (vb - va) * s.L

    def P(s, sv, w, z):
        return s.p0 + s.t * sv + s.n * w + EZ * z

    def box(s, mb, a0, a1, w0, w1, z0, z1, m, sides="xXyYzZ"):
        frame_box(mb, s.p0, s.t, s.n, EZ, a0, a1, w0, w1, z0, z1, m, sides)

    def rect_w(s, mb, a0, a1, z0, z1, w, m):
        if a1 - a0 > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(a0, w, z0), s.P(a1, w, z0), s.P(a1, w, z1), s.P(a0, w, z1)], s.n, m)

    def ground(s, sv, w=0.8):
        return gz(*(s.p0 + s.t * sv + s.n * w).xy)


def skin_plane(W, a0, a1, z0, z1, w, m, holes):
    """plane at w from a0..a1, z0..z1 with holes (s0, s1, z0, z1) cut out"""
    H = [(max(a, a0), min(b, a1), max(za, z0), min(zb, z1)) for a, b, za, zb in holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = a0
        for a, b in cut + [(a1, a1)]:
            if a - u > 1e-4:
                W.rect_w(W.mb, u, a, za, zb, w, m)
            u = max(u, b)


def skin(W, zb, tops):
    """stone base (zb..BASE_TOP, w OFF + 0.03, water-table cap) + brick skin (BASE_TOP..top) with the holes cut and
    reveals back to the glass; tops = [(s0, s1, ztop)] covering W.s0..W.s1"""
    WB = OFF + 0.03
    skin_plane(W, W.s0, W.s1, zb, BASE_TOP, WB, STONE, W.holes)
    W.box(W.mb, W.s0 - (0.03 if W.s0 < 0 else -0.03), W.s1 + (0.03 if W.s1 > W.L else -0.03), OFF - 0.02,
          WB + 0.04, BASE_TOP - 0.08, BASE_TOP, STONE, "yYZz")
    for a0, a1, zt in tops:
        skin_plane(W, a0, a1, BASE_TOP, zt, OFF, BRICK, W.holes)
    for a, b, za, zb_ in W.holes:                 # reveals (jambs, head, sill)
        wo = WB if za < BASE_TOP else OFF
        mb = W.mb
        mb.face([W.P(a, G_W, za), W.P(a, wo, za), W.P(a, wo, zb_), W.P(a, G_W, zb_)], W.t, BRICK)
        mb.face([W.P(b, G_W, za), W.P(b, wo, za), W.P(b, wo, zb_), W.P(b, G_W, zb_)], -W.t, BRICK)
        mb.face([W.P(a, G_W, zb_), W.P(b, G_W, zb_), W.P(b, OFF, zb_), W.P(a, OFF, zb_)], -EZ, BRICK)
        mb.face([W.P(a, G_W, za), W.P(b, G_W, za), W.P(b, wo, za), W.P(a, wo, za)], EZ, BRICK)


def diamond(W, a, b, z0, z1):
    """leaded art glass on one sash: a diamond of dark came lines (flat strips) as in the W-front pano, 12 mm proud of
    the leaded pane (the pane itself is the window's only glass, at G_W; review defect 2)"""
    wc, cw = G_W + 0.012, 0.022
    cs, cz = (a + b) / 2, (z0 + z1) / 2
    hs, hz = (b - a) * 0.38, (z1 - z0) * 0.40
    pts = [(cs - hs, cz), (cs, cz - hz), (cs + hs, cz), (cs, cz + hz)]
    for (s1, z1_), (s2, z2) in zip(pts, pts[1:] + pts[:1]):
        L = math.hypot(s2 - s1, z2 - z1_)
        ns, nz = -(z2 - z1_) / L * cw / 2, (s2 - s1) / L * cw / 2
        W.db.face([W.P(s1 - ns, wc, z1_ - nz), W.P(s2 - ns, wc, z2 - nz), W.P(s2 + ns, wc, z2 + nz),
                   W.P(s1 + ns, wc, z1_ + nz)], W.n, FRAME)


def window(W, sc, z0, z1, width, lights=1, art=False, rail=0.50, sill=True):
    """punched Prairie window centred at s = sc: hole, glass, dark-brown frame, `lights` lights split by broad
    mullions, each light a double-hung pair (meeting rail at `rail` of the height), leaded diamonds (art), brick
    rowlock sill"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1))
    W.rect_w(W.mb, a, b, z0, z1, G_W, LEADED if art else GLASS)
    fw, mw, d, w0 = 0.07, 0.10, 0.06, G_W
    db = W.db
    W.box(db, a, b, w0, w0 + d, z1 - fw, z1, FRAME, "Yz")
    W.box(db, a, b, w0, w0 + d, z0, z0 + fw, FRAME, "YZ")
    W.box(db, a, a + fw, w0, w0 + d, z0 + fw, z1 - fw, FRAME, "YX")
    W.box(db, b - fw, b, w0, w0 + d, z0 + fw, z1 - fw, FRAME, "Yx")
    lw = (width - 2 * fw - (lights - 1) * mw) / lights
    zr = z0 + fw + (z1 - z0 - 2 * fw) * (1 - rail)          # meeting rail (rail = upper sash share)
    for k in range(lights):
        la = a + fw + k * (lw + mw)
        lb = la + lw
        if k:
            W.box(db, la - mw, la, w0, w0 + d, z0 + fw, z1 - fw, FRAME, "YxX")
        W.box(db, la, lb, w0, w0 + d - 0.01, zr - 0.035, zr + 0.035, FRAME, "YzZ")
        if art:
            diamond(W, la, lb, zr + 0.035, z1 - fw)
            diamond(W, la, lb, z0 + fw, zr - 0.035)
    if sill:
        W.box(db, a - 0.06, b + 0.06, OFF - 0.02, OFF + 0.05, z0 - 0.11, z0, BRICK, "YZxX")


def ac_unit(W, sc, z0):
    """window AC unit in the lower sash (CMU Housing: window AC in bedrooms), 0.32 proud of the skin"""
    W.box(W.db, sc - 0.33, sc + 0.33, G_W, OFF + 0.32, z0 + 0.02, z0 + 0.42, WHITE, "xXYZz")


def door(W, sc, z0, width, height, transom=0.0):
    """dark-brown door leaf with a narrow vertical glass strip, optional glazed transom above"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0 + 0.01, z0 + height + transom))     # reveal sill 1 cm above the landing (review defect 4)
    W.rect_w(W.mb, a, b, z0, z0 + height, G_W, FRAME)
    W.rect_w(W.db, sc + 0.12, sc + 0.30, z0 + 0.5, z0 + height - 0.25, G_W + 0.01, GLASS)
    W.box(W.db, sc - 0.36, sc - 0.30, G_W, G_W + 0.06, z0 + 0.95, z0 + 1.10, RAIL, "YxXzZ")   # pull
    if transom:
        W.rect_w(W.mb, a, b, z0 + height, z0 + height + transom, G_W, GLASS)
        W.box(W.db, a, b, G_W, G_W + 0.06, z0 + height - 0.04, z0 + height + 0.04, FRAME, "YzZ")


# body ring edges (massing BODY, CCW from the SW corner): 0 S face, 1 E (S pier), 2 E bay S side, 3 E bay face,
# 4 E bay N side, 5 E (N pier), 6 N face, 7 NW bay W face, 8 NW bay S face (porch side), 9 S-section W face.
# Concave vertices: 2 (WE, BAY_V0), 5 (WE, BAY_V1), 9 (W_SSEC, V_RECESS).
CONCAVE = {2, 5, 9}
SIDES = ["S", "E", "E", "E", "E", "E", "N", "W", "W", "W"]
walls = []
for i in range(10):
    a, b = BODY[i], BODY[(i + 1) % 10]
    e0 = -OFF if i in CONCAVE else OFF
    e1 = -OFF if (i + 1) % 10 in CONCAVE else OFF
    walls.append(Wall(f"W{i}_{SIDES[i]}", a, b, SIDES[i], e0, e1))
FS, FE1, FEB_S, FEB, FEB_N, FE2, FN, FBW, FBS, FSW = walls

# ---- W front (measured, W pano): NW bay art-glass 4-lights; S section single + double + 4-light upper, 4-light lower
for W, k in ((FBW, 292.00),):
    window(W, W.sc(k), *UP, 3.35, lights=4, art=True)
    window(W, W.sc(k), *LO, 3.35, lights=4, art=True)
# NW bay S return inside the porch recess: plain 3-light window on each floor (pano ltHmjlYL h30; review defect 1)
window(FBS, FBS.sc(-126.43), *UP, 1.25, lights=3)
window(FBS, FBS.sc(-126.43), *LO, 1.25, lights=3)
window(FSW, FSW.sc(287.83), *UP_SMALL, 0.75, lights=1)
window(FSW, FSW.sc(286.35), *UP_SMALL, 1.18, lights=2)
window(FSW, FSW.sc(282.62), *UP, 3.60, lights=4, rail=0.55)
window(FSW, FSW.sc(282.62), *LO, 3.60, lights=4, rail=0.55)
DOOR_V = 286.40
door(FSW, FSW.sc(DOOR_V), FL1, 1.00, 2.25, transom=0.45)

# ---- S face (S pano): double + single under the crown return, then a pair and an even run of singles
W1, W2 = 0.85, 1.35
SIDE_COLS = [(-124.20, W2, 2), (-122.00, W1, 1), (-118.80, W1, 1), (-117.20, W1, 1), (-114.40, W1, 1),
             (-112.10, W1, 1), (-109.80, W1, 1), (-107.50, W1, 1), (-105.20, W1, 1), (-103.00, W1, 1)]
for k, wd, n in SIDE_COLS:
    window(FS, FS.sc(k), *UP, wd, lights=n)
    window(FS, FS.sc(k), *LO, wd, lights=n)
for k, z in ((-117.20, UP[0]), (-112.10, UP[0]), (-105.20, UP[0]), (-117.20, LO[0]), (-109.80, LO[0])):
    ac_unit(FS, FS.sc(k), z)
# ---- N face (N pano, same rhythm; the double sits under the longer N crown return)
N_COLS = [(-125.90, W2, 2), (-123.40, W1, 1)] + [c for c in SIDE_COLS[2:]]
for k, wd, n in N_COLS:
    window(FN, FN.sc(k), *UP, wd, lights=n)
    window(FN, FN.sc(k), *LO, wd, lights=n)
for k, z in ((-118.80, UP[0]), (-109.80, UP[0]), (-114.40, LO[0])):
    ac_unit(FN, FN.sc(k), z)
# ---- E face (not visible from any street: assumed)
for W, k in ((FE1, 281.85), (FEB, 285.60), (FEB, 289.60)):
    window(W, W.sc(k), *UP, W1, lights=1)
    window(W, W.sc(k), *LO, W1, lights=1)
window(FE2, FE2.sc(293.60), *UP, W1, lights=1)
STAIR_U0, STAIR_U1 = WE + OFF + 0.02, WE + OFF + 1.02     # rear stair in the nook N of the E bay (u -101.96..-100.96)
Z_LAND = 7.95                                             # half-landing door (lidar rail 9.0 at v 291.5)
door(FEB_N, FEB_N.sc((STAIR_U0 + STAIR_U1) / 2), Z_LAND, 0.90, 2.10)

# ---- skins: tops per wall (13.40 under the crowns, parapets 13.88 / 13.45 E of the crown ends, roof edge on the E)
Z_E = roof_z(WE)                       # 12.67: E roof edge (no parapet)
Z_EB = roof_z(WE_BAY)


def tops_ns(W):
    """N / S faces: crown (13.40) W of U_END, high parapet to u_step, low parapet to the E corner"""
    out = []
    s_end, s_step = W.sc(U_END), W.sc(PARAPET["u_step"])
    segs = [(-1e9, s_end, Z_SOFFIT), (s_end, s_step, PARAPET["z_hi"]), (s_step, 1e9, PARAPET["z_lo"])] \
        if s_end < s_step else [(-1e9, s_step, PARAPET["z_lo"]), (s_step, s_end, PARAPET["z_hi"]), (s_end, 1e9, Z_SOFFIT)]
    for a, b, z in segs:
        a, b = max(a, W.s0), min(b, W.s1)
        if b - a > 1e-4:
            out.append((a, b, z))
    return out


TOPS = {
    FS: tops_ns(FS), FN: tops_ns(FN),
    FE1: [(FE1.s0, PARAPET["t"], PARAPET["z_lo"]), (PARAPET["t"], FE1.s1, Z_E)],
    FE2: [(FE2.s0, FE2.L - PARAPET["t"], Z_E), (FE2.L - PARAPET["t"], FE2.s1, PARAPET["z_lo"])],
    FEB_S: [(FEB_S.s0, FEB_S.s1, Z_E)], FEB: [(FEB.s0, FEB.s1, Z_EB)], FEB_N: [(FEB_N.s0, FEB_N.s1, Z_E)],
    FBW: [(FBW.s0, FBW.s1, Z_SOFFIT)], FBS: [(FBS.s0, FBS.s1, Z_SOFFIT)], FSW: [(FSW.s0, FSW.s1, Z_SOFFIT)],
}

for W in walls:
    zb = min(W.ground(sv) for sv in (0.3, W.L / 2, W.L - 0.3)) - 0.40
    skin(W, zb, TOPS[W])
    for a0, a1, zt in TOPS[W]:
        if abs(zt - Z_SOFFIT) < 1e-6:                    # frieze board under the crown soffit
            W.box(W.mb, a0, a1, OFF - 0.02, OFF + 0.04, FRIEZE[0], FRIEZE[1] - 0.001, SOFFIT, "YzxX")
        elif zt > 13.0:                                  # N / S parapet coping (dark-brown metal), over the massing
            e0 = 0.04 if a0 <= W.s0 + 1e-6 and W.s0 < 0 else 0.0
            e1 = 0.04 if a1 >= W.s1 - 1e-6 and W.s1 > W.L else 0.0
            if W.side in ("N", "S"):
                W.box(W.mb, a0 - e0, a1 + e1, -PARAPET["t"] - 0.03, OFF + 0.04, zt, zt + 0.06, SOFFIT, "yYZzxX")
        else:                                            # E roof edge: metal gravel stop / fascia
            if a0 <= W.s0 + 1e-6 and W.s0 < 0:           # convex corner: end cap 2 cm inside the side skin (defect 5)
                a0 += 0.02
            if a1 >= W.s1 - 1e-6 and W.s1 > W.L:
                a1 -= 0.02
            W.box(W.mb, a0, a1, -0.10, OFF + 0.04, zt - 0.14, zt + 0.05, SOFFIT, "YZzxX")
    W.mb.obj(f"F_{W.name}_skin", f"FACADE_{W.side}")
    W.db.obj(f"F_{W.name}_detail", "TRIM_DETAIL", collide=False)

# ================================================================== porch: landing, piers, canopy, stair, rails
po, po_d, rf, rf_d = MB(), MB(), MB(), MB()
UW = W_SSEC - OFF                                        # skin plane of the S-section W face
C_DEPTH = 1.30
UC = UW - C_DEPTH                                        # canopy front / pier front line (u -126.87)
C_V0, C_V1 = 283.73, V_RECESS - OFF                      # canopy v extent (right end .. bay S face skin)
Z_CF, Z_CE, Z_CT = 9.47, 9.62, 10.35                     # canopy fascia bottom, eave, top at the wall
PIERS = [(287.70, 288.25), (285.00, 285.55)]
LV0, LV1 = PIERS[1][0], PIERS[0][1]                      # landing v extent
g_land = gmin((UC + UW) / 2, (LV0 + LV1) / 2, 0.8)
gbox(po, UC, UW + 0.05, LV0, LV1, g_land - 0.30, FL1, CONC, "xyYZ")                # landing slab
for v0, v1 in PIERS:                                                                 # brick piers + stone caps
    gbox(po, UC, UC + 0.45, v0, v1, FL1, Z_CF - 0.10, BRICK, "xXyY")
    gbox(po, UC - 0.03, UC + 0.48, v0 - 0.03, v1 + 0.03, Z_CF - 0.10, Z_CF, STONE, "xXyYz")
# canopy: hipped green standing-seam roof, front slope + right (S) hip, left end against the NW bay
A, B = P3(UC, C_V1, Z_CE), P3(UC, C_V0, Z_CE)
Cw, Dw = P3(UW, C_V0 + C_DEPTH, Z_CT), P3(UW, C_V1, Z_CT)   # the hip meets the wall one depth in from the end
rf.face([A, B, Cw, Dw], -EU + EZ, GREEN)                                           # front slope
rf.face([B, P3(UW, C_V0, Z_CE), Cw], -EV + EZ, GREEN)                               # S hip
for (p, q, n) in ((P3(UC, C_V1, Z_CF), P3(UC, C_V0, Z_CF), -EU), (P3(UC, C_V0, Z_CF), P3(UW, C_V0, Z_CF), -EV)):
    rf.face([p, q, q + EZ * (Z_CE - Z_CF), p + EZ * (Z_CE - Z_CF)], n, GREEN)       # fascia (front, S end)
rf.face([P3(UC, C_V0, Z_CF), P3(UC, C_V1, Z_CF), P3(UW, C_V1, Z_CF), P3(UW, C_V0, Z_CF)], -EZ, SOFFIT)  # soffit
for k in range(1, int((C_V1 - C_V0) / 0.45)):                                      # standing seams
    v = C_V1 - k * 0.45
    if v < C_V0 + 0.15:
        break
    zt = Z_CT if v >= C_V0 + C_DEPTH else Z_CE + (Z_CT - Z_CE) * (v - C_V0) / C_DEPTH
    uw = UW if v >= C_V0 + C_DEPTH else UC + (v - C_V0)
    bar(rf_d, P3(UC, v, Z_CE + 0.02), P3(uw, v, zt + 0.02), EV, 0.02, GREEN)
# stair: concrete steps W from the landing down to the sidewalk; cheek walls in stone
SV0, SV1 = PIERS[1][1], PIERS[0][0]                       # between the piers (2.15 m)
g_st = gzu(UC - 1.6, (SV0 + SV1) / 2)
n_r = max(2, round((FL1 - g_st) / 0.175))
rise = (FL1 - g_st) / n_r
TREAD = 0.30
for k in range(n_r - 1):                                  # step k top = FL1 - (k + 1) * rise
    u1 = UC - k * TREAD
    gbox(po, u1 - TREAD, u1, SV0, SV1, g_st - 0.30, FL1 - (k + 1) * rise, CONC, "xyYZ")
U_FOOT = UC - (n_r - 1) * TREAD
# rails: black steel, outer rails with pickets, a centre handrail
for v, pick in ((SV1 - 0.06, True), (SV0 + 0.06, True), ((SV0 + SV1) / 2, False)):
    top_hi, top_lo = FL1 + 0.95, g_st + 0.95
    A_, B_ = P3(UC + 0.05, v, top_hi), P3(U_FOOT - 0.05, v, top_lo)
    bar(po_d, A_, B_, EV, 0.022, RAIL)
    for uu, zz in ((UC + 0.05, FL1), (U_FOOT - 0.05, g_st)):
        gbox(po_d, uu - 0.025, uu + 0.025, v - 0.025, v + 0.025, zz, zz + 0.95, RAIL, "xXyY")
    if pick:
        bar(po_d, P3(UC + 0.05, v, FL1 + 0.12), P3(U_FOOT - 0.05, v, g_st + 0.12), EV, 0.015, RAIL)
        n_p = int((UC - U_FOOT) / 0.13)
        for j in range(1, n_p):
            uu = UC + 0.05 - (UC - U_FOOT + 0.10) * j / n_p
            zb_ = FL1 - (FL1 - g_st) * (UC + 0.05 - uu) / (UC - U_FOOT + 0.10)
            gbox(po_d, uu - 0.009, uu + 0.009, v - 0.009, v + 0.009, zb_ + 0.12, zb_ + 0.95, RAIL, "xXyY")
po.obj("F_Porch", "FACADE_W")
po_d.obj("F_Porch_rails", "TRIM_DETAIL", collide=False)

# ---- signs right of the stair, below the lower 4-light (W pano: white "FDC" panel, notice below, dark plaque)
SIGNS = [("SIGN_1", 281.75, 0.50, 6.92, 7.17, SIGNW, "FDC"),
         ("SIGN_2", 281.75, 0.40, 6.58, 6.76, SIGNW, "(small white notice below the FDC sign; wording not legible)"),
         ("SIGN_3", 283.10, 0.60, 6.82, 7.06, SIGND,
          "(dark plaque with a red label beside the entrance stair; wording not legible in Street View)")]
for name, v, wd, z0, z1, m, text in SIGNS:
    sb = MB()
    gbox(sb, UW - 0.025, UW, v - wd / 2, v + wd / 2, z0, z1, m)
    o = sb.obj(name, "SIGNS", collide=False)
    o["text"] = text

# ================================================================== rear steel stair (E, N of the E bay) + yard wall
st, st_d = MB(), MB()
LV_0, LV_1 = BAY_V1 + OFF, BAY_V1 + OFF + 0.60           # landing in front of the half-landing door
g_rs = gzu((STAIR_U0 + STAIR_U1) / 2, LV_1 + 2.5)
n_rs = max(2, round((Z_LAND - g_rs) / 0.19))
rs = (Z_LAND - g_rs) / n_rs
RUN = 0.22                                                # steep exterior stair (lidar rail slope ~0.9)
gbox(st, STAIR_U0, STAIR_U1, LV_0, LV_1, Z_LAND - 0.06, Z_LAND, RAIL, "xXyYzZ")
for k in range(n_rs - 1):
    v = LV_1 + k * RUN
    gbox(st, STAIR_U0 + 0.05, STAIR_U1 - 0.05, v, v + RUN + 0.03, Z_LAND - (k + 1) * rs - 0.04,
         Z_LAND - (k + 1) * rs, RAIL, "yYzZ")
V_RFOOT = LV_1 + (n_rs - 1) * RUN
for u in (STAIR_U0, STAIR_U1):                           # stringers, posts, rails
    bar(st, P3(u, LV_1, Z_LAND - 0.05), P3(u, V_RFOOT, g_rs), EU, 0.03, RAIL)
    bar(st_d, P3(u, LV_0 + 0.05, Z_LAND + 1.0), P3(u, LV_1, Z_LAND + 1.0), EU, 0.02, RAIL)
    bar(st_d, P3(u, LV_1, Z_LAND + 1.0), P3(u, V_RFOOT, g_rs + 1.0), EU, 0.02, RAIL)
    for v, z in ((LV_1, Z_LAND), (V_RFOOT, g_rs)):
        gbox(st_d, u - 0.025, u + 0.025, v - 0.025, v + 0.025, z, z + 1.0, RAIL, "xXyY")
gbox(st, STAIR_U0 + 0.1, STAIR_U0 + 0.18, LV_1 - 0.1, LV_1 - 0.02, g_rs, Z_LAND - 0.06, RAIL, "xXyY")   # landing post
gbox(st, STAIR_U1 - 0.18, STAIR_U1 - 0.1, LV_1 - 0.1, LV_1 - 0.02, g_rs, Z_LAND - 0.06, RAIL, "xXyY")
st.obj("F_RearStair", "FACADE_E")
st_d.obj("F_RearStair_rails", "TRIM_DETAIL", collide=False)

# backyard brick wall (CMU Housing; lidar line top 7.8-7.9 along u -97.6 and v 296.8): kept <= 1.95 m above the DEM
# around it so verify never counts it as model coverage (it is ~2.1 m in the lidar)
yw = MB()
YU, YV = -97.60, 296.80
YT = 0.30


def yard_run(pts, along_u):
    for (a, b) in zip(pts, pts[1:]):
        if along_u:
            um = (a + b) / 2
            zt = min(7.85, gmin(um, YV, 1.0) + 1.95)
            gb = gzu(um, YV) - 0.30
            gbox(yw, a, b, YV - YT / 2, YV + YT / 2, gb, zt - 0.06, BRICK, "xXyY")
            gbox(yw, a - 0.03, b + 0.03, YV - YT / 2 - 0.03, YV + YT / 2 + 0.03, zt - 0.06, zt, CONC, "xXyYZz")
        else:
            vm = (a + b) / 2
            zt = min(7.85, gmin(YU, vm, 1.0) + 1.95)
            gb = gzu(YU, vm) - 0.30
            gbox(yw, YU - YT / 2, YU + YT / 2, a, b, gb, zt - 0.06, BRICK, "xXyY")
            gbox(yw, YU - YT / 2 - 0.03, YU + YT / 2 + 0.03, a - 0.03, b + 0.03, zt - 0.06, zt, CONC, "xXyYZz")


yard_run([279.40 + 1.95 * k for k in range(9)] + [YV + YT / 2], along_u=False)
yard_run([WE + OFF, -99.8, YU - YT / 2], along_u=True)
yw.obj("F_YardWall", "YARD")

# ================================================================== roofs: crown seams, skylight frame, caps, vents
# standing seams on the crown slopes (eave offset +1.00 @ 13.64 -> top offset -0.60 @ 15.03), 0.45 m apart, kept
# 1.05 m clear of the hips / valleys at the corners
PATH = [(U_END, WS), (W_SSEC, WS), (W_SSEC, V_RECESS), (W_NWBAY, V_RECESS), (W_NWBAY, WN), (U_END, WN)]
for i in range(len(PATH) - 1):
    (ua, va), (ub, vb) = PATH[i], PATH[i + 1]
    L = math.hypot(ub - ua, vb - va)
    tu, tv = (ub - ua) / L, (vb - va) / L
    nu, nv = -tv, tu                                       # left of travel = outward
    m0 = 0.25 if i == 0 else 1.05
    m1 = 0.25 if i == len(PATH) - 2 else 1.05
    k = 0
    while True:
        p = m0 + k * 0.45
        if p > L - m1:
            break
        u, v = ua + tu * p, va + tv * p
        A_ = P3(u + nu * (CROWN["over"] - 0.02), v + nv * (CROWN["over"] - 0.02), CROWN["z_eave"] + 0.03)
        B_ = P3(u + nu * CROWN["top_out"], v + nv * CROWN["top_out"], CROWN["z_top"] + 0.02)
        bar(rf_d, A_, B_, Vector((*G(tu, tv), 0)) - Vector((*G(0, 0), 0)), 0.02, GREEN)
        k += 1
# skylight: dark-bronze frame bars over the glass
S_ = SKY
for k in range(5):
    v = S_["v0"] + 0.05 + (S_["v1"] - S_["v0"] - 0.10) * k / 4
    gbox(rf_d, S_["u0"], S_["u1"], v - 0.03, v + 0.03, S_["top"], S_["top"] + 0.05, FRAME, "xXyYZ")
gbox(rf_d, (S_["u0"] + S_["u1"]) / 2 - 0.03, (S_["u0"] + S_["u1"]) / 2 + 0.03, S_["v0"], S_["v1"], S_["top"],
     S_["top"] + 0.05, FRAME, "xXyYZ")
# brick stacks: concrete caps + clay flues
for nm, u0, u1, v0, v1, ztop in STACKS:
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, ztop, ztop + 0.07, CONC, "xXyYZz")
    octo(rf, (u0 + u1) / 2, (v0 + v1) / 2, 0.12, ztop + 0.07, ztop + 0.30, "MAT_BrickRed", n=6, cap=True)
# small plumbing vents on the membrane ("scattered small vents", Google 3D top-down; positions not measurable)
for (u, v) in ((-116.0, 283.2), (-113.6, 292.4), (-107.2, 283.6), (-106.6, 291.6), (-114.8, 287.0)):
    octo(rf_d, u, v, 0.06, roof_z(u) - 0.02, roof_z(u) + 0.45, RAIL, n=6, cap=True)
# downspouts (green metal): SW corner and ~u -122.8 on the S face (S pano), mirrored on the N face, E corners
for (u, v, z1, m) in ((-125.20, WS - OFF - 0.08, Z_SOFFIT, WHITE),     # SW corner: light grey (review defect 7)
                      (-122.80, WS - OFF - 0.08, Z_SOFFIT, GREEN),
                      (-127.15, WN + OFF + 0.08, Z_SOFFIT, GREEN), (-122.80, WN + OFF + 0.08, Z_SOFFIT, GREEN),
                      (WE + OFF + 0.08, WS + 0.35, Z_E, GREEN), (WE + OFF + 0.08, WN - 0.35, Z_E, GREEN)):
    octo(rf_d, u, v, 0.05, gzu(u, v) - 0.05, z1, m, n=6)
rf.obj("F_Roof", "ROOFS")
rf_d.obj("F_Roof_detail", "TRIM_DETAIL", collide=False)


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all_objs(c):
    out = list(c.objects)
    for chl in c.children:
        out += _all_objs(chl)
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
mats = sorted({s.material.name for o in _all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("MATS", len(mats), mats)
print("GRADES landing", round(g_land, 2), "stair", round(g_st, 2), "risers", n_r, round(rise, 3), "foot u",
      round(U_FOOT, 2), "rear stair", round(g_rs, 2), n_rs, round(rs, 3), "foot v", round(V_RFOOT, 2))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
