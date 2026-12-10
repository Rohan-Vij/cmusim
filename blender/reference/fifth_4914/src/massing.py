# 4914 Fifth Avenue (OSM way/544174658) massing for CMU Sim.
# Re-runnable; rebuilds FIFTH_4914 > FIFTH_4914_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_4914.blend \
#       --python blender/reference/fifth_4914/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/fifth_4914/ref.json
# (src/probe.py writes src/_pts.npy; src/grid.py prints height grids in G; src/fit.py fits the roof planes and edges;
# src/walls.py histograms wall returns). NOTES.md has the tables.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +0.93 deg CCW from world (the OSM outline's long edges):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = east (toward Mudge), +v = north (toward Fifth Ave). Devonshire Rd is W (-u).
# Building: a 1920 two-storey dark red-brown brick Tudor Revival house on the SE corner of Fifth Ave and Devonshire Rd:
# a side-gabled main block (ridge along u, ~49 deg slate roof) with a big exterior end chimney on the W gable; a lower
# east section with a hipped E end; a through cross-gable (ridge along v) whose gables face N (projecting 0.85 m) and
# S; a second, smaller N wall gable W of it; a tall exterior chimney at the S gable; a one-storey W-gabled NW wing and
# a flat N porch roof.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "fifth_4914", "FIFTH_4914", "FIFTH_4914_MASSING"

TH = 0.93
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof planes (fit.py, iterative least squares on returns away from trees, med |res| 0.02-0.04 m):
#   main S slope   z = -251.357 + 1.1526 v (182 returns, 49.1 deg); main N slope z = 291.288 - 1.1658 v (207, 49.4 deg)
#     -> ridge v 234.06, z 18.41 (the ridge returns themselves sit at z 18.08 median: rounded ridge / 1 m cells)
#   east S slope   z = -254.019 + 1.1615 v (42);  east N slope z = 290.595 - 1.1692 v (66) -> ridge v 233.66, z 17.39
#   east hip       z =  211.739 - 1.1071 u (110, 47.9 deg) -> hip meets the ridge at u 175.55
#   S cross gable  W z = -170.695 + 1.0960 u (33), E z = 205.773 - 1.1031 u (50) -> ridge u 171.19, z 16.92
#   N cross gable  W z = -166.301 + 1.0687 u (29), E z = 212.716 - 1.1440 u (53) -> ridge u 171.29, z 16.76
#     (the same wing: one prism with ridge u 171.24, z 16.84, slopes +1.082 / -1.124)
#   N wall gable   W z = -164.864 + 1.0837 u (25), E z = 208.346 - 1.1455 u (20) -> ridge u 167.42, z 16.57
# Roof edges (outermost on-plane returns, 1st / 99th percentile):
#   main: S eave v 229.55-229.65, N eave v 238.42-238.47, W rake u 159.39-159.57; ridge returns u 160.0 .. 170.6
#   east: S eave v 229.75-229.78, N eave v 237.53-237.63, hip eave u 179.67-179.75; ridge returns to u 176.1
#   cross gable: ridge returns v 229.38 .. 239.03; N gable wall returns peak at v 238.80-238.95 (15+10 returns)
#   N wall gable: ridge returns to v 238.46 (flush with the main N eave)
# Walls (walls.py): main N wall returns peak at v 238.00-238.10 (16) -> overhang 0.45 m; the east N wall peaks at
#   v 237.20 (8) -> 0.40 m. The S and E walls are behind shrubs and trees: set with the same overhangs.
MAIN_WALL = (159.70, 170.60, 230.00, 238.00)
MAIN_EAVE_V = (229.55, 238.45)                 # fascia lines
MAIN_END_U = 159.45                            # W rake edge (0.25 m beyond the W gable wall)
MAIN_PLANES = ((1.1526, -251.357), (-1.1658, 291.288))
EAST_WALL = (170.60, 179.30, 230.15, 237.20)
EAST_EAVE_V, EAST_EAVE_U = (229.75, 237.60), 179.70
EAST_RIDGE_V, EAST_RIDGE_Z, EAST_HIP_U = 233.66, 17.39, 175.55
EAST_EAVE_Z = 12.80
X_WALL = (167.90, 174.45, 229.65, 238.85)       # through cross-wing walls (S face nearly flush, N face +0.85 m)
X_EAVE_U, X_END_V = (167.55, 174.79), (229.40, 239.05)
X_RIDGE_U, X_RIDGE_Z, X_EAVE_Z = 171.24, 16.84, 12.85
NG_FACE_V, NG_RIDGE_U, NG_RIDGE_Z = 238.40, 167.42, 16.57
NG_PLANES = ((1.0837, -164.864), (-1.1455, 208.346))
FASCIA_D = 0.20

