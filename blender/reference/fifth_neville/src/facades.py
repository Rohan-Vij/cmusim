# Fifth Neville Apartments (4705 Fifth Ave at N Neville St, OSM way/545283450): facades and roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_neville.blend \
#       --python blender/reference/fifth_neville/src/facades.py
# 1. re-execs massing.py (rebuilds FIFTH_NEVILLE_MASSING; no verify / save), 2. rebuilds every other child collection
# of FIFTH_NEVILLE (facades, balconies, entrance, deck, roofs, trim detail, sign), 3. box UVs, 4. lidar check, save.
#
# Method: every exposed wall of the L gets a brick skin OFF proud of the massing wall (the massing walls sit on the
# lidar wall / parapet line, so the skin adds 0.15 m and stays inside the lidar edge tolerance) with recessed punched
# openings (glass G_W proud of the massing wall, so the reveal is OFF - G_W deep). The massing stays the shadow /
# collider source and the roof fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Apr 2023 (leafless), Fifth Ave pano 8lXjmy-W85gvV_ldsyFmjg (~u -79, v 249) heading 354: the whole S
#     face square-on. Window columns (W -> E) measured on its top row with the SW corner (u -97.50) and the W edge of
#     the balcony stack (u -69.38) as the scale: single -95.2, single -93.0, single -90.75, double -87.25,
#     double -83.35, single -80.6, double -77.65, double -73.75, single -70.8. Six window rows (floors 1-6) plus a
#     row of short lower-level windows at grade; a small square vent above every top-row window just under the
#     parapet. Dark bronze sliders, no light sills (brick rowlock). Balcony stack: floors 2-6 have open balconies
#     with a brick-faced front / side upstand and a thin light rail on it, white soffits and two white columns
#     (middle and E end); floor 1 is the entrance porch (glazed door pair with a brown sidelight W of it) reached
#     by stairs from the sidewalk and a ramp with galvanised rails running E along the front past the SE corner;
#     a low brick wall with a dark sign panel by the stairs.
#   Street View Sep 2026: Fifth Ave panos eUmnc_Meqz-LtE6PJkSD1w (heading 354), dY3l15Y4uCdlrLsYoyhITw (headings 30 /
#     354: the S face from the SW, the W face hidden behind the white Second Empire corner building), gWafobK1BLIH
#     (heading 20) and THHKGxIS1Z11zun1LHknXw (heading 300: the E face, ~10 single-window columns, lower-level row).
#   Street View Mar 2025, N Neville St: the W face is hidden by 617 N Neville and the corner building.
#   Rear faces, W face and E wing N face are not visible from any street: their window columns are assumed regular
#     singles (NOTES.md).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +5.70 deg.
# Wall frame: s along a->b (ring points, CCW), w outward (right of a->b seen from above), z = world Z;
# w = 0 is the massing wall, w = OFF the brick skin.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "fifth_neville", "FIFTH_NEVILLE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, L_RING = MS["G"], MS["L_RING"]
Z_ROOF, Z_PARAPET = MS["Z_ROOF"], MS["Z_PARAPET"]
U_W, U_E, V_S, V_SN, U_EW, V_N = MS["U_W"], MS["U_E"], MS["V_S"], MS["V_SN"], MS["U_EW"], MS["V_N"]
BALC = MS["BALC"]
DECK, Z_DECK, DECK_PW = MS["DECK"], MS["Z_DECK"], MS["DECK_PW"]
ROOFTOP = {r[0]: r[1:] for r in MS["ROOFTOP"]}

OFF, G_W = 0.15, 0.04           # brick skin / glass plane, w outward of the massing wall (0.11 reveal)
BRICK, CONC, ROOFM = "MAT_BrickRed", "MAT_Concrete", "MAT_RoofMembrane"
GLASS, BRONZE, WHITE = "MAT_GlassDark", "MAT_DarkBronze", "MAT_WhiteMetal"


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
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                # shared: dark bronze window frames, doors, vents, sign
mat(WHITE, (0.88, 0.88, 0.86), 0.45, 0.3)                # shared: balcony rails / columns, ramp rails, deck stripes
assert all(n in bpy.data.materials for n in (BRICK, CONC, ROOFM))   # from massing.py

