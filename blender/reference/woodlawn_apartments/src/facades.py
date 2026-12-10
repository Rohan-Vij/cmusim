# Woodlawn Apartments (CMU housing, 5176 Margaret Morrison St at Forbes Ave; OSM way/27591503): facades and roofs.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/woodlawn_apartments.blend \
#       --python blender/reference/woodlawn_apartments/src/facades.py
# 1. re-execs massing.py (rebuilds WOODLAWN_APARTMENTS_MASSING; no verify / save), 2. rebuilds every other child
# collection of WOODLAWN_APARTMENTS (facades, bays, storefront, fire escape, roofs, trim detail, signs), 3. box UVs
# (1 unit = 1 m), 4. lidar check, save.
#
# Method: every exposed wall gets a brick skin OFF proud of its massing wall (the massing walls sit on the lidar wall
# line, so the skin stays inside the lidar edge tolerance) with recessed punched openings (glass at G_W, so the reveal
# is OFF - G_W deep). The massing stays the shadow / collider source and the roof fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, Margaret Morrison St pano AtymMuF9HpAt6r7VPdL2wA (heading 151, the N face square-on):
#     window groups measured with the two building corners (u 450.75 / 426.55, keystone-corrected per row) and
#     heights from a two-point camera fit (parapet 27.95 over the bay, sidewalk 16.3): see the tables below.
#   Street View Nov 2024, Forbes Ave pano sLbjguoZHVb7KkMMou3rHg (heading 212, the E face square-on): the Frame
#     storefront (charcoal-painted ground floor, two display windows under flat dark canopies, a projecting portal
#     with a recessed glass door up steps, THE FRAME over it, four lanterns, a dark ramp at the S end, a charcoal
#     cornice), upper floors pair / triple / pair with A/C units.
#   Street View Nov 2024, 5210 Forbes pano z1ghJ7Hj0GbOMMCjrzXdTQ (heading 265): the S face from the SE (single
#     windows, a brick chimney stack on the S parapet = the massing flue).
#   Street View Nov 2024, Margaret Morrison panos jPGSciI0afSEwZTorInTBQ / PVshPCwze3nAZKANc02pOg (headings 150 / 110):
#     the W face: a three-storey light-clad projecting bay under the red roof (= massing M_Canopy_W) with a window
#     pair per floor, a black steel fire escape at its S end, a basement door with a small red canopy near the NW
#     corner.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +29.1 deg.
# Wall frame: s along a->b (ring points, CCW), w outward (right of a->b seen from above), z = world Z;
# w = 0 is the massing wall, w = OFF the brick skin.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "woodlawn_apartments", "WOODLAWN_APARTMENTS"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, roof_z = MS["G"], MS["roof_z"]
WN, WS, WE, WW = MS["WN"], MS["WS"], MS["WE"], MS["WW"]
NOTCH, PAR, FLUE, HATCH = MS["NOTCH"], MS["PAR"], MS["FLUE"], MS["HATCH"]
CANOPY_S, CANOPY_W, CAN_Z = MS["CANOPY_S"], MS["CANOPY_W"], MS["CAN_Z"]
PT = PAR["t"]

OFF, G_W = 0.12, 0.02           # brick skin / glass plane, w outward of the massing wall (0.10 reveal)
BRICK, COPE, ROOFM, MGREY, RED = "MAT_BrickBuff", "MAT_StoneCoping", "MAT_RoofMembraneLight", "MAT_MetalGrey", \
    "MAT_CanopyRed"
GLASS, BRONZE, CHAR, CLAD, CONC, SIGNM = "MAT_GlassDark", "MAT_DarkBronze", "MAT_PaintCharcoal", "MAT_Plaster", \
    "MAT_Concrete", "MAT_SignDark"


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # shared: dark window glass
mat(BRONZE, (0.07, 0.07, 0.07), 0.5, 0.4)                # shared name: black window frames, doors, lanterns, steel
mat(CHAR, (0.17, 0.18, 0.19), 0.8)                       # the Frame storefront: charcoal-painted masonry (Street View)
mat(CLAD, (0.80, 0.75, 0.64), 0.85)                      # W / S projecting bays: cream cladding (Street View W face)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                       # shared: steps, landings, ramp
mat(SIGNM, (0.10, 0.11, 0.12), 0.6, 0.2)                 # shared: dark sign panels
assert all(n in bpy.data.materials for n in (BRICK, COPE, ROOFM, MGREY, RED))   # from massing.py

# ---- storeys (N face Street View, camera fit; NOTES.md): window rows per floor (sill, head)
ROW = {1: (19.00, 20.65), 2: (22.10, 23.65), 3: (25.00, 26.40)}
BELT = (21.30, 21.45)            # N face belt course (between the 1st- and 2nd-floor windows)
BAND = (27.05, 27.22)            # corbelled band under the parapet coping
SF_TOP = 21.45                   # E face: top of the Frame storefront cornice (charcoal below)
PAIR, TRIPLE = 1.75, 2.60        # N face group widths

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzu(u, v):
    return gz(*G(u, v))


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
        for i in range(len(P)):                       # Newell normal (works for concave polygons)
            a, b = P[i], P[(i + 1) % len(P)]
            c += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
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
    """box a0..a1 along ex, b0..b1 along ey, c0..c1 along ez from origin P; sides: x/X = -ex/+ex faces, y/Y, z/Z"""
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


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="xXyYzZ"):
    """axis box in grid G: x/X = W/E faces, y/Y = S/N faces, z/Z = bottom/top"""
    frame_box(mb, O3, EU, EV, EZ, u0, u1, v0, v1, z0, z1, m, sides)


def octo(mb, u, v, r, z0, z1, m, n=8, cap=True):
    """n-sided vertical post (round vent / rail post)"""
    P = [Vector((*G(u + r * math.cos(2 * math.pi * (k + 0.5) / n), v + r * math.sin(2 * math.pi * (k + 0.5) / n)), 0))
         for k in range(n)]
    C = Vector((*G(u, v), 0))
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        mb.face([a + EZ * z0, b + EZ * z0, b + EZ * z1, a + EZ * z1], (a + b) / 2 - C, m)
    if cap:
        mb.face([p + EZ * z1 for p in P], EZ, m)


