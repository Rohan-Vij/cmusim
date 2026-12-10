# Bramer House (CMU, 1045 Morewood Ave; OSM way/27643509) massing for CMU Sim.
# Re-runnable; rebuilds BRAMER_HOUSE > BRAMER_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bramer_house.blend \
#       --python blender/reference/bramer_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/bramer_house/ref.json with
# src/planes.py (RANSAC roof planes), src/frame.py (sections, levels) and src/lowmap.py (lowest return per cell);
# see NOTES.md. The house stands under a closed tree canopy (crowns to z 51), so only the roof planes, not the DSM,
# are usable: every level below is a fit on raw points that lie on a plane, never a DSM max.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -23.0 deg (clockwise) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs across the house (larger u = ESE, toward the parking court),
#       v runs along the main ridge (larger v = NNE). The OSM outline and the main ridge (u 304.5 +- 0.3 over
#       v 243-256) both sit on -23 deg.
# Building: a 1.5-storey dark fieldstone cottage with a steep (43 deg) grey slate roof: a 9.5 x 14.3 m main gable
# running NNE (ridge 33.65), a stone chimney on the apex of the SSW gable, a one-storey stone sunroom with a low
# shed roof (green fascia) across that gable end, and a 45 deg cross gable on the ESE side (ridge 32.2) with a
# second chimney on its ridge. Street View (Morewood Pl, Nov 2017 / Nov 2020) shows the SSW gable, chimney,
# west slope and sunroom; Google 3D shows the slate roof and the cross wing through the trees.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "bramer_house", "BRAMER_HOUSE", "BRAMER_HOUSE_MASSING"

