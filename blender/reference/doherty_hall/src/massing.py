"""Doherty Hall massing (PASS 1). Re-runnable; run in background Blender:

    blender -b blender/doherty_hall.blend --python blender/reference/doherty_hall/src/massing.py

Rebuilds DOHERTY_HALL > DOHERTY_HALL_MASSING and saves the .blend.

Plan numbers are in the building grid frame G: u along TH = -15.04 deg (CCW from east, i.e. the long axis, ESE
along the Mall), v = 90 deg further (NNE):  x = u cos TH - v sin TH,  y = u sin TH + v cos TH.
The Mall (south) front is at v ~ -283, the back (north, toward Gates/Newell-Simon) at v ~ -217.6.

The roofscape is a set of clay-tile-pitch hip and gable roofs (every slope fits 0.39-0.44 = 21-24 deg) plus flat
roofs on the 2001 west tower, the north-east wing and the stair/lift penthouses. Each massing block is a convex
solid: a plan rectangle (u0, u1, v0, v1), cut from below at the local ground and from above by the MINIMUM of its
roof planes. Blocks overlap where roofs interpenetrate (the union is the building). Every plane is a robust
least-squares fit to the 2024 USGS lidar (src/planefit.py, median |residual| 0.015-0.04 m); wall lines are the
raw-point roof edges (src/lidar_probe.py prof ...). See ../NOTES.md.

A plane is (z0, dz/du, dz/dv, u_ref, v_ref):  z = z0 + dz/du (u - u_ref) + dz/dv (v - v_ref).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/doherty_hall/ref.json"
TH = -15.04
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


# The raw-point plane fits are exact (median 0.015-0.04 m), but the 1 m max-surface DSM stores the uphill edge of each
# cell, so on these 0.43 (23 deg) slopes it reads 0.5 m x 0.43 x (cos 15 + sin 15) ~ +0.25 above the fitted plane
# (pitched blocks read -0.17...-0.21 against it; flat roofs read -0.02). Pitched planes are therefore lifted ROOF_LIFT
# above the fit, to the crowns of the tile courses (the fit runs through crowns and pans alike), as on Smith Hall.
# Set ROOF_LIFT = 0 to model the raw fit exactly.
ROOF_LIFT = 0.05


def flat(z):
    return (z, 0.0, 0.0, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------
# Wall lines (G frame, lidar raw-point roof edges)
U_W_TOWER = 106.8     # west face of the 2001 tower (Wean Hall abuts at u ~106.3)
U_W_BAR = 107.3       # west hip eave of the main bar
U_E_TOWER = 124.4
U_E_NWWING = 139.75
U_SLOT_W, U_SLOT_E = 141.0, 146.4      # open light slot between the two halves of the main bar
U_W_NEWING, U_E_NEWING = 159.7, 174.5
U_E_NESTRIP = 177.6
U_E_NEFLAT = 183.4
U_E_BARE = 180.3
U_E_EBLOCK = 208.7
V_N = -217.6          # north (back) face of the tower and both north wings
V_N_BARW = -245.25    # north eave of the west main bar (NW wing / tower meet it)
V_N_BARE = -243.8     # north eave of the east main bar (courtyard side)
V_S_BAR = -266.25     # south eave of the main bar (Mall side, behind the 1950 wings)
V_S_EM = -264.75      # south eave of the lower east-middle block
V_S_WINGS = -283.1    # south (Mall) eave of the two 1950 front wings

# (name, (u0, u1, v0, v1), [planes], wall material, roof material)
BLOCKS = [
    # ---- 2001 eight-storey addition (west tower), flat roof, rooftop units are not massing
    ("M_WestTower", (U_W_TOWER, U_E_TOWER, -245.0, V_N), [(40.88, -0.013, 0.011, 108.0, -244.0)], "MAT_Brick", "MAT_RoofMembrane"),
    ("M_WestTower_Penthouse", (113.6, 122.6, -246.4, -238.6), [flat(44.68)], "MAT_Brick", "MAT_RoofMembrane"),
    ("M_WestTower_NorthStair", (117.6, 121.9, V_N + 0.1, -211.8), [flat(38.35)], "MAT_Brick", "MAT_RoofMembrane"),
    # ---- 1908 north-west wing: gable, ridge along v at u 130.5 (gable ends north and south)
    ("M_NWWing", (U_E_TOWER, U_E_NWWING, V_N_BARW + 0.3, V_N),
     [(34.16, 0.440, -0.003, 126.0, -244.0), (35.69, -0.431, 0.003, 131.5, -244.0)], "MAT_Brick", "MAT_RoofTile"),
    # ---- 1908 main bar, west half: hip roof, ridge along u at v ~ -255 (39.97)
    ("M_BarWest", (U_W_BAR, U_SLOT_W, V_S_BAR, V_N_BARW),
     [(35.25, 0.002, 0.433, 116.0, -265.5), (38.82, 0.019, -0.412, 123.0, -252.0),
      (35.28, 0.428, -0.003, 107.5, -262.0), (38.79, -0.428, 0.003, 133.0, -262.0)], "MAT_Brick", "MAT_RoofTile"),
    ("M_BarWest_CrossGable", (126.0, 135.2, -253.2, V_N_BARW),
     [(37.69, 0.421, -0.020, 126.5, -251.0), (39.12, -0.422, -0.007, 131.0, -251.0)], "MAT_Brick", "MAT_RoofTile"),
    # brick stack (review defect 7: raw points ~1.0 x 1.3 m centred world (70.7, -272.75), top 41.3-41.56)
    ("M_BarWest_Chimney", (138.55, 139.55, -245.71, -244.41), [flat(41.45)], "MAT_Brick", "MAT_Brick"),
    # ---- light slot between the halves: floor = Mall-level deck, gabled bridge across it
    ("M_Slot_SouthDeck", (U_SLOT_W - 0.2, U_SLOT_E + 0.2, V_S_BAR, -258.2), [flat(19.95)], "MAT_Concrete", "MAT_Concrete"),
    ("M_Slot_NorthDeck", (U_SLOT_W - 0.2, U_SLOT_E + 0.2, -251.7, V_N_BARW - 0.25), [flat(21.27)], "MAT_Concrete", "MAT_Concrete"),
    ("M_Slot_Bridge", (U_SLOT_W - 0.2, U_SLOT_E + 0.2, -258.2, -251.7),
     [(28.91, 0.0, 0.521, 142.0, -258.0), (30.54, 0.0, -0.503, 142.0, -254.5)], "MAT_Brick", "MAT_RoofTile"),
    # ---- 1908 main bar, east half: hip roof, ridge 41.45; cross gable over the north slope at u 169.3
    ("M_BarEast", (U_SLOT_E, U_E_BARE, V_S_BAR, V_N_BARE),
     [(37.00, 0.003, 0.432, 157.0, -265.5), (40.47, 0.0, -0.434, 150.0, -252.0),
      (37.12, 0.439, -0.004, 147.0, -262.0), (40.90, -0.428, 0.009, 171.0, -258.5)], "MAT_Brick", "MAT_RoofTile"),
    # two brick stacks on the north eave (review defect 7: raw points, world (91.85, -278.45) top 43.17 and
    # (108.35, -283.0) top 43.26; both show in the Google 3D h345 obliques)
    ("M_BarEast_ChimneyW", (160.46, 161.46, -245.65, -244.6), [flat(43.15)], "MAT_Brick", "MAT_Brick"),
    ("M_BarEast_ChimneyE", (177.63, 178.53, -245.69, -244.69), [flat(43.2)], "MAT_Brick", "MAT_Brick"),
    ("M_BarEast_CrossGable", (164.0, 174.5, -251.8, V_N_BARE),
     [(39.21, 0.399, -0.034, 165.0, -251.0), (40.91, -0.415, -0.003, 169.7, -251.0)], "MAT_Brick", "MAT_RoofTile"),
    # ---- 1908 north-east wing: gable, ridge along v at u 169.3; flat gutter strip east of it
    ("M_NEWing", (U_W_NEWING, U_E_NEWING, V_N_BARE - 0.5, V_N),
     [(33.86, 0.430, -0.001, 160.5, -244.0), (37.31, -0.381, 0.003, 170.5, -244.0)], "MAT_Brick", "MAT_RoofTile"),
    ("M_NEStrip", (U_E_NEWING, U_E_NESTRIP, V_N_BARE - 0.5, V_N), [flat(35.75)], "MAT_Brick", "MAT_RoofMembrane"),
    ("M_NEStrip_NorthEnd", (U_E_NEWING, U_E_NESTRIP, -220.6, V_N), [flat(38.45)], "MAT_Brick", "MAT_RoofMembrane"),
    # ---- flat-roofed north-east block and its lift / stair penthouse (penthouse runs to grade on its east side)
    ("M_NEFlat", (U_E_NESTRIP, U_E_NEFLAT, -250.3, V_N + 0.05), [(38.35, 0.024, 0.002, 178.0, -244.0)], "MAT_Brick", "MAT_RoofMembrane"),
    ("M_NEPenthouse", (176.8, 186.8, -244.2, -235.7), [flat(41.33)], "MAT_Brick", "MAT_RoofMembrane"),
    # ---- lower east-middle block (south slope + gentle north fall) and the low strip north of it
    ("M_EastMiddle", (176.0, 191.6, V_S_EM, -250.3),
     [(34.90, 0.0025, 0.4375, 181.0, -263.8), (38.66, 0.0, -0.107, 184.0, -254.0)], "MAT_Brick", "MAT_RoofTile"),
    ("M_EastMiddle_NorthStrip", (U_E_NEFLAT, 191.6, -250.3, -245.6), [(36.01, 0.0, -0.315, 184.2, -249.3)], "MAT_Brick", "MAT_RoofTile"),
    ("M_EastMiddle_Monitor", (190.7, 194.3, -261.3, -250.0), [flat(39.6)], "MAT_Brick", "MAT_RoofMembrane"),
    # ---- east block: hip roof, ridge along v at u ~199.2 (38.8), with a cross gable running east at v -255.5
    ("M_EastBlock", (189.8, U_E_EBLOCK, -270.7, -240.4),
     [(-68.263, 0.0, -0.4294, 0.0, 0.0), (152.748, 0.0, 0.4375, 0.0, 0.0),
      (-46.86, 0.43, 0.0, 0.0, 0.0), (126.0, -0.438, 0.0, 0.0, 0.0)], "MAT_Brick", "MAT_RoofTile"),
    ("M_EastBlock_EastLip", (206.9, U_E_EBLOCK, -268.0, -242.5), [flat(35.45)], "MAT_Brick", "MAT_RoofTile"),
    ("M_EastBlock_CrossGable", (199.0, U_E_EBLOCK, -260.6, -250.4),
     [(38.10, 0.0, 0.41, 0.0, -255.5), (38.10, 0.0, -0.41, 0.0, -255.5)], "MAT_Brick", "MAT_RoofTile"),
    # ---- 1950 front wings on the Mall: steep hip margins, low-pitch tops
    ("M_SWWing", (108.8, 126.8, V_S_WINGS, V_S_BAR + 0.3),
     [(31.32, 0.0, 0.391, 113.5, -282.8), (31.38, 0.389, 0.0, 109.2, -279.0), (33.14, 0.093, 0.013, 113.2, -279.0),
      (33.51, -0.104, 0.016, 119.0, -279.0), (32.47, -0.403, 0.0, 124.2, -279.0)], "MAT_Brick", "MAT_RoofTile"),
    ("M_SMidWing", (148.2, 165.6, -283.7, V_S_BAR + 0.3),
     [(32.85, 0.0, 0.381, 152.0, -283.4), (33.11, 0.408, 0.0, 148.5, -279.0), (34.77, 0.104, 0.014, 152.3, -279.0),
      (35.22, -0.112, 0.014, 157.8, -279.0), (34.28, -0.396, 0.0, 162.8, -279.0)], "MAT_Brick", "MAT_RoofTile"),
    # ---- Mall-level forecourt between the 1950 wings (lidar 20.05 flat; bare-earth DEM misses it).
    # The SE re-entrant "terrace" (u 169.8-189.5, v -269.2..-264.75, 22.1) was removed after review: the 22.1 DSM
    # surface is shrub canopy over a walk-level planted bed (Street View Nov 2017), left to the landscape pass.
    ("M_Forecourt", (126.8, 148.2, -281.2, V_S_BAR), [flat(19.98)], "MAT_Concrete", "MAT_Concrete"),
    # ---- north courtyard infill (2-3 storeys, lab sawtooth roof facing north) between the north wings
    ("M_Infill_S", (U_E_NWWING, U_W_NEWING, -245.0, -237.7), [(9.22, 0.003, 0.305, 141.0, -243.5)], "MAT_Brick", "MAT_RoofMembrane"),
    ("M_Infill_M", (U_E_NWWING, U_W_NEWING, -237.7, -229.2), [(8.58, 0.0, 0.325, 141.0, -236.5)], "MAT_Brick", "MAT_RoofMembrane"),
    ("M_Infill_N", (U_E_NWWING, U_W_NEWING, -229.2, V_N), [flat(8.3)], "MAT_Brick", "MAT_RoofMembrane"),
    ("M_Infill_NW_Raised", (143.5, 150.0, -226.2, V_N), [(9.2, 0.0, 0.13, 0.0, -226.0)], "MAT_Brick", "MAT_RoofMembrane"),
    ("M_Infill_NE_Raised", (152.8, 154.7, -224.3, V_N), [flat(10.05)], "MAT_Brick", "MAT_RoofMembrane"),
    ("M_Infill_NorthParapet", (U_E_NWWING, U_W_NEWING, -219.0, V_N), [flat(10.3)], "MAT_Brick", "MAT_RoofMembrane"),
]

# Blocks that do not run down to the ground: the stacks start inside the roof body they rise from, so no sliver of
# them shows below an inset eave.
ZBOT = {"M_BarWest_Chimney": 32.05, "M_BarEast_ChimneyW": 34.0, "M_BarEast_ChimneyE": 37.0}

MATS = {
    "MAT_Brick": (0.80, 0.70, 0.52, 1),         # buff / cream brick (Hornbostel campus brick; facade pass refines)
    "MAT_RoofTile": (0.55, 0.30, 0.22, 1),      # pitched roofs: placeholder tile colour, confirm in facade pass
    "MAT_RoofMembrane": (0.45, 0.45, 0.44, 1),  # flat roofs
    "MAT_Concrete": (0.70, 0.69, 0.66, 1),      # Mall-level decks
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


parent = bpy.data.collections.get("DOHERTY_HALL")
if parent is None:
    parent = bpy.data.collections.new("DOHERTY_HALL")
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get("DOHERTY_HALL_MASSING")
if coll is None:
    coll = bpy.data.collections.new("DOHERTY_HALL_MASSING")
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
    # half-spaces n . (u, v, z) <= d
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
    print("  %-26s z_bot %6.2f  top %6.2f  tris %d" % (name, zb, max(v.co.z for v in ob.data.vertices), t))
print("massing objects", len(BLOCKS), "triangles", tris)
bpy.ops.wm.save_mainfile()
