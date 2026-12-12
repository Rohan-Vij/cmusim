# Courtyard Pittsburgh University Center (100 Lytton Ave; opened 1988 as the Holiday Inn University Center, later
# Wyndham, Courtyard by Marriott since the 2024 renovation) massing for CMU Sim. Not CMU (cmu:false).
# Re-runnable; rebuilds COURTYARD_MARRIOTT_OAKLAND > COURTYARD_MARRIOTT_OAKLAND_MASSING and saves the .blend:
#   blender -b blender/courtyard_marriott_oakland.blend --python blender/reference/courtyard_marriott_oakland/src/massing.py
# The OSM way 543156474 covers the whole block: the 9-storey hotel slab, its two podium decks and the 4-storey
# "UPMC University Center Medical Building" wing on the NW (same outline in OSM, so it is part of this hero).
# Every number below is measured from the USGS 3DEP 2024 lidar points in ref.json (src/edges.py, src/lidar_probe.py,
# src/dem_prof.py; see NOTES.md).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid: origin O = (-776, 132) world, rotated +43.43 deg (CCW) from world:
#       x = OX + u cos - v sin, y = OY + u sin + v cos.
#       u runs SW (Lytton Ave) -> NE (Tennyson Ave parking), v runs SE (Alumni Hall end) -> NW (medical wing).
#       Every OSM edge is at 43.38-43.46 deg, and the lidar edges are straight in this grid.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "courtyard_marriott_oakland", "COURTYARD_MARRIOTT_OAKLAND", "COURTYARD_MARRIOTT_OAKLAND_MASSING"

TH = 43.43
OX, OY = -776.0, 132.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ======================= measured lines (grid G, metres) =======================
# ---- hotel slab (9 storeys over the podium; precast, dark standing-seam gable roof) ----
# End pavilions (flat 38.45 decks, 0.35-0.4 m proud of the middle): roof edge p1/p99 u -16.80 / 2.70 (v -58..-50 and
# v 2..11), max -17.0 / 2.85. Middle (sloped roof): roof edge p1/p99 u -16.45 / 2.32; NE wall returns z 20-37 at u
# 1.7-2.5. SE face: roof p1 v -58.0, wall returns v -58.3. NW face: roof p99 v 10.3-10.5, wall returns v 10.37-11.0.
T_SW_END, T_NE_END = -16.85, 2.75
T_SW, T_NE = -16.50, 2.35
T_SE, T_NW = -58.25, 10.95
Z_TDECK = 38.45        # flat end decks (raw p50 38.43-38.47 over 2 x 170 m2)
Z_TPAR = 38.80         # edge rim round the end decks (edge cells p50 38.75-38.81)
# Gable over the middle: ridge along v. Least-squares on the slope returns: ridge u -7.07 (centre of -16.50..2.35),
# z 42.30, slope 0.38 m/m (21 deg); eaves z 38.75 at the walls (edge cells 38.7-38.8). Vertical gable ends at v -49.6
# (rows -51..-50 flat 38.4, row -50..-49 rim) and v 2.5 (rows 2..3 flat, 1..2 slope).
G_V0, G_V1 = -49.60, 2.50
G_RU, G_RZ, G_K, G_EZ = -7.075, 42.30, 0.38, 38.75
# Recessed plant well in the SE end of the gable: floor 38.4 (raw p50 38.38-38.46), u -10.1..-4.0, v -49.0..-42.0,
# split by a 2 m wall at 40.6 (u -8.0..-6.0, raw 40.55-40.61).
W_U0, W_U1, W_V0, W_V1 = -10.10, -4.00, -49.00, -42.00
# Elevator / stair penthouse on the SW slope: raw 44.00-44.10 (rim 44.2-44.3) u -17.0..-6.05, v -27.0..-19.7.
PH = (-17.00, -6.05, -27.00, -19.70)
Z_PH = 44.10
# Rooftop units on the end decks (raw clusters): low part 39.8-40.1, taller fan housing 41.0-41.3.
UNIT_SE_LO, UNIT_SE_HI = (-9.50, -5.50, -57.90, -53.40), (-9.20, -6.00, -55.00, -53.40)
UNIT_NW_LO, UNIT_NW_HI = (-9.50, -5.50, 4.70, 9.25), (-9.20, -6.00, 4.70, 7.00)
# Projecting bays on the NE face, flat tops at 33.20-33.47 (two storeys under the deck), 1.2-1.5 m deep:
# NW one u 2.35..3.80, v -12.0..-0.2 (raw x 2.60-3.77, y -11.87..-0.19); SE one u ..3.95, v -58.25..-49.1.
BAY_N = (2.35, 3.80, -12.00, -0.20)
BAY_S = (2.35, 3.95, -58.25, -49.10)
Z_BAY = 33.40

