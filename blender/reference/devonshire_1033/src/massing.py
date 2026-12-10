# 1033 Devonshire Road (OSM way/544174651) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1033 > DEVONSHIRE_1033_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1033.blend \
#       --python blender/reference/devonshire_1033/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1033/ref.json
# (src/probe.py writes src/_pts.npy; src/grid.py prints height grids in G; src/fit.py fits the roof planes and edges;
# src/ends.py and src/stacks.py find the gable ends, chimneys, the wing dormer and the rear canopy). NOTES.md has the tables.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +0.9 deg CCW from world (the OSM outline's long edges):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = east (away from Devonshire Rd: the street front faces -u), +v = north (toward 1021 Devonshire).
# Building: a 1939 red-brick Colonial Revival house: a two-storey side-gabled main block on the street (40 deg roof,
# ridge along v, exterior end chimneys on both gables), a wide low-pitched (22 deg) rear cross gable rising to the main
# ridge, a one-and-a-half-storey rear wing (E-W gable, one gable dormer on its S slope), a one-storey lean-to on the SE
# and a small lean-to entry canopy in the NE corner between the main block and the wing.
# NOTE: the OSM outline puts the rear wing ~2.5 m too far north (y 141.3..149.8); the lidar has it at v 136.75..144.25
# (world y ~139.4..146.9) with the lean-to south of it. The model follows the lidar.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1033", "DEVONSHIRE_1033", "DEVONSHIRE_1033_MASSING"

TH = 0.9
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof planes (fit.py, iterative least squares, med |res| 0.01-0.03 m):
#   main W slope  z = -120.533 + 0.8339 u  (371 returns, 39.8 deg)
#   main E slope  z =  154.360 - 0.8145 u  (150 returns N of the cross gable, 39.2 deg; 60 returns S of it agree:
#                                             156.469 - 0.8266 u, ridge 166.82 / 18.57)
#     -> ridge u 166.77 at z 18.53
#   cross gable S slope z = -35.501 + 0.3903 v (62), N slope z = 76.235 - 0.4169 v (93) -> ridge v 138.43, z 18.53
#     (its ridge runs level along u: z = 19.897 - 0.0091 u, 63 returns: the same height as the main ridge)
#   wing S slope  z = -98.447 + 0.8148 v  (81, dormer excluded), wing N slope z = 131.235 - 0.8199 v (257)
#     -> ridge v 140.50, z 16.03
#   SE lean-to    z = 49.278 - 0.2142 u   (175, 12.1 deg, falls to the east; level along v)
# Roof edges (on-plane returns per 0.25 m bin, ends.py / fit.py):
#   main: W eave u 162.25, E eave u 171.25 (both slopes), S gable rake v 133.15, N gable rake v 145.45
#   cross gable: S eave v 135.3, N eave v 141.1 (grid: z 17.3-17.6 rows), E face/rake u 171.1-171.2
#   wing: S eave v 136.75 (sparse; symmetric about the ridge), N eave v 144.25, E rake u 178.0
#   lean-to: u 170.9 .. 175.7 (eave), v 131.3 .. 137.0 (runs under the wing's S eave)
# Walls: the N gable wall has 22 returns at v 145.3-145.5 (z 11.3-14.4, u 163.5-170.5) -> N wall v 145.38, so the
#   gable rakes are almost flush (0.07 m). The S gable wall is behind the S shrubs and hedge; set 0.07 m inside its
#   rake like the N one -> v 133.22. The eave walls have no clean returns (front tree, shrubs): set 0.30 m inside the
#   measured eaves -> u 162.50 / 170.95 (OSM: 162.5 / 171.7, but the OSM outline is shifted east and north).
#   Wing walls 0.30 m inside its eaves, 0.25 m inside its rake -> v 137.05 / 143.95, u 177.75.
MAIN_WALL = (162.50, 170.95, 133.22, 145.38)
MAIN_EAVE_U = (162.22, 171.25)                # fascia lines
MAIN_END_V = (133.15, 145.45)                 # gable rakes
MAIN_RIDGE_U, MAIN_PLANES = 166.77, ((0.8339, -120.533), (-0.8145, 154.360))
XG_EAVE_V = (135.30, 141.10)                  # rear cross gable (wall dormer) eaves
XG_PLANES = ((0.3903, -35.501), (-0.4169, 76.235))
XG_WALL_V = (135.50, 140.90)                  # its side (cheek) walls, 0.2 m inside its eaves
XG_FACE_U, XG_RAKE_U = MAIN_WALL[1], 171.20   # E face flush with the main E wall
WING_WALL = (MAIN_WALL[1], 177.75, 137.05, 143.95)
WING_EAVE_V, WING_RAKE_U = (136.75, 144.25), 178.00
WING_PLANES = ((0.8148, -98.447), (-0.8199, 131.235))
FASCIA_D = 0.20                               # boxed cornice / fascia depth (white trim)