def rod(mb, P0, P1, r, m):
    """square rod from P0 to P1 (rails, stringers)"""
    d = P1 - P0
    L = d.length
    d = d / L
    side = d.cross(EZ)
    side = side.normalized() if side.length > 1e-6 else EU.copy()
    up = side.cross(d).normalized()
    frame_box(mb, P0, d, side, up, 0, L, -r, r, -r, r, m, "yYzZ")


# ------------------------------------------------------------------ walls
class Wall:
    """A facade plane between grid points a and b of the CCW ring; outward = right of a->b."""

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

    def ground(s, sv, w=1.0):
        return gz(*(s.p0 + s.t * sv + s.n * w).xy)


def skin(W, z0, z1, m=BRICK, s0=None, s1=None, reveals=True):
    """outer plane at w = OFF over s0..s1 x z0..z1 with W.holes cut out (+ reveals back to the glass plane)"""
    s0 = W.s0 if s0 is None else s0
    s1 = W.s1 if s1 is None else s1
    H = [(max(a, s0), min(b, s1), max(za, z0), min(zb, z1)) for a, b, za, zb in W.holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                W.rect_w(W.mb, u, a, za, zb, OFF, m)
            u = max(u, b)
    if not reveals:
        return
    for a, b, za, zb in H:                       # reveals (jambs, head, sill) in this skin's material
        mb = W.mb
        mb.face([W.P(a, G_W, za), W.P(a, OFF, za), W.P(a, OFF, zb), W.P(a, G_W, zb)], W.t, m)
        mb.face([W.P(b, G_W, za), W.P(b, OFF, za), W.P(b, OFF, zb), W.P(b, G_W, zb)], -W.t, m)
        mb.face([W.P(a, G_W, zb), W.P(b, G_W, zb), W.P(b, OFF, zb), W.P(a, OFF, zb)], -EZ, m)
        mb.face([W.P(a, G_W, za), W.P(b, G_W, za), W.P(b, OFF, za), W.P(a, OFF, za)], EZ, m)


def window(W, sc, z0, z1, width, units=None, sill=True, ac=None, frame=BRONZE):
    """punched window group centred at s = sc: one opening of `units` double-hung units (black frames, a mullion
    between units, a meeting rail per unit), a light cast-stone sill; ac = unit index carrying a window A/C unit"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1))
    W.rect_w(W.mb, a, b, z0, z1, G_W, GLASS)
    fw, d, w0 = 0.06, 0.05, G_W
    db = W.db
    W.box(db, a, b, w0, w0 + d, z1 - fw, z1, frame, "Yz")
    W.box(db, a, b, w0, w0 + d, z0, z0 + fw, frame, "YZ")
    W.box(db, a, a + fw, w0, w0 + d, z0 + fw, z1 - fw, frame, "YX")
    W.box(db, b - fw, b, w0, w0 + d, z0 + fw, z1 - fw, frame, "Yx")
    n = units or max(1, round(width / 0.85))
    zm = z0 + (z1 - z0) * 0.52
    W.box(db, a + fw, b - fw, w0, w0 + d + 0.02, zm - 0.03, zm + 0.03, frame, "YzZ")   # meeting rails
    for k in range(1, n):
        s = a + width * k / n
        W.box(db, s - 0.045, s + 0.045, w0, w0 + d, z0 + fw, z1 - fw, frame, "YxX")
    if sill:
        W.box(db, a - 0.06, b + 0.06, OFF - 0.02, OFF + 0.06, z0 - 0.09, z0 + 0.01, COPE, "YZxX")   # top 0.01 over the reveal floor
    if ac is not None:                           # window A/C unit in the lower sash of unit `ac`
        uw = width / n
        c = a + uw * (ac + 0.5)
        aw = min(0.62, uw - 0.12)
        W.box(db, c - aw / 2, c + aw / 2, G_W + 0.01, OFF + 0.30, z0 + fw, z0 + fw + 0.38, MGREY, "xXyYZz")


def door(W, sc, z0, width, height, glazed=True, leaves=2, frame=BRONZE):
    """door at sill z0: glazed leaves (black frame) or a solid dark leaf"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z0 + height))
    W.rect_w(W.mb, a, b, z0, z0 + height, G_W, GLASS if glazed else frame)
    if glazed:
        db, fw, d, w0 = W.db, 0.09, 0.06, G_W
        W.box(db, a, b, w0, w0 + d, z0 + height - fw, z0 + height, frame, "Yz")
        W.box(db, a, b, w0, w0 + d, z0, z0 + 0.22, frame, "YZ")
        for k in range(leaves + 1):
            s = a + width * k / leaves
            W.box(db, s - fw / 2, s + fw / 2, w0, w0 + d, z0, z0 + height, frame, "YxX")


def quoins(W, sv, z0, z1, inward=1, base=0.12, long=0.42, short=0.22, h=0.30, gap=0.0):
    """toothed brick quoins 0.03 proud of the skin along a vertical edge at s = sv; courses alternate long / short
    in direction `inward` (+1 = +s), `base` m past the edge the other way"""
    k, z = 0, z0
    while z + h <= z1 + 1e-6:
        ln = long if k % 2 == 0 else short
        a, b = (sv - base, sv + ln) if inward > 0 else (sv - ln, sv + base)
        W.box(W.db, a, b, OFF, OFF + 0.03, z + gap, z + h - 0.02, BRICK, "xXYZ")
        z += h
        k += 1


def diamond(W, sv, zc, r, m=COPE):
    """small stone diamond ornament, 0.03 proud"""
    P = [W.P(sv - r, OFF + 0.03, zc), W.P(sv, OFF + 0.03, zc - r), W.P(sv + r, OFF + 0.03, zc),
         W.P(sv, OFF + 0.03, zc + r)]
    W.db.face(P, W.n, m)
    B = [W.P(sv - r, OFF, zc), W.P(sv, OFF, zc - r), W.P(sv + r, OFF, zc), W.P(sv, OFF, zc + r)]
    for i in range(4):
        j = (i + 1) % 4
        mid = (P[i] + P[j]) / 2 - W.P(sv, OFF + 0.03, zc)
        W.db.face([B[i], B[j], P[j], P[i]], mid, m)


def lantern(mb, W, sv, z0):
    """black wall lantern: bracket, box, cap"""
    W.box(mb, sv - 0.03, sv + 0.03, OFF, OFF + 0.20, z0 + 0.40, z0 + 0.46, BRONZE, "xXyYZz")
    W.box(mb, sv - 0.11, sv + 0.11, OFF + 0.10, OFF + 0.32, z0, z0 + 0.42, BRONZE, "xXyYz")
    W.box(mb, sv - 0.14, sv + 0.14, OFF + 0.07, OFF + 0.35, z0 + 0.42, z0 + 0.50, BRONZE, "xXyYZz")


# ring (CCW from the SW corner): 0 S face W part, 1 notch W wall, 2 notch back wall, 3 notch E wall, 4 S face E part,
# 5 E face (Forbes), 6 N face (Margaret Morrison), 7 W face. Corners 2 and 3 (notch back) are concave.
NU0, NU1, NVB = NOTCH["u0"], NOTCH["u1"], NOTCH["v_back"]
RING = [(WW, WS), (NU0, WS), (NU0, NVB), (NU1, NVB), (NU1, WS), (WE, WS), (WE, WN), (WW, WN)]
CONVEX = [True, True, False, False, True, True, True, True]
SIDES = ["S", "S", "S", "S", "S", "E", "N", "W"]
NAMES = ["S_W", "Notch_W", "Notch_N", "Notch_E", "S_E", "E", "N", "W"]
walls = []
for i in range(8):
    a, b = RING[i], RING[(i + 1) % 8]
    e0 = OFF if CONVEX[i] else -OFF
    e1 = OFF if CONVEX[(i + 1) % 8] else -OFF
    walls.append(Wall(f"W{i}_{NAMES[i]}", a, b, SIDES[i], e0, e1))
W_SW, W_NW, W_NB, W_NE, W_SE, W_E, W_N, W_W = walls

# ================================================================== N face (Margaret Morrison St, main front)
# Groups (u centre, units): Street View square-on pano, keystone-corrected per row; averaged over rows 2-3.
NB0, NB1, NBZ = PAR["n_bay"]                      # quoined entrance bay u 437.45..441.00
BAYC = (NB0 + NB1) / 2                            # 439.225
NFRAME = COPE                                     # N windows: light beige frames (pano AtymMuF9; review defect 2)
N_GROUPS = [(448.98, 2), (446.15, 2), (442.48, 3), (435.88, 3), (431.65, 2), (428.40, 2)]
N_AC = {(3, 431.65): 0, (3, 428.40): 1, (2, 442.48): 1, (2, 431.65): 0, (2, 428.40): 1, (1, 431.65): 1,
        (1, 428.40): 0}
for uc, n in N_GROUPS:
    wd = PAIR if n == 2 else TRIPLE
    for r in (1, 2, 3):
        if r == 1 and uc > BAYC:                  # 1st floor E of the bay: blank brick (gallery behind)
            continue
        window(W_N, W_N.sc(uc), *ROW[r], wd, units=n, ac=N_AC.get((r, uc)), frame=NFRAME)
for uc in (435.20, 431.60, 428.20):               # basement pairs at sidewalk level (W end)
    g = W_N.ground(W_N.sc(uc))
    window(W_N, W_N.sc(uc), max(16.75, g + 0.25), 17.75, 1.70, units=2, sill=False, frame=NFRAME)
# bay: stair-hall singles at half-floor levels
for z0, z1 in ((20.65, 22.30), (23.50, 25.20)):
    window(W_N, W_N.sc(BAYC), z0, z1, 0.95, units=1, frame=NFRAME)
# arched entrance: double glass door, semicircular glazed tympanum with the WOODLAWN lettering, brick surround
DOOR_Z = round(W_N.ground(W_N.sc(BAYC)) + 0.15, 2)
SPRING, AR = 18.95, 1.00                          # arch spring / radius (apex 19.95)
sA, sB = W_N.sc(BAYC + AR), W_N.sc(BAYC - AR)     # opening s range (N wall s runs W-ward)
sC = (sA + sB) / 2
door(W_N, sC, DOOR_Z, 1.80, SPRING - DOOR_Z, leaves=2)
W_N.holes[-1] = (sA, sB, DOOR_Z, SPRING + AR)     # widen the hole to the full arch opening
W_N.rect_w(W_N.mb, sA, sC - 0.90, DOOR_Z, SPRING, G_W, BRONZE)   # door frame sides
W_N.rect_w(W_N.mb, sC + 0.90, sB, DOOR_Z, SPRING, G_W, BRONZE)
NARC = 12
arc = [(sC - AR * math.cos(math.pi * k / NARC), SPRING + AR * math.sin(math.pi * k / NARC)) for k in range(NARC + 1)]
W_N.mb.face([W_N.P(s, G_W, z) for s, z in arc], W_N.n, GLASS)                     # tympanum
W_N.box(W_N.db, sA, sB, G_W, G_W + 0.06, SPRING - 0.06, SPRING + 0.04, BRONZE, "YzZ")  # transom bar
half = NARC // 2
W_N.mb.face([W_N.P(s, OFF, z) for s, z in arc[:half + 1]] + [W_N.P(sA, OFF, SPRING + AR)], W_N.n, BRICK)  # spandrels
W_N.mb.face([W_N.P(s, OFF, z) for s, z in arc[half:]] + [W_N.P(sB, OFF, SPRING + AR)], W_N.n, BRICK)
for k in range(NARC):                             # arch intrados (soffit) back to the glass
    (s1_, z1_), (s2_, z2_) = arc[k], arc[k + 1]
    mid = Vector((0, 0, 0)) - (W_N.t * ((s1_ + s2_) / 2 - sC) + EZ * ((z1_ + z2_) / 2 - SPRING))
    W_N.mb.face([W_N.P(s1_, G_W, z1_), W_N.P(s2_, G_W, z2_), W_N.P(s2_, OFF, z2_), W_N.P(s1_, OFF, z1_)], mid, BRICK)
RING_W = 0.24                                     # brick rowlock ring + jamb surround, 0.03 proud
for k in range(NARC):
    a0, a1 = math.pi * k / NARC, math.pi * (k + 1) / NARC
    pts = [(sC - AR * math.cos(a0), SPRING + AR * math.sin(a0)), (sC - AR * math.cos(a1), SPRING + AR * math.sin(a1)),
           (sC - (AR + RING_W) * math.cos(a1), SPRING + (AR + RING_W) * math.sin(a1)),
           (sC - (AR + RING_W) * math.cos(a0), SPRING + (AR + RING_W) * math.sin(a0))]
    W_N.db.face([W_N.P(s, OFF + 0.03, z) for s, z in pts], W_N.n, BRICK)
    W_N.db.face([W_N.P(pts[3][0], OFF, pts[3][1]), W_N.P(pts[2][0], OFF, pts[2][1]),
                 W_N.P(pts[2][0], OFF + 0.03, pts[2][1]), W_N.P(pts[3][0], OFF + 0.03, pts[3][1])],
                W_N.t * (pts[3][0] - sC) + EZ * (pts[3][1] - SPRING), BRICK)
W_N.box(W_N.db, sA - RING_W, sA, OFF, OFF + 0.03, DOOR_Z - 0.15, SPRING, BRICK, "xXYZ")
W_N.box(W_N.db, sB, sB + RING_W, OFF, OFF + 0.03, DOOR_Z - 0.15, SPRING, BRICK, "xXYZ")
W_N.box(W_N.db, sA - 0.10, sB + 0.10, OFF, OFF + 0.45, DOOR_Z - 0.15, DOOR_Z, CONC, "xXYZ")   # door stoop
# quoins: bay edges (both faces of the toothing run into the bay) and the two N corners
quoins(W_N, W_N.sc(NB1), DOOR_Z - 0.15, NBZ - 0.10, inward=+1)
quoins(W_N, W_N.sc(NB0), DOOR_Z - 0.15, NBZ - 0.10, inward=-1)
quoins(W_N, 0.0, W_N.ground(0.3) - 0.1, PAR["z"] - 0.10, inward=+1, base=OFF + 0.03)
quoins(W_N, W_N.L, W_N.ground(W_N.L - 0.3) - 0.1, PAR["z"] - 0.10, inward=-1, base=OFF + 0.03)
# belt course (stops at the bay quoins), diamonds in the parapet over the outer pairs
W_N.box(W_N.db, W_N.s0, W_N.sc(NB1) - 0.12, OFF, OFF + 0.05, *BELT, COPE, "xXYZz")
W_N.box(W_N.db, W_N.sc(NB0) + 0.12, W_N.s1, OFF, OFF + 0.05, *BELT, COPE, "xXYZz")
for uc in (447.55, 430.00):
    diamond(W_N, W_N.sc(uc), 27.42, 0.16)
# lanterns either side of the arch, card reader pedestal, the CMU plaque, FDC plate
ent = MB()
for uc in (BAYC + AR + RING_W + 0.18, BAYC - AR - RING_W - 0.18):
    lantern(ent, W_N, W_N.sc(uc), 18.55)
sp = W_N.sc(437.00)
W_N.box(ent, sp - 0.14, sp + 0.14, OFF + 0.25, OFF + 0.48, W_N.ground(sp) - 0.1, W_N.ground(sp) + 1.45, MGREY)
W_N.box(ent, sp - 0.17, sp + 0.17, OFF + 0.22, OFF + 0.52, W_N.ground(sp) - 0.1, W_N.ground(sp) + 0.05, CONC)
sp = W_N.sc(430.00)                               # dark downspout from the parapet band to grade (pano AtymMuF9)
W_N.box(ent, sp - 0.05, sp + 0.05, OFF + 0.01, OFF + 0.11, W_N.ground(sp, 0.3) - 0.05, 27.00, MGREY, "xXYZ")
W_N.box(ent, sp - 0.05, sp + 0.05, OFF + 0.01, OFF + 0.30, W_N.ground(sp, 0.3) - 0.05, W_N.ground(sp, 0.3) + 0.10,
        MGREY, "xXYZ")                           # shoe
ent.obj("F_N_entrance_detail", "TRIM_DETAIL", collide=False)


def sign_panel(name, W, sa, sb, z0, z1, w0, text, depth=0.03, m=SIGNM):
    sb_ = MB()
    W.box(sb_, sa, sb, w0, w0 + depth, z0, z1, m)
    ob = sb_.obj(name, "SIGNS", collide=False)
    ob["text"] = text
    return ob


sign_panel("SIGN_1", W_N, sC - 0.80, sC + 0.80, SPRING + 0.08, SPRING + 0.50, G_W + 0.06, "WOODLAWN APARTMENTS")
sp = W_N.sc(436.75)
sign_panel("SIGN_2", W_N, sp - 0.32, sp + 0.32, 17.95, 18.45, OFF, "Woodlawn\n^Apartments")
sp = W_N.sc(441.85)
sign_panel("SIGN_3", W_N, sp - 0.16, sp + 0.16, 18.05, 18.27, OFF, "FDC", depth=0.02, m=COPE)

# ================================================================== E face (Forbes Ave): the Frame + 2 brick floors
# s = v - WS (0 at the S corner). Storefront from the square-on Forbes pano (corners x 635 / 1205 at y 450).
sv = lambda v: W_E.sc(v)
E_GROUPS = [(-575.95, 1.50, 2, {3: 0, 2: 0}), (-572.55, 2.50, 3, {3: 1, 2: 0}), (-566.80, 1.90, 2, {3: 0, 2: 1})]
for vc, wd, n, acs in E_GROUPS:
    for r in (2, 3):
        window(W_E, sv(vc), *ROW[r], wd, units=n, ac=acs[r])
SF_GLASS = (17.10, 19.50)
DOOR_E = 16.85                                    # gallery floor: three risers above the 16.2 Forbes sidewalk
LW, RWIN = (0.40, 2.40), (6.35, 12.00)            # display windows (s)
PIL = [(3.04, 3.44), (5.46, 5.86)]                # portal pilasters (s), project 0.30
DR = (3.60, 5.30)                                 # glass door pair (s)
sf, sfd = MB(), MB()
for (a, b), n in ((LW, 3), (RWIN, 4)):
    W_E.holes.append((a, b, *SF_GLASS))
    W_E.rect_w(W_E.mb, a, b, *SF_GLASS, G_W, GLASS)
    W_E.box(sfd, a, b, G_W, G_W + 0.07, SF_GLASS[1] - 0.08, SF_GLASS[1], BRONZE, "Yz")
    W_E.box(sfd, a, b, G_W, G_W + 0.07, SF_GLASS[0], SF_GLASS[0] + 0.10, BRONZE, "YZ")
    for k in range(n + 1):
        s = a + (b - a) * k / n
        W_E.box(sfd, s - 0.04, s + 0.04, G_W, G_W + 0.07, SF_GLASS[0] + 0.10, SF_GLASS[1] - 0.08, BRONZE, "YxX")
    W_E.box(sfd, a - 0.10, b + 0.10, OFF, OFF + 0.65, 19.56, 19.68, BRONZE)           # flat dark canopy
    W_E.box(sfd, a - 0.02, b + 0.02, OFF - 0.02, OFF + 0.05, SF_GLASS[0] - 0.08, SF_GLASS[0], CHAR, "YZxX")  # sill
door(W_E, (DR[0] + DR[1]) / 2, DOOR_E, DR[1] - DR[0], 19.50 - DOOR_E, leaves=2)
W_E.holes[-1] = (PIL[0][1], PIL[1][0], DOOR_E, 19.60)          # portal opening (door + side panels)
W_E.rect_w(W_E.mb, PIL[0][1], DR[0], DOOR_E, 19.60, G_W, CHAR)
W_E.rect_w(W_E.mb, DR[1], PIL[1][0], DOOR_E, 19.60, G_W, CHAR)
W_E.rect_w(W_E.mb, DR[0], DR[1], 19.50, 19.60, G_W, CHAR)
g_sf = W_E.ground(4.45, 1.5)
for a, b in PIL:                                  # portal: pilasters with stepped caps, header with the sign
    W_E.box(sf, a, b, OFF, OFF + 0.30, g_sf - 0.10, 20.55, CHAR, "xXYZ")
    W_E.box(sf, a - 0.05, b + 0.05, OFF, OFF + 0.36, 20.55, 20.80, CHAR, "xXyYZz")
W_E.box(sf, PIL[0][1], PIL[1][0], OFF, OFF + 0.30, 19.60, 20.55, CHAR, "YZz")
W_E.box(sf, PIL[0][1], PIL[1][0], G_W, OFF + 0.30, 19.59, 19.62, CHAR, "z")      # soffit 0.01 under the head
# cornice (charcoal, full width, returns past both corners)
W_E.box(sf, W_E.s0 - 0.15, W_E.s1 + 0.15, OFF, OFF + 0.15, 20.95, 21.30, CHAR, "xXYz")
W_E.box(sf, W_E.s0 - 0.24, W_E.s1 + 0.24, OFF, OFF + 0.24, 21.30, SF_TOP, CHAR, "xXYZz")
for s in (0.12, 2.72, 6.10, 12.40):              # four lanterns (Street View)
    lantern(sfd, W_E, s, 18.30)
# steps, landing (inside the portal and 0.30 out), ramp from the S along the wall
ST0, ST1 = 2.95, 5.95
n_r = 3
rise = (DOOR_E - g_sf) / n_r
W_E.box(sf, ST0, ST1, G_W, OFF + 0.60, g_sf - 0.30, DOOR_E + 0.01, CONC, "xXYZ")   # top riser 0.01 over the reveal
for k in range(n_r - 1):
    w0 = OFF + 0.60 + 0.30 * k
    W_E.box(sf, ST0, ST1, w0, w0 + 0.30, g_sf - 0.30, DOOR_E - (k + 1) * rise, CONC, "xXYZ")
w_foot = OFF + 0.60 + 0.30 * (n_r - 1)
for s in (ST0 + 0.05, ST1 - 0.05):                # handrails
    P0, P1 = W_E.P(s, OFF + 0.45, DOOR_E + 0.90), W_E.P(s, w_foot + 0.05, g_sf + 0.90)
    rod(sfd, P0, P1, 0.025, BRONZE)
    for P, gzz in ((P0, DOOR_E), (P1, g_sf)):
        rod(sfd, P - EZ * 0.90, P, 0.025, BRONZE)
RS0, RW = -0.60, 1.00                             # ramp: s -0.60 (sidewalk) -> ST0 (landing), w OFF..OFF+RW
g_r = W_E.ground(RS0, 1.5)
rz = lambda s: g_r + (DOOR_E - g_r) * (s - RS0) / (ST0 - RS0)
for a, b in ((RS0, 0.8), (0.8, ST0)):
    sf.face([W_E.P(a, OFF, rz(a)), W_E.P(b, OFF, rz(b)), W_E.P(b, OFF + RW, rz(b)), W_E.P(a, OFF + RW, rz(a))], EZ, CONC)
    sf.face([W_E.P(a, OFF + RW, g_r - 0.3), W_E.P(b, OFF + RW, g_r - 0.3), W_E.P(b, OFF + RW, rz(b) + 0.12),
             W_E.P(a, OFF + RW, rz(a) + 0.12)], W_E.n, CHAR)            # dark side wall / curb
    sf.face([W_E.P(a, OFF + RW, rz(a) + 0.12), W_E.P(b, OFF + RW, rz(b) + 0.12), W_E.P(b, OFF + RW - 0.15, rz(b) + 0.12),
             W_E.P(a, OFF + RW - 0.15, rz(a) + 0.12)], EZ, CHAR)
    sf.face([W_E.P(a, OFF + RW - 0.15, rz(a)), W_E.P(b, OFF + RW - 0.15, rz(b)), W_E.P(b, OFF + RW - 0.15, rz(b) + 0.12),
             W_E.P(a, OFF + RW - 0.15, rz(a) + 0.12)], -W_E.n, CHAR)
sf.face([W_E.P(RS0, OFF, g_r - 0.3), W_E.P(RS0, OFF + RW, g_r - 0.3), W_E.P(RS0, OFF + RW, g_r + 0.12),
         W_E.P(RS0, OFF, g_r)], -W_E.t, CHAR)
sf.face([W_E.P(RS0, OFF, g_r - 0.3), W_E.P(W_E.s0, OFF, g_r - 0.3), W_E.P(W_E.s0, OFF, rz(W_E.s0)),
         W_E.P(RS0, OFF, rz(RS0))], -W_E.n, CHAR)                    # inner side past the S corner
rod(sfd, W_E.P(RS0 + 0.1, OFF + RW - 0.07, rz(RS0 + 0.1) + 0.95), W_E.P(ST0, OFF + RW - 0.07, DOOR_E + 0.95), 0.025,
    BRONZE)
for s in (RS0 + 0.1, 1.2, ST0 - 0.05):
    rod(sfd, W_E.P(s, OFF + RW - 0.07, rz(s) + 0.12), W_E.P(s, OFF + RW - 0.07, rz(s) + 0.95), 0.025, BRONZE)
sf.obj("F_E_storefront", "FACADE_E")
sfd.obj("F_E_storefront_detail", "TRIM_DETAIL", collide=False)
sign_panel("SIGN_4", W_E, DR[0] - 0.05, DR[1] + 0.05, 19.85, 20.35, OFF + 0.30, "THE FRAME", depth=0.02)
quoins(W_E, 0.0, SF_TOP, PAR["z_e"] - 0.10, inward=+1, base=OFF + 0.03)
quoins(W_E, W_E.L, SF_TOP, PAR["z_e"] - 0.10, inward=-1, base=OFF + 0.03)
diamond(W_E, sv(-570.65), 27.45, 0.16)

# ================================================================== S face (rear yard) + light well
for uc in (442.90, 447.00, 449.20):               # E part: single columns (Street View from the SE)
    for r in (1, 2, 3):
        window(W_SE, W_SE.sc(uc), *ROW[r], 0.90, units=1)
for uc, wd in ((428.20, 0.90), (437.25, 0.70)):   # W part, either side of the enclosed bay
    for r in (1, 2, 3):
        window(W_SW, W_SW.sc(uc), *ROW[r], wd, units=1)
for Wn in (W_NW, W_NE):                           # light-well side walls: small singles per floor
    for r in (1, 2, 3):
        window(Wn, Wn.L / 2, ROW[r][0] + 0.25, ROW[r][1], 0.70, units=1)
g_nb = gzu((NU0 + NU1) / 2, NVB - 0.8)
door(W_NB, W_NB.L / 2, g_nb + 0.10, 0.95, 2.10, glazed=False)          # rear door at the light-well foot
for z0, z1 in ((20.65, 22.30), (23.50, 25.20)):                        # stair-hall windows (back of the bay stair)
    window(W_NB, W_NB.L / 2, z0, z1, 0.80, units=1)

# ================================================================== W face (toward Spirit House)
for r in (1, 2, 3):
    window(W_W, W_W.sc(-564.60), *ROW[r], 0.90, units=1)
    window(W_W, W_W.sc(-570.70), *ROW[r], 0.90, units=1)
    window(W_W, W_W.sc(-574.10), *ROW[r], 0.90, units=1)
g_bd = W_W.ground(W_W.sc(-564.60))
thr_bd = round(max(g_bd + 0.05, max(W_W.ground(W_W.sc(-564.60), w_) for w_ in (0.0, 0.3)) + 0.01), 2)
door(W_W, W_W.sc(-564.60), thr_bd, 0.95, 2.05, glazed=False)   # basement door (threshold on the grade at the wall), small red canopy
wd_ = MB()
s_bd = W_W.sc(-564.60)
W_W.box(wd_, s_bd - 0.75, s_bd + 0.75, OFF, OFF + 0.85, g_bd + 2.35, g_bd + 2.50, RED)
wd_.obj("F_W_door_canopy", "TRIM_DETAIL", collide=False)

# ---- skins, copings, bands for every wall
# parapet segments per wall in grid coords: (k0, k1, ztop)
PSEG = {
    "N": [(WE, NB1, PAR["z"]), (NB1, NB0, NBZ), (NB0, WW, PAR["z"])],
    "E": [(WS, PAR["e_panel"][0], PAR["z_e"]), (PAR["e_panel"][0], PAR["e_panel"][1], PAR["e_panel"][2]),
          (PAR["e_panel"][1], WN, PAR["z_e"])],
}
for i, W in enumerate(walls):
    key = NAMES[i]
    segs = PSEG.get(key, [(None, None, PAR["z"])])
    segs = [(W.s0 if k0 is None else W.sc(k0), W.s1 if k1 is None else W.sc(k1), zt) for k0, k1, zt in segs]
    segs = [(min(a, b), max(a, b), zt) for a, b, zt in segs]
    segs.sort()
    segs[0] = (W.s0, segs[0][1], segs[0][2])
    segs[-1] = (segs[-1][0], W.s1, segs[-1][2])
    zlow = min(zt for _, _, zt in segs)
    zb = min(W.ground(sv_) for sv_ in (0.3, W.L / 2, W.L - 0.3)) - 0.40
    if key == "E":
        skin(W, zb, SF_TOP, m=CHAR)
        skin(W, SF_TOP, zlow)
    else:
        skin(W, zb, zlow)
    for a, b, zt in segs:
        if zt > zlow + 1e-3:
            skin(W, zlow, zt, s0=a, s1=b)
            for s_, nrm in ((a, -W.t), (b, W.t)):          # step ends of a raised parapet section
                W.mb.face([W.P(s_, -PT, zlow + 0.07), W.P(s_, OFF, zlow + 0.07), W.P(s_, OFF, zt),
                           W.P(s_, -PT, zt)], nrm, BRICK)
    # coping cap over parapet + skin (0.05 proud); corners: the wall ending at a convex corner covers it,
    # the next wall starts inside; at concave corners the first wall stops short, the next one runs through
    c0 = (PT + 0.03) if CONVEX[i] else (-PT - 0.03)
    c1 = W.L + OFF + 0.05 if CONVEX[(i + 1) % 8] else W.L - OFF - 0.05
    for a, b, zt in segs:
        a_ = c0 if a <= W.s0 + 1e-6 else a
        b_ = c1 if b >= W.s1 - 1e-6 else b
        W.box(W.mb, a_, b_, -PT - 0.03, OFF + 0.05, zt, zt + 0.07, COPE, "xXyYZz")
    # corbelled band under the coping (all faces; on the bays' walls it runs behind the bay roofs)
    W.box(W.db, W.s0, W.s1 + (0.05 if CONVEX[(i + 1) % 8] else 0.0), OFF, OFF + 0.05, *BAND, BRICK, "xXYZz")
    W.mb.obj(f"F_{W.name}_skin", f"FACADE_{W.side}")
    W.db.obj(f"F_{W.name}_detail", "TRIM_DETAIL", collide=False)


# ================================================================== enclosed porch bays under the red roofs
def bay_frame(a, b, z0, z1, fw=0.05):
    """frame border (fw) + meeting rail of one bay pane, as (along0, along1, z0, z1) boxes"""
    zm = z0 + (z1 - z0) * 0.52
    return [(a, b, z1 - fw, z1), (a, b, z0, z0 + fw), (a, a + fw, z0 + fw, z1 - fw), (b - fw, b, z0 + fw, z1 - fw),
            (a + fw, b - fw, zm - 0.025, zm + 0.025)]


def bay(name, u0, u1, v0, v1, open_side, z_clad, z_top, g, win_faces):
    """cream-clad three-storey bay on a brick base; open_side = the face against the building ('x','X','y','Y');
    win_faces = {face: [(centre along face, width)]} with glass + light trim proud of the cladding"""
    mb, db = MB(), MB()
    sides = "xXyY".replace(open_side, "")
    if g is None:                                 # lowest grade around the bay (corners + edges, 0.3 m out)
        ua, ub = u0 - (0.3 if open_side != "x" else 0.0), u1 + (0.3 if open_side != "X" else 0.0)
        va, vb = v0 - (0.3 if open_side != "y" else 0.0), v1 + (0.3 if open_side != "Y" else 0.0)
        g = min(gzu(ua + (ub - ua) * i / 4, va + (vb - va) * j / 4) for i in range(5) for j in range(5))
    OPP = {"x": "X", "X": "x", "y": "Y", "Y": "y"}
    gbox(mb, u0, u1, v0, v1, g - 0.30, z_clad, BRICK, sides)
    gbox(mb, u0, u1, v0, v1, z_clad, z_top, CLAD, sides)
    gbox(mb, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, z_clad - 0.12, z_clad, COPE,
         "xXyYz".replace(open_side, ""))
    for face, lst in win_faces.items():
        for c, wd in lst:
            for r in (1, 2, 3):
                z0, z1 = ROW[r][0], min(ROW[r][1], z_top - 0.25)
                if face in "xX":
                    uu = u0 if face == "x" else u1
                    sgn = -1 if face == "x" else 1
                    gbox(db, min(uu, uu + sgn * 0.02), max(uu, uu + sgn * 0.02), c - wd / 2, c + wd / 2, z0, z1, GLASS,
                         face)
                    gbox(db, min(uu, uu + sgn * 0.05), max(uu, uu + sgn * 0.05), c - wd / 2 - 0.08, c + wd / 2 + 0.08,
                         z0 - 0.10, z0, COPE, face + "Z")
                    gbox(db, min(uu, uu + sgn * 0.04), max(uu, uu + sgn * 0.04), c - 0.03, c + 0.03, z0, z1, COPE,
                         face) if wd > 1.2 else None
                    pa, pb = min(uu, uu + sgn * 0.045), max(uu, uu + sgn * 0.045)
                    sd = "xXyYzZ".replace(OPP[face], "")
                    for a0, a1, za, zb in bay_frame(c - wd / 2, c + wd / 2, z0, z1):
                        gbox(db, pa, pb, a0, a1, za, zb, NFRAME, sd)
                else:
                    vv = v0 if face == "y" else v1
                    sgn = -1 if face == "y" else 1
                    gbox(db, c - wd / 2, c + wd / 2, min(vv, vv + sgn * 0.02), max(vv, vv + sgn * 0.02), z0, z1, GLASS,
                         face)
                    gbox(db, c - wd / 2 - 0.08, c + wd / 2 + 0.08, min(vv, vv + sgn * 0.05), max(vv, vv + sgn * 0.05),
                         z0 - 0.10, z0, COPE, face + "Z")
                    gbox(db, c - 0.03, c + 0.03, min(vv, vv + sgn * 0.04), max(vv, vv + sgn * 0.04), z0, z1, COPE,
                         face) if wd > 1.2 else None
                    pa, pb = min(vv, vv + sgn * 0.045), max(vv, vv + sgn * 0.045)
                    sd = "xXyYzZ".replace(OPP[face], "")
                    for a0, a1, za, zb in bay_frame(c - wd / 2, c + wd / 2, z0, z1):
                        gbox(db, a0, a1, pa, pb, za, zb, NFRAME, sd)
    mb.obj(f"F_Bay_{name}", f"FACADE_{name}")
    db.obj(f"F_Bay_{name}_windows", "TRIM_DETAIL", collide=False)


BZ = CAN_Z["bottom"]
# W bay (M_Canopy_W v -569.70..-566.00 out to u 424.50): walls 0.20 inside the roof edge
WB = (CANOPY_W["out"] + 0.20, WW - OFF, CANOPY_W["v0"] + 0.20, CANOPY_W["v1"] - 0.20)
bay("W", *WB, "X", 18.00, BZ, None,
    {"x": [((WB[2] + WB[3]) / 2, 1.80)], "y": [(WB[0] + 0.85, 0.60)], "Y": [(WB[0] + 0.85, 0.60)]})
# S bay (M_Canopy_S u 430.0..436.5 out to v -578.75)
SB = (CANOPY_S["u0"] + 0.20, CANOPY_S["u1"] - 0.20, CANOPY_S["out"] + 0.20, WS - OFF)
bay("S", *SB, "Y", 18.40, BZ, None,
    {"y": [(431.75, 1.70), (434.75, 1.70)], "x": [(SB[2] + 0.75, 0.60)], "X": [(SB[2] + 0.75, 0.60)]})

# ================================================================== W face fire escape (black steel, S of the bay)
fe = MB()
FU0, FU1 = WW - OFF - 1.10, WW - OFF              # landing depth 1.10
FV0, FV1 = -576.30, -571.90
for zl in (21.00, 23.90):                          # landings at the 2nd / 3rd floors
    gbox(fe, FU0, FU1, FV0, FV1, zl - 0.06, zl, BRONZE, "xyYzZ")
    gbox(fe, FU0, FU0 + 0.04, FV0, FV1, zl + 0.96, zl + 1.00, BRONZE, "xXzZ")            # top rail
    gbox(fe, FU0, FU1, FV0, FV0 + 0.04, zl + 0.96, zl + 1.00, BRONZE, "yYzZ")
    gbox(fe, FU0, FU1, FV1 - 0.04, FV1, zl + 0.96, zl + 1.00, BRONZE, "yYzZ")
    gbox(fe, FU0, FU0 + 0.04, FV0, FV1, zl + 0.45, zl + 0.48, BRONZE, "xXzZ")            # mid rail
    for k in range(5):
        v = FV0 + 0.02 + (FV1 - FV0 - 0.04) * k / 4
        gbox(fe, FU0, FU0 + 0.04, v - 0.02, v + 0.02, zl, zl + 0.96, BRONZE, "xXyY")
g_fe = min(gzu(uu, vv) for uu in (FU0 - 0.2, FU0 + 0.08, FU0 + 0.78) for vv in (FV0 - 0.5, FV0 - 0.2, FV0 + 0.3))     - 0.05                                         # stringer foot just under the lowest grade at the foot
for (za, va), (zb_, vb_) in (((23.90, FV1 - 0.10), (21.00, FV0 + 1.20)), ((21.00, FV1 - 0.10), (g_fe, FV0 - 0.20))):
    for uu in (FU0 + 0.08, FU0 + 0.78):            # stair stringers (outer 0.7 m of the landing)
        rod(fe, Vector((*G(uu, va), za - 0.05)), Vector((*G(uu, vb_), zb_)), 0.04, BRONZE)
    rod(fe, Vector((*G(FU0 + 0.08, va), za + 0.90)), Vector((*G(FU0 + 0.08, vb_), zb_ + 0.90)), 0.025, BRONZE)
    n_t = max(4, int(abs(za - zb_) / 0.2))
    for k in range(1, n_t):                        # treads
        f = k / n_t
        vv, zz = va + (vb_ - va) * f, za + (zb_ - za) * f
        gbox(fe, FU0 + 0.08, FU0 + 0.78, vv - 0.12, vv + 0.12, zz - 0.04, zz, BRONZE, "Zz")
fe.obj("F_W_fire_escape", "FIRE_ESCAPE_DETAIL", collide=False)

# ================================================================== roofs: chimney (brick over the lidar flue), vents
rf, rfd = MB(), MB()
F_ = FLUE
gbox(rf, F_["u0"] - 0.05, F_["u1"] + 0.05, F_["v0"] - 0.05, F_["v1"] + 0.05, roof_z(F_["u0"], F_["v0"]) - 0.05,
     F_["top"] - 0.10, BRICK, "xXyY")
gbox(rf, F_["u0"] - 0.08, F_["u1"] + 0.08, F_["v0"] - 0.08, F_["v1"] + 0.08, F_["top"] - 0.10, F_["top"] + 0.02, COPE,
     "xXyYZz")
H_ = HATCH
gbox(rf, H_["u0"] - 0.05, H_["u1"] + 0.05, H_["v0"] - 0.05, H_["v1"] + 0.05, H_["top"], H_["top"] + 0.05, MGREY,
     "xXyYZz")
for (u, v) in ((431.5, -566.5), (434.5, -574.0), (444.0, -566.0), (447.5, -572.5), (442.0, -575.2)):
    octo(rfd, u, v, 0.16, roof_z(u, v) - 0.05, roof_z(u, v) + 0.45, MGREY, n=8)
    octo(rfd, u, v, 0.22, roof_z(u, v) + 0.45, roof_z(u, v) + 0.52, MGREY, n=8)
rf.obj("F_Roof", "ROOFS")
rfd.obj("F_Roof_vents", "TRIM_DETAIL", collide=False)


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
print("GRADES N door", DOOR_Z, "E sidewalk", round(g_sf, 2), "ramp foot", round(g_r, 2), "notch", round(g_nb, 2),
      "W door", thr_bd, "fire escape foot", round(g_fe, 2))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
