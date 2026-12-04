# Bellefield Boiler Plant (OSM way/302715370, "The Cloud Factory") massing for CMU Sim. Not CMU's: shared Oakland
# steam plant (Longfellow, Alden & Harlow, 1907; 255 ft concrete stack of 1966). Re-runnable; rebuilds
# BELLEFIELD_BOILER_PLANT > BELLEFIELD_BOILER_PLANT_MASSING, runs the lidar check and saves:
#   blender -b blender/bellefield_boiler_plant.blend --python blender/reference/bellefield_boiler_plant/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar in ../ref.json with src/grid.py and src/med.py
# (median / max z tables in the plant frame) and the fits noted below; see NOTES.md.
#
# Frame P = the plant's grid (TH = 68.95 deg from east: the axis of the boiler-house ridge, PCA/least-squares fit of
# the gable roof returns; OSM's outline is ~0.5 deg off):
#   u = x cos + y sin  (NNE, along the hall, toward the museum),  v = -x sin + y cos  (WNW, toward the museum hill)
#   x = u cos - v sin,  y = u sin + v cos
# East (low v) faces S Neville St / Junction Hollow, west (high v) the wooded slope under the Carnegie Museum.
#
# What is here (closed, opaque volumes; this collection is also the shadow-proxy source):
#   M_Hall          the boiler house: buff brick walls, eaves z -1.65 at both sides, 0.30 rise per metre (16.7 deg
#                   gable, ridge 1.47 under the monitor), u -435.85 (pedimented south gable) .. -380.2 (stack corner)
#   M_HallNotch     the hall's NW end beside the stack, west wall stepped in to v 182.3 (OSM step, no returns v 182-185)
#   M_Monitor       ridge ventilator / clerestory monitor v 172.2-177.3, eaves 2.72, ridge 3.02 (lidar 2.7 / 3.0)
#   M_MonitorW      raised strip on the monitor's west side u -396..-383 (returns 1.8-2.7)
#   M_RoofBoxSW     small penthouse on the west slope at the south end (top 1.3)
#   M_NorthBlock    flat-roofed north block (u -380.2..-365.4) roof -6.1
#   M_FanDeck       cooling-fan housing on the north block (2 x 3 fans), top 1.9
#   M_EastBox(+Upper) two-storey flat-roofed annex on the east side (OSM bump): roof -15.5 with a raised centre -14.0
#   M_S_* / M_E_Shed  low (2.5-6 m) dock, vestibule and shed volumes at the south end and on the east wall
#   M_E_PipeRack    the steam line leaving the south end eastward on a trestle (top -17.1)
#   M_W*            service structures on the west (hill) side, outside OSM's outline but in the lidar: a box (-5.0),
#                   the stepped block (-3.0 / -4.0 / -5.8 / -5.0; with the steel pipe bridge heading WNW into the trees), the low
#                   lean-to along the west wall (-14.2), a box (-10.3), a low shed by the stack (-15.6) and the
#                   annex west of the north block (-12.3)
#   M_Stack         1966 concrete stack, centre (-308.40, -287.95), r 2.69 at z 2 tapering 0.0137 per metre (review 2:
#                   lidar band fits r 2.66 at z 4, 2.00 at z 52), lip
#                   54.36 (255 ft above the hollow); M_StackGallery: service gallery ring r 4.1 at z 15.0-15.6
# Not here: steam plumes (the lidar caught one drifting east over M_EastBox, z 2-8: sparse, irregular returns),
# the hillside trees, Schenley Bridge, the museum parking garage.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "bellefield_boiler_plant", "BELLEFIELD_BOILER_PLANT", "BELLEFIELD_BOILER_PLANT_MASSING"

TH = math.radians(68.95)
CT, ST = math.cos(TH), math.sin(TH)


def W(u, v):
    """frame P -> world (x, y)"""
    return (u * CT - v * ST, u * ST + v * CT)


# ---------------- measured lines (frame P) ----------------
BASE = -24.0            # DEM -23.4..-23.9 along the east (S Neville St) side; the west wall stands against the
                        # retaining slope (DEM -19..-20), so everything starts below the lowest grade.
