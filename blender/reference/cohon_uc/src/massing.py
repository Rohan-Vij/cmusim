"""Cohon University Center massing (PASS 1). Re-runnable; run in background Blender:

    blender -b blender/cohon_uc.blend --python blender/reference/cohon_uc/src/massing.py

Rebuilds COHON_UC > COHON_UC_MASSING and saves the .blend.

Plan numbers are in the building grid frame G: u along TH = -16.2 deg (CCW from east: ESE, parallel to Forbes Ave
and the Cut-side west bar's short side), v = 90 deg further (NNE, toward Forbes Ave):
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH.
West (Cut) face of the long west bar at u 289.2, Forbes (north) face of the 2016 addition at v 5.9, south face of
the south-east block at v -146.4, east face at u 388.9.

Every wall line is a raw-point lidar roof edge (src/runs.py, 0.25 m steps); every roof is a robust least-squares
plane fit to the 2024 USGS lidar (src/planefit.py, median |res| 0.013-0.06 m) or a p90 flat level. Pitched planes
are lifted ROOF_LIFT above the fit (the DSM keeps the high edge of each 1 m cell), flat roofs FLAT_LIFT. Each block
is a convex solid: plan rectangle (u0, u1, v0, v1) cut from below at local ground - 1 m and from above by the
minimum of its roof planes. Blocks overlap where they meet (the union is the building). See ../NOTES.md.

A plane is (a, b, c):  z = a + b*u + c*v  (absolute G coordinates).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/cohon_uc/ref.json"
SLUGC = "COHON_UC"
TH = -16.2
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ROOF_LIFT = 0.05
FLAT_LIFT = 0.04


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def flat(z):
    return (z, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------
# Wall lines (G frame)
U_WB_W = 289.4        # west (Cut) face of the long west bar (pier / upper-wall plane; lidar roof edge 289.0, eave lip 289.1)
U_PAV_W = 284.6       # west gable ends of the two end pavilions
U_WB_E = 304.0        # east face of the west bar (the low 27.8 strip / middle block start here)
V_NP_N = -12.5        # north face of the north end pavilion and the north strip
V_NP_S = -21.8        # north pavilion south eave = west bar roof start
V_SP_N = -138.0       # south pavilion north eave
V_SP_S = -146.9       # south pavilion south face
U_CY_W, U_CY_E = 308.0, 330.8   # Merson Courtyard (open to the south), west and east edges
V_CY_N = -118.9                 # courtyard north edge in the two concave bays (the rotunda drum face)
U_MB_E = 329.1        # east face of the middle block and of McConomy Auditorium
U_POD_E = 344.0       # east edge of the central 27.8 podium strip (west face of the gymnasium)
V_GYM_S, V_GYM_N = -92.0, -49.3
U_GYM_W, U_GYM_E = 343.5, 378.5
U_SE_W, U_SE_E = 334.7, 388.9
V_SE_S, V_SE_N = -146.4, -114.8
V_NA_S = -20.6        # south face of the north addition (service court side)
U_NA_W, U_NA_E = 327.8, 360.7

# Gymnasium hip planes (planefit GyN / GyS / GyW / GyE), flat top at 34.9
GYM_N = (12.623, 0.0008, -0.3642)
GYM_S = (64.944, -0.0011, 0.3680)
GYM_W = (-83.228, 0.3318, -0.0010)
GYM_E = (156.039, -0.3309, -0.0008)

# (name, (u0, u1, v0, v1), [planes], wall material, roof material)
BLOCKS = [
    # ---- long west bar on the Cut (flat 31.56) and its two gabled end pavilions (ridges along u, pediments west)
    ("M_WestBar", (U_WB_W, U_WB_E, V_SP_N, V_NP_S), [flat(31.56)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_NorthPavilion", (U_PAV_W, 307.0, V_NP_S, V_NP_N),
     [(39.286, 0.0, 0.3531), (27.371, 0.0, -0.3210)], "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_SouthPavilion", (U_PAV_W, 304.2, V_SP_S, V_SP_N),
     [(87.310, 0.0, 0.3832), (-8.164, 0.0, -0.2881)], "MAT_BuffBrick", "MAT_MetalRoof"),
    # ---- middle block (31.49) and McConomy Auditorium (32.58) east of the west bar
    ("M_MiddleBlock", (U_WB_E - 0.2, U_MB_E, -92.6, -59.7), [flat(31.49)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_MiddleBlock_N", (309.0, U_MB_E, -59.9, -48.0), [flat(31.49)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Auditorium", (309.5, U_MB_E, -48.2, -23.5), [flat(32.58)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_StairBox", (U_WB_E - 0.2, 309.6, -43.1, -40.1), [flat(31.2)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # auditorium east annex (projection / stage-side rooms) on the podium strip
    ("M_AudEast", (333.3, 340.8, -53.6, -28.9), [flat(31.05)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_AudEast_S", (333.3, 338.8, -53.6, -46.7), [flat(31.85)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_AudEast_N", (333.3, 338.8, -35.6, -28.9), [flat(31.85)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_AudEast_W", (331.2, 333.5, -45.6, -36.1), [flat(31.05)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_AudEast_Vent", (335.2, 336.9, -38.6, -35.9), [flat(32.55)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # ---- the 27.8 podium (two-storey connective tissue: lobbies, Kirr Commons, Black Chair, corridors)
    ("M_Podium_Rotunda", (U_WB_E - 0.2, U_POD_E, V_CY_N, -92.4), [flat(27.82)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # courtyard (north) face: solid bays at the corners and a central portal under the drum; two concave bays
    # between them (u 311.8-317.5 and 321.2-327.2) open up to the drum face
    ("M_Podium_BayW", (U_CY_W - 0.2, 311.8, -123.2, V_CY_N + 0.2), [flat(27.95)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Podium_Portal", (317.5, 321.2, -122.2, V_CY_N + 0.2), [flat(27.87)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Podium_BayE", (327.2, U_CY_E + 0.2, -123.0, V_CY_N + 0.2), [flat(28.15)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Podium_CourtW", (U_WB_E - 0.2, U_CY_W, -144.6, V_CY_N + 0.2), [flat(27.88)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Podium_CourtE", (U_CY_E, U_SE_W + 0.2, -144.6, V_CY_N + 0.2), [flat(28.19)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Podium_East", (U_POD_E - 0.2, 382.0, V_SE_N + 0.2, V_GYM_S + 0.2), [flat(27.80)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Podium_Spine", (U_MB_E - 0.2, U_POD_E, -92.6, V_NA_S + 0.2), [flat(27.85)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Podium_WestN", (U_WB_E - 0.2, 309.7, -59.9, V_NP_S + 0.2), [flat(27.85)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Podium_North", (306.8, U_NA_W + 0.2, -23.7, V_NP_N), [flat(27.85)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # inset 0.05 m from the north strip's W / N faces (review: exact coplanar pair with M_Podium_North)
    ("M_Podium_NorthBand", (306.85, U_NA_W + 0.15, -15.3, V_NP_N - 0.05), [flat(29.2)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # service-court canopy along the spine's east wall (glazed, slab 4.5 m above the court, falls 0.11 to the east)
    ("M_ServiceCanopy", (U_POD_E - 0.1, 348.2, -47.8, -21.2), [(60.553, -0.11, 0.0)], "MAT_MetalPanel", "MAT_MetalPanel"),
    # ---- north addition on Forbes Ave (2016): flat roof with a row of seven skylights, raised Forbes-front band
    ("M_NorthAdd", (U_NA_W, U_NA_E, V_NA_S, 0.9), [flat(27.79)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # Forbes end (review, Wikimedia 2016 photos): the NW corner is a black box over a ground floor recessed ~2 m
    # behind dark columns, so the full-height block starts at u 332.3 and the box above is its own solid
    ("M_NorthAdd_Front", (332.3, U_NA_E, 0.7, 5.9), [flat(27.79)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_NorthAdd_FrontBox", (330.3, 332.4, 0.7, 5.9), [flat(27.79)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_NorthAdd_FrontBand", (330.3, U_NA_E, 3.9, 5.9), [flat(29.25)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_NorthAdd_WestParapet", (U_NA_W, 329.0, -15.0, 0.85), [flat(29.4)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # ---- Wiegand Gymnasium: standing-seam hip roof (pitch 0.33-0.37), flat top 34.9 with a raised monitor
    ("M_Gym", (U_GYM_W, U_GYM_E, V_GYM_S, V_GYM_N), [GYM_N, GYM_S, GYM_W, GYM_E, flat(34.9)], "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_Gym_Monitor", (357.0, 365.0, -75.2, -62.2), [flat(35.7)], "MAT_MetalRoof", "MAT_RoofMembrane"),
    # projecting entrance bay at the centre of the east (track-side) wall
    ("M_Gym_EastBay", (U_GYM_E - 0.5, 380.1, -74.0, -67.0), [flat(31.5)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # ---- mechanical / service blocks between the gymnasium and the south-east block
    ("M_MidEast", (U_POD_E - 0.2, 358.7, -110.2, -98.8), [flat(30.1)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_MidEast_S", (353.0, 375.5, -114.0, -110.3), [flat(30.1)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_MechPenthouse", (358.5, 372.0, -111.5, -95.5), [flat(31.9)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_MechPenthouse_S", (362.0, 366.5, -113.6, -111.3), [flat(31.8)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_MechStack", (359.0, 363.3, -95.7, -92.0), [flat(30.25)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # ---- south-east block (flat 30.08) with the long sloped clerestory band along its south side
    ("M_SouthEast", (U_SE_W, U_SE_E, V_SE_S, V_SE_N), [(29.186, 0.0, -0.0064)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # clerestory band: ridge 31.87 at v -142.3, north slope 0.43 meets the flat roof at v -138.15, south eave 30.64
    ("M_SouthEast_Clerestory", (U_SE_W, U_SE_E, V_SE_S, -138.0),
     [(-29.049, 0.0, -0.428), (75.990, 0.0, 0.3101)], "MAT_BuffBrick", "MAT_MetalRoof"),
    # ---- small north tower on the Forbes side of the north pavilion (outside the OSM outline; lidar block
    #      29.3 flat, 6.5 x 4.8 m) and its low link to the north strip
    ("M_NorthTower", (304.1, 310.6, -10.5, -5.7), [flat(29.3)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_NorthTower_Link", (306.2, 308.3, V_NP_N - 0.2, -10.4), [flat(22.8)], "MAT_BuffBrick", "MAT_RoofMembrane"),
]

# (name, centre (u, v), radius, top z, wall material, roof material, segments)
CYLINDERS = [
    # Rotunda drum over Merson Courtyard (circle fit to the raw rim points, src/circfit.py); radial louvre roof
    ("M_Rotunda", (319.42, -108.76), 10.1, 34.6, "MAT_BuffBrick", "MAT_MetalRoof", 40),
    # East rotunda (stair / entrance drum on the track side) and its cupola
    ("M_EastRotunda", (385.15, -94.9), 6.3, 27.86, "MAT_BuffBrick", "MAT_RoofMembrane", 28),
    ("M_EastRotunda_Cupola", (385.15, -95.0), 2.75, 29.7, "MAT_BuffBrick", "MAT_MetalRoof", 20),
]

# Blocks that start on a roof, not at the ground
ZBOT = {"M_ServiceCanopy": 21.85, "M_NorthAdd_FrontBox": 22.45, "M_SouthEast_Clerestory": 30.0, "M_Gym_Monitor": 33.5, "M_Podium_NorthBand": 27.85, "M_NorthAdd_FrontBand": 27.75, "M_NorthAdd_WestParapet": 27.75,
        "M_AudEast_S": 29.0, "M_AudEast_N": 29.0, "M_EastRotunda_Cupola": 26.0, "M_MechPenthouse": 26.0, "M_MechPenthouse_S": 26.0, "M_MechStack": 26.0, "M_AudEast_Vent": 29.0}

MATS = {
    "MAT_BuffBrick": (0.80, 0.71, 0.55, 1),     # buff brick / cast stone (matches the Hornbostel campus palette)
    "MAT_MetalRoof": (0.55, 0.57, 0.58, 1),     # grey standing-seam metal (gym hip, pavilion gables, rotunda)
    "MAT_RoofMembrane": (0.72, 0.72, 0.70, 1),  # light grey flat roofs
    "MAT_MetalPanel": (0.45, 0.55, 0.52, 1),    # service-court canopy (green-tinted glazing on a steel frame)
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def ground_min_pts(pts):
    best = None
    for (u, v) in pts:
        x, y = W(u, v)
        i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
        if 0 <= i < NX and 0 <= j < NY:
            z = DZ[j * NX + i]
            best = z if best is None else min(best, z)
    return best


def ground_min(u0, u1, v0, v1, buf=1.5):
    return ground_min_pts([(a, b) for a in np.linspace(u0 - buf, u1 + buf, 12) for b in np.linspace(v0 - buf, v1 + buf, 12)])


parent = bpy.data.collections.get(SLUGC)
if parent is None:
    parent = bpy.data.collections.new(SLUGC)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUGC + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUGC + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    m.diffuse_color = col
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85


def finish(name, bm, wall_mat, roof_mat):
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


def convex_block(name, rect, planes, z_bot, wall_mat, roof_mat):
    """Solid = {u0<=u<=u1, v0<=v<=v1, z>=z_bot, z <= every roof plane}. Vertices by enumerating plane triples."""
    u0, u1, v0, v1 = rect
    u0, u1 = min(u0, u1), max(u0, u1)
    v0, v1 = min(v0, v1), max(v0, v1)
    H = [((-1, 0, 0), -u0), ((1, 0, 0), u1), ((0, -1, 0), -v0), ((0, 1, 0), v1), ((0, 0, -1), -z_bot)]
    for (a, b, c) in planes:
        a += ROOF_LIFT if (abs(b) > 0.1 or abs(c) > 0.1) else FLAT_LIFT
        H.append(((-b, -c, 1.0), a))           # z <= a + b u + c v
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
    return finish(name, bm, wall_mat, roof_mat)


def cylinder(name, centre, r, z_top, z_bot, wall_mat, roof_mat, seg):
    bm = bmesh.new()
    cu, cv = centre
    ring = [(cu + r * math.cos(2 * math.pi * k / seg), cv + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    vs = []
    for z in (z_bot, z_top + FLAT_LIFT):
        vs += [bm.verts.new((*W(u, v), z)) for (u, v) in ring]
    bmesh.ops.convex_hull(bm, input=vs)
    return finish(name, bm, wall_mat, roof_mat)


tris = 0
for name, rect, planes, wm, rm in BLOCKS:
    zb = ZBOT.get(name, ground_min(*rect) - 1.0)
    ob = convex_block(name, rect, planes, zb, wm, rm)
    t = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris += t
    print("  %-26s z_bot %6.2f  top %6.2f  tris %d" % (name, zb, max(v.co.z for v in ob.data.vertices), t))
for name, centre, r, zt, wm, rm, seg in CYLINDERS:
    zb = ZBOT.get(name, ground_min(centre[0] - r, centre[0] + r, centre[1] - r, centre[1] + r) - 1.0)
    ob = cylinder(name, centre, r, zt, zb, wm, rm, seg)
    t = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris += t
    print("  %-26s z_bot %6.2f  top %6.2f  tris %d" % (name, zb, zt, t))
print("massing objects", len(BLOCKS) + len(CYLINDERS), "triangles", tris)
bpy.ops.wm.save_mainfile()