# ---- podium decks (2 storeys, flat dark roof at 17.30; raw p50 17.29-17.31 over ~2500 points each) ----
Z_POD = 17.30
# NE deck: u to 16.65 (p99 16.4-16.6), SE v -57.75 (p1 -57.4..-57.6). NW edge steps: v -7.1 for u < 6.8, v -3.3 beyond
# (p99 -3.3..-3.8; OSM has -6.85 / -9.16, but 17.3 returns run 4 m further NW, clear of the street trees).
NE_POD = [(T_NE, -57.75), (16.65, -57.75), (16.65, -3.30), (6.80, -3.30), (6.80, -7.10), (T_NE, -7.10)]
# SW deck: u -29.05 .. -19.30 (p1 -28.9..-29.15, p99 -19.2..-19.8), v -49.35 .. -9.80. Between it and the slab a
# 2.5 m slot open to the ground (DSM 11.16 = DEM at u -19..-17.5): it is NOT joined to the slab above grade.
SW_POD = rectG(-29.05, -19.30, -49.35, -9.80)
# Porte-cochere canopy on the Lytton Ave side, outside the OSM outline: raw 15.6 (u -34) rising to 16.4 (u -31),
# u -34.2 .. -29.05, v -35.0 .. -11.2. Top plane z = 15.55 + 0.26 (u + 34.2); 0.6 m thick.
CAN = (-34.20, -29.05, -35.00, -11.20)
# Rooftop plant on the decks (raw clusters 1.2-1.5 m proud): (u0, u1, v0, v1, top)
POD_UNITS = {
    "SW1": (-25.80, -22.45, -47.00, -39.70, 18.78),
    "SW2": (-25.15, -22.40, -19.70, -12.40, 18.68),
    "NE1": (8.35, 12.40, -46.50, -39.25, 18.82),
    "NE2": (7.45, 9.80, -55.00, -52.40, 18.53),
    "SW3": (-22.00, -20.00, -36.00, -31.00, 18.50),     # (export pass) lidar 18.4-18.6 (review)
}

# ---- low link from the slab's NW face to the medical wing ----
# Part 1 at 19.90 (raw p50 19.90): u -13.3 .. 1.8, v 10.95 .. 18.25. Part 2 at 20.40 (raw 20.38-20.41) fills the
# medical wing's court: u -14.3 .. -0.3, v 18.25 .. 25.4. A small unit on part 1 at 21.35 (u -9.6..-7.6, v 12.2..14.2).
LINK1 = (-13.30, 1.80, T_NW, 18.25, 19.90)
LINK2 = (-14.30, -0.30, 18.25, 25.40, 20.40)
LINK_UNIT = (-9.60, -7.60, 12.20, 14.20, 21.35)

