# 404-406 S. Craig St. (OSM way/324870286, building=retail; private, NOT a CMU building): Ali Baba (404) and the
# white house at 406 (Phantom of the Attic Games, Blood Eagle Tattoo Studio upstairs, What's Good? in the basement,
# an old "Oakland Nails" board on the porch canopy). Facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_404.blend \
#       --python blender/reference/craig_404/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_404_MASSING, no verify / save) and swaps the flat placeholder M_PorchCanopy
#    for the real porch canopy slab (still massing, so it stays the shadow source): Street View shows one red steel
#    canopy over the entry door AND the Phantom window (v -11.9..-6.75); the sparse lidar returns under it are flat at
#    h 4.0-4.1 (Z 10.30-10.40) over u 27.3..28.7, so it falls only 0.1 m to the street;
# 2. rebuilds every other child collection of CRAIG_404 (FACADE_E/S/N/W, PORCH, ROOFS, TRIM_DETAIL, RAIL_DETAIL,
#    SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
# Every wall gets a skin OFF proud of its massing face with recessed openings, so the massing stays the shadow /
# collider core and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026 from the east S Craig sidewalk (pano at 40.4450266,-79.9487317 = grid u 39.6, v -9.3):
#   headings 245-291 at fov 10-30 (the stair, the porch, the Ali Baba corner and its boards), heading 268 pitch 22 (the
#   upper storey: a camera fit to the two front wall corners, fov 69.5, gives the window edges); from the street at
#   411 S Craig (pano 40.4449355,-79.9487207) headings 300-318 (the stair from the south-east, the south wall, the
#   Ali Baba return); from 400 S Craig heading 215 (the north wall and the chimneys). Vertical positions come from the
#   horizon line (camera eye Z 7.85, checked on the Ali Baba coping 10.02 and the sidewalk 5.6).
#   - 404 ALI BABA: beige stone-tile front (Z_BASE..9.60) with a deep black metal coping to 10.05; a black base band,
#     a black band at the door head (8.35-8.60) that turns into a black slatted pergola over the big window bay; the
#     recessed black-framed glass door at the south end (v -5.96..-4.87), sconces either side; the window bay
#     v -4.4..-0.75 (dark glass, black frames). Two corten boards with cut-out vertical lettering hang at the south
#     corner (one on the front, one on the return); four gooseneck lamps (two on the front, one on the return, one on
#     the corner). The south return (v -6.6) is red brick below Z 7.2 and stone above.
#   - 406 HOUSE FRONT: rough fieldstone basement up to a stone ledge at 7.45-7.65; a first-floor porch deck (7.65) on a
#     black steel beam; a straight wooden stair with red pipe rails rises WEST from the sidewalk (v -12.3..-11.15) to a
#     landing in front of the recessed entry (v -11.75..-10.2). North of the door: the black "BLOOD EAGLE / TATTOO"
#     panel, then the Phantom window (upper pane = the blue backlit "PHANTOM OF THE ATTIC GAMES" light box, a white
#     transom, a dark lower pane). A red sloped canopy on one red post covers the porch; an "OAKLAND NAILS" board sits
#     on its fascia at the south end. Under the deck: the basement shop (glass door + window with the "Open" sign and
#     "WHAT'S GOOD" lettering). Upper storey: blank south third; two windows (v -8.76..-7.55, -6.43..-5.27, Z 11.0-13.2)
#     whose lower sashes read "BLOOD EAGLE" (south) and "TATTOO STUDIO" (north); a white frieze board under the eave.
#   - SOUTH / NORTH: blank white-painted brick with the frieze returning; downspouts at the front corners.
#   - WEST (lot / yard): plain white block; the rear flat block has a back door to the yard and two upper windows.
# Frames: G = building grid (massing.py, shared with craig_400): u east (toward S Craig), v north, TH 4.875 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_404", "CRAIG_404"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
Z_BASE = MS["Z_BASE"]
E_, N_, W_ = MS["E_FACE"], MS["N_FACE"], MS["W_FACE"]
FU0, FU1, FV0, FV1 = MS["FRONT_U0"], MS["FRONT_U1"], MS["FRONT_V0"], MS["FRONT_V1"]   # 15, 27.2, -12.2, -4.25
RU0, RV1 = MS["REAR_U0"], MS["REAR_V1"]            # 10.15, -6.65
LU0, LV0 = MS["FLAT_U0"], MS["FLAT_V0"]            # 5.85, -12.30
strip_top = MS["strip_top"]
Z_FLAT = Z(MS["FLAT_TOP"])                         # 14.05

OFF, GW = 0.12, 0.02                   # skin / glass plane (w, metres outward of the massing wall)
BL = 0.006                             # posters plane, just behind the glass

WHITE, STONE_B, SHINGLE, MEMB = "MAT_PaintWhite", "MAT_StoneBeige", "MAT_RoofShingleDark", "MAT_RoofMembraneLight"
MEMB_D, BRICK, METAL, RED = "MAT_RoofMembraneDark", "MAT_BrickRed", "MAT_MetalGrey", "MAT_PaintRed"
GLASS, DARK, CAST, RUBBLE = "MAT_GlassDark", "MAT_MullionDark", "MAT_CastStone", "MAT_Fieldstone"
CORTEN, WOOD, BLUE = "MAT_CortenSteel", "MAT_WoodDeck", "MAT_SignBlue"