# SE one-storey lean-to (Google 3D: light-grey low roof between the main block's S end and the wing), hipped at its S end:
#   main plane  z = 48.576 - 0.2178 u + 0.0099 v  (145 returns, med |res| 0.010; 12.1 deg, falls east): 12.65 at the main
#               E wall, 11.65 at its E eave u 175.7
#   S hip plane z = -1.518 - 0.0469 u + 0.1641 v  (77 returns, med |res| 0.040; 9.3 deg, falls south), on-plane returns
#               v 130.9..132.7. It continues W past the main E wall along the main S wall to u 168.0 (grid: 12.2-12.3
#               at u 168-171, v 131.5-132.5 under a tree), so the addition wraps the SE corner (a porch or entry).
# Plan (u0, u1, v0, v1) of the E part and of the S strip (which runs 0.10 m into the main block and the E part).
LEANTO = (MAIN_WALL[1], 175.70, 131.00, WING_WALL[2])
LEANTO_S = (168.00, MAIN_WALL[1], 131.00, MAIN_WALL[2] + 0.10)   # ends where M_LeanTo starts (review: no overlap)
LEANTO_PLANE_E = (48.576, -0.2178, 0.0099)
LEANTO_PLANE_S = (-1.518, -0.0469, 0.1641)

# Wing gable dormer on the S slope (stacks.py: 40 returns u 174.0-175.83, v 137.07-138.95, z max 15.43; Google 3D SE
# oblique: one white gable dormer with a window). Face over the S wall. (name, centre u, width, face v, ridge z)
DORMERS = [("M_Dormer_WingS", 174.90, 1.80, 137.05, 15.43)]

# Chimneys (stacks.py; returns > 0.4 m above the planes). Both are exterior end chimneys on the gable walls:
#   S: 16 returns u 166.15-167.63, v 132.75-133.67, z p50 19.28, max 20.20 (flue pot) - 0.47 m proud of the S wall
#   N: 20 returns u 165.75-167.75, v 145.15-145.92, z p50 19.30, max 19.41; the N wall carries 12 breast returns at
#      v 145.72-145.91, u 166.2-167.5, z 11.6-13.8 (0.47 m proud of the wall), so the stack runs down to the ground.
#   wing: 9 returns u 171.74-172.40, v 137.98-138.72, z 14.95-15.05 (0.8 m above the wing S slope next to the
#      cross-gable face): a small stack / flue at the junction (uncertain).
# (name, u0, u1, v0, v1, z0 or None = from the base, z1)
STACKS = [
    ("M_Chimney_S", 166.10, 167.60, 132.75, MAIN_WALL[2] + 0.10, None, 19.45),
    ("M_Chimney_N", 165.95, 167.60, MAIN_WALL[3] - 0.10, 145.88, None, 19.40),
    ("M_Stack_Wing", 171.70, 172.45, 138.00, 138.75, 13.6, 15.05),
]
# NE entry canopy: 56 returns u 170.9-172.45, v 142.2-146.05, on the lean-to plane z = 55.240 - 0.2956 v (med |res|
# 0.028; 16.5 deg, falling north): 13.18 at v 142.3, 12.07 at v 146.05. Its S end reaches v 142.3, 1.65 m inside the
# wing's N eave, and over u 170.95-172.3 the wing's N slope is missing (grid: 12.9-13.3 under the canopy instead of
# 13.5-14.6), so the wing's NW corner is a recessed entry porch: the wing's N wall steps back to v 142.3 there.
CANOPY = (MAIN_WALL[1], 172.45, 142.30, 146.05)
CANOPY_PLANE = (55.240, -0.2956)
CANOPY_T = 0.22
WING_RECESS = (MAIN_WALL[1], 172.30, 142.30)   # u0, u1, the stepped-back N wall / eave line over the recess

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


_g = ring_ground(MAIN_WALL[0], WING_WALL[1], LEANTO[2], MAIN_WALL[3])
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

