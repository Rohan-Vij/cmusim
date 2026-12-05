"""Mellon Institute (Janssen & Cocken, 1931-37), 4400 Fifth Ave - massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mellon_institute.blend \
        --python blender/reference/mellon_institute/src/massing.py

Rebuilds MELLON_INSTITUTE > MELLON_INSTITUTE_MASSING and saves the .blend.  OSM way/25795368 (+ building:part
relation 20147694, whose parts are the same outline and a lidar-traced upper storey).

Plan frame, TH = 12.3 deg (CCW from east): u runs ENE along Fifth Ave, v runs NNW (v max = the Fifth Ave front).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
The plan is a symmetric trapezoid about the axis u = UC: the west (Bellefield Ave) and east (Dithridge St) faces both
lean outward toward Fifth Ave at K = 0.1196 (6.8 deg); half-widths below are given at v = 220 and grow by K per metre
of v.  "a hollow trapezoid with center and connecting wings forming a cross ... four interior courts" (PSC).
Every number is from the 2024 USGS 3DEP lidar (ref.json points, see NOTES.md for the profiles).

  M_Base          ring between the cornice outline O (5 m corner chamfers) and the court envelope Q: the whole
                  limestone block from below grade to the main (entablature) roof at 28.2.  Solid: the colonnade
                  loggia (columns ~3.9 m in front of the wall, floor 12.8) is the facade pass's job.
  M_Cornice       blocking course / parapet ring on the entablature, outer 1.9 m, top 29.03.
  M_Attic         the attic storey, set back 5.2-5.55 m from the cornice line (2.5 m chamfers), to the gutter 31.3.
  M_AtticParapet  its parapet ring, outer 1.0 m, top 32.3.
  M_AtticRoof     the quarry-tile roof: hipped ring rising 0.15/m from 32.92 (3.1 m inside the attic face)
                  to 34.02 at the court edges.
  M_Spine         the centre wing between the two courts, flat roof 34.25.
  M_Link_W/E      the low connecting wings across each court (roof 16.9, parapets 17.5, raised middle 20.5);
                  they split each court into a north and a south light court (four courts).
  M_CourtNW_Low   one-storey infill in the north-west court, roof 4.17.
  M_PH_*, M_Duct_*  spine penthouse (39.1, fans to 41) and the big white ducts on the roof.
  M_Platform      granite platform / podium round the block at 10.95 (Fifth Ave terrace to v 271, ~3.3 m ledges on
                  Bellefield and Dithridge, corner pads on the south alley over the areaway).
  M_Steps_N       the 8 entrance steps (one stepped solid) across the middle 28.6 m of the Fifth Ave front, 12.78 -> 10.95.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

SLUG_COLL = "MELLON_INSTITUTE"
TH = math.radians(12.3)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
UC = -434.38            # symmetry axis (outer, attic, courts and spine all centre within 0.15 m)
K = 0.1196              # half-width growth per metre of v (west and east faces lean out toward Fifth Ave)
BOT = -1.0              # below every grade round the block (courts -0.3, south alley 5.2, Fifth Ave 9-10)

# outer cornice line O
O_N, O_S, O_HW, O_CH = 262.2, 177.55, 37.3, 5.0
Z_ROOF = 28.2           # entablature roof (membrane), lidar 28.15-28.25
CORN_W, Z_CORN = 1.9, 29.03     # blocking course; the cornice lip (28.42, outer 0.85 m) is folded into it
# attic storey
A_N, A_S, A_HW, A_CH = 256.65, 182.75, 32.0, 2.5
Z_GUTTER = 31.3
APAR_W, Z_APAR = 1.0, 32.3
SLOPE_IN, Z_SLOPE0, SLOPE = 3.1, 32.92, 0.15
Z_SLOPE1 = 34.02        # at the court edges (lidar 33.97-34.11)
# courts envelope Q (both courts + spine), and the spine
Q_N, Q_S, Q_HW = 246.15, 193.1, 21.7
SP_W, SP_E, Z_SPINE = -443.1, -425.55, 34.25
# connecting wings in the courts
LK_S, LK_N, Z_LK = 213.9, 230.4, 16.9
LK_PAR = 1.0
Z_LK_PAR = 17.5
LK_HI_S, LK_HI_N, Z_LK_HI = 220.0, 224.5, 20.48
NW_LOW_N, Z_NW_LOW = 239.7, 4.17
# platform
PL_N, PL_HW, Z_PL = 271.0, 40.65, 10.95
PL_S = 169.2            # south alley pads
PL_PAD = 173.6          # areaway (ground) between the pads' north edge and the south face
PAD_W_E, PAD_E_W = -451.0, -416.0
# Fifth Ave entrance steps: the upper flight spans the 5th to the 12th column (Street View Dec 2024, ~28.6 m)
ST_HW, ST_N0, ST_N1, ST_Z0, ST_N = 14.3, 262.2, 266.0, 12.78, 8

MATS = {
    "MAT_Limestone": (0.80, 0.77, 0.70, 1),       # shared name: Indiana limestone walls, columns, entablature
    "MAT_RoofMembraneRed": (0.50, 0.30, 0.24, 1),  # shared name: the red-brown roof on the entablature (imagery)
    "MAT_QuarryTile": (0.66, 0.62, 0.55, 1),      # beige quarry-tile attic roof (PSC: tiled for weathering tests)
    "MAT_TerraCotta": (0.86, 0.82, 0.70, 1),      # shared name: glazed ivory terra cotta court walls (PSC)
    "MAT_RoofMembrane": (0.30, 0.30, 0.30, 1),    # shared name
    "MAT_Granite": (0.58, 0.56, 0.54, 1),         # granite platform, steps and sidewalk (PSC)
    "MAT_MetalGrey": (0.42, 0.44, 0.45, 1),       # shared name: penthouse, fans
    "MAT_WhiteMetal": (0.85, 0.85, 0.83, 1),      # shared name: the big white roof ducts (imagery)
}


def hw(h220, v):
    return h220 + K * (v - 220.0)


def tpoly(n, s, h220, ch):
    """CCW chamfered trapezoid (8 vertices; 4 when ch == 0): S edge west point first."""
    wl = lambda v: UC - hw(h220, v)
    el = lambda v: UC + hw(h220, v)
    if ch <= 0:
        return [(wl(s), s), (el(s), s), (el(n), n), (wl(n), n)]
    return [(wl(s) + ch, s), (el(s) - ch, s), (el(s + ch), s + ch), (el(n - ch), n - ch),
            (el(n) - ch, n), (wl(n) + ch, n), (wl(n - ch), n - ch), (wl(s + ch), s + ch)]


def inset(h220, d):
    """half-width at v=220 of a face line moved d metres (perpendicular) inward"""
    return h220 - d / math.cos(math.atan(K))


Q4 = tpoly(Q_N, Q_S, Q_HW, 0)
QMAP = [0, 1, 1, 2, 2, 3, 3, 0]     # 8-vertex outer -> 4-vertex court envelope (chamfer edges become triangles)
IMAP8 = list(range(8))

# ------------------------------------------------------------------------------------------------ collections
parent = bpy.data.collections.get(SLUG_COLL)
if parent is None:
    parent = bpy.data.collections.new(SLUG_COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUG_COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUG_COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.5 if n == "MAT_WhiteMetal" else 0.8

PLAN = {}


def finish(name, bm, mats, face_mat):
    """face_mat(face) -> index into mats"""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = face_mat(f)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def prism(name, ring, z0, z1, wall="MAT_Limestone", roof="MAT_RoofMembrane"):
    """closed vertical prism over a (u, v) ring; z1 is a number or a function (u, v) -> z (planar tops only)"""
    ring = ccw(ring)
    PLAN[name] = [W(u, v) for u, v in ring]
    top = z1 if callable(z1) else (lambda u, v: z1)
    bm = bmesh.new()
    b = [bm.verts.new((*W(u, v), z0)) for u, v in ring]
    t = [bm.verts.new((*W(u, v), top(u, v))) for u, v in ring]
    n = len(ring)
    bm.faces.new(b[::-1])
    bm.faces.new(t)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((b[i], b[j], t[j], t[i]))
    return finish(name, bm, [wall, roof], lambda f: 1 if f.normal.z > 0.3 else 0)


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_Limestone", roof="MAT_RoofMembrane"):
    return prism(name, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, wall, roof)


def ring(name, outer, inner, imap, z0, z_out, z_in, wall="MAT_Limestone", roof="MAT_RoofMembrane",
         inner_wall="MAT_TerraCotta"):
    """Closed annulus solid between an outer CCW ring (n verts) and an inner CCW ring; imap[i] = inner vertex that
    outer vertex i lofts to (equal neighbours make a triangle).  Bottom flat at z0; the top lofts from z_out on the
    outer ring to z_in on the inner ring (a hipped ring when the inner ring is an offset of the outer)."""
    PLAN[name] = [W(u, v) for u, v in outer]
    bm = bmesh.new()
    lay = bm.faces.layers.int.new("inner")
    ob = [bm.verts.new((*W(u, v), z0)) for u, v in outer]
    ot = [bm.verts.new((*W(u, v), z_out)) for u, v in outer]
    ib = [bm.verts.new((*W(u, v), z0)) for u, v in inner]
    it = [bm.verts.new((*W(u, v), z_in)) for u, v in inner]
    n, m = len(outer), len(inner)
    for i in range(n):
        j = (i + 1) % n
        a, b = imap[i], imap[j]
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((ot[i], ot[j], it[b], it[a]) if a != b else (ot[i], ot[j], it[a]))
        bm.faces.new((ob[j], ob[i], ib[a], ib[b]) if a != b else (ob[j], ob[i], ib[a]))
    for k in range(m):
        l = (k + 1) % m
        f = bm.faces.new((ib[l], ib[k], it[k], it[l]))
        f[lay] = 1
    return finish(name, bm, [wall, roof, inner_wall], lambda f: 1 if f.normal.z > 0.3 else (2 if f[lay] else 0))


# ------------------------------------------------------------------------------------------------ main block
O8 = tpoly(O_N, O_S, O_HW, O_CH)
ring("M_Base", O8, Q4, QMAP, BOT, Z_ROOF, Z_ROOF, "MAT_Limestone", "MAT_RoofMembraneRed")
O_in = tpoly(O_N - CORN_W, O_S + CORN_W, inset(O_HW, CORN_W), O_CH - 0.586 * CORN_W)
ring("M_Cornice", O8, O_in, IMAP8, Z_ROOF, Z_CORN, Z_CORN, "MAT_Limestone", "MAT_Limestone", "MAT_Limestone")

A8 = tpoly(A_N, A_S, A_HW, A_CH)
ring("M_Attic", A8, Q4, QMAP, Z_ROOF, Z_GUTTER, Z_GUTTER, "MAT_Limestone", "MAT_RoofMembrane")
A_in = tpoly(A_N - APAR_W, A_S + APAR_W, inset(A_HW, APAR_W), A_CH - 0.586 * APAR_W)
ring("M_AtticParapet", A8, A_in, IMAP8, Z_GUTTER, Z_APAR, Z_APAR, "MAT_Limestone", "MAT_Limestone", "MAT_Limestone")
P8 = tpoly(A_N - SLOPE_IN, A_S + SLOPE_IN, inset(A_HW, SLOPE_IN), max(A_CH - 0.586 * SLOPE_IN, 0.4))
ring("M_AtticRoof", P8, Q4, QMAP, Z_GUTTER, Z_SLOPE0, Z_SLOPE1, "MAT_Limestone", "MAT_QuarryTile")

box("M_Spine", SP_W, SP_E, Q_S, Q_N, BOT, Z_SPINE, "MAT_TerraCotta", "MAT_RoofMembraneRed")

# ------------------------------------------------------------------------------------------------ courts
wc = lambda v: UC - hw(Q_HW, v)
ec = lambda v: UC + hw(Q_HW, v)


def court_piece(name, side, v0, v1, z0, z1, wall="MAT_TerraCotta", roof="MAT_RoofMembrane"):
    if side == "W":
        r = [(wc(v0), v0), (SP_W, v0), (SP_W, v1), (wc(v1), v1)]
    else:
        r = [(SP_E, v0), (ec(v0), v0), (ec(v1), v1), (SP_E, v1)]
    return prism(name, r, z0, z1, wall, roof)


for sd, zl in (("W", Z_LK), ("E", 16.86)):
    court_piece(f"M_Link_{sd}", sd, LK_S, LK_N, BOT, zl)
    court_piece(f"M_Link_{sd}_Hi", sd, LK_HI_S, LK_HI_N, zl, Z_LK_HI)
    court_piece(f"M_Link_{sd}_ParS", sd, LK_S, LK_S + LK_PAR, zl, Z_LK_PAR)
    court_piece(f"M_Link_{sd}_ParN", sd, LK_N - LK_PAR, LK_N, zl, 17.4)
court_piece("M_CourtNW_Low", "W", LK_N, NW_LOW_N, BOT, Z_NW_LOW)

# ------------------------------------------------------------------------------------------------ spine roof plant
box("M_PH", -443.0, -435.0, 203.6, 225.6, Z_SPINE, 39.1, "MAT_MetalGrey", "MAT_RoofMembrane")
box("M_PH_Fans", -442.2, -436.0, 204.6, 224.6, 39.1, 40.9, "MAT_MetalGrey", "MAT_MetalGrey")
box("M_PH_E", -435.0, -433.0, 205.0, 225.5, Z_SPINE, 35.5, "MAT_MetalGrey", "MAT_MetalGrey")
box("M_Plant_S", -440.0, -433.0, 194.5, 196.5, Z_SPINE, 35.5, "MAT_MetalGrey", "MAT_MetalGrey")
box("M_Plant_SE", -432.5, -429.5, 193.0, 200.5, Z_SPINE, 35.8, "MAT_MetalGrey", "MAT_MetalGrey")
box("M_Plant_NE", -429.5, -426.5, 226.5, 231.5, Z_SPINE, 38.6, "MAT_MetalGrey", "MAT_MetalGrey")
for nm, u0, u1 in (("M_Duct_TowerW", -441.0, -437.5), ("M_Duct_TowerE", -432.5, -427.5)):
    box(nm, u0, u1, 236.5, 243.5, Z_SPINE, 37.4, "MAT_WhiteMetal", "MAT_WhiteMetal")
box("M_Duct_EW", -443.0, -425.5, 233.6, 235.6, Z_SPINE, 37.0, "MAT_WhiteMetal", "MAT_WhiteMetal")
for nm, u0, u1 in (("M_Duct_LegW", -441.0, -438.0), ("M_Duct_LegE", -431.0, -428.0)):
    box(nm, u0, u1, 243.5, 249.0, Z_SPINE - 0.4, 36.9, "MAT_WhiteMetal", "MAT_WhiteMetal")
box("M_Duct_N", -456.5, -428.5, 249.0, 251.0, 33.2, 36.9, "MAT_WhiteMetal", "MAT_WhiteMetal")
box("M_Duct_NW", -456.5, -454.5, 244.5, 249.0, 33.6, 37.0, "MAT_WhiteMetal", "MAT_WhiteMetal")

# ------------------------------------------------------------------------------------------------ platform, steps
pw = lambda v: UC - hw(PL_HW, v)
pe = lambda v: UC + hw(PL_HW, v)
o_sw = UC - hw(O_HW, O_S) + O_CH        # south-face ends of the cornice outline
o_se = UC + hw(O_HW, O_S) - O_CH
# a U round the block: out along the south pads, then clockwise round the cornice outline O (never over the courts)
plat = [(pw(PL_S), PL_S), (PAD_W_E, PL_S), (PAD_W_E, PL_PAD), (o_sw, PL_PAD)]
plat += [O8[i] for i in (0, 7, 6, 5, 4, 3, 2, 1)]
plat += [(o_se, PL_PAD), (PAD_E_W, PL_PAD), (PAD_E_W, PL_S), (pe(PL_S), PL_S), (pe(PL_N), PL_N), (pw(PL_N), PL_N)]
prism("M_Platform", plat, BOT, Z_PL, "MAT_Granite", "MAT_Granite")
rise = (ST_Z0 - Z_PL) / ST_N
tread = (ST_N1 - ST_N0) / ST_N
# one stepped solid (profile in v-z, extruded along u): no coplanar cheeks or bottoms between the risers (review)
prof = [(ST_N0 - 0.3, Z_PL - 0.1), (ST_N1, Z_PL - 0.1)]
for k in range(ST_N):
    vf = ST_N1 - k * tread
    prof += [(vf, Z_PL + (k + 1) * rise), (vf - tread, Z_PL + (k + 1) * rise)]
prof[-1] = (ST_N0 - 0.3, ST_Z0)
PLAN["M_Steps_N"] = [W(u, v) for u, v in ((UC - ST_HW, ST_N0 - 0.3), (UC + ST_HW, ST_N0 - 0.3), (UC + ST_HW, ST_N1),
                                          (UC - ST_HW, ST_N1))]
bm = bmesh.new()
va = [bm.verts.new((*W(UC - ST_HW, v), z)) for v, z in prof]
vb = [bm.verts.new((*W(UC + ST_HW, v), z)) for v, z in prof]
bm.faces.new(va)
bm.faces.new(vb[::-1])
for i in range(len(prof)):
    j = (i + 1) % len(prof)
    bm.faces.new((va[i], va[j], vb[j], vb[i]))
finish("M_Steps_N", bm, ["MAT_Granite"], lambda f: 0)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} tris")
(Path(__file__).resolve().parent / "_plan.json").write_text(json.dumps(PLAN))
bpy.ops.wm.save_mainfile()