# ------------------------------------------------------------------ levels (DEM, Street View; NOTES.md)
Z_WALK_AB = 5.70         # S Craig sidewalk at the Ali Baba door (DEM 5.66-5.67 at v -5.9..-4.9, 5.81 at v -1)
Z_WALK_S = 5.57          # sidewalk at the 406 stair foot (DEM 5.56 at u 29.6..30.0, v -11.7)
Z_WALK_B = 5.62          # under the porch deck, at the basement door (DEM 5.57-5.62)
Z_DECK = 7.65            # first-floor porch deck / landing (Street View: 9 risers; the stone ledge at the wall)
Z_LEDGE = 7.45           # top of the fieldstone basement, under the ledge
Z_YARD = 6.30            # rear yard at the back door (DEM 6.22-6.28 at u 4.5..5.5)
Z_LOT = 6.95             # west lot at the strip wall (DEM 6.89-6.98)
Z_STRIP_E = Z(MS["STRIP_E_H"])                     # 9.22 strip roof (level part)
Z_STRIP_W = Z(MS["STRIP_W_H"])                     # 9.60 strip roof at the west wall
Z_AB_TOP = 9.60          # Ali Baba stone top (under the black coping)
Z_AB_COPE = 10.05        # black coping top (lidar parapet 10.02)
Z_HF_TOP = 14.50         # house front block: skin top, under the 14.55 soffit
Z_RW_TOP = 13.90         # rear wing skin top, under its 13.95 soffit

top = bpy.data.collections[TOP]
mcoll = bpy.data.collections[TOP + "_MASSING"]

# ------------------------------------------------------------------ 1. porch canopy slab (massing)
old = bpy.data.objects.get("M_PorchCanopy")
if old is not None:
    me = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
CAN_U0, CAN_U1, CAN_V0, CAN_V1 = FU1 + OFF, 28.95, -11.90, -6.75
CAN_ZW, CAN_ZF, CAN_T = 10.45, 10.35, 0.12          # top at the wall, top at the front edge, slab thickness
MS["prism"]("M_PorchCanopy", MS["rect"](CAN_U0, CAN_U1, CAN_V0, CAN_V1), CAN_ZF - CAN_T - H0,
            lambda u, v: CAN_ZW - H0 + (CAN_ZF - CAN_ZW) * (u - CAN_U0) / (CAN_U1 - CAN_U0), [RED])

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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark shop / sash glazing (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # black frames, coping, bands, beam, pergola, lamps (shared)
mat(CAST, (0.80, 0.77, 0.69), 0.8)                       # stone ledge, sills, deck slab edge, chimney caps (shared)
mat(RUBBLE, (0.47, 0.45, 0.41), 0.95)                    # grey fieldstone basement wall of the house
mat(CORTEN, (0.42, 0.20, 0.10), 0.8, 0.2)                # Ali Baba's rusted-steel boards
mat(WOOD, (0.45, 0.38, 0.30), 0.9)                       # weathered wooden stair treads
mat(BLUE, (0.12, 0.22, 0.52), 0.4)                       # Phantom light box (white letters on blue)
for n in (WHITE, STONE_B, SHINGLE, MEMB, MEMB_D, BRICK, METAL, RED):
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
def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF, caps="", topcap=True):
    """Flat skin at w_out from s0..s1 (default -OFF..L+OFF), z0..z1, cut by W.holes (a, b, za, zt, nobot);
    reveals run back to the massing face (w 0). caps "L"/"R" close the skin's ends (back to w 0)."""
    s0 = -OFF if s0 is None else s0
    s1 = W.L + OFF if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b - a > 1e-3:
            H.append((a, b, za, zt, h[4] or h[2] < z0, h[3] > z1))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, nobot, notop in H:
        if not notop:
            W.rect_z(W.mb, a, b, 0.0, w_out, zt, -1, m)
        W.rect_s(W.mb, a, 0.0, w_out, za, zt, 1, m)
        W.rect_s(W.mb, b, 0.0, w_out, za, zt, -1, m)
        if not nobot:
            W.rect_z(W.mb, a, b, 0.0, w_out, za, 1, m)
    if "L" in caps:
        W.rect_s(W.mb, s0, 0.0, w_out, z0, z1, -1, m)
    if "R" in caps:
        W.rect_s(W.mb, s1, 0.0, w_out, z0, z1, 1, m)
    if topcap:
        W.rect_z(W.mb, s0, s1, 0.0, w_out, z1, 1, m)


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


def window(W, a, b, za, zt, bars_s=(), bars_z=(), sill=CAST, fw=0.06, glass=True):
    """punched window a..b: hole through the skin, dark glass at GW, dark frame, optional projecting sill"""
    hole(W, a, b, za, zt)
    if glass:
        W.rect_w(W.mb, a, b, za, zt, GW, GLASS)
    frame(W, a, b, za, zt, fw=fw, bars_s=bars_s, bars_z=bars_z)
    if sill:
        W.box(W.db, a - 0.06, b + 0.06, GW + 0.01, OFF + 0.05, za - 0.07, za + 0.005, sill, "FTLR")


def door(W, a, b, zs, zt, leaf_top, m_leaf=GLASS, w_leaf=0.04, transom=True, push=True, m_frame=DARK):
    """door opening a..b from sill zs to head zt: leaf (glass in a dark frame, or a solid leaf) to leaf_top,
    transom glass above, a threshold; open at the bottom (nobot) so the floor runs in"""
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
    W.box(W.mb, a, b, 0.0, OFF + 0.01, zs - 0.06, zs + 0.01, DARK, "FTLR")      # threshold


