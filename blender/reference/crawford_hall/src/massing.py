# Crawford Hall (University of Pittsburgh, Kuhn, Newcomer & Valentour, 1966-69) massing for CMU Sim. Re-runnable;
# rebuilds CRAWFORD_HALL > CRAWFORD_HALL_MASSING and saves the .blend:
#   blender -b blender/crawford_hall.blend --python blender/reference/crawford_hall/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in blender/reference/crawford_hall/ref.json
# (src/fit_edges.py, src/lidar_probe.py; see NOTES.md).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid: origin O = (-738, 216) world, rotated +43.45 deg (CCW) from world:
#       x = OX + u cos - v sin, y = OY + u sin + v cos.
#       u runs along the bar (SW -> NE, parallel to Bigelow Blvd), v across it (SE courtyard -> NW Bigelow Blvd).
#       At 43.45 deg the lidar roof edges and the upper-storey edges are flat to < 0.2 deg over 50 m.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "crawford_hall", "CRAWFORD_HALL", "CRAWFORD_HALL_MASSING"

TH = 43.45
OX, OY = -738.0, 216.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


def octG(uc, vc, r, n=8):
    return [G(uc + r * math.cos(2 * math.pi * (k + 0.5) / n), vc + r * math.sin(2 * math.pi * (k + 0.5) / n))
            for k in range(n)]


# ---------------- measured lines (grid G) ----------------
# Main 4-storey bar (ribbed limestone/precast box). NW face: 1379 wall returns z 17-30.7 at v 10.03 (p25-p75
# 9.95-10.10); roof edge p99.5 10.14. NE face: 305 wall returns at u 30.16 (p25-p75 30.08-30.22), roof p99.5
# 30.18-30.44. SE face: roof edge p0.5 -9.15 (flat to 0.04 m), no wall returns (courtyard trees). SW face: roof p0.5
# -31.55..-31.72, no wall returns (trees on Tennyson Ave). Edge mixing pushes p0.5/p99.5 0.1 m outward -> trimmed.
M_SW, M_NE, M_SE, M_NW = -31.50, 30.15, -9.08, 10.05
Z_DECK = 31.39        # terrace roof deck round the set-back top storey (DSM/raw p50 31.39, p5-p95 31.35-31.43)
Z_PAR = 31.72         # parapet / coping of the main bar (edge points p50 31.58-31.72, p75 31.63-31.76)
PAR_W = 0.40          # parapet thickness (not resolvable in lidar; imagery shows a thin light coping)
# Facade pass: the ribs (vertical fins) stand ON the measured lines; set CORE_INSET > 0 if the facade skin needs the
# core pulled back behind the fins (slot windows / panels recessed). 0 keeps the massing on the measured wall line.
# Facade pass: 0.40 = the slot recess (NW wall returns: pier faces v 10.03, slot backs 9.6-9.7). The facades.py piers
# stand on the measured lines and fill the 0.40 m between core and line; the parapet ring keeps the full outline.
CORE_INSET = 0.40

# Set-back top storey (mechanical floor, light concrete walls). Raw 34.2-34.7 points: v -5.10..6.21 at every u
# (p0.5/p99.5 per 2 m slice), u -26.75 (p1 -26.5..-26.7, min -27.0) .. 29.45 (p99 29.0-29.3, max 29.7).
U_SW, U_NE, U_SE, U_NW = -26.75, 29.45, -5.10, 6.20
Z_UP = 34.40          # its roof (raw p25/p50/p75 34.38/34.40/34.42 over 2753 points)

