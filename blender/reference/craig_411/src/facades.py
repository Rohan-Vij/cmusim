# 411 South Craig Street (Grapow Asian Street Food; OSM way/172662340, NOT CMU): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_411.blend \
#       --python blender/reference/craig_411/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_411_MASSING, no verify / save), then
#    - splits M_Main into M_Base (L-shaped, base .. the passage soffit, Z 8.55) + M_Main (full footprint, soffit .. roof
#      plane), so the recessed entrance passage at the north end of the front (s 0.20..2.84, 3.0 m deep) is open and
#      walkable up to its door; the roof plane and the footprint seen from above are unchanged;
#    - rebuilds M_Pediment from the street views: 3.6 m wide (v -6.90..-3.30, not 4.6), eaves Z 13.00, peak 13.64,
#      sitting on the cornice crown (Z 12.85) with its tympanum face 0.18 m proud of the wall. It still fits the lidar
#      profile (7.79 / 7.72 model vs 7.81 / 7.81 lidar at v -6.25 / -3.75).
# 2. rebuilds every other child collection of CRAIG_411 (FACADE_W/E/S, ROOFS, TRIM_DETAIL, ROOF_DETAIL, SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Sep 2026 from the west kerb of
# S Craig St opposite the building (pano ApjC4..., heading 85 fov 75 and heading 78 fov 45, pitch 4: near frontal) and
# the pano at 416 S Craig (heading 45: the south party wall with its mural, the SW chimney pier, the cornice return).
# Scale: the front fills 467 px for the lidar's 7.36 m (63.5 px/m) in the wide view and 700 px (95 px/m) in the narrow
# one; heights from a linear fit between the sidewalk (DEM 4.95 at mid-front) and the cornice crown (12.85: the
# pediment peak 13.64 lidar minus its 0.72 m photo height; the parapet then lands on the lidar 13.14).
#   WEST (S Craig St), north to south (s = distance from the N corner = -1.25 - v):
#   - s 0..0.20 brick pier; s 0.20..2.84 the open entrance passage (dark grey, the door at its back, white fascia over);
#   - s 2.84..7.05 the Grapow shop front: white surround and fascia (Z 8.10..9.55) with the green-bordered GRAPOW /
#     ASIAN STREET FOOD sign, a three-light window (mullions s 4.32, 5.42; Z 6.55..8.10) over a dark sill and the
#     orange noodle-mural bulkhead (green ASIAN STREET FOOD tag bottom right), "411" lettered on the left jamb;
#   - s 7.05..7.36 buff brick pier full height;
#   - dark grey belt course Z 9.55..9.72; three 1-over-1 sash windows (white frames, stone sills and lintels) centred
#     s 1.50 (behind the tree, on the symmetric axis), 3.85, 6.20, 1.20 x 1.65 m (Z 9.85..11.50);
#   - corbel band + a row of light stone blocks (Z 11.90..12.20); grey sheet-metal cornice Z 12.33..12.85 with
#     modillions and end consoles, returning round the S corner; the triangular pediment on the centre; buff brick
#     parapet to 13.14 with end piers (13.34 / 13.39 lidar) and a stone coping.
#   SOUTH (party wall over Union Grill's one-storey roof): buff brick (massing face); a white mural panel (peace sign,
#     heart, red figures) just behind the front, Z 9.4..12.3; flashing on the roof edge.
#   EAST (rear, service yard): dark grey painted masonry, one service door at grade (no pano; NOTES.md, low confidence).
#   ROOF: dark membrane (massing), flashing on the S / E edges, curb-fan hoods, unit louvres / grilles, the duct.
# Frames: G = building grid (massing.py): u east (away from S Craig St), v north, TH 5.0 deg; Z = world.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_411", "CRAIG_411"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
FRONT, REAR, NORTH = MS["FRONT"], MS["REAR"], MS["NORTH"]
south_v, roof = MS["south_v"], MS["roof"]          # roof(u, v) = h above H0 (massing frame)
Z_BASE, hb = MS["Z_BASE"], MS["hb"]
PARA_D = MS["PARA_D"]
Z_PARA = Z(MS["PARA_TOP"])                          # 13.14 street parapet
PIERS = MS["PIERS"]
dem_at = MS["dem_at"]

OFF, GW = 0.12, 0.04                   # skin plane / glass plane (w, metres outward of the massing wall)

