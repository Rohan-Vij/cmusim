# 415-419 South Craig Street (Sushi Fuku / 417 upper floors / 419 Bank of America ATM; OSM way/172661493):
# facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_417.blend \
#       --python blender/reference/craig_417/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_417_MASSING, no verify / save) and repaints M_Cornice_W white (painted
#    cornice, as in Street View) instead of the placeholder MAT_CorniceGrey;
# 2. rebuilds every other child collection of CRAIG_417 (FACADE_W, FACADE_N, ROOFS, TRIM_DETAIL, ROOF_DETAIL,
#    SIGN_DETAIL); 3. box UVs, 4. lidar check, save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Sep 2026, pano aNRG4N12... on the
# west kerb of S Craig St at G (-6.13, -28.87) (from its lat/lon), 7.53 m from the upper wall:
#   - heading 85 (square to the front), pitch +12, vertical fov 90 (f = 347.5 px on the 695 px screenshot): the whole
#     front. Solved per pixel with the pitch (x = cx + f L / (d cos p + dz sin p)); camera Z 6.8 puts the cornice
#     soffit at Z 17.12 (lidar 17.14), and the 2nd- and 3rd-floor window rows give the same v to +-0.05 m, so the fit
#     holds. The Starbucks-side rusticated pier comes out at v -32.29..-33.71 (massing SPLIT -32.30).
#   - heading 95 (f check: a feature moved 63 px for 10 deg -> f 357), and heading 50 / fov 60 (the north end, the
#     Sushi Fuku front, the 417 doors, the 419 vestibule close up).
#   WEST (S Craig St), s = distance from the N corner = -16.79 - v:
#   ground floor (stone-faced piers, painted cream-grey, rusticated): N corner pier; a red-framed glass door (Sushi
#     Fuku's entrance); the Sushi Fuku window with red SUSHIFUKU letters on the stone band over it; pier; the 417
#     varnished-oak double doors (glazed, dark transom); pier (lamp post in front); the 419 vestibule (oak-framed glass
#     door, "419" on its transom, big glazing, BANK OF AMERICA sign on the entablature); slim pier; a large window
#     (mural decal behind the glass); a single glazed door; the wide pier at the split (Starbucks beyond).
#     Over every bay a band of leaded / stained-glass transom lights (Z 7.55..8.40) under a moulded entablature
#     (fascia Z 8.45..9.45, cornice ledge to 9.90, projecting to u 0.87 = lidar).
#   floors 2-3: white-painted brick; rusticated quoin strips (alternating long / short blocks) at the NW corner and at
#     v -22.03..-22.98 and -25.07..-26.12; five windows per floor (two, one, two), dark sashes in light trim, stone
#     sills; grey recessed panels under the 3rd-floor windows; the projecting cornice (modillions, crown) and the
#     parapet over it (massing).
#   NORTH: plain white-painted party wall above Union Grill (massing face), the corner quoins return onto it.
#   EAST: parapets only, above the Joseph Stern Building roofs: metal copings.
#   ROOF: light membrane, flashing up the parapets, unit louvres / fans, the black stack hood, the black roof hatch.
# Frames: G = building grid (massing.py): u east (away from S Craig St), v north, TH 5.0 deg; Z = world.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_417", "CRAIG_417"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
FRONT, NORTH, SPLIT = MS["FRONT"], MS["NORTH"], MS["SPLIT"]
REAR_S, REAR_J, REAR_N, STEP_S, STEP_N = MS["REAR_S"], MS["REAR_J"], MS["REAR_N"], MS["STEP_S"], MS["STEP_N"]
roof = MS["roof"]                                   # h above H0
Z_BASE, hb = MS["Z_BASE"], MS["hb"]
dem_at = MS["dem_at"]
Z_CORN0, Z_CORN1 = Z(MS["CORN_BOT"]), Z(MS["CORN_TOP"])     # 17.14 / 17.82
CORN_U = MS["CORN_U"]                                        # 0.55
Z_PARA_W = Z(MS["PARA_W_TOP"])                               # 18.68
PARA_W_U1 = MS["PARA_W_U1"]

OFF, GW = 0.12, 0.04                   # upper skin plane / glass plane (w, metres outward of the massing wall)

MASON, MEMB, METAL, MDARK = "MAT_PaintedMasonry", "MAT_RoofMembraneLight", "MAT_MetalGrey", "MAT_MetalDark"
STONE, GLASS, LEAD, DARK = "MAT_CastStone", "MAT_GlassDark", "MAT_GlassLeaded", "MAT_MullionDark"
WHITE, OAK, RED, PANEL = "MAT_TrimWhite", "MAT_DoorOak", "MAT_DoorRed", "MAT_StonePanelGrey"

