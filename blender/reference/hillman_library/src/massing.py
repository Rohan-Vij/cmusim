"""Hillman Library (University of Pittsburgh), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hillman_library.blend \
        --python blender/reference/hillman_library/src/massing.py

Rebuilds HILLMAN_LIBRARY > HILLMAN_LIBRARY_MASSING and saves the .blend.  Not a CMU building (cmu:false).
OSM way/121060908, 3960 Forbes Ave.  Celli-Flynn & Associates 1968; GBBN renovation + glass entry addition on the
Schenley Drive / Schenley Plaza corner (opened May 2025).

Environment: HILLMAN_EPOCH=2024 builds the state the 2024 lidar saw (no 2025 addition), for the lidar-fit report.

Plan frame TH = 18.95 deg CCW from east (fitted on the lidar roof edges of the limestone block; the OSM outline is
at 18.72):  u runs ENE (parallel to Forbes Ave), v runs NNW.   x = u cos TH - v sin TH,  y = u sin TH + v cos TH
Every number below is from the 2024 USGS 3DEP lidar points (ref.json) unless marked EST (estimated from 2026 Street
View / published photos, because the addition was built after the lidar flight).  See NOTES.md.

  M_Block         limestone fin block, roof (cornice) 25.62, u -814.75..-752.6 x v -51.73..10.48, soffit 9.6 (EST)
  M_Block_Base    recessed glazed first floor under the fin block (2.0 m inset, EST), ground .. 9.6
  M_Ring_N/S/E/W  1 m thick roof screen wall ~3.5 m inside the edge, top 28.65
  M_Pent          central mechanical penthouse, 38.8 x 39.0 m, top 29.95
  M_Core_N/S      stair / lift heads between the penthouse and the ring, 28.84 / 28.82
  M_Deck_W        west roof house over the stair tower and the block edge, 28.66
  M_Equip_N       equipment platform north of the penthouse, 27.95
  M_Unit_*        rooftop units on the penthouse, 31.0-31.3
  M_StairW        projecting west stair tower, top 24.75
  M_Podium_*      ground floor under the terraces that ring the block (terrace 5.5 / 5.15 east)
  M_Parapet_W/E   solid terrace parapets (west 6.5, east 6.4)
  M_Ramp_Forbes   accessible ramp from the Forbes Ave sidewalk (west, 4.1) up to the north terrace (east, 5.5)
  M_Add_G/L1/L2   2025 glass entry addition (EST): ground floor recessed under L1, L2 cantilevered north (prow over
                  the Forbes / Schenley corner), green roof at 15.9; patio on the L1 roof at the south end
"""
import json
import math
import os
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/hillman_library/ref.json"
SLUG_COLL = "HILLMAN_LIBRARY"
EPOCH_2024 = os.environ.get("HILLMAN_EPOCH") == "2024"

TH = math.radians(18.95)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers (lidar)
BU0, BU1, BV0, BV1 = -814.75, -752.60, -51.73, 10.48   # fin block (z>20 point extents, 0.5th/99.5th pct)
B_TOP = 25.62                  # roof / cornice (outer strip 25.56, inner roof 25.66)
B_SOFFIT = 9.60                # EST: underside of the fin block over the recessed first floor (Street View, 4.5 m floors)
INSET = 2.0                    # EST: first-floor glazing set back behind the fin plane
RING_TOP = 28.65               # roof screen ring (median 28.6-28.7)
RING = {"S": (-48.40, -47.40), "N": (5.90, 6.90), "W": (-811.40, -810.40), "E": (-757.35, -756.35)}
PENT = (-803.40, -764.60, -40.40, -1.40, 29.95)
CORE_S = (-788.00, -779.50, -47.40, -40.40, 28.82)
CORE_N = (-788.00, -779.50, -1.40, 5.90, 28.84)
DECK_W = (-817.30, -803.40, -32.00, -25.30, 28.66)
EQUIP_N = (-807.50, -788.00, 1.50, 4.75, 27.95)
UNITS = [(-771.0, -767.0, -36.5, -33.5, 31.16), (-778.5, -777.0, -26.5, -22.0, 31.30), (-768.0, -766.0, -25.0, -17.0, 31.18),
         (-782.0, -780.0, -18.0, -12.0, 31.15), (-775.5, -768.5, -8.0, -2.5, 31.05)]
STAIR_W = (-820.80, BU0 + 0.05, -32.90, -19.30, 24.75)