BRICK, MASON, MEMB, METAL = "MAT_BrickBuff", "MAT_PaintedMasonry", "MAT_RoofMembraneDark", "MAT_MetalGrey"
CORN, WHITE, GLASS, DARK = "MAT_CorniceGrey", "MAT_TrimWhite", "MAT_GlassDark", "MAT_MullionDark"
STONE, SIGNW, GREEN, MURAL = "MAT_Concrete", "MAT_SignWhite", "MAT_SignGreen", "MAT_MuralOrange"

top = bpy.data.collections[TOP]
mcoll = bpy.data.collections[TOP + "_MASSING"]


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


mat(MASON, (0.30, 0.29, 0.28), 0.85)                     # dark grey painted masonry (shared, craig_410 / 414)
mat(WHITE, (0.86, 0.85, 0.81), 0.6)                      # white painted trim / storefront surround (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark glazing (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # black frames, door (shared)
mat(STONE, (0.62, 0.61, 0.58), 0.85)                     # stone sills / lintels / coping (shared MAT_Concrete)
mat(SIGNW, (0.90, 0.91, 0.91), 0.5)                      # sign panels (shared)
mat(GREEN, (0.13, 0.36, 0.22), 0.5)                      # Grapow green (sign border, mural tag)
mat(MURAL, (0.88, 0.44, 0.10), 0.8)                      # orange-yellow noodle mural on the bulkhead
for n in (BRICK, MEMB, METAL, CORN):
    assert n in bpy.data.materials, n                    # from massing.py


