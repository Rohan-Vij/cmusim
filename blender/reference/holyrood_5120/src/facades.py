# 5120 Holyrood Road (OSM way/544174207) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/holyrood_5120.blend \
#       --python blender/reference/holyrood_5120/src/facades.py
# 1. re-execs massing.py (rebuilds HOLYROOD_5120_MASSING; no verify / save), 2. rebuilds every other child collection
# of HOLYROOD_5120, 3. box UVs (1 unit = 1 m), 4. lidar check, save.
# Every exposed wall gets a 0.12 m skin proud of its massing wall (red brick on the house, white on the garden room)
# with recessed openings (glass just in front of the massing face), so the massing stays the shadow / collider source
# and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View user photosphere, Dec 2023, at the Holyrood Rd / Parish Ln corner NW of the house (by the tall hedges):
#     the N front obliquely from the NW. Five bays: the white flat-roofed portico (two square corner piers + two round
#     columns, flat entablature, NO pediment) with the dark door and a narrow sidelight window each side under it; a
#     tall round-headed stair window E of it (sill about mid ground-floor height, head at the upper window heads); 6/6
#     sashes in white frames with black shutters; white box cornice with modillions; three white hipped dormers with
#     6/6 windows; the lower two-storey service wing at the E end. Turning S: the W end and its big chimney.
#   Street View user photosphere, Dec 2023, on Parish Ln W of the house (over a brick garden wall with urn piers): the W
#     end square-on. Five upper bays (black shutters), measured v 4.15 / 0.40 / -2.15 / -5.75 / -8.75; the lower row is
#     behind conifers (two seen, same bays); two light downspouts at v ~-0.9 and ~-7.0; the W chimney stack rises from
#     the roof behind the cornice (no breast on the wall).
#   Street View user photosphere, Dec 2023, on Holyrood Rd at the service drive NE of the house: the garage with two
#     white raised-panel doors under a low slate hip, the two-storey brick service wing and SE pavilion behind it, and a
#     dark hipped carport canopy on slender posts (massing.py now models it open).
#   Google 3D oblique from the SSW (heading 347) and top-down: the garden room's S face (white piers, tall glazing,
#     about 7 bays; 3 bays per side), skylights on its roof, two bays per floor on each end pavilion, three upper
#     windows on the recess wall under the S dormers, four round fan units on the deck.
#   ASSUMED (not seen at eye level): the S / E faces' exact window positions, the service wing / link / pavilion
#     openings, the garage E face (plain), sill and head levels +-0.3 m.
# Frames: G = building grid (massing.py): u ESE along the long axis, v NNE toward Holyrood Rd, Z = world.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "holyrood_5120", "HOLYROOD_5120"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS_ = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS_)          # fresh massing (no verify / save)
G, Zh = MS_["G"], MS_["Z"]
MW, ME, MN, MS, MREC = MS_["MW"], MS_["ME"], MS_["MN"], MS_["MS"], MS_["MREC"]
BWI, BEI = MS_["BAY_W_IN"], MS_["BAY_E_IN"]
CORNICE_H, CORNICE_O, CORNICE_D = MS_["CORNICE_H"], MS_["CORNICE_O"], MS_["CORNICE_D"]
ROOF_E, ROOF_P, DECK_H = MS_["ROOF_E"], MS_["ROOF_P"], MS_["DECK_H"]
DORMER_N_U, DORMER_S_U, DORMER_HW = MS_["DORMER_N_U"], MS_["DORMER_S_U"], MS_["DORMER_HW"]
DORMER_N_FACE, DORMER_S_FACE, DORMER_EAVE = MS_["DORMER_N_FACE"], MS_["DORMER_S_FACE"], MS_["DORMER_EAVE"]
CHIMNEYS, PORTICO, CONS_WALL, CONS_ROOF = MS_["CHIMNEYS"], MS_["PORTICO"], MS_["CONS_WALL"], MS_["CONS_ROOF"]
EW_SOFFIT, GARAGE_WALL, GARAGE_ROOF = MS_["EW_SOFFIT"], MS_["GARAGE_WALL"], MS_["GARAGE_ROOF"]
PAV_WALL, PAV_ROOF, PAV_PORCH, LINK_H = MS_["PAV_WALL"], MS_["PAV_ROOF"], MS_["PAV_PORCH"], MS_["LINK_H"]
HB = {"main": MS_["hb_main"], "ew": MS_["hb_ew"], "link": MS_["hb_link"], "gar": MS_["hb_gar"], "pav": MS_["hb_pav"]}

OFF, GW = 0.12, 0.015              # skin / glass plane (w outward of the massing wall)
Z_CORN = Zh(CORNICE_H - CORNICE_D)  # underside of the box cornice (53.85)
Z_CONS = Zh(CONS_ROOF[5])           # garden-room roof top (50.92)
Z_CONS_W = Zh(CONS_ROOF[4])         # garden-room wall top / roof slab underside (50.62)
Z_EW = Zh(EW_SOFFIT)                # service-wing eave soffit (52.75)

# ---- levels (Street View scale, +-0.3 m)
FFL = 47.55                         # main ground floor (portico floor; grade 47.1-47.3)
GF = (48.05, 50.30)                 # main block ground-floor sashes (1.15 wide)
UF = (51.70, 53.45)                 # upper sashes (1.05 wide), heads just under the bed moulding
FD = (FFL + 0.02, 50.30)            # French doors
STAIR = (49.40, 53.43)              # round-headed stair window (sill, crown)
WGF, WUF = (47.95, 49.95), (50.70, 52.40)       # service wing
PUF = (48.30, 50.60)                # SE pavilion upper storey (terrace level)