# NE link / service tail towards Langley Hall (OSM bump v -14.6..-7.9). Lidar: a white mechanical penthouse at 35.42
# (p25-p95 35.40-35.46) spans u 14.6..28.85, v -15.95..-8.5 (p1/p99 per 1 m row/col). The glazed link below it closes
# the gap to Langley; its NE face has 156 wall returns at u 29.27 (z 17-30.8). Langley's OSM outline is at v -14.4..-14.9,
# ~1.2 m short of the penthouse's SE lidar edge; the penthouse is modelled to the lidar.
T_SW, T_NE, T_SE = 14.60, 29.30, -15.95
Z_LINK = 31.60        # link roof round the penthouse (DSM 31.3-31.6 at u 29-30)
P_SW, P_NE, P_SE, P_NW = 14.60, 28.85, -15.95, -8.50
Z_PENT = 35.42
# raised plant housing on the penthouse's SW end: raw 35.85-36.5 points u 15.5..20.0, v -15.0..-8.5 (+ a narrower
# arm u 16.1..19.0 reaching to v -6.4 over the terrace), median 36.09
Z_PENT_HI = 36.10
# two exhaust stacks on it: raw points to 39.42 at (16.65, -11.85) and (16.60, -14.20), ~1 m across
Z_STACK = 39.30       # stack massing stops 0.05 under it: the facade pass caps them at 39.30 (no coplanar tops)

# Export pass (review: Langley join). The Langley Hall hero (blender/reference/langley_hall, grid 42.9 deg, origin 0)
# models the 35.40 connector block (M_NorthLink) up to its v = 646.3, which is Crawford's OSM outline line. In this grid
# that line runs v -14.42 at u 12.59 to v -14.57 at u 28.14 (0.55 deg off the u axis). The link and the penthouse stop
# on it, so Crawford's 35.42 penthouse roof no longer overlaps Langley's 35.40 roof (z-fight). The raised plant housing
# (36.10) and its stacks keep the lidar outline (v -15.0); their bottom dips 0.12 into the roofs below.
_LW = [(-380.85, 646.30), (-365.30, 646.30)]          # Langley grid points on its v = 646.3 line
_lc, _ls = math.cos(math.radians(42.9)), math.sin(math.radians(42.9))
_LP = []
for _u, _v in _LW:
    _x, _y = _u * _lc - _v * _ls, _u * _ls + _v * _lc
    _LP.append(((_x - OX) * _c + (_y - OY) * _s, -(_x - OX) * _s + (_y - OY) * _c))


def v_lang(u):
    """Crawford-grid v of Langley's outline line (v = 646.3 in the Langley grid) at u."""
    (u0, v0), (u1, v1) = _LP
    return v0 + (v1 - v0) * (u - u0) / (u1 - u0)


def quadL(u0, u1, v1):
    """u0..u1 from Langley's line up to v1."""
    return [G(u0, v_lang(u0)), G(u1, v_lang(u1)), G(u1, v1), G(u0, v1)]

V = []


def add(name, ring, top, base="ground", mat="MAT_Limestone", roofmat="MAT_RoofMembraneDark", **kw):
    d = dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat, roofmat=roofmat)
    d.update(kw)
    V.append(d)


ci = CORE_INSET
# ---- main bar: core to the terrace deck + parapet ring ----
add("M_Bar", rectG(M_SW + ci, M_NE - ci, M_SE + ci, M_NW - ci), Z_DECK, roofmat="MAT_RoofMembraneRed")
add("M_BarParapet_NW", rectG(M_SW, M_NE, M_NW - PAR_W, M_NW), Z_PAR, base=Z_DECK, roofmat="MAT_Limestone")
add("M_BarParapet_SE", rectG(M_SW, T_SW, M_SE, M_SE + PAR_W), Z_PAR, base=Z_DECK, roofmat="MAT_Limestone")
add("M_BarParapet_SW", rectG(M_SW, M_SW + PAR_W, M_SE + PAR_W, M_NW - PAR_W), Z_PAR, base=Z_DECK, roofmat="MAT_Limestone")
add("M_BarParapet_NE", rectG(M_NE - PAR_W, M_NE, M_SE + PAR_W, M_NW - PAR_W), Z_PAR, base=Z_DECK, roofmat="MAT_Limestone")

# ---- set-back top storey ----
add("M_TopStorey", rectG(U_SW, U_NE, U_SE, U_NW), Z_UP, base=Z_DECK - 0.3, mat="MAT_Concrete")

