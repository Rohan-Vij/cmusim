# Life Science Annex (University of Pittsburgh, opened 2005, Burt Hill) massing for CMU Sim. Re-runnable; rebuilds
# LIFE_SCIENCE_ANNEX > LIFE_SCIENCE_ANNEX_MASSING and saves the .blend:
#   blender -b blender/life_science_annex.blend --python blender/reference/life_science_annex/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in blender/reference/life_science_annex/ref.json
# (src/lidar_probe.py with TH=43.35; see NOTES.md).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +43.35 deg (CCW) from world: x = u cos - v sin, y = u sin + v cos.
#       u runs NE (toward Langley Hall's E wing / Ruskin Ave), v runs NW (toward Langley Hall's S wing).
#       43.35 is the angle at which both long faces scan flat in the points (OSM edges say 44.1, 0.7 deg off).
# Plan: a 4-storey limestone lab block (roof 31.9). Its SE strip (8.5 m) and SW end strip (3 m) stop at that level
# and hold a screened mechanical well with five air-handling units. The rest of the block carries a full-width
# mechanical storey (roof 36.85, parapet 37.4) with an E-shaped penthouse on it (38.7). At the NE end the top storey
# steps down to 36.25, then a corrugated-metal monopitch (35.75 -> 34.75) and an open pocket at the 31.9 level.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "life_science_annex", "LIFE_SCIENCE_ANNEX", "LIFE_SCIENCE_ANNEX_MASSING"

TH = 43.35
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


def polyG(pts):
    return [G(u, v) for u, v in pts]


# ---------------- measured lines (grid G) ----------------
# Outer walls (0.5 / 99.5 percentile of roof returns per 1 m strip; std 0.1 m along each face):
V_SE = 575.50      # SE facade (575.31..575.66 along the face; OSM 575.3-575.9)
V_NW = 599.40      # NW facade, blank wall above Langley Hall's S wing (599.2..599.6; OSM 599.7-600.2)
U_SW = -419.70     # SW face of the low SW strip, v < 588.5 (-419.56..-419.76; OSM -420.5)
U_SW2 = -416.75    # SW face of the full-height block, v > 588.5 (-416.3..-416.7 roof edge, parapet column -417)
V_NOTCH = 588.50   # where the SW face steps (OSM 588.9)
U_NE = -375.00     # NE end: the 36.3 roof stops in u -376..-375, a 30.9 gap strip, then Langley Hall from -374
# Mechanical storey (upper box): SE face where the 37.4 parapet coping sits (v 582.5-583.2)
V_UP = 582.60
U_STEP = -389.20   # 36.85 roof -> 36.25 roof / monopitch (columns -389.5/-389.0)
V_POCKET = 591.50  # 36.25 roof NW edge (row v 591-592 drops to 35.6 / 31.9)
U_POCKET = -382.00  # monopitch NE end (34.75 at u -382.5, 31.9 at -381.5)

Z_ROOF4 = 31.90    # 4th-floor roof / well floor (p5-p95 31.90-32.20; NE pocket 31.67-31.97)
Z_PARAPET = 32.62  # outer parapet coping on the low strips (p50 32.49, p75 32.61, p95 32.65)
Z_UP = 36.85       # mechanical storey roof (p5-p75 36.74-36.83 SE half, 36.85-36.98 NW edge)
Z_UP_PAR = 37.40   # its parapet coping (SW column 37.4, SE row 37.4-37.5)
Z_UPE = 36.25      # NE step roof (p5-p95 36.18-36.33)

V = []


def add(name, ring, top, base="ground", mat="MAT_Limestone", roofmat="MAT_RoofMembraneDark", **kw):
    d = dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat, roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- 4-storey block (whole footprint) up to the 31.9 roof ----
add("M_Block", polyG([(U_SW, V_SE), (U_NE, V_SE), (U_NE, V_NW), (U_SW2, V_NW), (U_SW2, V_NOTCH),
                      (U_SW, V_NOTCH)]), Z_ROOF4)
# outer parapet around the mechanical well (SE face, SW end strip, and the NE end of the well)
PW = 0.45
add("M_ParapetSE", rectG(U_SW, U_NE, V_SE, V_SE + PW), Z_PARAPET, base=Z_ROOF4)
add("M_ParapetSW", rectG(U_SW, U_SW + PW, V_SE + PW, V_NOTCH), Z_PARAPET, base=Z_ROOF4)
add("M_ParapetSWn", rectG(U_SW + PW, U_SW2, V_NOTCH - PW, V_NOTCH), Z_PARAPET, base=Z_ROOF4)
add("M_ParapetNE", rectG(U_NE - PW, U_NE, V_SE + PW, V_UP), Z_PARAPET, base=Z_ROOF4)
# NE pocket (open at 31.9): parapet on its NW and NE sides (row v 599-600 and column -375 read 30.9-32.7 edges)
add("M_ParapetPocketNW", rectG(U_POCKET, U_NE, V_NW - PW, V_NW), Z_PARAPET, base=Z_ROOF4)
add("M_ParapetPocketNE", rectG(U_NE - PW, U_NE, V_POCKET, V_NW - PW), Z_PARAPET, base=Z_ROOF4)