# ---- NW wing: UPMC University Center Medical Building (4 storeys, flat 27.50 roof ring + dark gable) ----
# Flat roof 27.50 (raw p50 27.50-27.53). Edges (z 26.8-28.2): u -29.15 (p1 -28.9..-29.2) .. 29.35 (p99 29.0-29.3),
# v 18.25 (p1 18.1-18.3) .. 45.90 (p99 45.8-46.0). OSM puts the S face at v 14.33: lidar shows ground (DEM 14.0,
# a row of parked cars at 15.3) up to v 18.1, so the model follows the lidar. Court notch for LINK2.
W_U0_, W_U1_, W_V0_, W_V1_ = -29.15, 29.35, 18.25, 45.90
Z_WING = 27.50
# Gable (ridge along u): fit on 6.4k slope returns, median residual 0.018 m: ridge v 32.05 z 32.38, slope 0.371;
# eaves v 21.12 / 42.90 at 28.32 (a 0.8 m kneewall over the 27.5 ring); gable ends u -20.47 / 20.47 (p0.3/p99.7).
WG_U0, WG_U1, WG_VS, WG_VN = -20.47, 20.47, 21.12, 42.90
WG_RV, WG_RZ, WG_K = 32.05, 32.38, 0.371
# Over the court the gable stops: u -15.5..-0.3 only north of v 30.0 (rows 29-30: 27.5 flat, row 30-31: 31.8 slope).
# The flat 32.3 block (raw 32.25-32.5) u -8.0..0.5, v 25.8..31.5 is a plant room running into the ridge.
WG_COURT_U0, WG_COURT_U1, WG_COURT_V = -15.50, -0.30, 30.00
W_BLOCK = (-8.00, 1.30, 25.80, 31.50, 32.30)      # u1 0.5 -> 1.3 (export pass: lidar 32.1-32.4 to u 1.3)
# A flat 30.65 strip cut into the W slope (raw p50 30.65): u -18.45..-15.5, v 26.1..35.3.
W_STRIP = (-18.45, -15.50, 26.10, 35.30, 30.65)
# Plant enclosures on the flat ring at both gable ends (raw p50 29.1/29.5, p90 31.0/31.2, hollow centres).
W_UNITS = {"W": (-27.65, -22.15, 30.55, 33.50, 29.80), "E": (20.55, 27.65, 29.00, 33.50, 29.80)}
# Retaining wall on the OSM south line of the wing (verify pass 2): a continuous 15.18-15.34 top (raw p10-p90, spread
# 0.1-0.3) over v 13.4..14.8 (p2/p98), u -33.2..33.4 (p0.5/p99.5). South of it the drive between slab and wing is
# at ~11.4 (cars at 13.1); north of it a raised grade at 14.06 runs to the wing's S face at v 18.25. Modelled as part
# of the hero because OSM draws the building to it and it is ~60 of the lidar-only IoU cells. Landscape: do not add
# a second wall here.
W_WALL = (-33.20, 33.40, 13.40, 14.80, 15.30)

# ======================= volumes =======================
V = []


def add(name, ring, top, base="ground", mat="MAT_BuffBrick", roofmat="MAT_RoofMembraneDark"):
    """vertical prism over a grid-G ring"""
    V.append(dict(kind="prism", name=name, ring=[G(u, v) for u, v in ring], top=top, base=base, mat=mat,
                  roofmat=roofmat))


def add_ext(name, prof, axis, b0, b1, mat="MAT_MetalRoof", roofmat="MAT_MetalRoof"):
    """profile (a, z) polygon extruded along the other grid axis from b0 to b1. axis = the profile's axis: 'u' means
    profile in (u, z) extruded along v; 'v' means profile in (v, z) extruded along u."""
    V.append(dict(kind="ext", name=name, prof=prof, axis=axis, b0=b0, b1=b1, mat=mat, roofmat=roofmat))


def box(name, b, top, base, mat="MAT_MetalPanel", roofmat=None):
    u0, u1, v0, v1 = b
    add(name, rectG(u0, u1, v0, v1), top, base=base, mat=mat, roofmat=roofmat or mat)


# ---- hotel slab ----
# Facade pass (Street View Sep 2022 / Nov 2020): the NW end pavilion stands on columns over a two-lane drive-through
# porte-cochere (11' clearance signs; the hotel lobby doors face it from under the slab at v 2.5). Lidar sees the ground
# right up to the slab line on both sides (DSM 11.2-11.4 at v 0..11, u < -17 and u > 3), so the pavilion volume starts
# at the passage ceiling. Columns, beams and the lobby wall are in facades.py.
PASS_TOP = 15.10
slab = [(T_SW_END, T_SE), (T_NE_END, T_SE), (T_NE_END, G_V0), (T_NE, G_V0), (T_NE, G_V1), (T_SW, G_V1),
        (T_SW, G_V0), (T_SW_END, G_V0)]
# end decks: light grey/white membrane (Google 3D from both sides; export pass). The T_Slab top under the gable is hidden.
add("T_Slab", slab, Z_TDECK, roofmat="MAT_WhitePanel")
add("T_SlabNW", rectG(T_SW_END, T_NE_END, G_V1, T_NW), Z_TDECK, base=PASS_TOP, roofmat="MAT_WhitePanel")
P_W = 0.30
for tag, (va, vb, vo) in {"SE": (T_SE, G_V0, T_SE), "NW": (G_V1, T_NW, T_NW)}.items():
    inner = vo + P_W if tag == "SE" else vo - P_W
    add(f"T_Parapet{tag}_End", rectG(T_SW_END, T_NE_END, min(vo, inner), max(vo, inner)), Z_TPAR, base=Z_TDECK - 0.05)
    add(f"T_Parapet{tag}_SW", rectG(T_SW_END, T_SW_END + P_W, va, vb), Z_TPAR, base=Z_TDECK - 0.05)
    add(f"T_Parapet{tag}_NE", rectG(T_NE_END - P_W, T_NE_END, va, vb), Z_TPAR, base=Z_TDECK - 0.05)