def drop(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ terrain sampler (REF_terrain, what the sim walks on)
import numpy as np
from mathutils.bvhtree import BVHTree

_TER = bpy.data.objects["REF_terrain"]
_TB = BVHTree.FromPolygons([_TER.matrix_world @ v.co for v in _TER.data.vertices],
                           [tuple(p.vertices) for p in _TER.data.polygons])


def ter_xy(x, y):
    h = _TB.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else dem_at(x, y)


def ter_g(u, v):
    return ter_xy(*G(u, v))


# ------------------------------------------------------------------ 1a. M_Main split for the entrance passage
P_S0, P_S1 = 0.20, 2.84                 # passage opening (s from the N corner)
NV0, NV1 = NORTH - P_S0, NORTH - P_S1   # its north / south side walls (v)
P_DEPTH = 3.0                           # door set back 3 m (dark passage in the frontal pano; depth estimated)
UB = FRONT + P_DEPTH                    # the back wall / door plane (u)
Z_SOFF = 8.55                           # passage soffit = bottom of the white fascia over it
# Passage floor (review defect 2): one plane fitted to the terrain inside the passage (u 0.88..4.0, v NV1..NV0), lifted
# so it is >= terrain + 0.01 everywhere (the terrain rises ~0.14 m from the SW to the NE corner of the passage).
_S = [(FRONT - OFF + (UB - FRONT + OFF) * i / 24, NV1 + (NV0 - NV1) * j / 16) for i in range(25) for j in range(17)]
_A = np.array([[1.0, u, v] for u, v in _S])
_T = np.array([ter_g(u, v) for u, v in _S])
_cf = np.linalg.lstsq(_A, _T, rcond=None)[0]
_cf[0] += float(np.max(_T - _A @ _cf)) + 0.01
zfl = lambda u, v: float(_cf[0] + _cf[1] * u + _cf[2] * v)          # passage floor top (world Z)
print("PASSAGE FLOOR plane", [round(float(x), 4) for x in _cf],
      "corners NW/NE/SE/SW", [round(zfl(u, v), 3) for u, v in ((FRONT - OFF, NV0), (UB, NV0), (UB, NV1),
                                                                 (FRONT - OFF, NV1))])
POLY = MS["POLY"]
POLY_L = [(FRONT, south_v(FRONT)), (REAR, south_v(REAR)), (REAR, NORTH), (FRONT, NORTH),
          (FRONT, NV0), (UB, NV0), (UB, NV1), (FRONT, NV1)]
drop("M_Main")
hs = Z_SOFF - H0
ob_b = MS["prism"]("M_Base", POLY_L, hb, hs, [BRICK, MASON], top_mat=0, side_mat=0)
for p in ob_b.data.polygons:                           # passage walls and back wall: dark grey paint
    c = ob_b.matrix_world @ p.center
    uu = (c.x - MS["OX"]) * MS["_c"] + (c.y - MS["OY"]) * MS["_s"]
    vv = -(c.x - MS["OX"]) * MS["_s"] + (c.y - MS["OY"]) * MS["_c"]
    if abs(p.normal.z) < 0.5 and FRONT + 0.01 < uu < UB + 0.01 and NV1 - 0.01 < vv < NV0 + 0.01:
        p.material_index = 1
ob_m = MS["prism"]("M_Main", POLY, hs, roof, [BRICK, MEMB, WHITE], top_mat=1, side_mat=0)
for p in ob_m.data.polygons:                           # the bottom face is the (light) passage soffit where it shows
    if p.normal.z < -0.5:
        p.material_index = 2

# ------------------------------------------------------------------ 1b. pediment rebuilt from the street views
PED_V0, PED_VP, PED_V1 = -6.90, -5.10, -3.30
Z_CROWN = 12.85
PED_E, PED_P = 13.00, 13.64
PED_W = OFF + 0.06                                     # tympanum face proud of the wall
drop("M_Pediment")
MS["gable"]("M_Pediment", FRONT - PED_W, FRONT + PARA_D,
            [(PED_V0, Z_CROWN - H0), (PED_V1, Z_CROWN - H0), (PED_V1, PED_E - H0), (PED_VP, PED_P - H0),
             (PED_V0, PED_E - H0)], [CORN])

# ------------------------------------------------------------------ 2. clean the previous facade pass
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

    def slab(s, mb, s0, z0, s1, z1, w0, w1, t, m):
        """sloped bar: bottom edge (s0, z0) -> (s1, z1), thickness t straight up, from w0 to w1 (raking cornice)"""
        A = [(s0, z0), (s1, z1), (s1, z1 + t), (s0, z0 + t)]
        ds, dz = s1 - s0, z1 - z0
        for w, sg in ((w1, 1), (w0, -1)):
            s.quad(mb, [(a, w, z) for a, z in A], (0, sg, 0), m)
        s.quad(mb, [(s0, w0, z0 + t), (s1, w0, z1 + t), (s1, w1, z1 + t), (s0, w1, z0 + t)], (-dz, 0, ds), m)
        s.quad(mb, [(s0, w0, z0), (s1, w0, z1), (s1, w1, z1), (s0, w1, z0)], (dz, 0, -ds), m)
        s.quad(mb, [(s0, w0, z0), (s0, w1, z0), (s0, w1, z0 + t), (s0, w0, z0 + t)], (-ds, 0, -dz), m)
        s.quad(mb, [(s1, w0, z1), (s1, w1, z1), (s1, w1, z1 + t), (s1, w0, z1 + t)], (ds, 0, dz), m)


# ------------------------------------------------------------------ skin with rectangular holes
def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF):
    """Flat skin at w_out from s0..s1, z0..z1, cut by W.holes (a, b, za, zt, nobot, rev); reveals (material rev) run
    back to the massing face (w 0)."""
    s0 = -OFF if s0 is None else s0
    s1 = W.L + OFF if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt, h[4], h[5] or m))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, nobot, rev in H:
        W.rect_z(W.mb, a, b, 0.0, w_out, zt, -1, rev)
        W.rect_s(W.mb, a, 0.0, w_out, za, zt, 1, rev)
        W.rect_s(W.mb, b, 0.0, w_out, za, zt, -1, rev)
        if not nobot:
            W.rect_z(W.mb, a, b, 0.0, w_out, za, 1, rev)


def hole(W, a, b, za, zt, nobot=False, rev=None):
    W.holes.append((a, b, za, zt, nobot, rev))


