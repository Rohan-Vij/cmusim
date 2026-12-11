# 99 Gladstone Road (OSM way/27643470, CMU-owned; 1938, two storeys, red brick) massing for CMU Sim. Re-runnable;
# rebuilds GLADSTONE_99 > GLADSTONE_99_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/gladstone_99.blend \
#       --python blender/reference/gladstone_99/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/gladstone_99/ref.json
# (src/prof.py writes src/_pts.npy; src/gmap.py prints stat maps in grid G, src/demmap.py the bare earth, src/edges.py
# strip extents, src/fit.py the roof planes, src/above.py returns above the roof = chimneys; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (654.745, -379.095) (the OSM S corner), rotated TH = 28.87 deg (the OSM street
#       wall bearing; the lidar eave lines are straight in G to +-0.1 m). u = dx cos + dy sin (+u = NE, along Gladstone Rd),
#       v = -dx sin + dy cos (+v = NW, away from the street). The street front is the SE face (v = -0.50).
#   Heights are absolute Z (this house sits on a slope: bare earth 36.0 at the front, 33.0-34.5 at the back).
# Building: a compact two-storey brick house (Street View Jul 2011 / May 2012: red-brown running-bond brick, white
#   1-over-1 sash windows, a small gabled hood with "99" over the front door) under a low HIPPED roof (asphalt shingles,
#   22 deg), with an exterior brick chimney on the SW end and a second chimney on the ridge right of centre. A rear (NW)
#   wing under its own hip runs back from the W half; a flat porch roof beyond it and a low roofed rear porch/addition
#   in the NE re-entrant corner. The ground falls ~2.5 m from the front to the back (walk-out rear).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "gladstone_99", "GLADSTONE_99", "GLADSTONE_99_MASSING"

OX, OY, TH = 654.745, -379.095, 28.87
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ---------------- measured lines (grid G, absolute Z) ----------------
# Main roof planes (fit.py, lstsq, |res| < 0.15 iterated):
#   SE (street) slope z = 40.759 + 0.0026 u + 0.4137 v   (456 returns, median |res| 0.017; 22.5 deg)
#   NW (back)   slope z = 42.954 - 0.0043 u - 0.4130 v   (396 returns, median |res| 0.023)
#   SW hip           z = 40.830 + 0.3536 u + 0.0156 v   (173 returns, median |res| 0.019; 19.5 deg)
#   NE hip: under tree canopy; 6 sub-canopy roof returns at u 13.2..14.4 (z 41.22 .. 40.72) give slope 0.456 and an eave
#     edge at u 14.85 (fit in NOTES.md).
#   -> ridge v 2.60, Z 41.85 (u 2.92 .. 11.82); eave Z 40.47 on all four sides.
# Roof edges (plane-member extents, edges.py): SE v -0.70 (min v -0.76..-0.53 per strip), NW v 6.01 (back plane at
#   40.47; members reach v 5.9-6.0), SW u -0.98 (hip plane at 40.47; min u -0.95), NE u 14.85.
# Walls (wall-face returns below the eave, z 36.3-40.2): SE v -0.50 (48 returns, v -0.61..-0.26, median -0.50),
#   SW u -0.64 (returns u -0.68..-0.61 outside the chimney), NE u 14.60 (4 returns u 14.58-14.70 at z 35.5-37.7).
#   NW wall: no returns (canopy); set one 0.25 m overhang inside the eave = 5.76.
EAVE_Z, RIDGE_Z = 40.47, 41.85
R_SW, R_NE, R_SE, R_NW = -0.98, 14.85, -0.70, 6.01          # main roof edges
RIDGE_V, RIDGE_U0, RIDGE_U1 = 2.60, 2.92, 11.82
W_SW, W_NE, W_SE, W_NW = -0.64, 14.60, -0.50, 5.76          # main walls
SOFFIT_T = 0.20                                             # eave slab thickness below EAVE_Z at the roof edge