top = bpy.data.collections[TOP]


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark glazing (shared)
mat(LEAD, (0.44, 0.40, 0.24), 0.25, 0.1, cull=False)     # leaded / stained-glass transoms (amber-olive)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # dark sashes, storefront frames, railings (shared)
mat(WHITE, (0.86, 0.85, 0.81), 0.6)                      # painted cornice, window trim, white sign (shared)
mat(STONE, (0.80, 0.77, 0.69), 0.8)                      # painted stone storefront piers / entablature (shared)
mat(OAK, (0.50, 0.29, 0.14), 0.45)                       # varnished oak doors / door frames
mat(RED, (0.50, 0.08, 0.08), 0.5)                        # Sushi Fuku's red door frame
mat(PANEL, (0.62, 0.62, 0.60), 0.85)                     # grey recessed panels under the 3rd-floor windows
for n in (MASON, MEMB, METAL, MDARK):
    assert n in bpy.data.materials, n                    # from massing.py

# the cornice is painted white like the wall (Street View), not grey sheet metal
_cor = bpy.data.objects["M_Cornice_W"]
_cor.data.materials[0] = bpy.data.materials[WHITE]

# ------------------------------------------------------------------ terrain sampler (REF_terrain, what the sim walks on)
from mathutils.bvhtree import BVHTree

_TER = bpy.data.objects["REF_terrain"]
_TB = BVHTree.FromPolygons([_TER.matrix_world @ v.co for v in _TER.data.vertices],
                           [tuple(p.vertices) for p in _TER.data.polygons])


def ter_xy(x, y):
    h = _TB.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else dem_at(x, y)


# ------------------------------------------------------------------ clean the previous facade pass
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ mesh builder (world coordinates)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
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