def frame(W, a, b, za, zt, m=DARK, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=()):
    """window frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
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


def gface(mb, pts, z, nrm, m):
    mb.face([Vector((*G(u, v), z(u, v) if callable(z) else z)) for u, v in pts], nrm, m)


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
W = Wall("W", (FRONT, NORTH), (FRONT, south_v(FRONT)), "W")
L = W.L                                                 # 7.36
sv_ = lambda s: NORTH - s
SF0, SF1 = 2.84, 7.05                                   # Grapow front (white surround) s range
GL0, GL1, GL_Z0, GL_Z1 = 3.18, 6.55, 6.55, 8.10         # shop window glass
MULL = (4.32, 5.42)
Z_BULK, Z_FAS0, Z_FAS1 = 6.45, 8.10, 9.55               # mural bulkhead top / fascia bottom / top
Z_BELT0, Z_BELT1 = 9.55, 9.72                           # dark belt course
UP_C, UP_W, UP_Z = (1.50, 3.85, 6.20), 1.20, (9.85, 11.50)
Z_CORB, Z_BLK = (11.90, 12.00), (12.02, 12.20)
Z_FRZ, Z_MOD, Z_CRN = (12.33, 12.55), (12.45, 12.62), (12.62, Z_CROWN)
CRN_P = 0.33                                            # crown projection past the skin (0.45 past the massing wall;
#                                                         lidar front edge u 0.64..0.9)

# --- entrance passage: opening, floor slab, back wall with the door, a soffit light
hole(W, P_S0, P_S1, Z_BASE, Z_SOFF, nobot=True, rev=MASON)
fl = MB()
gprism(fl, [(FRONT - OFF, NV1), (UB, NV1), (UB, NV0), (FRONT - OFF, NV0)], Z_BASE, zfl, STONE)
emit(fl, "F_Passage_floor", "FACADE_W")


def sill_at(W, a, b, w=0.10):
    """door sill on a passage wall: the floor plane under both jambs (a little in front of the wall) + 0.01"""
    pts = [W.P(x, w, 0.0) for x in (a, b)]
    zs = []
    for p in pts:
        uu = (p.x - MS["OX"]) * MS["_c"] + (p.y - MS["OY"]) * MS["_s"]
        vv = -(p.x - MS["OX"]) * MS["_s"] + (p.y - MS["OY"]) * MS["_c"]
        zs.append(zfl(uu, vv))
    return max(zs) + 0.01, min(zs)


# Back wall (review defect 1): the upstairs stair door to Phantom of the Attic Comics (2nd floor; their listings give
# 411 S Craig St, 2nd floor). A plain dark door ~1.0 x 2.2 m at the N end of the back wall. ESTIMATE: the back of the
# passage is dark in every pano, so its position / finish are not measured.
PB = Wall("PB", (UB, NV0), (UB, NV1), "W")              # back wall (outward = west, into the passage), s from the N
DA, DB = 0.25, 1.25
DZ0, _dzlo = sill_at(PB, DA, DB)
DZT = DZ0 + 2.20
PB.box(PB.mb, DA - 0.07, DB + 0.07, 0.0, 0.02, _dzlo - 0.02, DZT + 0.07, METAL, "FTLR")        # backing
PB.rect_w(PB.mb, DA, DB, DZ0, DZT, 0.045, DARK)                                                 # door leaf
frame(PB, DA, DB, DZ0, DZT + 0.06, m=METAL, w=0.045, fw=0.06, d=0.04)                          # frame
PB.box(PB.mb, DA - 0.07, DB + 0.07, 0.0, 0.14, _dzlo - 0.02, DZ0, STONE, "FTLR")               # threshold
PB.box(PB.db, DB - 0.16, DB - 0.12, 0.045, 0.10, DZ0 + 0.95, DZ0 + 1.10, METAL, "FTDLR")       # handle
emit_wall(PB)

# Passage SOUTH side wall (review defect 1; Street View pano 7nfrLS..., heading 130, looking into the passage from the
# north): Grapow's glazed entrance. A dark-framed storefront u ~1.15..3.85 up to Z ~7.7, the glazed door (with a
# transom) at the east end, fixed glass over the orange mural bulkhead to the west. Glass and frame collide.
PS = Wall("PS", (UB, NV1), (FRONT, NV1), "W")           # outward = north (into the passage); s = UB - u
SF_A, SF_B, SF_ZT = 0.15, 2.85, 7.70                    # storefront s range (u 3.85..1.15), head
SD_A, SD_B = 0.22, 1.12                                 # door (u 3.78..2.88)
SDZ0, _sdlo = sill_at(PS, SD_A, SD_B)
SDZT = 7.25                                             # door head; transom above
FX_A, FX_B = 1.22, SF_B - 0.07                          # fixed light
_pfl = min(zfl(UB - x, NV1) for x in (SF_A, SF_B))      # lowest floor along the storefront
Z_BH = max(zfl(UB - x, NV1) for x in (FX_A, FX_B)) + 0.75   # mural bulkhead top
PS.box(PS.mb, SF_A - 0.06, SF_B + 0.06, 0.0, 0.02, _pfl - 0.03, SF_ZT + 0.08, DARK, "FTLR")    # storefront surround
PS.rect_w(PS.mb, SD_A, SD_B, SDZ0, SF_ZT, 0.045, GLASS)                                         # door + transom glass
frame(PS, SD_A, SD_B, SDZ0, SF_ZT, w=0.045, fw=0.07, bars_z=[SDZT])
PS.box(PS.mb, SD_A - 0.03, SD_B + 0.03, 0.0, 0.12, _sdlo - 0.03, SDZ0, STONE, "FTLR")          # door threshold
PS.box(PS.db, SD_B - 0.16, SD_B - 0.12, 0.10, 0.13, SDZ0 + 0.80, SDZ0 + 1.60, METAL, "FTDLR")  # pull handle
PS.box(PS.db, SD_B - 0.16, SD_B - 0.12, 0.045, 0.10, SDZ0 + 0.85, SDZ0 + 0.89, METAL, "FTDLR")
PS.box(PS.db, SD_B - 0.16, SD_B - 0.12, 0.045, 0.10, SDZ0 + 1.51, SDZ0 + 1.55, METAL, "FTDLR")
PS.rect_w(PS.mb, FX_A, FX_B, Z_BH, SF_ZT, 0.045, GLASS)                                         # fixed light
frame(PS, FX_A, FX_B, Z_BH, SF_ZT, w=0.045, fw=0.07, bars_z=[SDZT])
PS.box(PS.mb, FX_A - 0.02, FX_B + 0.02, 0.0, 0.07, _pfl - 0.03, Z_BH, MURAL, "FTLR")          # mural bulkhead
emit_wall(PS)

# Phantom of the Attic Comics sign (review defect 3; pano ApjC4..., heading 62, fov 25): a lit box sign ~0.8 x 1.1 m,
# centre Z ~6.3, inside the passage. Hung on the passage NORTH side wall beside the stair door (position along the wall
# estimated from the oblique view).
PN = Wall("PN", (FRONT, NV0), (UB, NV0), "W")           # outward = south (into the passage); s = u - FRONT
sign(PN, "SIGN_5", 2.05, 2.85, 5.75, 6.85, "PHANTOM\nOF THE\nATTIC", SIGNW, 0.0, 0.10)
lt = MB()
gbox(lt, FRONT + 1.2, FRONT + 1.5, NORTH - 1.67, NORTH - 1.37, Z_SOFF - 0.06, Z_SOFF, WHITE)       # soffit light
emit(lt, "F_Passage_light", DETAIL, collide=False)

# --- shop window (glass in a shallow reveal), white surround, mural bulkhead, fascia, sign
hole(W, GL0, GL1, GL_Z0, GL_Z1, rev=WHITE)
W.rect_w(W.mb, GL0, GL1, GL_Z0, GL_Z1, GW, GLASS)
frame(W, GL0, GL1, GL_Z0, GL_Z1, fw=0.07, bars_s=MULL)
TW = 0.03                                               # white panels proud of the brick skin
W.box(W.mb, SF0, GL0, OFF, OFF + TW, Z_BULK + 0.10, Z_FAS0, WHITE, "FTLR")                 # left jamb
W.box(W.mb, GL1, SF1, OFF, OFF + TW, Z_BULK + 0.10, Z_FAS0, WHITE, "FTLR")                 # right pier
W.box(W.mb, SF0, SF1, OFF, OFF + TW, Z_FAS0, Z_FAS1, WHITE, "FTDR")                       # fascia over the shop
W.box(W.mb, P_S0, SF0, OFF, OFF + TW, Z_SOFF, Z_FAS1, WHITE, "FTDL")                       # fascia over the passage
W.box(W.mb, SF0, SF1, OFF, OFF + TW, Z_BASE, Z_BULK, MURAL, "FTLR")                        # noodle mural
W.box(W.mb, SF0, SF1, OFF, OFF + 0.07, Z_BULK, Z_BULK + 0.10, DARK, "FTDLR")               # dark sill
# fascia sign: white panel, green border
S1A, S1B, S1Z0, S1Z1 = 3.05, 6.85, 8.22, 9.43
sign(W, "SIGN_1", S1A, S1B, S1Z0, S1Z1, "GRAPOW\n^^ASIAN STREET FOOD", SIGNW, OFF + TW, 0.03)
wb = OFF + TW + 0.03
for a, b, z0, z1 in ((S1A, S1B, S1Z0, S1Z0 + 0.05), (S1A, S1B, S1Z1 - 0.05, S1Z1),
                     (S1A, S1A + 0.05, S1Z0, S1Z1), (S1B - 0.05, S1B, S1Z0, S1Z1)):
    W.box(W.db, a, b, wb, wb + 0.012, z0, z1, GREEN, "FTDLR")
sign(W, "SIGN_2", 5.40, 6.95, 5.15, 5.45, "ASIAN STREET FOOD", GREEN, OFF + TW, 0.015)     # tag on the mural
sign(W, "SIGN_3", 2.90, 3.14, 7.22, 7.48, "411", WHITE, OFF + TW, 0.005)                   # on the left jamb

# --- belt course, upper windows with stone sills / lintels, corbel band, stone blocks
W.box(W.mb, 0.0, L, OFF, OFF + 0.07, Z_BELT0, Z_BELT1, CORN, "FTDLR")
for c in UP_C:
    a, b = c - UP_W / 2, c + UP_W / 2
    z0, z1 = UP_Z
    hole(W, a, b, z0, z1)
    W.rect_w(W.mb, a, b, z0, z1, GW, GLASS)
    # single large panes (review: modern replacements, no meeting rail); flat brick heads, no stone lintels
    frame(W, a, b, z0, z1, m=WHITE, fw=0.08)
    W.box(W.mb, a - 0.08, b + 0.08, OFF, OFF + 0.06, z0 - 0.08, z0, STONE, "FTDLR")         # sill
# stepped brick corbel band under the cornice, with pendant brick drops on the piers between / beside the bays
W.box(W.db, 0.0, L, OFF, OFF + 0.04, *Z_CORB, BRICK, "FTDLR")
W.box(W.db, 0.0, L, OFF, OFF + 0.07, Z_CORB[1], 12.20, BRICK, "FTDLR")
for x in (0.60, 2.70, 5.00, 6.95):
    W.box(W.db, x - 0.15, x + 0.15, OFF, OFF + 0.06, 11.62, Z_CORB[0], BRICK, "FTDLR")
    W.box(W.db, x - 0.09, x + 0.09, OFF, OFF + 0.06, 11.50, 11.62, BRICK, "FTDLR")

# --- cornice: frieze board, modillions, end consoles, crown (returns round the S corner over Union Grill)
W.box(W.mb, 0.0, L + 0.10, OFF, OFF + 0.10, *Z_FRZ, CORN, "FTDLR")
W.box(W.mb, 0.0, L + CRN_P, OFF, OFF + CRN_P, *Z_CRN, CORN, "FTDLR")
W.box(W.mb, 0.0, L + CRN_P, OFF + CRN_P - 0.04, OFF + CRN_P + 0.03, Z_CRN[1] - 0.10, Z_CRN[1], CORN, "FTDLR")  # lip
n_mod = 17
for k in range(n_mod):
    x = 0.45 + (L - 0.90) * k / (n_mod - 1)
    W.box(W.db, x - 0.05, x + 0.05, OFF + 0.10, OFF + CRN_P - 0.04, *Z_MOD, CORN, "FDLR")
for x in (0.16, L - 0.16):                                                                   # end consoles
    W.box(W.mb, x - 0.12, x + 0.12, OFF, OFF + CRN_P - 0.02, 11.85, Z_CRN[0], CORN, "FDLR")

# --- skin (brick), the S end return, then the pediment trim and the parapet / piers
skin(W, Z_BASE, Z_PARA, BRICK, s0=0.0, s1=L)
W.rect_s(W.mb, L, 0.0, OFF, Z_BASE, Z_PARA, 1, BRICK)
emit_wall(W)
W.name, W.mb, W.db = "W_upper", MB(), MB()
# raking cornices on the pediment, a horizontal bed moulding along its base
sP = lambda v: NORTH - v
sa, sp, sb = sP(PED_V1), sP(PED_VP), sP(PED_V0)                                              # 2.05, 3.85, 5.65
RK_W0, RK_W1, RK_T = PED_W - 0.02, OFF + CRN_P, 0.16
W.slab(W.mb, sa - 0.18, PED_E - 0.05, sp, PED_P - 0.03, RK_W0, RK_W1, RK_T, CORN)
W.slab(W.mb, sp, PED_P - 0.03, sb + 0.18, PED_E - 0.05, RK_W0, RK_W1, RK_T, CORN)
W.box(W.db, sa + 0.15, sb - 0.15, PED_W, PED_W + 0.06, Z_CROWN, Z_CROWN + 0.08, CORN, "FTLR")
# tympanum: a semicircular fan / sunburst (review: pano ApjC4..., heading 85): an 8-segment half-disc plate on the bed
# moulding with a smaller proud hub
def half_disc(W, mb, sc, zc, r, w0, w1, m, n=8):
    arc = [(sc + r * math.cos(math.pi * k / n), zc + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    W.quad(mb, [(x, w1, z) for x, z in arc], (0, 1, 0), m)
    for (xa, za), (xb, zb) in zip(arc, arc[1:]):
        W.quad(mb, [(xa, w0, za), (xb, w0, zb), (xb, w1, zb), (xa, w1, za)],
               ((xa + xb) / 2 - sc, 0, (za + zb) / 2 - zc), m)


half_disc(W, W.db, sp, Z_CROWN + 0.08, 0.34, PED_W, PED_W + 0.03, CORN)
half_disc(W, W.db, sp, Z_CROWN + 0.08, 0.12, PED_W + 0.03, PED_W + 0.06, CORN, n=4)
# end piers: brick cladding over the massing piers above the parapet, stone caps
for v0, v1, ht in PIERS:
    a, b = sP(v1), min(sP(max(v0, south_v(FRONT))), L)
    zt = Z(ht)
    W.box(W.mb, a, b, -0.02, OFF, Z_PARA - 0.02, zt, BRICK, "FTLR")
    W.box(W.mb, a - 0.03, b + (0.03 if b < L - 0.01 else 0.0), -0.05, OFF + 0.04, zt, zt + 0.06, STONE, "FTDLR")
emit_wall(W)

# parapet coping (stone) between the piers
cp = MB()
pn_s = sP(PIERS[1][0])                                   # 1.20 (N pier S face)
ps_s = sP(PIERS[0][1])                                   # 6.85 (S pier N face)
gbox(cp, FRONT - OFF - 0.04, FRONT + 0.02 + PARA_D + 0.03, sv_(ps_s), sv_(pn_s), Z_PARA - 0.02, Z_PARA + 0.05, STONE)
emit(cp, "F_W_coping", "FACADE_W")

# cornice return on the S side (over Union Grill's roof): frieze + crown boxes along the south wall
cr = MB()
u_r0, u_r1 = FRONT - OFF, FRONT + 0.55                  # starts behind the front crown (no overlap)
vs = lambda u: south_v(u)
gprism(cr, [(u_r0, vs(u_r0) - CRN_P), (u_r1, vs(u_r1) - CRN_P), (u_r1, vs(u_r1)), (u_r0, vs(u_r0))],
       Z_CRN[0], Z_CRN[1], CORN)
gprism(cr, [(u_r0, vs(u_r0) - 0.10), (u_r1, vs(u_r1) - 0.10), (u_r1, vs(u_r1)), (u_r0, vs(u_r0))],
       Z_FRZ[0], Z_FRZ[1], CORN)
emit(cr, "F_S_cornice_return", "FACADE_S")

# ================================================================== SOUTH: party wall over Union Grill
S = Wall("S", (FRONT, south_v(FRONT)), (REAR, south_v(REAR)), "S")
# mural panel (white ground, peace sign / heart / red figures: an image, not lettering -> note sign, not drawn)
sign(S, "SIGN_4", 0.75, 4.30, 9.40, 12.30, "(mural: peace sign, heart and red figures on a white ground)", SIGNW,
     0.0, 0.02)

# ================================================================== EAST: rear on the service yard
E = Wall("E", (REAR, south_v(REAR)), (REAR, NORTH), "E")      # s from the S corner
DE0, DE1 = 2.60, 3.60
# sill = the highest terrain across the jambs just outside the skin (u ~38.37) + 0.01 (review defect 7: was 5.80)
Z_YARD = round(max(ter_xy(*E.P(x, OFF, 0.0).xy) for x in (DE0, DE0 + 0.5, DE1)) + 0.01, 3)
print("REAR DOOR SILL", Z_YARD)
# skin top follows the roof fall (ZR + 0.10 at each end); the flat skin stops at the lower end, a sloped strip above
z_top_s, z_top_n = ZR(REAR, south_v(REAR)) + 0.10, ZR(REAR, NORTH) + 0.10
z_top_e = min(z_top_s, z_top_n)
E.quad(E.mb, [(-OFF, OFF, z_top_e), (E.L + OFF, OFF, z_top_e), (E.L + OFF, OFF, z_top_n), (-OFF, OFF, z_top_s)],
       (0, 1, 0), MASON)
hole(E, DE0, DE1, Z_YARD, Z_YARD + 2.15, nobot=True, rev=MASON)
E.rect_w(E.mb, DE0, DE1, Z_YARD, Z_YARD + 2.15, 0.04, DARK)
E.box(E.mb, DE0 - 0.05, DE1 + 0.05, 0.0, OFF + 0.03, Z_YARD - 0.06, Z_YARD, STONE, "FTLR")           # threshold
E.box(E.db, DE1 - 0.20, DE1 - 0.12, 0.04, 0.09, Z_YARD + 0.95, Z_YARD + 1.05, METAL, "FTDLR")        # handle
E.box(E.db, (DE0 + DE1) / 2 - 0.10, (DE0 + DE1) / 2 + 0.10, OFF, OFF + 0.15, Z_YARD + 2.40, Z_YARD + 2.60, METAL,
      "FTDLR")                                                                                       # lamp
skin(E, Z_BASE, z_top_e, MASON)
emit_wall(E)

# ================================================================== ROOFS: flashing, fan hoods, unit louvres, duct
RM = MB()
FL_W, FL_H = 0.25, 0.10
# S edge flashing (behind the front parapet to the rear) and E edge
uS0 = FRONT + 0.02 + PARA_D
gprism(RM, [(uS0, vs(uS0) - 0.03), (REAR + 0.03, vs(REAR) - 0.03), (REAR + 0.03, vs(REAR) + FL_W),
            (uS0, vs(uS0) + FL_W)], lambda u, v: ZR(u, v) - 0.03, lambda u, v: ZR(u, v) + FL_H, METAL)
# E edge: over the rear skin top, following the roof fall like the S flashing and sitting on the membrane (review
# defect 4: the flat cap floated 0.08..0.25 m above it)
gprism(RM, [(REAR - FL_W, vs(REAR) - 0.03), (REAR + OFF + 0.04, vs(REAR) - 0.03), (REAR + OFF + 0.04, NORTH),
            (REAR - FL_W, NORTH)], lambda u, v: ZR(u, v) - 0.03, lambda u, v: ZR(u, v) + 0.12, METAL)
emit(RM, "F_Roofs", "ROOFS")

RD = MB()
UNITS = {n: (u0, u1, v0, v1, dh) for n, u0, u1, v0, v1, dh in MS["UNITS"]}
for n in ("M_Fan_1", "M_Fan_2", "M_Fan_3", "M_Fan_4", "M_Fan_5"):          # mushroom hoods on the curbs
    u0, u1, v0, v1, dh = UNITS[n]
    zt = Z(roof((u0 + u1) / 2, (v0 + v1) / 2) + dh)
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    r = min(u1 - u0, v1 - v0) / 2 - 0.12
    gbox(RD, uc - r * 0.6, uc + r * 0.6, vc - r * 0.6, vc + r * 0.6, zt, zt + 0.18, METAL)    # neck
    poly = [(uc + r * math.cos(a), vc + r * math.sin(a)) for a in [k * math.pi / 4 for k in range(8)]]
    gprism(RD, poly, zt + 0.18, zt + 0.30, METAL)                                          # hood
for n in ("M_RTU_SE", "M_RTU_NE", "M_RTU_Mid"):                             # louvre panel W face + top fan grille
    u0, u1, v0, v1, dh = UNITS[n]
    zt = Z(roof((u0 + u1) / 2, (v0 + v1) / 2) + dh)
    zb = Z(roof(u0, v0)) + 0.15
    P0, P1 = Vector((*G(u0 - 0.012, v0 + 0.25), 0)), Vector((*G(u0 - 0.012, v1 - 0.25), 0))
    RD.face([P0 + Vector((0, 0, zb + 0.15)), P1 + Vector((0, 0, zb + 0.15)), P1 + Vector((0, 0, zt - 0.25)),
             P0 + Vector((0, 0, zt - 0.25))], Vector((*G(-1, 0), 0)) - Vector((*G(0, 0), 0)), DARK)
    fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
    rr = min(u1 - u0, v1 - v0) * 0.3
    gbox(RD, fu - rr, fu + rr, fv - rr, fv + rr, zt, zt + 0.03, DARK)
# duct supports (the massing duct is a sheet-metal run on legs)
u0, u1, v0, v1, dh = UNITS["M_Duct"]
for v in (v0 + 0.3, (v0 + v1) / 2, v1 - 0.3):
    zr = Z(roof((u0 + u1) / 2, v))
    gbox(RD, u0 - 0.10, u1 + 0.10, v - 0.06, v + 0.06, zr - 0.02, zr + 0.25, METAL)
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
print("SIDEWALK front 0.5 m out N->S", [round(dem_at(*G(FRONT - 0.5, NORTH - s)), 2) for s in (0.5, 1.5, 2.5, 4, 5.5, 7)])
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()
