# S Craig St storefront, Caliban Book Shop + the "410" dentist bay (OSM way/324870284, retail, NOT CMU): facades and
# roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_410.blend \
#       --python blender/reference/craig_410/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_410_MASSING, no verify / save), then rebuilds M_Main with a small NE notch
#    (u > 27.90, v > 13.75): at the front the roof returns stop at v 13.7-13.8 (u 28-29.5, _pts.npy) and the street
#    views put the dentist bay's north pier at v ~13.0-13.4, with the white neighbour's red exterior stair in the strip
#    north of it. West of u 27.9 the neighbour's eave hides the line, so the massing's 14.45 stays there.
# 2. rebuilds every other child collection of CRAIG_410 (FACADE_E/S/W/N, ROOFS, TRIM_DETAIL, SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
# Walls get a skin OFF proud of the massing face, so the massing stays the shadow / collider core.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Sep 2026 from the east kerb of
# S Craig St: the 411 S Craig pano (frontal, headings 262 / 290 / 300 at fov 20-32; camera fitted at u 39.9 v 5.6 from
# the S edge, the box corners and the vertical-fov focal length, residual ~8 px), the pano south of it (heading 300:
# the S pier and its return, the raised box's S side) and the 404 S Craig pano (headings 228-245: the sign, the
# goosenecks, the dentist bay, the box's N side); Google satellite / 3D top-down for the roof curbs and seams.
# Heights: Z = 7.61 + (320 - y_px) / 107 at the 411 pano (camera Z from the coping at 8.73), checked against the
# sidewalk (5.3) and the box top (9.97 lidar).
#   EAST (S Craig St front), south to north:
#   - dark brick pier v -0.40..0.05 (its south return shows from the SE);
#   - display bay v 0.05..3.50: two-lite plate glass in a light aluminium frame (low transom bar), dark brick base,
#     plain navy fascia, light metal coping cap;
#   - the raised box v 3.50..9.82 (lidar 3.5..9.8): dark brick corner piers rising to its top at 9.97; between them the
#     navy-painted Caliban storefront: a narrow recessed brown wood door (v 3.90..4.29, half hidden by the lamp post),
#     navy pilasters, two big windows with transoms, the RED door with a glazed upper half (v 6.20..7.05), and a light
#     framed glass door with a brown kick panel (v 8.80..9.36); navy sign fascia with gold letters (CALIBAN BOOK SHOP /
#     Used & Rare Books Bought & Sold, read in pieces through the tree from three panos) under a projecting navy
#     cornice; above it the light grey rendered face of the box with a projecting top band and four gooseneck lamps;
#   - the "410" dentist bay v 9.82..13.30 (part of THIS building: one storey, the white neighbour's south wall rises
#     behind it): brown wood-framed shop window, a dark-framed glass door, the aluminium "410" door, a black sign
#     (410 Mario Czonstkowsky, DMD / PRACTICE LIMITED TO ENDODONTICS) over a white one (LiveWell DENTISTRY of Oakland),
#     a white cornice cap;
#   - dark brick north pier v 13.30..13.75.
#   SOUTH: party wall; the west part (u < 6, no neighbour) and the front pier return are skinned.
#   WEST (rear, car park) and the NW notch: plain painted block with a light coping (no openings could be seen).
#   ROOF: dark membrane, white-sealed seams, six light flush skylight curbs + one hatch, three RTUs, two vents.
# Frames: G = building grid (massing.py): u east (toward S Craig St), v north, TH 4.7 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_410", "CRAIG_410"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
W_, E_, S_, N_ = MS["W_"], MS["E_"], MS["S_"], MS["N_"]
NU, NV = MS["NOTCH_U"], MS["NOTCH_V"]
Z_BASE = MS["Z_BASE"]
hb = MS["hb"]
PARA_TOP, PARA_W = MS["PARA_TOP"], MS["PARA_W"]
Z_COPE = Z(PARA_TOP)                                # 8.73
roof = MS["roof"]                                   # h above H0 (massing frame), NOT world Z


def rz(u, v):
    """world Z of the roof membrane at grid (u, v)"""
    return Z(roof(u, v))


BX0, BX1, BV0, BV1, BTOP = MS["FRONT_BOX"]
Z_BOX = Z(BTOP)                                     # 9.97

OFF, GW = 0.12, 0.02                   # skin / glass plane (w, metres outward of the massing wall)

