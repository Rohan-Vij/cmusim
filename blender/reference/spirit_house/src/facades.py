# Spirit House (CMU housing, 5170 Margaret Morrison St; OSM way/27591497) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/spirit_house.blend \
#       --python blender/reference/spirit_house/src/facades.py
# 1. re-execs massing.py (rebuilds SPIRIT_HOUSE_MASSING, incl. the open porch frame; no verify / save), 2. rebuilds
# every other child collection of SPIRIT_HOUSE, 3. box UVs (1 unit = 1 m), 4. lidar check, save.
# Every main wall gets a 0.12 m skin proud of its massing wall (buff brick up to the eave, grey shingle siding in the
# gables and dormer faces) with recessed openings (glass just in front of the massing face), so the massing stays the
# shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, Margaret Morrison St pano jPGSciI0afSEwZTorInTBQ (local 633.9, -278.2), heading 155: the
#     street front square-on. Grey siding gable with a centred triple attic window and dark rake boards, small eave
#     returns at both corners; the two-storey porch under a grey fascia: upper porch one wide opening between brick
#     corner piers with a black rail, two openings in the back wall and a ceiling light; loggia with two round brick
#     arches (header-course rings) on a wide centre pier, black rails in the arches, a door behind the E arch and a
#     window behind the W arch; brick plinth with a raised brick panel frame, the dark "Spirit House" plaque and a small
#     FDC sign; one window per floor in the E strip (both with A/C units); concrete steps + pipe rails up from the
#     sidewalk E of the porch to a landing at the porch's E side arch; a black fire stair behind on the E side.
#   Street View Nov 2024, pano NKwcz4cLRgW089cAO1-cTQ (643.2, -273.8), heading 205: the E elevation. Brick to a grey
#     eave frieze; three window bays (the front one large with A/C units, light stone sills and lintels), a glass-block
#     basement window; the fire-escape landing at the 2nd floor toward the rear with a door + window and a steep stair
#     down to the rear yard; the siding E dormer with a window each side of the brick chimney, which rises from the eave
#     up the dormer face to a light cap; the porch's E side has an arch below and a railed opening above.
#   Street View Nov 2024, pano Q42sH6S3jngFxR6rpJdlMg (618.5, -290.0), heading 120: the porch from the WNW: W side arch
#     with a rail, railed upper opening, a basement door with a small hood in the W side of the plinth; one window per
#     floor in the W strip (A/C below); the front half of the W wall blank (downspout, meter box); the rear is in trees.
#   Lidar (ref.json): fire-escape landing returns z 23.0-24.4 at u 415.8-416.3, v -581..-577; E entry landing z
#     18.6-19.3 at u 415.8-417.8, v -572..-567.
#   ASSUMED (not seen at eye level): W wall rear windows, the W dormer windows (mirror the E dormer), the rear (S) gable
#     (paired windows per Google 3D heading 315 in NOTES.md, exact positions assumed), interior porch levels +-0.3 m.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +29.5 deg; +u ENE, +v NNW (street).
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "spirit_house", "SPIRIT_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MAIN, ROOF, RIDGE_U, RIDGE_Z, Z_EAVE = MS["MAIN"], MS["ROOF"], MS["RIDGE_U"], MS["RIDGE_Z"], MS["Z_EAVE"]
DORM_E, DORM_W, DORM_E_Z, DORM_W_Z = MS["DORM_E"], MS["DORM_W"], MS["DORM_E_Z"], MS["DORM_W_Z"]
CHIM, PORCH, PORCH_ROOF, PORCH_Z = MS["CHIM"], MS["PORCH"], MS["PORCH_ROOF"], MS["PORCH_Z"]
LOGGIA_Z, DECK, PIER, PIER_C, PIL = MS["LOGGIA_Z"], MS["DECK"], MS["PIER"], MS["PIER_C"], MS["PIL"]
Z_BASE, Z_WALL = MS["z_base"], MS["z_wall"]

OFF, GW = 0.12, 0.015              # skin / glass plane (w outward of the massing wall)
U0, U1, V0, V1 = MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]

# ---- levels (NOTES.md + Street View scale; +-0.3 m): window rows (sill, head)
R1 = (20.05, 21.75)                # 1st floor (floor ~19.6)
R1S = (20.35, 21.70)               # 1st floor, small sash
R2 = (23.65, 25.30)                # 2nd floor (floor ~23.25)
R2S = (23.90, 25.25)
RB = (18.05, 18.50)                # basement (glass block, front half only)
RD = (27.30, 28.25)                # dormer windows
ARCH_SPRING = 21.50                # loggia arches: spring / crown 22.26 (semicircles over 1.52 m openings)
UPPER_TOP = 25.62                  # upper porch opening head (grey header under the porch roof)
LAND_E = 18.95                     # entry landing E of the porch (lidar 18.6-19.3)
FIRE_Z = 23.05                     # fire-escape landing (lidar 23.0-23.4)