# ---- NE link + mechanical penthouse ----
add("M_Link", quadL(T_SW, T_NE, M_SE + ci + 0.02), Z_LINK, mat="MAT_Concrete")   # meets the (inset) bar core
add("M_Penthouse", quadL(P_SW, P_NE, P_NW), Z_PENT, base=Z_DECK - 0.3, mat="MAT_WhitePanel", roofmat="MAT_WhitePanel")
add("M_PenthouseHi", rectG(15.50, 20.00, -15.00, P_NW), Z_PENT_HI, base=Z_PENT - 0.12, mat="MAT_WhitePanel", roofmat="MAT_WhitePanel")
# plant box on the housing's NE part (review: raw returns 36.56-36.67 at u ~19.4, v -10.1..-11.5)
add("M_PlantBox", rectG(18.60, 20.00, -11.70, -9.90), 36.62, base=Z_PENT_HI - 0.05, mat="MAT_WhitePanel", roofmat="MAT_WhitePanel")
add("M_PenthouseHiArm", rectG(16.10, 19.00, P_NW, -6.40), Z_PENT_HI, base=Z_DECK, mat="MAT_WhitePanel", roofmat="MAT_WhitePanel")
add("M_Stack_A", octG(16.65, -11.85, 0.50), Z_STACK - 0.05, base=Z_PENT_HI, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_Stack_B", octG(16.60, -14.20, 0.50), Z_STACK - 0.05, base=Z_PENT_HI, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

# ---- duct run on the SE terrace (top storey -> penthouse). Raw 33.3-34.3 points u 19.8..27.9, v -8.6..-5.1:
# tops 34.0 (u < 23.2), 33.45 (u 23.2..25.9), 34.03 (u > 25.9, reaching the penthouse at v -8.5) ----
add("M_Duct_A", rectG(19.80, 23.20, -7.60, U_SE), 34.00, base=Z_DECK, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_Duct_B", rectG(23.20, 25.90, -7.60, U_SE), 33.45, base=Z_DECK, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_Duct_C", rectG(25.90, 27.90, P_NW, U_SE), 34.03, base=Z_DECK, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

# ---- top-storey roof items (raw points > 34.65, clustered) ----
# red roof hatch / skylight curb (185 points, u 6.6..10.0, v -3.0..3.4, p50 34.85)
add("M_RoofHatch", rectG(6.65, 10.00, -2.95, 3.40), 34.88, base=Z_UP, mat="MAT_RoofMembraneRed", roofmat="MAT_RoofMembraneRed")
# mushroom vents (~0.7-1.1 m across, 0.5-0.9 m tall)
for n, (uc, vc, top) in {"M_RoofVent_1": (-2.86, 0.55, 35.10), "M_RoofVent_2": (3.65, -0.72, 35.25),
                         "M_RoofVent_3": (-20.60, 2.68, 35.20), "M_RoofVent_4": (-14.22, 1.56, 35.30)}.items():
    # export pass: 0.40 -> 0.65 radius (review: each vent shows as 2-3 lidar cells, ~1.2-1.5 m fan units)
    add(n, octG(uc, vc, 0.65, 6), top, base=Z_UP, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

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
    "MAT_Limestone": ((0.78, 0.74, 0.66, 1), 0.85, 0.0),         # main bar: limestone / precast ribs (OSM limestone, beige)
    "MAT_Concrete": ((0.70, 0.69, 0.66, 1), 0.85, 0.0),          # set-back top storey + link (light grey)
    "MAT_WhitePanel": ((0.86, 0.85, 0.81, 1), 0.6, 0.0),         # mechanical penthouse (white panels in imagery)
    "MAT_RoofMembraneRed": ((0.55, 0.30, 0.24, 1), 0.85, 0.0),   # rust-red terrace deck + roof hatch (imagery)
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),  # top-storey roof, dark grey membrane
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),         # ducts, vents, stacks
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


built = []
for vol in V:
    ring = list(vol["poly"])
    if signed_area(ring) < 0:
        ring = ring[::-1]
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    z1 = vol["top"]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    ft.material_index = mats.index(vol["roofmat"])
    me = bpy.data.meshes.new(vol["name"])
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(vol["name"], me)
    ob["z_base"], ob["z_top"] = round(z0, 2), z1
    coll.objects.link(ob)
    built.append((vol["name"], round(z0, 2), z1, [(round(p[0], 2), round(p[1], 2)) for p in vol["poly"]]))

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