# Shared names and values with the other brick / slate heroes, so the runtime shares them.
MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),        # walls, chimneys: red brick (Google 3D)
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),           # main roof: dark grey (Google 3D / top-down)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),       # cornice, fascia, soffits, rake boards, dormer face
    "MAT_RoofShingleBrown": ((0.36, 0.23, 0.18, 1), 0.85, 0.0),  # cross gable, wing, canopy: red-brown (Google 3D)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),    # SE lean-to: light grey low-slope roof (Google 3D)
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


def prism(name, section, axis, a0, a1, mats, mat_of_edge, cap_mi=0):
    """Closed prism: `section` is a list of (s, z) across the extrusion axis; extruded along `axis` ('u' or 'v')
    from a0 to a1. mat_of_edge[i] = material index of the side face from section[i] to section[i+1]; the two
    end caps take cap_mi."""
    bm = bmesh.new()

    def pt(s, z, a):
        return P(a, s, z) if axis == "u" else P(s, a, z)

    r0 = [bm.verts.new(pt(s, z, a0)) for s, z in section]
    r1 = [bm.verts.new(pt(s, z, a1)) for s, z in section]
    n = len(section)
    f = bm.faces.new(r0)
    f.material_index = cap_mi
    f = bm.faces.new(r1[::-1])
    f.material_index = cap_mi
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
        f.material_index = mat_of_edge[i]
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, mats)


def gable_section(e0, e1, planes, ridge_s):
    """Cross-section of a gable roof with a boxed fascia: soffit e0 -> soffit e1 -> fascia e1 -> ridge -> fascia e0."""
    (a0, b0), (a1, b1) = planes
    z0, z1 = a0 * e0 + b0, a1 * e1 + b1
    zr = a0 * ridge_s + b0
    return [(e0, z0 - FASCIA_D), (e1, z1 - FASCIA_D), (e1, z1), (ridge_s, zr), (e0, z0)], (z0, z1, zr)


def rake_section(e0, e1, planes, ridge_s):
    """Cross-sections of a rake overhang plate, one convex slab per slope: each the slope on top, FASCIA_D thick."""
    (a0, b0), (a1, b1) = planes
    z0, z1, zr = a0 * e0 + b0, a1 * e1 + b1, a0 * ridge_s + b0
    return [[(e0, z0), (ridge_s, zr), (ridge_s, zr - FASCIA_D), (e0, z0 - FASCIA_D)],
            [(ridge_s, zr), (e1, z1), (e1, z1 - FASCIA_D), (ridge_s, zr - FASCIA_D)]]


def gable_roof(name, sec_eave, sec_rake, axis, wall0, wall1, rake0, rake1, roof_mat):
    """A solid roof between the two gable walls with brick end caps (the gable triangles), plus a thin rake overhang
    plate (roof top, white rake board and soffit) out to each measured rake edge."""
    mats = [roof_mat, "MAT_TrimWhite", "MAT_BrickRed"]
    prism(name, sec_eave, axis, wall0, wall1, mats, [1, 1, 0, 0, 1], cap_mi=2)
    for tag, a0, a1 in (("0", rake0, wall0), ("1", wall1, rake1)):
        if a1 - a0 > 1e-3:
            for k, sec in enumerate(sec_rake):
                prism(f"{name}_Rake{tag}{'WE'[k] if axis == 'v' else 'SN'[k]}", sec, axis, a0, a1, mats,
                      [0, 1, 1, 1], cap_mi=1)


def recolour_face(ob, u_face, mat, z_min=-1e9):
    """Give every face of `ob` that faces +u and lies in the plane u = u_face (above z_min) material `mat`.
    Review pass: the rear cross-gable face and the wing's E gable triangle are dark grey cladding, not brick
    (Google 3D close E / SE / NE views); MAT_Slate is reused so the model stays at 8 materials."""
    me = ob.data
    if mat not in [m.name for m in me.materials]:
        me.materials.append(bpy.data.materials[mat])
    mi = [m.name for m in me.materials].index(mat)
    n = 0
    for p in me.polygons:
        nu = p.normal.x * _c + p.normal.y * _s
        cu = p.center.x * _c + p.center.y * _s
        if nu > 0.99 and abs(cu - u_face) < 0.02 and p.center.z > z_min:
            p.material_index = mi
            n += 1
    return n


def ridge_of(planes):
    (a0, b0), (a1, b1) = planes
    return (b1 - b0) / (a0 - a1)