def zt(u):
    """tower gable height at u"""
    return min(G_RZ - G_K * abs(u - G_RU), G_RZ)


def gable_u(a0, a1, base=Z_TDECK - 0.05):
    """tower gable cross-section (u, z) clipped to a0..a1. At the walls zt() = 38.72 / 38.74, i.e. the measured
    38.75 eave, so the slope starts on the wall line over a 0.3 m kneewall above the 38.45 deck."""
    p = [(a0, base), (a1, base), (a1, zt(a1))]
    if a0 < G_RU < a1:
        p.append((G_RU, G_RZ))
    p.append((a0, zt(a0)))
    return p


add_ext("T_Gable", gable_u(T_SW, T_NE), "u", W_V1, G_V1)
add_ext("T_GableRim", gable_u(T_SW, T_NE), "u", G_V0, W_V0)
add_ext("T_GableWellSW", gable_u(T_SW, W_U0), "u", W_V0, W_V1)
add_ext("T_GableWellNE", gable_u(W_U1, T_NE), "u", W_V0, W_V1)
box("T_WellWall", (-8.00, -6.00, W_V0, W_V1), 40.60, Z_TDECK - 0.05, mat="MAT_BuffBrick", roofmat="MAT_BuffBrick")
box("T_Penthouse", PH, Z_PH, Z_TDECK - 0.05, mat="MAT_BuffBrick", roofmat="MAT_RoofMembraneDark")
box("T_UnitSE", UNIT_SE_LO, 39.80, Z_TDECK - 0.05)
box("T_UnitSE_Fan", UNIT_SE_HI, 41.10, 39.75)
box("T_UnitNW", UNIT_NW_LO, 39.80, Z_TDECK - 0.05)
box("T_UnitNW_Fan", UNIT_NW_HI, 41.10, 39.75)
add("T_BayNE_N", rectG(*BAY_N), Z_BAY, mat="MAT_BuffBrick", roofmat="MAT_RoofMembraneDark")
add("T_BayNE_S", rectG(*BAY_S), Z_BAY, mat="MAT_BuffBrick", roofmat="MAT_RoofMembraneDark")

# ---- podiums + canopy ----
add("P_DeckNE", NE_POD, Z_POD)
add("P_DeckSW", SW_POD, Z_POD)
for n, (u0, u1, v0, v1, top) in POD_UNITS.items():
    box(f"P_Unit{n}", (u0, u1, v0, v1), top, Z_POD - 0.05)
cu0, cu1, cv0, cv1 = CAN
ztop0, ztop1 = 15.55, 15.55 + 0.26 * (cu1 - cu0)
add_ext("P_Canopy", [(cu0, ztop0 - 0.6), (cu1, ztop1 - 0.6), (cu1, ztop1), (cu0, ztop0)], "u", cv0, cv1,
        mat="MAT_MetalRoof", roofmat="MAT_MetalRoof")

# ---- link ----
lu0, lu1, lv0, lv1, lz = LINK1
add("L_Link", rectG(lu0, lu1, lv0, lv1), lz)
lu0, lu1, lv0, lv1, lz = LINK2
add("L_Court", rectG(lu0, lu1, lv0 - 0.05, lv1), lz)
box("L_Unit", LINK_UNIT[:4], LINK_UNIT[4], LINK1[4] - 0.05)

# ---- NW wing ----
wing = [(W_U0_, W_V0_), (LINK2[0], W_V0_), (LINK2[0], LINK2[3]), (LINK2[1], LINK2[3]), (LINK2[1], W_V0_),
        (W_U1_, W_V0_), (W_U1_, W_V1_), (W_U0_, W_V1_)]
add("W_Wing", wing, Z_WING, mat="MAT_BuffBrick")


def zw(v):
    return min(WG_RZ - WG_K * abs(v - WG_RV), WG_RZ)