# ---- mechanical storey (upper box) ----
add("M_Upper", rectG(U_SW2, U_STEP, V_UP, V_NW), Z_UP, base=Z_ROOF4)
# 37.4 parapet ring on the upper box (0.45 m wide; the roof inside reads 36.8-36.9)
add("M_UpperParSE", rectG(U_SW2, U_STEP, V_UP, V_UP + PW), Z_UP_PAR, base=Z_UP)
add("M_UpperParSW", rectG(U_SW2, U_SW2 + PW, V_UP + PW, V_NW), Z_UP_PAR, base=Z_UP)
add("M_UpperParNW", rectG(U_SW2 + PW, U_STEP, V_NW - PW, V_NW), Z_UP_PAR, base=Z_UP)
add("M_UpperE", rectG(U_STEP, U_NE, V_UP, V_POCKET), Z_UPE, base=Z_ROOF4)
# corrugated-metal monopitch falling NE: 35.75 at u -389.2 -> 34.75 at u -382.0 (p50 per 1 m column)
add("M_Monopitch", rectG(U_STEP, U_POCKET, V_POCKET, V_NW), 35.75, base=Z_ROOF4, roofmat="MAT_MetalRoof",
    slope_u=(U_STEP, 35.75, U_POCKET, 34.75))
# rooftop exhaust unit on the NE step (u -383.5..-381.5, v 584..586.5, 39.1-40.0)
add("M_ExhaustE", rectG(-383.60, -381.60, 584.00, 586.60), 39.60, base=Z_UPE, mat="MAT_MetalPanel",
    roofmat="MAT_MetalPanel")

# ---- E-shaped penthouse on the upper box (38.68, p25-p95 38.58-38.69) ----
Z_PH = 38.68
add("M_Penthouse", rectG(-416.55, -396.30, 591.50, 594.30), Z_PH, base=Z_UP)
add("M_PenthouseLegW", rectG(-416.55, -413.20, 586.50, 591.50 + 0.05), Z_PH, base=Z_UP)
add("M_PenthouseLegM", rectG(-407.20, -403.30, 587.70, 591.50 + 0.05), 38.45, base=Z_UP)   # 38.1-38.5
add("M_PenthouseLegE", rectG(-400.20, -397.00, 587.70, 591.50 + 0.05), 38.45, base=Z_UP)   # 38.4-38.5

# ---- mechanical well: louvred screen + five air-handling units ----
# screen 1.7 m behind the SE facade (row v 577.2-577.9: p50 35.5, p75 36.46) and along the SW strip (u -418.8..-418.3)
Z_SCREEN = 36.40
# review fix 5: the 36.5 screen returns sit in u -418.0..-417.5 (0.5 m grid); column -419..-418 is the 31.9 floor
U_SCREEN_SW = -418.00
add("M_ScreenSE", rectG(U_SCREEN_SW, -377.20, 577.20, 577.80), Z_SCREEN, base=Z_ROOF4, mat="MAT_MetalPanel",
    roofmat="MAT_MetalPanel")
add("M_ScreenSW", rectG(U_SCREEN_SW, U_SCREEN_SW + 0.60, 577.80, V_NOTCH - PW), Z_SCREEN, base=Z_ROOF4,
    mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
# AHUs: runs of u where > 50 % of returns in v 578-582.4 are above 35.9; tops p50 36.45
for k, (u0, u1) in enumerate(((-413.0, -410.0), (-409.5, -406.5), (-403.0, -399.6), (-389.5, -386.6),
                              (-382.0, -379.5))):
    add(f"M_AHU_{k}", rectG(u0, u1, 578.05, V_UP - 0.05), 36.45, base=Z_ROOF4, mat="MAT_MetalPanel",
        roofmat="MAT_MetalPanel")
# review fix 4: two more units in the well (the two worst verify cells). SW: returns 35.4-36.2 over u -417.0..-413.2,
# v 579.5..582.5, behind the duct bank; NE: a lower unit off M_AHU_4, returns 34.4-35.6 over u -379.5..-378.0.
add("M_AHU_5", rectG(-417.00, -413.20, 579.50, V_UP - 0.05), 35.70, base=Z_ROOF4, mat="MAT_MetalPanel",
    roofmat="MAT_MetalPanel")
add("M_Unit_NE", rectG(-379.45, -378.00, 579.50, V_UP - 0.05), 35.30, base=Z_ROOF4, mat="MAT_MetalPanel",
    roofmat="MAT_MetalPanel")
# duct bank between the units (v 578-579.5 returns at 34.7-34.8)
add("M_DuctBank", rectG(-416.0, -377.5, 578.05, 579.50), 34.80, base=Z_ROOF4, mat="MAT_MetalPanel",
    roofmat="MAT_MetalPanel")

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
    "MAT_Limestone": ((0.72, 0.64, 0.50, 1), 0.85, 0.0),        # buff limestone, same stone family as Langley / Clapp
    "MAT_RoofMembraneDark": ((0.17, 0.17, 0.18, 1), 0.9, 0.0),   # black membrane (Google top-down)
    "MAT_MetalPanel": ((0.80, 0.79, 0.76, 1), 0.4, 0.6),         # AHUs, screens, exhaust (pale cream, review fix 6)
    "MAT_MetalRoof": ((0.62, 0.64, 0.65, 1), 0.45, 0.6),         # corrugated monopitch at the NE end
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


def to_uv(x, y):
    return (x * _c + y * _s, -x * _s + y * _c)


built = []
for vol in V:
    ring = list(vol["poly"])
    if signed_area(ring) < 0:
        ring = ring[::-1]
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    z1 = vol["top"]
    if "slope_u" in vol:
        ua, za, ub, zb = vol["slope_u"]

        def ztop(x, y):
            u = to_uv(x, y)[0]
            return za + (zb - za) * (u - ua) / (ub - ua)
    else:
        def ztop(x, y):
            return z1
    bm = bmesh.new()
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, ztop(x, y))) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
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