# Rear (NW) wing under its own hip (fit.py, points above the main back slope, |res| < 0.1 iterated):
#   SW slope z = 40.960 + 0.3765 u - 0.0205 v (47 returns, median |res| 0.017; it continues the main SW hip line, so the
#     wing's SW wall is flush with the main SW wall)
#   NE slope z = 42.444 - 0.3820 u - 0.0222 v (58 returns, median |res| 0.017; members reach u 4.69)
#   NW hip   z = 43.310 - 0.3340 v            (53 returns, median |res| 0.022; members reach v 8.28, edge returns 8.2-8.4)
#   -> ridge along v at u 1.94, Z 41.59 (falls 0.02 m/m, ignored); eave Z 40.50 at the NE (4.72) and NW (8.35) edges.
#   The ridge meets the main back slope at v 3.30 and the NW hip at v 5.09.
#   Walls one 0.25 m overhang inside: NE 4.47, NW 8.10.
WING_EAVE = 40.50
WR_SW, WR_NE, WR_NW, WING_RIDGE_U, WING_RIDGE_Z = R_SW, 4.72, 8.35, 1.94, 41.59
WING_RIDGE_V1 = WR_NW - (WING_RIDGE_Z - WING_EAVE) / 0.334
WW_NE, WW_NW = 4.47, 8.10
# Flat roof NW of the wing (fit.py 'flat NW': z = 38.2, 28 returns, median |res| 0.04, u 0.69..3.90, v 8.53..9.49):
#   a porch roof / deck over the walk-out rear. Modelled as a slab (what is under it is not visible: canopy).
FP_U0, FP_U1, FP_V0, FP_V1, FP_TOP, FP_T = 0.45, 4.05, WW_NW, 9.60, 38.25, 0.30
# Rear porch / addition in the NE re-entrant corner (fit.py 'rear low': z = 37.772 + 0.1535 u + 0.0284 v, 75 returns,
#   median |res| 0.06, u 5.49..11.05, v 6.21..8.57; under 44-46 m canopy). One storey above the falling rear grade,
#   roof rising toward NE (38.8 -> 39.7). OSM's back wall (v 7.04) includes it. Enclosure unknown (see NOTES.md).
RP_U0, RP_U1, RP_V0, RP_V1 = WW_NE, 11.25, W_NW, 8.65


def rp_z(u, v):
    return 37.772 + 0.1535 * u + 0.0284 * v


# Chimneys (above.py: returns 0.3..3.5 m above the roof):
#   SW: exterior chimney on the SW end wall, 31 returns u -1.07..-0.31, v 1.92..3.52, top p50 42.62 / p90 42.71.
#       Street View (from the SW) shows it rising through the hip at the centre of the SW end.
#   C: on the ridge right of centre, 20 returns u 8.60..9.37, v 1.80..2.72, z 42.15-42.79 (p75 42.71).
CHIMNEYS = [
    ("M_Chimney_SW", -1.12, -0.40, 1.95, 3.45, 42.68, "ground"),
    ("M_Chimney_C", 8.55, 9.45, 1.75, 2.75, 42.72, "roof"),
]

# Annex way/544174033 (26 m2, same parcel, ~12 m NW of the house down the slope; OSM outline in G u 16.94..21.86,
#   v 18.60..23.89, already square to G). Entirely under 44-46 m canopy, invisible in Google 3D and Street View.
#   Inside its outline there is no return below Z 28.85 (bare earth 25.2-27.3 there), while the 1.5 m around it has
#   shrub returns at 26.2-28; something opaque at ~28.8 is consistent. Modelled as a plain flat-roofed outbuilding
#   (shed / garage) with top Z 28.80. Low confidence (NOTES.md).
ANNEX = (16.94, 21.86, 18.60, 23.89, 28.80)

# Not modelled: the front door hood / stoop / steps, the paved front patio, the flat 'deck' at Z 35.0 (u 1.2..3.7,
#   v 10.6..11.7; 1.6-2.4 m above grade: a parked car roof or a low deck), the trees.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


def ring_min(u0, u1, v0, v1, off=0.8):
    """lowest bare-earth cell along a ring `off` outside a G rectangle"""
    zs = []
    for t in range(21):
        f = t / 20
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * f), (u1 + off, v0 + (v1 - v0) * f),
                       (u0 + (u1 - u0) * f, v0 - off), (u0 + (u1 - u0) * f, v1 + off)):
            zs.append(dem_at(*G(u, v)))
    return min(zs), max(zs)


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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),          # red-brown running-bond brick (Street View 2011)
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.9, 0.0),       # brown-grey asphalt shingles
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.9, 0.0),  # flat / low porch roofs (not visible; assumed)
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


def finish(name, bm, mats, mat_fn=None):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if mat_fn:
        for f in bm.faces:
            f.material_index = mat_fn(f)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2), len(me.polygons)))
    return ob


def hull(name, pts, mats, mat_fn=None):
    """closed convex solid of grid points [(u, v, z), ...]"""
    bm = bmesh.new()
    for u, v, z in pts:
        bm.verts.new((*G(u, v), z))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    # merge coplanar triangles back into quads / n-gons
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    return finish(name, bm, mats, mat_fn)


def box(name, u0, u1, v0, v1, z0, z1, mats, mat_fn=None):
    return hull(name, [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)], mats, mat_fn)


def sloped(f):
    n = f.normal
    return 1 if 0.2 < n.z < 0.999 else 0


def up_face(f):
    return 1 if f.normal.z > 0.5 else 0