BRICK, SIDING, SHINGLE, RED = "MAT_BrickBuff", "MAT_SidingGrey", "MAT_RoofShingle", "MAT_RoofMembraneRed"
GLASS, WHITE, CAST, CONC = "MAT_GlassDark", "MAT_WhiteMetal", "MAT_CastStone", "MAT_Concrete"
TRIMG, STEEL, DOOR, SIGNM = "MAT_MetalPanelDark", "MAT_RailSteel", "MAT_DarkBronze", "MAT_SignPanel"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    """bilinear DEM"""
    fx, fy = (x - _d["x0"]) / _d["cell"], (y - _d["y0"]) / _d["cell"]
    i, j = int(math.floor(fx)), int(math.floor(fy))
    i, j = min(max(i, 0), _d["nx"] - 2), min(max(j, 0), _d["ny"] - 2)
    tx, ty = min(max(fx - i, 0), 1), min(max(fy - j, 0), 1)
    z = lambda a, b: _d["z"][b * _d["nx"] + a]    # noqa: E731
    return (z(i, j) * (1 - tx) + z(i + 1, j) * tx) * (1 - ty) + (z(i, j + 1) * (1 - tx) + z(i + 1, j + 1) * tx) * ty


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


# ------------------------------------------------------------------ materials (shared names / colours)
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # shared: residential windows read dark (Street View)
mat(WHITE, (0.86, 0.86, 0.84), 0.4, 0.1)                  # shared: white sashes / frames, A/C units, porch light
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # shared: stone sills + lintels, chimney cap
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # shared: entry steps + landing, porch floors
mat(TRIMG, (0.30, 0.31, 0.32), 0.6, 0.2)                  # shared: grey rake boards, fascias, gutters, eave returns,
                                                          # porch fascia + ceiling, downspouts (Street View)
mat(STEEL, (0.16, 0.17, 0.18), 0.5, 0.6)                  # shared: black porch rails, pipe rails, fire stair
mat(DOOR, (0.12, 0.10, 0.08), 0.45, 0.6)                  # shared: dark doors
mat(SIGNM, (0.10, 0.10, 0.11), 0.4)                       # shared: dark plaque (sign node only)
assert all(n in bpy.data.materials for n in (BRICK, SIDING, SHINGLE, RED))   # from massing.py


# ------------------------------------------------------------------ world-space mesh builder
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        """P: world Vectors, N: outward world normal (the loop is flipped to match)"""
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def solid(s, A, B, m):
        """convex solid between two loops of world points A (bottom) and B (top), same order; outward by centroid"""
        cen = sum(A + B, Vector((0, 0, 0))) / (len(A) + len(B))
        n = len(A)
        for loop in (A, B) + tuple([A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]] for k in range(n)):
            fc = sum(loop, Vector((0, 0, 0))) / len(loop)
            nn = Vector((0, 0, 0))
            for i in range(1, len(loop) - 1):
                nn += (loop[i] - loop[0]).cross(loop[i + 1] - loop[0])
            if nn.length < 1e-10:
                continue
            s.face(list(loop), nn if nn.dot(fc - cen) > 0 else -nn, m)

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
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


def W3(u, v, z):
    return Vector((*G(u, v), z))


def gsolid(mb, bottom, top_, m):
    """convex solid from grid loops [(u, v, z)...]"""
    mb.solid([W3(*p) for p in bottom], [W3(*p) for p in top_], m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m):
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    q = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    gsolid(mb, [(u, v, z0) for u, v in q], [(u, v, z1) for u, v in q], m)


