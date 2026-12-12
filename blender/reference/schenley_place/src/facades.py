"""Schenley Place (4420 Bayard Street, Oakland; not CMU), PASS 2: facades, roofs, entrances.  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/schenley_place.blend \
        --python blender/reference/schenley_place/src/facades.py

1. re-execs massing.py in-process (no verify, no save), then rebuilds M_Tower / M_Base as inset volumes
   (MASS_IN = 0.45 m behind every exterior wall line, the Bayard St entrance recess cut 2.0 m deep), so every pane
   has a real reveal with the massing >= 0.25 m behind the glass. The massing stays closed (shadow proxy);
2. wall planes on the measured wall lines, tiled around window / door holes with full-depth reveals back to the
   inset massing: buff brick on the tower (flush cast-stone water table, floor-2 band course and top frieze),
   light cast stone on the three-storey Bayard St base;
3. proud cast-stone rings: the floor-2 band course round the whole plan (20.95..21.40), the base cornice
   (29.40..29.95) and the tower cornice (44.95..45.45), parapet copings;
4. windows: two-light punched windows with precast sills on a ~3.25 m module (tower SW / NE 9 columns, SE 12,
   NW 13 with the central three as a continuous glazed bay over floors 4-7), Bayard St base 4 + 4 per floor with
   three tall glazed strips in the centre over floors 2-3, the full-height glazed stair slot on Ruskin Ave;
5. Bayard St main entrance: recessed glazed storefront (double doors, sidelights, transom) 2.0 m deep, the
   "SCHENLEY PLACE" raised letters (SIGN_1) on the band over it, the two "4420" pylons with lamps (SIGN_2 / 3),
   the paved apron to the sidewalk;
6. Ruskin Ave SE end: two brick-lined garage bays (~1 m deep) with bollards, the steel service door with a lite;
   export pass: tower string course, NE stair slot, taller Ruskin floor-1 windows, stepped Bayard parapet, roof plant;
7. roof: louvre slats on the penthouse legs, base-roof deck darkened; box UVs (1 unit = 1 m); report; save.

Plan frame (massing.py): grid G rotated +43.8 deg, u NE (Ruskin Ave -> church), v NW (ISB -> Bayard St).
Face-local frame per elevation: s along the face, w outward from the wall line, z up.
Imagery (reference only, nothing saved or traced): Google Street View Bayard St head-on (Nov 2024, pano opposite the
door, headings 136 / 175), Ruskin Ave at the base/tower junction and at the garage end (Aug 2021).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "schenley_place", "SCHENLEY_PLACE"
SRC = ROOT / f"blender/reference/{SLUG}/src"

NS = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}       # "__v__" skips massing's verify + save
exec((SRC / "massing.py").read_text(encoding="utf-8"), NS)
G, rectG, ground_min = NS["G"], NS["rectG"], NS["ground_min"]
U_W, U_E, V_S, V_T, V_N = NS["U_W"], NS["U_E"], NS["V_S"], NS["V_T"], NS["V_N"]
NOTCH_V, NOTCH_UW, NOTCH_UE, Z_CORNER = NS["NOTCH_V"], NS["NOTCH_UW"], NS["NOTCH_UE"], NS["Z_CORNER"]
Z_TDECK, Z_TPAR, Z_BDECK, Z_BPAR, Z_BPAR_N = NS["Z_TDECK"], NS["Z_TPAR"], NS["Z_BDECK"], NS["Z_BPAR"], NS["Z_BPAR_N"]
NX, NY, X0, Y0, CELL, DZ = NS["NX"], NS["NY"], NS["X0"], NS["Y0"], NS["C"], NS["DZ"]
MASS = bpy.data.collections[TOP + "_MASSING"]


def dem_xy(x, y):
    fx, fy = (x - X0) / CELL, (y - Y0) / CELL
    i, j = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - i, fy - j
    z = lambda a, b: DZ[min(max(b, 0), NY - 1) * NX + min(max(a, 0), NX - 1)]
    return (z(i, j) * (1 - tx) + z(i + 1, j) * tx) * (1 - ty) + (z(i, j + 1) * (1 - tx) + z(i + 1, j + 1) * tx) * ty


def dem_g(u, v):
    return dem_xy(*G(u, v))


# ------------------------------------------------------------------------------------------------ numbers
MASS_IN = 0.45                 # massing behind the wall line (window reveals run back to it)
GLASS_REC = 0.15               # glass behind the wall face (0.30 in front of the massing)
FL = [16.30, 20.45, 24.60, 28.80, 32.95, 37.10, 41.25]   # floor levels (massing NOTES: ~4.15 m, lobby 16.3)
T_SILL, T_HEAD = 1.00, 3.10    # tower windows: sill / head above the floor (EST, Street View Ruskin Ave)
T_WIN = 1.65                   # tower window width, two lights (EST)
Z_WT = -1.0                    # no flush water table: the tower brick runs down to grade (Street View garage end)
Z_BAND = (20.95, 21.40)        # floor-2 band course, round the whole plan (Street View: base + tower)
BAND_P = 0.08
Z_FRIEZE = 44.50               # tower top frieze (cast stone) up to the deck line
Z_TCORN, TCORN_P = (44.95, Z_TDECK), 0.30      # tower cornice
Z_BCORN, BCORN_P = (29.40, 29.95), 0.35        # base cornice under the parapet (Street View Bayard St)
SILL_P, SILL_H = 0.08, 0.14    # precast window sills
# Bayard St base (Street View head-on, scaled from the 37.7 m face; EST +-0.3 m)
B_F2, B_F3 = (21.45, 23.75), (25.65, 27.95)
B_G = (16.85, 19.60)           # ground-floor windows
B_COLS = [6.40, 9.80, 13.20, 16.60]            # side window columns, +- from the face centre
B_STRIPS = [-3.00, 0.00, 3.00]                 # centre glazed strips over floors 2-3
ENT_HALF, ENT_D, ENT_HEAD = 3.40, 2.00, 19.60  # entrance recess (half width, depth, head)
Z_SILL = 16.35                 # entrance threshold (Bayard St sidewalk 16.15-16.30, DEM)
PYLON_S, PYLON_W, PYLON_D, PYLON_TOP = 4.60, 0.80, 0.80, 19.30   # "4420" pylons, +- from the face centre

MATS = {
    "MAT_Glass": ((0.20, 0.27, 0.33), 0.08, 0.0),          # blue-grey reflective glazing (Street View)
    "MAT_SpandrelGlass": ((0.16, 0.18, 0.20), 0.15, 0.0),  # opaque spandrels in the glazed strips
    "MAT_MullionSilver": ((0.78, 0.79, 0.80), 0.35, 0.5),  # light window frames, storefront (Street View)
    "MAT_MetalPanelDark": ((0.22, 0.18, 0.15), 0.5, 0.4),  # brown roll-up garage doors
    # export pass (review defect 10): the brick reads a warmer, deeper tan / ochre than the cast stone in every pano
    "MAT_BuffBrick": ((0.70, 0.55, 0.38), 0.85, 0.0),
}
for n, (rgb, rough, metal) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.use_backface_culling = True
BRICK, CAST, ROOF, METAL = "MAT_BuffBrick", "MAT_CastStone", "MAT_RoofMembrane", "MAT_MetalPanel"
GLASS, SPAND, FRAME, DARK = "MAT_Glass", "MAT_SpandrelGlass", "MAT_MullionSilver", "MAT_MetalPanelDark"

# ------------------------------------------------------------------------------------------------ clean previous pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(top.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

COLLS = {}


def coll(key):
    name = f"{TOP}_{key}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------------------------------------ mesh builder
class MB:
    """Faces in a local frame mapped to world by mapf(a, b, c) -> Vector."""

    def __init__(s, mapf):
        s.v, s.f, s.m, s.mats = [], [], [], []
        s.mapf = mapf

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [s.mapf(*p) for p in pts]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        N = s.mapf(c[0] + 0.01 * nrm[0], c[1] + 0.01 * nrm[1], c[2] + 0.01 * nrm[2]) - s.mapf(*c)
        cr = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            cr += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if cr.length < 1e-10:
            return
        if cr.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def box(s, a0, a1, b0, b1, z0, z1, m, sides="FBTDLR", m_top=None):
        """Box in the local frame; F = +b face, B = -b, T = top, D = bottom, L = -a, R = +a."""
        if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face([(a0, b1, z0), (a1, b1, z0), (a1, b1, z1), (a0, b1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(a0, b0, z0), (a1, b0, z0), (a1, b0, z1), (a0, b0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(a0, b0, z1), (a1, b0, z1), (a1, b1, z1), (a0, b1, z1)], (0, 0, 1), m_top or m)
        if "D" in sides: s.face([(a0, b0, z0), (a1, b0, z0), (a1, b1, z0), (a0, b1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(a0, b0, z0), (a0, b1, z0), (a0, b1, z1), (a0, b0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(a1, b0, z0), (a1, b1, z0), (a1, b1, z1), (a1, b0, z1)], (1, 0, 0), m)

    def hexa(s, bot, tp, m, m_top=None, sides="TDS"):
        """Convex 8-point solid: bot / tp are 4 (a, b, z) points each, in the same order around."""
        cen = [sum(p[k] for p in bot + tp) / 8 for k in range(3)]

        def out(pts):
            fc = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
            return tuple(fc[k] - cen[k] for k in range(3))
        if "T" in sides: s.face(list(tp), out(tp), m_top or m)
        if "D" in sides: s.face(list(bot), out(bot), m)
        if "S" in sides:
            for i in range(4):
                j = (i + 1) % 4
                q = [bot[i], bot[j], tp[j], tp[i]]
                s.face(q, out(q), m)


def box_uv(me):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def emit(name, mb, key, collide=True, props=None):
    if not mb.f:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in mb.v], [], mb.f)
    for mt in mb.mats:
        me.materials.append(bpy.data.materials[mt])
    for p, mi in zip(me.polygons, mb.m):
        p.material_index = mi
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me)
    bm.free()
    me.update()
    box_uv(me)
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


def plan_map(u, v, z):
    return Vector((*G(u, v), z))


def remove_obj(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


# ================================================================================================ 1. massing edits
def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def mprism(name, ring_g, z0, z1, mat, roofmat):
    """Closed massing prism over a ring in G (same builder as massing.py), linked into _MASSING."""
    remove_obj(name)
    ring = [G(u, v) for u, v in ring_g]
    if signed_area(ring) < 0:
        ring = ring[::-1]
    if z0 == "ground":
        z0 = ground_min(ring) - 1.0
    mats = [mat] + ([roofmat] if roofmat != mat else [])
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    tp = [bm.verts.new((x, y, z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(tp)
    ft.material_index = mats.index(roofmat)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], tp[(i + 1) % n], tp[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mn in mats:
        me.materials.append(bpy.data.materials[mn])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    MASS.objects.link(ob)
    return ob


I = MASS_IN
FACE_C = (NOTCH_UW + NOTCH_UE) / 2             # -305.15: Bayard face centre (entrance axis, Street View head-on)
E_U0, E_U1 = FACE_C - ENT_HALF, FACE_C + ENT_HALF
remove_obj("M_Tower")
remove_obj("M_Base")
GAR = [(22.35, 25.35), (25.95, 28.95)]   # roll-up doors along the SW face (s = V_T - v: v 641.2..638.2, 637.6..634.6)
GAR_D = 0.95                               # garage bays: brick-lined, ~1 m deep (review defect 8, 167 Ruskin pano)
Z_GSPLIT = 16.60                           # M_TowerLow split above the garage heads (the bays are notched below)
_tl_ring = [(U_W + I, V_S + I), (U_E - I, V_S + I), (U_E - I, V_T), (U_W + I, V_T)]
_gar_notch = []
for _a0, _a1 in GAR:                       # walk the SW side from V_T to V_S: notch each bay to u = U_W + GAR_D
    _gar_notch += [(U_W + I, V_T - _a0), (U_W + GAR_D, V_T - _a0), (U_W + GAR_D, V_T - _a1), (U_W + I, V_T - _a1)]
remove_obj("M_TowerLow0")
mprism("M_TowerLow0", _tl_ring + _gar_notch, "ground", Z_GSPLIT, BRICK, BRICK)
mprism("M_TowerLow", _tl_ring, Z_GSPLIT, Z_BDECK, BRICK, BRICK)
mprism("M_TowerUp", [(U_W + I, V_S + I), (U_E - I, V_S + I), (U_E - I, V_T - I), (U_W + I, V_T - I)], Z_BDECK,
       Z_TDECK, BRICK, ROOF)
_base_tail = [(NOTCH_UW + I, V_N - I), (NOTCH_UW + I, NOTCH_V - I), (U_W + I, NOTCH_V - I)]
_base_head = [(U_W + I, V_T), (U_E - I, V_T), (U_E - I, NOTCH_V - I), (NOTCH_UE - I, NOTCH_V - I),
              (NOTCH_UE - I, V_N - I)]
Z_BSPLIT = ENT_HEAD + 0.10
mprism("M_BaseLow", _base_head + [(E_U1, V_N - I), (E_U1, V_N - ENT_D), (E_U0, V_N - ENT_D), (E_U0, V_N - I)]
       + _base_tail, "ground", Z_BSPLIT, CAST, CAST)
mprism("M_BaseUp", _base_head + _base_tail, Z_BSPLIT, Z_BDECK, CAST, ROOF)
# one-storey corner pieces: inset on their two street sides below a full-size 0.3 m top slab (window reveals)
Z_CSPLIT = Z_CORNER - 0.30
remove_obj("M_CornerW")
remove_obj("M_CornerE")
mprism("M_CornerW", [(U_W + I, NOTCH_V), (NOTCH_UW, NOTCH_V), (NOTCH_UW, V_N - I), (U_W + I, V_N - I)], "ground",
       Z_CSPLIT, CAST, CAST)
mprism("M_CornerW_Top", [(U_W, NOTCH_V), (NOTCH_UW, NOTCH_V), (NOTCH_UW, V_N), (U_W, V_N)], Z_CSPLIT, Z_CORNER, CAST, CAST)
mprism("M_CornerE", [(NOTCH_UE, NOTCH_V), (U_E - I, NOTCH_V), (U_E - I, V_N - I), (NOTCH_UE, V_N - I)], "ground",
       Z_CSPLIT, CAST, CAST)
mprism("M_CornerE_Top", [(NOTCH_UE, NOTCH_V), (U_E, NOTCH_V), (U_E, V_N), (NOTCH_UE, V_N)], Z_CSPLIT, Z_CORNER, CAST, CAST)
# base parapets (review defects 4 and 5): corner parapets trimmed to the side parapets' inner faces (no overlap);
# Bayard St parapet 30.02 at the ends and 30.40 over the centre bay u -310.7..-299.6 (lidar 30.0 / 30.4)
BPW = NS["BPAR_W"]
remove_obj("M_Base_ParapetCornerW")
remove_obj("M_Base_ParapetCornerE")
mprism("M_Base_ParapetCornerW", [(U_W + BPW, NOTCH_V - BPW), (NOTCH_UW, NOTCH_V - BPW), (NOTCH_UW, NOTCH_V),
                                 (U_W + BPW, NOTCH_V)], Z_BDECK, Z_BPAR, CAST, CAST)
mprism("M_Base_ParapetCornerE", [(NOTCH_UE, NOTCH_V - BPW), (U_E - BPW, NOTCH_V - BPW), (U_E - BPW, NOTCH_V),
                                 (NOTCH_UE, NOTCH_V)], Z_BDECK, Z_BPAR, CAST, CAST)
BAY_U0, BAY_U1, Z_BPAR_C = -310.70, -299.60, 30.40
remove_obj("M_Base_ParapetNW")
for _nm, _u0, _u1, _zt in (("M_Base_ParapetNW_W", NOTCH_UW + BPW, BAY_U0, Z_BPAR), ("M_Base_ParapetNW_C", BAY_U0, BAY_U1, Z_BPAR_C),
                           ("M_Base_ParapetNW_E", BAY_U1, NOTCH_UE - BPW, Z_BPAR)):
    remove_obj(_nm)
    mprism(_nm, [(_u0, V_N - 0.65), (_u1, V_N - 0.65), (_u1, V_N), (_u0, V_N)], Z_BDECK, _zt, CAST, CAST)
# base-roof plant (review defect 9). Lidar (src/ascii_roof.py -316 -286 668 678.5 0.5 28.9): the 1.5 m row at
# v 670.5-671.0 is continuous 30.0-30.4 from u -313 to -288.5, so it stays one bar (lengthened 2.5 m to the W); the
# unit block (v 671.5-673.3 / 674.5-676.0, tops 29.4-30.0) has a 4th column at u -300.6..-299.6: 2 rows x 4 units.
remove_obj("M_BasePipe")
mprism("M_BasePipe", [(-313.00, 670.30), (-288.30, 670.30), (-288.30, 670.90), (-313.00, 670.90)], Z_BDECK, 30.35,
       METAL, METAL)
for _i, (_u0, _u1) in enumerate([(-309.30, -307.30), (-306.80, -304.30), (-303.80, -301.80), (-300.70, -299.50)]):
    for _row, (_v0, _v1) in (("S", (671.30, 672.90)), ("N", (674.30, 676.30))):
        remove_obj(f"M_BaseUnit_{_row}{_i + 1}")
        mprism(f"M_BaseUnit_{_row}{_i + 1}", [(_u0, _v0), (_u1, _v0), (_u1, _v1), (_u0, _v1)], Z_BDECK, 29.90, METAL, METAL)


# ================================================================================================ 2. faces
class Face:
    """Face-local frame: s along the face from p0 in direction t, w outward along n (w 0 = wall line)."""

    def __init__(s, key, p0, t, n, L, z0, z1, brick):
        s.key, s.p0, s.t, s.n, s.L, s.z0, s.z1, s.brick = key, p0, t, n, L, z0, z1, brick

    def uv(s, a, w):
        return (s.p0[0] + a * s.t[0] + w * s.n[0], s.p0[1] + a * s.t[1] + w * s.n[1])

    def mapf(s, a, w, z):
        return plan_map(*s.uv(a, w), z)

    def mat(s, za, zb):
        if not s.brick:
            return CAST
        zm = (za + zb) / 2
        if zm < Z_WT or Z_BAND[0] < zm < Z_BAND[1] or zm > Z_FRIEZE:
            return CAST
        return BRICK

    def grade(s, a):
        return dem_g(*s.uv(a, 0.6))


def tile_wall(mb, F, holes, wback=-I):
    """Wall plane w = 0 over 0..L x z0..z1 with rectangular holes (a0, a1, b0, b1[, back]); each hole gets
    full-depth reveals back to its back plane (default the inset massing face)."""
    cuts = {F.z0, F.z1} | {h[k] for h in holes for k in (2, 3) if F.z0 < h[k] < F.z1}
    if F.brick:
        cuts |= {z for z in (Z_WT, Z_BAND[0], Z_BAND[1], Z_FRIEZE) if F.z0 < z < F.z1}
    zs = sorted(cuts)
    for za, zb in zip(zs, zs[1:]):
        m = F.mat(za, zb)
        cov = sorted((h[0], h[1]) for h in holes if h[2] <= za + 1e-6 and h[3] >= zb - 1e-6)
        x = 0.0
        for a0, a1 in cov + [(F.L, F.L)]:
            if a0 - x > 1e-4:
                mb.face([(x, 0, za), (a0, 0, za), (a0, 0, zb), (x, 0, zb)], (0, 1, 0), m)
            x = max(x, a1)
    for h in holes:
        a0, a1, b0, b1 = h[:4]
        wb = h[4] if len(h) > 4 else wback
        hz = sorted({b0, b1} | {z for z in (Z_WT, Z_BAND[0], Z_BAND[1], Z_FRIEZE) if F.brick and b0 < z < b1})
        for za, zb in zip(hz, hz[1:]):
            m = F.mat(za, zb)
            mb.face([(a0, wb, za), (a0, 0, za), (a0, 0, zb), (a0, wb, zb)], (1, 0, 0), m)     # jambs
            mb.face([(a1, wb, za), (a1, 0, za), (a1, 0, zb), (a1, wb, zb)], (-1, 0, 0), m)
        mb.face([(a0, wb, b0), (a1, wb, b0), (a1, 0, b0), (a0, 0, b0)], (0, 0, 1), F.mat(b0 - 0.01, b0))   # sill
        mb.face([(a0, wb, b1), (a1, wb, b1), (a1, 0, b1), (a0, 0, b1)], (0, 0, -1), F.mat(b1, b1 + 0.01))  # head


def glazing(gl, fr, s0, s1, w, z0, z1, ncol, transoms=(), spandrels=(), frame=0.06, depth=0.05):
    """Glass at w (facing +w) with spandrel bands, a light frame, ncol - 1 mullions and transom bars."""
    if s1 - s0 < 0.1 or z1 - z0 < 0.1:
        return
    zs = sorted({z0, z1} | {z for sp in spandrels for z in sp})
    for za, zb in zip(zs, zs[1:]):
        m = SPAND if any(sp[0] <= za + 1e-6 and sp[1] >= zb - 1e-6 for sp in spandrels) else GLASS
        gl.face([(s0, w, za), (s1, w, za), (s1, w, zb), (s0, w, zb)], (0, 1, 0), m)
    fr.box(s0, s1, w, w + depth, z0, z0 + frame, FRAME, "FTD")
    fr.box(s0, s1, w, w + depth, z1 - frame, z1, FRAME, "FTD")
    fr.box(s0, s0 + frame, w, w + depth, z0, z1, FRAME, "FR")
    fr.box(s1 - frame, s1, w, w + depth, z0, z1, FRAME, "FL")
    for k in range(1, ncol):
        x = s0 + (s1 - s0) * k / ncol
        fr.box(x - frame / 2, x + frame / 2, w, w + depth, z0, z1, FRAME, "FLR")
    for z in list(transoms) + [b for sp in spandrels for b in sp]:
        if z0 + 0.05 < z < z1 - 0.05:
            fr.box(s0, s1, w, w + depth, z - frame / 2, z + frame / 2, FRAME, "FTD")


N_WIN = 0


def window(F, holes, gl, fr, sl, sc, wdt, z0, z1, ncol=2, transoms=(), spandrels=(), sill=True):
    """Punched window centred at s = sc: hole, recessed glazing, precast sill."""
    global N_WIN
    N_WIN += 1
    a0, a1 = sc - wdt / 2, sc + wdt / 2
    holes.append((a0, a1, z0, z1))
    glazing(gl, fr, a0, a1, -GLASS_REC, z0, z1, ncol, transoms, spandrels)
    if sill:
        # sill starts at the wall line (w 0), so its top never overlaps the reveal floor (review defect 4)
        sl.box(a0 - 0.08, a1 + 0.08, 0.0, SILL_P, z0 - SILL_H, z0, CAST, "FTDLR")


z0_of = lambda pts: min(dem_g(u, v) for u, v in pts) - 0.6

# Faces CCW-consistent; s runs along t, n outward.
F_SE = Face("SE", (U_W, V_S), (1, 0), (0, -1), U_E - U_W, 12.70, Z_TDECK, True)
F_NE_T = Face("NE", (U_E, V_S), (0, 1), (1, 0), V_T - V_S, 13.70, Z_TDECK, True)
F_NW_T = Face("NW", (U_E, V_T), (-1, 0), (0, 1), U_E - U_W, Z_BDECK - 0.10, Z_TDECK, True)
F_SW_T = Face("SW", (U_W, V_T), (0, -1), (-1, 0), V_T - V_S, 12.80, Z_TDECK, True)
F_NW_B = Face("NW", (NOTCH_UE, V_N), (-1, 0), (0, 1), NOTCH_UE - NOTCH_UW, 15.50, Z_BDECK, False)
F_SW_B = Face("SW", (U_W, NOTCH_V), (0, -1), (-1, 0), NOTCH_V - V_T, 14.60, Z_BDECK, False)
F_NE_B = Face("NE", (U_E, V_T), (0, 1), (1, 0), NOTCH_V - V_T, 15.60, Z_BDECK, False)
# notch faces above the one-storey corner pieces (start 0.6 below the corner tops, inside the corner boxes)
F_NW_NW = Face("NW", (NOTCH_UW, NOTCH_V), (-1, 0), (0, 1), NOTCH_UW - U_W, Z_CORNER - 0.6, Z_BDECK, False)
F_NW_NE = Face("NW", (U_E, NOTCH_V), (-1, 0), (0, 1), U_E - NOTCH_UE, Z_CORNER - 0.6, Z_BDECK, False)
F_SW_N = Face("SW", (NOTCH_UW, V_N), (0, -1), (-1, 0), V_N - NOTCH_V, Z_CORNER - 0.6, Z_BDECK, False)
F_NE_N = Face("NE", (NOTCH_UE, NOTCH_V), (0, 1), (1, 0), V_N - NOTCH_V, Z_CORNER - 0.6, Z_BDECK, False)
# the corner pieces' own street faces (to the underside of their top slab)
F_SW_C = Face("SW", (U_W, V_N), (0, -1), (-1, 0), V_N - NOTCH_V, 14.90, Z_CSPLIT, False)
F_NW_CW = Face("NW", (NOTCH_UW, V_N), (-1, 0), (0, 1), NOTCH_UW - U_W, 15.40, Z_CSPLIT, False)
F_NE_C = Face("NE", (U_E, NOTCH_V), (0, 1), (1, 0), V_N - NOTCH_V, 15.50, Z_CSPLIT, False)
F_NW_CE = Face("NW", (U_E, V_N), (-1, 0), (0, 1), U_E - NOTCH_UE, 15.50, Z_CSPLIT, False)


Z_STRING = (41.85, FL[6] + T_SILL)   # tower string course under the floor-7 windows (review defect 1): it is
#                                       their sill, so floor 7 gets no separate precast sills


def tower_floor_win(F, holes, gl, fr, sl, cols, floors, tall_f1=False):
    for sc in cols:
        for k in floors:
            if k == 0 and tall_f1:      # Ruskin floor-1 windows: ~1.6x the floor-2 height, 2 x 3 panes (199 Ruskin pano)
                window(F, holes, gl, fr, sl, sc, T_WIN, 17.00, 20.30, transoms=[18.10, 19.20])
            else:
                window(F, holes, gl, fr, sl, sc, T_WIN, FL[k] + T_SILL, FL[k] + T_HEAD, sill=k != 6)


def finish(F, name, holes, sh, gl, fr, sl):
    tile_wall(sh, F, holes)
    emit(f"F_{name}_Wall", sh, f"FACADE_{F.key}")
    emit(f"F_{name}_Glass", gl, f"FACADE_{F.key}")
    emit(f"F_{name}_Frames", fr, "MULLION_DETAIL", collide=False)
    emit(f"F_{name}_Sills", sl, "SILL_DETAIL", collide=False)


def new(F):
    return [], MB(F.mapf), MB(F.mapf), MB(F.mapf), MB(F.mapf)


# ---- tower SE (ISB side): 12 columns, floors 1-7, the garage level below floor 1 exposed (grade 13.3-13.7)
holes, sh, gl, fr, sl = new(F_SE)
SE_COLS = [F_SE.L / 2 + sg * (1.65 + 3.30 * j) for j in range(6) for sg in (-1, 1)]
tower_floor_win(F_SE, holes, gl, fr, sl, sorted(SE_COLS), range(7))
finish(F_SE, "SE", holes, sh, gl, fr, sl)

# ---- tower NE (church side): 9 columns on the Ruskin module, floors 1-7
holes, sh, gl, fr, sl = new(F_NE_T)
NE_COLS = [1.80 + 3.25 * k for k in range(9)]
tower_floor_win(F_NE_T, holes, gl, fr, sl, NE_COLS, range(7))
# glazed stair slot at the NE base/tower junction, the twin of the Ruskin slot (Google 3D oblique heading 226; EST)
SLOT_V = (660.60, 663.40, 21.45, 31.20)               # v range, z range (review defect 6)
window(F_NE_T, holes, gl, fr, sl, (SLOT_V[0] + SLOT_V[1]) / 2 - V_S, SLOT_V[1] - SLOT_V[0], SLOT_V[2], SLOT_V[3], 3,
       transoms=[SLOT_V[2] + 1.6 * k for k in range(1, 7)], sill=False)
finish(F_NE_T, "NE_Tower", holes, sh, gl, fr, sl)

# ---- tower NW (over the base roof, floors 4-7): 13 columns, the central three a continuous glazed bay
holes, sh, gl, fr, sl = new(F_NW_T)
cen = F_NW_T.L / 2
for j in range(2, 7):
    for sg in (-1, 1):
        tower_floor_win(F_NW_T, holes, gl, fr, sl, [cen + sg * 3.20 * j], range(3, 7))
STRIP_SP = [(FL[k] + T_HEAD, FL[k + 1] + T_SILL) for k in range(3, 6)]
for off in (-2.90, 0.0, 2.90):
    window(F_NW_T, holes, gl, fr, sl, cen + off, 1.30, FL[3] + T_SILL, FL[6] + T_HEAD, 1, spandrels=STRIP_SP)
finish(F_NW_T, "NW_Tower", holes, sh, gl, fr, sl)

# ---- tower SW (Ruskin Ave): stair slot at the base junction, 9 columns; garage end (s 20..32) has no floor-1
# windows: two brick-lined garage bays and the steel service door at grade (Street View Aug 2021). The louvre the
# facade pass put at the S corner is not there (review defect 2): plain brick with a small sign plate.
holes, sh, gl, fr, sl = new(F_SW_T)
SW_COLS = [30.90 - 3.25 * k for k in range(9)]       # v 632.65 .. 658.65
for k, sc in enumerate(SW_COLS):
    tower_floor_win(F_SW_T, holes, gl, fr, sl, [sc], range(0 if k >= 4 else 1, 7), tall_f1=True)
SLOT = (0.20, 2.95, 21.45, 31.20)                    # v 663.35..660.6, 3 pane columns (199 Ruskin pano; defect 6)
window(F_SW_T, holes, gl, fr, sl, (SLOT[0] + SLOT[1]) / 2, SLOT[1] - SLOT[0], SLOT[2], SLOT[3], 3,
       transoms=[SLOT[2] + 1.6 * k for k in range(1, 7)], sill=False)
SVC = (20.15, 21.15)                                 # steel service door
gd, gdc, bol = MB(F_SW_T.mapf), MB(F_SW_T.mapf), MB(F_SW_T.mapf)
GAR_SILLS = []
GLEAF = -GAR_D + 0.05                                # roll-up leaf 5 cm in front of the notched massing
for a0, a1 in GAR:
    zg = F_SW_T.grade((a0 + a1) / 2) - 0.03
    GAR_SILLS.append(round(zg, 2))
    holes.append((a0, a1, zg, zg + 2.60, -GAR_D))    # brick jambs, soffit and bay floor back to the notch
    gdc.face([(a0, GLEAF, zg), (a1, GLEAF, zg), (a1, GLEAF, zg + 2.60), (a0, GLEAF, zg + 2.60)], (0, 1, 0), DARK)
    for k in range(1, 13):                           # slat ribs
        z = zg + 2.60 * k / 13
        gd.box(a0, a1, GLEAF, GLEAF + 0.03, z - 0.02, z + 0.02, DARK, "FTD")
    gd.box((a0 + a1) / 2 - 0.15, (a0 + a1) / 2 + 0.15, -0.55, -0.25, zg + 2.57, zg + 2.60, FRAME, "D")   # soffit light
    for s_ in (a0 - 0.30, a1 + 0.15):                # pipe bollards / jamb guards (grey: yellow is a 9th material)
        bol.box(s_, s_ + 0.15, 0.10, 0.25, zg - 0.2, zg + 1.05, METAL, "FBLRT")
# service door: light grey steel leaf with a vision lite, glazed transom over it (167 Ruskin pano; defect 8)
zs_ = F_SW_T.grade(sum(SVC) / 2) - 0.02
SV_H, SV_T = 2.20, 2.75                              # leaf head, transom head above the sill
holes.append((SVC[0], SVC[1], zs_, zs_ + SV_T))
LITE = (SVC[0] + 0.40, SVC[0] + 0.60, zs_ + 1.20, zs_ + 1.90)
for (s0, s1, z0, z1) in ((SVC[0], SVC[1], zs_, LITE[2]), (SVC[0], SVC[1], LITE[3], zs_ + SV_H),
                         (SVC[0], LITE[0], LITE[2], LITE[3]), (LITE[1], SVC[1], LITE[2], LITE[3])):
    gdc.face([(s0, -0.15, z0), (s1, -0.15, z0), (s1, -0.15, z1), (s0, -0.15, z1)], (0, 1, 0), METAL)
gl.face([(LITE[0], -0.15, LITE[2]), (LITE[1], -0.15, LITE[2]), (LITE[1], -0.15, LITE[3]), (LITE[0], -0.15, LITE[3])],
        (0, 1, 0), GLASS)
glazing(gl, fr, SVC[0], SVC[1], -0.15, zs_ + SV_H + 0.08, zs_ + SV_T, 1)          # transom
gdc.face([(SVC[0], -0.15, zs_ + SV_H), (SVC[1], -0.15, zs_ + SV_H), (SVC[1], -0.15, zs_ + SV_H + 0.08),
          (SVC[0], -0.15, zs_ + SV_H + 0.08)], (0, 1, 0), METAL)                   # head rail between
gd.box(SVC[0] + 0.75, SVC[0] + 0.80, -0.15, -0.09, zs_ + 0.95, zs_ + 1.10, FRAME, "FTDLR")    # lever handle
# small sign plate between the SE garage bay and the S corner (lettering not legible in the pano)
SIGN4 = MB(F_SW_T.mapf)
SIGN4.box(30.30, 30.80, 0.0, 0.03, 14.90, 15.40, CAST, "FTDLR")
emit("SIGN_4", SIGN4, "SIGN_DETAIL", collide=False, props={"text": "(garage sign, illegible)"})
emit("F_SW_GarageDoors", gdc, "ENTRANCE")
emit("F_SW_GarageDetail", gd, "DOOR_DETAIL", collide=False)
emit("F_SW_Bollards", bol, "ENTRANCE")
finish(F_SW_T, "SW_Tower", holes, sh, gl, fr, sl)

# ---- base SW (Ruskin Ave, light precast): two wide windows per floor
for F, nm, cols in ((F_SW_B, "SW_Base", [4.05, 9.30]), (F_NE_B, "NE_Base", [F_NE_B.L - 4.05, F_NE_B.L - 9.30])):
    holes, sh, gl, fr, sl = new(F)
    for sc in cols:
        window(F, holes, gl, fr, sl, sc, 2.50, *B_G, 3, transoms=[19.00])
        window(F, holes, gl, fr, sl, sc, 2.50, *B_F2, 2)
        window(F, holes, gl, fr, sl, sc, 2.50, *B_F3, 2)
    finish(F, nm, holes, sh, gl, fr, sl)

# ---- notch faces over the corner pieces: one narrow window per floor on the side returns, plain NW returns
for F, nm, win in ((F_SW_N, "SW_Notch", True), (F_NE_N, "NE_Notch", True), (F_NW_NW, "NW_NotchW", False),
                   (F_NW_NE, "NW_NotchE", False)):
    holes, sh, gl, fr, sl = new(F)
    if win:
        window(F, holes, gl, fr, sl, F.L / 2, 1.30, 21.95, B_F2[1], 2)
        window(F, holes, gl, fr, sl, F.L / 2, 1.30, *B_F3, 2)
    finish(F, nm, holes, sh, gl, fr, sl)
# corner pieces: a ground-floor window on the side street faces under the notch windows (Street View Ruskin Ave),
# plain short returns on Bayard St (behind the street trees, not seen)
for F, nm, win in ((F_SW_C, "SW_Corner", True), (F_NE_C, "NE_Corner", True), (F_NW_CW, "NW_CornerW", False),
                   (F_NW_CE, "NW_CornerE", False)):
    holes, sh, gl, fr, sl = new(F)
    if win:
        window(F, holes, gl, fr, sl, F.L / 2, 1.30, *B_G, 2, transoms=[19.00])
    finish(F, nm, holes, sh, gl, fr, sl)

# ---- Bayard St base (main front): 4 + 4 windows per floor, three tall glazed strips over the entrance
F = F_NW_B
holes, sh, gl, fr, sl = new(F)
fc = F.L / 2                                          # 18.85 = u -305.15
for off in B_COLS:
    for sg in (-1, 1):
        sc = fc + sg * off
        window(F, holes, gl, fr, sl, sc, 2.40, *B_G, 3, transoms=[19.00])
        window(F, holes, gl, fr, sl, sc, 1.75, *B_F2, 2)
        window(F, holes, gl, fr, sl, sc, 1.75, *B_F3, 2)
for off in B_STRIPS:
    window(F, holes, gl, fr, sl, fc + off, 1.60, B_F2[0], 28.05, 2, transoms=[22.80, 27.00],
           spandrels=[(23.95, 25.50)], sill=off == 0.0)
sh.box(fc - 4.80, fc + 4.80, -0.02, 0.18, 28.25, 28.55, CAST, "FTDLR")      # ledge over the centre strips
# entrance recess (2.0 m deep, storefront 0.3 m in front of the massing at the back)
ES0, ES1 = fc - ENT_HALF, fc + ENT_HALF
holes.append((ES0, ES1, Z_SILL, ENT_HEAD, -ENT_D))
finish(F, "NW_Base", holes, sh, gl, fr, sl)

ent, eg, ed = MB(F.mapf), MB(F.mapf), MB(F.mapf)
WS = -ENT_D + 0.30                                    # storefront line
# apron to the sidewalk (3.0 m, sloping to grade at its street edge)
# (the recess floor is the hole's sill reveal at Z_SILL, built by tile_wall)
ent.hexa([(ES0, 0.0, Z_SILL - 0.6), (ES1, 0.0, Z_SILL - 0.6), (ES1, 3.0, Z_SILL - 0.6), (ES0, 3.0, Z_SILL - 0.6)],
         [(ES0, 0.0, Z_SILL), (ES1, 0.0, Z_SILL), (ES1, 3.0, F.grade(ES1) + 0.03), (ES0, 3.0, F.grade(ES0) + 0.03)],
         CAST, sides="TS")
# storefront: glazing across the recess, double doors on the axis, sidelights, transom
eg.face([(ES0, WS, Z_SILL), (ES1, WS, Z_SILL), (ES1, WS, ENT_HEAD), (ES0, WS, ENT_HEAD)], (0, 1, 0), GLASS)
ed.box(ES0, ES1, WS, WS + 0.08, ENT_HEAD - 0.12, ENT_HEAD, FRAME, "FD")       # head
ed.box(ES0, ES1, WS, WS + 0.08, Z_SILL, Z_SILL + 0.12, FRAME, "FT")           # base rail
ed.box(ES0, ES1, WS, WS + 0.08, 18.70, 18.80, FRAME, "FTD")                   # transom
for x in (ES0 + 0.06, fc - 2.30, fc - 1.05, fc, fc + 1.05, fc + 2.30, ES1 - 0.06):
    ed.box(x - 0.06, x + 0.06, WS, WS + 0.10, Z_SILL, ENT_HEAD, FRAME, "FLR")
for x0, x1 in ((fc - 1.0, fc - 0.05), (fc + 0.05, fc + 1.0)):                   # door pulls
    xm = x0 + 0.12 if x0 > fc else x1 - 0.12
    ed.box(xm - 0.02, xm + 0.02, WS + 0.10, WS + 0.16, 16.90, 18.00, FRAME, "FLRTD")
for x in (fc - 2.2, fc, fc + 2.2):                                            # soffit downlights
    ed.box(x - 0.15, x + 0.15, -1.20, -0.90, ENT_HEAD - 0.03, ENT_HEAD, FRAME, "D")
emit("F_NW_EntranceFloor", ent, "ENTRANCE")
emit("F_NW_Storefront", eg, "ENTRANCE")
emit("F_NW_StorefrontFrames", ed, "DOOR_DETAIL", collide=False)

# "4420" pylons either side of the recess, each with a lamp
py, pl = MB(F.mapf), MB(F.mapf)
for k, sg in enumerate((-1, 1)):
    sc = fc + sg * PYLON_S
    zb = F.grade(sc) - 0.4
    py.box(sc - PYLON_W / 2, sc + PYLON_W / 2, 0.0, PYLON_D, zb, PYLON_TOP, CAST, "FLRT")
    py.box(sc - PYLON_W / 2 - 0.04, sc + PYLON_W / 2 + 0.04, -0.0, PYLON_D + 0.04, PYLON_TOP, PYLON_TOP + 0.10, CAST,
           "FLRTD")
    pl.box(sc - 0.14, sc + 0.14, PYLON_D / 2 - 0.14, PYLON_D / 2 + 0.14, PYLON_TOP + 0.10, PYLON_TOP + 0.45, FRAME,
           "FBLRT")
    sg_ = MB(F.mapf)
    sg_.box(sc - 0.28, sc + 0.28, PYLON_D, PYLON_D + 0.02, 17.40, 19.00, CAST)
    emit(f"SIGN_{k + 2}", sg_, "SIGN_DETAIL", collide=False, props={"text": "4\n4\n2\n0"})
emit("F_NW_Pylons", py, "ENTRANCE")
emit("F_NW_PylonLamps", pl, "LIGHT_DETAIL", collide=False)
sg1 = MB(F.mapf)
sg1.box(fc - 2.90, fc + 2.90, 0.0, 0.03, 19.95, 20.55, CAST)
emit("SIGN_1", sg1, "SIGN_DETAIL", collide=False, props={"text": "SCHENLEY PLACE"})


# ================================================================================================ 3. proud rings
def ring_band(mb, pts, closed, p, z0, z1, m):
    """Band p proud of a CCW polyline (G frame) from z0 to z1: outer faces, top and bottom, mitred corners;
    an open polyline gets end caps."""
    n = len(pts)
    segs = [(pts[i], pts[(i + 1) % n]) for i in range(n if closed else n - 1)]

    def nrm(a, b):
        du, dv = b[0] - a[0], b[1] - a[1]
        L = math.hypot(du, dv)
        return (dv / L, -du / L)
    ns = [nrm(a, b) for a, b in segs]
    Q = []
    for i in range(n):
        if closed:
            n1, n2 = ns[i - 1], ns[i]
        else:
            n1 = ns[max(i - 1, 0)]
            n2 = ns[min(i, len(ns) - 1)]
        d = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        Q.append((pts[i][0] + p * (n1[0] + n2[0]) / d, pts[i][1] + p * (n1[1] + n2[1]) / d))
    for k, (a, b) in enumerate(segs):
        i, j = k, (k + 1) % n
        nx_, ny_ = ns[k]
        mb.face([(*Q[i], z0), (*Q[j], z0), (*Q[j], z1), (*Q[i], z1)], (nx_, ny_, 0), m)
        mb.face([(*pts[i], z1), (*pts[j], z1), (*Q[j], z1), (*Q[i], z1)], (0, 0, 1), m)
        mb.face([(*pts[i], z0), (*pts[j], z0), (*Q[j], z0), (*Q[i], z0)], (0, 0, -1), m)
    if not closed:
        for i, sgn in ((0, -1), (n - 1, 1)):
            a, b = segs[0] if i == 0 else segs[-1]
            du, dv = b[0] - a[0], b[1] - a[1]
            L = math.hypot(du, dv)
            mb.face([(*pts[i], z0), (*Q[i], z0), (*Q[i], z1), (*pts[i], z1)], (sgn * du / L, sgn * dv / L, 0), m)


rb = MB(plan_map)
RECT = [(U_W, V_S), (U_E, V_S), (U_E, V_N), (U_W, V_N)]
TOWER = [(U_W, V_S), (U_E, V_S), (U_E, V_T), (U_W, V_T)]
BASE_LINE = [(U_E, V_T), (U_E, NOTCH_V), (NOTCH_UE, NOTCH_V), (NOTCH_UE, V_N), (NOTCH_UW, V_N), (NOTCH_UW, NOTCH_V),
             (U_W, NOTCH_V), (U_W, V_T)]
ring_band(rb, RECT, True, BAND_P, *Z_BAND, CAST)                       # floor-2 band course round the plan
ring_band(rb, TOWER, True, TCORN_P, *Z_TCORN, CAST)                     # tower cornice
ring_band(rb, TOWER, True, 0.05, Z_TPAR - 0.12, Z_TPAR + 0.08, CAST)    # tower parapet coping lip
ring_band(rb, BASE_LINE, False, BCORN_P, *Z_BCORN, CAST)                # base cornice
# base parapet coping lip, stepped up over the Bayard centre bay (u -310.7..-299.6, parapet 30.40)
ring_band(rb, BASE_LINE[:4] + [(BAY_U1, V_N)], False, 0.04, Z_BPAR - 0.10, Z_BPAR + 0.06, CAST)
ring_band(rb, [(BAY_U0, V_N)] + BASE_LINE[4:], False, 0.04, Z_BPAR - 0.10, Z_BPAR + 0.06, CAST)
ring_band(rb, [(BAY_U1, V_N), (BAY_U0, V_N)], False, 0.04, Z_BPAR_C - 0.10, Z_BPAR_C + 0.06, CAST)
# tower string course under the floor-7 windows (their sill), broken by the three NW glazed strips (review defect 1)
_strips = sorted((U_W + U_E) / 2 + o for o in (-2.90, 0.0, 2.90))  # strip centres (tower NW face centre), half-width 0.65
_sp = [(_strips[0] - 0.65, V_T), (U_W, V_T), (U_W, V_S), (U_E, V_S), (U_E, V_T), (_strips[2] + 0.65, V_T)]
for line in (_sp, [(_strips[2] - 0.65, V_T), (_strips[1] + 0.65, V_T)], [(_strips[1] - 0.65, V_T), (_strips[0] + 0.65, V_T)]):
    ring_band(rb, line, False, BAND_P, *Z_STRING, CAST)
for line in ([(NOTCH_UW, V_N), (U_W, V_N), (U_W, NOTCH_V)],             # corner-piece copings (exposed sides,
             [(U_E, NOTCH_V), (U_E, V_N), (NOTCH_UE, V_N)]):              # CCW like the plan)
    ring_band(rb, line, False, 0.06, Z_CORNER - 0.15, Z_CORNER + 0.04, CAST)
emit("F_Bands", rb, "FACADE_BANDS")

# ================================================================================================ 4. roof
rf = MB(plan_map)
# penthouse legs: louvre slats on the outward long faces and the S ends (Google 3D: light grey louvred panels)
PH_V0, PH_V1 = 635.90, 653.20
for z in [45.85 + 0.36 * k for k in range(9)]:
    rf.box(-322.10, -322.00, PH_V0, PH_V1, z, z + 0.08, METAL, "LTD")
    rf.box(-288.30, -288.20, PH_V0, PH_V1, z, z + 0.08, METAL, "RTD")
    for u0, u1 in ((-322.00, -317.85), (-292.50, -288.30)):
        rf.box(u0, u1, PH_V0 - 0.10, PH_V0, z, z + 0.08, METAL, "BTD")
# penthouse cap flashing
for u0, u1, v0, v1, zt in ((-322.00, -317.85, PH_V0, PH_V1, 49.02), (-292.50, -288.30, PH_V0, PH_V1, 49.02),
                           (-315.60, -303.30, 643.90, 654.90, 48.93)):
    rf.box(u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, zt - 0.20, zt + 0.03, METAL, "FBLRT")
# roof hatch + guard on the tower deck (lidar shows a small box near the S parapet; EST)
rf.box(-299.0, -298.0, 633.2, 634.2, Z_TDECK, Z_TDECK + 0.45, METAL)
emit("F_Roof_Details", rf, "ROOF_DETAIL", collide=False)
# base roof deck reads mid-grey in the top-down view: darker membrane on the base deck
_bu = bpy.data.objects["M_BaseUp"]
_dk = bpy.data.materials.get("MAT_RoofMembraneDark") or bpy.data.materials.new("MAT_RoofMembraneDark")
_dk.use_nodes = True
_bb = _dk.node_tree.nodes.get("Principled BSDF")
if _bb:
    _bb.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
    _bb.inputs["Roughness"].default_value = 0.9
_dk.diffuse_color = (0.42, 0.42, 0.42, 1)
_dk.use_backface_culling = True
USE_DARK_ROOF = False          # 8-material budget: keep MAT_RoofMembrane (see NOTES)
if USE_DARK_ROOF:
    _bu.data.materials[1] = _dk

# ------------------------------------------------------------------------------------------------ UVs, report, save
for o in MASS.objects:
    if o.type == "MESH":
        box_uv(o.data)


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


if not USE_DARK_ROOF and _dk.users == 0:
    bpy.data.materials.remove(_dk)
dg_ = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c_ in [top] + list(top.children):
    t = 0
    for o in c_.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg_)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        ev.to_mesh_clear()
    tris[c_.name] = t
    total += t
mats = sorted({s.material.name for o in all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("ENTRANCES", json.dumps({"main_sill": Z_SILL, "main_axis_world": [round(c, 2) for c in G(FACE_C, V_N)],
                               "garage_sills": GAR_SILLS, "service_sill": round(zs_, 2),
                               "grade_at_main": round(F_NW_B.grade(F_NW_B.L / 2), 2)}))
print("WINDOWS", N_WIN)
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), mats)
bpy.ops.wm.save_mainfile()