DETAIL = "TRIM_DETAIL"


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above.
    Local coordinates (s, w, z): s along a->b, w outward, z world Z."""

    def __init__(s, name, a, b, side):
        s.name, s.side = name, side
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def quad(s, mb, pts, nrm, m):
        mb.face([s.P(*p) for p in pts], s.N(*nrm), m)

    def rect_w(s, mb, a, b, z0, z1, w, m, sign=1):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, sign, 0), m)

    def rect_s(s, mb, sc, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(sc, w0, z0), (sc, w1, z0), (sc, w1, z1), (sc, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, mb, a, b, w0, w1, z, sign, m):
        if b - a > 1e-4 and w1 - w0 > 1e-4:
            s.quad(mb, [(a, w0, z), (b, w0, z), (b, w1, z), (a, w1, z)], (0, 0, sign), m)

    def box(s, mb, a, b, w0, w1, z0, z1, m, sides="FBTDLR"):
        if b - a < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(mb, a, b, z0, z1, w1, m, 1)
        if "B" in sides: s.rect_w(mb, a, b, z0, z1, w0, m, -1)
        if "T" in sides: s.rect_z(mb, a, b, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(mb, a, b, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(mb, a, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(mb, b, w0, w1, z0, z1, 1, m)


# ------------------------------------------------------------------ skin with rectangular holes
def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF):
    """Flat skin at w_out from s0..s1, z0..z1, cut by W.holes (a, b, za, zt, rev, depth); reveals (material rev) run
    back to w = depth (0 = the massing face)."""
    s0 = 0.0 if s0 is None else s0
    s1 = W.L if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt, h[4] or m, h[5]))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, rev, dep in H:
        W.rect_z(W.mb, a, b, dep, w_out, zt, -1, rev)
        W.rect_s(W.mb, a, dep, w_out, za, zt, 1, rev)
        W.rect_s(W.mb, b, dep, w_out, za, zt, -1, rev)
        W.rect_z(W.mb, a, b, dep, w_out, za, 1, rev)


def hole(W, a, b, za, zt, rev=None, depth=0.0):
    W.holes.append((a, b, za, zt, rev, depth))


def frame(W, a, b, za, zt, m=DARK, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=()):
    """window / door frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    W.box(W.db, a, b, w, w + d, za, za + fw, m, "FT")
    W.box(W.db, a, a + fw, w, w + d, za, zt, m, "FR")
    W.box(W.db, b - fw, b, w, w + d, za, zt, m, "FL")
    W.box(W.db, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        W.box(W.db, a + fw, b - fw, w, w + d * 0.8, z - 0.035, z + 0.035, m, "FTD")
    for x in bars_s:
        W.box(W.db, x - 0.035, x + 0.035, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def sign(W, name, a, b, z0, z1, text, m, w0, d=0.03):
    sg = MB()
    W.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


def gprism(mb, poly, z0, z1, m, sides=True, bottom=True):
    """closed prism over a CCW (u, v) polygon; z0 / z1 world Z numbers or f(u, v)"""
    zf = lambda z, u, v: z(u, v) if callable(z) else z
    b = [Vector((*G(u, v), zf(z0, u, v))) for u, v in poly]
    t = [Vector((*G(u, v), zf(z1, u, v))) for u, v in poly]
    mb.face(t, (0, 0, 1), m)
    if bottom:
        mb.face(b[::-1], (0, 0, -1), m)
    if sides:
        cx = sum(p.x for p in b) / len(b)
        cy = sum(p.y for p in b) / len(b)
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            mid = (b[i] + b[j]) / 2
            mb.face([b[i], b[j], t[j], t[i]], (mid.x - cx, mid.y - cy, 0), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m):
    gprism(mb, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, m)


ZR = lambda u, v: Z(roof(u, v))                         # world Z of the roof plane

# ================================================================== WEST: the S Craig St front
W = Wall("W", (FRONT, NORTH), (FRONT, SPLIT), "W")      # s from the N corner, outward = west
L = W.L                                                 # 15.51
sv = lambda v: NORTH - v                                # v -> s on the front


def ground(a, b, w=0.45):
    """highest REF_terrain across s a..b, w out from the massing wall"""
    return max(ter_xy(*W.P(a + (b - a) * k / 6, w, 0.0).xy) for k in range(7))


# ---- ground-floor heights (Street View solved with the pitch; entablature = lidar ledge h 3.5..4.5)
Z_HEAD = 7.40                     # storefront / door-transom head
Z_TR0, Z_TR1 = 7.55, 8.40         # leaded transom band (stone head band 7.40..7.55 under it)
Z_ENT0, Z_ENT1, Z_ENT2 = 8.45, 9.45, 9.90   # entablature fascia bottom / cornice ledge / top
PIER_D, ENT_D, ENT_LEDGE = 0.30, 0.36, 0.53  # pier face / fascia face / cornice ledge (u 0.87, lidar) in w

# ---- ground-floor bays, north to south (v from Street View; s = -16.79 - v)
PIERS = [(0.00, 0.31), (sv(-22.15), sv(-22.95)), (sv(-24.95), sv(-25.80)), (sv(-28.95), sv(-29.20)),
         (sv(-31.95), L)]
POSTS = [(sv(-18.00), sv(-18.12)), (sv(-30.95), sv(-31.10))]          # slim stone posts between door and window
RD_A, RD_B = sv(-17.10), sv(-18.00)      # Sushi Fuku door (red frame)
SF_A, SF_B = sv(-18.12), sv(-22.15)      # Sushi Fuku window
D7_A, D7_B = sv(-22.95), sv(-24.95)      # 417 oak double doors (upper-floor entrance)
V9_A, V9_B = sv(-25.80), sv(-28.95)      # 419 vestibule (ATM)
V9_D = V9_A + 1.00                       # 419 door s V9_A..V9_D, glazing beyond
MW_A, MW_B = sv(-29.20), sv(-30.95)      # mural window
SD_A, SD_B = sv(-31.10), sv(-31.95)      # single glazed door (south)

# --- piers: stone, rusticated (courses 0.36 m, every other block set back 0.025), plinth at the foot
for k, (a, b) in enumerate(PIERS):
    zg = ground(a, b)
    W.box(W.mb, a, b, 0.0, PIER_D + 0.03, Z_BASE, zg + 0.35, STONE, "FTLR")             # plinth
    z = zg + 0.35
    n = 0
    while z < Z_ENT0 - 0.05:
        z1 = min(z + 0.36, Z_ENT0)
        d = PIER_D if n % 2 == 0 else PIER_D - 0.025
        W.box(W.mb, a, b, 0.0, d, z, z1, STONE, "FTLR" if z1 < Z_ENT0 else "FLR")
        z, n = z1, n + 1
for a, b in POSTS:
    W.box(W.mb, a, b, 0.0, 0.20, Z_BASE, Z_TR0, STONE, "FLR")

# --- entablature across the whole front: fascia, cornice ledge (lidar u 0.87), soffit over the recesses
W.box(W.mb, 0.0, L, 0.0, ENT_D, Z_ENT0, Z_ENT1, STONE, "FDLR")
W.box(W.mb, 0.0, L, 0.0, ENT_D + 0.08, Z_ENT1, Z_ENT1 + 0.15, STONE, "FDLR")
W.box(W.mb, 0.0, L, 0.0, ENT_LEDGE, Z_ENT1 + 0.15, Z_ENT2, STONE, "FTDLR")
W.box(W.db, 0.0, L, ENT_D, ENT_D + 0.02, Z_ENT0 + 0.06, Z_ENT0 + 0.10, WHITE, "FTD")    # fascia bead

# --- head band + leaded transom lights over every bay between the piers (and over the posts)
bays = [(PIERS[i][1], PIERS[i + 1][0]) for i in range(len(PIERS) - 1)]
for a, b in bays:
    W.box(W.mb, a, b, 0.0, 0.22, Z_HEAD, Z_TR0, STONE, "FTD")                            # head band
    is417 = abs(a - D7_A) < 0.05
    W.rect_w(W.mb, a, b, Z_TR0, Z_ENT0, GW, GLASS if is417 else LEAD)                    # transom glass
    W.rect_z(W.mb, a, b, GW, ENT_D, Z_ENT0, -1, STONE)                                   # recess soffit
    W.rect_z(W.mb, a, b, GW, 0.22, Z_TR0, 1, STONE)                                      # head band top
    n = max(2, round((b - a) / 0.55))
    frame(W, a, b, Z_TR0, Z_ENT0, fw=0.05, d=0.04, bars_s=[a + (b - a) * k / n for k in range(1, n)])
    if not is417:                                                                        # lead came lines
        for k in range(1, 3):
            zc = Z_TR0 + (Z_ENT0 - Z_TR0) * k / 3
            W.box(W.db, a + 0.05, b - 0.05, GW, GW + 0.015, zc - 0.012, zc + 0.012, DARK, "FTD")

# --- storefront glazing helpers
def threshold(a, b, zs):
    lo = min(ter_xy(*W.P(x, 0.25, 0.0).xy) for x in (a, b))
    W.box(W.mb, a, b, 0.0, 0.22, min(lo, zs) - 0.06, zs, STONE, "FTLR")


def window(a, b, zs, zt, bulk=DARK, mull=()):
    W.rect_w(W.mb, a, b, Z_BASE, zs, GW + 0.06, bulk)                                    # bulkhead (its top is the sill)
    W.box(W.mb, a, b, GW, GW + 0.10, zs - 0.05, zs, DARK, "FT")                          # sill
    W.rect_w(W.mb, a, b, zs, zt, GW, GLASS)
    frame(W, a, b, zs, zt, fw=0.07, bars_s=mull)


Z_RD = round(ground(RD_A, RD_B, 0.30) + 0.02, 3)
Z_D7 = round(ground(D7_A, D7_B, 0.30) + 0.02, 3)
Z_V9 = round(ground(V9_A, V9_D, 0.30) + 0.02, 3)
Z_SD = round(ground(SD_A, SD_B, 0.30) + 0.02, 3)
print("SILLS red", Z_RD, "417", Z_D7, "419", Z_V9, "south door", Z_SD,
      "sidewalk N/S", round(ground(0, 0.3), 3), round(ground(L - 0.3, L), 3))

# Sushi Fuku door: red-framed glass door, transom over
W.rect_w(W.mb, RD_A, RD_B, Z_RD, Z_HEAD - 0.62, GW, GLASS)
W.rect_w(W.mb, RD_A, RD_B, Z_HEAD - 0.62, Z_HEAD, GW, GLASS)
frame(W, RD_A, RD_B, Z_RD, Z_HEAD, m=RED, fw=0.09, d=0.06, bars_z=[Z_HEAD - 0.62])
frame(W, RD_A + 0.09, RD_B - 0.09, Z_RD, Z_HEAD - 0.66, m=RED, fw=0.08, d=0.04, w=GW + 0.01)
W.box(W.db, RD_B - 0.25, RD_B - 0.21, GW + 0.05, GW + 0.11, Z_RD + 0.85, Z_RD + 1.30, METAL, "FTDLR")   # pull
threshold(RD_A, RD_B, Z_RD)

# Sushi Fuku window: two lights (one centre mullion, review) over a low dark bulkhead, stone sign band over the glass
Z_SFS = round(ground(SF_A, SF_B) + 0.50, 2)
Z_SFT = 6.95
window(SF_A, SF_B, Z_SFS, Z_SFT, mull=[(SF_A + SF_B) / 2])
W.box(W.mb, SF_A, SF_B, GW, 0.20, Z_SFT, Z_HEAD, STONE, "FD")                           # sign band
sign(W, "SIGN_1", SF_A + 0.55, SF_B - 0.55, Z_SFT + 0.06, Z_HEAD - 0.06, "SUSHI FUKU", STONE, 0.20, 0.01)

# 417: varnished oak double doors with tall glass panels, dark transom, threshold
Z_D7T = Z_D7 + 2.55
W.rect_w(W.mb, D7_A, D7_B, Z_D7, Z_D7T, GW, OAK)                                         # leaves (collide)
W.rect_w(W.mb, D7_A, D7_B, Z_D7T, Z_HEAD, GW, GLASS)                                     # transom
frame(W, D7_A, D7_B, Z_D7, Z_HEAD, m=OAK, fw=0.12, d=0.06, bars_z=[Z_D7T])
_dm = (D7_A + D7_B) / 2
W.box(W.db, _dm - 0.03, _dm + 0.03, GW, GW + 0.05, Z_D7, Z_D7T, OAK, "FLR")                # meeting stiles
for a, b, px in ((D7_A + 0.12, _dm, _dm - 0.12), (_dm, D7_B - 0.12, _dm + 0.08)):
    W.rect_w(W.db, a + 0.13, b - 0.13, Z_D7 + 0.95, Z_D7T - 0.18, GW + 0.012, GLASS)      # glass panel
    frame(W, a + 0.10, b - 0.10, Z_D7 + 0.92, Z_D7T - 0.15, m=OAK, fw=0.04, d=0.03, w=GW + 0.01)
    W.box(W.db, a + 0.12, b - 0.12, GW, GW + 0.025, Z_D7 + 0.20, Z_D7 + 0.80, OAK, "FTDLR")   # bottom panel
    W.box(W.db, px, px + 0.04, GW + 0.05, GW + 0.11, Z_D7 + 0.85, Z_D7 + 1.35, METAL, "FTDLR")   # pulls
threshold(D7_A, D7_B, Z_D7)

# 419 vestibule: oak-framed glass door (north end), glazing to the south, "419" on the door transom
Z_V9T = Z_V9 + 2.35
W.rect_w(W.mb, V9_A, V9_D, Z_V9, Z_V9T, GW, GLASS)
W.rect_w(W.mb, V9_A, V9_D, Z_V9T, Z_HEAD, GW, GLASS)
frame(W, V9_A, V9_D, Z_V9, Z_HEAD, m=OAK, fw=0.10, d=0.06, bars_z=[Z_V9T])
frame(W, V9_A + 0.10, V9_D - 0.10, Z_V9, Z_V9T - 0.04, m=OAK, fw=0.10, d=0.04, w=GW + 0.01)
W.box(W.db, V9_D - 0.32, V9_D - 0.28, GW + 0.05, GW + 0.11, Z_V9 + 0.80, Z_V9 + 1.60, METAL, "FTDLR")   # long pull
threshold(V9_A, V9_D, Z_V9)
Z_V9S = round(ground(V9_D, V9_B) + 0.35, 2)
window(V9_D, V9_B, Z_V9S, Z_HEAD, bulk=DARK, mull=[(V9_D + V9_B) / 2])                  # black frame (review)
W.box(W.db, V9_D, V9_B, GW, GW + 0.05, Z_V9T - 0.035, Z_V9T + 0.035, DARK, "FTD")         # transom bar
sign(W, "SIGN_3", V9_A + 0.22, V9_D - 0.22, Z_V9T + 0.25, Z_V9T + 0.58, "419", DARK, GW + 0.06, 0.005)
sign(W, "SIGN_2", sv(-26.55), sv(-28.45), 8.95, 9.25, "BANK OF AMERICA", WHITE, ENT_D, 0.03)

# mural window (decal behind the glass) and the single glazed south door
Z_MWS = round(ground(MW_A, MW_B) + 0.55, 2)
window(MW_A, MW_B, Z_MWS, Z_HEAD, bulk=STONE)
Z_SDT = Z_SD + 2.35
W.rect_w(W.mb, SD_A, SD_B, Z_SD, Z_SDT, GW, GLASS)
W.rect_w(W.mb, SD_A, SD_B, Z_SDT, Z_HEAD, GW, GLASS)
frame(W, SD_A, SD_B, Z_SD, Z_HEAD, m=DARK, fw=0.09, d=0.06, bars_z=[Z_SDT])
W.box(W.db, SD_B - 0.20, SD_B - 0.16, GW + 0.05, GW + 0.11, Z_SD + 0.90, Z_SD + 1.20, METAL, "FTDLR")
threshold(SD_A, SD_B, Z_SD)

# ---- floors 2 and 3: windows (v from the heading-85 pano; both rows agree to 0.05 m)
WINS = [(-17.64, -19.25, False), (-20.26, -21.82, False), (-23.22, -24.73, False),
        (-26.82, -28.55, True), (-29.44, -31.13, True)]                 # (v north, v south, centre mullion)
FLOORS = [(10.10, 12.15), (13.65, 15.90)]                               # (sill, head) per floor
TRIM = 0.08
for v0, v1, mull in WINS:
    a, b = sv(v0), sv(v1)
    for fl, (zs, zt) in enumerate(FLOORS):
        ga, gb, gs, gt = a + TRIM, b - TRIM, zs + 0.02, zt - TRIM
        hole(W, ga, gb, gs, gt, rev=WHITE)
        W.rect_w(W.mb, ga, gb, gs, gt, GW, GLASS)
        mr = gs + (gt - gs) * (0.62 if mull else 0.5)                    # meeting rail / transom
        frame(W, ga, gb, gs, gt, fw=0.07, bars_z=[mr], bars_s=[(ga + gb) / 2] if mull else ())
        # light trim surround (head + jambs) proud of the skin, stone sill under it
        W.box(W.db, a, b, OFF, OFF + 0.03, gt, zt, WHITE, "FTDLR")
        W.box(W.db, a, ga, OFF, OFF + 0.03, gs, gt, WHITE, "FLR")
        W.box(W.db, gb, b, OFF, OFF + 0.03, gs, gt, WHITE, "FLR")
        W.box(W.mb, a - 0.06, b + 0.06, 0.0, OFF + 0.07, zs - 0.08, gs, STONE, "FDLR")
        W.rect_z(W.mb, a - 0.06, b + 0.06, OFF, OFF + 0.07, gs, 1, STONE)                # sill top, outside the skin
        if fl == 1:                                                     # grey recessed panel under the window
            pa, pb = a + 0.06, b - 0.06
            hole(W, pa, pb, 12.85, 13.40, rev=MASON, depth=OFF - 0.04)
            W.rect_w(W.mb, pa, pb, 12.85, 13.40, OFF - 0.04, PANEL)

# ---- rusticated quoin strips (alternating long / short blocks, 0.04 proud of the skin, 0.04 joints)
QUOINS = [(0.0, sv(-17.41), "corner"), (sv(-22.03), sv(-22.98), "mid"), (sv(-25.07), sv(-26.12), "mid")]
Q_C, Q_J, Q_INSET = 0.30, 0.04, 0.20
for a, b, kind in QUOINS:
    z, n = Z_ENT2, 0
    while z < Z_CORN0 - 0.1:
        z1 = min(z + Q_C - Q_J, Z_CORN0)
        aa, bb = a, b
        if n % 2:
            bb = b - Q_INSET
            if kind == "mid":
                aa = a + Q_INSET
        W.box(W.mb, aa, bb, OFF, OFF + 0.04, z, z1, MASON, "FTDLR" if kind == "mid" or n % 2 else "FTDR")
        z, n = z + Q_C, n + 1

# ---- skin (painted brick) from the entablature top to the cornice soffit, with its end returns
skin(W, Z_ENT2, Z_CORN0, MASON)
W.rect_s(W.mb, 0.0, 0.0, OFF, Z_ENT2, Z_CORN0, -1, MASON)
W.rect_s(W.mb, L, 0.0, OFF, Z_ENT2, Z_CORN0, 1, MASON)

# ---- cornice detail: bed moulding / frieze band, modillions under the soffit, crown lip, parapet coping
CW = lambda u: FRONT - u                                # grid u -> w on the front
W.box(W.db, 0.0, L, OFF, OFF + 0.10, Z_CORN0 - 0.30, Z_CORN0, WHITE, "FDLR")             # bed moulding
W.box(W.db, 0.0, L, OFF + 0.10, OFF + 0.16, Z_CORN0 - 0.10, Z_CORN0, WHITE, "FDLR")
n_mod = int(L / 0.45)
for k in range(n_mod):
    sc = 0.25 + (L - 0.5) * k / (n_mod - 1)
    W.box(W.db, sc - 0.06, sc + 0.06, OFF + 0.16, CW(CORN_U) - 0.06, Z_CORN0 - 0.20, Z_CORN0, WHITE, "FDLR")
W.box(W.db, 0.0, L, CW(CORN_U), CW(CORN_U) + 0.05, Z_CORN1 - 0.12, Z_CORN1, WHITE, "FTDLR")   # crown lip
W.box(W.db, 0.0, L, CW(CORN_U), CW(CORN_U) + 0.02, Z_CORN0 + 0.18, Z_CORN0 + 0.24, WHITE, "FTD")  # corona bead
emit_wall(W)

CP = MB()
gbox(CP, FRONT - 0.06, PARA_W_U1 + 0.06, SPLIT + 0.005, NORTH - 0.005, Z_PARA_W, Z_PARA_W + 0.06, STONE)
emit(CP, "F_W_coping", "FACADE_W")

# ---- black steel railing at the south door: guards the low landing in front of it (Street View, heading 85)
SL = Wall("W_landing", (FRONT, NORTH), (FRONT, SPLIT), "W")
LA, LB, LW = SD_A - 0.15, L - 0.02, 1.15                 # landing s range, depth out from the wall
_llo = min(ter_xy(*SL.P(x, w, 0.0).xy) for x in (LA, LB) for w in (0.3, LW))
Z_LAND = max(Z_SD - 0.02, _llo + 0.02)
SL.box(SL.mb, LA, LB, 0.0, LW, _llo - 0.10, Z_LAND, STONE, "FTLR")
print("LANDING", round(Z_LAND, 3), "ground lo", round(_llo, 3))
RF = MB()                                                 # posts, rails, N return: collide (review defect 7)
for sc in (LA + 0.03, LB - 0.03):                         # posts
    SL.box(RF, sc - 0.025, sc + 0.025, LW - 0.06, LW - 0.01, Z_LAND, Z_LAND + 1.00, DARK, "FBTLR")
SL.box(RF, LA, LB, LW - 0.06, LW - 0.01, Z_LAND + 0.95, Z_LAND + 1.00, DARK, "FBTDLR")                  # top rail
SL.box(RF, LA, LB, LW - 0.06, LW - 0.01, Z_LAND + 0.12, Z_LAND + 0.16, DARK, "FBTDLR")                  # bottom rail
for k in range(1, int((LB - LA) / 0.12)):
    sc = LA + k * 0.12
    SL.box(SL.db, sc - 0.008, sc + 0.008, LW - 0.04, LW - 0.03, Z_LAND + 0.16, Z_LAND + 0.95, DARK, "FB")  # pickets
SL.box(RF, LA, LA + 0.05, PIER_D, LW, Z_LAND + 0.95, Z_LAND + 1.00, DARK, "FBTDLR")                     # N return
emit(SL.mb, "F_W_landing", "FACADE_W")
emit(RF, "F_W_railing_frame", "FACADE_W")
ob = emit(SL.db, "F_W_railing", DETAIL, collide=False)

# ================================================================== NORTH: the wall above Union Grill
# Review pass (Google 3D oblique from above Union Grill, heading 175) and a Street View check from the east kerb in front
# of 411 looking SE (Sep 2026, reference only): the front third is blank painted brick (a painted mural over the 2nd
# floor, not drawn); over the rear two-thirds the 3rd floor has two single windows, a tall multi-pane window and two
# more singles toward the rear; the 2nd floor has windows partly hidden behind ivy / Union Grill's sign band.
# Positions in grid u from the oblique (+-0.5 m), Z from the front floor bands.
# Wall from the rear (u REAR_N) to the front (u FRONT); outward = north. Every face stays north of v -16.78 (413's south
# wall is v -16.80) and above Z 9.85 (413's coping 9.82, flashing 9.26).
OFF_N, GW_N = 0.10, 0.02
NW = Wall("N", (REAR_N, NORTH), (FRONT, NORTH), "N")
su = lambda u: REAR_N - u                                       # grid u -> s on the north wall
Z_N0 = 9.88
Z_NTOP = Z(MS["PARA_N_TOP"])                                    # 18.06, north parapet top (coping above)
S_ATT = su(PARA_W_U1)                                           # west of this the cornice / front attic take over
N_WINS = [  # (u0, u1, z sill, z head, cols, rows)
    (7.20, 8.30, 13.65, 15.90, 1, 2), (8.70, 9.90, 13.65, 15.90, 1, 2),
    (10.40, 13.50, 13.60, 17.00, 3, 4),                         # tall multi-pane window
    (13.70, 14.90, 13.65, 15.90, 1, 2), (15.40, 16.80, 13.65, 15.90, 1, 2),
    (8.00, 9.00, 10.10, 12.15, 1, 2), (11.00, 12.00, 10.10, 12.15, 1, 2), (15.00, 16.00, 10.10, 12.15, 1, 2),
]
for u0, u1, zs, zt, cols, rows in N_WINS:
    a, b = su(u1), su(u0)
    ga, gb, gs, gt = a + TRIM, b - TRIM, zs + 0.02, zt - TRIM
    hole(NW, ga, gb, gs, gt, rev=WHITE)
    NW.rect_w(NW.mb, ga, gb, gs, gt, GW_N, GLASS)
    bz = [gs + (gt - gs) * k / rows for k in range(1, rows)]
    bs = [ga + (gb - ga) * k / cols for k in range(1, cols)]
    frame(NW, ga, gb, gs, gt, fw=0.07, w=GW_N, bars_z=bz, bars_s=bs)
    NW.box(NW.db, a, b, OFF_N, OFF_N + 0.03, gt, zt, WHITE, "FTDLR")                    # trim head
    NW.box(NW.db, a, ga, OFF_N, OFF_N + 0.03, gs, gt, WHITE, "FLR")                     # trim jambs
    NW.box(NW.db, gb, b, OFF_N, OFF_N + 0.03, gs, gt, WHITE, "FLR")
    NW.box(NW.mb, a - 0.06, b + 0.06, 0.0, OFF_N + 0.07, zs - 0.08, gs, STONE, "FDLR")  # stone sill
    NW.rect_z(NW.mb, a - 0.06, b + 0.06, OFF_N, OFF_N + 0.07, gs, 1, STONE)
# painted-brick skin: rear part up to the north parapet top, the front strip (u FRONT-OFF..PARA_W_U1) up to the cornice
skin(NW, Z_N0, Z_NTOP, MASON, 0.0, S_ATT, w_out=OFF_N)
skin(NW, Z_N0, Z_CORN0, MASON, S_ATT, NW.L + OFF, w_out=OFF_N)
NW.rect_z(NW.mb, 0.0, NW.L + OFF, 0.0, OFF_N, Z_N0, -1, MASON)                              # skin bottom
NW.rect_z(NW.mb, S_ATT, NW.L + OFF, 0.0, OFF_N, Z_CORN0, 1, MASON)                          # front strip top
NW.rect_s(NW.mb, S_ATT, 0.0, OFF_N, Z_CORN0, Z_NTOP, 1, MASON)                              # step at the attic
NW.rect_s(NW.mb, 0.0, 0.0, OFF_N, Z_N0, Z_NTOP, -1, MASON)                                  # rear end
NW.rect_s(NW.mb, NW.L + OFF, 0.0, OFF_N, Z_N0, Z_CORN0, 1, MASON)                           # front end (u 1.28)
emit_wall(NW)

# the NW corner quoins return onto the north wall (only above Union Grill's band), 0.04 proud of the north skin
NQ = MB()
z, n = Z_ENT2, 0
while z < Z_CORN0 - 0.1:
    z1 = min(z + Q_C - Q_J, Z_CORN0)
    ul = FRONT + (0.55 if n % 2 == 0 else 0.35)
    gbox(NQ, FRONT - OFF - 0.04, ul, NORTH - 0.01, NORTH + OFF_N + 0.04, z, z1, MASON)
    z, n = z + Q_C, n + 1
emit(NQ, "F_N_quoins", "FACADE_N")

# ================================================================== ROOFS: copings, flashing, hatch
RM = MB()
PN_TOP = Z(MS["PARA_N_TOP"])
gbox(RM, PARA_W_U1 - 0.08, REAR_N + 0.04, MS["PARA_N_V0"] - 0.04, NORTH + OFF_N + 0.03, PN_TOP, PN_TOP + 0.05, METAL)
for (a0, a1, b0, b1, ptop) in MS["PARA_E"]:
    gbox(RM, a0 - 0.04, a1 + 0.04, b0 - 0.005, b1 + 0.005, Z(ptop), Z(ptop) + 0.05, METAL)
# base flashing turned up the inside of the parapets
FL_W, FL_H = 0.15, 0.30
uin = PARA_W_U1
gprism(RM, [(uin, SPLIT + 0.01), (REAR_S - 0.60, SPLIT + 0.01), (REAR_S - 0.60, SPLIT + FL_W), (uin, SPLIT + FL_W)],
       lambda u, v: ZR(u, v) - 0.03, lambda u, v: ZR(u, v) + FL_H, METAL)
gprism(RM, [(uin, SPLIT + 0.01), (uin + FL_W, SPLIT + 0.01), (uin + FL_W, MS["PARA_N_V0"]),
            (uin, MS["PARA_N_V0"])], lambda u, v: ZR(u, v) - 0.03, lambda u, v: ZR(u, v) + FL_H, METAL)
emit(RM, "F_Roofs", "ROOFS")
# black sloped skylight (review: the lidar no-return hole u 4.0..6.5, v -26.0..-25.0 = dark glass; Google 3D shows a
# black sloped object). 0.25 m at the north edge rising to 0.70 m at the south edge (height is an estimate).
HU0, HU1, HV0, HV1 = 4.0, 6.5, -26.0, -25.0
H_N, H_S = 0.25, 0.70
_zr0 = ZR((HU0 + HU1) / 2, (HV0 + HV1) / 2)
hz = lambda u, v: _zr0 + H_N + (H_S - H_N) * (HV1 - v) / (HV1 - HV0)
HT = MB()
gprism(HT, [(HU0, HV0), (HU1, HV0), (HU1, HV1), (HU0, HV1)], lambda u, v: ZR(u, v) - 0.05, hz, MDARK)
emit(HT, "F_Roof_hatch", "ROOFS")
# glazing on the slope + frame bars (detail)
HG = MB()
_n = Vector((0, 0, 1))
_eps = 0.012
def _hp(u, v):
    return Vector((*G(u, v), hz(u, v) + _eps))
gl = [_hp(HU0 + 0.08, HV0 + 0.08), _hp(HU1 - 0.08, HV0 + 0.08), _hp(HU1 - 0.08, HV1 - 0.08), _hp(HU0 + 0.08, HV1 - 0.08)]
HG.face(gl, (0, 0, 1), GLASS)
for k in range(1, 4):                                          # three glazing bars across the slope
    uu = HU0 + (HU1 - HU0) * k / 4
    gprism(HG, [(uu - 0.03, HV0 + 0.05), (uu + 0.03, HV0 + 0.05), (uu + 0.03, HV1 - 0.05), (uu - 0.03, HV1 - 0.05)],
           lambda u, v: hz(u, v), lambda u, v: hz(u, v) + 0.04, MDARK, bottom=False)
emit(HG, "F_Roof_hatch_glass", "ROOF_DETAIL", collide=False)

# ------------------------------------------------------------------ roof detail: unit louvres, fans, stack hood
RD = MB()
WEST = Vector((*G(-1, 0), 0)) - Vector((*G(0, 0), 0))
for nm, u0, u1, v0, v1, dh in MS["UNITS"]:
    if nm in ("M_RoofRaise", "M_Vent_1"):
        continue
    zt = Z(roof((u0 + u1) / 2, (v0 + v1) / 2) + dh)
    zb = ZR(u0, (v0 + v1) / 2)
    P0, P1 = Vector((*G(u0 - 0.012, v0 + 0.12), 0)), Vector((*G(u0 - 0.012, v1 - 0.12), 0))
    if zt - zb > 0.6:                                   # louvre panel on the W face
        RD.face([P0 + Vector((0, 0, zb + 0.18)), P1 + Vector((0, 0, zb + 0.18)), P1 + Vector((0, 0, zt - 0.18)),
                 P0 + Vector((0, 0, zt - 0.18))], WEST, DARK)
    fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
    rr = min(u1 - u0, v1 - v0) * 0.28
    gbox(RD, fu - rr, fu + rr, fv - rr, fv + rr, zt, zt + 0.04, DARK)
nm, a0, a1, b0, b1, stop = MS["STACK"]
gbox(RD, a0 - 0.08, a1 + 0.08, b0 - 0.08, b1 + 0.08, Z(stop) - 0.25, Z(stop) - 0.17, METAL)   # hood band (grey)
emit(RD, "F_Roof_detail", "ROOF_DETAIL", collide=False)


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
mats_used = set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        mats_used |= {m.name for m in o.data.materials if m}
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats_used), sorted(mats_used))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