BRICK, SLATE, WHITE, MEMB = "MAT_BrickRed", "MAT_Slate", "MAT_TrimWhite", "MAT_RoofMembrane"
GLASS, DARK, CONC = "MAT_GlassDark", "MAT_DarkBronze", "MAT_Concrete"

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # shared: residential windows read dark
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # shared: portico floor + steps
assert all(n in bpy.data.materials for n in (BRICK, SLATE, WHITE, MEMB, DARK))   # from massing.py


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
    mb.solid([W3(*p) for p in bottom], [W3(*p) for p in top_], m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m):
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    q = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    gsolid(mb, [(u, v, z0) for u, v in q], [(u, v, z1) for u, v in q], m)


def goct(mb, uc, vc, r, z0, z1, m, n=8):
    q = [(uc + r * math.cos(2 * math.pi * (k + 0.5) / n), vc + r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]
    gsolid(mb, [(u, v, z0) for u, v in q], [(u, v, z1) for u, v in q], m)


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


TRIM = MB()          # non-colliding detail: frames, muntins, sills, shutters, modillions, downspouts, caps


# ------------------------------------------------------------------ walls in wall-local coordinates
class Wall:
    """A facade plane from grid point a=(u,v) to b=(u,v) on the massing face; outward = right of a->b from above."""

    def __init__(s, name, side, a, b, mat_=BRICK):
        s.name, s.side, s.a, s.b, s.mat = name, side, a, b, mat_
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


def _ground_out(W, sv, d=0.6):
    """bare earth 0.6 m outside the wall at s"""
    p = W.P(sv, OFF + d, 0.0)
    return gz(p.x, p.y)


def skin(W, z0, z1, returns=()):
    """skin face at w = OFF from z0 to z1 in W.mat over s 0..L, with W.holes punched through (reveals back to w = 0).
    returns: (s, sign) where the skin's 0.12 m edge is exposed."""
    m = W.mat
    H = [h for h in W.holes if h[0] >= -1e-6 and h[1] <= W.L + 1e-6 and h[2] >= z0 - 1e-6 and h[3] <= z1 + 1e-6]
    cuts = sorted({0.0, W.L} | {h[0] for h in H} | {h[1] for h in H})
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-5:
            continue
        mid = (a + b) / 2
        z = z0
        for h in sorted((h for h in H if h[0] <= mid <= h[1]), key=lambda h: h[2]):
            if h[2] - z > 1e-5:
                W.rect_w(W.mb, a, b, z, h[2], OFF, m)
            z = max(z, h[3])
        if z1 - z > 1e-5:
            W.rect_w(W.mb, a, b, z, z1, OFF, m)
    for (a, b, za, zb) in H:
        W.rect_s(W.mb, a, 0.0, OFF, za, zb, 1, m)
        W.rect_s(W.mb, b, 0.0, OFF, za, zb, -1, m)
        W.rect_z(W.mb, a, b, 0.0, OFF, za, 1, m)
        W.rect_z(W.mb, a, b, 0.0, OFF, zb, -1, m)
    for sv, sign in returns:
        W.rect_s(W.mb, sv, 0.0, OFF, z0, z1, sign, m)
    W.rect_z(W.mb, 0.0, W.L, 0.0, OFF, z1, 1, m)          # top of the skin (hidden under cornices / eaves)


def frame(W, a, b, za, zh, cols=3, rows=(), fw=0.07, mr=True):
    """white frame + meeting rail + muntins on the glass of the opening a..b x za..zh"""
    d0, d1 = GW, GW + 0.05
    W.box(TRIM, a, b, d0, d1, zh - fw, zh, WHITE)
    W.box(TRIM, a, b, d0, d1, za, za + fw, WHITE)
    W.box(TRIM, a, a + fw, d0, d1, za + fw, zh - fw, WHITE)
    W.box(TRIM, b - fw, b, d0, d1, za + fw, zh - fw, WHITE)
    zm = (za + zh) / 2
    if mr:
        W.box(TRIM, a + fw, b - fw, d0, d1, zm - 0.035, zm + 0.035, WHITE)
    for k in range(1, cols):
        x = a + (b - a) * k / cols
        W.box(TRIM, x - 0.017, x + 0.017, d0, d1 - 0.015, za + fw, zh - fw, WHITE)
    for zr in rows:
        W.box(TRIM, a + fw, b - fw, d0, d1 - 0.015, zr - 0.017, zr + 0.017, WHITE)


def sash(W, sc, width, za, zh, shutters=True, sill=True, sw=None):
    """punched 6/6 double-hung window: hole, dark glass on the massing face, white frame, meeting rail, muntins (3 x 2
    lights per sash), white sill, optional black shutters (Street View)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.rect_w(W.mb, a, b, za, zh, GW, GLASS)
    zm = (za + zh) / 2
    frame(W, a, b, za, zh, cols=3, rows=((za + zm) / 2, (zm + zh) / 2))
    if sill:
        W.box(TRIM, a - 0.06, b + 0.06, 0.0, OFF + 0.06, za - 0.08, za + 0.005, WHITE)
    if shutters:
        sw = width / 2 if sw is None else sw
        W.box(TRIM, a - sw - 0.02, a - 0.02, OFF, OFF + 0.035, za, zh, DARK)
        W.box(TRIM, b + 0.02, b + sw + 0.02, OFF, OFF + 0.035, za, zh, DARK)


def french(W, sc, width, zs, zh, transom=None):
    """pair of glazed doors: hole to the floor, glass, white frame, centre stile, 4 rows of lights"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, zs, zh))
    W.rect_w(W.mb, a, b, zs, zh, GW, GLASS)
    zt = zh if transom is None else transom
    rows = [zs + 0.45] + [zs + 0.45 + (zt - zs - 0.45) * k / 4 for k in range(1, 4)]
    frame(W, a, b, zs, zh, cols=2, rows=rows + ([zt] if transom else []), fw=0.08, mr=False)
    W.box(TRIM, a + 0.08, b - 0.08, GW, GW + 0.03, zs + 0.08, zs + 0.45, WHITE)     # bottom panels
    W.box(TRIM, a - 0.05, b + 0.05, 0.0, OFF + 0.06, zs - 0.06, zs + 0.005, WHITE)   # threshold


def door(W, sc, width, zs, zh, fan=0.0):
    """dark panelled door with an optional glazed transom of height fan"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, zs, zh))
    zd = zh - fan
    W.rect_w(W.mb, a, b, zs, zd, GW, DARK)
    if fan:
        W.rect_w(W.mb, a, b, zd, zh, GW, GLASS)
        W.box(TRIM, a, b, GW, GW + 0.05, zd - 0.03, zd + 0.04, WHITE)
        for k in range(1, 4):
            x = a + (b - a) * k / 4
            W.box(TRIM, x - 0.015, x + 0.015, GW, GW + 0.035, zd, zh, WHITE)
    for z0_, z1_ in ((zs + 0.15, zs + 0.95), (zs + 1.10, zd - 0.15)):            # raised panels
        W.box(TRIM, a + 0.12, (a + b) / 2 - 0.05, GW, GW + 0.02, z0_, z1_, DARK)
        W.box(TRIM, (a + b) / 2 + 0.05, b - 0.12, GW, GW + 0.02, z0_, z1_, DARK)
    # jambs / head run 0.01 m into the opening so they cover the brick reveal faces (no coplanar pair: review defect 4)
    W.box(TRIM, a - 0.08, b + 0.08, GW, OFF + 0.04, zh - 0.01, zh + 0.08, WHITE)
    W.box(TRIM, a - 0.08, a + 0.01, GW, OFF + 0.04, zs, zh - 0.01, WHITE)
    W.box(TRIM, b - 0.01, b + 0.08, GW, OFF + 0.04, zs, zh - 0.01, WHITE)


def arch_head(W, sc, width, zc):
    """semicircular head of an opening sc +- width / 2 whose crown is zc: brick fills the two corners above the arc,
    white arch frame ring, gauged brick header ring and a keystone"""
    r = width / 2
    zs = zc - r
    n = 10
    pts = [(sc - r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    for (sa, za_), (sb, zb_) in zip(pts, pts[1:]):
        W.quad_solid(W.mb, [(sa, za_), (sb, zb_), (sb, zc + 0.001), (sa, zc + 0.001)], 0.0, OFF, W.mat)
        # white arch frame ring just inside the arc
        ka = ((sa - sc) / r, (za_ - zs) / r)
        kb = ((sb - sc) / r, (zb_ - zs) / r)
        ri = r - 0.07
        W.quad_solid(TRIM, [(sa, za_), (sb, zb_), (sc + kb[0] * ri, zs + kb[1] * ri), (sc + ka[0] * ri, zs + ka[1] * ri)],
                     GW, GW + 0.05, WHITE)
        # brick header ring (gauged rubbed brick, slightly proud)
        ro = r + 0.12
        W.quad_solid(TRIM, [(sa, za_), (sb, zb_), (sc + kb[0] * ro, zs + kb[1] * ro), (sc + ka[0] * ro, zs + ka[1] * ro)],
                     OFF, OFF + 0.02, W.mat)
    W.box(TRIM, sc - 0.09, sc + 0.09, OFF, OFF + 0.05, zc - 0.05, zc + 0.20, WHITE)          # keystone


def stair_window(W, sc, width, za, zc):
    """round-headed stair window: rectangular hole to the crown, arch_head(), white frame, glazing bars;
    spring = crown - width / 2"""
    a, b = sc - width / 2, sc + width / 2
    r = width / 2
    zs = zc - r
    W.holes.append((a, b, za, zc))
    W.rect_w(W.mb, a, b, za, zc, GW, GLASS)
    arch_head(W, sc, width, zc)
    W.box(TRIM, a, b, GW, GW + 0.05, za, za + 0.07, WHITE)
    W.box(TRIM, a, a + 0.07, GW, GW + 0.05, za, zs, WHITE)
    W.box(TRIM, b - 0.07, b, GW, GW + 0.05, za, zs, WHITE)
    for k in (1, 2):
        x = a + width * k / 3
        W.box(TRIM, x - 0.017, x + 0.017, GW, GW + 0.035, za + 0.07, zs + math.sqrt(max(r * r - (x - sc) ** 2, 0)) - 0.05, WHITE)
    for zr in [za + (zs - za) * k / 5 for k in range(1, 5)] + [zs]:
        W.box(TRIM, a + 0.07, b - 0.07, GW, GW + 0.035, zr - 0.017, zr + 0.017, WHITE)
    W.box(TRIM, a - 0.06, b + 0.06, 0.0, OFF + 0.06, za - 0.08, za + 0.005, WHITE)


def arched_french(W, sc, width, zs, zspring):
    """French door pair with a round-headed fanlight (E pavilion S face, Google 3D): hole to the crown, glass,
    arch_head(), door frame + centre stile + lights below the spring, a transom bar and radial fanlight bars"""
    a, b = sc - width / 2, sc + width / 2
    r = width / 2
    zc = zspring + r
    W.holes.append((a, b, zs, zc))
    W.rect_w(W.mb, a, b, zs, zc, GW, GLASS)
    arch_head(W, sc, width, zc)
    rows = [zs + 0.45] + [zs + 0.45 + (zspring - zs - 0.45) * k / 4 for k in range(1, 4)]
    W.box(TRIM, a, b, GW, GW + 0.05, zs, zs + 0.08, WHITE)
    W.box(TRIM, a, a + 0.08, GW, GW + 0.05, zs + 0.08, zspring, WHITE)
    W.box(TRIM, b - 0.08, b, GW, GW + 0.05, zs + 0.08, zspring, WHITE)
    W.box(TRIM, a + 0.08, b - 0.08, GW, GW + 0.05, zspring - 0.04, zspring + 0.04, WHITE)       # transom bar
    W.box(TRIM, sc - 0.02, sc + 0.02, GW, GW + 0.04, zs + 0.08, zspring - 0.04, WHITE)          # centre stile
    for zr in rows:
        W.box(TRIM, a + 0.08, b - 0.08, GW, GW + 0.035, zr - 0.017, zr + 0.017, WHITE)
    W.box(TRIM, a + 0.08, b - 0.08, GW, GW + 0.03, zs + 0.08, zs + 0.45, WHITE)                  # bottom panels
    for k in (1, 2, 3):                                                                          # fanlight bars
        t = math.pi * k / 4
        x1, z1 = sc - (r - 0.07) * math.cos(t), zspring + (r - 0.07) * math.sin(t)
        x0, z0 = sc - 0.08 * math.cos(t), zspring + 0.04 + 0.08 * math.sin(t)
        nx, nz = -(z1 - z0), (x1 - x0)
        ln = math.hypot(nx, nz)
        nx, nz = 0.015 * nx / ln, 0.015 * nz / ln
        W.quad_solid(TRIM, [(x0 - nx, z0 - nz), (x1 - nx, z1 - nz), (x1 + nx, z1 + nz), (x0 + nx, z0 + nz)],
                     GW, GW + 0.035, WHITE)
    W.box(TRIM, a - 0.05, b + 0.05, 0.0, OFF + 0.06, zs - 0.06, zs + 0.005, WHITE)               # threshold


def cornice_trim(W, s0=0.0, s1=None):
    """bed moulding + modillions under the white box cornice (Street View: a modillion cornice all round)"""
    s1 = W.L if s1 is None else s1
    W.box(TRIM, s0, s1, OFF, OFF + 0.08, Z_CORN - 0.25, Z_CORN, WHITE)
    reach = CORNICE_O - 0.03
    k = int((s1 - s0 - 0.3) / 0.5)
    for i in range(k + 1):
        x = s0 + 0.15 + (s1 - s0 - 0.3) * i / max(k, 1)
        W.box(TRIM, x - 0.06, x + 0.06, OFF + 0.08, reach, Z_CORN - 0.15, Z_CORN, WHITE)


walls = []

# ================================================================== main block (brick)
# --- N front (Holyrood Rd): five bays, the portico bay at u -8.35 and the stair bay at -3.60 (Street View)
Wn = Wall("Main_N", "N", (3.90 - OFF, MN), (MW - OFF, MN))
for uc in (-16.85, -12.60, 0.55):
    sash(Wn, Wn.s_of(u=uc), 1.15, *GF)
    sash(Wn, Wn.s_of(u=uc), 1.05, *UF)
sash(Wn, Wn.s_of(u=-8.35), 1.05, *UF)
door(Wn, Wn.s_of(u=-8.35), 1.20, FFL, 50.32, fan=0.38)
for uc in (-9.85, -6.85):                                          # sidelight windows under the portico
    sash(Wn, Wn.s_of(u=uc), 0.55, GF[0], GF[1], shutters=False)
stair_window(Wn, Wn.s_of(u=-3.60), 1.15, *STAIR)
walls.append(Wn)

# --- W end (Parish Ln): five bays (Street View); the lower row assumed under the upper one
Ww = Wall("Main_W", "W", (MW, MN + OFF), (MW, MS - OFF))
for vc in (4.15, 0.40, -2.15, -5.75, -8.75):
    sash(Ww, Ww.s_of(v=vc), 1.05, *GF)
    sash(Ww, Ww.s_of(v=vc), 1.00, *UF)
walls.append(Ww)

# --- S garden front: end pavilions, three bays each (export pass, review defect 2; Google 3D S oblique of the E
#   pavilion, the W one is behind trees and assumed symmetric): a round-headed French door in the centre between two
#   tall sashes, three shuttered sashes above (the centre one wider). Recess above the garden room.
PAV_GF = (47.75, 50.30)


def pavilion_s(W, us):
    for k, uc in enumerate(us):
        sc = W.s_of(u=uc)
        if k == 1:
            arched_french(W, sc, 1.25, FD[0], 50.30)
            sash(W, sc, 1.25, *UF, sw=0.38)
        else:
            sash(W, sc, 1.05, *PAV_GF, shutters=False)
            sash(W, sc, 1.05, *UF, sw=0.38)


Wsw = Wall("PavW_S", "S", (MW - OFF, MS), (BWI + OFF, MS))
pavilion_s(Wsw, (-19.25, -17.25, -15.25))
walls.append(Wsw)
Wse = Wall("PavE_S", "S", (BEI - OFF, MS), (ME + OFF, MS))
pavilion_s(Wse, (-0.75, 1.25, 3.25))
walls.append(Wse)
Wrec = Wall("Recess_S", "S", (BWI + OFF, MREC), (BEI - OFF, MREC))
for uc in DORMER_S_U:
    sash(Wrec, Wrec.s_of(u=uc), 1.05, *UF)
walls.append(Wrec)
Wpwi = Wall("PavW_E", "S", (BWI, MS - OFF), (BWI, MREC - OFF))       # pavilion inner walls (plain brick)
Wpei = Wall("PavE_W", "S", (BEI, MREC - OFF), (BEI, MS - OFF))
walls += [Wpwi, Wpei]

# --- E wall over the terrace (v MS .. the service wing): French doors under the canopy, a sash at the S end
We = Wall("Main_E", "E", (ME, MS - OFF), (ME, 0.99 - OFF))
for vc in (-5.60, -2.20):
    french(We, We.s_of(v=vc), 1.15, *FD)
sash(We, We.s_of(v=-9.00), 1.15, *GF)
for vc in (-9.00, -5.60, -2.20):
    sash(We, We.s_of(v=vc), 1.05, *UF)
walls.append(We)

for W in (Wn, Ww, Wsw, Wse, We):
    skin(W, Zh(HB["main"]), Z_CORN)
for W in (Wrec, Wpwi, Wpei):
    skin(W, Z_CONS - 0.02, Z_CORN)
for W in (Wn, Ww, Wsw, Wse, We, Wrec, Wpwi, Wpei):
    cornice_trim(W)

# ================================================================== garden room (white)
cu0, cu1, cv0, cv1 = CONS_WALL
CFL = 47.40                                     # garden-room floor (grade 47.15-47.2, one step up)
Wc_s = Wall("Cons_S", "S", (cu0 - OFF, cv0), (cu1 + OFF, cv0), WHITE)
Wc_e = Wall("Cons_E", "S", (cu1, cv0 - OFF), (cu1, MS - OFF), WHITE)
Wc_w = Wall("Cons_W", "S", (cu0, MS - OFF), (cu0, cv0 - OFF), WHITE)
CONS_OPEN = (CFL, 50.05)
for W, nb, s0, s1 in ((Wc_s, 7, OFF, Wc_s.L - OFF), (Wc_e, 3, OFF, Wc_e.L - 0.3), (Wc_w, 3, 0.3, Wc_w.L - OFF)):
    bay = (s1 - s0) / nb
    for k in range(nb):
        a = s0 + bay * k + 0.24
        b = s0 + bay * (k + 1) - 0.24
        W.holes.append((a, b, CONS_OPEN[0], CONS_OPEN[1]))
        W.rect_w(W.mb, a, b, CONS_OPEN[0], CONS_OPEN[1], GW, GLASS)
        frame(W, a, b, CONS_OPEN[0], CONS_OPEN[1], cols=2, rows=(CONS_OPEN[0] + 0.5, 48.75, 49.45), fw=0.08, mr=False)
        W.box(TRIM, a + 0.08, b - 0.08, GW, GW + 0.03, CONS_OPEN[0] + 0.08, CONS_OPEN[0] + 0.5, WHITE)
    # pilaster faces on the piers + frieze band under the roof slab
    for k in range(nb + 1):
        x = s0 + bay * k
        W.box(TRIM, max(x - 0.22, 0.0), min(x + 0.22, W.L), OFF, OFF + 0.05, CONS_OPEN[0] - 0.05, CONS_OPEN[1] + 0.25, WHITE)
    W.box(TRIM, 0.0, W.L, OFF, OFF + 0.08, Z_CONS_W - 0.32, Z_CONS_W, WHITE)
    walls.append(W)
for W in (Wc_s, Wc_e, Wc_w):
    skin(W, Zh(MS_["base_h"](cu0, cu1, cv0, cv1 - 3.0)), Z_CONS_W)

# ================================================================== service wing (brick, two storeys)
Wew_s = Wall("Wing_S", "E", (ME + OFF, 0.99), (10.10 - OFF, 0.99))     # over the terrace
for uc in (6.20, 8.60):
    french(Wew_s, Wew_s.s_of(u=uc), 1.10, 47.30, WGF[1])
    sash(Wew_s, Wew_s.s_of(u=uc), 0.95, *WUF, shutters=False)
Wew_b = Wall("Wing_E1", "E", (10.10, 0.99 - OFF), (10.10, 2.70 - OFF))
Wew_c = Wall("Wing_S2", "E", (10.10 + OFF, 2.70), (14.63 + OFF, 2.70))
sash(Wew_c, Wew_c.s_of(u=12.40), 0.95, *WUF, shutters=False)
Wew_d = Wall("Wing_E", "E", (14.63, 2.70 - OFF), (14.63, 9.24 + OFF))
for vc in (4.10, 7.60):
    sash(Wew_d, Wew_d.s_of(v=vc), 0.95, *WUF, shutters=False)
sash(Wew_d, Wew_d.s_of(v=7.80), 0.95, *WGF, shutters=False)
Wew_e = Wall("Wing_N2", "N", (14.63 + OFF, 9.24), (10.10 + OFF, 9.24))
zg_sd = gzu(12.40, 9.80)
door(Wew_e, Wew_e.s_of(u=12.40), 0.95, zg_sd + 0.17, zg_sd + 2.30)
sash(Wew_e, Wew_e.s_of(u=12.40), 0.95, *WUF, shutters=False)
Wew_f = Wall("Wing_E2", "N", (10.10, 9.24 + OFF), (10.10, 11.00 + OFF))
Wew_g = Wall("Wing_N", "N", (10.10 + OFF, 11.00), (3.90 - OFF, 11.00))
for uc in (5.45, 8.55):
    sash(Wew_g, Wew_g.s_of(u=uc), 1.00, *WGF)
    sash(Wew_g, Wew_g.s_of(u=uc), 0.95, *WUF)
Wew_h = Wall("Wing_W", "N", (3.90, 11.00 + OFF), (3.90, MN + OFF))
sash(Wew_h, Wew_h.s_of(v=8.40), 1.00, *WGF)
sash(Wew_h, Wew_h.s_of(v=8.40), 0.95, *WUF)
for W in (Wew_s, Wew_d, Wew_e, Wew_f, Wew_g, Wew_h):
    skin(W, Zh(HB["ew"]), Z_EW)
    walls.append(W)
for W in (Wew_b, Wew_c):
    skin(W, Zh(LINK_H) - 0.02, Z_EW)
    walls.append(W)
# service-entrance steps (the door sits a step above the drive)
gbox(Wew_e.mb, 11.85, 12.95, 9.24 + OFF - 0.01, 9.24 + OFF + 0.45, zg_sd - 0.25, zg_sd + 0.17, CONC)

# small white-framed glazed bay in the corner between the wing's S face and the link's W face, beside the French door
#   (Google 3D S and E obliques; review defect 6). About 0.75 x 0.7 m in plan, 2.6 m tall, against both skins.
GB = (9.22, 10.10 - OFF, 0.17, 0.99 - OFF)
zgb = min(gzu(GB[0], GB[2] - 0.3), gzu(GB[1], GB[2] - 0.3)) - 0.10
GBX = MB()
gbox(GBX, GB[0], GB[1], GB[2], GB[3], zgb, zgb + 0.50, WHITE)                                # plinth
gbox(GBX, GB[0] + 0.04, GB[1] - 0.01, GB[2] + 0.04, GB[3] - 0.01, zgb + 0.51, zgb + 2.44, GLASS)  # glazing (2-sided:
#   kept 0.01 off the skins, plinth and roof so no coplanar pair shows through it)
gbox(GBX, GB[0] - 0.04, GB[1], GB[2] - 0.04, GB[3], zgb + 2.45, zgb + 2.62, WHITE)           # roof / fascia
for pu, pv in ((GB[0], GB[2]), (GB[1] - 0.08, GB[2]), (GB[0], GB[3] - 0.08)):                # corner posts
    gbox(TRIM, pu, pu + 0.08, pv, pv + 0.08, zgb + 0.50, zgb + 2.45, WHITE)
gbox(TRIM, (GB[0] + GB[1]) / 2 - 0.025, (GB[0] + GB[1]) / 2 + 0.025, GB[2] + 0.01, GB[2] + 0.06, zgb + 0.50,
     zgb + 2.45, WHITE)                                                                      # S mullion
for zr in (zgb + 0.55, zgb + 1.95):                                                          # transom rails
    gbox(TRIM, GB[0] + 0.01, GB[1], GB[2] + 0.01, GB[2] + 0.06, zr - 0.025, zr + 0.025, WHITE)
    gbox(TRIM, GB[0] + 0.01, GB[0] + 0.06, GB[2] + 0.01, GB[3], zr - 0.025, zr + 0.025, WHITE)
emit(GBX, "F_Wing_GlazedBay", "FACADE_E")

# ================================================================== one-storey link (brick, flat)
Wl_s = Wall("Link_S", "E", (10.10 - OFF, 0.10), (22.60 + OFF, 0.10))
for uc in (11.60, 14.30):
    french(Wl_s, Wl_s.s_of(u=uc), 1.05, 47.30, 49.45)
Wl_w = Wall("Link_W", "E", (10.10, 0.99 - OFF), (10.10, 0.10 - OFF))
Wl_e = Wall("Link_E", "E", (22.60, 0.10 - OFF), (22.60, 1.90))
for W in (Wl_s, Wl_w, Wl_e):
    skin(W, Zh(HB["link"]), Zh(LINK_H) - 0.15)
    W.box(TRIM, 0.0, W.L, OFF, OFF + 0.05, Zh(LINK_H) - 0.15, Zh(LINK_H) + 0.06, WHITE)   # white coping / fascia
    walls.append(W)

# ================================================================== garage (doors NNE onto the service drive)
gu0, gu1, gv0, gv1 = GARAGE_WALL
Z_GAR = Zh(GARAGE_ROOF[4])
Wg_n = Wall("Garage_N", "E", (gu1 + OFF, gv1), (gu0 + OFF, gv1))
zg_g = gzu(18.5, gv1 + 0.5)
for uc in (16.70, 20.35):
    a, b = Wg_n.s_of(u=uc) - 1.40, Wg_n.s_of(u=uc) + 1.40
    zt = zg_g + 2.25
    Wg_n.holes.append((a, b, zg_g - 0.05, zt))
    Wg_n.rect_w(Wg_n.mb, a, b, zg_g - 0.05, zt, 0.05, WHITE)                 # panel door 0.07 behind the skin
    for k in range(1, 4):                                                     # sections
        zz = zg_g + 2.30 * k / 4
        Wg_n.box(TRIM, a, b, 0.05, 0.07, zz - 0.02, zz + 0.02, WHITE)
    for k in range(4):                                                        # raised panels
        for j in range(4):
            x0 = a + 0.10 + (b - a - 0.2) * j / 4
            z0_ = zg_g + 0.10 + 2.30 * k / 4
            Wg_n.box(TRIM, x0 + 0.06, x0 + (b - a - 0.2) / 4 - 0.06, 0.05, 0.075, z0_ + 0.04, z0_ + 2.30 / 4 - 0.16, WHITE)
    Wg_n.box(TRIM, a - 0.08, b + 0.08, 0.05, OFF + 0.04, zt - 0.01, zt + 0.10, WHITE)
Wg_e = Wall("Garage_E", "E", (gu1, gv0), (gu1, gv1 + OFF))
for W in (Wg_n, Wg_e):
    skin(W, Zh(HB["gar"]), Z_GAR)
    walls.append(W)

# ================================================================== SE pavilion (two storeys on the falling ground)
pu0, pu1, pv0, pv1 = PAV_WALL
Z_PAV = Zh(PAV_ROOF[4])
Wp_s = Wall("Pav_S", "S", (pu0 - OFF, pv0), (pu1 + OFF, pv0))
Wp_e = Wall("Pav_E", "E", (pu1, pv0 - OFF), (pu1, pv1 + OFF))
Wp_n = Wall("Pav_N", "E", (pu1 + OFF, pv1), (pu0 - OFF, pv1))
Wp_w = Wall("Pav_W", "E", (pu0, pv1 + OFF), (pu0, pv0 - OFF))


def lower_window(W, sc, width):
    """lower-storey window where the ground falls away (sill 0.6 m over grade, head 46.95)"""
    zg = _ground_out(W, sc)
    za = max(zg + 0.6, 45.30)
    if 46.95 - za >= 0.6:
        sash(W, sc, width, za, 46.95, shutters=False)


sash(Wp_s, Wp_s.s_of(u=21.40), 1.05, *PUF, shutters=False)
lower_window(Wp_s, Wp_s.s_of(u=21.40), 1.00)
for vc in (-4.60, -1.80):
    sash(Wp_e, Wp_e.s_of(v=vc), 1.05, *PUF, shutters=False)
    lower_window(Wp_e, Wp_e.s_of(v=vc), 1.00)
door(Wp_w, Wp_w.s_of(v=-3.20), 1.00, 47.25, 49.45, fan=0.35)
sash(Wp_w, Wp_w.s_of(v=-1.35), 0.90, *PUF, shutters=False)
for W in (Wp_s, Wp_e, Wp_n, Wp_w):
    skin(W, Zh(HB["pav"]), Z_PAV)
    walls.append(W)

for W in walls:
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")

# ================================================================== N portico (two square piers + two columns, flat)
PO = MB()
pu0_, pu1_, pv0_, pv1_, ph0, ph1 = PORTICO
zp0 = min(gzu(u, pv1_ + 0.8) for u in (pu0_, pu1_)) - 0.25
gbox(PO, pu0_, pu1_, MN + OFF + 0.005, pv1_, zp0, FFL, CONC)                       # floor
for k, (dv, zt) in enumerate(((0.30, FFL - 0.15), (0.60, FFL - 0.30))):           # two steps down to the drive
    if zt > gzu(-8.35, pv1_ + dv) + 0.03:
        gbox(PO, pu0_ + 0.6, pu1_ - 0.6, pv1_ - 0.01, pv1_ + dv, zp0, zt, CONC)
zc0, zc1 = FFL, Zh(ph0)
for uc in (pu0_ + 0.20, pu1_ - 0.20):                                               # square corner piers
    gbox(PO, uc - 0.19, uc + 0.19, pv1_ - 0.40, pv1_ - 0.02, zc0, zc1, WHITE)
    gbox(PO, uc - 0.25, uc + 0.25, pv1_ - 0.46, pv1_ + 0.04, zc0, zc0 + 0.18, WHITE)    # bases
    gbox(PO, uc - 0.25, uc + 0.25, pv1_ - 0.46, pv1_ + 0.04, zc1 - 0.16, zc1, WHITE)    # capitals
    gbox(TRIM, uc - 0.19, uc + 0.19, MN + OFF, MN + OFF + 0.06, zc0, zc1, WHITE)        # wall pilasters
for uc in (-9.20, -7.50):                                                           # round columns by the door
    goct(PO, uc, pv1_ - 0.21, 0.16, zc0 + 0.15, zc1 - 0.15, WHITE, n=12)
    gbox(PO, uc - 0.21, uc + 0.21, pv1_ - 0.42, pv1_ - 0.0, zc0, zc0 + 0.15, WHITE)
    gbox(PO, uc - 0.21, uc + 0.21, pv1_ - 0.42, pv1_ - 0.0, zc1 - 0.15, zc1, WHITE)
# entablature mouldings on the massing slab: architrave + cornice lip
gbox(TRIM, pu0_ - 0.06, pu1_ + 0.06, MN + OFF, pv1_ + 0.06, Zh(ph1) - 0.12, Zh(ph1) - 0.02, WHITE)
goct(TRIM, -8.35, (MN + pv1_) / 2 + 0.1, 0.13, zc1 - 0.45, zc1 - 0.02, DARK)          # hanging lantern
emit(PO, "F_Portico", "FACADE_N")

# ================================================================== roofs: dormer windows, chimney caps, deck curb, skylights
RF = MB()


def roof_n(v):
    return ROOF_E + ROOF_P * (MN - v)


def roof_s(v):
    return ROOF_E + ROOF_P * (v - MREC)


for uc in DORMER_N_U:
    Wd = Wall("DormerN", "N", (uc + DORMER_HW, DORMER_N_FACE), (uc - DORMER_HW, DORMER_N_FACE), WHITE)
    za, zh = Zh(roof_n(DORMER_N_FACE)) + 0.14, Zh(DORMER_EAVE) - 0.22
    a, b = DORMER_HW - 0.45, DORMER_HW + 0.45
    Wd.box(TRIM, a, b, 0.0, 0.01, za, zh, GLASS)
    frame(Wd, a, b, za - GW, zh, cols=3, rows=((za + zh) / 2 - 0.25, (za + zh) / 2 + 0.25))
for uc in DORMER_S_U:
    Wd = Wall("DormerS", "S", (uc - DORMER_HW, DORMER_S_FACE), (uc + DORMER_HW, DORMER_S_FACE), WHITE)
    za, zh = Zh(roof_s(DORMER_S_FACE)) + 0.14, Zh(DORMER_EAVE) - 0.22
    a, b = DORMER_HW - 0.45, DORMER_HW + 0.45
    Wd.box(TRIM, a, b, 0.0, 0.01, za, zh, GLASS)
    frame(Wd, a, b, za - GW, zh, cols=3, rows=((za + zh) / 2 - 0.25, (za + zh) / 2 + 0.25))


def dormer_arch(uc, vf, sgn):
    """thin white arched moulding on the barrel's front edge (sgn = +1 N face, -1 S face): follows the segment from
    spring to crown 0.03 m proud of the barrel cap"""
    hw, hs, hc = DORMER_HW + 0.1, MS_["DORMER_SPRING"], MS_["DORMER_CROWN"]
    r = (hw * hw + (hc - hs) ** 2) / (2 * (hc - hs))
    hcen, a0, n = hc - r, math.asin(hw / r), MS_["DORMER_SEG"]
    v0, v1 = sorted((vf + sgn * 0.1, vf + sgn * 0.13))
    for k in range(n):
        ta, tb = -a0 + 2 * a0 * k / n, -a0 + 2 * a0 * (k + 1) / n
        pa = [(uc + rr * math.sin(ta), Zh(hcen + rr * math.cos(ta))) for rr in (r - 0.09, r + 0.01)]
        pb = [(uc + rr * math.sin(tb), Zh(hcen + rr * math.cos(tb))) for rr in (r - 0.09, r + 0.01)]
        loop = [pa[0], pb[0], pb[1], pa[1]]
        gsolid(TRIM, [(u, v0, z) for u, z in loop], [(u, v1, z) for u, z in loop], WHITE)


for uc in DORMER_N_U:
    dormer_arch(uc, DORMER_N_FACE, 1)
for uc in DORMER_S_U:
    dormer_arch(uc, DORMER_S_FACE, -1)

for name, (u0, u1, v0, v1, ht) in CHIMNEYS.items():                 # corbelled brick caps + cement wash
    zt = Zh(ht)
    if name == "M_Vent_SW":
        gbox(TRIM, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, zt - 0.08, zt + 0.01, CONC)
        continue
    gbox(TRIM, u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, zt - 0.50, zt - 0.30, BRICK)
    gbox(TRIM, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, zt - 0.06, zt + 0.01, CONC)

# deck: low white curb round the membrane (top view) and four fan grilles on the HVAC units
d = (DECK_H - ROOF_E) / ROOF_P
du0, du1, dv0, dv1 = MW + d, ME - d, MREC + d, MN - d
zd = Zh(DECK_H)
for a0, a1, b0, b1 in ((du0, du1, dv0, dv0 + 0.12), (du0, du1, dv1 - 0.12, dv1), (du0, du0 + 0.12, dv0, dv1),
                       (du1 - 0.12, du1, dv0, dv1)):
    gbox(TRIM, a0, a1, b0, b1, zd - 0.02, zd + 0.14, WHITE)
# four free-standing round fan units on the M_Deck_HVAC plinth (Google top view; visual-only, so the lidar-fitted
#   plinth stays the collider / shadow source) and four white roof hatches on the membrane
hu0, hu1, hv0, hv1, hh = MS_["HVAC"]
hr = (hv1 - hv0) / 2
zpl = Zh(MS_["HVAC_PLINTH"])
for k in range(4):
    uc = hu0 + hr + k * (hu1 - hu0 - 2 * hr) / 3
    vc = (hv0 + hv1) / 2
    # casing + rim to h 11.70 (the lidar returns over the units run 11.4-12.0, p50 11.58)
    goct(TRIM, uc, vc, hr * 0.92, zpl - 0.01, Zh(hh) + 0.02, MEMB)                 # casing
    goct(TRIM, uc, vc, hr * 0.98, Zh(hh) + 0.02, Zh(hh) + 0.08, MEMB)              # top rim
    goct(TRIM, uc, vc, hr * 0.75, Zh(hh) + 0.08, Zh(hh) + 0.10, DARK)              # fan grille
for uc, vc in ((-16.0, 0.0), (-2.0, -3.0), (0.0, -1.0), (-12.5, 1.2)):
    gbox(TRIM, uc - 0.45, uc + 0.45, vc - 0.45, vc + 0.45, zd - 0.02, zd + 0.30, WHITE)

# garden-room roof: six raised skylights in two rows of three (Google top view; review defect 3) and a white coping
ru0, ru1, rv0, rv1, rh0, rh1 = CONS_ROOF
zc = Zh(rh1)
for uc in (-11.50, -7.60, -3.70):
    for vc in (-13.80, -10.50):
        gbox(RF, uc - 0.75, uc + 0.75, vc - 0.75, vc + 0.75, zc - 0.02, zc + 0.12, WHITE)
        gbox(RF, uc - 0.65, uc + 0.65, vc - 0.65, vc + 0.65, zc + 0.12, zc + 0.22, GLASS)
for a0, a1, b0, b1 in ((ru0, ru1, rv0, rv0 + 0.15), (ru0, ru0 + 0.15, rv0, MS), (ru1 - 0.15, ru1, rv0, MS)):
    gbox(TRIM, a0, a1, b0, b1, zc - 0.02, zc + 0.10, WHITE)
emit(RF, "F_Roofs", "ROOFS")


# ================================================================== downspouts (W wall: Street View; N: Street View)
def downspout(u, v, z_top):
    zg = gzu(u, v) - 0.10
    gbox(TRIM, u - 0.05, u + 0.05, v - 0.05, v + 0.05, zg, z_top, WHITE)


for v in (-0.90, -7.00):
    downspout(MW - OFF - 0.06, v, Z_CORN)
for u in (-14.75, -1.55):
    downspout(u, MN + OFF + 0.06, Z_CORN)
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