# ---- storeys (Street View Apr 2023 square-on S pano; lidar roof 22.80 / parapet 23.40): a lower level half below
# the Fifth Ave sidewalk (grade 4.5-4.7) plus floors 1-6 at 2.75 m; floor 1 = the entrance porch level.
FL = [6.05 + 2.75 * k for k in range(6)]            # floors 1..6
SILL, HEAD = 1.10, 2.40                             # punched windows: sill / head above the floor (top-row head 22.20)
LL = (4.95, 5.70)                                   # lower-level windows (just under the floor-1 slab)
W1, W2 = 1.05, 1.80                                 # single / double window widths
VENT = (22.42, 22.72)                               # small square vents above the top-row windows (S face)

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
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [Vector(p) for p in P]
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


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="xXyYzZ"):
    """axis box in grid G: x/X = W/E faces, y/Y = S/N faces, z/Z = bottom/top"""
    frame_box(mb, O3, EU, EV, EZ, u0, u1, v0, v1, z0, z1, m, sides)


def octo(mb, u, v, r, z0, z1, m, n=8):
    """n-sided vertical post (round column / rail post), open ends"""
    P = [Vector((*G(u + r * math.cos(2 * math.pi * (k + 0.5) / n), v + r * math.sin(2 * math.pi * (k + 0.5) / n)), 0))
         for k in range(n)]
    C = Vector((*G(u, v), 0))
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        nrm = ((a + b) / 2 - C)
        mb.face([a + EZ * z0, b + EZ * z0, b + EZ * z1, a + EZ * z1], nrm, m)


# ------------------------------------------------------------------ walls
class Wall:
    """A facade plane between grid points a and b of the CCW L ring; outward = right of a->b."""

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

    def ground(s, sv, w=1.2):
        return gz(*(s.p0 + s.t * sv + s.n * w).xy)