TH = -23.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Main gable roof (planes.py over u 298-311, v 238-264): W plane z = -255.95 + 0.963 u - 0.015 v (43.9 deg, 372
# inliers), E plane z = 320.77 - 0.956 u + 0.018 v (43.7 deg, 298 inliers). Inliers run u 300.0..309.5 (eaves,
# z 29.2-29.3 at both edges) and v 242.3..256.5 (gable rakes: south of 242.3 the sunroom roof, north of 256.5 only
# canopy with 10 m point spread per cell). The planes meet at u 304.77, z 33.71; the ridge points (79, u 304.3-305.3)
# have p75-p95 33.58-33.64, so the ridge cap is 33.65.
RIDGE_U, RIDGE_Z = 304.77, 33.65
MAIN = dict(u0=300.30, u1=309.20, v0=242.20, v1=256.30)       # stone walls (eaves overhang ~0.3 m, OSM W wall 300.3)
MAIN_ROOF = dict(u0=300.00, u1=309.50, v0=242.05, v1=256.50, z_eave=29.25)
# Sunroom across the SSW gable: a very low two-plane roof (membrane, green fascia in Street View) with a crease along
# v at u 304.6, rising 8.7 deg to the gable wall: planes.py W half u 299.8-304.6 (143/173 inliers) z = -22.560 +
# 0.0447 u + 0.1536 v, E half (165/201) z = 5.768 - 0.0474 u + 0.1526 v -> 27.21 / 27.40 / 27.22 at the S edge
# (v 236.65; W edge, crease, E edge) and 28.06 / 28.25 / 28.07 at the gable wall (v 242.25). Roof edge u 300.05..
# 309.30 (inliers 300.21..309.42), S edge v 236.65 (inliers from 236.38; OSM S wall v 237.3).
SUN_ROOF = dict(u0=300.05, uc=304.60, u1=309.30, v0=236.65, v1=MAIN["v0"] + 0.05)
SUN_W = lambda u, v: -22.560 + 0.0447 * u + 0.1536 * v      # noqa: E731
SUN_E = lambda u, v: 5.768 - 0.0474 * u + 0.1526 * v        # noqa: E731
# Cross gable on the ESE side. S slope (planes.py u 309.6-314.5, v 249.5-253.1: 69 inliers, 44.0 deg, z = -218.99
# + 0.021 u + 0.967 v): eave v 250.45 (pure-roof points z 29.18-29.36 at v 249.8-250.2 are its gutter line), reaches
# 32.28 at v 253.2. N slope (resid.py / pure cells, 0.5 m cells with z spread < 0.3 m): 31.51 at v 254.38 -> 30.82 at
# 255.14 (42 deg), so it starts at v 253.5 and reaches the 29.6 eave at v 256.5, flush with the main N gable. Ridge
# v 253.45, z 32.35 (ridge points 32.10-32.37 over v 253.2-253.9). Gable end u 314.0-314.2 (lowmap row v 251: roof
# z 30.2-30.7 to u 314.0, then 26.3 = cars in the court). The ridge dies into the main E slope at u 306.4.
WING = dict(u0=MAIN["u1"] - 0.05, u1=314.00, v0=250.75, v1=MAIN["v1"] - 0.10)
WING_ROOF = dict(u1=314.20, v0=250.45, v1=MAIN_ROOF["v1"], v_ridge=253.45, z_eave=29.60, z_ridge=32.35)
# Two dormers on the main E slope south of the wing (resid.py: pure-roof points up to 1.6 m over the slope there;
# none on the W slope, residual 0-0.3 m from v 242 to 256):
#   A gabled wall dormer, ridge along u at v 245.55: points z 31.55-31.80 over u 307.6-308.9 (d +0.7..+1.5),
#     31.05-31.08 at v 244.6 and 30.74-30.81 at v 246.5 (37-45 deg cheeks) -> eaves v 244.3 / 246.8 at z 30.6,
#     ridge 31.75, face at the E wall line (u 309.2), the ridge running back into the main slope at u 306.8.
#   B shed dormer v 247.05-250.45 (up to the wing valley): 25 points, z 32.63 at u 306.1 -> 32.20 at 307.0 ->
#     32.08-32.14 at u 307.45-307.77, then the main slope resumes at u 307.95 (z 30.56): a near-flat shed from the
#     main slope (u 305.9, z 32.65) to its face at u 307.85 (z 32.08), face 1.3 m tall above the slope.
DORM_A = dict(u0=306.80, u1=MAIN["u1"], v0=244.30, v1=246.80, v_ridge=245.55, z_eave=30.60, z_ridge=31.75)
DORM_B = dict(u0=305.90, u1=307.85, v0=247.05, v1=WING_ROOF["v0"], z_in=32.65, z_face=32.08)
# Chimneys (flat-topped point clusters above the planes):
#   S: 18 points z 34.56-35.00 (p50 34.89) over u 303.71-305.39, v 242.34-243.36, on the gable apex; Street View
#      shows it flush with the gable wall, rubble stone, a small pot.
#   E: 15 points z 34.60-34.88 (p50 34.81) over u 310.52-312.03, v 252.67-254.44, on the cross-gable ridge.
CHIM_S = dict(u0=303.75, u1=305.45, v0=MAIN["v0"], v1=243.35, z1=34.95)
CHIM_E = dict(u0=310.80, u1=312.10, v0=252.75, v1=254.45, z1=34.85)  # trimmed to the cap points (audit: 1 cell over roof)

# Not modelled (NOTES.md): way/544174395 (98 m2 E of the house) is tree canopy on the slope (per-cell point spread
# median 5.9 m, no planar returns): no structure, not Bramer. Also not modelled: the cars in the parking court
# (z 26.3-26.6), the overhead service wires E of the cross gable, the shrubs along the W wall, the trees.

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


def rect(u0, u1, v0, v1):
    return [G(u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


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
    "MAT_FieldstoneBrown": ((0.34, 0.29, 0.24, 1), 0.95, 0.0),  # walls + chimneys: dark brown / grey rubble stone,
                                                                 # light mortar (Street View Nov 2017, Morewood Pl)
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),             # main + cross gable: grey slate (Street View, 3D);
                                                                 # shared name with alumni_house / stever_house
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0), # sunroom shed: dark rolled roofing (3D top-down)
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


BOX_FACES = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0):
    verts = [(*G(u, v), z) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    return add_mesh(name, verts, BOX_FACES, mats, [side_mat, top_mat, side_mat, side_mat, side_mat, side_mat])


def add_gable_v(name, u0, u1, v0, v1, z_eave, u_ridge, z_ridge, mats):
    """closed gable prism, ridge along v at u_ridge: bottom at z_eave, two slopes (slot 0), two gable triangles (slot 1)."""
    verts = [(*G(u0, v0), z_eave), (*G(u1, v0), z_eave), (*G(u_ridge, v0), z_ridge),
             (*G(u0, v1), z_eave), (*G(u1, v1), z_eave), (*G(u_ridge, v1), z_ridge)]
    faces = [[0, 1, 4, 3], [0, 3, 5, 2], [1, 2, 5, 4], [0, 2, 1], [3, 4, 5]]
    return add_mesh(name, verts, faces, mats, [0, 0, 0, 1, 1])


def add_gable_u(name, u0, u1, v0, v1, z_eave, v_ridge, z_ridge, mats):
    """closed gable prism, ridge along u at v_ridge (the cross wing): slopes slot 0, gable triangles slot 1."""
    verts = [(*G(u0, v0), z_eave), (*G(u0, v1), z_eave), (*G(u0, v_ridge), z_ridge),
             (*G(u1, v0), z_eave), (*G(u1, v1), z_eave), (*G(u1, v_ridge), z_ridge)]
    faces = [[0, 3, 4, 1], [0, 2, 5, 3], [1, 4, 5, 2], [0, 1, 2], [3, 5, 4]]
    return add_mesh(name, verts, faces, mats, [0, 0, 0, 1, 1])


M = MAIN
z_ground = ground_min(rect(M["u0"], M["u1"], M["v0"], M["v1"])) - 0.5
z_ground_sun = ground_min(rect(SUN_ROOF["u0"], SUN_ROOF["u1"], SUN_ROOF["v0"], SUN_ROOF["v1"])) - 0.5
z_ground_wing = ground_min(rect(WING["u0"], WING["u1"], WING["v0"], WING["v1"])) - 0.5
z_base = min(z_ground, z_ground_sun, z_ground_wing)

# walls up to the eave line at the wall face (the roof prisms sit on them and overhang)
z_wall_main = MAIN_ROOF["z_eave"] + 0.30 * 0.93          # 29.53: roof plane at the wall line, 0.3 m in from the eave
add_box("M_Main_Walls", M["u0"], M["u1"], M["v0"], M["v1"], z_base, z_wall_main, ["MAT_FieldstoneBrown"])
# (facade pass) the gable prisms stop at the gable WALL planes so the stone gables run up flush to the verge (Street View:
# the S chimney is flush with the gable wall); the 0.15-0.20 m verge overhangs to the lidar rakes (MAIN_ROOF v0/v1,
# WING_ROOF u1, dormer A u1 + 0.15) are slate slabs with green bargeboards in BRAMER_HOUSE_ROOFS (facades.py).
add_gable_v("M_Main_Roof", MAIN_ROOF["u0"], MAIN_ROOF["u1"], M["v0"], M["v1"], MAIN_ROOF["z_eave"],
            RIDGE_U, RIDGE_Z, ["MAT_Slate", "MAT_FieldstoneBrown"])

# cross wing: walls to its eave line, a gable prism from inside the main roof to the ESE gable end
z_wall_wing = WING_ROOF["z_eave"] + 0.15        # (facade pass: was + 0.25; with the N eave at v 256.40 the wall top poked through)
add_box("M_Wing_Walls", WING["u0"], WING["u1"], WING["v0"], WING["v1"], z_base, z_wall_wing, ["MAT_FieldstoneBrown"])
# (facade pass) the wing's N eave is built at v 256.40, just behind the N gable's stone skin (v 256.42): at 256.50 the
# prism's eave edge poked 0.08 m through the main N gable between u 306.15 and 309.2 as a slate sliver.
WING_V1 = MAIN["v1"] + 0.10
add_gable_u("M_Wing_Roof", 306.15, WING["u1"], WING_ROOF["v0"], WING_V1, WING_ROOF["z_eave"],
            WING_ROOF["v_ridge"], WING_ROOF["z_ridge"], ["MAT_Slate", "MAT_FieldstoneBrown"])

# E-slope dormers: cheeks/face from below the main slope up to their roofs
A = DORM_A
add_box("M_DormerA_Walls", A["u0"] + 0.30, A["u1"], A["v0"] + 0.15, A["v1"] - 0.15, 29.50, A["z_eave"] + 0.05,
        ["MAT_FieldstoneBrown"])
add_gable_u("M_DormerA_Roof", A["u0"], A["u1"], A["v0"], A["v1"], A["z_eave"], A["v_ridge"], A["z_ridge"],
            ["MAT_Slate", "MAT_FieldstoneBrown"])
B = DORM_B
# (facade pass) the structural face stops 0.10 m inside the lidar face line (u 307.85) so the 0.12 m facade skin and
# the 0.05 m eave in front of it land on the lidar face (main slope resumes at u 307.95; audit.py flagged a 0.25 m eave)
_bu1 = B["u1"] - 0.10
_bz1 = B["z_in"] + (B["z_face"] - B["z_in"]) * (_bu1 - B["u0"]) / (B["u1"] - B["u0"])
add_mesh("M_DormerB", [(*G(u, v), z) for u, v, z in (
    (B["u0"], B["v0"], 30.40), (_bu1, B["v0"], 30.40), (_bu1, B["v1"], 30.40), (B["u0"], B["v1"], 30.40),
    (B["u0"], B["v0"], B["z_in"]), (_bu1, B["v0"], _bz1), (_bu1, B["v1"], _bz1),
    (B["u0"], B["v1"], B["z_in"]))], BOX_FACES, ["MAT_FieldstoneBrown", "MAT_Slate"], [0, 1, 0, 0, 0, 0])

# sunroom (facade pass): the membrane roof is a 0.22 m slab to the lidar roof edges (green fascia, Street View Nov 2017:
# a clear overhang with a gutter and a downspout at the SW corner), the stone walls are set back under it by SUN_WALL
# (0.40 m W / E, 0.55 m S, i.e. about 0.28 / 0.43 m of visible eave in front of the 0.12 m stone skin; OSM S wall v 237.3).
R = SUN_ROOF
SUN_T = 0.22
SUN_WALL = dict(u0=R["u0"] + 0.40, u1=R["u1"] - 0.40, v0=R["v0"] + 0.55, v1=R["v1"])
_FACES6 = [[0, 5, 4, 3, 2, 1],                       # bottom
           [6, 7, 10, 11], [7, 8, 9, 10],            # top: W and E planes meeting at the crease (7-10)
           [0, 1, 7, 6], [1, 2, 8, 7], [2, 3, 9, 8], [3, 4, 10, 9], [4, 5, 11, 10], [5, 0, 6, 11]]


def _six(u0, uc, u1, v0, v1):
    return [(u0, v0, SUN_W), (uc, v0, SUN_W), (u1, v0, SUN_E), (u1, v1, SUN_E), (uc, v1, SUN_W), (u0, v1, SUN_W)]


_sl = _six(R["u0"], R["uc"], R["u1"], R["v0"], R["v1"])
add_mesh("M_Sunroom_Roof", [(*G(u, v), f(u, v) - SUN_T) for u, v, f in _sl] + [(*G(u, v), f(u, v)) for u, v, f in _sl],
         _FACES6, ["MAT_RoofMembraneDark", "MAT_FieldstoneBrown"], [0, 0, 0, 0, 0, 0, 0, 0, 0])
_sl = _six(SUN_WALL["u0"], R["uc"], SUN_WALL["u1"], SUN_WALL["v0"], SUN_WALL["v1"])
add_mesh("M_Sunroom_Walls", [(*G(u, v), z_base) for u, v, _f in _sl] + [(*G(u, v), f(u, v) - 0.12) for u, v, f in _sl],
         _FACES6, ["MAT_FieldstoneBrown"])

# chimneys from inside the roof to their caps
add_box("M_Chimney_S", CHIM_S["u0"], CHIM_S["u1"], CHIM_S["v0"], CHIM_S["v1"], 31.5, CHIM_S["z1"], ["MAT_FieldstoneBrown"])
add_box("M_Chimney_E", CHIM_E["u0"], CHIM_E["u1"], CHIM_E["v0"], CHIM_E["v1"], 30.5, CHIM_E["z1"], ["MAT_FieldstoneBrown"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND main", round(z_ground, 2), "sun", round(z_ground_sun, 2), "wing", round(z_ground_wing, 2),
      "base", round(z_base, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