def gable_v(a0, a1, base=Z_WING - 0.05):
    """wing gable cross-section (v, z) clipped to a0..a1; kneewall at the eaves"""
    p = [(a0, base), (a1, base), (a1, zw(a1))]
    if a0 < WG_RV < a1:
        p.append((WG_RV, WG_RZ))
    p.append((a0, zw(a0)))
    return p


add_ext("W_Gable_W", gable_v(WG_VS, WG_VN), "v", WG_U0, W_STRIP[0])
add_ext("W_Gable_StripS", gable_v(WG_VS, W_STRIP[2]), "v", W_STRIP[0], W_STRIP[1])
add_ext("W_Gable_StripN", gable_v(W_STRIP[3], WG_VN), "v", W_STRIP[0], W_STRIP[1])
add_ext("W_Gable_Court", gable_v(WG_COURT_V, WG_VN), "v", WG_COURT_U0, WG_COURT_U1)
add_ext("W_Gable_E", gable_v(WG_VS, WG_VN), "v", WG_COURT_U1, WG_U1)
su0, su1, sv0, sv1, sz = W_STRIP
box("W_Strip", (su0, su1, sv0, sv1), sz, Z_WING - 0.05, mat="MAT_MetalRoof")
bu0, bu1, bv0, bv1, bz = W_BLOCK
box("W_PlantRoom", (bu0, bu1, bv0, bv1), bz, Z_WING - 0.05, mat="MAT_MetalRoof")
for n, (u0, u1, v0, v1, top) in W_UNITS.items():
    box(f"W_Unit{n}", (u0, u1, v0, v1), top, Z_WING - 0.05)
add("W_RetainingWall", rectG(*W_WALL[:4]), W_WALL[4], mat="MAT_Concrete", roofmat="MAT_Concrete")

# =====================================================================================================
# Build
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


parent = bpy.data.collections.get(TOP)
if parent is None:
    parent = bpy.data.collections.new(TOP)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_Concrete": ((0.62, 0.61, 0.58, 1), 0.9, 0.0),           # retaining wall (grey cast concrete; shared name)
    "MAT_BuffBrick": ((0.78, 0.68, 0.53, 1), 0.85, 0.0),         # hotel + podium + wing walls: tan / buff brick (Street View)
    "MAT_MetalRoof": ((0.30, 0.31, 0.33, 1), 0.5, 0.4),          # dark grey standing-seam gables
    "MAT_RoofMembraneDark": ((0.33, 0.33, 0.34, 1), 0.85, 0.0),  # flat decks
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),         # rooftop plant, canopy
    "MAT_WhitePanel": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),         # end decks (same as facades.py white precast)
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met


def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def finish(name, bm, mats, roof_idx_fn, z0, z1):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = roof_idx_fn(f)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    coll.objects.link(ob)
    return ob


built = []
for vol in V:
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    ri = mats.index(vol["roofmat"])
    bm = bmesh.new()
    if vol["kind"] == "prism":
        ring = list(vol["ring"])
        if signed_area(ring) < 0:
            ring = ring[::-1]
        z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
        z1 = vol["top"]
        bot = [bm.verts.new((x, y, z0)) for x, y in ring]
        top = [bm.verts.new((x, y, z1)) for x, y in ring]
        bm.faces.new(bot[::-1])
        bm.faces.new(top)
        n = len(ring)
        for i in range(n):
            bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    else:
        prof = vol["prof"]
        if signed_area(prof) < 0:
            prof = prof[::-1]
        z0, z1 = min(p[1] for p in prof), max(p[1] for p in prof)

        def P3(a, b, z):
            x, y = G(a, b) if vol["axis"] == "u" else G(b, a)
            return bm.verts.new((x, y, z))
        ra = [P3(a, vol["b0"], z) for a, z in prof]
        rb = [P3(a, vol["b1"], z) for a, z in prof]
        bm.faces.new(ra)
        bm.faces.new(rb[::-1])
        n = len(prof)
        for i in range(n):
            bm.faces.new((ra[i], ra[(i + 1) % n], rb[(i + 1) % n], rb[i]))
    ob = finish(vol["name"], bm, mats, lambda f: ri if f.normal.z > 0.3 else 0, z0, z1)
    built.append((vol["name"], round(z0, 2), round(z1, 2)))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