def goct(mb, uc, vc, r, z0, z1, m, n=8):
    q = [(uc + r * math.cos(2 * math.pi * (k + 0.5) / n), vc + r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    gsolid(mb, [(u, v, z0) for u, v in q], [(u, v, z1) for u, v in q], m)


def slab(mb, top4, t, m):
    """sloped slab: 4 grid points (u, v, z) of its (planar) top, thickness t straight down"""
    gsolid(mb, [(u, v, z - t) for u, v, z in top4], list(top4), m)


def bar(mb, p, q, r, m):
    """square bar of half-width r between grid points p=(u,v,z) and q (sloped rails, stringers, posts)"""
    a, b = W3(*p), W3(*q)
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-6:
        side = Vector((1, 0, 0))
    side.normalize()
    up = side.cross(d).normalized()
    ring = [side * r + up * r, -side * r + up * r, -side * r - up * r, side * r - up * r]
    mb.solid([a + o for o in ring], [b + o for o in ring], m)


COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


def emit(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


TRIM = MB()          # non-colliding detail: frames, sills, lintels, boards, gutters, downspouts, rails, A/C units
FIRE = MB()          # the steel fire stair (non-colliding)


# ------------------------------------------------------------------ walls in wall-local coordinates
class Wall:
    """A facade plane from grid point a=(u,v) to b=(u,v) on the massing face; outward = right of a->b from above."""

    def __init__(s, name, side, a, b):
        s.name, s.side, s.a, s.b = name, side, a, b
        s.p0, s.p1 = W3(*a, 0.0), W3(*b, 0.0)
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb = MB()
        s.holes = []

    def P(s, sv, w, z):
        return s.p0 + s.t * sv + s.n * w + Vector((0, 0, z))

    def s_of(s, u=None, v=None):
        (ua, va), (ub, vb) = s.a, s.b
        if u is not None:
            return (u - ua) / (ub - ua) * s.L
        return (v - va) / (vb - va) * s.L

    def uv_at(s, sv):
        (ua, va), (ub, vb) = s.a, s.b
        f = sv / s.L
        return ua + (ub - ua) * f, va + (vb - va) * f

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def face(s, mb, pts, nrm, m):
        mb.face([s.P(*p) for p in pts], s.N(*nrm), m)

    def rect_w(s, mb, a, b, z0, z1, w, m, sign=1):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.face(mb, [(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, sign, 0), m)

    def rect_s(s, mb, sv, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.face(mb, [(sv, w0, z0), (sv, w1, z0), (sv, w1, z1), (sv, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, mb, a, b, w0, w1, z, sign, m):
        if b - a > 1e-4 and w1 - w0 > 1e-4:
            s.face(mb, [(a, w0, z), (b, w0, z), (b, w1, z), (a, w1, z)], (0, 0, sign), m)

    def box(s, mb, a, b, w0, w1, z0, z1, m):
        if b - a < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        q = ((a, w0), (b, w0), (b, w1), (a, w1))
        mb.solid([s.P(x, w, z0) for x, w in q], [s.P(x, w, z1) for x, w in q], m)

    def quad_solid(s, mb, pts2, w0, w1, m):
        """prism of a convex (s, z) polygon between w0 and w1"""
        mb.solid([s.P(x, w0, z) for x, z in pts2], [s.P(x, w1, z) for x, z in pts2], m)


def skin(W, z0, top_, m, breaks=(), returns=()):
    """skin face at w = OFF from z0 up to top_ (a number or a piecewise-linear function of s with its vertices in
    `breaks`), material m, over s 0..L, with the W.holes that lie inside this band punched through (reveals back to
    w = 0). returns: (s, sign, z_from) where the skin's 0.12 m edge is exposed (side faces up to the profile)."""
    tf = top_ if callable(top_) else (lambda s_, _t=top_: _t)
    zmax = max(tf(x) for x in [0.0, W.L] + [b for b in breaks if 0 < b < W.L])
    H = [h for h in W.holes if h[0] >= -1e-6 and h[1] <= W.L + 1e-6 and h[2] >= z0 - 1e-6 and h[3] <= zmax + 1e-6]
    cuts = sorted({0.0, W.L} | {h[0] for h in H} | {h[1] for h in H} | {b for b in breaks if 0 < b < W.L})
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-5:
            continue
        mid = (a + b) / 2
        z = z0
        for h in sorted((h for h in H if h[0] <= mid <= h[1]), key=lambda h: h[2]):
            if h[2] - z > 1e-5:
                W.rect_w(W.mb, a, b, z, h[2], OFF, m)
            z = max(z, h[3])
        ta, tb = tf(a + 1e-7), tf(b - 1e-7)
        if ta - z > 1e-5 and tb - z > 1e-5:
            W.face(W.mb, [(a, OFF, z), (b, OFF, z), (b, OFF, tb), (a, OFF, ta)], (0, 1, 0), m)
    for (a, b, za, zb) in H:
        W.rect_s(W.mb, a, 0.0, OFF, za, zb, 1, m)
        W.rect_s(W.mb, b, 0.0, OFF, za, zb, -1, m)
        W.rect_z(W.mb, a, b, 0.0, OFF, za, 1, m)
        W.rect_z(W.mb, a, b, 0.0, OFF, zb, -1, m)
    for sv, sign, zr0 in returns:
        W.rect_s(W.mb, sv, 0.0, OFF, zr0, tf(sv - sign * 1e-6), sign, m)


def sash(W, sc, width, za, zh, ac=False, sill=True, lintel=True, lights=1):
    """punched double-hung window: hole, dark glass on the massing face, white frame + meeting rail (+ muntins for a
    multi-light group), stone sill and lintel, optional window A/C unit in the lower sash (Street View)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.rect_w(W.mb, a, b, za, zh, GW, GLASS)
    fw, d0, d1 = 0.06, GW, GW + 0.05
    W.box(TRIM, a, b, d0, d1, zh - fw, zh, WHITE)
    W.box(TRIM, a, b, d0, d1, za, za + fw, WHITE)
    W.box(TRIM, a, a + fw, d0, d1, za + fw, zh - fw, WHITE)
    W.box(TRIM, b - fw, b, d0, d1, za + fw, zh - fw, WHITE)
    lw = (b - a) / lights
    for k in range(1, lights):
        x = a + lw * k
        W.box(TRIM, x - 0.05, x + 0.05, d0, d1, za + fw, zh - fw, WHITE)              # mullions of a group
    zm = (za + zh) / 2
    for k in range(lights):
        W.box(TRIM, a + lw * k + 0.03, a + lw * (k + 1) - 0.03, d0, d1 - 0.01, zm - 0.03, zm + 0.03, WHITE)
    if sill:
        W.box(TRIM, a - 0.06, b + 0.06, 0.0, OFF + 0.05, za - 0.08, za + 0.005, CAST)
    if lintel:
        W.box(TRIM, a - 0.08, b + 0.08, OFF - 0.02, OFF + 0.015, zh, zh + 0.16, CAST)
    if ac:
        W.box(TRIM, sc - 0.31, sc + 0.31, GW - 0.12, OFF + 0.30, za + 0.02, za + 0.42, WHITE)


def door(W, sc, width, zs, height, frame=WHITE):
    """dark door, frame"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    W.rect_w(W.mb, a, b, zs, zt, GW, DOOR)
    W.box(TRIM, a, b, GW, GW + 0.05, zt - 0.07, zt, frame)
    W.box(TRIM, a, a + 0.07, GW, GW + 0.05, zs, zt - 0.07, frame)
    W.box(TRIM, b - 0.07, b, GW, GW + 0.05, zs, zt - 0.07, frame)
    W.box(TRIM, a + 0.15, b - 0.15, GW + 0.02, GW + 0.03, zt - 0.75, zt - 0.20, GLASS)  # upper light, 0.02 proud (review)


# ------------------------------------------------------------------ roof geometry (as built in massing.py)
KW = (RIDGE_Z - Z_EAVE) / (RIDGE_U - ROOF["u0"])
KE = (RIDGE_Z - Z_EAVE) / (ROOF["u1"] - RIDGE_U)


def roof_main(u):
    return min(Z_EAVE + (u - ROOF["u0"]) * KW, Z_EAVE + (ROOF["u1"] - u) * KE)


Z_SPLIT = Z_EAVE                   # brick below, siding above (gables)
walls = []

# --- N: street gable + the porch back walls. Brick to the eave line, siding gable with the triple attic window.
Wn = Wall("N", "N", (U1 + OFF, V1), (U0 - OFF, V1))
UE_STRIP, UW_STRIP = (PORCH["u1"] + U1) / 2 + 0.03, (U0 + PORCH["u0"]) / 2 - 0.03
sash(Wn, Wn.s_of(u=UE_STRIP), 0.80, *R1, ac=True)
sash(Wn, Wn.s_of(u=UE_STRIP), 0.80, *R2, ac=True)
sash(Wn, Wn.s_of(u=UW_STRIP), 0.80, *R1, ac=True)
sash(Wn, Wn.s_of(u=UW_STRIP), 0.80, *R2)
ARCH_E_C = PORCH["u1"] - PIER - 0.76                 # E front arch centre (412.85)
ARCH_W_C = PORCH["u0"] + PIER + 0.76                 # W front arch centre (410.65)
door(Wn, Wn.s_of(u=ARCH_E_C), 0.95, LOGGIA_Z + 0.02, 2.15)                      # loggia: door behind the E arch
sash(Wn, Wn.s_of(u=ARCH_W_C), 0.85, 20.15, 21.75, lintel=False)                 # loggia: window behind the W arch
door(Wn, Wn.s_of(u=412.95), 0.85, DECK[1] + 0.02, 2.10)                         # upper porch: door + window
sash(Wn, Wn.s_of(u=410.75), 0.85, R2[0], 25.35, lintel=False)
sash(Wn, Wn.s_of(u=RIDGE_U), 2.10, 27.05, 27.95, lintel=False, lights=3)        # triple attic window
DE_N = (DORM_E["u_in"], U1 + OFF)


def top_n(sv):
    u, _ = Wn.uv_at(sv)
    z = roof_main(u) - 0.06
    if DE_N[0] < u < DE_N[1]:                          # the E dormer's front cheek is flush with the gable (lidar)
        z = max(z, DORM_E_Z(u) - 0.12)
    return z


skin(Wn, Z_BASE, Z_SPLIT, BRICK)
skin(Wn, Z_SPLIT, top_n, SIDING, breaks=(Wn.s_of(u=RIDGE_U), Wn.s_of(u=DE_N[0])))
# gable vent under the apex
Wn.box(TRIM, Wn.s_of(u=RIDGE_U) - 0.25, Wn.s_of(u=RIDGE_U) + 0.25, OFF, OFF + 0.04, 28.80, 29.15, TRIMG)
walls.append(Wn)

# --- E: three window bays + the fire-escape door / window toward the rear (Street View 2024 heading 205)
We = Wall("E", "E", (U1, V0 - OFF), (U1, V1 + OFF))
for vc, (r1, r2, w, ac) in {-572.05: (R1, R2, 0.95, True), -574.30: (R1S, R2S, 0.75, False),
                             -576.45: (R1S, R2S, 0.75, False)}.items():
    sash(We, We.s_of(v=vc), w, *r1, ac=ac)
    sash(We, We.s_of(v=vc), w, *r2, ac=ac)
sash(We, We.s_of(v=-574.30), 0.75, *RB, lintel=False)                          # glass-block basement window
door(We, We.s_of(v=-578.35), 0.90, FIRE_Z + 0.05, 2.10)                          # fire-escape door, front end of landing
sash(We, We.s_of(v=-580.40), 1.10, FIRE_Z + 0.10, 25.25, sill=False, lights=2)   # rear end: glazed opening to the deck
sash(We, We.s_of(v=-580.40), 0.75, *R1S)                                         # under the landing
skin(We, Z_BASE, Z_EAVE, BRICK)
We.box(TRIM, 0.0, We.L, OFF, OFF + 0.025, Z_EAVE - 0.30, Z_EAVE, TRIMG)          # grey eave frieze
walls.append(We)

# --- W: front half blank (Street View 2024 heading 120); rear windows ASSUMED (under the canopy)
Ww = Wall("W", "W", (U0, V1 + OFF), (U0, V0 - OFF))
for vc in (-578.10, -581.30):
    sash(Ww, Ww.s_of(v=vc), 0.75, *R1S)
    sash(Ww, Ww.s_of(v=vc), 0.75, *R2S)
skin(Ww, Z_BASE, Z_EAVE, BRICK)
Ww.box(TRIM, 0.0, Ww.L, OFF, OFF + 0.025, Z_EAVE - 0.30, Z_EAVE, TRIMG)
walls.append(Ww)

# --- S: rear gable; paired windows per floor + an attic pair (Google 3D heading 315, positions ASSUMED)
Ws = Wall("S", "S", (U0 - OFF, V0), (U1 + OFF, V0))
for uc in (409.75, 413.45):
    sash(Ws, Ws.s_of(u=uc), 1.60, 20.95, 22.05, lights=2)
    sash(Ws, Ws.s_of(u=uc), 1.60, *R2, lights=2)
sash(Ws, Ws.s_of(u=RIDGE_U), 1.50, 26.95, 27.95, lights=2, lintel=False)


def top_s(sv):
    u, _ = Ws.uv_at(sv)
    return roof_main(u) - 0.06


skin(Ws, Z_BASE, Z_SPLIT, BRICK)
skin(Ws, Z_SPLIT, top_s, SIDING, breaks=(Ws.s_of(u=RIDGE_U),))
Ws.box(TRIM, Ws.s_of(u=RIDGE_U) - 0.25, Ws.s_of(u=RIDGE_U) + 0.25, OFF, OFF + 0.04, 28.80, 29.15, TRIMG)
walls.append(Ws)

# --- E dormer face (siding, in the E wall plane): a window each side of the chimney (Street View heading 205)
D = DORM_E
Wde = Wall("DormerE", "E", (U1, D["v0"]), (U1, D["v1"] + OFF))
for vc in (-574.45, -571.30):
    sash(Wde, Wde.s_of(v=vc), 0.72, *RD, lintel=False, sill=False)
zde0 = roof_main(U1 + OFF) - 0.06
skin(Wde, zde0, DORM_E_Z(U1 + OFF) - 0.12, SIDING, returns=((0.0, -1, zde0),))
walls.append(Wde)

# --- W dormer face (siding): ASSUMED to mirror the E dormer (two windows)
D = DORM_W
Wdw = Wall("DormerW", "W", (U0, D["v1"]), (U0, D["v0"]))
for vc in (-576.65, -579.55):
    sash(Wdw, Wdw.s_of(v=vc), 0.72, *RD, lintel=False, sill=False)
zdw0 = roof_main(U0 - OFF) - 0.06
skin(Wdw, zdw0, DORM_W_Z(U0 - OFF) - 0.12, SIDING, returns=((0.0, -1, zdw0), (Wdw.L, 1, zdw0)))
walls.append(Wdw)

for W in walls:
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")

# ------------------------------------------------------------------ porch (two storeys, Street View 2024)
PO = MB()                                              # colliding: arch spandrels, header beams, floors, steps, landing
P = PORCH
Wpn = Wall("PorchN", "N", (P["u1"], P["v1"]), (P["u0"], P["v1"]))       # porch front, s 0 at the E corner
Wpe = Wall("PorchE", "E", (P["u1"], P["v0"]), (P["u1"], P["v1"]))       # E side, s 0 at the gable wall
Wpw = Wall("PorchW", "W", (P["u0"], P["v1"]), (P["u0"], P["v0"]))       # W side, s 0 at the front
ARCHES = [  # (wall, s0, s1, rail): loggia arch openings between the piers / pilasters
    (Wpn, PIER, PIER + 1.52, True), (Wpn, P["u1"] - P["u0"] - PIER - 1.52, P["u1"] - P["u0"] - PIER, True),
    (Wpe, PIL, (P["v1"] - P["v0"]) - PIER, False),       # E side arch = the entrance from the landing
    (Wpw, PIER, (P["v1"] - P["v0"]) - PIL, True),
]
NSEG = 10
for W, s0, s1, rail in ARCHES:
    r = (s1 - s0) / 2
    c = s0 + r
    pts = [(c - r * math.cos(math.pi * k / NSEG), ARCH_SPRING + r * math.sin(math.pi * k / NSEG)) for k in range(NSEG + 1)]
    for (sa, za), (sb, zb) in zip(pts, pts[1:]):
        W.quad_solid(PO, [(sa, za), (sb, zb), (sb, DECK[0] + 0.01), (sa, DECK[0] + 0.01)], -PIER, 0.0, BRICK)
    # header-course arch ring, slightly proud
    for (sa, za), (sb, zb) in zip(pts, pts[1:]):
        ka = (sa - c) / r, (za - ARCH_SPRING) / r
        kb = (sb - c) / r, (zb - ARCH_SPRING) / r
        ro = r + 0.11
        W.quad_solid(TRIM, [(sa, za), (sb, zb), (c + kb[0] * ro, ARCH_SPRING + kb[1] * ro),
                            (c + ka[0] * ro, ARCH_SPRING + ka[1] * ro)], 0.0, 0.015, BRICK)
    if rail:                                           # black loggia rail in the arch (Street View)
        wr = -PIER / 2
        W.box(TRIM, s0, s1, wr - 0.025, wr + 0.025, LOGGIA_Z + 0.90, LOGGIA_Z + 0.95, STEEL)
        W.box(TRIM, s0, s1, wr - 0.02, wr + 0.02, LOGGIA_Z + 0.08, LOGGIA_Z + 0.12, STEEL)
        n = int((s1 - s0) / 0.12)
        for k in range(1, n):
            x = s0 + (s1 - s0) * k / n
            W.box(TRIM, x - 0.009, x + 0.009, wr - 0.009, wr + 0.009, LOGGIA_Z + 0.12, LOGGIA_Z + 0.90, STEEL)

# upper porch: grey header beams over the openings, black rails (front + both sides)
UPPER = [(Wpn, PIER, P["u1"] - P["u0"] - PIER), (Wpe, PIL, (P["v1"] - P["v0"]) - PIER),
         (Wpw, PIER, (P["v1"] - P["v0"]) - PIL)]
for W, s0, s1 in UPPER:
    def zslab(sv, _W=W):
        u, v = _W.uv_at(sv)
        return PORCH_Z(u, v) - PORCH_ROOF["t"] + 0.01
    W.quad_solid(PO, [(s0, UPPER_TOP), (s1, UPPER_TOP), (s1, zslab(s1)), (s0, zslab(s0))], -0.30, 0.0, TRIMG)
    wr = -0.10
    W.box(TRIM, s0, s1, wr - 0.03, wr + 0.03, DECK[1] + 0.92, DECK[1] + 0.98, STEEL)
    W.box(TRIM, s0, s1, wr - 0.02, wr + 0.02, DECK[1] + 0.08, DECK[1] + 0.12, STEEL)
    n = int((s1 - s0) / 0.12)
    for k in range(1, n):
        x = s0 + (s1 - s0) * k / n
        W.box(TRIM, x - 0.009, x + 0.009, wr - 0.009, wr + 0.009, DECK[1] + 0.12, DECK[1] + 0.92, STEEL)

# floors (concrete over the brick deck / plinth), porch ceiling + lights
FL_V0 = V1 + OFF + 0.01                            # in front of the N skin face (review: threshold z-fight)
gbox(PO, P["u0"] + 0.04, P["u1"] - 0.04, FL_V0, P["v1"] - 0.04, LOGGIA_Z, LOGGIA_Z + 0.02, CONC)
gbox(PO, P["u0"] + 0.04, P["u1"] - 0.04, FL_V0, P["v1"] - 0.04, DECK[1], DECK[1] + 0.02, CONC)
R_ = PORCH_ROOF
cz = lambda u, v: PORCH_Z(u, v) - R_["t"] - 0.015    # noqa: E731
slab(TRIM, [(R_["u0"] + 0.04, R_["v0"], cz(R_["u0"], R_["v0"])), (R_["u1"] - 0.04, R_["v0"], cz(R_["u1"], R_["v0"])),
            (R_["u1"] - 0.04, R_["v1"] - 0.04, cz(R_["u1"], R_["v1"])),
            (R_["u0"] + 0.04, R_["v1"] - 0.04, cz(R_["u0"], R_["v1"]))], 0.02, TRIMG)       # ceiling / soffit
for z_c in (DECK[0] - 0.01, None):
    uc, vc = (P["u0"] + P["u1"]) / 2, (P["v0"] + P["v1"]) / 2
    zt = z_c if z_c is not None else cz(uc, vc) - 0.02
    goct(TRIM, uc, vc, 0.14, zt - 0.10, zt, WHITE)                                   # ceiling lights

# porch roof: grey fascia on the three free edges (Street View), drip edge over the red membrane
for (ua, va), (ub, vb), (du, dv) in ((((R_["u0"], R_["v1"]), (R_["u1"], R_["v1"]), (0, 1))),
                                     (((R_["u1"], R_["v0"]), (R_["u1"], R_["v1"]), (1, 0))),
                                     (((R_["u0"], R_["v0"]), (R_["u0"], R_["v1"]), (-1, 0)))):
    ext = 0.04
    va2, vb2 = (va, vb + ext) if du else (va, vb)
    ua2, ub2 = (ua - ext, ub + ext) if dv else (ua, ub)
    za, zb = PORCH_Z(ua2, va2), PORCH_Z(ub2, vb2)
    o = 0.04
    pa0, pb0 = (ua2, va2), (ub2, vb2)
    pa1, pb1 = (ua2 + du * o, va2 + dv * o), (ub2 + du * o, vb2 + dv * o)
    TRIM.solid([W3(*pa0, za - 0.42), W3(*pb0, zb - 0.42), W3(*pb1, zb - 0.42), W3(*pa1, za - 0.42)],
               [W3(*pa0, za + 0.02), W3(*pb0, zb + 0.02), W3(*pb1, zb + 0.02), W3(*pa1, za + 0.02)], TRIMG)

# plinth front: raised brick panel frame, the plaque (SIGN_1) and the basement door in the W side (Street View)
PF = (409.85, 413.35, 18.10, 18.72)
fv0, fv1 = P["v1"] - 0.01, P["v1"] + 0.025
for a0, a1, b0, b1 in ((PF[0], PF[1], PF[2], PF[2] + 0.09), (PF[0], PF[1], PF[3] - 0.09, PF[3]),
                       (PF[0], PF[0] + 0.09, PF[2], PF[3]), (PF[1] - 0.09, PF[1], PF[2], PF[3])):
    gbox(TRIM, a0, a1, fv0, fv1, b0, b1, BRICK)
sg = MB()
gbox(sg, 410.85, 411.75, P["v1"] - 0.005, P["v1"] + 0.03, 18.22, 18.60, SIGNM)
ob = emit(sg, "SIGN_1", "FACADE_N")
ob["text"] = "Spirit House"
ob["cm_collide"] = 0
sg2 = MB()
gbox(sg2, 413.55, 413.85, fv0, P["v1"] + 0.015, 18.20, 18.62, WHITE)          # FDC plate: red "FDC" on white (review)
ob2 = emit(sg2, "SIGN_2", "FACADE_N")
ob2["text"] = "FDC"
ob2["cm_collide"] = 0
# basement door in the porch W side, small hood (Street View heading 120)
zg_w = gzu(P["u0"] - 0.3, -569.2)
Wpw_sc = Wpw.s_of(v=-569.20)
Wpw.box(PO, Wpw_sc - 0.45, Wpw_sc + 0.45, -0.02, 0.012, zg_w + 0.05, zg_w + 2.05, DOOR)
Wpw.box(TRIM, Wpw_sc - 0.55, Wpw_sc + 0.55, 0.0, 0.35, zg_w + 2.15, zg_w + 2.25, TRIMG)
Wpw.box(PO, Wpw_sc - 0.6, Wpw_sc + 0.6, 0.0, 0.9, zg_w - 0.3, zg_w + 0.05, CONC)     # step / pad
emit(PO, "F_Porch", "FACADE_N")

# ------------------------------------------------------------------ entry: steps from the sidewalk + landing E of the porch
EN = MB()
SU0, SU1 = 414.40, 415.70                          # stair between its pipe rails
V_SW, V_LAND = -564.30, -567.60                    # stair foot (sidewalk bank 16.55) / landing edge
z_foot = gzu((SU0 + SU1) / 2, V_SW)
nst = max(int(round((LAND_E - z_foot) / 0.19)), 2)
rise, run = (LAND_E - z_foot) / nst, (V_SW - V_LAND) / (nst - 1)
for k in range(1, nst):
    va, vb = V_SW - run * (k - 1), V_SW - run * k
    zb_ = min(gzu(SU0, va), gzu(SU1, vb)) - 0.30
    gbox(EN, SU0, SU1, vb, va, zb_, z_foot + rise * k, CONC)
zl = min(gzu(u, v) for u in (P["u1"], 416.55) for v in (-572.40, V_LAND)) - 0.30
gbox(EN, P["u1"], 416.55, P["v0"], V_LAND, zl, LAND_E, CONC)                     # landing beside the porch
gbox(EN, U1 + OFF, 416.55, -572.40, P["v0"] + 0.01, zl, LAND_E, CONC)            # ... and along the E wall (lidar)
for k, z_ in enumerate((LAND_E + 0.20, LAND_E + 0.40)):                          # two steps up into the E arch
    a = P["u1"] + 0.30 * (1 - k)
    gbox(EN, P["u1"] - 0.01, a + 0.30, P["v0"] + PIL, P["v1"] - PIER, LAND_E - 0.05, z_, CONC)
emit(EN, "F_Entry", "FACADE_N")
# pipe rails (black): both sides of the stair, landing E + front edges
for uu in (SU0 + 0.03, SU1 - 0.03):
    bar(TRIM, (uu, V_SW, z_foot + 0.90), (uu, V_LAND, LAND_E + 0.90), 0.022, STEEL)
    for vv in (V_SW, (V_SW + V_LAND) / 2, V_LAND):
        zz = z_foot + (LAND_E - z_foot) * (V_SW - vv) / (V_SW - V_LAND)
        bar(TRIM, (uu, vv, zz - 0.05), (uu, vv, zz + 0.90), 0.02, STEEL)
bar(TRIM, (416.52, V_LAND, LAND_E + 0.95), (416.52, -572.37, LAND_E + 0.95), 0.022, STEEL)
bar(TRIM, (SU1, V_LAND + 0.03, LAND_E + 0.95), (416.52, V_LAND + 0.03, LAND_E + 0.95), 0.022, STEEL)
for vv in (V_LAND, -570.0, -572.37):
    bar(TRIM, (416.52, vv, LAND_E), (416.52, vv, LAND_E + 0.95), 0.02, STEEL)

# ------------------------------------------------------------------ fire escape (black steel, E wall toward the rear; lidar)
FU0, FU1 = U1 + OFF, 416.82
FV0, FV1 = -581.40, -577.60
gbox(FIRE, FU0, FU1, FV0, FV1, FIRE_Z - 0.06, FIRE_Z, STEEL)                    # landing grating
for vv in (FV0 + 0.03, FV1 - 0.03):
    bar(FIRE, (FU1 - 0.03, vv, gzu(FU1, vv) - 0.1), (FU1 - 0.03, vv, FIRE_Z + 1.0), 0.03, STEEL)   # posts
for zz in (FIRE_Z + 0.5, FIRE_Z + 1.0):
    bar(FIRE, (FU1 - 0.03, FV0, zz), (FU1 - 0.03, FV1, zz), 0.02, STEEL)
    bar(FIRE, (FU0, FV1 - 0.03, zz), (FU1, FV1 - 0.03, zz), 0.02, STEEL)
SV_BOT = -584.70
z_bot = gzu((FU0 + FU1) / 2, SV_BOT)
nfs = max(int(round((FIRE_Z - z_bot) / 0.20)), 2)
for uu in (FU0 + 0.06, FU1 - 0.06):                                               # stringers + handrails
    bar(FIRE, (uu, FV0, FIRE_Z - 0.10), (uu, SV_BOT, z_bot - 0.05), 0.04, STEEL)
    bar(FIRE, (uu, FV0, FIRE_Z + 0.90), (uu, SV_BOT, z_bot + 0.90), 0.02, STEEL)
    bar(FIRE, (uu, SV_BOT, z_bot - 0.05), (uu, SV_BOT, z_bot + 0.90), 0.02, STEEL)
for k in range(1, nfs):
    f = k / nfs
    vv = FV0 + (SV_BOT - FV0) * f
    zz = FIRE_Z + (z_bot - FIRE_Z) * f
    gbox(FIRE, FU0 + 0.08, FU1 - 0.08, vv - 0.12, vv + 0.12, zz - 0.03, zz, STEEL)   # treads
emit(FIRE, "F_FireStair_detail", "FIRESTAIR_DETAIL", collide=False)

# ------------------------------------------------------------------ roofs: verges, dormer edges, chimney
RF = MB()
VT, BB, BT = 0.12, 0.25, 0.04            # verge slab thickness, rake board depth below the roof surface + thickness
for v_wall, v_out in ((V0, ROOF["v0"]), (V1, ROOF["v1"])):
    sgn = 1 if v_out > v_wall else -1
    for ua, ub in ((ROOF["u0"], RIDGE_U), (RIDGE_U, ROOF["u1"])):
        za, zb = roof_main(ua), roof_main(ub)
        va, vb = sorted((v_wall, v_out))
        slab(RF, [(ua, va, za), (ub, va, zb), (ub, vb, zb), (ua, vb, za)], VT, SHINGLE)
        vo0, vo1 = sorted((v_out, v_out + sgn * BT))
        slab(TRIM, [(ua, vo0, za + 0.01), (ub, vo0, zb + 0.01), (ub, vo1, zb + 0.01), (ua, vo1, za + 0.01)], BB, TRIMG)

# E dormer: front verge out over the gable skin + rake board; eave fascia + gutter on its outer edge
D = DORM_E
dv_out = V1 + OFF + 0.06
u_a, u_b = D["u_in"] + 0.05, D["u_edge"]
slab(RF, [(u_a, V1, DORM_E_Z(u_a)), (u_b, V1, DORM_E_Z(u_b)), (u_b, dv_out, DORM_E_Z(u_b)), (u_a, dv_out, DORM_E_Z(u_a))],
     0.15, SHINGLE)
slab(TRIM, [(u_a, dv_out, DORM_E_Z(u_a) + 0.01), (u_b, dv_out, DORM_E_Z(u_b) + 0.01),
            (u_b, dv_out + BT, DORM_E_Z(u_b) + 0.01), (u_a, dv_out + BT, DORM_E_Z(u_a) + 0.01)], 0.22, TRIMG)
ze = DORM_E_Z(u_b)
gbox(TRIM, u_b, u_b + 0.04, D["v0"] - 0.10, dv_out + BT, ze - 0.20, ze + 0.01, TRIMG)
D = DORM_W
ze = DORM_W_Z(D["u_edge"])
gbox(TRIM, D["u_edge"] - 0.04, D["u_edge"], D["v0"] - 0.10, D["v1"] + 0.10, ze - 0.20, ze + 0.01, TRIMG)

# chimney: brick stack from the eave up the E dormer face (Street View), light cap (Google 3D)
C = CHIM
cu0, cu1, cv0, cv1 = C["u0"] - 0.02, C["u1"] + 0.04, C["v0"] - 0.04, C["v1"] + 0.04
gbox(RF, cu0, cu1, cv0, cv1, roof_main(cu1) + 0.02, C["z1"] - 0.14, BRICK)
gbox(TRIM, cu0 - 0.04, cu1 + 0.04, cv0 - 0.04, cv1 + 0.04, C["z1"] - 0.14, C["z1"] + 0.01, CAST)
emit(RF, "F_Roofs", "ROOFS")

# ------------------------------------------------------------------ eaves: fascias, gutters, eave returns, downspouts
for ue, sg_ in ((ROOF["u0"], -1), (ROOF["u1"], 1)):
    a0, a1 = sorted((ue, ue + sg_ * 0.04))
    gbox(TRIM, a0, a1, ROOF["v0"] - BT, ROOF["v1"] + BT, Z_EAVE - 0.20, Z_EAVE + 0.02, TRIMG)       # fascia
    a0, a1 = sorted((ue + sg_ * 0.04, ue + sg_ * 0.16))
    gbox(TRIM, a0, a1, ROOF["v0"] - BT, ROOF["v1"] + BT, Z_EAVE - 0.17, Z_EAVE - 0.05, TRIMG)       # gutter
# eave returns at the four gable corners (Street View: the street gable; the rear ASSUMED to match)
for v_wall, v_out in ((V1, V1 + OFF + 0.22), (V0, V0 - OFF - 0.22)):
    b0, b1 = sorted((v_wall, v_out))
    for ua, ub in ((ROOF["u0"], ROOF["u0"] + 0.75), (ROOF["u1"] - 0.75, ROOF["u1"])):
        gbox(TRIM, ua, ub, b0, b1, Z_EAVE - 0.24, Z_EAVE + 0.12, TRIMG)


def downspout(u, v, z_top, du=0.0, dv=0.0):
    """0.08 m downspout at (u, v) from grade to z_top, with a short leader back to the gutter (du, dv)"""
    zg = gzu(u, v) - 0.10
    gbox(TRIM, u - 0.04, u + 0.04, v - 0.04, v + 0.04, zg, z_top, TRIMG)
    if du or dv:
        gbox(TRIM, min(u, u + du) - 0.04, max(u, u + du) + 0.04, min(v, v + dv) - 0.04, max(v, v + dv) + 0.04,
             z_top - 0.08, z_top, TRIMG)


downspout(U0 - OFF - 0.05, V1 - 0.45, Z_EAVE - 0.10, du=-0.15)       # W, front (Street View heading 120)
downspout(U1 + OFF + 0.05, V1 - 0.45, Z_EAVE - 0.10, du=0.15)        # E, front (ASSUMED)
downspout(U0 - OFF - 0.05, V0 + 0.35, Z_EAVE - 0.10, du=-0.15)       # rear corners (ASSUMED)
downspout(U1 + OFF + 0.05, V0 + 0.35, Z_EAVE - 0.10, du=0.15)
emit(TRIM, "F_Trim_detail", "TRIM_DETAIL", collide=False)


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
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
