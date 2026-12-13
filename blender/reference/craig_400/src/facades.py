# 400 S. Craig St. (OSM way/121054817, "BAO (CMU)", a Taiwanese restaurant; private retail, NOT a CMU building):
# facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_400.blend \
#       --python blender/reference/craig_400/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_400_MASSING, no verify / save) and opens the corner porch: the closed
#    placeholder M_Porch becomes a roof slab M_PorchRoof (still massing, so it stays the shadow source) over an open
#    porch with a landing, four steps up from the S Craig St sidewalk and a wooden railing;
# 2. rebuilds every other child collection of CRAIG_400 (FACADE_E/N/W/S, ROOFS, TRIM_DETAIL, RAIL_DETAIL,
#    SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
# Every wall gets a skin OFF proud of its massing face with recessed openings, so the massing stays the shadow /
# collider core and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026 from 319 S Craig (frontal, heading 265-280, fov 45 and 30) and from the NE corner of
#   Craig / Filmore (heading 235: the porch, steps, railing and sign); Street View Nov 2024 from Filmore St at
#   u 28.7 (heading 200: porch from the north, the first N windows), at u 15.5 (heading 175, frontal N face, and
#   222) and at u -4.6 (heading 150: the NW notch, the back doors, the annex and the lot fence).
#   Positions on the S Craig front come from a camera fit to the two front corners (f = 839 px at fov 45, the
#   coping-to-sidewalk height gives the distance) and agree with the lidar awning returns (u 29.6-30.3, h 2.4-2.9).
#   - EAST (S Craig St): red brick, one storey. Two plate-glass shop windows (dark bronze frames, brick rowlock sills)
#     under the first two of three red awnings ("Dim Sum", "BoBa Tea", "Taiwanese Dishes"); the third bay is blind
#     brick with a board of flyers. A light cast-stone band runs over the awnings, a light coping on the parapet.
#   - NE corner porch: lower flat roof with a white fascia, a white box sign "芋见 BAO" over a white band
#     "HANDMADE HEALTHY FOOD / 4126877777" on the S Craig side; four brown wooden steps up from S Craig to a landing;
#     brown wooden railing with a board skirt on the Filmore side; the canopy is cantilevered (no corner post). The back
#     wall (W) is grey ledgestone veneer with a framed menu; the glazed entry door + sidelight is in the S wall.
#   - NORTH (Filmore St): red brick, seven tall windows on a 2.95 m module with a side door in the fifth bay from the
#     east (one brick step), the cast-stone head band continuous over them and a second stone band at mid-height.
#   - NW notch + west: tan concrete block. The notch W face has the black accessible back door and a small window
#     with a gooseneck lamp; the notch S face has a green steel service door; conduit runs under the coping.
#   - West annex: white panelled service box. South: party wall (plain brick above the neighbour), massing only.
# Frames: G = building grid (massing.py): u east (toward S Craig St), v north (toward Filmore St), TH 4.875 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_400", "CRAIG_400"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
E_, W_, S_, N_ = MS["E_FACE"], MS["W_FACE"], MS["S_FACE"], MS["N_FACE"]
NU, NV = MS["NOTCH_U"], MS["NOTCH_V"]
CU, CV = MS["CUT_U"], MS["CUT_V"]
Z_BASE = MS["Z_BASE"]
Z_COPE = Z(MS["COPING"])                            # 11.30 parapet coping
Z_ROOF = Z(MS["ROOF"])                              # 10.87 main roof
PARA, PARA_E = MS["PARA"], MS["PARA_E"]
Z_ANNEX = Z(MS["ANNEX_TOP"])                        # 9.68
ANNEX_POLY = MS["ANNEX_POLY"]

OFF, GW = 0.12, 0.02                   # skin / glass plane (w, metres outward of the massing wall)
BL = 0.006                             # posters / menus plane, just behind the glass

BRICK, MEMB, METAL, WHITE = "MAT_BrickRed", "MAT_RoofMembraneLight", "MAT_MetalGrey", "MAT_PaintWhite"
GLASS, DARK, STONE, BLOCK = "MAT_GlassDark", "MAT_MullionDark", "MAT_CastStone", "MAT_SplitFaceBlock"
AWN, WOOD, LEDGE, GREEN = "MAT_AwningRed", "MAT_WoodRedBrown", "MAT_StonePanelGrey", "MAT_DoorGreen"
WOODDOOR = "MAT_WoodDarkBrown"

