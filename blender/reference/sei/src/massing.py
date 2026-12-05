# Software Engineering Institute (4500 Fifth Ave / OSM way/44150733) massing for CMU Sim.
# Re-runnable; rebuilds SEI > SEI_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/sei.blend \
#       --python blender/reference/sei/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/sei/ref.json with
# src/fit.py (edge lines), src/zgrid.py (roof grids) and src/outline.py (band outlines); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.70 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. Every edge is axis-aligned in G except the Fifth Ave face
#       (13.41 deg in world, 7.71 deg in G) and the rounded NE corner.
# OSM way/44150733 covers TWO structures under one outline:
#   * the SEI office block (Bohlin Powell Larkin Cywinski with Burt Hill Kosar Rittelmann, 1987): five storeys
#     above Fifth Ave, roof 31.63, a glass curtain wall over a precast base on Fifth Ave, precast elsewhere,
#     an L-shaped penthouse (35.89) with a row of cooling units (37.51), an east wing (32.87 / 33.77) toward RAND;
#   * the Dithridge Street Garage to the S (open parking deck at 26.3-28.0, precast screen parapets ~30.3),
#     joined to the SEI by a 1.4 m bridge strip (32.41) over the service court at the end of Henry St.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "sei", "SEI", "SEI_MASSING"

TH = 5.70
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G, fit.py: per 0.5 m slice extremes, robust line fit, rms 0.12-0.2 m) ----------------
# SEI office block (roof points z 30.5-33):
#   W face u -397.95: wall returns z 14-28 at u -397.9..-398.05 (the roof-edge fit, -397.55, sits 0.4 m inside);  S face (W part) v 167.0 (u -397.55..-389.5);
#   SW step: v 168.8 (u -389.5..-386.7), E edge u -386.7 (v 168.8..172.6) next to the garage deck;
#   notch (service court, open to grade): W side u -372.1 (wall returns z 12-36; roof fit -372.45),
#   S face of the N block v 186.05 (coping returns 185.98-186.21; roof fit 186.25);
#   E face u -343.7 (wall returns z 26-34 at -343.3..-343.9; roof fit -344.7, v 186.05..200.4); the main roof then
#   runs to u -342.4 beside the east wing;
#   Fifth Ave face: roof-edge line y = 0.23844 x + 276.836 (13.41 deg world); the curtain-wall returns (z 12-28)
#   sit 0.3-0.5 m outside it, so the face is that line + 0.40 m: in G v = 218.79 + (u + 394.01) * 0.1356;
#   NW corner chamfer (-397.95, 215.3) - (-395.1, 218.65) (lidar and OSM both show it);
#   NE corner: rounded (convex) glass corner, roof edge traced per 1 m slice from (-353.0, 223.95) to (-345.0, 215.6);
#   the glass returns (z 22-28) sit ~0.7-1 m outside that trace, so the arc is offset 0.7 m outward.
# Roof z (p50 of 12305 pts) 31.63, p10-p90 31.61-31.66, flat. Along the W, N and E edges a band of returns at
#   z 32.27-32.38 (p50-p90, 669 W / 162 N / 97 E pts): the curtain-wall fins / coping, modelled as M_EdgeBand 0.3 m wide.
U_W, V_S_W = -397.95, 167.00
SW_STEP = (-389.50, 168.80, -386.70)
V_BRIDGE_S, V_BRIDGE_N = 172.60, 174.30
U_NOTCH_W, V_NBLOCK_S = -372.10, 186.05
U_E, V_E_STEP, U_E2 = -343.70, 200.40, -342.40
V_WING_N = 215.60
NE_ARC = [(-344.30, 215.60), (-346.20, 218.40), (-348.00, 220.80), (-350.10, 222.75), (-352.60, 224.41)]
NW_CHAMFER = [(-395.10, 218.65), (-397.95, 215.30)]
Z_MAIN = 31.63
Z_BAND, BAND_W = 32.35, 0.30

