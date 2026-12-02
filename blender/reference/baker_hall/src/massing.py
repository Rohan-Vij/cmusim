"""Baker Hall massing (PASS 1). Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/baker_hall.blend \
        --python blender/reference/baker_hall/src/massing.py

Rebuilds BAKER_HALL > BAKER_HALL_MASSING and saves the .blend.

Plan numbers are in the campus grid frame G shared with Doherty Hall: u along TH = -15.04 deg (CCW from east, the
long ESE axis of the range, along Frew St / the Mall), v = 90 deg further (NNE, toward the Mall):
    x = u cos TH - v sin TH,  y = u sin TH + v cos TH        (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
Baker runs from the Porter Hall party wall (u 68.6) east to the end pavilion (u 209.2). The Mall (north) side is at
v ~ -339 (wing ends) / -355 (bar face); the Frew St (south, downhill) side at v ~ -374 (bar) / -395 (wing ends).

NOTE: the OSM outline (way/27590907) sits ~6 m EAST (+u) of the lidar building; v agrees. The massing follows the
2024 lidar, so its west party wall with Porter is at u 68.6, not at the OSM shared edge (u ~76).

Roofscape (all lidar, z = NAVD88 - 272): a long bar in four roof segments B1..B3 + the east pavilion (EW / B4), each a
hipped roof with the main ridge along u at v ~ -364.5..-365.6, gutter shelves on the eaves, and a raised cross-hip /
cross-gable over the axis of every wing (gable ends on the bar faces above the lower wing roofs). Three wings run
north to the Mall (N1..N3) and three south toward Frew St (S1..S3); N1, N2, N3, S1, S2 have the curb-hip form
(steep ~0.42 margin then ~0.13 top, ridge along v), S3 is taller with a flat deck and a low central ridge.

Each massing block is a convex solid: plan rectangle (u0, u1, v0, v1), cut from below at local ground - 1 m and from
above by the MINIMUM of its roof planes. Blocks overlap where roofs interpenetrate (the union is the building).
A plane is (z0, dz/du, dz/dv, u_ref, v_ref):  z = z0 + dz/du (u - u_ref) + dz/dv (v - v_ref).
Plane fits: robust least squares on the raw REF lidar (src/planefit.py style, median |res| 0.01-0.04 m); wall lines
are the raw roof-point edges. See ../NOTES.md.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/baker_hall/ref.json"
SLUG_COLL = "BAKER_HALL"
TH = -15.04
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


# The 1 m max-surface DSM stores the uphill edge of each cell, so it reads above a sloped plane fit (on these
# 0.37-0.47 slopes ~0.1-0.25 m); pitched planes are lifted ROOF_LIFT toward the tile crowns, as on Doherty / Smith.
# 0.12 centres the roof residual (bias -0.13 -> -0.09, median |r| 0.138 -> 0.10). Set 0 to model the raw fit exactly.
ROOF_LIFT = 0.12


def flat(z):
    return (z, 0.0, 0.0, 0.0, 0.0)


def ridge_u(h, s, uc):
    """Pair of planes falling both ways from a ridge along v at u = uc, height h, slope s."""
    return [(h, s, 0.0, uc, 0.0), (h, -s, 0.0, uc, 0.0)]


# ---------------------------------------------------------------------------------------------
# Wall lines (G frame, raw-point roof edges)
U_W = 68.6              # party wall with Porter Hall (Porter's roof is ~8 m lower west of it)
U_B12 = 106.5           # B1 | B2 (B2 west gable wall rises above B1's east hip)
U_B23 = 145.6           # B2 | B3
U_B3E = 183.6           # B3 | east pavilion (EW)
U_E = 209.2             # east face of the east pavilion
V_N1, V_N2, V_N3 = -355.1, -355.3, -354.1     # bar north (Mall) faces of B1, B2, B3
V_S1, V_S2, V_S3 = -374.1, -374.5, -375.8     # bar south faces of B1, B2, B3
V_NW = -339.3           # north ends of the three Mall wings (roof returns continue under the Mall tree canopy)
N1U, N2U, N3U = (70.0, 87.4), (109.0, 126.3), (147.9, 165.4)
S1U, S2U, S3U = (88.2, 105.4), (127.0, 144.4), (165.5, 184.1)
V_S1E, V_S2E, V_S3E = -394.4, -394.5, -395.3  # south ends of the Frew St wings
U_B4W = 189.3           # west face of the N-S hipped east pavilion block
V_B4N, V_B4S = -349.9, -380.4
V_EWN, V_EWS = -356.6, -373.3

# fitted planes
P = {
    # B1 (west segment, ridge 36.53 at v -364.4)
    "B1_S": (34.77, -0.019, 0.460, 85.5, -368.2),
    "B1_N": (34.85, 0.006, -0.467, 89.0, -360.8),
    "B1_E": (34.60, -0.432, -0.002, 102.5, -364.0),
    "X78_S": (35.10, 0.0, 0.475, 78.5, -368.8),
    # B2 (ridge 38.21 at v -364.6)
    "B2_S": (36.43, 0.0, 0.455, 110.5, -368.5),
    "B2_N": (36.32, 0.006, -0.462, 129.0, -360.5),
    "B2_E": (36.18, -0.422, -0.000, 141.8, -364.2),
    # B3 (ridge 39.88 at v -364.8) with gutter shelves on both eaves
    "B3_S": (38.39, -0.003, 0.465, 165.0, -368.0),
    "B3_N": (38.79, -0.003, -0.472, 174.5, -362.5),
    "B3_LS": (36.42, 0.002, 0.485, 171.5, -374.6),
    "B3_LN": (36.45, 0.0, -0.40, 0.0, -354.5),
    "X156_S": (38.00, 0.0, 0.467, 156.5, -371.2),
    "X174_S": (37.89, -0.009, 0.467, 174.5, -371.5),
    # raised hips (~0.5 m proud of the main slope) on the side of each cross-hip away from its wing
    "X96_N": (35.63, 0.0, -0.461, 96.5, -361.2),
    "X117_S": (36.77, 0.0, 0.470, 117.2, -369.0),
    "X135_N": (37.02, 0.0, -0.405, 134.8, -361.0),
    "X174_N": (39.11, 0.0, -0.339, 174.5, -361.0),
    # east pavilion: E-W gabled roof (gable on the east face) crossing a lower-pitch N-S hip roof (ridge u 198.9)
    "EW_S": (36.02, 0.008, 0.370, 186.2, -369.8),
    "EW_N": (36.26, -0.002, -0.365, 186.2, -360.8),
    "B4_W": (37.90, 0.30, 0.0, 198.9, 0.0),
    "B4_E": (37.90, -0.28, 0.0, 198.9, 0.0),
    "B4_N": (34.80, 0.0, -0.38, 0.0, -350.0),
    "B4_S": (35.67, 0.001, 0.379, 198.5, -378.0),
    # Mall wings (curb hips: steep margins, low-pitch tops, ridge along v)
    "N1_SW": (30.13, 0.400, -0.003, 71.3, -348.5), "N1_GW": (31.61, 0.134, -0.001, 75.5, -350.0),
    "N1_GE": (31.69, -0.127, 0.0, 81.5, -350.0), "N1_SE": (30.26, -0.400, 0.001, 85.8, -348.5),
    "N1_GN": (31.68, 0.011, -0.076, 78.5, -345.0), "N1_SN": (29.60, 0.0, -0.40, 0.0, V_NW),
    "N2_SW": (31.85, 0.424, -0.001, 110.5, -348.5), "N2_GW": (33.27, 0.128, 0.001, 114.5, -351.0),
    "N2_GE": (33.33, -0.116, 0.004, 120.5, -351.0), "N2_SE": (32.00, -0.430, 0.005, 124.7, -348.5),
    "N2_GN": (33.35, 0.009, -0.073, 117.5, -345.4), "N2_SN": (31.20, 0.0, -0.42, 0.0, V_NW),
    "N3_SW": (33.52, 0.430, -0.001, 149.4, -348.5), "N3_GW": (34.98, 0.168, -0.002, 153.5, -350.5),
    "N3_GE": (35.05, -0.174, -0.003, 159.5, -350.5), "N3_SE": (33.58, -0.420, 0.0, 163.8, -348.5),
    "N3_GN": (34.96, 0.009, -0.115, 156.0, -344.8), "N3_SN": (32.90, 0.0, -0.43, 0.0, V_NW),
    # Frew St wings
    "S1_SW": (30.33, 0.421, -0.004, 89.7, -383.5), "S1_GW": (31.68, 0.131, -0.004, 93.5, -382.5),
    "S1_GE": (31.78, -0.138, 0.007, 99.5, -382.5), "S1_SE": (30.38, -0.437, 0.001, 103.8, -383.5),
    "S1_GS": (31.60, 0.0, 0.120, 96.5, -389.2), "S1_SS": (30.02, 0.004, 0.422, 96.5, -393.4),
    "S2_SW": (31.85, 0.423, -0.004, 128.5, -383.5), "S2_GW": (33.24, 0.152, 0.002, 132.1, -382.5),
    "S2_GE": (33.46, -0.119, 0.0, 138.0, -382.5), "S2_SE": (32.14, -0.486, 0.003, 142.6, -383.5),
    "S2_GS": (33.25, 0.014, 0.121, 135.0, -389.2), "S2_SS": (32.20, 0.0, 0.420, 135.0, -393.0),
    # S3: low outer eave strips, flat deck 37.43, low central ridge, hip to the south
    "S3_W": (35.16, 0.390, 0.001, 166.5, -383.0), "S3_E": (35.26, -0.393, 0.001, 183.1, -383.0),
    "S3_RW": (37.83, 0.273, 0.0, 172.8, -383.0), "S3_RE": (38.09, -0.376, 0.001, 176.2, -383.0),
    "S3_S": (36.00, 0.0, 0.412, 174.5, -392.1),
}

# Bar north wall: where a Mall wing joins, the wing roof runs in to the bar wall at V_WALL_N and the cross-gable
# rises from it; between the wings the bar eave overhangs ~1.5 m to V_N1/V_N2/V_N3 (raw-point eave line).
V_WALL_N = -356.6


def bar(name, u0, u1, v_s, v_n_eave, planes, wing_u):
    """Bar segment = body to the north wall + eave strips over the gaps beside its north wing."""
    out = [(name, (u0, u1, v_s, V_WALL_N), planes)]
    for i, (a, b) in enumerate([(u0, wing_u[0]), (wing_u[1], u1)]):
        if b - a > 0.3:
            out.append(("%s_NorthEave%d" % (name, i), (a, b, V_WALL_N, v_n_eave), planes))
    return [(n, r, pl, "MAT_Brick", "MAT_RoofTile") for (n, r, pl) in out]


# (name, (u0, u1, v0, v1), [planes], wall material, roof material)
BLOCKS = bar("M_B1", U_W, U_B12, V_S1, V_N1, [P["B1_S"], P["B1_N"], P["B1_E"]], N1U) + [
    # ---- B1: west segment; gable wall on the Porter side, hip end on the east
    ("M_B1_SouthShelf", (U_W, U_B12 - 3.0, V_S1, -371.6), [flat(33.10)], "MAT_Brick", "MAT_RoofTile"),
    ("M_B1_NorthLip", (N1U[1], U_B12 - 3.0, -356.6, V_N1), [flat(33.15)], "MAT_Brick", "MAT_RoofTile"),
    # cross-hip over the N1 axis: gable on the north wall above N1, short raised hip down the south slope
    ("M_B1_CrossN1", (N1U[0], N1U[1], -373.0, V_WALL_N), ridge_u(36.60, 0.43, 78.3) + [P["X78_S"], flat(36.60)],
     "MAT_Brick", "MAT_RoofTile"),
    # cross-hip over the S1 axis: full-height gable on the south face above S1, short raised hip on the north slope
    ("M_B1_CrossS1", (S1U[0], S1U[1], V_S1, -359.6), ridge_u(36.50, 0.45, 96.5) + [P["X96_N"], flat(36.50)],
     "MAT_Brick", "MAT_RoofTile"),
] + bar("M_B2", U_B12, U_B23, V_S2, V_N2, [P["B2_S"], P["B2_N"], P["B2_E"]], N2U) + [
    # ---- B2: gable wall on the west (above B1's hip), hip end on the east
    ("M_B2_SouthShelf", (U_B12, U_B23 - 3.0, V_S2, -371.9), [flat(35.00)], "MAT_Brick", "MAT_RoofTile"),
    ("M_B2_NorthLip", (N2U[1], U_B23 - 3.0, -356.9, V_N2), [flat(34.75)], "MAT_Brick", "MAT_RoofTile"),
    ("M_B2_CrossN2", (N2U[0], N2U[1], -371.6, V_WALL_N), ridge_u(38.25, 0.435, 117.3) + [P["X117_S"], flat(38.25)],
     "MAT_Brick", "MAT_RoofTile"),
    ("M_B2_CrossS2", (S2U[0], S2U[1], V_S2, -358.4), ridge_u(38.22, 0.42, 135.2) + [P["X135_N"], flat(38.22)],
     "MAT_Brick", "MAT_RoofTile"),
    # brick chimney mass on the north slope behind the N2 gable, with two flues (raw points; tops 38.95 / 39.42)
    ("M_B2_Chimney", (114.6, 120.6, -359.6, -357.6), [flat(38.95)], "MAT_Brick", "MAT_Brick"),
    ("M_B2_FlueW", (114.6, 115.6, -359.6, -357.6), [flat(39.42)], "MAT_Brick", "MAT_Brick"),
    ("M_B2_FlueE", (118.8, 120.6, -359.6, -357.6), [flat(39.42)], "MAT_Brick", "MAT_Brick"),
] + bar("M_B3", U_B23, U_B3E, V_S3, V_N3, [P["B3_S"], P["B3_N"]], N3U) + [
    # ---- B3: highest segment, gable walls both ends; flat eave strip on the south, gutter shelf on the NE
    ("M_B3_SouthEave", (U_B23, U_B3E, V_S3, -373.0), [flat(36.35)], "MAT_Brick", "MAT_RoofTile"),
    ("M_B3_NorthShelf", (N3U[1], U_B3E, -360.4, V_N3), [flat(37.61), P["B3_LN"]], "MAT_Brick", "MAT_RoofTile"),
    ("M_B3_CrossN3", (N3U[0], N3U[1], -373.0, V_WALL_N), ridge_u(39.85, 0.44, 156.6) + [P["X156_S"], flat(39.85)],
     "MAT_Brick", "MAT_RoofTile"),
    ("M_B3_CrossS3", (S3U[0], S3U[1], -373.5, -358.4), ridge_u(39.85, 0.45, 174.5) + [P["X174_S"], P["X174_N"], flat(39.85)],
     "MAT_Brick", "MAT_RoofTile"),
    ("M_B3_Chimney", (154.0, 159.0, -359.5, -357.6), [flat(40.44)], "MAT_Brick", "MAT_Brick"),
    # ---- east pavilion: E-W gabled roof (gable on the east face) over a N-S hip block
    ("M_EW", (U_B3E, U_E, V_EWS, V_EWN), [P["EW_S"], P["EW_N"], flat(37.90)], "MAT_Brick", "MAT_RoofTile"),
    ("M_B4", (U_B4W, U_E, V_B4S, V_B4N), [P["B4_W"], P["B4_E"], P["B4_N"], P["B4_S"], flat(37.90)],
     "MAT_Brick", "MAT_RoofTile"),
    # ---- Mall wings
    ("M_N1", (N1U[0], N1U[1], V_WALL_N, V_NW), [P[k] for k in ("N1_SW", "N1_GW", "N1_GE", "N1_SE", "N1_GN", "N1_SN")],
     "MAT_Brick", "MAT_RoofTile"),
    ("M_N2", (N2U[0], N2U[1], V_WALL_N, V_NW), [P[k] for k in ("N2_SW", "N2_GW", "N2_GE", "N2_SE", "N2_GN", "N2_SN")],
     "MAT_Brick", "MAT_RoofTile"),
    ("M_N3", (N3U[0], N3U[1], V_WALL_N, V_NW), [P[k] for k in ("N3_SW", "N3_GW", "N3_GE", "N3_SE", "N3_GN", "N3_SN")],
     "MAT_Brick", "MAT_RoofTile"),
    # ---- Frew St wings
    ("M_S1", (S1U[0], S1U[1], V_S1E, V_S1), [P[k] for k in ("S1_SW", "S1_GW", "S1_GE", "S1_SE", "S1_GS", "S1_SS")],
     "MAT_Brick", "MAT_RoofTile"),
    ("M_S2_Chimney", (134.9, 136.9, -385.6, -384.5), [flat(34.75)], "MAT_Brick", "MAT_Brick"),
    ("M_S2", (S2U[0], S2U[1], V_S2E, V_S2), [P[k] for k in ("S2_SW", "S2_GW", "S2_GE", "S2_SE", "S2_GS", "S2_SS")],
     "MAT_Brick", "MAT_RoofTile"),
    ("M_S3_Gutter", (S3U[0], S3U[1], -377.4, V_S3), [flat(35.22)], "MAT_Brick", "MAT_RoofTile"),
    ("M_S3", (S3U[0], S3U[1], V_S3E, -377.4), [P["S3_W"], P["S3_E"], P["S3_S"], flat(35.80)], "MAT_Brick", "MAT_RoofTile"),
    ("M_S3_Deck", (167.5, 181.6, V_S3E, -377.4), [P["S3_S"], flat(37.43)], "MAT_Brick", "MAT_RoofTile"),
    ("M_S3_Ridge", (171.0, 178.0, V_S3E, -377.4), [P["S3_RW"], P["S3_RE"], P["S3_S"]], "MAT_Brick", "MAT_RoofTile"),
]

# B3's north strip east of N3 is a projecting bay with its own wall (review defect 4: M_B3_NorthShelf gets a body in
# facades.py). Its roof (36.4-37.6) lies wholly above the bar's eave strip there (35.0-36.1), so that strip is dropped:
# it would only cut a second soffit through the bay's front wall. The lidar surface is unchanged.
BLOCKS = [b for b in BLOCKS if b[0] != "M_B3_NorthEave1"]

# Blocks that do not run down to the ground (stacks start inside the roof body they rise from).
ZBOT = {"M_B2_Chimney": 36.0, "M_B2_FlueW": 36.0, "M_B2_FlueE": 36.0, "M_B3_Chimney": 37.5, "M_S2_Chimney": 32.5}

MATS = {
    "MAT_Brick": (0.80, 0.70, 0.52, 1),     # buff / yellow Hornbostel campus brick (facade pass refines)
    "MAT_RoofTile": (0.55, 0.30, 0.22, 1),  # pitched roofs: placeholder clay-tile colour, confirm in facade pass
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
        if abs(b) > 0.2 or abs(c) > 0.2:
            z0 += ROOF_LIFT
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