DBRICK, NAVY, STUCCO, METAL = "MAT_DarkBrick", "MAT_PaintNavy", "MAT_Stucco", "MAT_MetalGrey"
GLASS, DARK, SILVER, RED = "MAT_GlassDark", "MAT_MullionDark", "MAT_MullionSilver", "MAT_DoorRed"
WOODDOOR, COPING, WHITE = "MAT_WoodDarkBrown", "MAT_MetalCoping", "MAT_TrimWhite"
SIGND, SIGNW, MASON, MEMB = "MAT_SignDark", "MAT_SignWhite", "MAT_PaintedMasonry", "MAT_RoofMembraneDark"
CURB = "MAT_RoofMembraneLight"

# ------------------------------------------------------------------ 1. NE notch in M_Main (massing)
NE_U, NE_V = 27.90, 13.75
mcoll = bpy.data.collections[TOP + "_MASSING"]
old = bpy.data.objects.get("M_Main")
if old is not None:
    me = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
POLY2 = [(W_, S_), (E_, S_), (E_, NE_V), (NE_U, NE_V), (NE_U, N_), (NU, N_), (NU, NV), (W_, NV)]
# edges: 0 S (party; exposed for u < 6), 1 E (S Craig St), 2 NE-notch S side (faces N), 3 NE-notch W side (faces E),
#        4 N (party), 5 NW-notch E side (faces W), 6 NW-notch S side (faces N), 7 W (rear)
n2 = len(POLY2)
rings = [(hb, [0.0] * n2), (PARA_TOP, [0.0] * n2), (PARA_TOP, [PARA_W] * n2), (roof, [PARA_W] * n2)]
MS["loft"]("M_Main", POLY2, rings, [MASON, MEMB], lambda r, k: 0, 1)

# ------------------------------------------------------------------ 2. clean the previous facade pass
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