MAIN_RING = [
    (U_W, V_S_W), (SW_STEP[0], V_S_W), (SW_STEP[0], SW_STEP[1]), (SW_STEP[2], SW_STEP[1]),
    (SW_STEP[2], V_BRIDGE_S), (U_NOTCH_W, V_BRIDGE_S), (U_NOTCH_W, V_NBLOCK_S), (U_E, V_NBLOCK_S),
    (U_E, V_E_STEP), (U_E2, V_E_STEP), (U_E2, V_WING_N),
] + NE_ARC + NW_CHAMFER

# East wing toward RAND (z 32.6-35 points): u -342.4 .. -334.2 (E face fit -334.2), v 200.4 .. 215.6;
#   roof 32.87 (672 pts), N strip v 212.6 .. 215.6 at 33.77 (140 pts).
WING = (U_E2, -334.20, V_E_STEP, 212.60, 32.87)
WING_N = (U_E2, -334.20, 212.60, V_WING_N, 33.77)
# Bridge strip over the service court, joining the SEI to the garage's NE corner: u -372.45 .. -358.8,
#   v 172.6 .. 174.3 (N wall returns at z 12-16 sit at v 174.3, so it closes the court's S side near grade),
#   roof 32.41 (58 pts). Whether it is open below (a passage) is unknown (see NOTES.md).
BRIDGE = (U_NOTCH_W, -358.80, V_BRIDGE_S, V_BRIDGE_N, 32.41)

# Dithridge Street Garage (deck z 25-29.5): W face u -397.75, S face v 132.55, E face u -358.8.
#   Deck: SW part (u < -379.3, v < 142.5) 26.34; NW part 27.05; E part (u > -379.3) 27.97 (ramped decks;
#   p10-p90 spans 0.4-1.0 m). Screen parapets: W 30.33, S 29.30, E 30.34 (v < 159.5) and 31.9 (v 159.5-172.6).
GAR_W, GAR_S, GAR_E, GAR_SPLIT_U, GAR_SPLIT_V = -397.75, 132.55, -358.80, -379.30, 142.50
Z_GAR_WS, Z_GAR_WN, Z_GAR_E = 26.34, 27.05, 27.97
GAR_WN_RING = [(GAR_W, GAR_SPLIT_V), (GAR_SPLIT_U, GAR_SPLIT_V), (GAR_SPLIT_U, V_BRIDGE_S), (SW_STEP[2], V_BRIDGE_S),
               (SW_STEP[2], SW_STEP[1]), (SW_STEP[0], SW_STEP[1]), (SW_STEP[0], V_S_W), (GAR_W, V_S_W)]
PARAPETS = [  # name, u0, u1, v0, v1, top
    ("M_GarageParapetW", GAR_W, GAR_W + 0.60, GAR_S, V_S_W, 30.33),
    ("M_GarageParapetS", GAR_W + 0.60, GAR_E - 0.60, GAR_S, GAR_S + 0.50, 29.30),
    ("M_GarageParapetE", GAR_E - 0.60, GAR_E, GAR_S, 159.50, 30.34),
    ("M_GarageWallNE", GAR_E - 1.50, GAR_E, 159.50, V_BRIDGE_S, 31.90),
]
# Garage stair / lift heads (box p1-p99 extents and p50 tops):
GAR_BOXES = [
    ("M_GarageStairSE", -365.20, GAR_E, GAR_S, 135.85, 31.63),       # SE stair tower
    ("M_GarageLiftW", -379.20, -374.20, 166.80, 172.40, 28.73),      # N lift / stair group, low W part
    ("M_GarageLift", -374.20, -366.20, 166.80, 172.40, 32.57),       # machine room
    ("M_GarageLiftTop", -366.20, -362.80, 167.50, 171.50, 33.80),    # lift overrun
    ("M_GarageLiftE", -362.80, -361.00, 166.80, 172.40, 28.74),
    ("M_JunctionUnit", -385.80, -379.30, 171.60, 177.90, 33.22),     # unit over the SEI / garage junction (33-34)
]
# SEI rooftop (z bands above 31.63):
#   penthouse L: W -389.0, S 186.25, E -378.7 (v < 195.8), S step 195.8, E -362.65, N 206.15; top 35.89 (3240 pts)
#   cooling-unit row on the penthouse: u -382.8 .. -367.0, v 198.9 .. 202.6, top 37.51
#   unit on the penthouse S arm: u -388.0 .. -381.5, v 187.6 .. 194.5, top 37.34
#   unit on the main roof: u -377.5 .. -369.5, v 188.5 .. 193.6, top 34.41
#   SW stair head: u -394.65 .. -389.55, v 167.9 .. 174.15, top 35.23
#   raised L (skylight or platform) E of the penthouse: u -362.65 .. -355.0 v 201.6 .. 205.6 and u -362.65 .. -359.6
#   v 195.8 .. 201.6, top 32.96 (DSM 32.94-32.97)
PH_RING = [(-389.00, 186.25), (-378.70, 186.25), (-378.70, 195.80), (-362.65, 195.80), (-362.65, 206.15),
           (-389.00, 206.15)]