U_S = -435.85           # south gable wall (last roof returns u -435.5..-435.7)
U_N = -380.2            # hall / north block junction (hall roof returns reach u -380.4 at v 169.7; north block roof from -379.3)
U_NOTCH = -391.5        # hall west wall steps in north of here (no roof returns at v 182.3-185 for u -391.5..-383.5)
V_E = 164.45            # east eave (first returns v 164.55-164.95)
V_W = 185.25            # west eave (last returns 185.0-185.3)
V_NOTCH = 182.3
Z_EAVE = -1.65          # both eaves (bins at v 165.5 / 184.5: -1.60 / -1.65)
SLOPE = 0.30            # rise per metre (east 0.30, west 0.31)
V_RIDGE = 0.5 * (V_E + V_W)     # 174.85
Z_RIDGE = Z_EAVE + SLOPE * (V_RIDGE - V_E)   # 1.47 (hidden under the monitor)
# monitor
MON_V0, MON_V1 = 172.2, 177.3
MON_U0, MON_U1 = -435.2, -379.0   # review 2 (3): returns 2.7-2.9 run to u -379 (was -381.4)
MON_EAVE, MON_RIDGE = 2.72, 3.02


def roof_z(v):
    return Z_EAVE + SLOPE * min(v - V_E, V_W - v)


# north block
NB_U1 = -365.4          # north wall (roof returns to -365.5..-365.8)
NB_V0, NB_V1 = 165.15, 182.1
NB_TOP = -6.1
FAN = (-380.2, -366.6, 170.3, 177.2, 1.9)       # u0 u1 v0 v1 top
# east annex (OSM bump)
# lower ring -15.5 (returns u -411.7..-401.0, v 147.2..) around a raised centre -14.0 (u -410.3..-402.8, v 150.9..)
EB = (-411.7, -401.0, 147.2, V_E + 0.2, -15.5)
EB_UP = (-410.3, -402.8, 150.9, V_E + 0.2, -14.0)
# stack
STACK_C = (-308.40, -287.95)
STACK_TOP = 54.36      # the lip (highest lidar return); the flue is open: returns form a ring r 1.54-2.18, none inside
STACK_MOUTH = 53.9     # the massing cone stops at the flue floor; facades.py adds the lip band, flue wall and dark floor
STACK_FLUE_R = 1.65    # inner radius of the open flue at the lip


def stack_r(z):
    return 2.69 - 0.0137 * (z - 2.0)      # review 2 (2): was 2.80 - 0.0125 (z - 2), 0.12-0.18 m too fat


GAL_Z0, GAL_Z1, GAL_R = 15.0, 15.6, 4.1

# west side service structures: name, u0, u1, v0, v1, top, base
WEST = [
    ("M_W_BoxS", -429.5, -425.5, V_W - 0.1, 193.5, -5.7, BASE),
    ("M_W_BoxM", -417.5, -411.5, V_W - 0.1, 193.0, -5.0, BASE),
    ("M_W_StepA", -411.5, -407.6, V_W - 0.1, 199.5, -3.0, BASE),
    ("M_W_StepB", -407.6, -405.4, V_W - 0.1, 199.5, -4.0, BASE),
    ("M_W_StepC", -405.4, -401.6, V_W - 0.1, 199.0, -5.8, BASE),
    ("M_W_StepD", -401.6, -398.8, 188.5, 199.0, -5.0, BASE),
    ("M_W_LeanTo", -401.6, -383.8, V_W - 0.1, 188.6, -14.2, BASE),
    ("M_W_BoxN", -397.0, -388.2, 188.6, 193.5, -10.3, BASE),
    ("M_W_Shed", -388.2, -376.6, 187.6, 192.6, -15.6, BASE),
    ("M_W_NorthAnnex", -375.4, -366.2, NB_V1 - 0.1, 188.6, -12.3, BASE),
]