def skin(W, z0, z1, m=BRICK):
    """outer brick plane at w = OFF from W.s0..W.s1, z0..z1, with W.holes cut out and reveals back to the glass"""
    H = [(max(a, W.s0), min(b, W.s1), max(za, z0), min(zb, z1)) for a, b, za, zb in W.holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = W.s0
        for a, b in cut + [(W.s1, W.s1)]:
            if a - u > 1e-4:
                W.rect_w(W.mb, u, a, za, zb, OFF, m)
            u = max(u, b)
    for a, b, za, zb in H:                       # reveals (jambs, head, sill)
        mb = W.mb
        mb.face([W.P(a, G_W, za), W.P(a, OFF, za), W.P(a, OFF, zb), W.P(a, G_W, zb)], W.t, m)
        mb.face([W.P(b, G_W, za), W.P(b, OFF, za), W.P(b, OFF, zb), W.P(b, G_W, zb)], -W.t, m)
        mb.face([W.P(a, G_W, zb), W.P(b, G_W, zb), W.P(b, OFF, zb), W.P(a, OFF, zb)], -EZ, m)
        mb.face([W.P(a, G_W, za), W.P(b, G_W, za), W.P(b, OFF, za), W.P(a, OFF, za)], EZ, m)


def window(W, sc, z0, z1, width, panes=None, sill=True):
    """punched window centred at s = sc: hole, dark glass, dark bronze frame and sash mullions (sliders: 2 panes
    single, 3 panes double), a brick rowlock sill 0.04 proud of the skin"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z1))
    W.rect_w(W.mb, a, b, z0, z1, G_W, GLASS)
    fw, d, w0 = 0.06, 0.05, G_W
    db = W.db
    W.box(db, a, b, w0, w0 + d, z1 - fw, z1, BRONZE, "Yz")
    W.box(db, a, b, w0, w0 + d, z0, z0 + fw, BRONZE, "YZ")
    W.box(db, a, a + fw, w0, w0 + d, z0 + fw, z1 - fw, BRONZE, "YX")
    W.box(db, b - fw, b, w0, w0 + d, z0 + fw, z1 - fw, BRONZE, "Yx")
    n = panes or (2 if width < 1.4 else 3)
    for k in range(1, n):
        s = a + width * k / n
        W.box(db, s - 0.03, s + 0.03, w0, w0 + d, z0 + fw, z1 - fw, BRONZE, "YxX")
    if sill:
        W.box(db, a - 0.05, b + 0.05, OFF - 0.02, OFF + 0.04, z0 - 0.10, z0, BRICK, "YZxX")


def door(W, sc, z0, width, height, glazed=True, leaves=2):
    """door at sill z0: glazed leaves (dark bronze frame) or a solid dark bronze leaf"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z0 + height))
    W.rect_w(W.mb, a, b, z0, z0 + height, G_W, GLASS if glazed else BRONZE)
    if glazed:
        db, fw, d, w0 = W.db, 0.09, 0.06, G_W
        W.box(db, a, b, w0, w0 + d, z0 + height - fw, z0 + height, BRONZE, "Yz")
        W.box(db, a, b, w0, w0 + d, z0, z0 + 0.20, BRONZE, "YZ")
        for k in range(leaves + 1):
            s = a + width * k / leaves
            W.box(db, s - fw / 2, s + fw / 2, w0, w0 + d, z0, z0 + height, BRONZE, "YxX")


def vent(W, sc, z0, z1):
    size = z1 - z0
    W.holes.append((sc - size / 2, sc + size / 2, z0, z1))
    W.rect_w(W.mb, sc - size / 2, sc + size / 2, z0, z1, G_W, BRONZE)


def column_stack(W, cols, lower=True, floors=range(6)):
    """window columns: cols = [(grid coord, width)], one per floor + a lower-level window where the grade allows"""
    for k, wd in cols:
        s = W.sc(k)
        for f in floors:
            window(W, s, FL[f] + SILL, FL[f] + HEAD, wd)
        if lower:
            g = W.ground(s)
            z0 = max(LL[0], g + 0.15)
            if LL[1] - z0 > 0.35:
                window(W, s, z0, LL[1], wd, sill=False)


# ring edges (CCW from the SW corner): 0 S face, 1 E face, 2 E wing N face, 3 E wing W face (court), 4 S bar N face
# (court / rear), 5 W face. Vertex 4 (U_EW, V_SN) is the only concave corner.
CONVEX = [True, True, True, True, False, True]
SIDES = ["S", "E", "N", "COURT", "COURT", "W"]
walls = []
for i in range(6):
    a, b = L_RING[i], L_RING[(i + 1) % 6]
    e0 = OFF if CONVEX[i] else -OFF
    e1 = OFF if CONVEX[(i + 1) % 6] else -OFF
    walls.append(Wall(f"W{i}_{SIDES[i]}", a, b, SIDES[i], e0, e1))
WS, WE, WN, WEW, WSN, WW = walls

# ---- S face (Fifth Ave): measured columns (Apr 2023 pano); vents above the top row; the balcony stack's back wall
S_COLS = [(-95.20, W1), (-93.00, W1), (-90.75, W1), (-87.25, W2), (-83.35, W2), (-80.60, W1), (-77.65, W2),
          (-73.75, W2), (-70.80, W1)]
column_stack(WS, S_COLS)
for k, wd in S_COLS:
    vent(WS, WS.sc(k), *VENT)
bu0, bu1, bv0, _, bz0, bz1 = BALC
for f in range(1, 6):                                        # floors 2-6: two balcony doors (sliders) per floor
    for k in (-67.20, -63.90):
        door(WS, WS.sc(k), FL[f] + 0.02, 1.60, 2.20, leaves=2)   # +0.02: threshold clear of the slab top
E_DOOR, E_SIDE = -66.90, -68.45                              # floor 1 (porch): entrance pair + brown sidelight
door(WS, WS.sc(E_DOOR), FL[0] + 0.02, 1.90, 2.38, leaves=2)
door(WS, WS.sc(E_SIDE), FL[0] + 0.02, 0.90, 2.38, glazed=False)
window(WS, WS.sc(-63.80), FL[0] + SILL, FL[0] + HEAD, W2)    # lobby window E of the door

# ---- E face: ~10 single columns (Sep 2026 pano from the SE), lower-level row at grade
column_stack(WE, [(263.9 + 3.70 * k, W1) for k in range(10)])

# ---- E wing N face, court faces, W face: not visible from any street; regular single columns (assumed)
column_stack(WN, [(-69.6, W1), (-66.1, W1), (-62.6, W1)], lower=False)
column_stack(WEW, [(277.6 + 3.35 * k, W1) for k in range(7)], lower=False)
column_stack(WSN, [(-95.0 + 3.40 * k, W1) for k in range(7)], lower=False)
column_stack(WW, [(265.7, W1), (270.5, W1)], lower=False)     # review: 2 columns in the Google 3D W oblique
door(WSN, WSN.sc(-79.00), WSN.ground(WSN.sc(-79.0)) + 0.05, 1.00, 2.15, glazed=False)   # rear service doors
door(WN, WN.sc(-66.10), WN.ground(WN.sc(-66.1)) + 0.05, 1.00, 2.15, glazed=False)

for W in walls:
    zb = min(W.ground(sv) for sv in (0.5, W.L / 2, W.L - 0.5)) - 0.40
    skin(W, zb, Z_PARAPET)
    # coping: light cast concrete cap over the parapet + skin, 0.04 proud
    W.box(W.mb, W.s0 - (0.04 if W.s0 < 0 else -0.04), W.s1 + (0.04 if W.s1 > W.L else -0.04),
          -MS["PARAPET_W"] - 0.02, OFF + 0.04, Z_PARAPET, Z_PARAPET + 0.07, CONC, "yYZzxX")
    W.mb.obj(f"F_{W.name}_skin", f"FACADE_{W.side}")
    W.db.obj(f"F_{W.name}_detail", "TRIM_DETAIL", collide=False)

# ================================================================== balcony stack (floors 2-6) + entrance porch
bal, bal_d = MB(), MB()
VF = V_S + OFF                                              # balconies tie into the skin
UP_T = 0.22                                                 # brick upstand thickness
for f in range(1, 6):
    F = FL[f]
    gbox(bal, bu0, bu1, bv0, VF, F - 0.20, F, CONC, "xXyzZ")                         # slab (white soffit)
    gbox(bal, bu0, bu1, bv0, bv0 + UP_T, F, F + 0.80, BRICK, "xXyYZ")                # brick front upstand (on the slab)
    gbox(bal, bu0, bu0 + UP_T, bv0 + UP_T, VF, F, F + 0.80, BRICK, "xXZ")             # W side upstand
    gbox(bal, bu1 - UP_T, bu1, bv0 + UP_T, VF, F, F + 0.80, BRICK, "xXZ")             # E side upstand
    zt = F + 1.07                                                                     # light rail on the upstand
    gbox(bal_d, bu0, bu1, bv0 + 0.06, bv0 + 0.12, zt - 0.05, zt, WHITE, "yYZz")
    gbox(bal_d, bu0 + 0.06, bu0 + 0.12, bv0 + 0.12, VF, zt - 0.05, zt, WHITE, "xXZz")
    gbox(bal_d, bu1 - 0.12, bu1 - 0.06, bv0 + 0.12, VF, zt - 0.05, zt, WHITE, "xXZz")
    for k in range(0, 9):
        u = bu0 + 0.15 + (bu1 - bu0 - 0.30) * k / 8
        gbox(bal_d, u - 0.025, u + 0.025, bv0 + 0.07, bv0 + 0.11, F + 0.80, zt - 0.05, WHITE, "xXyY")
    zc = (FL[f + 1] - 0.20) if f < 5 else bz0                # white columns: middle and E end
    for u in (-65.55, bu1 - 0.35):
        octo(bal, u, bv0 + 0.45, 0.13, F + 0.80, zc, WHITE)
# floor-1 porch podium (grade -> FL[0]), brick-faced, with the same upstand + rail on its E side only
g_porch = min(gzu(u, bv0 - 0.5) for u in (bu0, bu1))
gbox(bal, bu0, bu1, bv0, VF, g_porch - 0.30, FL[0], CONC, "xXyZ")
zc = FL[1] - 0.20
for u in (-65.55, bu1 - 0.35):
    octo(bal, u, bv0 + 0.45, 0.13, FL[0], zc, WHITE)
bal.obj("F_Balconies", "FACADE_S")
bal_d.obj("F_Balconies_rails", "TRIM_DETAIL", collide=False)

# ---- entrance stairs (S, down to the Fifth Ave walk), ramp (E along the front, 1:12), low sign wall
ent, ent_d = MB(), MB()
SU0, SU1 = -69.25, -66.95                                   # stair width (in front of the entrance pair)
g_st = gzu((SU0 + SU1) / 2, bv0 - 2.0)
n_r = max(2, round((FL[0] - g_st) / 0.175))
rise = (FL[0] - g_st) / n_r
for k in range(n_r - 1):                                    # step k top = FL[0] - (k + 1) * rise
    v1 = bv0 - k * 0.30
    gbox(ent, SU0, SU1, v1 - 0.30, v1, g_st - 0.30, FL[0] - (k + 1) * rise, CONC, "xXyZ")
v_bot = bv0 - (n_r - 1) * 0.30
for u in (SU0 + 0.05, SU1 - 0.05):                         # handrails along the stair
    for vv, zz in ((bv0, FL[0] + 0.90), (v_bot, g_st + 0.90)):
        gbox(ent_d, u - 0.025, u + 0.025, vv - 0.025, vv + 0.025, zz - 0.90, zz, WHITE, "xXyY")
    P0, P1 = Vector((*G(u, bv0), FL[0] + 0.90)), Vector((*G(u, v_bot), g_st + 0.90))
    d = (P0 - P1).normalized()
    side = EU.copy()
    up = d.cross(side).normalized()
    frame_box(ent_d, P1, d, side, up, 0, (P0 - P1).length, -0.025, 0.025, -0.025, 0.025, WHITE, "yYzZ")
# ramp: from the porch's E edge east along the front at 1:12 down to the walk
RV0, RV1 = bv0 + 0.20, V_S - 0.10                          # 1.95 m wide, against the brick
# foot grade: iterate the 1:12 length against the DEM at the foot (review: a single sample left a 0.2 m lip)
r_len = (FL[0] - gzu(bu1 + 10, RV0 + 1.0)) * 12.0
for _ in range(4):
    g_rmp = gzu(bu1 + r_len, RV0 + 1.0)
    r_len = (FL[0] - g_rmp) * 12.0
RU1 = bu1 + r_len
nseg = 8
U_OPEN = U_E + OFF                                          # past the E skin the ramp's N side is exposed
rz = lambda u: FL[0] - (FL[0] - g_rmp) * (u - bu1) / r_len
for k in range(nseg):
    ua, ub = bu1 + r_len * k / nseg, bu1 + r_len * (k + 1) / nseg
    za, zb_ = rz(ua), rz(ub)
    A = [Vector((*G(ua, RV0), za)), Vector((*G(ub, RV0), zb_)), Vector((*G(ub, RV1), zb_)), Vector((*G(ua, RV1), za))]
    ent.face(A, EZ, CONC)                                   # sloped ramp surface
    # S curb wall: sloped top 0.15 above the ramp, faces S (-v) and N (+v), bottom 0.30 under the local grade
    ca, cb = za + 0.15, zb_ + 0.15
    for vv, nrm in ((RV0 - 0.20, -EV), (RV0, EV)):
        ga, gb = gzu(ua, vv) - 0.30, gzu(ub, vv) - 0.30
        ent.face([Vector((*G(ua, vv), ga)), Vector((*G(ub, vv), gb)), Vector((*G(ub, vv), cb)),
                  Vector((*G(ua, vv), ca))], nrm, CONC)
    ent.face([Vector((*G(ua, RV0 - 0.20), ca)), Vector((*G(ub, RV0 - 0.20), cb)), Vector((*G(ub, RV0), cb)),
              Vector((*G(ua, RV0), ca))], EZ, CONC)
    # N side wall where the ramp has run past the SE corner
    if ub > U_OPEN:
        a = max(ua, U_OPEN)
        ent.face([Vector((*G(a, RV1), gzu(a, RV1 + 0.5) - 0.30)), Vector((*G(ub, RV1), gzu(ub, RV1 + 0.5) - 0.30)),
                  Vector((*G(ub, RV1), zb_)), Vector((*G(a, RV1), rz(a)))], EV, CONC)
# foot end faces (ramp + curb), down to 0.30 under grade
ent.face([Vector((*G(RU1, RV0), gzu(RU1, RV0) - 0.30)), Vector((*G(RU1, RV1), gzu(RU1, RV1) - 0.30)),
          Vector((*G(RU1, RV1), g_rmp)), Vector((*G(RU1, RV0), g_rmp))], EU, CONC)
ent.face([Vector((*G(RU1, RV0 - 0.20), gzu(RU1, RV0 - 0.20) - 0.30)), Vector((*G(RU1, RV0), gzu(RU1, RV0) - 0.30)),
          Vector((*G(RU1, RV0), g_rmp + 0.15)), Vector((*G(RU1, RV0 - 0.20), g_rmp + 0.15))], EU, CONC)
P0, P1 = Vector((*G(bu1, RV0 - 0.10), FL[0] + 0.95)), Vector((*G(RU1, RV0 - 0.10), g_rmp + 0.95))
for dz in (0.0, -0.45):                                     # galvanised top + mid rail on the S curb
    d = (P1 - P0).normalized()
    up = EV.cross(d).normalized() if EV.cross(d).z > 0 else -EV.cross(d).normalized()
    frame_box(ent_d, P0 + EZ * dz, d, EV, up, 0, (P1 - P0).length, -0.025, 0.025, -0.025, 0.025, WHITE, "yYzZ")
for k in range(int(r_len / 1.5) + 1):
    u = bu1 + min(k * 1.5, r_len)
    z = FL[0] - (FL[0] - g_rmp) * (u - bu1) / r_len
    gbox(ent_d, u - 0.025, u + 0.025, RV0 - 0.125, RV0 - 0.075, z + 0.15, z + 0.95, WHITE, "xXyY")
# low brick wall with the sign panel, W of the stairs
SW_U0, SW_U1, SW_V = SU0 - 1.60, SU0 - 0.20, bv0 - 1.60
g_sw = gzu((SW_U0 + SW_U1) / 2, SW_V - 0.5)
gbox(ent, SW_U0, SW_U1, SW_V, SW_V + 0.30, g_sw - 0.30, g_sw + 1.00, BRICK, "xXyYZ")
gbox(ent, SW_U0 - 0.03, SW_U1 + 0.03, SW_V - 0.03, SW_V + 0.33, g_sw + 1.00, g_sw + 1.06, CONC, "xXyYZz")
ent.obj("F_Entrance", "FACADE_S")
ent_d.obj("F_Entrance_rails", "TRIM_DETAIL", collide=False)
sb = MB()
gbox(sb, SW_U0 + 0.25, SW_U1 - 0.25, SW_V - 0.04, SW_V, g_sw + 0.40, g_sw + 0.90, BRONZE)
sign = sb.obj("SIGN_1", "SIGNS", collide=False)
sign["text"] = "(dark entrance sign panel on the low brick wall by the stairs; wording not legible in Street View)"

# ================================================================== parking deck: asphalt top, stall stripes
du0, du1, dv0, dv1 = DECK
dk, dk_d = MB(), MB()
i0, i1, j0, j1 = du0 + DECK_PW, du1 - DECK_PW, dv0 + DECK_PW, dv1 - DECK_PW
gbox(dk, i0, i1, j0, j1, Z_DECK, Z_DECK + 0.03, CONC, "Z")       # review: light concrete in Google 3D
for uu, sgn in ((i0, 1), (i1, -1)):                         # stalls along the W and E parapets, 2.7 m, aisle between
    for k in range(int((j1 - j0 - 0.6) / 2.7) + 1):
        v = j0 + 0.3 + k * 2.7
        gbox(dk_d, min(uu, uu + sgn * 5.2), max(uu, uu + sgn * 5.2), v - 0.05, v + 0.05, Z_DECK + 0.05,
             Z_DECK + 0.06, WHITE, "Z")
for uu in (i0 + 5.2, i1 - 5.2):                             # stall end lines
    gbox(dk_d, uu - 0.05, uu + 0.05, j0 + 0.3, j1 - 0.3, Z_DECK + 0.05, Z_DECK + 0.06, WHITE, "Z")
# concrete coping on the deck parapet
gbox(dk, du0 - 0.03, du1 + 0.03, dv0 - 0.03, dv0 + DECK_PW + 0.03, MS["Z_DECK_PARAPET"],
     MS["Z_DECK_PARAPET"] + 0.06, CONC, "xXyYZ")
gbox(dk, du0 - 0.03, du1 + 0.03, dv1 - DECK_PW - 0.03, dv1 + 0.03, MS["Z_DECK_PARAPET"],
     MS["Z_DECK_PARAPET"] + 0.06, CONC, "xXyYZ")
gbox(dk, du0 - 0.03, du0 + DECK_PW + 0.03, dv0 + DECK_PW + 0.03, dv1 - DECK_PW - 0.03, MS["Z_DECK_PARAPET"],
     MS["Z_DECK_PARAPET"] + 0.06, CONC, "xXZ")
gbox(dk, du1 - DECK_PW - 0.03, du1 + 0.03, dv0 + DECK_PW + 0.03, dv1 - DECK_PW - 0.03, MS["Z_DECK_PARAPET"],
     MS["Z_DECK_PARAPET"] + 0.06, CONC, "xXZ")
dk.obj("F_Deck", "DECK")
dk_d.obj("F_Deck_stripes", "TRIM_DETAIL", collide=False)

# ================================================================== roofs: copings, penthouse door + louvre, vents
rf, rf_d = MB(), MB()
for nm in ("M_RoofBulkheadW", "M_Penthouse", "M_PenthouseHigh", "M_Chimney", "M_PenthouseStep", "M_RoofBulkheadE"):
    u0, u1, v0, v1, zt = ROOFTOP[nm]
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, zt, zt + 0.06, CONC, "xXyYZz")
pu0, pu1, pv0, pv1, pz = ROOFTOP["M_Penthouse"]
gbox(rf, pu1, pu1 + 0.05, (pv0 + pv1) / 2 - 0.50, (pv0 + pv1) / 2 + 0.50, Z_ROOF, Z_ROOF + 2.10, BRONZE, "xXyYZ")
for k in range(8):                                          # louvre on the penthouse S face
    z = Z_ROOF + 2.6 + k * 0.30
    gbox(rf_d, pu0 + 2.0, pu1 - 0.6, pv0 - 0.06, pv0, z, z + 0.10, BRONZE, "yZz")
gbox(rf, (ROOFTOP["M_Chimney"][0]) + 0.35, ROOFTOP["M_Chimney"][1] - 0.35, ROOFTOP["M_Chimney"][2] + 0.35,
     ROOFTOP["M_Chimney"][3] - 0.35, ROOFTOP["M_Chimney"][4] + 0.06, ROOFTOP["M_Chimney"][4] + 0.08, BRONZE, "Z")
for (u, v) in ((-90.5, 268.0), (-78.0, 268.2), (-64.0, 282.0), (-64.0, 294.5), (-88.0, 272.0)):   # roof vents
    octo(rf_d, u, v, 0.15, Z_ROOF, Z_ROOF + 0.60, BRONZE, n=6)
gbox(rf, -79.5, -78.5, 269.5, 270.5, Z_ROOF, Z_ROOF + 0.55, CONC, "xXyYZ")                     # roof hatch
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
print("GRADES porch", round(g_porch, 2), "stair", round(g_st, 2), "ramp", round(g_rmp, 2), "ramp_len", round(r_len, 2),
      "sign wall", round(g_sw, 2))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