mat(DBRICK, (0.16, 0.15, 0.15), 0.85)                     # charcoal brick piers (shared name)
mat(NAVY, (0.09, 0.11, 0.22), 0.6)                        # navy storefront paint (= craig_211)
mat(STUCCO, (0.72, 0.71, 0.67), 0.85)                     # light grey render, face of the raised box
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark shop glazing (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                  # dark frames, goosenecks (shared)
mat(SILVER, (0.78, 0.79, 0.80), 0.35, 0.5)                # light aluminium storefront frames (shared)
mat(RED, (0.55, 0.09, 0.08), 0.5)                         # Caliban's red door (shared name)
mat(WOODDOOR, (0.20, 0.11, 0.07), 0.7)                    # brown wood door / window frame (shared)
mat(COPING, (0.78, 0.78, 0.76), 0.5, 0.5)                 # light metal coping (shared)
mat(WHITE, (0.88, 0.88, 0.86), 0.6)                       # white cornice cap, roof seams (shared)
mat(SIGND, (0.07, 0.07, 0.08), 0.5)                       # black sign panel
mat(SIGNW, (0.90, 0.91, 0.91), 0.5)                       # white sign panel
mat(CURB, (0.55, 0.56, 0.56), 0.85)                       # light grey skylight / hatch curb panels (top-down)
for n in (MASON, MEMB, METAL):
    assert n in bpy.data.materials, n                     # from massing.py
# the raised front box reads as one rendered volume (its S / N / W sides above the roof are the same grey render)
_fb = bpy.data.objects["M_FrontBox"].data
_fb.materials[0] = bpy.data.materials[STUCCO]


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


def solid(W, a, b, z0, z1, m, w1=OFF, sides="FTDLR"):
    """opaque infill / pier / band from the massing face out to w1"""
    W.box(W.mb, a, b, 0.0, w1, z0, z1, m, sides)


def glass_opening(W, a, b, za, zt, m_frame, fw=0.06, bars_z=(), bars_s=()):
    """fixed shop glazing a..b, za..zt: glass at GW, frame on it (the surrounding solids form the reveals)"""
    W.rect_w(W.mb, a, b, za, zt, GW, GLASS)
    frame(W, a, b, za, zt, fw=fw, bars_z=bars_z, bars_s=bars_s, m=m_frame)


def threshold(W, a, b, zs):
    W.box(W.mb, a, b, 0.0, OFF + 0.01, zs - 0.06, zs + 0.01, DARK, "FTLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def sign(W, name, a, b, z0, z1, text, m, w0, d):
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


# ------------------------------------------------------------------ the S Craig St sidewalk (DEM 0.5 m out)
_WALK = [(-0.4, 5.22), (0.5, 5.22), (2.0, 5.26), (3.5, 5.31), (5.0, 5.35), (6.5, 5.37), (8.0, 5.37), (9.5, 5.37),
         (11.0, 5.48), (12.5, 5.52), (13.5, 5.55), (14.3, 5.56)]


def walk(v):
    for (v0, z0), (v1, z1) in zip(_WALK, _WALK[1:]):
        if v <= v1:
            t = min(max((v - v0) / (v1 - v0), 0.0), 1.0)
            return z0 + (z1 - z0) * t
    return _WALK[-1][1]


def sill(a, b):
    """door sill on the sidewalk: the higher end of the doorway + 0.02"""
    return round(max(walk(a), walk(b)) + 0.02, 3)


# ================================================================== EAST: the S Craig St front
E = Wall("E", (E_, S_), (E_, NE_V), "E")
se = lambda v: v - S_
PROUD = OFF + 0.03                                  # piers stand 3 cm proud of the infill

# ---- south pier (dark brick) + the display bay
solid(E, se(-0.40), se(0.05), Z_BASE, 8.55, DBRICK, PROUD)
SB0, SB1 = 0.05, 3.50
Z_SBW0, Z_SBW1 = 5.46, 7.87                         # display glass bottom / head (fascia bottom)
solid(E, se(SB0), se(SB1), Z_BASE, Z_SBW0, DBRICK)                                   # low dark base
glass_opening(E, se(SB0), se(SB1), Z_SBW0, Z_SBW1, SILVER, fw=0.06, bars_z=[6.04], bars_s=[se(1.68)])
solid(E, se(SB0), se(SB1), Z_SBW1, 8.55, NAVY)                                       # plain navy fascia
# light metal coping cap over the pier and the display bay (returns round the S corner)
E.box(E.mb, se(-0.40) - 0.04, se(SB1), 0.0, PROUD + 0.05, 8.55, 8.78, COPING, "FTDL")

# ---- raised box: corner piers to its top
BP_S, BP_N = (3.50, 3.90), (9.42, 9.82)
solid(E, se(BP_S[0]), se(BP_S[1]), Z_BASE, Z_BOX, DBRICK, PROUD)
solid(E, se(BP_N[0]), se(BP_N[1]), Z_BASE, Z_BOX, DBRICK, PROUD)

# ---- Caliban storefront (navy), v 3.90..9.42
Z_CW0, Z_CW1, Z_CTR = 5.76, 7.84, 7.27             # window glass bottom / head, transom bar
Z_FAS0, Z_FAS1, Z_COR1 = 7.91, 8.74, 8.93           # sign fascia bottom / top, cornice top
# recessed brown wood door (half hidden by the lamp post in every pano)
RD = (3.90, 4.29)
zs = sill(*RD)
E.rect_w(E.mb, se(RD[0]), se(RD[1]), zs, 7.60, 0.04, WOODDOOR)
frame(E, se(RD[0]), se(RD[1]), zs, 7.60, fw=0.05, w=0.04, m=DARK)
E.box(E.db, se(RD[0]) + 0.05, se(RD[0]) + 0.08, 0.04, 0.10, zs + 0.95, zs + 1.08, DARK, "FTDLR")   # knob
solid(E, se(RD[0]), se(RD[1]), 7.60, Z_FAS0, NAVY)
threshold(E, se(RD[0]), se(RD[1]), zs)
# kick panels + windows
WIN_C = [(4.57, 5.87, 5.25), (7.50, 8.70, 8.10)]    # (v0, v1, mullion v)
for v0, v1, vm in WIN_C:
    solid(E, se(v0), se(v1), Z_BASE, Z_CW0, NAVY)
    glass_opening(E, se(v0), se(v1), Z_CW0, Z_CW1, NAVY, fw=0.07, bars_z=[Z_CTR], bars_s=[se(vm)])
    solid(E, se(v0), se(v1), Z_CW1, Z_FAS0, NAVY)
    E.box(E.db, se(v0) - 0.02, se(v1) + 0.02, OFF, OFF + 0.06, Z_CW0 - 0.06, Z_CW0, NAVY, "FTDLR")   # sill
# pilasters (navy, proud, with a capital under the fascia)
for v0, v1 in ((4.29, 4.57), (5.87, 6.20), (7.05, 7.50), (8.70, 8.80)):
    solid(E, se(v0), se(v1), Z_BASE, Z_FAS0, NAVY, OFF + 0.05)
    E.box(E.db, se(v0) - 0.03, se(v1) + 0.03, OFF + 0.05, OFF + 0.08, Z_FAS0 - 0.12, Z_FAS0, NAVY, "FTDLR")
# red door: solid red leaf with a glazed upper half, glazed transom over it
RDR = (6.20, 7.05)
zs = sill(*RDR)
a, b = se(RDR[0]), se(RDR[1])
E.rect_w(E.mb, a, b, zs, 7.55, 0.04, RED)
E.rect_w(E.db, a + 0.13, b - 0.13, zs + 1.05, 7.40, 0.046, GLASS)                     # upper glazing
for (x0, x1, z0, z1) in ((a, a + 0.13, zs, 7.55), (b - 0.13, b, zs, 7.55), (a + 0.13, b - 0.13, 7.40, 7.55),
                         (a + 0.13, b - 0.13, zs + 0.92, zs + 1.05)):
    E.box(E.db, x0, x1, 0.04, 0.07, z0, z1, RED, "FTDLR")                           # stiles / rails
E.box(E.db, a + 0.13, b - 0.13, 0.04, 0.06, zs + 0.15, zs + 0.85, RED, "FTDLR")      # lower raised panel
E.box(E.db, b - 0.20, b - 0.16, 0.07, 0.13, zs + 0.95, zs + 1.10, SILVER, "FTDLR")   # handle
glass_opening(E, a, b, 7.55, Z_CW1, NAVY, fw=0.05)
solid(E, a, b, Z_CW1, Z_FAS0, NAVY)
threshold(E, a, b, zs)
# light-framed glass door with a brown kick panel (north end of the storefront) + its grey jamb strip
GD = (8.80, 9.36)
zs = sill(*GD)
a, b = se(GD[0]), se(GD[1])
E.rect_w(E.mb, a, b, zs, 7.60, 0.04, GLASS)
E.box(E.db, a + 0.06, b - 0.06, 0.04, 0.06, zs, zs + 0.75, WOODDOOR, "FTDLR")
frame(E, a, b, zs, 7.60, fw=0.07, w=0.04, m=SILVER)
E.box(E.db, a + 0.12, b - 0.12, 0.10, 0.13, zs + 0.98, zs + 1.03, SILVER, "FTD")     # push bar
glass_opening(E, a, b, 7.60, Z_CW1, SILVER, fw=0.05)
solid(E, a, b, Z_CW1, Z_FAS0, NAVY)
threshold(E, a, b, zs)
solid(E, se(9.36), se(BP_N[0]), Z_BASE, Z_FAS0, SILVER)
# sign fascia, cornice, the rendered box face above with its projecting top band
CAL0, CAL1 = BP_S[1], BP_N[0]
solid(E, se(CAL0), se(CAL1), Z_FAS0, Z_FAS1, NAVY, OFF + 0.05)
sign(E, "SIGN_1", se(CAL0) + 0.20, se(CAL1) - 0.20, Z_FAS0 + 0.06, Z_FAS1 - 0.06,
     "CALIBAN BOOK SHOP\n^Used & Rare Books Bought & Sold", NAVY, OFF + 0.05, 0.02)
solid(E, se(CAL0), se(CAL1), Z_FAS1, Z_COR1 - 0.05, NAVY, OFF + 0.20)                # cornice
solid(E, se(CAL0), se(CAL1), Z_COR1 - 0.05, Z_COR1, NAVY, OFF + 0.24)                # cornice cap
Z_BAND = 9.55
solid(E, se(CAL0), se(CAL1), Z_COR1, Z_BAND, STUCCO)
solid(E, se(CAL0), se(CAL1), Z_BAND, Z_BOX - 0.06, STUCCO, 0.30)                    # projecting top band
# four gooseneck sign lamps hanging off the band
for vg in (4.75, 5.95, 7.40, 8.65):
    sg = se(vg)
    E.box(E.db, sg - 0.025, sg + 0.025, 0.30, 0.62, Z_BOX - 0.20, Z_BOX - 0.15, DARK, "FTDLR")   # arm
    E.box(E.db, sg - 0.025, sg + 0.025, 0.58, 0.63, Z_BOX - 0.40, Z_BOX - 0.15, DARK, "FTDLR")   # drop
    E.box(E.db, sg - 0.14, sg + 0.14, 0.48, 0.74, Z_BOX - 0.52, Z_BOX - 0.40, DARK, "FTDLRB")   # shade

# ---- "410" dentist bay, v 9.82..13.30, and the north pier
Z_DW0, Z_DW1, Z_DTR = 5.95, 7.88, 7.60
DW = (9.88, 11.35)
solid(E, se(BP_N[1]), se(DW[0]), Z_BASE, Z_DW1, DBRICK)                              # jamb
solid(E, se(DW[0]), se(DW[1]), Z_BASE, Z_DW0, DBRICK)                                # brick base
glass_opening(E, se(DW[0]), se(DW[1]), Z_DW0, Z_DW1, WOODDOOR, fw=0.08, bars_z=[Z_DTR])
for v0, v1 in ((11.35, 11.40), (12.25, 12.30)):
    solid(E, se(v0), se(v1), Z_BASE, Z_DW1, DARK)                                    # mullion posts
for (v0, v1), mf in (((11.40, 12.25), DARK), ((12.30, 13.25), SILVER)):
    zs = sill(v0, v1)
    a, b = se(v0), se(v1)
    E.rect_w(E.mb, a, b, zs, Z_DTR, 0.04, GLASS)
    frame(E, a, b, zs, Z_DTR, fw=0.08, w=0.04, m=mf)
    E.box(E.db, a + 0.10, a + 0.13, 0.08, 0.13, zs + 0.85, zs + 1.25, SILVER, "FTDLR")   # pull
    glass_opening(E, a, b, Z_DTR, Z_DW1, mf, fw=0.05)
    threshold(E, a, b, zs)
solid(E, se(13.25), se(13.30), Z_BASE, Z_DW1, SILVER)
solid(E, se(BP_N[1]), se(13.30), Z_DW1, 7.97, DARK)                                  # head
sign(E, "SIGN_3", se(BP_N[1]), se(13.30), 7.97, 8.24, "LiveWell DENTISTRY of Oakland", SIGNW, 0.0, OFF + 0.05)
sign(E, "SIGN_2", se(BP_N[1]), se(13.30), 8.24, 8.58,
     "410 Mario Czonstkowsky, DMD\n^^PRACTICE LIMITED TO ENDODONTICS", SIGND, 0.0, OFF + 0.08)
solid(E, se(13.30), se(NE_V), Z_BASE, 8.58, DBRICK, PROUD)                           # north pier
E.box(E.mb, se(BP_N[1]), se(NE_V) + 0.04, 0.0, OFF + 0.18, 8.58, 8.79, WHITE, "FTDR")   # white cornice cap
emit_wall(E)

# ================================================================== SOUTH: front pier return + the exposed west end
SR = Wall("SR", (E_ - 1.20, S_), (E_, S_), "S")
SR.box(SR.mb, 0.0, SR.L + PROUD, 0.0, OFF, Z_BASE, 8.55, DBRICK, "FTL")
SR.box(SR.mb, 0.0, SR.L + PROUD + 0.05, 0.0, OFF + 0.04, 8.55, 8.78, COPING, "FTD")
emit_wall(SR)

# ================================================================== WEST (rear): painted block. The exposed west end of the S wall
# (u < 6) and the NW-notch faces are plain painted block too and stay the massing faces (MAT_PaintedMasonry).
# the rear wall stays the massing face (no skin, flush coping): its edge cells are real roof only 2.0-2.5 m above the
# raised car park, and a proud skin pushes two more of them into the verify's model-only count
Ww = Wall("W", (W_, NV), (W_, S_), "W")
for k in range(1, int(Ww.L / 2.4) + 1):                                    # faint control joints in the block
    Ww.box(Ww.db, k * 2.4 - 0.01, k * 2.4 + 0.01, 0.0, 0.012, Z_BASE + 0.3, Z_COPE - 0.1, DARK, "F")
emit_wall(Ww)

# ================================================================== NE notch (faces the neighbour's stair): dark brick
NEa = Wall("NEa", (E_, NE_V), (NE_U, NE_V), "N")
NEa.box(NEa.mb, -PROUD, NEa.L + OFF, 0.0, OFF, Z_BASE, Z_COPE, DBRICK, "FTLR")
emit_wall(NEa)
NEb = Wall("NEb", (NE_U, NE_V), (NE_U, N_), "E")
NEb.box(NEb.mb, OFF, NEb.L, 0.0, OFF, Z_BASE, Z_COPE, DBRICK, "FTL")
emit_wall(NEb)


# ================================================================== ROOFS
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
co = OFF + 0.04
# light metal coping on the main parapet ring: overhangs the skinned faces; flush on the front (its caps are part of
# the facade) and on the N party wall
outer = MS["offset_ring"](POLY2, [-0.005, -0.005, -co, -co, -0.005, -0.005, -0.005, -0.005])   # 5 mm proud: no z-fight
inner = MS["offset_ring"](POLY2, [PARA_W + 0.03] * n2)
ring_solid(RM, outer, inner, Z_COPE - 0.04, Z_COPE + 0.05, COPING)
# coping on the raised box (covers the projecting top band at the front)
BOXP = [(BX0, BV0), (E_ - 0.02, BV0), (E_ - 0.02, BV1), (BX0, BV1)]
ring_solid(RM, MS["offset_ring"](BOXP, [-0.04, -0.33, -0.04, -0.04]), MS["offset_ring"](BOXP, [0.22] * 4),
           Z_BOX - 0.06, Z_BOX + 0.04, COPING)
# flush skylight / hatch curbs (light panels in white-sealed curbs, Google top-down; < 0.15 m, below lidar noise)
CURBS = [(5.70, 8.40, 8.00, 12.40), (11.90, 14.40, 9.50, 12.60), (17.40, 19.90, 8.70, 13.20),
         (6.50, 9.30, 0.90, 5.30), (12.50, 15.50, 1.40, 5.60), (18.20, 20.60, 2.20, 6.40), (10.00, 11.30, 10.20, 11.40)]
for u0, u1, v0, v1 in CURBS:
    zr = max(rz(u0, v0), rz(u1, v0), rz(u0, v1), rz(u1, v1))
    gbox(RM, u0, u1, v0, v1, zr - 0.05, zr + 0.10, WHITE, "NESW")                        # white-sealed curb sides
    # curb rim: a 0.12 m ring, so the panel is the only face inside it (no coplanar rim / panel overlap)
    rect = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    ring_solid(RM, rect, MS["offset_ring"](rect, [0.12] * 4), zr + 0.10, zr + 0.12, WHITE)
    gbox(RM, u0 + 0.12, u1 - 0.12, v0 + 0.12, v1 - 0.12, zr + 0.10, zr + 0.11, CURB, "T")   # panel, 1 cm below the rim
emit(RM, "F_Roofs", "ROOFS")

# roof seams (white sealant lines), RTU louvres, vent caps (detail)
RD_ = MB()
SEAMS_U = [(1.10, 22.20, 13.30), (1.10, 27.0, 7.00)]                 # (u0, u1, v): E-W seams
SEAMS_V = [(22.40, -0.15, 14.20), (25.30, -0.15, 14.20), (16.60, 0.40, 13.30)]   # (u, v0, v1): N-S seams
for u0, u1, v in SEAMS_U:
    zr = max(rz(u0, v), rz(u1, v))
    gbox(RD_, u0, u1, v - 0.04, v + 0.04, zr - 0.01, zr + 0.012, WHITE, "TNS")
for u, v0, v1 in SEAMS_V:
    zr = max(rz(u, v0), rz(u, v1))
    gbox(RD_, u - 0.04, u + 0.04, v0, v1, zr - 0.01, zr + 0.012, WHITE, "TEW")
UN = {nm: (a0, a1, b0, b1, t) for nm, a0, a1, b0, b1, t in MS["UNITS"]}
for nm in ("M_RTU_1", "M_RTU_2", "M_RTU_3"):
    u0, u1, v0, v1, t = UN[nm]
    zt = Z(t)
    zb = rz(u0, v0) + 0.15
    P0, P1 = Vector((*G(u0 + 0.15, v1 + 0.012), 0)), Vector((*G(u1 - 0.15, v1 + 0.012), 0))   # louvre on the N face
    RD_.face([P0 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zb + 0.10)), P1 + Vector((0, 0, zt - 0.25)),
              P0 + Vector((0, 0, zt - 0.25))], Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0)), DARK)
    r = min(0.4, min(u1 - u0, v1 - v0) * 0.33)
    fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
    gbox(RD_, fu - r, fu + r, fv - r, fv + r, zt, zt + 0.02, DARK, "T")                    # fan grille
for nm in ("M_Vent_1", "M_Vent_2"):
    u0, u1, v0, v1, t = UN[nm]
    gbox(RD_, u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, Z(t), Z(t) + 0.06, METAL, "TDNESW")  # rain cap
emit(RD_, "F_Roof_detail", DETAIL, collide=False)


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