# terraces / podium (the ground floor under them)
T_N, T_W, T_S, T_E, T_E2 = 5.55, 5.58, 5.50, 5.50, 5.15
POD_W_U = -823.20              # west terrace edge (parapet line, top 6.5)
POD_S_V = -59.00               # south terrace edge (OSM, lidar 5.6-5.7 to v -59.5)
POD_N_V = 18.60                # north podium wall (terrace points to v 18.5; railing 6.5-6.7 at v 18.0-18.5)
POD_NW_V = 14.60               # north edge of the west terrace (railing 6.3 at v 14.5-15) = south side of the ramp
POD_E_U = -736.80              # east terrace parapet (6.4) for v <= -32.4
POD_E2_U = -740.60             # east terrace edge for v -32.4..-17
POD_E_SPLIT = -32.40
RAMP_U0, RAMP_U1 = -823.20, -800.00   # ramp: low (west) end on the sidewalk, high (east) end on the terrace

# 2025 addition (EST, see NOTES.md): Forbes wing west end, east face, Forbes face, south end, floor levels
A_UW = -770.0
A_UE_G, A_UE = -733.5, -731.5
A_VN_G, A_VN, A_VN_L2 = 18.6, 19.7, 21.5
A_VS, A_VS_L2 = -17.0, -12.0
A_UE_L2 = -730.0
A_L1, A_L2, A_TOP = 6.0, 10.4, 15.9
# L2 canted prow (review defect 1, EST from Sep 2026 Street View 3970 Forbes h150 / 3945 Forbes h185-215): the north edge
# runs from about flush with L1 at the west end (u -770, v 19.9) to a deep cantilever over the Forbes / Schenley corner
# (u -729, v 24.0); the east edge cants from u -730 (v -12) to u -729 (v 24).  The underside of the cantilever rakes
# up from 10.35 on the L1 face to 11.0 at the prow tip.
L2_NW, L2_NE, L2_SE = (-770.0, 19.9), (-729.0, 24.0), (-730.0, -12.0)
L2_SOF0, L2_SOF1 = 10.35, 11.0
# east (Schenley Plaza) arcade under the east terraces (review defect 4): 1.0 m terrace slab at full depth, ground
# floor set back 3.5 m behind the terrace edge; the arcade floor is the plaza (DEM)
SLAB_T = 1.0
ARC_SET = 3.5

MATS = {
    "MAT_Limestone": (0.70, 0.66, 0.58, 1),
    "MAT_Concrete": (0.62, 0.61, 0.58, 1),
    "MAT_RoofMembrane": (0.55, 0.55, 0.53, 1),
    "MAT_Glass": (0.10, 0.14, 0.18, 1),
    "MAT_GlassBlue": (0.30, 0.37, 0.37, 1),   # review: neutral grey-green reflective (Sep 2026)
    "MAT_GreenRoof": (0.28, 0.38, 0.20, 1),
    "MAT_Paving": (0.60, 0.58, 0.54, 1),
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def dem_at(u, v):
    x, y = W(u, v)
    i = min(max(int(round((x - X0) / CELL)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / CELL)), 0), NY - 1)
    return float(DZ[j, i])


def gz(ring, buf=1.0):
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    best = min(dem_at(u, v) for u in np.linspace(min(us) - buf, max(us) + buf, 24)
               for v in np.linspace(min(vs) - buf, max(vs) + buf, 24))
    return best - 0.6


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
        bsdf.inputs["Roughness"].default_value = 0.15 if "Glass" in n else 0.85

PLAN = {}


def finish(name, bm, wall_mat, roof_mat, roof_min_nz=0.3):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > roof_min_nz else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def prism(name, ring, z0, ztop, wall_mat="MAT_Limestone", roof_mat="MAT_RoofMembrane"):
    """Closed prism over a plan ring (u, v); ztop is a number or a function (u, v) -> z."""
    ring = ccw(ring)
    f = ztop if callable(ztop) else (lambda u, v: ztop)
    PLAN[name] = [W(u, v) for u, v in ring]
    bm = bmesh.new()
    n = len(ring)
    lo = [bm.verts.new((*W(u, v), z0)) for u, v in ring]
    hi = [bm.verts.new((*W(u, v), f(u, v))) for u, v in ring]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return finish(name, bm, wall_mat, roof_mat)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_Limestone", roof_mat="MAT_RoofMembrane"):
    return prism(name, rect(u0, u1, v0, v1), z0, z1, wall_mat, roof_mat)


# ------------------------------------------------------------------------------------------------ the 1968 block
blk = rect(BU0, BU1, BV0, BV1)
g_blk = gz(blk)
box("M_Block", BU0, BU1, BV0, BV1, B_SOFFIT, B_TOP)
box("M_Block_Base", BU0 + INSET, BU1 - INSET, BV0 + INSET, BV1 - INSET, g_blk, B_SOFFIT + 0.05, "MAT_Glass", "MAT_RoofMembrane")

