"""Hall of the Arts massing (PASS 1). Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hall_of_the_arts.blend \
        --python blender/reference/hall_of_the_arts/src/massing.py

Rebuilds HALL_OF_THE_ARTS > HALL_OF_THE_ARTS_MASSING and saves the .blend.

Plan numbers are in the campus grid frame G shared with Baker / CFA / Doherty: u along TH = -15.04 deg (ESE, along
Frew St), v = 90 deg further (NNE, toward Posner Hall / Kraus Campo):
    x = u cos TH - v sin TH,  y = u sin TH + v cos TH        (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)

The former GSIA building (1950-52; Tepper until 2018-ish; gut-renovated as the Hall of the Arts, 2021). Plan (all
lidar; z = NAVD88 - 272; walls from raw-point roof edges, src/edges.py; roofs from src/planefit.py, med|r| 0.01-0.03):
  * SB  south bar along Frew St, 4 storeys, u 337.45..375.8 x v -396.4..-378.2: flat membrane 37.20 in a shallow
        "tray": the outer ~2.7 m of every side rises at 0.16 to ~37.6 at the parapet.  Mechanical block on it.
  * TW  south-east tower at Tech St / Frew St, 5 storeys + , u 371.15..387.35 x v -393.9..-384.85, flat 43.97.
  * WW  west wing (Kraus Campo / Peace Garden side), 4 storeys, u 333.65..345.3 x v -385.5..-358.35, flat 36.53.
        It widens west to u 328.3 (WS) south of v -379.7.
  * SWA south-west addition (the projecting brown-roofed block at the west end of the Frew St front),
        u 328.3..337.6 x v -402.15..-385.5: rims at 36.62 round a raised mono-pitch centre (u 330.3..336.25) that
        rises south from 37.45 to 38.04 (0.034).
  * NW  north wing (the blue-panelled two-storey block facing Kraus Campo), u 341.85..367.3 x v -364.4..-349.8,
        roof 29.84 (north) -> 29.58 (south), with a 0.8 m tall south wall/parapet (30.4) on the court side.
  * CT  one-storey strip between the north wing and the open courtyard, u 345.3..368.3 x v -369.8..-364.4, 28.71,
        with an east arm u 366.6..368.3 down to v -376.5.  The courtyard (u 345.3..366.6 x v -377.6..-369.8) is OPEN
        at grade (DEM 24.7) with trees; lidar sees no returns below 1.5 m there.
  * E9  east wing west half (Tech St), 3 storeys, u 368.3..375.8 x v -378.2..-364.4, flat 33.43.
  * E7  entrance lobby along Tech St (one tall storey, glass front under a flat canopy, steps up from Tech St),
        u 375.8..386.85 x v -382.0..-364.4, flat 31.33.  Between E7 and the tower (v -384.85..-382.0) lidar has no
        returns while the DSM partly reads ~31.7: taken as a glazed skylight strip at the lobby roof level
        (M_EntrySkylight; the facade pass should glaze its top).
Posner Hall (way/27591241) abuts the north wing / east wing on v -364.4 and u 367.3; it is a separate building.
Each massing block is a convex solid: plan rectangle (u0, u1, v0, v1), cut from below at local ground - 1 m (or ZBOT)
and from above by the MINIMUM of its roof planes. Blocks overlap where roofs interpenetrate (the union is the building).
A plane is (z0, dz/du, dz/dv, u_ref, v_ref):  z = z0 + dz/du (u - u_ref) + dz/dv (v - v_ref).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/hall_of_the_arts/ref.json"
SLUG_COLL = "HALL_OF_THE_ARTS"
TH = -15.04
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def flat(z):
    return (z, 0.0, 0.0, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------
# Wall lines (G frame)
SB_U0, SB_U1, SB_V0, SB_V1 = 337.45, 375.8, -396.4, -378.2
TW_U0, TW_U1, TW_V0, TW_V1 = 371.15, 387.35, -393.9, -384.85
WW_U0, WW_U1 = 333.65, 345.3
WW_VS, WW_VN = -385.5, -358.35
WS_U0, WS_VN = 328.3, -379.7          # west strip widening south of v -379.7
SWA_U0, SWA_U1, SWA_V0, SWA_V1 = 328.3, 337.6, -402.15, -385.5
SWA_C_U0, SWA_C_U1 = 330.3, 336.25
NW_U0, NW_U1, NW_V0, NW_V1 = 341.85, 367.3, -364.4, -349.8
SEAM_V = -364.4                       # south wall of the north wing = north wall of E9 / E7 (Posner's south face)
CT_U0, CT_U1, CT_V0 = 345.3, 368.3, -369.8
CTE_U0, CTE_V0 = 366.6, -376.5
E9_U0, E9_U1 = 368.3, 375.8
E7_U1, E7_V0 = 386.85, -382.0

# roof levels / planes
Z_SB = 37.20
Z_SB_EDGE = 37.62
Z_TW = 43.97
Z_WW = 36.53
Z_SWA_RIM = 36.62
SWA_C = (38.02, 0.0, -0.0344, 0.0, -402.0)      # z = 38.02 - 0.0344 (v + 402)
NW_ROOF = (29.84, 0.0, 0.0206, 0.0, -350.75)     # 29.84 at the north eave, falling south
Z_NW_PARAPET = 30.40
Z_CT = 28.71
Z_CTE = 28.75
Z_E9 = 33.43
Z_E7 = 31.33
HVAC = (342.0, 349.5, -388.0, -385.6, 39.00)    # rooftop mechanical block on SB (white boxes in imagery)

# SB tray: perimeter slopes 0.16 from Z_SB (inner line) up to the parapet line
SB_SLOPE = 0.16
SB_IN = 2.65                                      # width of the sloped band

BLOCKS = [
    # ---- south bar (4 storeys) + its sloped perimeter bands + rooftop mechanical
    ("M_SouthBar", (SB_U0, SB_U1, SB_V0, SB_V1), [flat(Z_SB)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_SouthBarEdgeS", (SB_U0, SB_U1, SB_V0, SB_V0 + SB_IN),
     [(Z_SB, 0.0, -SB_SLOPE, 0.0, SB_V0 + SB_IN), flat(Z_SB_EDGE + 0.05)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_SouthBarEdgeN", (SB_U0, SB_U1, SB_V1 - SB_IN, SB_V1),
     [(Z_SB, 0.0, SB_SLOPE, 0.0, SB_V1 - SB_IN), flat(Z_SB_EDGE)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_SouthBarEdgeW", (SB_U0, SB_U0 + SB_IN + 0.3, SB_V0, SB_V1),
     [(Z_SB, -SB_SLOPE, 0.0, SB_U0 + SB_IN + 0.3, 0.0), flat(Z_SB_EDGE + 0.05)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_SouthBarEdgeE", (SB_U1 - 2.2, SB_U1, TW_V1, SB_V1),
     [(Z_SB, SB_SLOPE, 0.0, SB_U1 - 2.2, 0.0), flat(Z_SB_EDGE - 0.1)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_RoofMech", HVAC[:4], [flat(HVAC[4])], "MAT_MetalPanel", "MAT_MetalPanel"),
    # ---- south-east tower
    ("M_Tower", (TW_U0, TW_U1, TW_V0, TW_V1), [flat(Z_TW)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # ---- west wing (+ its westward widening at the south end)
    ("M_WestWing", (WW_U0, WW_U1, WW_VS, -363.3), [flat(Z_WW)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_WestWingN", (WW_U0, NW_U0, -363.3, WW_VN), [flat(Z_WW)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_WestStrip", (WS_U0, WW_U0 + 0.5, WW_VS, WS_VN), [flat(Z_WW + 0.05)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # ---- south-west addition: flat rims + raised mono-pitch centre
    ("M_SWAddition", (SWA_U0, SWA_U1, SWA_V0, SWA_V1), [flat(Z_SWA_RIM)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_SWAdditionRoof", (SWA_C_U0, SWA_C_U1, SWA_V0, SWA_V1), [SWA_C], "MAT_BuffBrick", "MAT_MetalRoofBrown"),
    # ---- north wing (two storeys, blue panels on the north face) + its court-side parapet
    ("M_NorthWing", (NW_U0, NW_U1, NW_V0, NW_V1), [NW_ROOF], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_NorthWingParapet", (CT_U0, NW_U1, SEAM_V, SEAM_V + 0.8), [flat(Z_NW_PARAPET)],
     "MAT_BuffBrick", "MAT_BuffBrick"),
    # ---- one-storey court strip + east arm
    ("M_CourtStrip", (CT_U0, CT_U1, CT_V0, SEAM_V), [flat(Z_CT)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_CourtStripE", (CTE_U0, CT_U1, CTE_V0, CT_V0), [flat(Z_CTE)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # ---- east wing along Tech St
    ("M_EastWing3", (E9_U0, E9_U1, SB_V1, SEAM_V), [flat(Z_E9)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_EastWing2", (E9_U1, E7_U1, E7_V0, SEAM_V), [flat(Z_E7)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # glazed strip between the entrance lobby and the tower: no lidar returns (glass), DSM partly sees ~31.7
    ("M_EntrySkylight", (E9_U1, E7_U1, TW_V1, E7_V0), [flat(Z_E7)], "MAT_BuffBrick", "MAT_RoofMembrane"),
]

# Blocks that do not run down to the ground (they start inside the roof body they rise from).
ZBOT = {
    "M_SouthBarEdgeS": 36.5, "M_SouthBarEdgeN": 36.5, "M_SouthBarEdgeW": 36.5, "M_SouthBarEdgeE": 36.5,
    "M_RoofMech": 36.8, "M_SWAdditionRoof": 36.0, "M_NorthWingParapet": 28.9,
}

MATS = {
    "MAT_BuffBrick": (0.78, 0.66, 0.48, 1),      # tan / buff brick of the 1952 GSIA block (facade pass refines)
    "MAT_RoofMembrane": (0.62, 0.62, 0.60, 1),   # light grey flat roofs (imagery)
    "MAT_MetalRoofBrown": (0.45, 0.32, 0.22, 1), # brown standing-seam centre of the SW addition
    "MAT_MetalPanel": (0.72, 0.73, 0.72, 1),     # rooftop mechanical housings
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def ground_min(u0, u1, v0, v1, buf=1.5):
    best = None
    for (u, v) in [(a, b) for a in np.linspace(u0 - buf, u1 + buf, 12) for b in np.linspace(v0 - buf, v1 + buf, 12)]:
        x, y = W(u, v)
        i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
        if 0 <= i < NX and 0 <= j < NY:
            z = DZ[j * NX + i]
            best = z if best is None else min(best, z)
    return best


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
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85


def convex_block(name, rect, planes, z_bot, wall_mat, roof_mat):
    """Solid = {u0<=u<=u1, v0<=v<=v1, z>=z_bot, z <= every roof plane}. Vertices by enumerating plane triples."""
    u0, u1, v0, v1 = rect
    if u0 > u1:
        u0, u1 = u1, u0
    if v0 > v1:
        v0, v1 = v1, v0
    H = [((-1, 0, 0), -u0), ((1, 0, 0), u1), ((0, -1, 0), -v0), ((0, 1, 0), v1), ((0, 0, -1), -z_bot)]
    for (z0, b, c, ur, vr) in planes:
        a = z0 - b * ur - c * vr                   # z = a + b u + c v  ->  -b u - c v + z <= a
        H.append(((-b, -c, 1.0), a))
    N = np.array([h[0] for h in H], float)
    D = np.array([h[1] for h in H], float)
    pts = []
    n = len(H)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                A = N[[i, j, k]]
                if abs(np.linalg.det(A)) < 1e-9:
                    continue
                p = np.linalg.solve(A, D[[i, j, k]])
                if np.all(N @ p <= D + 1e-6) and not any(np.linalg.norm(p - q) < 1e-4 for q in pts):
                    pts.append(p)
    bm = bmesh.new()
    vs = [bm.verts.new((*W(p[0], p[1]), p[2])) for p in pts]
    bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


tris = 0
for name, rect, planes, wm, rm in BLOCKS:
    zb = ZBOT.get(name, ground_min(*rect) - 1.0)
    ob = convex_block(name, rect, planes, zb, wm, rm)
    t = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris += t
    print("  %-22s z_bot %6.2f  top %6.2f  tris %d" % (name, zb, max(v.co.z for v in ob.data.vertices), t))
print("massing objects", len(BLOCKS), "triangles", tris)
bpy.ops.wm.save_mainfile()