# low ground-level structures round the hall (2.5-6 m, flat returns): name, u0, u1, v0, v1, top, base
LOW = [
    ("M_S_Dock", -442.6, U_S + 0.1, 157.8, 168.2, -20.4, BASE),         # south of the gable, flat -20.4..-20.6
    ("M_S_Porch", -437.4, U_S + 0.1, 160.5, V_E + 0.1, -18.8, BASE),    # vestibule at the SE corner, -18.7..-18.9
    ("M_S_DockW", -441.5, U_S + 0.1, 181.4, 186.0, -20.6, BASE),        # low block at the SW corner, -19.7..-21.6
    ("M_S_WallW", -439.6, -435.9, 186.0, 191.0, -17.0, BASE),           # low walls/steps up the slope, -15.8..-18.6
    ("M_W_Low", -425.5, -419.6, V_W - 0.1, 189.5, -15.0, BASE),        # low box on the west wall, -13.6..-16.0
    ("M_NE_Low", -366.2, -362.6, 155.0, 166.5, -15.5, BASE),           # low annex / stair NE of the north block
                                                                        # (uncertain: returns -11..-18, irregular)
    ("M_E_Shed", -422.0, -417.8, 158.8, V_E + 0.1, -18.5, BASE),        # shed on the east wall, -18.4..-18.8
    ("M_NotchLow", U_NOTCH, -387.0, V_NOTCH - 0.1, V_W - 0.1, -17.2, BASE),  # low roof in the notch corner (review 4:
                                                                        # returns -17.2 at u -390, v 182.5..184.5)
]
# breeching duct from the hall's notch corner into the stack (review 2: flat returns -8.9 at u -386, v 182.5..186;
# -9.4 / -10.4 at u -387; the bottom is not seen, a ~2.9 m deep duct is assumed)
BREECH = ("M_Breeching", -387.0, -381.0, V_NOTCH - 0.05, 186.0, -8.9, -11.8)
# steam line leaving the south end eastward across the yard on a trestle (returns -17.1, u -435..-433.5, v 144..158)
PIPE = ("M_E_PipeRack", -435.6, -433.2, 143.5, V_E + 0.1, -17.1, -18.4)
# elevated steel bridge / pipe gallery WNW from the fan deck past the stack's NNE flank into the hillside (review 2 (1):
# a 2-cell band of flat returns, median -0.7 (-1.5..+0.3), u -377..-375, v 178..193; grade under it -18..-15.5)
BRIDGE = ("M_PipeBridgeN", -377.0, -375.0, 177.2, 200.5, -0.4, -1.6)   # lands on the museum slope (DEM -2.8 at v 200, 0.6 at 202)
# small rooftop box on the hall's west slope NNE of the SW penthouse (review 2 (5): returns 1.4-2.2 over a -0.4..-1.1 roof)
ROOFBOX_W = ("M_RoofBoxW", -432.0, -429.0, 180.0, 182.5, 2.0)

parent = bpy.data.collections[TOP]
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_BuffBrick": ((0.55, 0.47, 0.37, 1), 0.85, 0.0),     # weathered buff brick (soot-darkened in the obliques)
    "MAT_MetalRoof": ((0.46, 0.43, 0.38, 1), 0.6, 0.3),      # corrugated roofing, grey-tan
    "MAT_RoofMembrane": ((0.42, 0.42, 0.41, 1), 0.85, 0.0),
    "MAT_MetalPanel": ((0.55, 0.56, 0.56, 1), 0.45, 0.5),
    "MAT_Concrete": ((0.70, 0.69, 0.66, 1), 0.85, 0.0),       # the stack (light grey concrete)
    "MAT_SteelGalv": ((0.50, 0.51, 0.52, 1), 0.5, 0.7),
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


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    return ob


def box(name, u0, u1, v0, v1, top, base, mat, topmat=None):
    topmat = topmat or mat
    mats = [mat] + ([topmat] if topmat != mat else [])
    bm = bmesh.new()
    ring = [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]
    bot = [bm.verts.new((x, y, base)) for x, y in ring]
    tp = [bm.verts.new((x, y, top)) for x, y in ring]
    bm.faces.new(bot[::-1])
    bm.faces.new(tp).material_index = mats.index(topmat)
    for i in range(4):
        bm.faces.new((bot[i], bot[(i + 1) % 4], tp[(i + 1) % 4], tp[i]))
    return finish(name, bm, mats)


def gable(name, u0, u1, v0, v1, base, zf, ridge_v, mat, topmat):
    """prism along u: section v0 -> ridge_v -> v1 with top z = zf(v), walls down to base."""
    mats = [mat, topmat]
    bm = bmesh.new()
    sec = [(v0, base), (v1, base), (v1, zf(v1)), (ridge_v, zf(ridge_v)), (v0, zf(v0))]
    A = [bm.verts.new((*W(u0, v), z)) for v, z in sec]
    B = [bm.verts.new((*W(u1, v), z)) for v, z in sec]
    bm.faces.new(A)
    bm.faces.new(B[::-1])
    n = len(sec)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((A[i], A[j], B[j], B[i]))
        f.material_index = 1 if i in (2, 3) else 0
    return finish(name, bm, mats)


