# Schenley Place (4420 Bayard Street, Oakland; seven-storey office building, ~105,000 sf, listings give 2015) massing
# for CMU Sim. Not CMU (cmu:false).
# Re-runnable; rebuilds SCHENLEY_PLACE > SCHENLEY_PLACE_MASSING and saves the .blend:
#   blender -b blender/schenley_place.blend --python blender/reference/schenley_place/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in blender/reference/schenley_place/ref.json
# (src/fit_edges.py, src/edge_slices.py, src/profile.py, src/roof_blobs.py, src/rect_stats.py; see NOTES.md).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +43.8 deg (CCW) from world: x = u cos - v sin, y = u sin + v cos.
#       u runs NE (Ruskin Ave -> First Baptist Church), v runs NW (Information Sciences Bldg -> Bayard St).
#       At 43.8 deg the four roof edges hold to +-0.15 m over their whole length (edge_slices.py).
# Plan: a rectangle 41.6 m (u) x 47.75 m (v). Floors 1-3 cover all of it (the "base", ~20,200 sf plates, roof
# 28.8); floors 4-7 cover the SE 32.7 m (the "tower", ~13,583 sf plates, roof 45.45). The base's two Bayard St
# corners are one-storey pieces (21.6). Floor-to-floor ~4.15 m (3 x 4.15 = 12.5 m from the Bayard St lobby floor
# ~16.3 to the base roof; 4 x 4.16 from there to the tower roof). Ground falls from 16.1 on Bayard St to 13.3 at the
# SE face (garage entrance on Ruskin Ave at the SE end; 2.5 levels of parking under the building).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "schenley_place", "SCHENLEY_PLACE", "SCHENLEY_PLACE_MASSING"

TH = 43.8
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


# ---------------- measured lines (grid G) ----------------
# Outer walls: outermost roof/parapet returns per 3 m slice (edge_slices.py): SW -325.74..-326.00, NE -284.02..-284.26,
# SE 630.78..630.98, tower NW 663.32..663.79, base NW (Bayard St) 678.45..678.76.
U_W, U_E = -325.80, -284.20
V_S, V_T, V_N = 630.85, 663.55, 678.60
# tower: deck 45.41-45.49 (rect_stats p10/p90), parapet ring 46.70-46.80, ~0.6 m wide (roof_main.png)
Z_TDECK, Z_TPAR, TPAR_W = 45.45, 46.75, 0.60
# base: deck 28.70-28.85 (drains to the middle; v-profile), side parapets 30.00-30.06, Bayard St parapet 30.30-30.42
Z_BDECK, Z_BPAR, Z_BPAR_N, BPAR_W = 28.80, 30.02, 30.35, 0.50
# base corner pieces on Bayard St: one storey, parapet 21.6 (21.55-21.69) round a deck at 20.83 (raw mins
# 20.78-20.84); full-height walls step in to u -324.0 / -286.3 from v 675.5 (u/v profiles at v 676-679, u -325 / -285)
NOTCH_V, NOTCH_UW, NOTCH_UE, Z_CORNER = 675.50, -324.00, -286.30, 21.62

V = []


def add(name, ring, top, base="ground", mat="MAT_BuffBrick", roofmat="MAT_RoofMembrane", **kw):
    d = dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
             roofmat=roofmat)
    d.update(kw)
    V.append(d)