# ---- main block: brick walls to the soffit, slate gable roof with the ridge along v ----
sec, (zw, ze, zr) = gable_section(MAIN_EAVE_U[0], MAIN_EAVE_U[1], MAIN_PLANES, MAIN_RIDGE_U)
Z_MAIN_SOFFIT = min(zw, ze) - FASCIA_D
add_box("M_Main_Walls", *MAIN_WALL, Z_BASE, Z_MAIN_SOFFIT, ["MAT_BrickRed"])
gable_roof("M_Main_Roof", sec, rake_section(MAIN_EAVE_U[0], MAIN_EAVE_U[1], MAIN_PLANES, MAIN_RIDGE_U), "v",
           MAIN_WALL[2], MAIN_WALL[3], MAIN_END_V[0], MAIN_END_V[1], "MAT_Slate")
print("main eaves z", round(zw, 2), round(ze, 2), "ridge", round(zr, 2))

# ---- rear cross gable (wall dormer): brick cheek walls rising out of the main E slope + a low-pitched gable roof
#      whose ridge meets the main ridge; E face flush with the main E wall, rake board to 171.20 ----
xr = ridge_of(XG_PLANES)
sec, (zs0, zs1, zxr) = gable_section(XG_EAVE_V[0], XG_EAVE_V[1], XG_PLANES, xr)
Z_XG_SOFFIT = min(zs0, zs1) - FASCIA_D
u_cheek = (MAIN_PLANES[1][1] - Z_XG_SOFFIT) / -MAIN_PLANES[1][0] - 0.25   # where the main E slope is above the soffit
add_box("M_XGable_Walls", u_cheek, XG_FACE_U, XG_WALL_V[0], XG_WALL_V[1], Z_MAIN_SOFFIT - 0.15, Z_XG_SOFFIT,
        ["MAT_BrickRed"])
gable_roof("M_XGable_Roof", sec, rake_section(XG_EAVE_V[0], XG_EAVE_V[1], XG_PLANES, xr), "u",
           MAIN_RIDGE_U, XG_FACE_U, MAIN_RIDGE_U, XG_RAKE_U, "MAT_RoofShingleBrown")
print("xgable E face -> slate:", recolour_face(bpy.data.objects["M_XGable_Walls"], XG_FACE_U, "MAT_Slate"),
      recolour_face(bpy.data.objects["M_XGable_Roof"], XG_FACE_U, "MAT_Slate"))
print("cross gable eaves z", round(zs0, 2), round(zs1, 2), "ridge v", round(xr, 2), "z", round(zxr, 2))

# ---- rear wing (one and a half storeys): ridge along u; W end runs into the cross-gable face ----
wr = ridge_of(WING_PLANES)
sec, (zs0, zs1, zwr) = gable_section(WING_EAVE_V[0], WING_EAVE_V[1], WING_PLANES, wr)
add_box("M_Wing_Walls", WING_RECESS[1], *WING_WALL[1:], Z_BASE, min(zs0, zs1) - FASCIA_D, ["MAT_BrickRed"])
gable_roof("M_Wing_Roof", sec, rake_section(WING_EAVE_V[0], WING_EAVE_V[1], WING_PLANES, wr), "u",
           WING_RECESS[1], WING_WALL[1], WING_RECESS[1], WING_RAKE_U, "MAT_RoofShingleBrown")
print("wing E gable -> slate:", recolour_face(bpy.data.objects["M_Wing_Roof"], WING_WALL[1], "MAT_Slate"))
# W bay over the recessed NE entry: the same roof planes, N eave cut back to the recess wall line
sec_r, (zr0, zr1, _) = gable_section(WING_EAVE_V[0], WING_RECESS[2], WING_PLANES, wr)
add_box("M_Wing_WBay_Walls", WING_RECESS[0], WING_RECESS[1], WING_WALL[2], WING_RECESS[2], Z_BASE,
        min(zs0, zs1) - FASCIA_D, ["MAT_BrickRed"])
add_box("M_Wing_WBay_Recess", WING_RECESS[0], WING_RECESS[1] + 0.05, WING_RECESS[2] - 0.30, WING_RECESS[2],
        min(zs0, zs1) - FASCIA_D, zr1 - FASCIA_D, ["MAT_BrickRed"])    # brick band from the main soffit up to the cut eave