# Chimneys (returns > 18.6 m):
#   W gable: 21 returns u 158.94-160.08, v 232.86-235.13, z 18.94-19.33 (exterior end chimney on the W gable, 0.75 m
#     proud of the wall; Street View Sep 2023: stepped shoulders lower down, a tall plain stack above the rake)
#   S: 12 returns u 168.15-169.05, v 229.50-230.57, z 18.83-19.16 (a tall stack at the W edge of the S cross gable)
STACKS = [
    ("M_Chimney_W", 158.95, 160.10, 232.85, 235.15, 19.25),
    ("M_Chimney_S", 168.15, 169.05, 229.50, 230.60, 19.16),
]

# NW wing: single returns (hard roof) u 156.8..160.6, v 237.9..241.3: ridge along u at v 239.6, z 12.15 (flat 12.0-12.2
# from u 157 to 159.5), N eave v 241.3 at z ~10.2, W gable at u 156.8 (Street View: a low brick gable left of the big
# W chimney gable). One storey plus attic.
# The raw-point check puts the E end at u ~160.0: returns at u 160.0-160.6 sit at z 10.2-10.7 (porch level).
NW_WALL = (156.95, 160.00, 238.00, 241.10)
NW_EAVE_V, NW_END_U, NW_RIDGE_V, NW_RIDGE_Z, NW_EAVE_Z = (237.90, 241.30), (156.80, 160.00), 239.60, 12.15, 10.30
# N porch: single (hard) returns z 9.8-10.8 at u 160.0..162.8, v 238.0..241.3 (z 9.8-10.0 next to the wall, 10.4-10.8
# further N): a low, nearly flat roof over the N entry. Slab top at the median, 10.45.
N_PORCH = (160.00, 162.80, MAIN_WALL[3], 241.30, 10.15, 10.45)

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int(round((x - X0) / C)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / C)), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(u0, u1, v0, v1, off=1.5):
    out = []
    for k in range(41):
        t = k / 40
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * t), (u1 + off, v0 + (v1 - v0) * t),
                       (u0 + (u1 - u0) * t, v0 - off), (u0 + (u1 - u0) * t, v1 + off)):
            out.append(dem_at(*G(u, v)))
    return out


_g = ring_ground(NW_WALL[0], EAST_WALL[1], MAIN_WALL[2], NW_WALL[3])
Z_GROUND_MIN, Z_GROUND_MAX = min(_g), max(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)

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
    "MAT_BrickRed": ((0.36, 0.17, 0.13, 1), 0.9, 0.0),        # walls, chimneys: dark red-brown brick (Street View 2023)
    "MAT_Slate": ((0.24, 0.25, 0.27, 1), 0.7, 0.0),           # all roof planes: dark grey slate
    "MAT_TrimDark": ((0.12, 0.10, 0.09, 1), 0.8, 0.0),        # fascias, rake boards, soffits: dark-painted wood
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
ROOF_MATS = ["MAT_Slate", "MAT_TrimDark", "MAT_BrickRed"]


