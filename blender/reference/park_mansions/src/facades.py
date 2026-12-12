# Park Mansions (5023 Frew St, OSM way/544174646, cmu:false): facades and roofs (PASS 2).
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/park_mansions.blend \
#       --python blender/reference/park_mansions/src/facades.py
# Keeps PARK_MANSIONS_MASSING (massing.py: lidar-verified volumes, shadow source and collider core) and rebuilds
# every other child collection of PARK_MANSIONS.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2022, Frew St at the S front (pano 40.44022,-79.94110, headings 19, pitch 15 / 40): dark red-brown
#     brick shaft; S middle = two "triples" per floor (narrow-wide-narrow white sash group) on floors 4-10; the SW and SE
#     pavilion end faces = one wide window per floor; limestone base; in the middle two tall stone-framed windows with
#     transoms over two storeys (floors 2-3) and low basement-like windows at the shrub bed; the pavilions' stone base is
#     lower (floors 1-2) and ends under a band of carved lozenges (diamonds); stone attic on the pavilions above the
#     top-floor windows with two lozenge panels; a light stone band over the top-floor windows of the middle, brick
#     parapet with a stone coping.
#   User photosphere Apr 2024 (E driveway, 40.44058,-79.94079, headings 220 / 289 / 330): the MAIN ENTRANCE is the stone
#     frontispiece of the E entrance pavilion in the light court: double dark wood doors at drive grade under a
#     suspended verdigris copper marquee (tie rods to the wall), a carved cartouche above, two tall narrow windows and a
#     row of three small ones, benches and urns on the paving. Two-storey limestone base on all E faces with 6-over-6 /
#     6-over-1 double-hung sash, lozenges at the stone-brick line, glass-block areaway windows at grade.
#   User photosphere Apr 2024 (garage ramp N of the building, 40.44095,-79.94083): N middle repeats the S middle (two
#     tall stone-framed windows, two triples per floor above), a row of small windows over the garage, a white painted
#     concrete garage front with a dark door and a black railing above it, at the foot of the ramp near the NW pavilion.
#   Google 3D obliques (Dec 2026, headings 19 / 109 / 199 / 289): window columns of the long W and E faces (single,
#     triple, single on each pavilion; pairs on the blocks between pavilion and court / recess; 10 lights per floor on the
#     E light court), the W balustraded terrace, the brick penthouse spine with small windows and light copings.
import json
import math

