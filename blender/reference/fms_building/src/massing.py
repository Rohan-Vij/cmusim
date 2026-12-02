"""Facilities Management Services Building massing (PASS 1). Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fms_building.blend \
        --python blender/reference/fms_building/src/massing.py

Rebuilds FMS_BUILDING > FMS_BUILDING_MASSING and saves the .blend.

One plan frame, G = TH -15.5 deg (every OSM edge is within 1 deg of it):
  u runs ESE (along the south front), v runs NNE (along Hamerschlag Dr / the walkway).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)

All numbers are from the 2024 USGS 3DEP lidar in ref.json (src/fit.py plane / level / edge fits, src/probe.py grids).
The site is a hillside: Hamerschlag Dr on the west is at z -14, the plaza / service lane on the east at -4.5, the
service yard to the south at -12.  The building's main roof IS the plaza (lidar classifies it as ground, z -4.45).

  M_Main        2-storey body under the roof plaza, west face on Hamerschlag Dr.  West wall u -55.0 (plaza parapet
                line) runs north to the CIC (v -168.8: the lidar parapet continues past OSM's -173.9); otherwise the
                OSM outline on the north (buried), east wall u -22.0 (lane), south v -194.75.  Top -4.40.
  M_ParapetW    1.0 m plaza parapet on the west wall, top -3.40, v -194.75..-168.8.
  M_CoolerNW    free-standing cooling unit on Hamerschlag Dr by the NW corner (outside OSM): u -64.6..-56.3 x
                v -181.2..-175.0, corners chamfered 1.2, top -5.90.
  M_Tower       cooling-tower tower at the SW corner: u -60.45..-45.3 x v -207.5..-194.75, corners chamfered 1.5.
                Deck (inside the screen) z 2.20.
  M_TowerScreen 0.8 m screen / parapet ring on the tower, top 5.30.
  M_CoolingUnit cooling-tower unit on the deck: u -58.8..-47.6 x v -205.9..-198.0, top 8.00 (deck 7.4, fan rims 8.5).
  M_ShopS/N     green standing-seam high bay south of the plaza: u -45.3..-22.0; asymmetric gable along u,
                ridge v -196.4 z 0.82, north eave v -194.55 z 0.0, south eave v -210.65 z -6.29 (slope 0.499).
                NE corner clipped: east wall u -26.7 down to v -198.3, diagonal to (u -22.0, v -203.5).
  M_EastWing    long green-roofed wing on the lane: u -13.9..-3.4 x v -229.0..-182.3; gable along v,
                ridge u -8.64 z 4.12, slope 0.53 (eaves 1.33).
  M_EastAisle   east aisle under the continued east slope: u -3.4..1.1 x v -222.5..-182.3 (eave -1.04), with a bay
                to u 2.6 at v -201.0..-193.5.
  M_EastCross   cross gable over the south part of the wing: v -220.0..-209.2 x u -13.9..3.2, ridge v -214.6 z 4.12.
  M_PorchSE     low porch roof in the SE corner: u -3.4..1.0 x v -225.0..-222.5, 0.2 falling to -0.75 southward.
  M_Loggia      flat roof-walk along the wing's west side over the lane: u -18.35..-13.9 x v -229.0..-182.3, top -0.19.
  M_LoggiaN     its north stub: u -18.35..-15.0 x v -182.3..-176.0, top 1.06.
  M_StairN      small gabled head house at the north end of the wing: u -15.0..-13.0 x v -182.3..-176.0,
                ridge along u at v -178.0 z 4.55.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/fms_building/ref.json"
SLUG_COLL = "FMS_BUILDING"

TH = -15.5
C, S = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def w(u, v):
    return (u * C - v * S, u * S + v * C)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def chamfer_rect(u0, u1, v0, v1, k):
    return [(u0 + k, v0), (u1 - k, v0), (u1, v0 + k), (u1, v1 - k), (u1 - k, v1), (u0 + k, v1), (u0, v1 - k), (u0, v0 + k)]


# ---------------------------------------------------------------------------------------------
# Lidar numbers (see the docstring)
Z_PLAZA = -4.40
Z_PARAPET = -3.40
MAIN = [(-55.0, -168.8), (-46.3, -168.8), (-46.3, -173.9), (-46.4, -183.8), (-25.5, -180.2), (-22.0, -180.2), (-22.0, -194.75),
        (-55.0, -194.75)]
T_U0, T_U1, T_V0, T_V1, T_K = -60.45, -45.3, -207.5, -194.75, 1.5
Z_TDECK, Z_TSCREEN, Z_UNIT = 2.20, 5.30, 8.00
# review fix 4: the screen is an open steel frame (facades.py); the closed massing ring is a 0.9 m upstand only
Z_TUPSTAND = 3.10
# review fix 11: the unit's deck between the fan rims is at 7.45 (lidar); the rims (facades.py) run 7.45..8.55
Z_UNIT_TOP = 7.45
SCREEN_T = 0.8

MATS = {
    "MAT_BuffBrick": ((0.78, 0.68, 0.53, 1), 0.85, 0.0),     # tan masonry / stucco (Google 3D), shared name with Newell-Simon
    "MAT_CopperRoof": ((0.30, 0.55, 0.47, 1), 0.45, 0.5),    # green standing-seam metal roofs (same as Newell-Simon)
    "MAT_Paving": ((0.62, 0.60, 0.56, 1), 0.9, 0.0),         # roof plaza / walkway surfaces
    "MAT_Concrete": ((0.70, 0.69, 0.66, 1), 0.9, 0.0),       # copings, tower deck
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # cooling-tower unit
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(poly_uv, buf=1.5):
    us, vs = [p[0] for p in poly_uv], [p[1] for p in poly_uv]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 16):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 16):
            x, y = w(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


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

for n, (col, rough, metal) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal


def finish(name, bm, wall_mat, roof_mat):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY",
                          ngon_method="BEAUTY")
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


def prism(name, poly_uv, z_top, z_bot, wall_mat, roof_mat):
    """Closed prism over a simple polygon given in (u, v).  z_top is a number or a planar function (u, v) -> z."""
    zt = z_top if callable(z_top) else (lambda u, v: z_top)
    uv = list(poly_uv)
    pts = [w(u, v) for u, v in uv]
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area < 0:
        pts.reverse()
        uv.reverse()
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z_bot)) for x, y in pts]
    top = [bm.verts.new((x, y, zt(u, v))) for (x, y), (u, v) in zip(pts, uv)]
    n = len(pts)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    return finish(name, bm, wall_mat, roof_mat)


def ring(name, outer_uv, inner_uv, z_bot, z_top, wall_mat, roof_mat):
    """Closed wall ring between two concentric polygons with the same vertex count (u, v)."""
    o = [w(u, v) for u, v in outer_uv]
    i_ = [w(u, v) for u, v in inner_uv]
    n = len(o)
    bm = bmesh.new()
    ob_, ot = [bm.verts.new((x, y, z_bot)) for x, y in o], [bm.verts.new((x, y, z_top)) for x, y in o]
    ib, it = [bm.verts.new((x, y, z_bot)) for x, y in i_], [bm.verts.new((x, y, z_top)) for x, y in i_]
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((ob_[k], ob_[m], ot[m], ot[k]))
        bm.faces.new((ib[m], ib[k], it[k], it[m]))
        bm.faces.new((ot[k], ot[m], it[m], it[k]))
        bm.faces.new((ob_[m], ob_[k], ib[k], ib[m]))
    return finish(name, bm, wall_mat, roof_mat)


def gable(name, axis, a0, ze0, ar, zr, a1, ze1, l0, l1, z_bot, wall_mat, roof_mat):
    """Closed gabled volume: cross-section in (across, z) extruded along the other axis.

    axis "v": the ridge runs along v (across = u); axis "u": the ridge runs along u (across = v)."""
    prof = [(a0, z_bot), (a1, z_bot), (a1, ze1), (ar, zr), (a0, ze0)]

    def P(a, l, z):
        return (*(w(a, l) if axis == "v" else w(l, a)), z)

    bm = bmesh.new()
    e0 = [bm.verts.new(P(a, l0, z)) for a, z in prof]
    e1 = [bm.verts.new(P(a, l1, z)) for a, z in prof]
    bm.faces.new(e0)
    bm.faces.new(list(reversed(e1)))
    n = len(prof)
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((e0[k], e1[k], e1[m], e0[m]))
    return finish(name, bm, wall_mat, roof_mat)


def zline(z_r, slope, d):
    return z_r - slope * d


built = []
gm = ground_min(MAIN) - 1.0
built.append(prism("M_Main", MAIN, Z_PLAZA, gm, "MAT_BuffBrick", "MAT_Paving"))
built.append(prism("M_ParapetW", rect(-55.0, -54.0, -194.75, -168.8), Z_PARAPET, Z_PLAZA - 0.3, "MAT_BuffBrick",
                   "MAT_Concrete"))
# review fix 3: the plaza rises toward the CIC in its NW corner. Plane fit to the DEM over u -52.5..-46.5,
# v -177..-169 (median |r| 0.13): z = 14.507 + 0.130 u + 0.070 v (-4.40 near (-50, -177), -3.40 at the NE corner).
# A separate prism; where the plane is below the -4.40 paving it is hidden inside M_Main (the union reads as max).
# Edges kept 5-10 cm inside M_Main's N / E faces so the side faces are not coplanar.  The parapet stays at -3.40
# (lidar -3.3..-3.4 all the way to v -169).
Z_PNW = lambda u, v: 14.507 + 0.130 * u + 0.070 * v  # noqa: E731
built.append(prism("M_PlazaNW", rect(-54.5, -46.4, -177.0, -168.85), Z_PNW, Z_PLAZA - 1.0, "MAT_BuffBrick",
                   "MAT_Paving"))

t_out = chamfer_rect(T_U0, T_U1, T_V0, T_V1, T_K)
t_in = chamfer_rect(T_U0 + SCREEN_T, T_U1 - SCREEN_T, T_V0 + SCREEN_T, T_V1 - SCREEN_T, T_K - SCREEN_T * 0.414)
built.append(prism("M_Tower", t_out, Z_TDECK, ground_min(t_out) - 1.0, "MAT_BuffBrick", "MAT_Concrete"))
built.append(ring("M_TowerScreen", t_out, t_in, Z_TDECK - 0.3, Z_TUPSTAND, "MAT_BuffBrick", "MAT_Concrete"))
# Free-standing cooling unit on a pad by the NW corner, on Hamerschlag Dr (outside OSM; lidar top -5.9).
cl = chamfer_rect(-64.6, -56.3, -181.2, -175.0, 1.2)
built.append(prism("M_CoolerNW", cl, -5.90, ground_min(cl) - 1.0, "MAT_MetalPanel", "MAT_MetalPanel"))
built.append(prism("M_CoolingUnit", rect(-58.8, -47.6, -205.9, -198.0), Z_UNIT_TOP, Z_TDECK - 0.3, "MAT_MetalPanel",
                   "MAT_MetalPanel"))

# Shop high bay: asymmetric gable, ridge along u, built as two planar-topped prisms that meet at the ridge.
# South slope = lidar plane z = 98.846 + 0.4991 v; the NE corner is clipped on a diagonal (lidar edge fit).
SH_VS, SH_VR, SH_VN = -210.65, -196.4, -194.55
zsh = lambda u, v: 98.846 + 0.4991 * v  # noqa: E731
Z_SHR = zsh(0, SH_VR)
zshn = lambda u, v: Z_SHR * (v - SH_VN) / (SH_VR - SH_VN)  # noqa: E731  (0.0 at the north eave)
SH_S = [(-45.3, SH_VS), (-22.0, SH_VS), (-22.0, -203.5), (-26.7, -198.3), (-26.7, SH_VR), (-45.3, SH_VR)]
SH_N = rect(-45.3, -26.7, SH_VR, SH_VN)
z_sh = ground_min(SH_S) - 1.0
built.append(prism("M_ShopS", SH_S, zsh, z_sh, "MAT_BuffBrick", "MAT_CopperRoof"))
built.append(prism("M_ShopN", SH_N, zshn, Z_PLAZA - 0.3, "MAT_BuffBrick", "MAT_CopperRoof"))

# East wing: symmetric gable along v (u -13.9..-3.4), plus an east aisle under the continued east slope
# (u -3.4..1.1, with a bay to u 2.6), a cross gable and a low SE porch roof.
EW_U0, EW_UR, EW_UE, EW_ZR, EW_K = -13.9, -8.64, -3.4, 4.12, 0.53
EW_V0, EW_V1 = -229.0, -182.3
ew_poly = rect(EW_U0, EW_UE, EW_V0, EW_V1)
z_ew = min(ground_min(rect(EW_U0, 2.6, EW_V0, EW_V1)) - 1.0, -11.5)   # below the yard-road passage floor (fix 1)
built.append(gable("M_EastWing", "v", EW_U0, zline(EW_ZR, EW_K, EW_UR - EW_U0), EW_UR, EW_ZR,
                   EW_UE, zline(EW_ZR, EW_K, EW_UE - EW_UR), EW_V0, EW_V1, z_ew, "MAT_BuffBrick", "MAT_CopperRoof"))
AISLE = [(EW_UE, EW_V1), (1.1, EW_V1), (1.1, -193.5), (2.6, -193.5), (2.6, -201.0), (1.1, -201.0), (1.1, -222.5),
         (EW_UE, -222.5)]
built.append(prism("M_EastAisle", AISLE, lambda u, v: EW_ZR - EW_K * (u - EW_UR), z_ew, "MAT_BuffBrick",
                   "MAT_CopperRoof"))
CR_V0, CR_VR, CR_V1 = -220.0, -214.6, -209.2
built.append(gable("M_EastCross", "u", CR_V0, zline(EW_ZR, 0.5, CR_VR - CR_V0), CR_VR, EW_ZR,
                   CR_V1, zline(EW_ZR, 0.5, CR_V1 - CR_VR), EW_U0, 3.2, z_ew, "MAT_BuffBrick", "MAT_CopperRoof"))
built.append(prism("M_PorchSE", rect(EW_UE, 1.0, -225.0, -222.5), lambda u, v: 0.2 + 0.38 * (v + 222.5), z_ew,
                   "MAT_BuffBrick", "MAT_CopperRoof"))

lg_poly = rect(-18.35, EW_U0, EW_V0, EW_V1)
built.append(prism("M_Loggia", lg_poly, -0.19, min(ground_min(lg_poly, 0.5) - 1.0, -12.0), "MAT_BuffBrick", "MAT_Paving"))
ln_poly = rect(-18.35, -15.0, EW_V1, -176.0)
built.append(prism("M_LoggiaN", ln_poly, 1.06, ground_min(ln_poly, 0.5) - 1.0, "MAT_BuffBrick", "MAT_Paving"))
# review fix 6: the walk's N stub carries on as a bridge deck to the CIC: lidar 1.04-1.09 (17-27 returns per cell,
# spread < 0.2) over u -18.2..-14.3, v -176..-169, with 1.1 m rails on both edges, 4.3 m over the forecourt
# (DEM -3.25).  Modelled as a slab open beneath (the forecourt may pass under it).
built.append(prism("M_LoggiaBridge", rect(-18.35, -14.2, -176.0, -169.0), 1.06, 0.30, "MAT_BuffBrick", "MAT_Paving"))
# review fix 1: the service lane carries on south of the shop as a deck on a retaining wall over the yard
# (lidar: flat -4.42..-4.48 at u -21..-19, W parapet -3.3 at u -22..-21, v -228..-209; DEM trench -6..-10 under it).
# Solid to the ground except for the yard road passage that facades.py cuts through it (v -217.4..-211.8).
LANE = rect(-21.6, -18.35, -227.5, -208.6)
built.append(prism("M_LaneDeck", LANE, -4.42, ground_min(LANE, 0.5) - 1.0, "MAT_BuffBrick", "MAT_Paving"))
built.append(gable("M_StairN", "u", -176.0, 3.55, -178.0, 4.55, EW_V1, zline(4.55, 0.5, -178.0 - EW_V1),
                   -15.0, -13.0, ground_min(rect(-15.0, -13.0, EW_V1, -176.0), 0.5) - 1.0, "MAT_BuffBrick",
                   "MAT_CopperRoof"))

tris = 0
for ob in built:
    t = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris += t
    zs = [v.co.z for v in ob.data.vertices]
    print("  %-14s z %7.2f .. %6.2f  tris %d" % (ob.name, min(zs), max(zs), t))
print("massing objects", len(built), "triangles", tris)
bpy.ops.wm.save_mainfile()