def finish(name, bm, mats):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zs = [v.co.z for v in bm.verts]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def P(u, v, z):
    return (*G(u, v), z)


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mi=0):
    bm = bmesh.new()
    lo = [bm.verts.new(P(u, v, z0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    hi = [bm.verts.new(P(u, v, z1)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    bm.faces.new(hi).material_index = top_mi
    bm.faces.new(lo[::-1])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
    return finish(name, bm, mats)


def prism(name, section, axis, a0, a1, mats, mat_of_edge, cap_mi=0, cap_mi1=None):
    """Closed prism: `section` is a list of (s, z) across the ridge axis; extruded along `axis` ('u' or 'v') from a0 to
    a1. mat_of_edge[i] = material index of the side face from section[i] to section[i+1]; end caps take cap_mi (the a1
    cap takes cap_mi1 when given)."""
    bm = bmesh.new()

    def pt(s, z, a):
        return P(a, s, z) if axis == "u" else P(s, a, z)

    r0 = [bm.verts.new(pt(s, z, a0)) for s, z in section]
    r1 = [bm.verts.new(pt(s, z, a1)) for s, z in section]
    n = len(section)
    f = bm.faces.new(r0)
    f.material_index = cap_mi
    f = bm.faces.new(r1[::-1])
    f.material_index = cap_mi if cap_mi1 is None else cap_mi1
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
        f.material_index = mat_of_edge[i]
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, mats)


def gable_section(e0, e1, planes, ridge_s):
    """Cross-section of a gable roof with a fascia: soffit e0 -> soffit e1 -> fascia e1 -> ridge -> fascia e0."""
    (a0, b0), (a1, b1) = planes
    z0, z1 = a0 * e0 + b0, a1 * e1 + b1
    zr = a0 * ridge_s + b0
    return [(e0, z0 - FASCIA_D), (e1, z1 - FASCIA_D), (e1, z1), (ridge_s, zr), (e0, z0)], (z0, z1, zr)


def rake_section(e0, e1, planes, ridge_s):
    """One convex slab per slope for a rake overhang plate: the slope on top, FASCIA_D thick."""
    (a0, b0), (a1, b1) = planes
    z0, z1, zr = a0 * e0 + b0, a1 * e1 + b1, a0 * ridge_s + b0
    return [[(e0, z0), (ridge_s, zr), (ridge_s, zr - FASCIA_D), (e0, z0 - FASCIA_D)],
            [(ridge_s, zr), (e1, z1), (e1, z1 - FASCIA_D), (ridge_s, zr - FASCIA_D)]]


def gable_roof(name, sec_eave, sec_rake, axis, wall0, wall1, rake0, rake1, tags="SN"):
    """Solid roof between the two gable walls (brick end caps = the gable triangles) plus a thin rake plate out to
    each measured rake edge."""
    prism(name, sec_eave, axis, wall0, wall1, ROOF_MATS, [1, 1, 0, 0, 1], cap_mi=2)
    for tag, a0, a1 in (("0", rake0, wall0), ("1", wall1, rake1)):
        if a1 - a0 > 1e-3:
            for k, sec in enumerate(sec_rake):
                prism(f"{name}_Rake{tag}{tags[k]}", sec, axis, a0, a1, ROOF_MATS, [0, 1, 1, 1], cap_mi=1)


def planes_through(ridge_s, ridge_z, k0, k1):
    """planes (slope, intercept) through the ridge line with rise k0 (on the low-s side) and fall k1"""
    return ((k0, ridge_z - k0 * ridge_s), (-k1, ridge_z + k1 * ridge_s))


# ---- main block: brick walls to the soffit, slate gable roof with the ridge along u ----
MAIN_RIDGE_V = (MAIN_PLANES[1][1] - MAIN_PLANES[0][1]) / (MAIN_PLANES[0][0] - MAIN_PLANES[1][0])
sec, (zs, zn, zr) = gable_section(MAIN_EAVE_V[0], MAIN_EAVE_V[1], MAIN_PLANES, MAIN_RIDGE_V)
Z_MAIN_SOFFIT = min(zs, zn) - FASCIA_D
add_box("M_Main_Walls", *MAIN_WALL, Z_BASE, Z_MAIN_SOFFIT, ["MAT_BrickRed"])
# N wall gable span (see the N wall gable below): its W eave meets the main eave line at ng_e0; its E slope runs down
# into the cross-wing W slope and ends in the valley line at ng_e1 (export pass: was a vertical cut at u 167.85 that left
# a 3 m brick face standing E above the main and cross roofs; the measured valley is at u ~168.9-169.2)
X_PLANES = planes_through(X_RIDGE_U, X_RIDGE_Z, 1.082, 1.124)
NG_PL = planes_through(NG_RIDGE_U, NG_RIDGE_Z, NG_PLANES[0][0], -NG_PLANES[1][0])
ng_eave_z = MAIN_PLANES[1][0] * MAIN_EAVE_V[1] + MAIN_PLANES[1][1]
ng_e0 = (ng_eave_z - NG_PLANES[0][1]) / NG_PLANES[0][0]               # W eave where it meets the main eave line
ng_e1 = (NG_PL[1][1] - X_PLANES[0][1]) / (X_PLANES[0][0] - NG_PL[1][0])   # valley with the cross-wing W slope
# W end: rake plate to u 159.45; E end: plain brick gable stub above the lower east roof (no overhang).
# Review fix: the main N eave is broken over the N wall gable (u ng_e0..ng_e1), so the gable's brick rises from the wall
# instead of sitting behind the eave strip. There the roof stops at the wall line (v 237.98, just inside the gable's
# brick end cap at 238.00), its fascia face runs down to the gable roof's bottom (13.10) so no slit opens under it, and
# the cut ends of the full-eave pieces are capped in dark trim.
MAIN_RAKES = rake_section(MAIN_EAVE_V[0], MAIN_EAVE_V[1], MAIN_PLANES, MAIN_RIDGE_V)
prism("M_Main_Roof", sec, "u", MAIN_WALL[0], ng_e0, ROOF_MATS, [1, 1, 0, 0, 1], cap_mi=2, cap_mi1=1)
for k, s in enumerate(MAIN_RAKES):
    prism(f"M_Main_Roof_Rake0{'SN'[k]}", s, "u", MAIN_END_U, MAIN_WALL[0], ROOF_MATS, [0, 1, 1, 1], cap_mi=1)
NG_CUT_V = MAIN_WALL[3] - 0.02
_zc = MAIN_PLANES[1][0] * NG_CUT_V + MAIN_PLANES[1][1]
sec_ng = [(MAIN_EAVE_V[0], zs - FASCIA_D), (NG_CUT_V, ng_eave_z - FASCIA_D), (NG_CUT_V, _zc), (MAIN_RIDGE_V, zr),
          (MAIN_EAVE_V[0], zs)]
prism("M_Main_Roof_NG", sec_ng, "u", ng_e0, ng_e1, ROOF_MATS, [1, 1, 0, 0, 1], cap_mi=1)
prism("M_Main_Roof_E", sec, "u", ng_e1, MAIN_WALL[1], ROOF_MATS, [1, 1, 0, 0, 1], cap_mi=1, cap_mi1=2)
print("main eaves z", round(zs, 2), round(zn, 2), "ridge v", round(MAIN_RIDGE_V, 2), "z", round(zr, 2),
      "N eave break u", round(ng_e0, 2), round(ng_e1, 2), "cut z", round(_zc, 2))

# ---- east section: lower walls, gable roof with a hipped E end ----
add_box("M_East_Walls", *EAST_WALL, Z_BASE, EAST_EAVE_Z - FASCIA_D, ["MAT_BrickRed"])
bm = bmesh.new()
u0, u1, (v0, v1) = MAIN_WALL[1] - 0.6, EAST_EAVE_U, EAST_EAVE_V      # W end buried 0.6 m inside the main block
lo = [bm.verts.new(P(u, v, EAST_EAVE_Z - FASCIA_D)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
hi = [bm.verts.new(P(u, v, EAST_EAVE_Z)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
r0 = bm.verts.new(P(u0, EAST_RIDGE_V, EAST_RIDGE_Z))
r1 = bm.verts.new(P(EAST_HIP_U, EAST_RIDGE_V, EAST_RIDGE_Z))
bm.faces.new(lo[::-1]).material_index = 1
for i in range(4):
    j = (i + 1) % 4
    bm.faces.new([lo[i], lo[j], hi[j], hi[i]]).material_index = 1          # fascia band
bm.faces.new([hi[0], hi[1], r1, r0]).material_index = 0                    # S slope
bm.faces.new([hi[1], hi[2], r1]).material_index = 0                        # E hip
bm.faces.new([hi[2], hi[3], r0, r1]).material_index = 0                    # N slope
bm.faces.new([hi[3], hi[0], r0]).material_index = 2                        # W cap (buried)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
finish("M_East_Roof", bm, ROOF_MATS)

# ---- through cross-wing: N gable (projects 0.85 m) and S gable, ridge along v ----
add_box("M_Cross_Walls", *X_WALL, Z_BASE, X_EAVE_Z - FASCIA_D, ["MAT_BrickRed"])
sec, _ = gable_section(X_EAVE_U[0], X_EAVE_U[1], X_PLANES, X_RIDGE_U)
gable_roof("M_Cross_Roof", sec, rake_section(X_EAVE_U[0], X_EAVE_U[1], X_PLANES, X_RIDGE_U), "v",
           X_WALL[2], X_WALL[3], X_END_V[0], X_END_V[1], tags="WE")

# ---- N wall gable W of the cross-wing: brick gable flush with the main N wall, roof buried into the main N slope ----
# ng_eave_z, ng_e0, ng_e1: computed with the main roof above
back = (MAIN_PLANES[1][1] - (NG_RIDGE_Z + 0.3)) / -MAIN_PLANES[1][0]  # main N slope rises above the gable ridge
z_e1 = NG_PL[1][0] * ng_e1 + NG_PL[1][1]
sec = [(ng_e0, ng_eave_z - FASCIA_D), (ng_e1, ng_eave_z - FASCIA_D), (ng_e1, z_e1), (NG_RIDGE_U, NG_RIDGE_Z),
       (ng_e0, ng_eave_z)]
prism("M_NGable_Roof", sec, "v", back, MAIN_WALL[3], ROOF_MATS, [1, 2, 0, 0, 1], cap_mi=2)
for k, s in enumerate(rake_section(ng_e0, ng_e1, NG_PL, NG_RIDGE_U)):
    prism(f"M_NGable_Rake{'WE'[k]}", s, "v", MAIN_WALL[3], NG_FACE_V, ROOF_MATS, [0, 1, 1, 1], cap_mi=1)
print("N gable eaves u", round(ng_e0, 2), round(ng_e1, 2), "back v", round(back, 2))

# ---- NW wing: one storey + attic, W-facing gable, ridge along u ----
NW_PL = planes_through(NW_RIDGE_V, NW_RIDGE_Z, (NW_RIDGE_Z - NW_EAVE_Z) / (NW_RIDGE_V - NW_EAVE_V[0]),
                       (NW_RIDGE_Z - NW_EAVE_Z) / (NW_EAVE_V[1] - NW_RIDGE_V))
add_box("M_NWWing_Walls", *NW_WALL, Z_BASE, NW_EAVE_Z - FASCIA_D, ["MAT_BrickRed"])
sec, _ = gable_section(NW_EAVE_V[0], NW_EAVE_V[1], NW_PL, NW_RIDGE_V)
# review fix: an E rake pair (u 160.00-160.15) so the E gable over the N porch gets the same verge as the W end
NW_RAKE1_U = NW_END_U[1] + 0.15
gable_roof("M_NWWing_Roof", sec, rake_section(NW_EAVE_V[0], NW_EAVE_V[1], NW_PL, NW_RIDGE_V), "u",
           NW_WALL[0], NW_END_U[1], NW_END_U[0], NW_RAKE1_U)

# ---- N porch: flat roof slab (posts / walls are facade work) ----
add_box("M_NPorch", *N_PORCH, ["MAT_TrimDark", "MAT_Slate"], top_mi=1)

# ---- small shed dormer on the E hip: 15 returns 0.4-1.3 m above the hip plane at u 177.06-178.18, v 233.17-234.19,
# top falling from z 16.09 (u 177.06) to 15.75 (u 178.18), ~0.30 per m; Google top-down shows a small light-faced
# dormer here. Face at u 178.25, back buried in the hip / ridge. ----
DORMER_E = dict(face=178.25, back=176.30, v0=233.05, v1=234.30, z_face=15.72, slope=0.30)
d = DORMER_E
z_hip_face = EAST_EAVE_Z + (EAST_RIDGE_Z - EAST_EAVE_Z) * (EAST_EAVE_U - d["face"]) / (EAST_EAVE_U - EAST_HIP_U)
sec = [(d["face"], z_hip_face - 0.25), (d["back"], z_hip_face - 0.25),
       (d["back"], d["z_face"] + d["slope"] * (d["face"] - d["back"])), (d["face"], d["z_face"])]
prism("M_Dormer_E", sec, "v", d["v0"], d["v1"], ROOF_MATS, [1, 0, 0, 1], cap_mi=0)
# prism() with axis 'v' takes (s, z) = (u, z): faces bottom, back, roof, front; front = dormer face (trim colour), the
# cheeks (end caps) are slate

# ---- chimneys: from the ground (exterior stacks) through the roof ----
for name, a0, a1, b0, b1, z1 in STACKS:
    add_box(name, a0, a1, b0, b1, Z_BASE, z1, ["MAT_BrickRed"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(Z_GROUND_MIN, 2), "..", round(Z_GROUND_MAX, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