Z_PH = 35.89
ROOF_BOXES = [  # name, u0, u1, v0, v1, top, base
    ("M_CoolingUnits", -382.80, -367.00, 198.90, 202.60, 37.51, Z_PH - 0.10),
    ("M_UnitPH_S", -388.00, -381.50, 187.60, 194.50, 37.34, Z_PH - 0.10),
    ("M_UnitRoofE", -377.50, -369.50, 188.50, 193.60, 34.41, Z_MAIN - 0.10),
    ("M_StairHeadSW", -394.65, -389.55, 167.90, 174.15, 35.23, Z_MAIN - 0.10),
    ("M_RoofDeckE", -362.65, -355.00, 201.60, 205.60, 32.96, Z_MAIN - 0.10),   # raised L-shaped platform /
    ("M_RoofDeckE2", -362.65, -359.60, 195.80, 201.60, 32.96, Z_MAIN - 0.10),  # skylight E of the penthouse
]

# Not modelled here (NOTES.md): the flagpole and US flag on the plaza E of the NE corner (the sim draws them on a
# landscape flagpole object); the curved precast exedra wall with the carved name, the entrance steps and the
# plaza (z 10.7-11.2) in the NE corner; the glass fins over the Fifth Ave roof edge; the trees S of the garage.

# =====================================================================================================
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
    "MAT_Concrete": ((0.72, 0.70, 0.66, 1), 0.85, 0.0),       # light grey-buff precast (Street View Dec 2024)
    "MAT_RoofMembrane": ((0.80, 0.80, 0.78, 1), 0.85, 0.0),   # pale roof membrane with rust staining (aerials)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),      # rooftop units, cooling row
    "MAT_ParkingDeck": ((0.55, 0.55, 0.54, 1), 0.9, 0.0),     # garage top deck (concrete, painted stalls)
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

built = []


def add_mesh(name, verts, faces, mats, face_mats=None):
    """verts in world xyz; faces = vertex index loops; face_mats = material slot per face (default 0)."""
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for k, f in enumerate(faces):
        face = bm.faces.new([bv[i] for i in f])
        face.material_index = face_mats[k] if face_mats else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [p[2] for p in verts]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def prism(name, ring_uv, z0, z1, wall, top, bottom=None):
    """closed vertical prism over a (possibly concave) CCW ring in grid G; slot 0 walls, 1 top, 2 bottom."""
    n = len(ring_uv)
    verts = [(*G(u, v), z0) for u, v in ring_uv] + [(*G(u, v), z1) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_MetalPanel", top="MAT_MetalPanel"):
    return prism(name, rect(u0, u1, v0, v1), z0, z1, wall, top)


def chain_wall(name, pts, d, z0, z1, mat):
    """closed wall along an open polyline (G), offset inward (left of travel) by d, mitred at inner vertices."""
    n = len(pts)
    lines = []
    for i in range(n - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        L = math.hypot(x2 - x1, y2 - y1)
        lines.append(((x1 - (y2 - y1) / L * d, y1 + (x2 - x1) / L * d), (x2 - x1, y2 - y1)))
    inner = [lines[0][0]]
    for i in range(1, n - 1):
        (p, r), (q, t) = lines[i - 1], lines[i]
        den = r[0] * t[1] - r[1] * t[0]
        if abs(den) < 1e-9:
            inner.append(q)
            continue
        k = ((q[0] - p[0]) * t[1] - (q[1] - p[1]) * t[0]) / den
        inner.append((p[0] + k * r[0], p[1] + k * r[1]))
    (p, r) = lines[-1]
    inner.append((p[0] + r[0], p[1] + r[1]))
    ring = list(pts) + inner[::-1]
    return prism(name, ring, z0, z1, mat, mat)


def ring_area(r):
    return 0.5 * sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))


