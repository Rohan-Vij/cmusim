# Bramer House (CMU, 1045 Morewood Ave; OSM way/27643509) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bramer_house.blend \
#       --python blender/reference/bramer_house/src/facades.py
# 1. re-execs massing.py (rebuilds BRAMER_HOUSE_MASSING; no verify / save), 2. rebuilds every other child collection
# of BRAMER_HOUSE, 3. box UVs (1 unit = 1 m), 4. lidar check, save.
# Every wall is a 0.12 m rubble-stone skin proud of its massing wall with recessed openings (glass just in front of the
# massing face), so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Morewood Pl, pano at local (344.4, 103.7), Nov 2017 (leaves thinning) and Nov 2020, headings 60-85:
#     - the SSW gable: dark brown / grey squared rubble with light mortar, rising to a stone chimney stack on the apex
#       (a slight corbel at the top, one small clay pot); no window in the visible (E) half of the gable;
#     - wide dark green bargeboards on the rakes, a plain slate verge, grey slate on the W slope with a hooded vent pipe;
#     - the sunroom: low roof with a clear overhang, green fascia and a metal gutter, a downspout at the SW corner; stone
#       walls with a light (pale blue-grey) framed multi-light window on the W side;
#     - W wall: ground-floor windows with the same pale frames glimpsed between shrubs; no openings readable above.
#   Street View 1065 Morewood Pl (Nov 2020) and the court: only conifers / no coverage; Google top-down 3D: slate roof,
#   two chimneys, the flat sunroom roof, the paved court E of the house.
#   Everything on the E, N and wing elevations is ASSUMED (never seen at eye level): window rhythm, the entrance in the
#   main E wall facing the court (v 248.95, between dormer A and the cross wing), window in each dormer face.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -23.0 deg; u ESE, v NNE.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "bramer_house", "BRAMER_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MAIN, MAIN_ROOF, RIDGE_U, RIDGE_Z = MS["MAIN"], MS["MAIN_ROOF"], MS["RIDGE_U"], MS["RIDGE_Z"]
WING, WING_ROOF, DORM_A, DORM_B = MS["WING"], MS["WING_ROOF"], MS["DORM_A"], MS["DORM_B"]
SUN_ROOF, SUN_WALL, SUN_W, SUN_E, SUN_T = MS["SUN_ROOF"], MS["SUN_WALL"], MS["SUN_W"], MS["SUN_E"], MS["SUN_T"]
CHIM_S, CHIM_E, Z_BASE = MS["CHIM_S"], MS["CHIM_E"], MS["z_base"]

# ---- levels (NOTES.md: ground floor ~24.9 at court grade 24.7-25.0, W grade 24.5-24.75; upper floor ~28.0 in the roof)
Z_FLOOR = 24.95
ROW_G = (25.75, 27.05)             # ground-floor casements
ROW_SUN = (25.55, 26.75)           # sunroom casements (slab underside 27.0-27.9)
OFF, GW = 0.12, 0.015              # stone skin / glass plane (w outward of the massing wall)

STONE, SLATE, MEMB = "MAT_FieldstoneBrown", "MAT_Slate", "MAT_RoofMembraneDark"
GLASS, GREEN, FRAME, CAST, POT = "MAT_GlassDark", "MAT_CorniceGreen", "MAT_WindowFramePaleBlue", "MAT_CastStone", \
    "MAT_TerraCotta"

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
mat(GREEN, (0.20, 0.34, 0.28), 0.55, 0.2)                 # shared: green bargeboards, fascias, gutters, door (Street View)
mat(FRAME, (0.72, 0.79, 0.82), 0.5)                       # pale blue-grey casement frames (Street View, W + sunroom)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # shared: stone sills, chimney caps, door step
mat(POT, (0.62, 0.36, 0.25), 0.8)                         # shared name: clay chimney pot (S chimney, Street View)
assert all(n in bpy.data.materials for n in (STONE, SLATE, MEMB))   # from massing.py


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