ROOFKIT = dict(mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
PH = dict(mat="MAT_MetalPanel", roofmat="MAT_RoofMembrane")

# ---- tower (floors 1-7 on the SE 32.7 m; buff brick on SW / SE / NE, precast base course) ----
add("M_Tower", rectG(U_W, U_E, V_S, V_T), Z_TDECK)
add("M_Tower_ParapetSW", rectG(U_W, U_W + TPAR_W, V_S, V_T), Z_TPAR, base=Z_TDECK, roofmat="MAT_CastStone")
add("M_Tower_ParapetNE", rectG(U_E - TPAR_W, U_E, V_S, V_T), Z_TPAR, base=Z_TDECK, roofmat="MAT_CastStone")
add("M_Tower_ParapetSE", rectG(U_W + TPAR_W, U_E - TPAR_W, V_S, V_S + TPAR_W), Z_TPAR, base=Z_TDECK,
    roofmat="MAT_CastStone")
add("M_Tower_ParapetNW", rectG(U_W + TPAR_W, U_E - TPAR_W, V_T - TPAR_W, V_T), Z_TPAR, base=Z_TDECK,
    roofmat="MAT_CastStone")

# ---- base (floors 1-3 toward Bayard St; light precast / cast stone; main entrance mid-face on Bayard St) ----
BASE = [(U_W, V_T), (U_E, V_T), (U_E, NOTCH_V), (NOTCH_UE, NOTCH_V), (NOTCH_UE, V_N), (NOTCH_UW, V_N),
        (NOTCH_UW, NOTCH_V), (U_W, NOTCH_V)]
add("M_Base", [G(u, v) for u, v in BASE], Z_BDECK, mat="MAT_CastStone")
add("M_Base_ParapetSW", rectG(U_W, U_W + BPAR_W, V_T, NOTCH_V), Z_BPAR, base=Z_BDECK, mat="MAT_CastStone",
    roofmat="MAT_CastStone")
add("M_Base_ParapetNE", rectG(U_E - BPAR_W, U_E, V_T, NOTCH_V), Z_BPAR, base=Z_BDECK, mat="MAT_CastStone",
    roofmat="MAT_CastStone")
add("M_Base_ParapetCornerW", rectG(U_W, NOTCH_UW, NOTCH_V - BPAR_W, NOTCH_V), Z_BPAR, base=Z_BDECK,
    mat="MAT_CastStone", roofmat="MAT_CastStone")
add("M_Base_ParapetCornerE", rectG(NOTCH_UE, U_E, NOTCH_V - BPAR_W, NOTCH_V), Z_BPAR, base=Z_BDECK,
    mat="MAT_CastStone", roofmat="MAT_CastStone")
add("M_Base_ParapetSW2", rectG(NOTCH_UW, NOTCH_UW + BPAR_W, NOTCH_V, V_N), Z_BPAR, base=Z_BDECK,
    mat="MAT_CastStone", roofmat="MAT_CastStone")
add("M_Base_ParapetNE2", rectG(NOTCH_UE - BPAR_W, NOTCH_UE, NOTCH_V, V_N), Z_BPAR, base=Z_BDECK,
    mat="MAT_CastStone", roofmat="MAT_CastStone")
# Bayard St parapet (higher, 30.35; returns v 677.9-678.6)
add("M_Base_ParapetNW", rectG(NOTCH_UW + BPAR_W, NOTCH_UE - BPAR_W, V_N - 0.65, V_N), Z_BPAR_N, base=Z_BDECK,
    mat="MAT_CastStone", roofmat="MAT_CastStone")
# one-storey corner pieces (deck 20.83 inside a 21.62 parapet: a closed box to the parapet top)
add("M_CornerW", rectG(U_W, NOTCH_UW, NOTCH_V, V_N), Z_CORNER, mat="MAT_CastStone", roofmat="MAT_CastStone")
add("M_CornerE", rectG(NOTCH_UE, U_E, NOTCH_V, V_N), Z_CORNER, mat="MAT_CastStone", roofmat="MAT_CastStone")

# base roof equipment: six small condensing units (29.8-29.96; two rows of three, roof_blobs.py) and a low pipe /
# duct run along v 670.5 (30.33-30.40, u -310.5..-288)
for i, (u0, u1) in enumerate([(-309.30, -307.30), (-306.80, -304.30), (-303.80, -301.80)]):
    add(f"M_BaseUnit_S{i + 1}", rectG(u0, u1, 671.30, 672.90), 29.90, base=Z_BDECK, **ROOFKIT)
    add(f"M_BaseUnit_N{i + 1}", rectG(u0, u1, 674.30, 676.30), 29.90, base=Z_BDECK, **ROOFKIT)
add("M_BasePipe", rectG(-310.50, -288.30, 670.30, 670.90), 30.35, base=Z_BDECK, **ROOFKIT)

# ---- tower roof: mechanical penthouse (C-shaped plan, metal panel / louvres) ----
# 0.25 m strip profiles (profile.py): W leg u -322.0..-317.85, E leg -292.5..-288.3, both v 635.9..653.2 at 49.02;
# centre block u -315.6..-303.3, v 643.9..654.9 at 48.93
add("M_PH_W", rectG(-322.00, -317.85, 635.90, 653.20), 49.02, base=Z_TDECK, **PH)
add("M_PH_E", rectG(-292.50, -288.30, 635.90, 653.20), 49.02, base=Z_TDECK, **PH)
add("M_PH_C", rectG(-315.60, -303.30, 643.90, 654.90), 48.93, base=Z_TDECK, **PH)
add("M_PH_C_Vent", rectG(-311.50, -309.50, 647.25, 648.80), 49.62, base=48.93, **ROOFKIT)
# north band: steps 47.33 (v 653.2..655 off the leg ends) then 47.79 (v 655..659.4), and a 49.0 screen wall on its
# NW edge (returns v 659.4-660.0 along u -322..-288.5)
add("M_PH_W_Step", rectG(-322.00, -317.85, 653.20, 655.00), 47.33, base=Z_TDECK, **PH)
add("M_PH_E_Step", rectG(-292.50, -288.30, 653.20, 655.00), 47.33, base=Z_TDECK, **PH)
add("M_PH_NW", rectG(-322.00, -310.50, 655.00, 659.40), 47.78, base=Z_TDECK, **PH)
add("M_PH_NE", rectG(-300.00, -288.30, 655.00, 659.40), 47.78, base=Z_TDECK, **PH)
add("M_PH_Screen", rectG(-322.00, -288.30, 659.40, 660.00), 49.00, base=Z_TDECK, **ROOFKIT)
# between: equipment 48.47 (u -300.6..-292.5, v 651..655), 47.37 (u -303.3..-300.6, v 645.5..655),
# 47.29 (u -298..-293.5, v 648.5..652), 47.55 (u -310.5..-306, v 655..658.5)
add("M_PH_Unit1", rectG(-300.60, -292.50, 651.00, 655.00), 48.47, base=Z_TDECK, **ROOFKIT)
add("M_PH_Unit2", rectG(-303.30, -300.60, 645.50, 655.00), 47.37, base=Z_TDECK, **ROOFKIT)
add("M_PH_Unit3", rectG(-298.00, -293.50, 648.50, 651.00), 47.30, base=Z_TDECK, **ROOFKIT)
add("M_PH_Unit4", rectG(-310.50, -306.00, 655.00, 658.50), 47.55, base=Z_TDECK, **ROOFKIT)
# rooftop exhaust units on the S ends of the legs (49.2-49.38, v 635.9..640.1)
add("M_PH_W_Unit", rectG(-321.70, -318.20, 635.90, 640.10), 49.33, base=49.02, **ROOFKIT)
add("M_PH_E_Unit", rectG(-292.20, -288.60, 635.90, 640.10), 49.33, base=49.02, **ROOFKIT)
# duct runs (48.58-48.65) from the legs to the centre block (L-shaped on the E side)
add("M_Duct_W", rectG(-317.85, -315.60, 642.50, 644.50), 48.60, base=Z_TDECK, **ROOFKIT)
add("M_Duct_E", rectG(-298.00, -292.50, 642.00, 644.00), 48.62, base=Z_TDECK, **ROOFKIT)
add("M_Duct_E2", rectG(-298.00, -296.00, 644.00, 648.50), 48.60, base=Z_TDECK, **ROOFKIT)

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
    "MAT_BuffBrick": ((0.78, 0.66, 0.50, 1), 0.85, 0.0),     # tan / buff brick, tower walls (Street View Aug 2021)
    "MAT_CastStone": ((0.80, 0.77, 0.69, 1), 0.85, 0.0),     # light precast / cast stone: base block, copings
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),   # tower deck: white membrane (Google top-down)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # rooftop units, penthouse cladding, ducts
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
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    rid = mats.index(vol["roofmat"])
    bm = bmesh.new()
    ring = list(vol["poly"])
    if signed_area(ring) < 0:
        ring = ring[::-1]
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    z1 = vol["top"]
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    ft.material_index = rid
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    me = bpy.data.meshes.new(vol["name"])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for mname in mats:
        me.materials.append(bpy.data.materials[mname])
    ob = bpy.data.objects.new(vol["name"], me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    coll.objects.link(ob)
    built.append((vol["name"], round(z0, 2), round(z1, 2)))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("TRIS", tris, "objects", len(coll.objects))

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