# ------------------------------------------------------------------ levels (DEM, NOTES.md)
Z_WALK_E = 6.18          # S Craig sidewalk at the porch steps (DEM 6.15-6.20 at u 30, v 9-11)
Z_LAND = 6.88            # porch landing = floor (4 risers of 0.175 from Z_WALK_E)
Z_SOFFIT = Z(MS["CANOPY"][4])                       # 9.60 porch soffit (= the Filmore overhang's underside)
Z_PROOF = Z(MS["PORCH_TOP"])                        # 9.90 porch roof
Z_FLOOR = 6.95           # floor at the back doors (the lot is 6.95-7.00 at the notch)

top = bpy.data.collections[TOP]
mcoll = bpy.data.collections[TOP + "_MASSING"]

# ------------------------------------------------------------------ 1. open the corner porch (massing)
old = bpy.data.objects.get("M_Porch")
if old is not None:
    me = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
# roof slab over the porch, soffit level with the Filmore overhang; the S Craig edge sits under M_PorchFascia
MS["box"]("M_PorchRoof", CU, MS["FASCIA"][0], CV, N_, Z_SOFFIT - H0, Z_PROOF - H0, [WHITE, MEMB], top_mat=1)

# ------------------------------------------------------------------ 2. clean the previous facade pass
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark shop glazing (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # dark bronze frames, black doors, post, lamp (shared)
mat(STONE, (0.80, 0.77, 0.69), 0.8)                      # light cast-stone band + coping (shared)
mat(BLOCK, (0.56, 0.47, 0.38), 0.95)                     # tan-brown concrete block, NW notch + west wall
mat(AWN, (0.50, 0.09, 0.09), 0.8)                        # red fabric awnings (shared)
mat(WOOD, (0.36, 0.17, 0.10), 0.8)                       # brown-stained porch steps, railing, skirt (shared)
mat(LEDGE, (0.66, 0.64, 0.60), 0.85)                     # light grey ledgestone veneer, porch back wall (shared)
mat(GREEN, (0.12, 0.24, 0.19), 0.5)                      # green steel service door (shared)
mat(WOODDOOR, (0.20, 0.11, 0.07), 0.7)                   # dark-brown stained wood door frame (porch entry door)
for n in (BRICK, MEMB, METAL, WHITE):
    assert n in bpy.data.materials, n                    # from massing.py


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
        s.a, s.b = a, b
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
def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF, caps=""):
    """Flat skin at w_out from s0..s1 (default -OFF..L+OFF), z0..z1, cut by W.holes (a, b, za, zt, nobot);
    reveals run back to the massing face (w 0). caps "L"/"R" close the skin's ends (back to w 0)."""
    s0 = -OFF if s0 is None else s0
    s1 = W.L + OFF if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt, h[4]))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, nobot in H:
        W.rect_z(W.mb, a, b, 0.0, w_out, zt, -1, m)
        W.rect_s(W.mb, a, 0.0, w_out, za, zt, 1, m)
        W.rect_s(W.mb, b, 0.0, w_out, za, zt, -1, m)
        if not nobot:
            W.rect_z(W.mb, a, b, 0.0, w_out, za, 1, m)
    if "L" in caps:
        W.rect_s(W.mb, s0, 0.0, w_out, z0, z1, -1, m)
    if "R" in caps:
        W.rect_s(W.mb, s1, 0.0, w_out, z0, z1, 1, m)
    W.rect_z(W.mb, s0, s1, 0.0, w_out, z1, 1, m)          # skin top (under the coping)


def hole(W, a, b, za, zt, nobot=False):
    W.holes.append((a, b, za, zt, nobot))