def emit(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


TRIM = MB()          # all non-colliding detail (frames, sills, bargeboards, gutters, downspouts, caps, pot, vent)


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


def skin(W, z0, top_, breaks=(), returns=()):
    """stone skin face at w = OFF from z0 up to top_ (a number or a piecewise-linear function of s with its vertices in
    `breaks`) over s 0..L with W.holes (a, b, za, zb) punched through; each hole gets reveals back to w = 0.
    returns: s positions where the skin's 0.12 m edge is exposed (side faces up to the profile)."""
    tf = top_ if callable(top_) else (lambda s_, _t=top_: _t)
    H = [h for h in W.holes if h[0] >= -1e-6 and h[1] <= W.L + 1e-6]
    cuts = sorted({0.0, W.L} | {h[0] for h in H} | {h[1] for h in H} | {b for b in breaks if 0 < b < W.L})
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-5:
            continue
        mid = (a + b) / 2
        z = z0
        for h in sorted((h for h in H if h[0] <= mid <= h[1]), key=lambda h: h[2]):
            if h[2] - z > 1e-5:
                W.rect_w(W.mb, a, b, z, h[2], OFF, STONE)
            z = max(z, h[3])
        ta, tb = tf(a + 1e-7), tf(b - 1e-7)
        if ta - z > 1e-5 and tb - z > 1e-5:
            W.face(W.mb, [(a, OFF, z), (b, OFF, z), (b, OFF, tb), (a, OFF, ta)], (0, 1, 0), STONE)
    for (a, b, za, zb) in H:
        W.rect_s(W.mb, a, 0.0, OFF, za, zb, 1, STONE)
        W.rect_s(W.mb, b, 0.0, OFF, za, zb, -1, STONE)
        W.rect_z(W.mb, a, b, 0.0, OFF, za, 1, STONE)
        W.rect_z(W.mb, a, b, 0.0, OFF, zb, -1, STONE)
    for sv, sign, zr0 in returns:
        W.rect_s(W.mb, sv, 0.0, OFF, zr0, tf(sv - sign * 1e-6), sign, STONE)


def casement(W, sc, width, za, zh, leaves=2, sill=True):
    """punched window: hole, dark glass on the massing face, pale casement frame + leaf mullions + a transom with
    divided upper lights (Street View: multi-light upper sections), stone sill"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.rect_w(W.mb, a, b, za, zh, GW, GLASS)
    fw, d0, d1 = 0.06, GW, GW + 0.05
    W.box(TRIM, a, b, d0, d1, zh - fw, zh, FRAME)
    W.box(TRIM, a, b, d0, d1, za, za + fw, FRAME)
    W.box(TRIM, a, a + fw, d0, d1, za + fw, zh - fw, FRAME)
    W.box(TRIM, b - fw, b, d0, d1, za + fw, zh - fw, FRAME)
    zt = za + (zh - za) * 0.70
    W.box(TRIM, a + fw, b - fw, d0, d1 - 0.01, zt - 0.025, zt + 0.025, FRAME)          # transom
    lw = (b - a) / leaves
    for k in range(1, leaves):
        x = a + lw * k
        W.box(TRIM, x - 0.03, x + 0.03, d0, d1 - 0.01, za + fw, zh - fw, FRAME)          # leaf mullions
    for k in range(leaves):                                                             # upper-light muntins
        x = a + lw * (k + 0.5)
        W.box(TRIM, x - 0.012, x + 0.012, d0, d0 + 0.025, zt + 0.025, zh - fw, FRAME)
    if sill:
        W.box(TRIM, a - 0.06, b + 0.06, 0.0, OFF + 0.05, za - 0.09, za + 0.005, CAST)


def door(W, sc, width, zs, height):
    """ledged entrance door (green, small upper lights), pale frame, stone step to grade"""
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    W.holes.append((a, b, zs, zt))
    W.rect_w(W.mb, a, b, zs, zt, GW, GREEN)
    W.box(TRIM, a, b, GW, GW + 0.05, zt - 0.07, zt, FRAME)
    W.box(TRIM, a, a + 0.07, GW, GW + 0.05, zs, zt - 0.07, FRAME)
    W.box(TRIM, b - 0.07, b, GW, GW + 0.05, zs, zt - 0.07, FRAME)
    for k in range(3):                                                                 # three small lights
        x0 = a + 0.16 + k * (width - 0.32) / 3
        W.box(TRIM, x0 + 0.03, x0 + (width - 0.32) / 3 - 0.03, GW, GW + 0.008, zt - 0.55, zt - 0.30, GLASS)
    W.box(TRIM, a + 0.12, a + 0.20, GW, GW + 0.04, zs + 0.95, zs + 1.05, FRAME)         # latch plate
    u_, v_ = W.uv_at(sc)
    zg = gzu(u_, v_)
    W.box(TRIM, a - 0.25, b + 0.25, OFF, OFF + 0.45, min(zg, zs) - 0.15, zs, CAST)     # stone step from the skin face


# ------------------------------------------------------------------ roof geometry (as built in massing.py)
KW = (RIDGE_Z - MAIN_ROOF["z_eave"]) / (RIDGE_U - MAIN_ROOF["u0"])
KE = (RIDGE_Z - MAIN_ROOF["z_eave"]) / (MAIN_ROOF["u1"] - RIDGE_U)


def roof_main(u):
    return min(MAIN_ROOF["z_eave"] + (u - MAIN_ROOF["u0"]) * KW, MAIN_ROOF["z_eave"] + (MAIN_ROOF["u1"] - u) * KE)


WR = WING_ROOF
KS = (WR["z_ridge"] - WR["z_eave"]) / (WR["v_ridge"] - WR["v0"])
WING_V1 = MS["WING_V1"]                               # wing N eave as built (256.40, behind the N gable skin)
KN = (WR["z_ridge"] - WR["z_eave"]) / (WING_V1 - WR["v_ridge"])


def roof_wing(v):
    return min(WR["z_eave"] + (v - WR["v0"]) * KS, WR["z_eave"] + (WING_V1 - v) * KN)


A = DORM_A
KA = (A["z_ridge"] - A["z_eave"]) / (A["v_ridge"] - A["v0"])


def roof_dormA(v):
    return A["z_eave"] + KA * min(v - A["v0"], A["v1"] - v)


def sun_roof(u, v):
    return SUN_W(u, v) if u <= SUN_ROOF["uc"] else SUN_E(u, v)


U0, U1, V0, V1 = MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]
Z_SOFFIT = MAIN_ROOF["z_eave"]                        # flat eave soffit (roof prism underside), 29.25
CHS = (CHIM_S["u0"] - 0.04, CHIM_S["u1"] + 0.04)      # S chimney stack skin (u)
Z_CH_S0 = 31.40                                       # gable skin / stack skin split on the S chimney

# ------------------------------------------------------------------ elevations
walls = []

# --- W (Morewood Pl side): 4 ground-floor casements (pale frames glimpsed between shrubs; positions assumed)
Ww = Wall("W", "W", (U0, V1 + OFF), (U0, V0 - OFF))
for vc, wd in ((244.40, 1.00), (247.90, 1.70), (251.60, 1.70), (254.90, 1.00)):
    casement(Ww, Ww.s_of(v=vc), wd, *ROW_G)
skin(Ww, Z_BASE, Z_SOFFIT + 0.05)
walls.append(Ww)

# --- SSW gable over the sunroom: plain stone (Street View, E half seen; W half behind a tree), stone to the verge, the
# chimney stack flush with the gable face from Z_CH_S0 up (the stack skin is in ROOFS)
Ws = Wall("S_gable", "S", (U0 - OFF, V0), (U1 + OFF, V0))


def top_s(sv):
    u, _ = Ws.uv_at(sv)
    if CHS[0] < u < CHS[1]:                         # strict: skin() samples segment ends 1e-7 inside (review fix)
        return Z_CH_S0
    return roof_main(u) - 0.06


skin(Ws, 27.95, top_s, breaks=(Ws.s_of(u=CHS[0]), Ws.s_of(u=CHS[1]), Ws.s_of(u=RIDGE_U)))
walls.append(Ws)

# --- E main wall (court side): two casements, the wall dormer A face (stone gable to its ridge, one casement), the
# entrance between dormer A and the cross wing (ASSUMED position: the court is the only level approach)
We = Wall("E", "E", (U1, V0 - OFF), (U1, WING["v0"] - OFF))
DA0, DA1 = A["v0"] + 0.15 - OFF, A["v1"] - 0.15 + OFF      # dormer A face (its walls +- the skin)


def top_e(sv):
    _, v = We.uv_at(sv)
    if DA0 < v < DA1:                               # strict (review fix: no stone wedges beside dormer A)
        return max(Z_SOFFIT + 0.05, roof_dormA(v) - 0.06)
    return Z_SOFFIT + 0.05


casement(We, We.s_of(v=243.30), 0.90, *ROW_G)
casement(We, We.s_of(v=A["v_ridge"]), 1.20, *ROW_G)
casement(We, We.s_of(v=A["v_ridge"]), 0.90, 29.75, 30.85)               # dormer A (upper floor)
door(We, We.s_of(v=248.95), 1.00, Z_FLOOR, 2.10)
skin(We, Z_BASE, top_e, breaks=(We.s_of(v=DA0), We.s_of(v=A["v_ridge"]), We.s_of(v=DA1)),
     returns=((We.s_of(v=DA0), -1, Z_SOFFIT + 0.05), (We.s_of(v=DA1), 1, Z_SOFFIT + 0.05)))
walls.append(We)

# --- cross wing S wall + ESE gable (assumed: one casement on the S wall, two below + one in the gable on the E end)
Wws = Wall("Wing_S", "E", (U1 + OFF, WING["v0"]), (WING["u1"] + OFF, WING["v0"]))
casement(Wws, Wws.s_of(u=311.70), 1.20, *ROW_G)
skin(Wws, Z_BASE, WR["z_eave"] + 0.05)
walls.append(Wws)

Wwe = Wall("Wing_E", "E", (WING["u1"], WING["v0"] - OFF), (WING["u1"], V1 + OFF))
casement(Wwe, Wwe.s_of(v=252.30), 1.00, *ROW_G)
casement(Wwe, Wwe.s_of(v=254.60), 1.00, *ROW_G)
casement(Wwe, Wwe.s_of(v=WR["v_ridge"]), 0.90, 29.85, 30.95)


def top_we(sv):
    _, v = Wwe.uv_at(sv)
    return max(WR["z_eave"] + 0.05, roof_wing(v) - 0.06)


skin(Wwe, Z_BASE, top_we, breaks=(Wwe.s_of(v=WR["v_ridge"]),))
walls.append(Wwe)

# --- N: main gable + the wing's eave side, one plane (the wing's N wall is 0.10 behind: its skin is 0.22 proud)
Wn = Wall("N", "N", (WING["u1"] + OFF, V1), (U0 - OFF, V1))
casement(Wn, Wn.s_of(u=311.70), 1.00, *ROW_G)
casement(Wn, Wn.s_of(u=306.90), 1.20, *ROW_G)
casement(Wn, Wn.s_of(u=302.40), 1.20, *ROW_G)
casement(Wn, Wn.s_of(u=RIDGE_U), 1.40, 29.80, 31.00)                     # upper-floor pair under the N apex


def top_n(sv):
    u, _ = Wn.uv_at(sv)
    if u >= U1:
        return WR["z_eave"] + 0.02
    return max(Z_SOFFIT + 0.05, roof_main(u) - 0.06)


skin(Wn, Z_BASE, top_n, breaks=(Wn.s_of(u=U1), Wn.s_of(u=RIDGE_U)))
walls.append(Wn)

# --- sunroom (stone, set back under its slab): W window (Street View), S ribbon of three paired casements, E window
SW_ = SUN_WALL
Wsw = Wall("Sun_W", "W", (SW_["u0"], V0 - OFF), (SW_["u0"], SW_["v0"] - OFF))
casement(Wsw, Wsw.s_of(v=239.40), 2.40, *ROW_SUN, leaves=3)


def top_sw(sv):
    u, v = Wsw.uv_at(sv)
    return sun_roof(u - OFF, v) - 0.17


skin(Wsw, Z_BASE, top_sw)
walls.append(Wsw)

Wss = Wall("Sun_S", "S", (SW_["u0"] - OFF, SW_["v0"]), (SW_["u1"] + OFF, SW_["v0"]))
for uc in (302.20, 304.70, 307.20):
    casement(Wss, Wss.s_of(u=uc), 1.80, *ROW_SUN, leaves=2)


def top_ss(sv):
    u, v = Wss.uv_at(sv)
    return sun_roof(u, v - OFF) - 0.17


skin(Wss, Z_BASE, top_ss, breaks=(Wss.s_of(u=SUN_ROOF["uc"]),))
walls.append(Wss)

Wse = Wall("Sun_E", "E", (SW_["u1"], SW_["v0"] - OFF), (SW_["u1"], V0))
casement(Wse, Wse.s_of(v=239.60), 1.40, *ROW_SUN, leaves=2)


def top_se(sv):
    u, v = Wse.uv_at(sv)
    return sun_roof(u + OFF, v) - 0.17


skin(Wse, Z_BASE, top_se)
walls.append(Wse)

# --- shed dormer B face (u 307.85): a ribbon of three casements over the E slope (assumed), skin from inside the roof
UDB = DORM_B["u1"] - 0.10                             # structural face (massing.py); skin face at 307.87 = lidar face
Wdb = Wall("DormerB", "E", (UDB, DORM_B["v0"] - OFF), (UDB, DORM_B["v1"]))
casement(Wdb, Wdb.s_of(v=248.75), 2.40, 31.00, 31.80, leaves=3, sill=False)
skin(Wdb, roof_main(UDB + OFF) - 0.12, DORM_B["z_face"] - 0.04)
walls.append(Wdb)

for W in walls:
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")

# ------------------------------------------------------------------ roofs: verges, sunroom fascia, dormer B eave, chimneys
RF = MB()
VT, BB, BT = 0.10, 0.30, 0.05            # verge slab thickness, bargeboard depth below the roof surface + thickness (wide green boards, Street View)

# main gables: slate verge slabs from the wall plane out to the lidar rakes (v 242.05 / 256.50), green bargeboards
for v_wall, v_out in ((V0, MAIN_ROOF["v0"]), (V1, MAIN_ROOF["v1"])):
    sgn = 1 if v_out > v_wall else -1
    spans = [(MAIN_ROOF["u0"], RIDGE_U), (RIDGE_U, MAIN_ROOF["u1"])]
    if v_out < v_wall:                                                   # S gable: the chimney cuts the apex
        spans = [(MAIN_ROOF["u0"], CHS[0]), (CHS[1], MAIN_ROOF["u1"])]
    for ua, ub in spans:
        za, zb = roof_main(ua), roof_main(ub)
        va, vb = sorted((v_wall, v_out))
        slab(RF, [(ua, va, za), (ub, va, zb), (ub, vb, zb), (ua, vb, za)], VT, SLATE)
        vo0, vo1 = sorted((v_out, v_out + sgn * BT))
        slab(TRIM, [(ua, vo0, za + 0.01), (ub, vo0, zb + 0.01), (ub, vo1, zb + 0.01), (ua, vo1, za + 0.01)], BB, GREEN)
        if v_out < v_wall:                                               # S gable: small green bracket blocks under the
            for f in (0.25, 0.55, 0.85):                                 # wide rake board (Street View 2017, E rake)
                ub_ = ua + (ub - ua) * f
                zt_ = roof_main(ub_) + 0.01 - BB
                gbox(TRIM, ub_ - 0.05, ub_ + 0.05, v_out - BT + 0.01, V0 - OFF, zt_ - 0.22, zt_ + 0.02, GREEN)

# wing ESE gable verge (u 314.00 -> 314.20) and dormer A verge (u 309.20 -> 309.35)
for u_wall, u_out, vs, zf in ((WING["u1"], WR["u1"] - BT, (WR["v0"], WR["v_ridge"], WING_V1), roof_wing),   # board ends at the lidar gable u 314.20
                              (U1, U1 + 0.15, (A["v0"], A["v_ridge"], A["v1"]), roof_dormA)):
    for va, vb in zip(vs, vs[1:]):
        za, zb = zf(va), zf(vb)
        slab(RF, [(u_wall, va, za), (u_out, va, za), (u_out, vb, zb), (u_wall, vb, zb)], VT, SLATE)
        slab(TRIM, [(u_out, va, za + 0.01), (u_out + BT, va, za + 0.01), (u_out + BT, vb, zb + 0.01),
                    (u_out, vb, zb + 0.01)], BB, GREEN)

# dormer B: slate eave 0.25 m past its face (shed plane extended), green fascia
kb = (DORM_B["z_face"] - DORM_B["z_in"]) / (DORM_B["u1"] - DORM_B["u0"])
ub0, ub1 = UDB - 0.05, UDB + OFF + 0.05               # 0.05 m past the skin (lidar: main slope again at u 307.95)
zb0, zb1 = DORM_B["z_face"] + (ub0 - DORM_B["u1"]) * kb, DORM_B["z_face"] + (ub1 - DORM_B["u1"]) * kb
slab(RF, [(ub0, DORM_B["v0"] - 0.10, zb0), (ub1, DORM_B["v0"] - 0.10, zb1), (ub1, DORM_B["v1"], zb1),
          (ub0, DORM_B["v1"], zb0)], 0.08, SLATE)
gbox(TRIM, ub1, ub1 + 0.04, DORM_B["v0"] - 0.10, DORM_B["v1"], zb1 - 0.20, zb1 + 0.01, GREEN)

# chimneys: stone stack skins (S: flush with the gable skin), corbel course, cast cap; clay pot on the S stack
for (u0, u1, v0, v1, z0, ztop, pot) in ((CHS[0], CHS[1], V0 - OFF, CHIM_S["v1"] + 0.04, Z_CH_S0, CHIM_S["z1"], True),
                                        (CHIM_E["u0"] - 0.04, CHIM_E["u1"] + 0.04, CHIM_E["v0"] - 0.04,
                                         CHIM_E["v1"] + 0.04, 30.50, CHIM_E["z1"], False)):
    zc = ztop - 0.33
    gbox(RF, u0, u1, v0, v1, z0, zc, STONE)
    gbox(TRIM, u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, zc, zc + 0.15, STONE)            # corbel course
    gbox(TRIM, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, zc + 0.15, ztop + 0.02, CAST)    # cap (0.02 over the massing top: no z-fight)
    if pot:
        goct(TRIM, (u0 + u1) / 2, (v0 + v1) / 2 + 0.10, 0.11, ztop + 0.02, ztop + 0.22, POT)

# vent pipe with a hood on the W slope (Street View 2017), about v 250
vu, vv = 302.20, 250.00
goct(TRIM, vu, vv, 0.06, roof_main(vu) - 0.10, roof_main(vu) + 0.55, MEMB, n=6)
gbox(TRIM, vu - 0.12, vu + 0.12, vv - 0.12, vv + 0.12, roof_main(vu) + 0.55, roof_main(vu) + 0.62, MEMB)

emit(RF, "F_Roofs", "ROOFS")

# ------------------------------------------------------------------ eaves: green fascias, gutters, downspouts (trim)
ZE = MAIN_ROOF["z_eave"]
VE0, VE1 = MAIN_ROOF["v0"] - 0.04, MAIN_ROOF["v1"] + 0.04
U_WEAVE = (MAIN_ROOF["v0"] - 0.04, WR["v0"])          # main E eave runs to the wing's S eave
# main W eave
gbox(TRIM, MAIN_ROOF["u0"] - 0.04, MAIN_ROOF["u0"], VE0, VE1, ZE - 0.22, ZE + 0.02, GREEN)
gbox(TRIM, MAIN_ROOF["u0"] - 0.16, MAIN_ROOF["u0"] - 0.04, VE0, VE1, ZE - 0.17, ZE - 0.05, GREEN)
# main E eave (S of the wing)
gbox(TRIM, MAIN_ROOF["u1"], MAIN_ROOF["u1"] + 0.04, U_WEAVE[0], U_WEAVE[1], ZE - 0.22, ZE + 0.02, GREEN)
gbox(TRIM, MAIN_ROOF["u1"] + 0.04, MAIN_ROOF["u1"] + 0.16, U_WEAVE[0], U_WEAVE[1], ZE - 0.17, ZE - 0.05, GREEN)
# wing eaves (S at v 250.45, N at v 256.50), from where they leave the main E slope to the ESE verge
u_we0 = MAIN_ROOF["u1"] - (WR["z_eave"] - ZE) / KE
for v_e, sg in ((WR["v0"], -1), (WING_V1 + OFF - 0.10, 1)):     # N: the fascia sits on the N skin (v 256.42)
    va, vb = sorted((v_e, v_e + sg * 0.04))
    gbox(TRIM, u_we0, WR["u1"], va, vb, WR["z_eave"] - 0.22, WR["z_eave"] + 0.02, GREEN)
    va, vb = sorted((v_e + sg * 0.04, v_e + sg * 0.16))
    gbox(TRIM, u_we0, WR["u1"], va, vb, WR["z_eave"] - 0.17, WR["z_eave"] - 0.05, GREEN)

# sunroom slab: green fascia boards on W, S, E edges (the S edge split at the crease), gutter on the S (low) edge
R = SUN_ROOF
f0, f1 = 0.26, 0.01                                   # fascia from 0.26 below the roof surface to 0.01 above
for (ua, va), (ub, vb), nrm in ((((R["u0"], R["v1"]), (R["u0"], R["v0"]), (-1, 0))),
                                (((R["u0"], R["v0"]), (R["uc"], R["v0"]), (0, -1))),
                                (((R["uc"], R["v0"]), (R["u1"], R["v0"]), (0, -1))),
                                (((R["u1"], R["v0"]), (R["u1"], R["v1"]), (1, 0)))):
    du, dv = nrm[0] * 0.04, nrm[1] * 0.04
    ext = 0.04
    if nrm[1] == 0:                                   # W / E boards run past the S corner to cover the S board's end
        va = va - ext if va < vb else va
        vb = vb - ext if vb < va else vb
    za, zb = sun_roof(ua, max(va, R["v0"])), sun_roof(ub, max(vb, R["v0"]))
    pa0, pb0 = (ua, va), (ub, vb)
    pa1, pb1 = (ua + du, va + dv), (ub + du, vb + dv)
    TRIM.solid([W3(*pa0, za - f0), W3(*pb0, zb - f0), W3(*pb1, zb - f0), W3(*pa1, za - f0)],
               [W3(*pa0, za + f1), W3(*pb0, zb + f1), W3(*pb1, zb + f1), W3(*pa1, za + f1)], GREEN)
    if nrm[1] == -1:                                  # gutter
        TRIM.solid([W3(ua, va - 0.04, za - 0.17), W3(ub, vb - 0.04, zb - 0.17), W3(ub, vb - 0.16, zb - 0.17),
                    W3(ua, va - 0.16, za - 0.17)],
                   [W3(ua, va - 0.04, za - 0.05), W3(ub, vb - 0.04, zb - 0.05), W3(ub, vb - 0.16, zb - 0.05),
                    W3(ua, va - 0.16, za - 0.05)], GREEN)


def downspout(u, v, z_top, du=0.0, dv=0.0):
    """0.08 m square downspout at (u, v) from grade to z_top, with a short leader back to the gutter (du, dv)"""
    zg = gzu(u, v) - 0.10
    gbox(TRIM, u - 0.04, u + 0.04, v - 0.04, v + 0.04, zg, z_top, GREEN)
    if du or dv:
        gbox(TRIM, min(u, u + du) - 0.04, max(u, u + du) + 0.04, min(v, v + dv) - 0.04, max(v, v + dv) + 0.04,
             z_top - 0.08, z_top, GREEN)


downspout(U0 - OFF - 0.05, V1 - 0.25, ZE - 0.10, du=-0.20)                 # main W eave, N end
downspout(U0 - OFF - 0.05, V0 + 0.35, ZE - 0.10, du=-0.20)                 # main W eave, S end (above the sunroom)
downspout(U1 + OFF + 0.05, V0 + 0.35, ZE - 0.10, du=0.20)                  # main E eave, S end
downspout(WING["u1"] - 0.25, WING["v0"] - OFF - 0.05, WR["z_eave"] - 0.10, dv=-0.20)   # wing S eave, E end
downspout(WING["u1"] - 0.25, V1 + OFF + 0.05, WR["z_eave"] - 0.10, dv=0.15)           # wing N eave, E end
zsw = sun_roof(R["u0"], R["v0"])
downspout(SW_["u0"] - OFF - 0.05, SW_["v0"] - OFF - 0.05, zsw - 0.12, du=-0.15, dv=-0.45)   # sunroom SW (Street View)
zse = sun_roof(R["u1"], R["v0"])
downspout(SW_["u1"] + OFF + 0.05, SW_["v0"] - OFF - 0.05, zse - 0.12, du=0.15, dv=-0.45)    # sunroom SE (assumed)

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