def emit_wall(W, cname=None):
    emit(W.mb, f"F_{W.name}_skin", cname or f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


SIGNS = []


def sign(W, name, a, b, z0, z1, text, m=DARK, w0=OFF, d=0.03):
    sg = MB()
    W.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    SIGNS.append((name, text))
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


def gooseneck(W, mb, sc, z, reach=0.42):
    """black barn lamp on a gooseneck arm: wall plate, arm out and down, conical-ish shade (boxes)"""
    W.box(mb, sc - 0.05, sc + 0.05, OFF, OFF + 0.03, z - 0.08, z + 0.08, DARK)
    W.box(mb, sc - 0.02, sc + 0.02, OFF + 0.03, OFF + reach, z - 0.02, z + 0.02, DARK)
    W.box(mb, sc - 0.02, sc + 0.02, OFF + reach - 0.04, OFF + reach, z - 0.16, z - 0.02, DARK)
    W.box(mb, sc - 0.07, sc + 0.07, OFF + reach - 0.09, OFF + reach + 0.05, z - 0.22, z - 0.16, DARK)
    W.box(mb, sc - 0.17, sc + 0.17, OFF + reach - 0.19, OFF + reach + 0.15, z - 0.30, z - 0.22, DARK)


def sconce(W, mb, sc, z):
    W.box(mb, sc - 0.05, sc + 0.05, OFF, OFF + 0.08, z - 0.15, z + 0.15, DARK)


# ================================================================== EAST 1: Ali Baba front (404, stone tiles)
# s = v + 6.6 (from the south corner north to the BAO party wall at v -0.6).
AB = Wall("AB", (E_, -6.60), (E_, N_), "E")
sab = lambda v: v + 6.60
AB_DOOR = (sab(-5.96), sab(-4.87))                 # recessed black-framed glass door
AB_BAY = (sab(-4.40), sab(-0.75))                  # window bay under the pergola
AB_BAND = (8.35, 8.60)                             # black band = door / bay head
Z_AB_BASE = 6.12                                   # top of the black base band; bay glass bottom
door(AB, *AB_DOOR, Z_WALK_AB, AB_BAND[0], 7.85)
bay_bars = [AB_BAY[0] + (AB_BAY[1] - AB_BAY[0]) * k / 4 for k in (1, 2, 3)]
window(AB, *AB_BAY, Z_AB_BASE, AB_BAND[0], bars_s=bay_bars, bars_z=[7.85], sill=None, fw=0.07)
skin(AB, Z_BASE, Z_AB_TOP, STONE_B, s0=-OFF, s1=AB.L)
AB.box(AB.mb, -OFF, AB.L, OFF, OFF + 0.02, Z_BASE, Z_AB_BASE, DARK, "FTL")                  # black base band
AB.box(AB.mb, -OFF, AB.L, OFF, OFF + 0.02, *AB_BAND, DARK, "FTDL")                           # black band
AB.box(AB.mb, -OFF - 0.04, AB.L, -0.40, OFF + 0.04, Z_AB_TOP, Z_AB_COPE, DARK, "FBTDL")     # black coping
for sc in (sab(-6.20), sab(-4.62)):                                                          # sconces by the door
    sconce(AB, AB.db, sc, 7.05)
for sc in (sab(-3.60), sab(-1.35)):                                                          # gooseneck lamps
    gooseneck(AB, AB.db, sc, 9.40)
gooseneck(AB, AB.db, sab(-6.45), 9.40, reach=0.30)                                           # corner lamp
# corten board on the front at the corner, on a black bracket
sign(AB, "SIGN_1", sab(-6.42), sab(-6.02), 7.95, 9.25,
     "(Ali Baba: rusted-steel board with a flower emblem and cut-out vertical lettering; not legible)",
     m=CORTEN, w0=OFF + 0.08, d=0.04)
AB.box(AB.db, sab(-6.25), sab(-6.19), OFF, OFF + 0.08, 9.10, 9.16, DARK)
emit_wall(AB)

# pergola over the window bay: black slats perpendicular to the wall on a header beam (detail)
PG = MB()
pw = OFF + 0.62
AB.box(PG, AB_BAY[0] - 0.10, AB.L, pw - 0.06, pw, 8.32, 8.52, DARK)                          # header beam
sc = AB_BAY[0] - 0.05
while sc < AB.L - 0.05:
    AB.box(PG, sc - 0.03, sc + 0.03, OFF + 0.02, pw + 0.08, 8.52, 8.66, DARK, "FTDLR")
    sc += 0.30
emit(PG, "F_AB_pergola", DETAIL, collide=False)

# ================================================================== EAST 2: Ali Baba south return (v -6.6)
# s = u - 27.2 (from the house wall east to the front corner). Red brick below Z 7.2 behind the basement entry, stone
# above and on the corner pier; the black band, coping and a gooseneck lamp continue round the corner.
ABS = Wall("ABS", (FU1, -6.60), (E_, -6.60), "S")
BR_TOP, PIER = 7.20, (E_ - FU1) - 0.40
skin(ABS, Z_BASE, BR_TOP, BRICK, s0=OFF, s1=PIER, topcap=False)
skin(ABS, BR_TOP, Z_AB_TOP, STONE_B, s0=OFF, s1=PIER, topcap=False)
skin(ABS, Z_BASE, Z_AB_TOP, STONE_B, s0=PIER, s1=ABS.L + OFF, caps="R")
ABS.box(ABS.mb, OFF, ABS.L + OFF, 0.0, OFF, Z_AB_TOP - 0.01, Z_AB_TOP, STONE_B, "T")
# the return is a parapet above the strip roof (9.22): close its back
ABS.box(ABS.mb, OFF, ABS.L, -0.40, 0.0, Z_STRIP_E - 0.10, Z_AB_TOP, STONE_B, "B")
ABS.box(ABS.mb, PIER, ABS.L + OFF, OFF, OFF + 0.02, Z_BASE, Z_AB_BASE, DARK, "FTR")
ABS.box(ABS.mb, OFF, ABS.L + OFF + 0.02, OFF, OFF + 0.02, *AB_BAND, DARK, "FTDR")
ABS.box(ABS.mb, OFF, ABS.L + OFF + 0.04, -0.40, OFF + 0.04, Z_AB_TOP, Z_AB_COPE, DARK, "FBTDR")
ABS.box(ABS.mb, OFF, PIER, OFF, OFF + 0.04, BR_TOP - 0.06, BR_TOP, CAST, "FTD")               # brick coping line
gooseneck(ABS, ABS.db, 0.85, 9.40)
ABS.box(ABS.db, OFF, ABS.L, OFF, OFF + 0.04, 9.50, 9.54, DARK, "FTD")                         # conduit
sign(ABS, "SIGN_2", ABS.L - 0.36, ABS.L - 0.10, 7.95, 9.25,
     "(Ali Baba: second rusted-steel board with cut-out vertical lettering; not legible)",
     m=CORTEN, w0=OFF + 0.08, d=0.04)
ABS.box(ABS.db, ABS.L - 0.26, ABS.L - 0.20, OFF, OFF + 0.08, 9.10, 9.16, DARK)
emit_wall(ABS, "FACADE_E")

# ================================================================== EAST 3: the 406 house front (u 27.2)
# s = v + 12.2 (south corner -> north corner at v -4.25). Basement fieldstone, first floor behind the porch, upper
# storey; the north bay (s > 5.48) is hidden behind the Ali Baba strip up to its roof.
HF = Wall("HF", (FU1, FV0), (FU1, FV1), "E")
shf = lambda v: v + 12.20
S_AB = shf(-6.60 - OFF)                            # 5.48: the Ali Baba return skin
# basement (under the deck): the shop's glass door and window (Open sign, WHAT'S GOOD lettering, posters)
B_DOOR = (shf(-9.10), shf(-8.45))
B_WIN = (shf(-8.20), shf(-6.85))
Z_SOFFIT = Z_LEDGE                                 # deck slab underside
door(HF, *B_DOOR, Z_WALK_B, Z_SOFFIT - 0.10, Z_SOFFIT - 0.10, transom=False)
window(HF, *B_WIN, 6.25, Z_SOFFIT - 0.12, sill=None)
HF.rect_w(HF.db, B_WIN[0] + 0.10, B_WIN[0] + 0.70, 6.35, 7.05, BL, WHITE)                    # posters
# the "Open" neon (top right of the window) and the shop's lettering with a coat-hanger logo below it (Street View
# Sep 2026 reads "...HAT'S GOOD"; Google lists What's Good?, a thrift store, in this building)
sign(HF, "SIGN_8", B_WIN[1] - 0.62, B_WIN[1] - 0.10, 6.86, 7.16, "Open", m=DARK, w0=GW, d=0.01)
sign(HF, "SIGN_9", B_WIN[0] + 0.78, B_WIN[1] - 0.12, 6.40, 6.70, "WHAT'S GOOD", m=DARK, w0=GW, d=0.01)
# first floor: the entry (dark vestibule left, glass door right), the tattoo panel, the Phantom window
F_DOOR = (shf(-11.75), shf(-10.20))
Z_DHEAD = 9.95
hole(HF, *F_DOOR, Z_DECK, Z_DHEAD, nobot=True)
HF.rect_w(HF.mb, F_DOOR[0], F_DOOR[0] + 0.70, Z_DECK, Z_DHEAD, 0.01, DARK)                     # vestibule wall
HF.rect_w(HF.mb, F_DOOR[0] + 0.70, F_DOOR[1], Z_DECK, 9.75, 0.02, GLASS)
frame(HF, F_DOOR[0] + 0.70, F_DOOR[1], Z_DECK, 9.75, fw=0.08, w=0.02)
HF.box(HF.db, F_DOOR[0] + 0.85, F_DOOR[0] + 0.89, 0.08, 0.14, Z_DECK + 0.95, Z_DECK + 1.10, DARK)  # handle
HF.rect_w(HF.mb, F_DOOR[0] + 0.70, F_DOOR[1], 9.75, Z_DHEAD, GW, GLASS)
frame(HF, F_DOOR[0] + 0.70, F_DOOR[1], 9.71, Z_DHEAD, fw=0.06)
HF.box(HF.mb, *F_DOOR, 0.0, OFF + 0.01, Z_DECK - 0.04, Z_DECK + 0.01, DARK, "FTLR")           # threshold
PH = (shf(-9.16), shf(-6.79))
PH_Z = (Z_DECK + 0.10, 8.46, 8.62, 10.40)          # lower pane bottom / transom bottom / top / upper pane top
hole(HF, PH[0], PH[1], PH_Z[0], PH_Z[3])
HF.rect_w(HF.mb, *PH, PH_Z[0], PH_Z[1], GW, GLASS)
HF.box(HF.mb, *PH, 0.0, GW + 0.04, PH_Z[1], PH_Z[2], WHITE, "FTD")                           # white transom
frame(HF, *PH, PH_Z[0], PH_Z[1], fw=0.07)
frame(HF, *PH, PH_Z[2], PH_Z[3], fw=0.07)
sign(HF, "SIGN_5", PH[0] + 0.07, PH[1] - 0.07, PH_Z[2] + 0.07, PH_Z[3] - 0.07,
     "PHANTOM\n^OF THE\nATTIC\nGAMES", m=BLUE, w0=0.0, d=GW + 0.01)
sign(HF, "SIGN_4", shf(-10.10), shf(-9.22), 8.36, 9.93, "BLOOD EAGLE\n^TATTOO", m=DARK, w0=OFF, d=0.03)
# upper storey: two double-hung windows, lettered lower sashes
UW = [(shf(-8.76), shf(-7.55), "SIGN_6", "BLOOD\nEAGLE"), (shf(-6.43), shf(-5.27), "SIGN_7", "TATTOO\nSTUDIO")]
UZ = (11.00, 11.88, 12.04, 13.20)                  # bottom / meeting rail / upper sash bottom / head
for a, b, nm, txt in UW:
    hole(HF, a, b, *UZ[::3])
    HF.rect_w(HF.mb, a, b, UZ[2], UZ[3], GW, GLASS)
    HF.box(HF.mb, a, b, 0.0, GW + 0.03, UZ[1], UZ[2], DARK, "FTD")                           # meeting rail
    frame(HF, a, b, UZ[2], UZ[3], fw=0.07)
    frame(HF, a, b, UZ[0], UZ[1], fw=0.07)
    sign(HF, nm, a + 0.07, b - 0.07, UZ[0] + 0.07, UZ[1] - 0.02, txt, m=DARK, w0=0.0, d=GW + 0.005)
    # sill: top 0.01 below the reveal bottom (review fix: the two were coplanar and z-fought)
    HF.box(HF.db, a - 0.08, b + 0.08, 0.0, OFF + 0.06, UZ[0] - 0.09, UZ[0] - 0.01, CAST, "FTDLR")
skin(HF, Z_BASE, Z_LEDGE, RUBBLE, s0=-OFF, s1=S_AB, topcap=False)
skin(HF, Z_LEDGE, Z_HF_TOP, WHITE, s0=-OFF, s1=S_AB, topcap=False)
skin(HF, Z_STRIP_E - 0.10, Z_HF_TOP, WHITE, s0=S_AB, s1=HF.L + OFF)
HF.rect_z(HF.mb, -OFF, S_AB, 0.0, OFF, Z_HF_TOP, 1, WHITE)
# stone ledge over the fieldstone (the first-floor line)
# (top 0.01 below the landing / deck top that covers it: review fix, they were coplanar)
HF.box(HF.mb, -OFF, S_AB, OFF, OFF + 0.06, Z_LEDGE, Z_DECK - 0.01, CAST, "FTDL")
emit_wall(HF)


# frieze board + bed moulding under the eave, on the front, south and north faces of the front block
def frieze(W, s0, s1, z0, z1, caps=""):
    W.box(W.mb, s0, s1, OFF, OFF + 0.05, z0, z1, WHITE, "FTD" + caps)
    W.box(W.db, s0, s1, OFF + 0.05, OFF + 0.10, z0 - 0.02, z0 + 0.08, WHITE, "FTD" + caps)


FR = Wall("FRf", (FU1, FV0), (FU1, FV1), "E")
frieze(FR, -OFF - 0.05, FR.L + OFF + 0.05, 13.55, 14.45, "LR")
emit_wall(FR)

# ================================================================== PORCH: deck, stair, canopy (406 front zone)
# Deck u 27.2..28.6 at Z_DECK on a black steel beam; the landing u 27.2..27.9, v -12.2..-11.15 tops the stair; the stair
# rises WEST from the sidewalk (foot at u 29.55, the frontage of 410) in 9 risers; fieldstone under the landing and the
# south part of the deck; open under the north part (the basement entry, clearance 1.8 m to the slab).
D_U0, D_U1 = FU1 + OFF, 28.60
D_V0, D_V1 = -11.15, -6.60 - OFF                   # deck (north edge against the Ali Baba return skin)
L_U1, L_V0 = 27.90, FV0                            # landing
ST_V0, ST_V1, ST_FOOT = -12.30, D_V0, 29.55        # stair width and foot
SG = 0.04                                          # stringer plate thickness
ST_V1S = ST_V1 - SG                                # the treads stop at the north stringer (review fix: the stringer
                                                   # used to sit on the deck slab's south face and z-fought)
N_RISE = 9
RISE = (Z_DECK - Z_WALK_S) / N_RISE                # 0.231
TREAD = (ST_FOOT - L_U1) / (N_RISE - 1)            # 0.206
RUB_V1 = -9.40                                     # fieldstone under the deck from D_V0 to here
PO = MB()
gbox(PO, D_U0, D_U1, D_V0, D_V1, Z_LEDGE, Z_DECK, CAST, "TDNESW")                             # deck slab
gbox(PO, D_U0, L_U1, L_V0, D_V0, Z_BASE, Z_DECK, RUBBLE, "TESW")                              # landing block
gbox(PO, D_U0, D_U1 - 0.05, D_V0, RUB_V1, Z_BASE, Z_LEDGE, RUBBLE, "ENW")                     # fieldstone under deck
for k in range(N_RISE - 1):                                                                   # solid wooden steps
    u1 = ST_FOOT - TREAD * k
    gbox(PO, u1 - TREAD, u1, ST_V0, ST_V1S, Z_BASE, Z_WALK_S + RISE * (k + 1), WOOD, "TESNW" if k == 0 else "TESN")
emit(PO, "F_Porch_deck_stair", "PORCH")

PD = MB()
gbox(PD, D_U1 - 0.18, D_U1, D_V0, D_V1, 7.05, Z_LEDGE, DARK, "TDESNW")                         # front steel beam
gbox(PD, D_U0, D_U1, D_V1 - 0.15, D_V1, 7.05, Z_LEDGE, DARK, "DSW")                            # end beam
for k in range(N_RISE - 1):                                                                   # tread nosings
    u1 = ST_FOOT - TREAD * k
    z = Z_WALK_S + RISE * (k + 1)
    gbox(PD, u1 - 0.03, u1 + 0.02, ST_V0 + 0.02, ST_V1S, z - 0.04, z + 0.01, WOOD, "TES")
# red steel stringers on both sides (sloped plates, as quads)
for v0, v1 in ((ST_V0 - SG, ST_V0), (ST_V1S, ST_V1)):
    for vv, nv in ((v0, -1), (v1, 1)):
        P = [Vector((*G(ST_FOOT + 0.05, vv), Z_WALK_S)), Vector((*G(L_U1, vv), Z_DECK - 0.30)),
             Vector((*G(L_U1, vv), Z_DECK + 0.02)), Vector((*G(ST_FOOT + 0.05, vv), Z_WALK_S + 0.30))]
        d = Vector((*G(0, nv), 0)) - Vector((*G(0, 0), 0))
        PD.face(P, d, RED)
emit(PD, "F_Porch_detail", DETAIL, collide=False)

# railings: red pipe, both sides of the stair (sloped), round the landing's south edge, along the deck front to the post
RL = MB()
RH = 0.90


def rail_seg(mb, p0, p1, r=0.025, m=RED):
    """square-section pipe between two world points (u, v, z)"""
    a = Vector((*G(p0[0], p0[1]), p0[2]))
    b = Vector((*G(p1[0], p1[1]), p1[2]))
    d = b - a
    if d.length < 1e-4:
        return
    t = d.normalized()
    up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
    x = t.cross(up).normalized() * r
    y = t.cross(x).normalized() * r
    c = [a + x + y, a - x + y, a - x - y, a + x - y]
    e = [p + d for p in c]
    for i in range(4):
        j = (i + 1) % 4
        n = (c[i] + c[j]) / 2 - a
        mb.face([c[i], c[j], e[j], e[i]], n, m)


for vv in (ST_V0 + 0.04, ST_V1 - 0.04):
    rail_seg(RL, (ST_FOOT - 0.10, vv, Z_WALK_S + RISE + RH), (L_U1, vv, Z_DECK + RH))           # top rail
    rail_seg(RL, (ST_FOOT - 0.10, vv, Z_WALK_S + RISE + 0.45), (L_U1, vv, Z_DECK + 0.45))      # mid rail
    rail_seg(RL, (ST_FOOT - 0.10, vv, Z_WALK_S), (ST_FOOT - 0.10, vv, Z_WALK_S + RISE + RH + 0.05))   # foot post
    um = (ST_FOOT + L_U1) / 2
    zm = Z_WALK_S + (Z_DECK - Z_WALK_S) * (ST_FOOT - um) / (ST_FOOT - L_U1)
    rail_seg(RL, (um, vv, zm - 0.10), (um, vv, zm + RH + 0.05))                               # mid post
    rail_seg(RL, (L_U1, vv, Z_DECK - 0.20), (L_U1, vv, Z_DECK + RH + 0.05))                    # top post
rail_seg(RL, (L_U1, ST_V0 + 0.04, Z_DECK + RH), (D_U0 + 0.05, ST_V0 + 0.04, Z_DECK + RH))      # landing south rail
rail_seg(RL, (L_U1, ST_V0 + 0.04, Z_DECK + 0.45), (D_U0 + 0.05, ST_V0 + 0.04, Z_DECK + 0.45))
rail_seg(RL, (D_U1 - 0.05, ST_V1 - 0.04, Z_DECK + RH), (D_U1 - 0.05, -9.70, Z_DECK + RH))      # deck front rail
rail_seg(RL, (D_U1 - 0.05, ST_V1 - 0.04, Z_DECK + 0.45), (D_U1 - 0.05, -9.70, Z_DECK + 0.45))
rail_seg(RL, (L_U1, ST_V1 - 0.04, Z_DECK + RH), (D_U1 - 0.05, ST_V1 - 0.04, Z_DECK + RH))
emit(RL, "F_Porch_railing", "RAIL_DETAIL", collide=False)

# canopy: red post on the sidewalk, red fascia boards, the OAKLAND NAILS board on the fascia at the south end
CP = MB()
POST = (28.78, -9.62)
gbox(CP, POST[0] - 0.05, POST[0] + 0.05, POST[1] - 0.05, POST[1] + 0.05, Z_BASE, CAN_ZF - CAN_T, RED)
emit(CP, "F_Porch_post", "PORCH")
CF = MB()
FZ0 = 10.05
gbox(CF, CAN_U1, CAN_U1 + 0.05, CAN_V0, CAN_V1, FZ0, CAN_ZF + 0.03, RED)                       # front fascia
gbox(CF, CAN_U0, CAN_U1 + 0.05, CAN_V0 - 0.05, CAN_V0, FZ0 + 0.05, CAN_ZW + 0.03, RED, "TDSEW")  # south fascia
gbox(CF, CAN_U0, CAN_U1 + 0.05, CAN_V1, CAN_V1 + 0.05, FZ0 + 0.05, CAN_ZW + 0.03, RED, "TDNEW")  # north fascia
gbox(CF, CAN_U0, CAN_U1, POST[1] - 0.06, POST[1] + 0.06, CAN_ZF - CAN_T - 0.15, CAN_ZF - CAN_T, RED, "DSNEW")  # beam
emit(CF, "F_Porch_canopy_trim", DETAIL, collide=False)
CW = Wall("CAN", (CAN_U1 + 0.05, -11.45), (CAN_U1 + 0.05, -10.40), "E")
# the board stands on top of the fascia (Street View; review fix), not on its face
sign(CW, "SIGN_3", 0.0, CW.L, CAN_ZF + 0.03, CAN_ZF + 0.48, "OAKLAND NAILS", m=METAL, w0=-0.04, d=0.03)

# basement entry: black handrail by the door (detail)
BH = MB()
rail_seg(BH, (D_U1 - 0.30, -9.25, Z_WALK_B + 0.90), (FU1 + OFF + 0.05, -9.25, Z_WALK_B + 0.90), m=DARK)
rail_seg(BH, (D_U1 - 0.30, -9.25, Z_WALK_B), (D_U1 - 0.30, -9.25, Z_WALK_B + 0.92), m=DARK)
emit(BH, "F_Basement_rail", "RAIL_DETAIL", collide=False)

# ================================================================== SOUTH (v -12.2 / -12.3): blank white brick
# Hidden below the neighbour way/324870284's roof (Z 8.5-8.9) except at the front; skinned from Z 8.30 up.
HS = Wall("HS", (RU0, FV0), (FU1, FV0), "S")
shs = lambda u: u - RU0
Z_S0 = 8.30
# small upper windows toward the rear (massing notes, Google 3D; not seen in Street View: approximate)
for u0, u1 in ((11.30, 12.10), (13.20, 14.00)):
    window(HS, shs(u0), shs(u1), 11.30, 12.70, bars_z=[12.00])
skin(HS, Z_S0, Z_RW_TOP, WHITE, s0=0.0, s1=shs(FU0), topcap=False)
skin(HS, Z_S0, Z_HF_TOP, WHITE, s0=shs(FU0), s1=HS.L + OFF)
HS.rect_z(HS.mb, 0.0, shs(FU0), 0.0, OFF, Z_RW_TOP, 1, WHITE)
frieze(HS, shs(FU0), HS.L + OFF + 0.05, 13.55, 14.45, "R")
frieze(HS, 0.0, shs(FU0), 13.20, Z_RW_TOP - 0.02)
HS.box(HS.db, HS.L - 0.30, HS.L - 0.20, OFF, OFF + 0.10, 8.60, 14.40, METAL)                 # downspout
emit_wall(HS)

FS = Wall("FS", (LU0, LV0), (RU0, LV0), "S")
window(FS, 1.55, 2.35, 11.20, 12.60, bars_z=[11.90])
skin(FS, Z_S0, Z_FLAT, WHITE, s0=-OFF, s1=FS.L, caps="R")
emit_wall(FS)

# ================================================================== NORTH (above the Ali Baba strip roof)
HN = Wall("HN", (FU1, FV1), (FU0, FV1), "N")
skin(HN, Z_STRIP_E - 0.10, Z_HF_TOP, WHITE, s0=-OFF, s1=HN.L + OFF)
frieze(HN, -OFF - 0.05, HN.L + OFF + 0.05, 13.55, 14.45, "LR")
HN.box(HN.db, 0.20, 0.30, OFF, OFF + 0.10, Z_STRIP_E, 14.40, METAL)                           # downspout
emit_wall(HN)

HWn = Wall("HWn", (FU0, FV1), (FU0, RV1), "W")                                                # front block W face
skin(HWn, Z_STRIP_E - 0.10, Z_HF_TOP, WHITE, s0=0.0, s1=HWn.L)
frieze(HWn, 0.0, HWn.L, 13.55, 14.45)
emit_wall(HWn)

RN = Wall("RN", (FU0, RV1), (LU0, RV1), "N")                                                  # rear wing + flat block
srn = lambda u: FU0 - u
skin(RN, Z_STRIP_E - 0.10, Z_RW_TOP, WHITE, s0=0.0, s1=srn(RU0), topcap=False)
skin(RN, Z_STRIP_E - 0.10, Z_FLAT, WHITE, s0=srn(RU0), s1=RN.L + OFF)
RN.rect_z(RN.mb, 0.0, srn(RU0), 0.0, OFF, Z_RW_TOP, 1, WHITE)
frieze(RN, 0.0, srn(RU0), 13.20, Z_RW_TOP - 0.02)
emit_wall(RN)

# ================================================================== WEST (the lot and the rear yard)
SWw = Wall("SW", (W_, N_), (W_, -7.60), "W")                                                  # Ali Baba strip
skin(SWw, Z_BASE, Z_STRIP_W, WHITE, s0=0.0, s1=SWw.L)
SWw.box(SWw.mb, 0.0, SWw.L, -0.10, OFF + 0.04, Z_STRIP_W, Z_STRIP_W + 0.08, METAL, "FTDB")     # metal cap
for sc in (2.4, 2.6):
    SWw.box(SWw.db, sc - 0.04, sc + 0.04, OFF, OFF + 0.08, Z_LOT, Z_STRIP_W - 0.1, METAL, "FLR")  # conduit
emit_wall(SWw)

YW = Wall("YW", (W_, -7.60), (W_, -12.40), "W")                                               # yard wall
Z_YW = Z(MS["WEST_WALL"][4])
skin(YW, Z_BASE, Z_YW, WHITE, s0=0.0, s1=YW.L + OFF, caps="R")
YW.box(YW.mb, 0.0, YW.L + OFF + 0.04, -0.69, OFF + 0.04, Z_YW, Z_YW + 0.06, METAL, "FTDBR")
emit_wall(YW)

SS = Wall("SS", (W_ + 0.65, -7.60), (LU0, -7.60), "W")                                        # strip S face over the low roof
skin(SS, 8.40, strip_top(3.0, -7.6) + H0, WHITE, s0=0.0, s1=SS.L)
emit_wall(SS)

LS = Wall("LS", (1.50, -10.60), (LU0, -10.60), "W")                                           # low roof S face (yard)
skin(LS, Z_BASE, Z(MS["LOW_ROOF"][5]), WHITE, s0=0.0, s1=LS.L)
LS.box(LS.mb, 0.0, LS.L, -0.05, OFF + 0.05, Z(MS["LOW_ROOF"][5]) - 0.02, Z(MS["LOW_ROOF"][5]) + 0.06, METAL, "FTDLR")
emit_wall(LS)

FW = Wall("FW", (LU0, RV1), (LU0, LV0), "W")                                                  # rear flat block W face
sfw = lambda v: RV1 - v
door(FW, sfw(-10.85), sfw(-11.75), Z_YARD, Z_YARD + 2.10, Z_YARD + 2.10, m_leaf=DARK, transom=False)
FW.box(FW.mb, sfw(-10.85) - 0.10, sfw(-11.75) + 0.10, OFF, OFF + 0.35, Z_BASE, Z_YARD - 0.01, CAST, "FTLR")  # step
for v0, v1 in ((-8.20, -9.00), (-10.85, -11.65)):
    window(FW, sfw(v0), sfw(v1), 11.20, 12.50, bars_z=[11.85])
skin(FW, Z_BASE, Z_FLAT, WHITE, s0=0.0, s1=FW.L + OFF)
for sc in (sfw(-10.35), sfw(-10.50)):
    FW.box(FW.db, sc - 0.04, sc + 0.04, OFF, OFF + 0.08, Z_YARD, Z_FLAT - 0.10, METAL, "FLR")   # service pipes
emit_wall(FW)

# ================================================================== ROOFS
RM = MB()
# flat block: metal cap round the parapet (W, N, S edges)
zc0, zc1 = Z_FLAT - 0.04, Z_FLAT + 0.06
gbox(RM, LU0 - OFF - 0.04, LU0 + 0.15, LV0 - OFF - 0.04, RV1 + OFF + 0.04, zc0, zc1, METAL)
gbox(RM, LU0 + 0.15, RU0, RV1 - 0.15, RV1 + OFF + 0.04, zc0, zc1, METAL)
gbox(RM, LU0 + 0.15, RU0, LV0 - OFF - 0.04, LV0 + 0.15, zc0, zc1, METAL)
emit(RM, "F_Roofs_caps", "ROOFS")

RS = MB()
# Ali Baba strip roof: a row of 7 low skylight curbs along the BAO wall (Google 3D), dark glazed tops
for uc in (3.5, 7.0, 10.5, 14.0, 17.5, 21.0, 24.5):
    zr = strip_top(uc, -1.3) + H0
    gbox(RS, uc - 0.60, uc + 0.60, -1.60, -1.00, zr - 0.05, zr + 0.22, METAL, "NESW")
    gbox(RS, uc - 0.55, uc + 0.55, -1.55, -1.05, zr + 0.22, zr + 0.25, GLASS, "TNESW")
# chimney caps (light concrete), a flue on N2, the vent stack on the front hip's south slope
for nm in ("M_Chimney_N1", "M_Chimney_N2", "M_Chimney_R"):
    u0, u1, v0, v1, _, ht = MS["CHIMNEYS"][nm]
    gbox(RS, u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, Z(ht), Z(ht) + 0.10, CAST)
u0, u1, v0, v1, _, ht = MS["CHIMNEYS"]["M_Chimney_N2"]
gbox(RS, (u0 + u1) / 2 - 0.10, (u0 + u1) / 2 + 0.10, (v0 + v1) / 2 - 0.10, (v0 + v1) / 2 + 0.10,
     Z(ht) + 0.10, Z(ht) + 0.55, METAL)
VU, VV = 25.90, -11.45
z_roof = Z(MS["FRONT_EAVE_H"]) + MS["FRONT_K"] * min(VV - (FV0 - 0.25), (FU1 + 0.25) - VU)
gbox(RS, VU - 0.05, VU + 0.05, VV - 0.05, VV + 0.05, z_roof - 0.20, z_roof + 1.00, METAL, "TNESW")
emit(RS, "F_Roof_details", "ROOFS")

RD = MB()
# rooftop unit louvres / fan grilles (detail on the massing units)
for n, (u0, u1, v0, v1, top_) in MS["UNITS"].items():
    zt = Z(top_)
    zb = strip_top(u0, v0) + H0 + 0.12
    P0, P1 = Vector((*G(u0 + 0.20, v0 - 0.012), 0)), Vector((*G(u1 - 0.20, v0 - 0.012), 0))
    RD.face([P0 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zt - 0.20)),
             P0 + Vector((0, 0, zt - 0.20))], Vector((*G(0, -1), 0)) - Vector((*G(0, 0), 0)), DARK)
    r = min(0.4, (min(u1 - u0, v1 - v0)) * 0.35)
    fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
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
print("STAIR rise", round(RISE, 3), "tread", round(TREAD, 3))
for nm, tx in SIGNS:
    print("SIGN", nm, repr(tx))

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