def frame(W, a, b, za, zt, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=(), m=DARK):
    """window / door frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    W.box(W.db, a, b, w, w + d, za, za + fw, m, "FT")
    W.box(W.db, a, a + fw, w, w + d, za, zt, m, "FR")
    W.box(W.db, b - fw, b, w, w + d, za, zt, m, "FL")
    W.box(W.db, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        W.box(W.db, a + fw, b - fw, w, w + d * 0.8, z - 0.03, z + 0.03, m, "FTD")
    for x in bars_s:
        W.box(W.db, x - 0.03, x + 0.03, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def window(W, a, b, za, zt, bars_s=(), bars_z=(), rowlock=True, fw=0.06):
    """punched window a..b: hole through the skin, dark glass at GW, dark frame, brick rowlock sill"""
    hole(W, a, b, za, zt)
    W.rect_w(W.mb, a, b, za, zt, GW, GLASS)
    frame(W, a, b, za, zt, fw=fw, bars_s=bars_s, bars_z=bars_z)
    if rowlock:
        W.box(W.db, a - 0.06, b + 0.06, GW + 0.01, OFF + 0.05, za - 0.11, za + 0.01, BRICK, "FTLR")


def door(W, a, b, zs, zt, leaf_top, m_leaf=GLASS, w_leaf=0.04, transom=True, push=True, m_frame=DARK):
    """door opening a..b from sill zs to head zt: leaf (glass in a dark frame, or a solid leaf) to leaf_top,
    transom glass above, a threshold; the opening is open at the bottom (nobot) so the floor runs in"""
    hole(W, a, b, zs, zt, nobot=True)
    if m_leaf == GLASS:
        W.rect_w(W.mb, a, b, zs, leaf_top, w_leaf, GLASS)
        frame(W, a, b, zs, leaf_top, fw=0.08, w=w_leaf, m=m_frame)
        if push:
            W.box(W.db, a + 0.15, b - 0.15, w_leaf + 0.06, w_leaf + 0.09, zs + 0.98, zs + 1.03, DARK, "FTD")
    else:
        W.rect_w(W.mb, a, b, zs, leaf_top, w_leaf, m_leaf)
        W.box(W.db, a + 0.04, a + 0.08, w_leaf, w_leaf + 0.07, zs + 0.95, zs + 1.08, DARK, "FTDLR")   # handle
    if transom and zt - leaf_top > 0.05:
        W.rect_w(W.mb, a, b, leaf_top, zt, GW, GLASS)
        frame(W, a, b, leaf_top - 0.04, zt, fw=0.06)
    # threshold (full reveal), its front 0.01 proud of the skin so it doesn't z-fight the wall below the opening
    W.box(W.mb, a, b, 0.0, OFF + 0.01, zs - 0.06, zs + 0.01, DARK, "FTLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def sign(W, name, a, b, z0, z1, text, m=WHITE, w0=OFF, d=0.03):
    sg = MB()
    W.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="TDNESW"):
    P = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
    b = [Vector((x, y, z0)) for x, y in P]
    t = [Vector((x, y, z1)) for x, y in P]
    if "T" in sides:
        mb.face(t, (0, 0, 1), m)
    if "D" in sides:
        mb.face(b[::-1], (0, 0, -1), m)
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        j = (i + 1) % 4
        c = (b[i] + b[j]) / 2 - (b[0] + b[2]) / 2
        mb.face([b[i], b[j], t[j], t[i]], c, m)


# ================================================================== EAST: the S Craig St front (red brick)
# s = v - S_ (from the south party-wall corner). Sidewalk (DEM 0.5 m out): 5.81 at the S corner, 5.88 at v 1,
#   6.00 at v 5, 6.12 at v 8, 6.18 at the porch.
E = Wall("E", (E_, S_), (E_, CV), "E")
se = lambda v: v - S_
WIN_E = [(0.45, 2.40), (3.30, 5.25)]            # shop windows (v), under awnings 1 and 2
WIN_EZ = (6.58, 9.35)                           # glass bottom (pano: 0.6-0.7 m over the sidewalk), head under the band
AWNINGS = [(0.33, 2.52, "Dim Sum"), (3.18, 5.62, "BoBa Tea"), (6.15, 8.60, "Taiwanese Dishes")]
AW_TOP, AW_LOW, AW_VAL, AW_P = 9.52, 8.74, 8.56, 0.72    # awning: top at the wall, slope foot, valance, projection
BAND_E = (0.20, 9.58, 9.76)                     # cast-stone band: from v 0.20 to the porch, z0..z1

for v0, v1 in WIN_E:
    window(E, se(v0), se(v1), *WIN_EZ, fw=0.07)
# menu boards / posters behind the glass (white menu board in the north window, posters low in the south one)
E.rect_w(E.db, se(3.45), se(4.95), 6.72, 8.20, BL, WHITE)
E.rect_w(E.db, se(0.65), se(2.20), 6.70, 7.30, BL, WHITE)
skin(E, Z_BASE, Z_COPE, BRICK, s0=0.0, s1=E.L, caps="LR")
# cast-stone band over the storefronts
E.box(E.mb, se(BAND_E[0]), E.L, OFF, OFF + 0.04, BAND_E[1], BAND_E[2], STONE, "FTDL")
# flyer board on the blind third bay
E.box(E.db, se(6.85), se(7.75), OFF, OFF + 0.015, 7.05, 8.25, WHITE, "FTDLR")
emit_wall(E)

# awnings: sloped red fabric from the wall to the foot, a straight valance, closed cheeks, the frame open below
AW = MB()
for k, (v0, v1, txt) in enumerate(AWNINGS):
    a, b = se(v0), se(v1)
    w0, w1 = OFF, OFF + AW_P
    dn = (AW_TOP - AW_LOW, AW_P)                                           # slope normal in (w, z)
    E.quad(AW, [(a, w0, AW_TOP), (b, w0, AW_TOP), (b, w1, AW_LOW), (a, w1, AW_LOW)], (0, dn[0], dn[1]), AWN)
    E.quad(AW, [(a, w0, AW_TOP), (b, w0, AW_TOP), (b, w1, AW_LOW), (a, w1, AW_LOW)], (0, -dn[0], -dn[1]), AWN)
    E.rect_w(AW, a, b, AW_VAL, AW_LOW, w1, AWN, 1)
    E.rect_w(AW, a, b, AW_VAL, AW_LOW, w1 - 0.005, AWN, -1)
    E.rect_z(AW, a, b, w1 - 0.005, w1, AW_VAL, -1, AWN)
    for sc, sg in ((a, -1), (b, 1)):
        E.quad(AW, [(sc, w0, AW_TOP), (sc, w1, AW_LOW), (sc, w1, AW_VAL), (sc, w0, AW_LOW + 0.1)], (sg, 0, 0), AWN)
        E.quad(AW, [(sc, w0, AW_TOP), (sc, w1, AW_LOW), (sc, w1, AW_VAL), (sc, w0, AW_LOW + 0.1)], (-sg, 0, 0), AWN)
    # lettering on the lower half of the slope: a thin panel 0.01 above the fabric (white letters on red)
    sgm = MB()
    t0, t1 = 0.42, 0.92                                                    # fraction down the slope
    L_ = math.hypot(AW_P, AW_TOP - AW_LOW)
    nw, nz = dn[0] / L_, dn[1] / L_                                        # unit normal (w, z)
    pa = (w0 + AW_P * t0, AW_TOP - (AW_TOP - AW_LOW) * t0)
    pb = (w0 + AW_P * t1, AW_TOP - (AW_TOP - AW_LOW) * t1)
    lo, hi = 0.004, 0.012
    pts = lambda p, o: (p[0] + nw * o, p[1] + nz * o)
    A0, A1, B0, B1 = pts(pa, lo), pts(pa, hi), pts(pb, lo), pts(pb, hi)
    m0, m1 = a + 0.12, b - 0.12
    E.quad(sgm, [(m0, A1[0], A1[1]), (m1, A1[0], A1[1]), (m1, B1[0], B1[1]), (m0, B1[0], B1[1])], (0, nw, nz), AWN)
    E.quad(sgm, [(m0, A0[0], A0[1]), (m1, A0[0], A0[1]), (m1, B0[0], B0[1]), (m0, B0[0], B0[1])], (0, -nw, -nz), AWN)
    for sc, sg in ((m0, -1), (m1, 1)):
        E.quad(sgm, [(sc, A0[0], A0[1]), (sc, A1[0], A1[1]), (sc, B1[0], B1[1]), (sc, B0[0], B0[1])], (sg, 0, 0), AWN)
    E.quad(sgm, [(m0, A0[0], A0[1]), (m1, A0[0], A0[1]), (m1, A1[0], A1[1]), (m0, A1[0], A1[1])], (0, -nz, nw), AWN)
    E.quad(sgm, [(m0, B0[0], B0[1]), (m1, B0[0], B0[1]), (m1, B1[0], B1[1]), (m0, B1[0], B1[1])], (0, nz, -nw), AWN)
    ob = emit(sgm, f"SIGN_{3 + k}", "SIGN_DETAIL", collide=False)
    ob["text"] = txt
emit(AW, "F_E_awnings", "FACADE_E")

# ================================================================== NE CORNER PORCH
# Landing (floor level) u CU..28.60, v CV..N_, plus the skirt block east of the steps (v 10.95..N_, to u 29.45).
# Steps: 4 risers of 0.175 up from the S Craig sidewalk, treads 0.30, v CV..10.95. Board skirt = the landing's sides.
ST_V1 = 10.95
RISERS = [29.50, 29.20, 28.90, 28.60]          # riser lines (u), lowest first
TREAD = [Z_WALK_E + 0.175 * (k + 1) for k in range(4)]   # 6.355 .. 6.88
TREAD[-1] = Z_LAND
PO = MB()
gbox(PO, CU, RISERS[-1], CV, N_, Z_BASE, Z_LAND, WOOD, "TNES")                         # landing
gbox(PO, RISERS[-1], 29.45, ST_V1, N_, Z_BASE, Z_LAND, WOOD, "TNES")                    # skirt block E of the stair
for k in range(3):                                                                       # the three lower steps
    gbox(PO, RISERS[k + 1], RISERS[k], CV, ST_V1, Z_BASE, TREAD[k], WOOD, "TE")
emit(PO, "F_Porch_landing_steps", "FACADE_E")
# tread nosings (lighter wood edge) as detail
PD = MB()
for k in range(3):
    gbox(PD, RISERS[k + 1], RISERS[k] + 0.02, CV + 0.02, ST_V1 - 0.02, TREAD[k] - 0.002, TREAD[k] + 0.012, WOOD, "TE")

# railing: posts, top + bottom rails and balusters on the Filmore side (v ~ N_) and the east skirt (u ~ 29.42)
RT, RB = Z_LAND + 1.00, Z_LAND + 0.10
POSTS_N = [CU + 0.10, 27.60, 28.55, 29.40]
for u in POSTS_N:
    gbox(PD, u - 0.05, u + 0.05, N_ - 0.10, N_, Z_LAND - 0.02, RT + 0.08, WOOD)
for v in (ST_V1 + 0.05, 11.45):
    gbox(PD, 29.35, 29.45, v - 0.05, v + 0.05, Z_LAND - 0.02, RT + 0.08, WOOD)
gbox(PD, CU + 0.05, 29.45, N_ - 0.09, N_ - 0.01, RT - 0.06, RT, WOOD)                   # N top rail
gbox(PD, CU + 0.05, 29.45, N_ - 0.08, N_ - 0.02, RB - 0.03, RB + 0.03, WOOD, "TDN")      # N bottom rail
gbox(PD, 29.36, 29.44, ST_V1, N_ - 0.09, RT - 0.06, RT, WOOD)                           # E top rail
gbox(PD, 29.37, 29.43, ST_V1, N_ - 0.09, RB - 0.03, RB + 0.03, WOOD, "TDE")              # E bottom rail
u = CU + 0.25
while u < 29.30:
    if all(abs(u - p) > 0.09 for p in POSTS_N):
        gbox(PD, u - 0.02, u + 0.02, N_ - 0.07, N_ - 0.03, RB + 0.03, RT - 0.06, WOOD, "NESW")
    u += 0.13
v = ST_V1 + 0.18
while v < N_ - 0.15:
    if abs(v - 11.45) > 0.09:
        gbox(PD, 29.38, 29.42, v - 0.02, v + 0.02, RB + 0.03, RT - 0.06, WOOD, "NESW")
    v += 0.13
emit(PD, "F_Porch_railing", "RAIL_DETAIL", collide=False)

# (review fix: no post under the canopy corner. Street View Sep 2026 shows the canopy cantilevered; the nearby poles
#  are sign poles on the curbs, which belong to the landscape spec.)

# porch S wall (v = CV, faces north into the porch): brick, glazed entry door + sidelight at its west end
PS = Wall("PS", (E_, CV), (CU, CV), "E")
sps = lambda u: E_ - u
DOOR_P = (26.80, 27.80)                        # entry door (u)
SIDE_P = (27.86, 28.46)                        # sidelight (u)
door(PS, sps(DOOR_P[1]), sps(DOOR_P[0]), Z_LAND, 9.32, Z_LAND + 2.15, m_frame=WOODDOOR)   # dark-brown wood-framed glazed door
window(PS, sps(SIDE_P[1]), sps(SIDE_P[0]), Z_LAND + 0.25, 9.32, bars_z=[Z_LAND + 2.15], rowlock=False)
PS.rect_w(PS.db, sps(SIDE_P[1]) + 0.08, sps(SIDE_P[0]) - 0.08, Z_LAND + 0.5, Z_LAND + 1.6, BL, WHITE)   # menu
skin(PS, Z_BASE, Z_SOFFIT, BRICK, s0=-OFF, s1=PS.L - OFF)
emit_wall(PS)
# porch W wall (u = CU, faces east): grey ledgestone veneer with a framed menu
PW = Wall("PW", (CU, CV), (CU, N_), "E")
spw = lambda v: v - CV
skin(PW, Z_LAND, Z_SOFFIT, LEDGE, s0=OFF, s1=PW.L)
PW.box(PW.db, spw(10.10), spw(11.10), OFF, OFF + 0.05, Z_LAND + 0.95, Z_LAND + 2.25, DARK, "FTDLR")
PW.box(PW.db, spw(10.16), spw(11.04), OFF + 0.05, OFF + 0.055, Z_LAND + 1.01, Z_LAND + 2.19, WHITE, "F")
# downlight in the soffit
PW.box(PW.db, spw(10.45), spw(10.75), 1.15, 1.45, Z_SOFFIT - 0.03, Z_SOFFIT, WHITE, "DLRFB")
emit_wall(PW)

# sign assembly on the S Craig face of the porch (M_PorchFascia, u 29.15..29.75, v CV..12.50, Z 9.20..10.75):
#   a white box sign "芋见 BAO" (dark plum letters) over a white band "HANDMADE HEALTHY FOOD / 4126877777",
#   a dark reveal between them. Wording read off the Sep 2026 panos (and the OSM phone +1-412-687-7777).
FX0, FX1, FV0, FV1, FZ0, FZ1 = MS["FASCIA"]
FW = Wall("FAS", (FX1, FV0), (FX1, FV1), "E")
sign(FW, "SIGN_1", 0.12, FW.L - 0.12, Z(FZ0) + 0.66, Z(FZ1) - 0.06, "芋见 BAO", w0=0.0, d=0.03)
sign(FW, "SIGN_2", 0.12, FW.L - 0.12, Z(FZ0) + 0.08, Z(FZ0) + 0.54, "HANDMADE HEALTHY FOOD\n^4126877777",
     w0=0.0, d=0.02)
FD_ = MB()
FW.box(FD_, 0.0, FW.L, 0.0, 0.02, Z(FZ0) + 0.57, Z(FZ0) + 0.63, DARK, "FTD")
emit(FD_, "F_FAS_detail", DETAIL, collide=False)

# ================================================================== NORTH: Filmore St (red brick)
# s = CU - u (from the porch corner west). Sidewalk (DEM 0.5 m out): 6.36 at u 27, 6.46 at u 21, 6.63 at u 12,
#   6.78 at u 6, 6.84 at u 1.5. Windows on a 2.95 m module (frontal pano at u 15.5, 74 px/m).
Nw = Wall("N", (CU, N_), (NU, N_), "N")
sn = lambda u: CU - u
N_WIN = [24.35, 21.40, 18.45, 15.50, 9.60, 6.65, 3.70]   # window centres (u)
N_DOOR = (12.00, 13.10)                                   # side door (u)
N_WZ = (7.25, 9.60)                                       # window glass bottom / head (= band bottom)
BAND_N = (9.60, 9.78)                                     # head band (continuous)
MID_N = (8.30, 8.42)                                      # mid band (between the openings)
Z_DOOR_N = 6.85                                           # side-door sill (one brick step from 6.63)
for uc in N_WIN:
    window(Nw, sn(uc + 0.65), sn(uc - 0.65), *N_WZ, fw=0.07)
door(Nw, sn(N_DOOR[1]), sn(N_DOOR[0]), Z_DOOR_N, N_WZ[1], Z_DOOR_N + 2.13)
skin(Nw, Z_BASE, Z_COPE, BRICK, s0=-OFF, s1=Nw.L + OFF)
Nw.box(Nw.mb, -OFF, Nw.L + OFF, OFF, OFF + 0.04, *BAND_N, STONE, "FTDLR")
# mid band between openings
opens = sorted([(sn(uc + 0.65) - 0.06, sn(uc - 0.65) + 0.06) for uc in N_WIN] +
               [(sn(N_DOOR[1]) - 0.02, sn(N_DOOR[0]) + 0.02)])
x = -OFF
for a, b in opens + [(Nw.L + OFF, Nw.L + OFF)]:
    Nw.box(Nw.mb, x, a, OFF, OFF + 0.03, *MID_N, STONE, "FTDLR")
    x = b
# brick step at the side door (from the sidewalk to the sill)
Nw.box(Nw.mb, sn(N_DOOR[1]) - 0.10, sn(N_DOOR[0]) + 0.10, OFF, OFF + 0.42, Z_BASE, Z_DOOR_N - 0.01, BRICK, "FTLR")
emit_wall(Nw)

# ================================================================== NW NOTCH + WEST (tan concrete block)
# Lot grade 6.95-7.00 (DEM). Notch W face (u = NU, faces the lot): black accessible back door + small window with a
#   gooseneck lamp. Notch S face (v = NV, faces north into the notch yard): green steel service door.
NWf = Wall("NW", (NU, N_), (NU, NV), "W")
snw = lambda v: N_ - v
Z_BACK = 6.99
door(NWf, snw(11.25), snw(10.30), Z_BACK, Z_BACK + 2.13, Z_BACK + 2.13, m_leaf=DARK, transom=False)
window(NWf, snw(9.60), snw(8.60), 8.50, 9.55, rowlock=False)
NWf.box(NWf.db, snw(9.66), snw(8.54), OFF - 0.01, OFF + 0.05, 8.42, 8.51, STONE, "FTDLR")           # sill
skin(NWf, Z_BASE, Z_COPE, BLOCK, s0=-OFF, s1=NWf.L - OFF)
# gooseneck lamp over the back door + conduit under the coping
lc = snw(10.78)
NWf.box(NWf.db, lc - 0.03, lc + 0.03, OFF, OFF + 0.45, 9.70, 9.75, DARK, "FTDLR")
NWf.box(NWf.db, lc - 0.03, lc + 0.03, OFF + 0.40, OFF + 0.46, 9.45, 9.72, DARK, "FLRB")
NWf.box(NWf.db, lc - 0.16, lc + 0.16, OFF + 0.28, OFF + 0.58, 9.36, 9.46, DARK, "FTDLRB")
NWf.box(NWf.db, -OFF, NWf.L - OFF, OFF, OFF + 0.05, 10.62, 10.67, DARK, "FTD")
emit_wall(NWf)

NS = Wall("NS", (NU, NV), (W_, NV), "W")
sns = lambda u: NU - u
Z_SVC = 7.00
door(NS, sns(0.15), sns(-0.88), Z_SVC, Z_SVC + 2.20, Z_SVC + 2.20, m_leaf=GREEN, transom=False)
NS.box(NS.db, sns(0.15) - 0.06, sns(-0.88) + 0.06, OFF, OFF + 0.04, Z_SVC + 2.20, Z_SVC + 2.28, DARK, "FTDLR")
skin(NS, Z_BASE, Z_COPE, BLOCK, s0=OFF, s1=NS.L + OFF)
NS.box(NS.db, OFF, NS.L + OFF, OFF, OFF + 0.05, 10.62, 10.67, DARK, "FTD")
lc = sns(-0.37)
NS.box(NS.db, lc - 0.12, lc + 0.12, OFF, OFF + 0.22, 9.45, 9.60, WHITE, "FTDLR")                     # wall pack
emit_wall(NS)

Ww = Wall("W", (W_, NV), (W_, S_), "W")
sw = lambda v: NV - v
AN_V1 = ANNEX_POLY[2][1]                       # 3.70: north end of the annex against the wall
skin(Ww, Z_BASE, Z_COPE, BLOCK, s0=0.0, s1=sw(AN_V1))
skin(Ww, Z_ANNEX - 0.05, Z_COPE, BLOCK, s0=sw(AN_V1), s1=Ww.L, caps="R")
Ww.box(Ww.db, 0.0, Ww.L, OFF, OFF + 0.05, 10.62, 10.67, DARK, "FTD")
# utility pipes down the wall north of the annex
for s_ in (sw(5.2), sw(5.45)):
    Ww.box(Ww.db, s_ - 0.04, s_ + 0.04, OFF, OFF + 0.08, Z_FLOOR, 10.62, METAL, "FLR")
emit_wall(Ww)

# west annex: white panel seams (detail); its doors face the fenced lot and were not seen
AD = MB()
an = ANNEX_POLY
z0a, z1a = Z_FLOOR + 0.05, Z_ANNEX - 0.08
for v in (0.70, 1.85):                                                 # seams on the west face (u -5.25)
    gbox(AD, an[0][0] - 0.012, an[0][0], v - 0.015, v + 0.015, z0a, z1a, METAL, "W")
for v in (2.90,):                                                      # seam on the west face of the step (u -4.35)
    gbox(AD, an[3][0] - 0.012, an[3][0], v - 0.015, v + 0.015, z0a, z1a, METAL, "W")
for u in (-3.35,):                                                     # seam on the north face (v 3.70)
    gbox(AD, u - 0.015, u + 0.015, AN_V1, AN_V1 + 0.012, z0a, z1a, METAL, "N")
emit(AD, "F_Annex_detail", DETAIL, collide=False)

# ================================================================== ROOFS: coping, unit louvres
def ring_solid(mb, outer, inner, z0, z1, m):
    """closed ring between two grid polygons (same vertex count): top, bottom, outer and inner sides"""
    n = len(outer)
    O = [Vector((*G(*p), 0)) for p in outer]
    I = [Vector((*G(*p), 0)) for p in inner]
    dz0, dz1 = Vector((0, 0, z0)), Vector((0, 0, z1))
    for k in range(n):
        j = (k + 1) % n
        mb.face([O[k] + dz1, O[j] + dz1, I[j] + dz1, I[k] + dz1], (0, 0, 1), m)
        mb.face([O[k] + dz0, O[j] + dz0, I[j] + dz0, I[k] + dz0], (0, 0, -1), m)
        e = O[j] - O[k]
        nrm = Vector((e.y, -e.x, 0))                                 # right of a CCW ring edge = outward
        mb.face([O[k] + dz0, O[j] + dz0, O[j] + dz1, O[k] + dz1], nrm, m)
        mb.face([I[k] + dz0, I[j] + dz0, I[j] + dz1, I[k] + dz1], -nrm, m)


RM = MB()
co = OFF + 0.04                                  # coping overhang past the skin
MAIN = MS["MAIN_POLY"]
# edges: 0 S (party wall: no skin), 1 E, 2 porch-cut S, 3 porch-cut W, 4 N, 5 notch W, 6 notch S, 7 W
outer = MS["offset_ring"](MAIN, [-0.03, -co, -0.04, -0.04, -co, -co, -co, -co])
inner = MS["offset_ring"](MAIN, [PARA + 0.03, PARA_E + 0.03] + [PARA + 0.03] * 6)
ring_solid(RM, outer, inner, Z_COPE - 0.04, Z_COPE + 0.05, STONE)
# annex coping (thin white metal cap)
ao = MS["offset_ring"](ANNEX_POLY, [-0.04] * 6)
ai = MS["offset_ring"](ANNEX_POLY, [0.12] * 6)
ring_solid(RM, ao, ai, Z_ANNEX - 0.03, Z_ANNEX + 0.04, METAL)
# (review fix: the roof hatch was removed; the DSM reads bare roof there and the imagery shows none)
emit(RM, "F_Roofs", "ROOFS")

# rooftop unit louvres / fan grilles (detail on the massing units)
RD = MB()
for n in ("M_RTU_1", "M_RTU_2", "M_RTU_3", "M_RTU_4", "M_RTU_5"):
    u0, u1, v0, v1, top_ = MS["UNITS"][n]
    zt = Z(top_)
    zb = Z_ROOF + 0.15
    P0, P1 = Vector((*G(u0 + 0.25, v0 - 0.012), 0)), Vector((*G(u1 - 0.25, v0 - 0.012), 0))
    RD.face([P0 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zt - 0.25)),
             P0 + Vector((0, 0, zt - 0.25))], Vector((*G(0, -1), 0)) - Vector((*G(0, 0), 0)), DARK)
    nf = 2 if max(u1 - u0, v1 - v0) > 2.0 else 1
    for k in range(nf):
        if u1 - u0 >= v1 - v0:
            fu, fv = u0 + (u1 - u0) * ((k + 0.5) / nf), (v0 + v1) / 2
        else:
            fu, fv = (u0 + u1) / 2, v0 + (v1 - v0) * ((k + 0.5) / nf)
        r = min(0.4, (min(u1 - u0, v1 - v0)) * 0.35)
        gbox(RD, fu - r, fu + r, fv - r, fv + r, zt, zt + 0.02, DARK, "T")
emit(RD, "F_Units_detail", DETAIL, collide=False)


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