import bmesh
import bpy
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "park_mansions", "PARK_MANSIONS"
HERE = ROOT + f"/blender/reference/{SLUG}/"
TH = -19.2
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy (massing.py frame)"""
    return (u * _c - v * _s, u * _s + v * _c)


# ------------------------------------------------------------------ numbers (massing.py)
OUTLINE = [
    (514.70, -367.40), (519.85, -367.40), (519.85, -366.02), (532.10, -366.02), (532.10, -367.30),
    (537.38, -367.30), (537.38, -356.60), (536.30, -356.60), (536.30, -352.10), (533.03, -352.10),
    (533.03, -330.10), (536.00, -330.10), (536.00, -325.60), (536.90, -325.60), (536.90, -314.72),
    (531.70, -314.72), (531.70, -315.98), (519.40, -315.98), (519.40, -314.85), (514.28, -314.85),
    (514.28, -330.20), (516.75, -330.20), (516.75, -336.10), (519.65, -336.10), (519.65, -346.30),
    (516.80, -346.30), (516.80, -352.15), (514.70, -352.15),
]
Z_ROOF, Z_PARAPET, PARAPET_W = 66.47, 67.40, 0.40
Z_PAV_TOP = 68.10
E_PAV = (533.03, 535.40, -345.40, -336.60, 44.55)
E_PAV_PARAPET = 45.15
E_CANOPY = (535.40, 537.45, -346.00, -338.10, 38.00, 38.45)
W_TERRACE = (514.28, 516.75, -343.20, -330.20, 35.35)
W_VEST = (516.75, 519.65, -339.10, -336.10, 41.17)
SPINE = [  # (name, u0, u1, v0, v1, top) windows on the long u faces
    ("PenthouseS", 523.20, 528.35, -357.35, -353.50, 70.95),
    ("CorridorS", 523.15, 526.45, -353.50, -343.90, 70.75),
    ("PenthouseC", 526.35, 529.90, -344.00, -338.55, 71.25),
    ("CorridorN", 523.00, 526.35, -338.55, -329.20, 70.80),
    ("PenthouseN", 522.95, 528.05, -329.20, -324.70, 70.95),
]
CHIMNEYS = [(524.70, 526.50, -321.45, -319.45, 69.80), (525.05, 526.45, -362.55, -360.40, 69.40)]

# Storeys: the E entrance landing is at 35.2 (DEM) and the door sill one riser up; 10 storeys to the roof deck at
# 66.47 (slab ~66.2) -> 3.05 m floor to floor. Floor 0 = basement / garage level, exposed on the N and W.
FL = {k: 35.70 + 3.05 * (k - 1) for k in range(0, 11)}
SILL, HEAD = 0.85, 2.45                  # window sill / head above the floor (Street View rows)
Z_STONE = 42.25                          # top of the two-storey limestone base (pavilions, E, W)
Z_STONE_MID = 45.45                      # S / N middle: stone runs up round the two-storey windows
Z_ATTIC = 63.80                          # pavilions: stone attic from under the top-floor windows
Z_BAND0, Z_BAND1 = 65.75, 66.35          # stone band over the top-floor windows
TALL = (39.00, 44.70)                    # two-storey windows of the S / N middle (floors 2-3)
SK = 0.14                                # masonry skin proud of the massing: window reveal depth
GW = 0.03                                # glass plane

BRICK, LIME, MEMB, COPPER, METAL = "MAT_BrickBrown", "MAT_Limestone", "MAT_RoofMembrane", "MAT_CopperRoof", "MAT_MetalPanel"
GLASS, WHITE, DARK = "MAT_Glass", "MAT_TrimWhite", "MAT_MullionDark"

ref = json.load(open(HERE + "ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
    return gz(*G(u, v))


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


# ------------------------------------------------------------------ materials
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


assert all(n in bpy.data.materials for n in (BRICK, LIME, MEMB, COPPER, METAL))      # from massing.py
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)     # shared glazing value (sash reads dark with sky glints)
mat(WHITE, (0.86, 0.86, 0.84), 0.4, 0.1)                  # white painted sash and frames, garage front (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                  # entrance doors, railings, tie rods (shared value)


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def poly(s, P, m, N=None, C=None):
        nrm = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            nrm += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if nrm.length < 1e-10:
            return
        if N is not None and nrm.dot(N) < 0:
            P = P[::-1]
        elif C is not None:
            ctr = sum(P, Vector((0, 0, 0))) / len(P)
            if nrm.dot(ctr - C) < 0:
                P = P[::-1]
        i = len(s.v)
        s.v += list(P)
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def hexa(s, c8, m, sides="FBTDLR"):
        C = sum(c8, Vector((0, 0, 0))) / 8
        F = {"D": (0, 1, 2, 3), "T": (4, 5, 6, 7), "B": (0, 1, 5, 4), "R": (1, 2, 6, 5), "F": (2, 3, 7, 6),
             "L": (3, 0, 4, 7)}
        for k, idx in F.items():
            if k in sides:
                s.poly([c8[i] for i in idx], m, C=C)

    def boxuv(s, u0, u1, v0, v1, z0, z1, m, sides="FBTDLR"):
        """axis-aligned box in grid G (F = +v, B = -v, R = +u, L = -u)"""
        q = [Vector((*G(u0, v0), 0)), Vector((*G(u1, v0), 0)), Vector((*G(u1, v1), 0)), Vector((*G(u0, v1), 0))]
        s.hexa([p + Vector((0, 0, z0)) for p in q] + [p + Vector((0, 0, z1)) for p in q], m, sides)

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
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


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


def put(mb, name, cname, collide=True, props=None):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


class Wall:
    """Wall frame on the grid-G segment a -> b; outward = right of a -> b. s along, w outward, z up."""

    def __init__(s, a, b):
        s.a, s.b = a, b
        du, dv = b[0] - a[0], b[1] - a[1]
        s.L = math.hypot(du, dv)
        s.du, s.dv = du / s.L, dv / s.L
        s.nu, s.nv = s.dv, -s.du

    def uv(s, sv, w=0.0):
        return (s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w)

    def P(s, sv, w, z):
        return Vector((*G(*s.uv(sv, w)), z))

    def N(s):
        return (s.P(0, 1, 0) - s.P(0, 0, 0)).normalized()

    def g(s, sv, w=1.0):
        return gz_uv(*s.uv(sv, w))

    def gmin(s, s0=0.0, s1=None, w=1.0):
        s1 = s.L if s1 is None else s1
        n = max(2, int((s1 - s0) / 0.8) + 2)
        return min(s.g(s0 + (s1 - s0) * k / (n - 1), w) for k in range(n))

    def quad(s, mb, s0, s1, z0, z1, w, m):
        if s1 - s0 > 1e-4 and z1 - z0 > 1e-4:
            mb.poly([s.P(s0, w, z0), s.P(s1, w, z0), s.P(s1, w, z1), s.P(s0, w, z1)], m, N=s.N())

    def box(s, mb, s0, s1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if s1 - s0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        c = [s.P(s0, w0, z0), s.P(s1, w0, z0), s.P(s1, w1, z0), s.P(s0, w1, z0),
             s.P(s0, w0, z1), s.P(s1, w0, z1), s.P(s1, w1, z1), s.P(s0, w1, z1)]
        mb.hexa(c, m, sides)

    def s_of(s, u, v):
        return (u - s.a[0]) * s.du + (v - s.a[1]) * s.dv

    def at(s, c):
        """s of a grid coordinate along the wall (u for walls running along u, v otherwise)"""
        return s.s_of(c, s.a[1]) if abs(s.du) > 0.5 else s.s_of(s.a[0], c)


N_E = len(OUTLINE)
WALLS = [Wall(OUTLINE[i], OUTLINE[(i + 1) % N_E]) for i in range(N_E)]


def convex(i):
    """corner at the START of edge i (CCW ring: a left turn is convex)"""
    p = WALLS[i - 1]
    q = WALLS[i]
    return p.du * q.dv - p.dv * q.du > 0


# ------------------------------------------------------------------ per-edge design
# Edge ids (CCW from the SW corner): 0 SW pav S, 2 S middle, 4 SE pav S, 5 SE pav E, 7 S block E, 9 E light court,
# 11 N block E, 13 NE pav E, 14 NE pav N, 16 N middle, 18 NW pav N, 19 W N part, 21 W step N, 23 W centre recess,
# 25 W step S, 27 W S part; the rest are short returns (plain).
PAV_S = {0: None, 1: None, 3: None, 4: None, 5: None, 6: None, 12: None, 13: None, 14: None, 15: None, 17: None,
         18: None, 19: (0.0, 10.75), 27: (4.45, 15.25)}           # None = whole edge in a corner pavilion
MIDDLE = (2, 16)
Z_TOP = {e: Z_PAV_TOP for e in (0, 1, 3, 4, 14, 15, 17, 18)}      # pavilion end bands (massing RAISED, 68.10)

# window groups: (kind, grid coordinate of the centre along the edge)
LAYOUT = {
    0: [("S", 517.275)], 4: [("S", 534.74)], 14: [("S", 534.30)], 18: [("S", 516.84)],
    2: [("T", 522.91), ("T", 529.04)], 16: [("T", 528.62), ("T", 522.48)],
    5: [("S", -365.90), ("T", -361.95), ("S", -358.00)],
    13: [("S", -324.20), ("T", -320.15), ("S", -316.10)],
    7: [("P", -354.35)], 11: [("P", -327.85)],
    9: [("P", -349.60), ("S", -346.30), ("S", -344.00), ("P", -341.00), ("S", -338.00), ("S", -335.40), ("P", -332.60)],
    27: [("P", -354.40), ("S", -358.00), ("T", -362.00), ("S", -366.00)],
    19: [("S", -316.25), ("T", -320.20), ("S", -324.20), ("P", -327.90)],
    25: [("P", -349.20)], 21: [("P", -333.15)],
    23: [("S", -337.40), ("S", -340.20), ("S", -343.00), ("S", -345.60)],
}
HALF = {"S": 0.65, "P": 1.10, "T": 1.50, "s": 0.45, "p": 0.85}
MULL = {"S": [], "P": [0.0], "T": [-0.825, 0.825], "s": [], "p": [0.0]}


def wv(e, s0, s1):
    """grid v (or u) range of an s range on edge e"""
    W = WALLS[e]
    return W.uv(s0), W.uv(s1)


# voids: (s0, s1, ztop) where a low piece of the massing stands against the wall (no skin, no windows)
def _void(e, c0, c1, ztop):
    W = WALLS[e]
    a, b = sorted((W.at(c0), W.at(c1)))
    return (a, b, ztop)


VOIDS = {
    9: [_void(9, E_PAV[2], E_PAV[3], E_PAV_PARAPET)],
    23: [_void(23, W_VEST[2], W_VEST[3], W_VEST[4])],
    22: [(0.0, WALLS[22].L, W_VEST[4])],
    21: [(0.0, WALLS[21].L, W_TERRACE[4])],
    20: [(0.0, WALLS[20].L, W_TERRACE[4])],
}
# garage door in the N middle (export pass, review defect 3): the skin leaves the door cell open
GAR_U = (524.30, 521.30)                                       # door u range near the NW pavilion (photosphere)
_gd = sorted(WALLS[16].at(c) for c in GAR_U)
GAR_Z = WALLS[16].g((_gd[0] + _gd[1]) / 2)                     # grade at the door (31.98)
VOIDS[16] = [(_gd[0], _gd[1], GAR_Z + 2.40)]


def in_pav(e, s):
    if e not in PAV_S:
        return False
    r = PAV_S[e]
    return r is None or r[0] - 1e-6 <= s <= r[1] + 1e-6


def zstone(e):
    return Z_STONE_MID if e in MIDDLE else Z_STONE


def mat_at(e, s, z):
    if z < zstone(e):
        return LIME
    if (in_pav(e, s) or e in MIDDLE) and z >= Z_ATTIC:   # S / N middle top storey: stone band (review defect 4)
        return LIME
    if Z_BAND0 <= z < Z_BAND1:
        return LIME
    return BRICK


# ------------------------------------------------------------------ openings
OPEN = {e: [] for e in range(N_E)}          # (s0, s1, z0, z1, kind)
GRADE_CLEAR = 0.20


DROPPED = []
MAX_CLIP = 0.25                     # a window clipped more than this by the grade is dropped (review defect 8)
MAX_CLIP_SASH = 0.10                # full double-hung sash groups: a shortened sash on the mulch reads wrong


def add_open(e, s0, s1, z0, z1, kind, clear=GRADE_CLEAR, min_h=0.55):
    W = WALLS[e]
    for a, b, zt in VOIDS.get(e, []):
        if s1 > a - 0.05 and s0 < b + 0.05 and z0 < zt + 0.30:
            return False
    g = min(W.g(s0), W.g(s1), W.g((s0 + s1) / 2))
    if z0 < g + clear:
        if g + clear - z0 > (MAX_CLIP_SASH if kind in ("S", "P", "T") else MAX_CLIP):
            DROPPED.append((e, round(s0, 2), round(z0, 2), kind, round(g, 2)))
            return False
        z0 = g + clear
        if z1 - z0 < min_h:
            return False
    OPEN[e].append((s0, s1, z0, z1, kind))
    return True


for e, groups in LAYOUT.items():
    W = WALLS[e]
    for kind, c in groups:
        sc = W.at(c)
        h = HALF[kind]
        if e in MIDDLE:
            for k in range(4, 10):                                     # floor 10 is the stone band (below)
                add_open(e, sc - h, sc + h, FL[k] + SILL, FL[k] + HEAD, kind)
            add_open(e, sc - h, sc + h, TALL[0], TALL[1], "TALL")
            if e != 16:                                                # S: low windows of floor 1 under the tall ones
                for off in (-0.75, 0.75):
                    add_open(e, sc + off - 0.45, sc + off + 0.45, FL[1] + 0.70, FL[1] + 1.70, "s")
            continue
        for k in range(1, 11):
            add_open(e, sc - h, sc + h, FL[k] + SILL, FL[k] + HEAD, kind)
        # basement windows where the grade falls away (N / W); glass-block areaway lights on the E driveway faces
        g = W.g(sc)
        if g < FL[0] + 0.55:
            add_open(e, sc - 0.45, sc + 0.45, FL[0] + 0.75, FL[0] + 1.85, "s")
        elif e in (5, 7, 9, 11, 13) and g < FL[1] + 0.40:
            add_open(e, sc - 0.45, sc + 0.45, g + 0.05, min(g + 0.50, FL[1] + SILL - 0.30), "block", 0.02, 0.25)

# S / N middle (review defects 4 and 6): floor 10 = a row of 4 pairs in the stone top band (Google 3D 19 / 199);
# N floor 1 = a regular row of 6 small windows over the garage front (199 oblique)
for e in MIDDLE:
    W = WALLS[e]
    for k in range(4):
        sc = W.L * (k + 0.5) / 4
        add_open(e, sc - HALF["p"], sc + HALF["p"], FL[10] + SILL, FL[10] + HEAD, "p")
W = WALLS[16]
for k in range(6):
    sc = W.L * (k + 0.5) / 6
    add_open(16, sc - 0.45, sc + 0.45, FL[1] + 0.70, FL[1] + 1.70, "s")

# W vestibule (stone bay in the W recess): its W face continues edge 21's plane; door onto the W terrace + window
VEST_W = Wall((W_VEST[0], W_VEST[3]), (W_VEST[0], W_VEST[2]))      # u 516.75, outward -u, s = 0 at v -336.10
VEST_S = Wall((W_VEST[0], W_VEST[2]), (W_VEST[1], W_VEST[2]))      # v -339.10, outward -v


# ------------------------------------------------------------------ masonry skin with real reveals
def skin(mb, e, W, opens, voids, zb, zt, mat_fn, ext0, ext1):
    zs = {zb, zt}
    for o in opens:
        zs.update((o[2], o[3]))
    for a, b, zv in voids:
        zs.add(zv)
    for zz in (zstone(e), Z_ATTIC, Z_BAND0, Z_BAND1):
        zs.add(zz)
    zs = sorted(z for z in zs if zb - 1e-6 <= z <= zt + 1e-6)
    pav = PAV_S.get(e)
    for za, zc in zip(zs, zs[1:]):
        if zc - za < 1e-4:
            continue
        zm = (za + zc) / 2
        S0, S1 = -ext0, W.L + ext1
        sb = {S0, S1}
        cov = [o for o in opens if o[2] <= za + 1e-6 and o[3] >= zc - 1e-6]
        vcov = [v for v in voids if zm < v[2]]
        for o in cov:
            sb.update((o[0], o[1]))
        for v in vcov:
            sb.update((max(S0, v[0]), min(S1, v[1])))
        if pav:
            sb.update((max(S0, pav[0]), min(S1, pav[1])))
        sb = sorted(x for x in sb if S0 - 1e-6 <= x <= S1 + 1e-6)
        cells = []
        for sa, sc_ in zip(sb, sb[1:]):
            if sc_ - sa < 1e-4:
                continue
            sm = (sa + sc_) / 2
            if any(o[0] <= sm <= o[1] for o in cov):
                cells.append([sa, sc_, "open"])
            elif any(v[0] <= sm <= v[1] for v in vcov):
                cells.append([sa, sc_, "void"])
            else:
                m = mat_fn(e, sm, zm)
                if cells and cells[-1][2] == m:
                    cells[-1][1] = sc_
                else:
                    cells.append([sa, sc_, m])
        for i, (sa, sc_, m) in enumerate(cells):
            if m in ("open", "void"):
                continue
            sides = "F"
            if (i > 0 and cells[i - 1][2] == "open") or (i == 0 and ext0 > 0):
                sides += "L"
            if i + 1 < len(cells) and cells[i + 1][2] == "open":
                sides += "R"
            if abs(zc - zt) < 1e-6 or any(abs(o[2] - zc) < 1e-6 and o[0] < sc_ and o[1] > sa for o in opens):
                sides += "T"
            if any(abs(o[3] - za) < 1e-6 and o[0] < sc_ and o[1] > sa for o in opens):
                sides += "D"
            W.box(mb, sa, sc_, 0.0, SK, za, zc, m, sides)


def window(W, mb, det, s0, s1, z0, z1, kind):
    """white sash in the reveal: glass, frame, mullions, meeting rail(s), stone sill"""
    W.quad(det, s0, s1, z0, z1, GW, GLASS)
    f, d0, d1 = 0.07, 0.0, 0.10
    W.box(det, s0, s0 + f, d0, d1, z0, z1, WHITE, sides="FR")
    W.box(det, s1 - f, s1, d0, d1, z0, z1, WHITE, sides="FL")
    W.box(det, s0, s1, d0, d1, z1 - f, z1, WHITE, sides="FD")
    W.box(det, s0, s1, d0, d1, z0, z0 + f, WHITE, sides="FT")
    c = (s0 + s1) / 2
    if kind == "block":                     # glass-block areaway light: white grid
        for k in (1, 2):
            sk = s0 + (s1 - s0) * k / 3
            W.box(det, sk - 0.02, sk + 0.02, d0, 0.08, z0, z1, WHITE, sides="FLR")
        W.box(det, s0, s1, d0, 0.08, (z0 + z1) / 2 - 0.02, (z0 + z1) / 2 + 0.02, WHITE, sides="FTD")
        return
    if kind == "TALL":                      # two-storey stone-framed window: 3 lights, transom, upper panes
        for m_ in MULL["T"]:
            W.box(det, c + m_ - 0.08, c + m_ + 0.08, d0, d1, z0, z1, WHITE, sides="FLR")
        for zz in (z0 + 1.55, z1 - 1.30, z1 - 0.65):
            W.box(det, s0, s1, d0, d1, zz - 0.05, zz + 0.05, WHITE, sides="FTD")
        # stone surround (jambs, head with a moulded label) proud of the stone skin
        W.box(mb, s0 - 0.30, s0, 0.0, SK + 0.08, z0 - 0.15, z1 + 0.30, LIME, sides="FLRT")
        W.box(mb, s1, s1 + 0.30, 0.0, SK + 0.08, z0 - 0.15, z1 + 0.30, LIME, sides="FLRT")
        W.box(mb, s0 - 0.40, s1 + 0.40, 0.0, SK + 0.14, z1 + 0.30, z1 + 0.55, LIME)
        W.box(mb, s0 - 0.10, s1 + 0.10, 0.0, SK + 0.08, z0 - 0.15, z0, LIME, sides="FTLR")
        return
    for m_ in MULL.get(kind, []):
        W.box(det, c + m_ - 0.075, c + m_ + 0.075, d0, d1, z0, z1, WHITE, sides="FLR")
    zr = z0 + 0.52 * (z1 - z0)                                   # double-hung meeting rail
    W.box(det, s0, s1, d0, d1 - 0.01, zr - 0.035, zr + 0.035, WHITE, sides="FTD")
    W.box(det, s0 - 0.06, s1 + 0.06, 0.0, SK + 0.05, z0 - 0.10, z0, LIME, sides="FTDLR")   # stone sill


def diamond(W, mb, sc, zc, r, w0=SK):
    """carved lozenge: a stone diamond proud of the wall with a brick-red diamond inset (Street View)"""
    pts = [(sc, zc - r), (sc + r, zc), (sc, zc + r), (sc - r, zc)]
    P0 = [W.P(a, w0, b) for a, b in pts]
    P1 = [W.P(a, w0 + 0.05, b) for a, b in pts]
    mb.poly(P1, LIME, N=W.N())
    ctr = W.P(sc, w0 + 0.025, zc)
    for i in range(4):
        j = (i + 1) % 4
        mb.poly([P0[i], P0[j], P1[j], P1[i]], LIME, C=ctr)
    ri = r * 0.55
    mb.poly([W.P(sc + a * ri, w0 + 0.065, zc + b * ri) for a, b in ((0, -1), (1, 0), (0, 1), (-1, 0))], BRICK, N=W.N())


# ================================================================== the tower faces
fac, det = MB(), MB()
for e, W in enumerate(WALLS):
    zb = W.gmin(w=1.0) - 0.30
    zt = Z_TOP.get(e, Z_PARAPET)
    ext0 = SK if convex(e) else 0.0
    skin(fac, e, W, OPEN[e], VOIDS.get(e, []), zb, zt, mat_at, ext0, 0.0)
    for (s0, s1, z0, z1, kind) in OPEN[e]:
        window(W, fac, det, s0, s1, z0, z1, kind)
    # stone string course at the top of the stone base, stone band cornice over the top floor, parapet coping
    zs_ = zstone(e)
    voids = VOIDS.get(e, [])
    segs = [(-ext0, W.L)]
    for a, b, zv in voids:
        if zs_ < zv:
            segs = [(x0, min(x1, a)) for x0, x1 in segs if x0 < a] + [(max(x0, b), x1) for x0, x1 in segs if x1 > b]
    for x0, x1 in segs:
        if x1 - x0 > 0.05:
            W.box(fac, x0, x1, 0.0, SK + 0.08, zs_ - 0.05, zs_ + 0.20, LIME, sides="FTDL" if x0 < 0 else "FTD")
    W.box(fac, -ext0, W.L, 0.0, SK + 0.12, Z_BAND1 - 0.12, Z_BAND1 + 0.06, LIME, sides="FTDL" if ext0 else "FTD")
    W.box(fac, -ext0 - 0.04, W.L, -PARAPET_W, SK + 0.06, zt, zt + 0.12, LIME,
          sides="FTDL" if ext0 else "FTD")
    # lozenges at the stone / brick line (over each floor-2 window; centred on plain faces of the base)
    if e not in MIDDLE:
        cs = sorted({round((o[0] + o[1]) / 2, 3) for o in OPEN[e] if abs(o[2] - (FL[2] + SILL)) < 0.01})
        if not cs and W.L > 2.0 and not voids:
            cs = [W.L / 2]
        for sc in cs:
            diamond(W, det, sc, Z_STONE - 0.60, 0.30)
    # pavilion attics: two large lozenge panels over the top-floor window of every end face
    if e in (0, 4, 14, 18):
        for off in (-1.15, 1.15):
            W.box(fac, W.L / 2 + off - 0.62, W.L / 2 + off + 0.62, 0.0, SK + 0.06, 66.55, 67.85, LIME, sides="FTDLR")
            diamond(W, det, W.L / 2 + off, 67.20, 0.50, w0=SK + 0.06)
    if e in (5, 13):
        for c in ((-365.90, -358.00) if e == 5 else (-324.20, -316.10)):
            diamond(W, det, W.at(c), 66.85, 0.38)
    if e in (19, 27):
        for c in ((-316.25, -324.20) if e == 19 else (-358.00, -366.00)):
            diamond(W, det, W.at(c), 66.85, 0.38)

# W vestibule: limestone bay with a door onto the W terrace and a window over it, coping
vs, vd = MB(), MB()
zt_t = W_TERRACE[4]
s_d = VEST_W.L / 2 + 0.25
# stone door surround as a frame (export pass, review defect 2): two jambs and a head, the french door shows between
VEST_W.box(vs, s_d - 0.75, s_d - 0.55, 0.0, 0.22, FL[1], FL[1] + 2.60, LIME, sides="FLRT")
VEST_W.box(vs, s_d + 0.55, s_d + 0.75, 0.0, 0.22, FL[1], FL[1] + 2.60, LIME, sides="FLRT")
VEST_W.box(vs, s_d - 0.55, s_d + 0.55, 0.0, 0.22, FL[1] + 2.40, FL[1] + 2.60, LIME, sides="FDT")
VEST_W.box(vd, s_d - 0.55, s_d + 0.55, 0.0, 0.04, FL[1], FL[1] + 2.40, WHITE, sides="F")      # french door frame
VEST_W.quad(vd, s_d - 0.47, s_d + 0.47, FL[1] + 0.10, FL[1] + 2.32, 0.05, GLASS)
VEST_W.box(vd, s_d - 0.03, s_d + 0.03, 0.04, 0.08, FL[1], FL[1] + 2.40, WHITE, sides="FLR")
VEST_W.box(vs, s_d - 0.75, s_d + 0.75, 0.0, 0.60, zt_t, FL[1], LIME)                         # step (0.35 -> 2 risers)
VEST_W.box(vs, s_d - 0.75, s_d + 0.75, 0.0, 0.95, zt_t, (zt_t + FL[1]) / 2, LIME)
window(VEST_W, vs, vd, s_d - 0.65, s_d + 0.65, 39.30, 40.70, "S")             # under the bay top (41.17)
window(VEST_S, vs, vd, VEST_S.L / 2 - 0.45, VEST_S.L / 2 + 0.45, 39.30, 40.70, "S")
vs.boxuv(W_VEST[0] - 0.08, W_VEST[1], W_VEST[2] - 0.08, W_VEST[3], W_VEST[4], W_VEST[4] + 0.15, LIME)
put(vs, "W_Vestibule", "FACADE_W")
put(vd, "W_VestibuleDetail", "WINDOW_DETAIL", collide=False)

# W terrace: stone balustrade on its free edges (S edge v -343.20, W edge u 514.28); coping on the plinth
tb, td = MB(), MB()
U0, U1, V0, V1, ZT = W_TERRACE
tb.boxuv(U0 - 0.05, U1, V0 - 0.05, V1, ZT - 0.20, ZT, LIME, sides="FBLRT")                  # coping slab edge
# S edge (v -343.20), W edge (u 514.28) and the E edge open to the W recess (u 516.75, from the S rail to the
# vestibule; review defect 5: a 3.7 m drop). Each Wall's outward side is off the terrace.
for R in (Wall((U0, V1), (U0, V0)), Wall((U0, V0), (U1, V0)), Wall((U1, V0 + 0.32), (U1, W_VEST[2]))):
    # rail (collides: a solid edge for the player) and plinth; balusters are detail
    R.box(tb, 0.0, R.L, -0.30, 0.0, ZT, ZT + 0.18, LIME)
    R.box(tb, 0.0, R.L, -0.32, 0.02, ZT + 0.85, ZT + 0.98, LIME)
    n = int(R.L / 0.30)
    for k in range(n):
        sk = (k + 0.5) * R.L / n
        R.box(td, sk - 0.07, sk + 0.07, -0.22, -0.08, ZT + 0.18, ZT + 0.85, LIME, sides="FBLR")
    for sk in (0.15, R.L - 0.15):
        R.box(tb, sk - 0.17, sk + 0.17, -0.32, 0.02, ZT + 0.18, ZT + 0.85, LIME, sides="FBLR")
put(tb, "W_TerraceBalustrade", "FACADE_W")
put(td, "W_TerraceBalusters", "RAIL_DETAIL", collide=False)

# ================================================================== main entrance (E light court frontispiece)
en, ed = MB(), MB()
EF = Wall((E_PAV[1], E_PAV[2]), (E_PAV[1], E_PAV[3]))       # u 535.40, outward +u, s = 0 at v -345.40
DC = EF.at(-342.05)                                          # door under the middle of the marquee (lidar)
Z_LAND = 35.35                                               # landing paving: DEM 35.15-35.26 + one riser
DH = 2.40                                                    # door head 37.75, under the marquee (38.00)
# landing under the marquee (attached; one 0.10-0.20 riser to the drive)
g_l = min(gz_uv(u, v) for u in (535.6, 537.6) for v in (-345.6, -342.0, -338.5))
en.boxuv(E_PAV[1], 537.40, -345.60, -338.50, g_l - 0.30, Z_LAND, LIME, sides="FBLRT")
# projecting central bay (frontispiece) 0.18 proud, from the landing to the pavilion parapet
B0, B1 = DC - 2.00, DC + 2.00
# (export pass, review defect 1) three boxes so the door opening DC +- 0.95 stays open up to the door head
EF.box(en, B0, DC - 0.95, 0.0, 0.18, Z_LAND, E_PAV_PARAPET + 0.25, LIME, sides="FLT")
EF.box(en, DC + 0.95, B1, 0.0, 0.18, Z_LAND, E_PAV_PARAPET + 0.25, LIME, sides="FRT")
EF.box(en, DC - 0.95, DC + 0.95, 0.0, 0.18, Z_LAND + DH, E_PAV_PARAPET + 0.25, LIME, sides="FT")
EF.box(en, B0 - 0.10, B1 + 0.10, 0.0, 0.30, E_PAV_PARAPET + 0.10, E_PAV_PARAPET + 0.30, LIME)     # cap
# portal: pilasters + lintel round the recessed double door
EF.box(en, DC - 1.35, DC - 0.95, 0.18, 0.42, Z_LAND, Z_LAND + DH, LIME, sides="FLR")
EF.box(en, DC + 0.95, DC + 1.35, 0.18, 0.42, Z_LAND, Z_LAND + DH, LIME, sides="FLR")
EF.box(en, DC - 1.45, DC + 1.45, 0.18, 0.46, Z_LAND + DH, E_CANOPY[4] - 0.02, LIME)
# door reveal (dark) and the two wood leaves with glazed upper panels, at the massing face
EF.box(en, DC - 0.95, DC - 0.90, 0.0, 0.18, Z_LAND, Z_LAND + DH, LIME, sides="R")
EF.box(en, DC + 0.90, DC + 0.95, 0.0, 0.18, Z_LAND, Z_LAND + DH, LIME, sides="L")
EF.box(en, DC - 0.95, DC + 0.95, 0.0, 0.18, Z_LAND + DH - 0.05, Z_LAND + DH, LIME, sides="D")
EF.quad(en, DC - 0.90, DC + 0.90, Z_LAND, Z_LAND + DH, 0.02, DARK)
for a, b in ((DC - 0.80, DC - 0.10), (DC + 0.10, DC + 0.80)):
    EF.quad(ed, a, b, Z_LAND + 1.10, Z_LAND + 2.35, 0.035, GLASS)
    EF.box(ed, a, b, 0.02, 0.06, Z_LAND + 0.25, Z_LAND + 0.95, DARK, sides="FTDLR")          # lower panel
EF.box(ed, DC - 0.03, DC + 0.03, 0.02, 0.07, Z_LAND, Z_LAND + DH, DARK, sides="FLR")
EF.box(ed, DC - 0.06, DC + 0.06, 0.07, 0.10, Z_LAND + 1.00, Z_LAND + 1.08, "MAT_MetalPanel")  # pulls
# carved cartouche over the marquee (arched panel) and the frontispiece windows
ZC0 = E_CANOPY[5] + 0.25
arc = [(DC + 1.0 * math.cos(math.pi * k / 8), ZC0 + 0.70 + 0.55 * math.sin(math.pi * k / 8)) for k in range(9)]
pts = [(DC + 1.0, ZC0)] + arc + [(DC - 1.0, ZC0)]
en.poly([EF.P(a, 0.30, b) for a, b in pts], LIME, N=EF.N())
for (a0, b0), (a1, b1) in zip(pts, pts[1:] + pts[:1]):
    en.poly([EF.P(a0, 0.18, b0), EF.P(a1, 0.18, b1), EF.P(a1, 0.30, b1), EF.P(a0, 0.30, b0)], LIME,
            C=EF.P(DC, 0.24, ZC0 + 0.5))
diamond(EF, ed, DC, ZC0 + 0.62, 0.32, w0=0.30)
for a, b in ((DC - 0.80, DC - 0.08), (DC + 0.08, DC + 0.80)):              # two tall narrow windows (floor 2)
    EF.quad(ed, a, b, 40.15, 42.70, 0.20, GLASS)
EF.box(en, DC - 0.90, DC + 0.90, 0.18, 0.30, 40.00, 40.15, LIME)
EF.box(ed, DC - 0.08, DC + 0.08, 0.18, 0.28, 40.15, 42.70, LIME, sides="FLR")
for zz in (41.70,):
    EF.box(ed, DC - 0.80, DC + 0.80, 0.18, 0.24, zz - 0.04, zz + 0.04, WHITE, sides="FTD")
EF.box(en, DC - 0.90, DC + 0.90, 0.18, 0.32, 42.70, 42.95, LIME)
for k in (-1, 0, 1):                                                     # row of three small windows (floor 3)
    EF.quad(ed, DC + 0.62 * k - 0.24, DC + 0.62 * k + 0.24, 43.15, 44.05, 0.20, GLASS)
for side in (-1, 1):                                                     # carved vertical panels flanking
    sc = DC + side * 1.55
    EF.box(ed, sc - 0.22, sc + 0.22, 0.18, 0.24, 39.80, 44.30, LIME, sides="FTDLR")
    for zz in (40.60, 42.05, 43.50):
        diamond(EF, ed, sc, zz, 0.18, w0=0.24)
# N part of the pavilion front: floor-1 window under a small copper hood, floor-2 window; S face / N face windows
for kind, c in (("s", -337.45),):                       # N of the marquee (its edge is v -338.02)
    s = EF.at(c)
    window(EF, en, ed, s - 0.45, s + 0.45, FL[1] + SILL, FL[1] + HEAD, "s")
    EF.box(en, s - 0.55, s + 0.55, 0.0, 0.55, FL[1] + HEAD + 0.15, FL[1] + HEAD + 0.30, COPPER)
    window(EF, en, ed, s - 0.45, s + 0.45, FL[2] + SILL, FL[2] + HEAD, "s")
ES = Wall((E_PAV[0], E_PAV[2]), (E_PAV[1], E_PAV[2]))       # v -345.40, outward -v
EN = Wall((E_PAV[1], E_PAV[3]), (E_PAV[0], E_PAV[3]))       # v -336.60, outward +v
for Wl in (ES, EN):
    for k in (1, 2):
        window(Wl, en, ed, Wl.L / 2 - 0.45, Wl.L / 2 + 0.45, FL[k] + SILL, FL[k] + HEAD, "s")
# pavilion parapet coping
en.boxuv(E_PAV[0], E_PAV[1] + 0.06, E_PAV[2] - 0.06, E_PAV[3] + 0.06, E_PAV_PARAPET, E_PAV_PARAPET + 0.10, LIME,
         sides="FBRT")
# copper marquee: the slab is massing M_TerraceE (38.00-38.45); here the moulded fascia, scalloped valance and the
# two tie rods back to the wall (Street View: chains / rods from the frontispiece)
CU0, CU1, CV0, CV1, CZ0, CZ1 = E_CANOPY
# (kept inside the lidar slab footprint: an overhang past it shows up as a model-only cell)
en.boxuv(CU1 - 0.16, CU1 - 0.02, CV0 + 0.02, CV1 - 0.02, CZ0 - 0.15, CZ1 + 0.10, COPPER, sides="FBLRTD")
en.boxuv(CU0, CU1 - 0.16, CV0 + 0.02, CV0 + 0.12, CZ0 - 0.15, CZ1 + 0.10, COPPER, sides="FBRTD")
en.boxuv(CU0, CU1 - 0.16, CV1 - 0.12, CV1 - 0.02, CZ0 - 0.15, CZ1 + 0.10, COPPER, sides="FBRTD")
for k in range(int((CV1 - CV0) / 0.5)):                                     # valance scallops (detail)
    v = CV0 + 0.25 + 0.5 * k
    ed.boxuv(CU1 - 0.06, CU1 - 0.03, v - 0.18, v + 0.18, CZ0 - 0.30, CZ0 - 0.15, COPPER, sides="RLFBD")
for v in (CV0 + 0.60, CV1 - 0.60):
    a = Vector((*G(CU1 - 0.15, v), CZ1 + 0.05))
    b = Vector((*G(E_PAV[1] + 0.20, v), 41.60))
    dlt = Vector((*G(0, 0.03), 0)) - Vector((*G(0, 0), 0))
    up = Vector((0, 0, 0.03))
    ed.hexa([a - dlt - up, a + dlt - up, b + dlt - up, b - dlt - up, a - dlt + up, a + dlt + up, b + dlt + up,
             b - dlt + up], DARK, sides="TDLR")
# lamps under the marquee (two dark lantern boxes)
for v in (CV0 + 1.6, CV1 - 1.6):
    ed.boxuv(536.55, 536.85, v - 0.15, v + 0.15, CZ0 - 0.55, CZ0 - 0.15, DARK)
put(en, "E_Entrance", "FACADE_ENTRANCE")
put(ed, "E_EntranceDetail", "ENTRANCE_DETAIL", collide=False)

# ================================================================== N middle: garage front at the foot of the ramp
gr, grd = MB(), MB()
NM = WALLS[16]                                                # u 531.70 -> 519.40, outward +v
GD0, GD1 = NM.at(GAR_U[0]), NM.at(GAR_U[1])                   # garage door near the NW pavilion (photosphere)
g_g = GAR_Z
GT = 35.00
GW_ = 0.60                                                    # white concrete front, proud of the stone base
for a, b in ((0.0, GD0), (GD1, NM.L)):
    zb_ = NM.gmin(a, b) - 0.30
    NM.box(gr, a, b, 0.0, GW_, zb_, GT, WHITE, sides="FTLR")
NM.box(gr, GD0, GD1, 0.0, GW_, g_g + 2.40, GT, WHITE, sides="FTD")
NM.quad(gr, GD0, GD1, g_g, g_g + 2.40, 0.02, DARK)                                      # overhead door (reads dark)
for k in range(1, 8):
    NM.box(grd, GD0, GD1, 0.02, 0.06, g_g + 0.30 * k - 0.02, g_g + 0.30 * k + 0.02, "MAT_MetalPanel", sides="FTD")
NM.box(gr, GD0, GD0 + 0.02, 0.0, GW_, g_g, g_g + 2.40, WHITE, sides="R")
NM.box(gr, GD1 - 0.02, GD1, 0.0, GW_, g_g, g_g + 2.40, WHITE, sides="L")
# black railing along the top of the garage front
for a, b in ((0.10, NM.L - 0.10),):
    NM.box(grd, a, b, GW_ - 0.08, GW_ - 0.03, GT + 0.95, GT + 1.00, DARK)
    NM.box(grd, a, b, GW_ - 0.08, GW_ - 0.03, GT + 0.10, GT + 0.14, DARK, sides="FBTD")
    n = int((b - a) / 0.14)
    for k in range(n + 1):
        sk = a + (b - a) * k / n
        NM.box(grd, sk - 0.012, sk + 0.012, GW_ - 0.07, GW_ - 0.045, GT, GT + 0.95, DARK, sides="FBLR")
put(gr, "N_GarageFront", "FACADE_N")
put(grd, "N_GarageDetail", "RAIL_DETAIL", collide=False)

# ================================================================== roofs: penthouse spine windows + copings, chimney caps
rf, rfd = MB(), MB()
for nm, u0, u1, v0, v1, ztop in SPINE:
    rf.boxuv(u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, ztop - 0.12, ztop + 0.04, LIME)     # light coping
    for uu, out in ((u0, -1), (u1, 1)):
        Wl = Wall((uu, v1), (uu, v0)) if out < 0 else Wall((uu, v0), (uu, v1))
        n = int((Wl.L - 0.8) / 2.4)
        for k in range(n):
            sc = Wl.L * (k + 0.5) / n
            Wl.quad(rfd, sc - 0.40, sc + 0.40, Z_ROOF + 1.55, Z_ROOF + 2.75, 0.02, GLASS)
            Wl.box(rfd, sc - 0.46, sc + 0.46, 0.0, 0.06, Z_ROOF + 1.47, Z_ROOF + 1.55, LIME, sides="FTLR")
            Wl.box(rfd, sc - 0.46, sc + 0.46, 0.0, 0.05, Z_ROOF + 2.75, Z_ROOF + 2.83, WHITE, sides="FDLR")
# roof doors from the stair head onto the roof (S and N faces of the centre block)
for v, out in ((-344.00, -1), (-338.55, 1)):
    Wl = Wall((526.35, v), (529.90, v)) if out < 0 else Wall((529.90, v), (526.35, v))
    Wl.quad(rfd, Wl.L / 2 - 0.45, Wl.L / 2 + 0.45, Z_ROOF, Z_ROOF + 2.10, 0.02, "MAT_MetalPanel")
for u0, u1, v0, v1, ztop in CHIMNEYS:
    rf.boxuv(u0 - 0.08, u1 + 0.08, v0 - 0.08, v1 + 0.08, ztop - 0.10, ztop + 0.06, LIME)
# pavilion tops (review defect 7): light stone over the end bands and piers (+0.02 over the massing's copper top),
# small verdigris copper caps (box + shallow pyramid) on the two end-face corners and on the pier of each pavilion
pv = MB()


def g_ext(ob):
    us, vs_, zs_ = [], [], []
    for vx in ob.data.vertices:
        p = ob.matrix_world @ vx.co
        us.append(p.x * _c + p.y * _s)
        vs_.append(-p.x * _s + p.y * _c)
        zs_.append(p.z)
    return min(us), max(us), min(vs_), max(vs_), max(zs_)


def copper_cap(u0, u1, v0, v1, z0):
    pv.boxuv(u0, u1, v0, v1, z0, z0 + 0.25, COPPER, sides="FBLRT")
    apex = Vector((*G((u0 + u1) / 2, (v0 + v1) / 2), z0 + 0.47))
    q = [Vector((*G(a, b), z0 + 0.25)) for a, b in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i in range(4):
        pv.poly([q[i], q[(i + 1) % 4], apex], COPPER, C=Vector((*G((u0 + u1) / 2, (v0 + v1) / 2), z0 + 0.2)))


MASS = bpy.data.collections[TOP + "_MASSING"].objects
for tag in ("SW", "SE", "NW", "NE"):
    west, south = tag[1] == "W", tag[0] == "S"
    u0, u1, v0, v1, zt_e = g_ext(MASS[f"M_Pav{tag}_End"])
    pv.boxuv(u0, u1, v0, v1, zt_e, zt_e + 0.02, LIME, sides="FBLRT")
    ve = v0 - 0.22 if south else v1 - 0.78                    # cap reaches over the end-face coping (0.20 proud)
    for uc in (u0 - 0.22, u1 - 0.78):
        copper_cap(uc, uc + 1.0, ve, ve + 1.0, zt_e + 0.02)
    p0, p1, q0, q1, zt_p = g_ext(MASS[f"M_Pav{tag}_Pier"])
    pv.boxuv(p0, p1, q0, q1, zt_p, zt_p + 0.02, LIME, sides="FBLRT")
    uc = p0 - 0.08 if west else p1 - 0.82
    vc = q1 - 0.90 if south else q0
    copper_cap(uc, uc + 0.90, vc, vc + 0.90, zt_p + 0.02)
put(pv, "R_PavilionCaps", "ROOFS_DETAIL", collide=False)

put(rf, "R_SpineCopings", "ROOFS")
put(rfd, "R_SpineWindows", "ROOFS_DETAIL", collide=False)

# ================================================================== put the tower faces
put(fac, "T_Facades", "FACADE_TOWER")
put(det, "T_WindowDetail", "WINDOW_DETAIL", collide=False)

# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m) on everything
for c in top.children_recursive:
    for ob in c.objects:
        me = ob.data
        if me is None or not hasattr(me, "uv_layers"):
            continue
        uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        for p in me.polygons:
            n_ = p.normal
            ax = max(range(3), key=lambda k: abs(n_[k]))
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)

tris = sum(len(p.vertices) - 2 for c in top.children_recursive for o in c.objects for p in o.data.polygons)
print("OPENINGS", {e: len(v) for e, v in OPEN.items() if v})
print("DROPPED", DROPPED)
print(f"FACADES {sum(len(c.objects) for c in top.children_recursive)} objects, {tris} tris (incl. massing)")
bpy.ops.wm.save_mainfile()