prism("M_Wing_WBay_Roof", sec_r, "u", WING_RECESS[0] - 0.10, WING_RECESS[1],
      ["MAT_RoofShingleBrown", "MAT_TrimWhite", "MAT_BrickRed"], [1, 1, 0, 0, 1], cap_mi=2)
print("wing eaves z", round(zs0, 2), round(zs1, 2), "ridge v", round(wr, 2), "z", round(zwr, 2))

# ---- wing gable dormer (45 deg gable, ridge running down the S slope, i.e. along v) ----
for name, cen, wid, face, zr in DORMERS:
    h = wid / 2
    ze = zr - h
    a, b = WING_PLANES[0]
    back = (zr + 0.3 - b) / a                  # into the slope until it is above the dormer ridge
    zb = a * face + b - 0.25                   # bottom buried below the slope at the face
    sec = [(cen - h, zb), (cen + h, zb), (cen + h, ze), (cen, zr), (cen - h, ze)]
    bm = bmesh.new()
    r0 = [bm.verts.new(P(s, face, z)) for s, z in sec]
    r1 = [bm.verts.new(P(s, back, z)) for s, z in sec]
    f = bm.faces.new(r0); f.material_index = 1           # dormer face (white surround / pediment)
    f = bm.faces.new(r1[::-1]); f.material_index = 1
    for i, mi in enumerate([1, 1, 0, 0, 1]):             # bottom, cheek, roof, roof, cheek
        j = (i + 1) % len(sec)
        f = bm.faces.new([r0[i], r0[j], r1[j], r1[i]]); f.material_index = mi
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    finish(name, bm, ["MAT_RoofShingleBrown", "MAT_TrimWhite"])

# ---- SE one-storey lean-to: two convex solids (z from the base up to the lower of the roof planes) ----
def plane_z(pl, u, v):
    return pl[0] + pl[1] * u + pl[2] * v


def hull_solid(name, plan, planes, mats):
    """Convex solid over the plan rectangle, top = min(planes) (concave, so the solid is convex): hull of the base
    corners, the top corners and the points where two planes cross on the rectangle's edges. Faces facing up take
    material 1 (roof), the rest 0 (walls); the roof's outer edges get a white fascia band via material 2 on faces
    that are vertical and within FASCIA of the top (not modelled separately in the massing)."""
    u0, u1, v0, v1 = plan
    corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    top = lambda u, v: min(plane_z(p, u, v) for p in planes)
    pts = [(u, v, Z_BASE) for u, v in corners] + [(u, v, top(u, v)) for u, v in corners]
    for k in range(4):
        (ua, va), (ub, vb) = corners[k], corners[(k + 1) % 4]
        for i in range(len(planes)):
            for j in range(i + 1, len(planes)):
                da = plane_z(planes[i], ua, va) - plane_z(planes[j], ua, va)
                db = plane_z(planes[i], ub, vb) - plane_z(planes[j], ub, vb)
                if da * db < 0:
                    t = da / (da - db)
                    u, v = ua + (ub - ua) * t, va + (vb - va) * t
                    pts.append((u, v, top(u, v)))
    bm = bmesh.new()
    vs = [bm.verts.new(P(u, v, z)) for u, v, z in pts]
    res = bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=[g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)],
                     context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.001, verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.5 else 0
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, mats)


hull_solid("M_LeanTo", LEANTO, [LEANTO_PLANE_E, LEANTO_PLANE_S], ["MAT_BrickRed", "MAT_RoofMembrane"])
hull_solid("M_LeanTo_S", LEANTO_S, [LEANTO_PLANE_S], ["MAT_BrickRed", "MAT_RoofMembrane"])

# ---- chimneys ----
for name, u0, u1, v0, v1, z0, z1 in STACKS:
    add_box(name, u0, u1, v0, v1, Z_BASE if z0 is None else z0, z1, ["MAT_BrickRed"])

# ---- NE entry canopy: lean-to slab falling north ----
cu0, cu1, cv0, cv1 = CANOPY
za, zb = (CANOPY_PLANE[0] + CANOPY_PLANE[1] * cv0, CANOPY_PLANE[0] + CANOPY_PLANE[1] * cv1)
sec = [(cv0, za - CANOPY_T), (cv1, zb - CANOPY_T), (cv1, zb), (cv0, za)]
prism("M_Canopy_NE", sec, "u", cu0, cu1, ["MAT_TrimWhite", "MAT_RoofShingleBrown"], [0, 0, 1, 0], cap_mi=0)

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