def cone(name, cx, cy, z0, z1, r0, r1, seg, mat):
    bm = bmesh.new()
    b = [bm.verts.new((cx + r0 * math.cos(2 * math.pi * k / seg), cy + r0 * math.sin(2 * math.pi * k / seg), z0))
         for k in range(seg)]
    t = [bm.verts.new((cx + r1 * math.cos(2 * math.pi * k / seg), cy + r1 * math.sin(2 * math.pi * k / seg), z1))
         for k in range(seg)]
    bm.faces.new(b[::-1])
    bm.faces.new(t)
    for k in range(seg):
        bm.faces.new((b[k], b[(k + 1) % seg], t[(k + 1) % seg], t[k]))
    return finish(name, bm, [mat])


built = []
# boiler house
built.append(gable("M_Hall", U_S, U_NOTCH, V_E, V_W, BASE, roof_z, V_RIDGE, "MAT_BuffBrick", "MAT_MetalRoof"))
built.append(gable("M_HallNotch", U_NOTCH, U_N, V_E, V_NOTCH, BASE,
                   lambda v: roof_z(v), V_RIDGE, "MAT_BuffBrick", "MAT_MetalRoof"))
mon_z = lambda v: MON_RIDGE - (MON_RIDGE - MON_EAVE) * abs(v - 0.5 * (MON_V0 + MON_V1)) / (0.5 * (MON_V1 - MON_V0))
built.append(gable("M_Monitor", MON_U0, MON_U1, MON_V0, MON_V1, roof_z(MON_V0) - 0.3, mon_z, 0.5 * (MON_V0 + MON_V1),
                   "MAT_MetalPanel", "MAT_MetalRoof"))
built.append(box("M_MonitorW", -396.0, -383.0, MON_V1 - 0.1, 178.3, 2.6, roof_z(178.3) - 0.3, "MAT_MetalPanel"))
built.append(box("M_RoofBoxSW", -435.0, -429.6, 177.0, 181.0, 1.3, roof_z(177.0) - 0.3, "MAT_MetalPanel",
                 "MAT_RoofMembrane"))
# north block + fans
built.append(box("M_NorthBlock", U_N - 0.2, NB_U1, NB_V0, NB_V1, NB_TOP, BASE, "MAT_BuffBrick", "MAT_RoofMembrane"))
u0, u1, v0, v1, top = FAN
built.append(box("M_FanDeck", u0, u1, v0, v1, top, NB_TOP - 0.1, "MAT_MetalPanel", "MAT_SteelGalv"))
# east annex
u0, u1, v0, v1, top = EB
built.append(box("M_EastBox", u0, u1, v0, v1, top, BASE, "MAT_BuffBrick", "MAT_RoofMembrane"))
u0, u1, v0, v1, top = EB_UP
built.append(box("M_EastBoxUpper", u0, u1, v0, v1, top, EB[4] - 0.1, "MAT_BuffBrick", "MAT_RoofMembrane"))
for name, u0, u1, v0, v1, top, base in LOW:
    built.append(box(name, u0, u1, v0, v1, top, base, "MAT_BuffBrick", "MAT_RoofMembrane"))
name, u0, u1, v0, v1, top, base = PIPE
built.append(box(name, u0, u1, v0, v1, top, base, "MAT_SteelGalv"))
name, u0, u1, v0, v1, top, base = BREECH
built.append(box(name, u0, u1, v0, v1, top, base, "MAT_MetalPanel"))
name, u0, u1, v0, v1, top, base = BRIDGE
built.append(box(name, u0, u1, v0, v1, top, base, "MAT_SteelGalv"))
name, u0, u1, v0, v1, top = ROOFBOX_W
built.append(box(name, u0, u1, v0, v1, top, roof_z(v1) - 0.3, "MAT_MetalPanel", "MAT_RoofMembrane"))
# west service structures
for name, u0, u1, v0, v1, top, base in WEST:
    built.append(box(name, u0, u1, v0, v1, top, base, "MAT_BuffBrick", "MAT_RoofMembrane"))
# stack
cx, cy = STACK_C
built.append(cone("M_Stack", cx, cy, BASE, STACK_MOUTH, stack_r(BASE), stack_r(STACK_MOUTH), 24, "MAT_Concrete"))
built.append(cone("M_StackGallery", cx, cy, GAL_Z0, GAL_Z1, GAL_R, GAL_R, 24, "MAT_SteelGalv"))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for ob in built:
    print("built", ob.name, ob["z_base"], ob["z_top"])
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst)[:1500] if worst else None)
    bpy.ops.wm.save_mainfile()