# roof screen ring (four 1 m walls, overlapping at the corners)
rs0, rs1 = RING["S"]
rn0, rn1 = RING["N"]
rw0, rw1 = RING["W"]
re0, re1 = RING["E"]
box("M_Ring_S", rw0, re1, rs0, rs1, B_TOP - 0.1, RING_TOP)
box("M_Ring_N", rw0, re1, rn0, rn1, B_TOP - 0.1, RING_TOP)
box("M_Ring_W", rw0, rw1, rs1 - 0.01, rn0 + 0.01, B_TOP - 0.1, RING_TOP)
box("M_Ring_E", re0, re1, rs1 - 0.01, rn0 + 0.01, B_TOP - 0.1, RING_TOP)

box("M_Pent", *PENT[:4], B_TOP - 0.1, PENT[4], "MAT_Concrete", "MAT_RoofMembrane")
box("M_Core_S", *CORE_S[:4], B_TOP - 0.1, CORE_S[4], "MAT_Concrete", "MAT_RoofMembrane")
box("M_Core_N", *CORE_N[:4], B_TOP - 0.1, CORE_N[4], "MAT_Concrete", "MAT_RoofMembrane")
box("M_Deck_W", *DECK_W[:4], STAIR_W[4] - 0.2, DECK_W[4], "MAT_Concrete", "MAT_RoofMembrane")
box("M_Equip_N", *EQUIP_N[:4], B_TOP - 0.1, EQUIP_N[4], "MAT_Concrete", "MAT_RoofMembrane")
for k, (a, b, c, d, top) in enumerate(UNITS, 1):
    box(f"M_Unit_{k}", a, b, c, d, PENT[4] - 0.1, top, "MAT_Concrete", "MAT_RoofMembrane")

st = rect(*STAIR_W[:4])
box("M_StairW", *STAIR_W[:4], gz(st), STAIR_W[4], "MAT_Concrete", "MAT_RoofMembrane")   # glass + metal panel clad (facades)

# ------------------------------------------------------------------------------------------------ podium + terraces
# The ground floor runs out under terraces on every side of the block; their tops are the terrace levels.
pw = rect(POD_W_U, BU0 + 0.5, POD_S_V, POD_NW_V)
box("M_Podium_W", POD_W_U, BU0 + 0.5, POD_S_V, POD_NW_V, gz(pw), T_W, "MAT_Concrete", "MAT_Paving")
pn1 = rect(BU0 - 0.5, RAMP_U1, BV1 - 0.5, POD_NW_V)
box("M_Podium_NW", BU0 - 0.5, RAMP_U1, BV1 - 0.5, POD_NW_V, gz(pn1), T_N, "MAT_Concrete", "MAT_Paving")
pn2 = rect(RAMP_U1 - 0.01, A_UW + (0.0 if not EPOCH_2024 else 17.4), BV1 - 0.5, POD_N_V)
box("M_Podium_N", RAMP_U1 - 0.01, A_UW + (0.0 if not EPOCH_2024 else 17.4), BV1 - 0.5, POD_N_V, gz(pn2), T_N,
    "MAT_Limestone", "MAT_Paving")
ps = rect(POD_W_U, POD_E_U, POD_S_V, BV0 + 0.5)
box("M_Podium_S", POD_W_U, POD_E_U, POD_S_V, BV0 + 0.5, gz(ps), T_S, "MAT_Concrete", "MAT_Paving")
pe = rect(BU1 - 0.5, POD_E_U - ARC_SET, BV0 + 0.4, POD_E_SPLIT)
box("M_Podium_E", BU1 - 0.5, POD_E_U - ARC_SET, BV0 + 0.4, POD_E_SPLIT, gz(pe), T_E - SLAB_T + 0.02, "MAT_Concrete", "MAT_Paving")
box("M_Podium_E_Slab", BU1 - 0.5, POD_E_U, BV0 + 0.4, POD_E_SPLIT, T_E - SLAB_T, T_E, "MAT_Concrete", "MAT_Paving")
pe2 = rect(BU1 - 0.5, POD_E2_U - ARC_SET, POD_E_SPLIT - 0.01, A_VS)
box("M_Podium_E2", BU1 - 0.5, POD_E2_U - ARC_SET, POD_E_SPLIT - 0.01, A_VS, gz(pe2), T_E2 - SLAB_T + 0.02, "MAT_Concrete", "MAT_Paving")
box("M_Podium_E2_Slab", BU1 - 0.5, POD_E2_U, POD_E_SPLIT - 0.01, A_VS, T_E2 - SLAB_T, T_E2, "MAT_Concrete", "MAT_Paving")
# solid parapets seen by the lidar (the north railing is metal: facade pass)
box("M_Parapet_W", POD_W_U, POD_W_U + 0.35, POD_S_V, POD_NW_V, T_W - 0.1, 6.50, "MAT_Concrete", "MAT_Concrete")
box("M_Parapet_E", POD_E_U - 0.35, POD_E_U, POD_S_V, POD_E_SPLIT, T_E - 0.1, 6.40, "MAT_Concrete", "MAT_Concrete")