for nm, r in (("MAIN", MAIN_RING), ("GAR_WN", GAR_WN_RING), ("PH", PH_RING)):
    assert ring_area(r) > 0, f"{nm} ring must be CCW"

z_ground = ground_min([G(u, v) for u, v in MAIN_RING + rect(GAR_W, GAR_E, GAR_S, V_S_W)]) - 1.0

# SEI office block
prism("M_Main", MAIN_RING, z_ground, Z_MAIN, "MAT_Concrete", "MAT_RoofMembrane")
u0, u1, v0, v1, zt = WING
prism("M_EastWing", rect(u0, u1, v0, v1), z_ground, zt, "MAT_Concrete", "MAT_RoofMembrane")
u0, u1, v0, v1, zt = WING_N
prism("M_EastWingN", rect(u0, u1, v0, v1), z_ground, zt, "MAT_Concrete", "MAT_RoofMembrane")
u0, u1, v0, v1, zt = BRIDGE
prism("M_Bridge", rect(u0, u1, v0, v1), z_ground, zt, "MAT_Concrete", "MAT_RoofMembrane")
# CCW order (interior on the left): NE arc from the wing, Fifth Ave face westward, NW chamfer, W face southward
chain_wall("M_EdgeBandWN", NE_ARC + NW_CHAMFER + [(U_W, V_S_W)], BAND_W, Z_MAIN - 0.10, Z_BAND, "MAT_Concrete")
chain_wall("M_EdgeBandE", [(U_E, V_NBLOCK_S), (U_E, V_E_STEP)], BAND_W, Z_MAIN - 0.10, Z_BAND, "MAT_Concrete")
prism("M_Penthouse", PH_RING, Z_MAIN - 0.10, Z_PH, "MAT_Concrete", "MAT_RoofMembrane")
for nm, u0, u1, v0, v1, zt, zb in ROOF_BOXES:
    wall = "MAT_Concrete" if nm.startswith(("M_Stair", "M_RoofDeck")) else "MAT_MetalPanel"
    top = "MAT_RoofMembrane" if wall == "MAT_Concrete" else "MAT_MetalPanel"
    box(nm, u0, u1, v0, v1, zb, zt, wall, top)

# Dithridge Street Garage
prism("M_GarageDeckSW", rect(GAR_W, GAR_SPLIT_U, GAR_S, GAR_SPLIT_V), z_ground, Z_GAR_WS, "MAT_Concrete", "MAT_ParkingDeck")
prism("M_GarageDeckNW", GAR_WN_RING, z_ground, Z_GAR_WN, "MAT_Concrete", "MAT_ParkingDeck")
prism("M_GarageDeckE", rect(GAR_SPLIT_U, GAR_E, GAR_S, V_BRIDGE_S), z_ground, Z_GAR_E, "MAT_Concrete", "MAT_ParkingDeck")
for nm, u0, u1, v0, v1, zt in PARAPETS:
    box(nm, u0, u1, v0, v1, Z_GAR_WS - 0.10, zt, "MAT_Concrete", "MAT_Concrete")
for nm, u0, u1, v0, v1, zt in GAR_BOXES:
    wall = "MAT_MetalPanel" if nm == "M_JunctionUnit" else "MAT_Concrete"
    box(nm, u0, u1, v0, v1, Z_GAR_WS - 0.10, zt, wall, "MAT_RoofMembrane" if wall == "MAT_Concrete" else wall)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