# ---- main block: brick walls from below grade to the eave, hipped roof solid over the eave edges ----
g_lo, g_hi = ring_min(W_SW, W_NE, W_SE, W_NW)
Z_BASE = round(g_lo - 0.3, 2)
box("M_Main", W_SW, W_NE, W_SE, W_NW, Z_BASE, EAVE_Z, ["MAT_BrickRed"])
z_s = EAVE_Z - SOFFIT_T
hull("M_RoofMain", [(R_SW, R_SE, z_s), (R_NE, R_SE, z_s), (R_NE, R_NW, z_s), (R_SW, R_NW, z_s),
                    (R_SW, R_SE, EAVE_Z), (R_NE, R_SE, EAVE_Z), (R_NE, R_NW, EAVE_Z), (R_SW, R_NW, EAVE_Z),
                    (RIDGE_U0, RIDGE_V, RIDGE_Z), (RIDGE_U1, RIDGE_V, RIDGE_Z)],
     ["MAT_BrickRed", "MAT_RoofShingle"], mat_fn=lambda f: 1 if f.normal.z > 0.2 else 0)

# ---- rear wing: walls (S end buried in the main block), hip roof whose S gable end is buried under the main roof ----
wg_lo, _ = ring_min(W_SW, WW_NE, W_NW, WW_NW)
WING_BASE = round(min(wg_lo, g_lo) - 0.3, 2)
box("M_Wing", W_SW, WW_NE, 2.6, WW_NW, WING_BASE, EAVE_Z, ["MAT_BrickRed"])
V_IN = 3.0          # S end of the wing roof: inside the main roof (main back slope is 41.71 there, wing ridge 41.59)
zw_s = WING_EAVE - SOFFIT_T
hull("M_RoofWing", [(WR_SW, V_IN, zw_s), (WR_NE, V_IN, zw_s), (WR_NE, WR_NW, zw_s), (WR_SW, WR_NW, zw_s),
                    (WR_SW, V_IN, WING_EAVE), (WR_NE, V_IN, WING_EAVE), (WR_NE, WR_NW, WING_EAVE),
                    (WR_SW, WR_NW, WING_EAVE),
                    (WING_RIDGE_U, V_IN, WING_RIDGE_Z), (WING_RIDGE_U, WING_RIDGE_V1, WING_RIDGE_Z)],
     ["MAT_BrickRed", "MAT_RoofShingle"], mat_fn=lambda f: 1 if f.normal.z > 0.2 else 0)

# ---- flat porch roof NW of the wing (slab) ----
box("M_PorchRoofNW", FP_U0, FP_U1, FP_V0 - 0.05, FP_V1, FP_TOP - FP_T, FP_TOP, ["MAT_RoofMembraneDark"])

# ---- rear porch / addition in the NE corner: walls to its sloping roof ----
rp_lo, _ = ring_min(RP_U0, RP_U1, RP_V0, RP_V1)
RP_BASE = round(rp_lo - 0.3, 2)
hull("M_RearPorch", [(u, v, z) for u in (RP_U0, RP_U1) for v in (RP_V0 - 0.05, RP_V1)
                     for z in (RP_BASE, rp_z(u, v))],
     ["MAT_BrickRed", "MAT_RoofMembraneDark"], mat_fn=lambda f: 1 if f.normal.z > 0.5 else 0)


# ---- chimneys ----
def main_roof_z(u, v):
    return min(40.759 + 0.0026 * u + 0.4137 * v, 42.954 - 0.0043 * u - 0.4130 * v, 40.830 + 0.3536 * u,
               EAVE_Z + 0.456 * (R_NE - u))


for nm, u0, u1, v0, v1, top, foot in CHIMNEYS:
    if foot == "ground":
        cg, _ = ring_min(u0, u1, v0, v1, off=0.5)
        bot = round(cg - 0.3, 2)
    else:
        bot = min(main_roof_z(u, v) for u in (u0, u1) for v in (v0, v1)) - 0.3
    box(nm, u0, u1, v0, v1, bot, top, ["MAT_BrickRed"])

# ---- annex way/544174033 ----
au0, au1, av0, av1, atop = ANNEX
an_lo, an_hi = ring_min(au0, au1, av0, av1, off=0.5)
ANNEX_BASE = round(an_lo - 0.3, 2)
box("M_Annex", au0, au1, av0, av1, ANNEX_BASE, atop, ["MAT_BrickRed", "MAT_RoofMembraneDark"], mat_fn=up_face)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("GROUND main", round(g_lo, 2), round(g_hi, 2), "Z_BASE", Z_BASE, "WING_BASE", WING_BASE, "RP_BASE", RP_BASE,
      "ANNEX ground", round(an_lo, 2), round(an_hi, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