# Forbes ramp: sloped top from the sidewalk at the west end to the terrace at the east end
z_r0 = dem_at(RAMP_U0, (POD_NW_V + POD_N_V) / 2) + 0.05
rr = rect(RAMP_U0, RAMP_U1, POD_NW_V, POD_N_V)
prism("M_Ramp_Forbes", rr, gz(rr), lambda u, v: z_r0 + (T_N - z_r0) * (u - RAMP_U0) / (RAMP_U1 - RAMP_U0),
      "MAT_Concrete", "MAT_Paving")

# ------------------------------------------------------------------------------------------------ 2025 addition (EST)
def l2_north_v(u):
    """v of the L2 north (Forbes) edge at u"""
    (u0, v0), (u1, v1) = L2_NW, L2_NE
    return v0 + (v1 - v0) * (u - u0) / (u1 - u0)


def l2_east_u(v):
    """u of the L2 east (Schenley) edge at v"""
    (u0, v0), (u1, v1) = L2_SE, L2_NE
    return u0 + (u1 - u0) * (v - v0) / (v1 - v0)


def l2_soffit(u, v):
    """L2 underside: L2_SOF0 over L1, raking up with the distance beyond the L1 faces to L2_SOF1 at the prow tip"""
    d = max(max(0.0, v - A_VN), max(0.0, u - A_UE))
    dmax = L2_NE[1] - A_VN
    return L2_SOF0 + (L2_SOF1 - L2_SOF0) * min(1.0, d / dmax)


def L2_VERTS():
    """plan points of the L2 solid: outline (ccw) + interior points of the underside"""
    ub, vb = BU1 - INSET, BV1 - INSET
    return {
        "P0": (A_UW, vb), "P1": (ub, vb), "P2": (ub, A_VS_L2), "P3": (A_UE, A_VS_L2), "P4": L2_SE,
        "I3": (l2_east_u(A_VN), A_VN), "P5": L2_NE, "Q": (A_UE, l2_north_v(A_UE)), "P6": L2_NW, "I2": (A_UW, A_VN),
        "I1": (A_UE, A_VN),
    }


L2_SOFFIT_FACES = [("I2", "I1", "Q", "P6"), ("P3", "P4", "I3", "I1"), ("I1", "I3", "P5"), ("I1", "P5", "Q")]


def l2_solid():
    P = L2_VERTS()
    outline = ["P0", "P1", "P2", "P3", "P4", "I3", "P5", "Q", "P6", "I2"]
    bm = bmesh.new()
    lo = {k: bm.verts.new((*W(*P[k]), l2_soffit(*P[k]))) for k in P}
    hi = {k: bm.verts.new((*W(*P[k]), A_TOP)) for k in outline}
    bm.faces.new([hi[k] for k in outline])                                   # green roof
    for i, k in enumerate(outline):                                         # walls
        j = outline[(i + 1) % len(outline)]
        bm.faces.new((lo[k], lo[j], hi[j], hi[k]))
    bm.faces.new([lo[k] for k in ("P0", "P1", "P2", "P3", "I1", "I2")])     # flat underside on the L1 roof
    for f in L2_SOFFIT_FACES:                                               # raked cantilever soffit
        bm.faces.new([lo[k] for k in f])
    return finish("M_Add_L2", bm, "MAT_GlassBlue", "MAT_GreenRoof")


if not EPOCH_2024:
    ub = BU1 - INSET                 # the addition meets the old first-floor glazing line
    vb = BV1 - INSET
    ag = [(A_UW, vb), (ub, vb), (ub, A_VS), (A_UE_G, A_VS), (A_UE_G, A_VN_G), (A_UW, A_VN_G)]
    prism("M_Add_G", ag, gz(ag), A_L1, "MAT_GlassBlue", "MAT_RoofMembrane")
    a1 = [(A_UW, vb), (ub, vb), (ub, A_VS), (A_UE, A_VS), (A_UE, A_VN), (A_UW, A_VN)]
    prism("M_Add_L1", a1, A_L1 - 0.05, A_L2, "MAT_GlassBlue", "MAT_Paving")
    # L2: one closed solid over the canted plan; flat underside on the L1 roof, raked underside over the cantilever
    PLAN["M_Add_L2"] = [W(u, v) for u, v in
                        [(A_UW, vb), (ub, vb), (ub, A_VS_L2), L2_SE, L2_NE, L2_NW]]
    l2_solid()

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} tris, epoch {'2024' if EPOCH_2024 else '2026'}")
(Path(__file__).resolve().parent / "_plan.json").write_text(json.dumps(PLAN))
bpy.ops.wm.save_mainfile()
