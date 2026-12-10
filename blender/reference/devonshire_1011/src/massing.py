# 1011 Devonshire Road (OSM way/544174667) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1011 > DEVONSHIRE_1011_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1011.blend \
#       --python blender/reference/devonshire_1011/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1011/ref.json
# (src/_pts.npy; src/grid.py prints height grids in G; src/fit.py fits the roof planes and edges; src/edges.py bins
# on-plane returns along an axis to find eaves and rakes; src/stacks.py lists returns above the roof envelope).
# NOTES.md has the tables.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +0.9 deg CCW from world (the OSM outline's long edges):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = east (away from Devonshire Rd: the street front faces -u), +v = north (toward 4914 Fifth Ave).
# Building: a 1930 red-brick house with a red clay-tile roof, every slope 45 deg. T plan: a two-storey side-gabled
# front block on the street (ridge along v, gables N and S, two small gable dormers on the W slope, a wide chimney on
# the N gable), a two-storey main body behind it (ridge along u, slightly lower, E gable), a lower one-and-a-half-
# storey rear wing (ridge along u, offset 2.8 m south, one small gable dormer on its S slope), a one-storey bay /
# porch in the S re-entrant corner, a one-storey flat-roofed N porch, and a small gabled entry portico on the W front.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1011", "DEVONSHIRE_1011", "DEVONSHIRE_1011_MASSING"

TH = 0.9
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof planes (fit.py, iterative least squares, med |res| 0.03-0.05 m), all ~45 deg:
#   front W slope  z = -146.964 + 1.0199 u   (225 returns)      front E slope z = 188.831 - 1.0454 u (67 S + 24 N agree)
#     -> front ridge u 162.57, z 18.85 (along v)
#   main S slope   z = -180.050 + 0.9805 v   (102)              main N slope  z = 221.182 - 0.9997 v (116)
#     -> main ridge v 202.63, z 18.62 (along u, 0.23 m below the front ridge)
#   wing S slope   z = -183.375 + 0.9968 v   (102)              wing N slope  z = 214.680 - 0.9983 v (178)
#     -> wing ridge v 199.52, z 15.50 (along u)
# Roof edges (on-plane returns per 0.25 m bin, edges.py):
#   front: W eave u 158.40 (z 14.59); E eave 166.74 by symmetry (S of the main body the E slope runs to u 166.6-166.7,
#          z 14.9 at 166.5, then the S bay at 11.8); S rake v 197.20; N rake v 206.40 (W slope returns to 206.25-206.5)
#   main:  S eave v 198.50 (z 14.58); E rake u 170.75 (both slopes end at 170.6-170.75). N eave: the last on-plane
#          returns are at v 205.75-206.0, then a dense tree crown (18-23 m) hides everything; set flush with the front
#          block's N rake at 206.40 (symmetric about the ridge would be 206.75; OSM N edge 207.17).
#   wing:  S eave v 195.70 (z 11.70), N eave v 203.10 (z 11.92); E rake: the N slope's returns run to u 176.75-177.5,
#          then the big tree E of the house covers it (no returns below the plane, so no proof it ends); set at 177.40
#          (OSM 177.7). The wing walls (196.00 / 202.80) are symmetric about its ridge; OSM's N wall is 202.78.
# Walls: no clean wall returns (trees all round). Eave walls 0.30 m inside the measured eaves, gable walls 0.20 m inside
#   the rakes (OSM W edge 158.32 and main S edge 198.39 match the measured roof edges, so OSM traced the roof outline).
FRONT_WALL = (158.70, 166.45, 197.40, 206.20)
FRONT_EAVE_U = (158.40, 166.74)
FRONT_END_V = (197.20, 206.40)
FRONT_PLANES = ((1.0199, -146.964), (-1.0454, 188.831))
MAIN_WALL = (162.80, 170.55, 198.80, 206.10)  # W end buried in the front block (front E slope >= main ridge at u<=162.82)
MAIN_EAVE_V = (198.50, 206.40)
MAIN_RAKE_U = 170.75
MAIN_PLANES = ((0.9805, -180.050), (-0.9997, 221.182))
WING_WALL = (MAIN_WALL[1], 177.20, 196.00, 202.80)
WING_EAVE_V = (195.70, 203.10)
WING_RAKE_U = (170.35, 177.40)  # W rake only shows S of the main body (wing S slope starts at u 170.4)
WING_PLANES = ((0.9968, -183.375), (-0.9983, 214.680))
FASCIA_D = 0.20

# One-storey S bay / porch in the re-entrant corner between the front block's S end and the wing (grid: 42 returns
# u 166.6-170.3, v 196.9-198.0, z 11.7-12.6 on a plane falling S: z = -51.39 - 0.0063 u + 0.3262 v, 18 deg; no
# returns S of v 196.8 = ground / driveway). Lean-to roof from the main S wall to v 196.90.
SBAY = (FRONT_WALL[1], MAIN_WALL[1], 196.90, MAIN_WALL[2])
SBAY_Z = (11.80, 12.40)                 # front edge, at the main S wall
# One-storey flat-roofed N porch / sun room against the front block's N gable (43 returns u 159.3-163.4,
# v 206.0-208.5, z = 36.752 + 0.0115 u - 0.1274 v, 7 deg falling N, under a tree crown).
NPORCH = (159.30, 163.50, FRONT_WALL[3], 208.45)   # E edge 163.50 (lidar 163.4) so its skin covers the N stack (review)
NPORCH_Z = (12.05, 12.35)               # N edge, at the wall
# Entry portico on the W front (Street View Sep 2023: white columns and a small pediment, S of the centre):
# 25 returns u 156.6-158.4, v 198.6-200.95, z 11.5-12.6 (p50 12.45) under the front-lawn tree. Roof only (open below).
PORTICO = (156.95, FRONT_WALL[0], 199.15, 200.95)
PORTICO_Z = (11.85, 12.15, 12.65)       # soffit, eave, ridge (ridge along u, gable faces W)

# Gable dormers (returns 0.4-1.9 m above the plane, flat-ish tops 17.4-17.7 / 14.5-14.8):
#   front W slope: A u 159.25-160.9, v 203.2-204.4 (24 returns); B v 199.0-200.4 (14, partly hidden by the front tree)
#     -> symmetric about the front block's centre v 201.8. Face where the dormer top meets... set at u 159.25.
#   wing S slope: u 173.3-174.4, v 196.8-198.2, top 14.77 (Google 3D: one small white gable dormer).
# (name, slope, centre, width, face, ridge z)
DORMERS = [("M_Dormer_FrontS", "W", 199.75, 1.20, 159.25, 17.65),
           ("M_Dormer_FrontN", "W", 203.80, 1.20, 159.25, 17.65),
           ("M_Dormer_Wing", "S", 173.85, 1.20, 196.80, 14.78)]

# Chimneys (stacks.py; returns > 0.4 m above the roof envelope, flat tops):
#   N: 17 returns u 161.67-163.50, v 205.72-206.56, z 19.55-19.92 (p50 19.83): a wide stack on the front block's N gable
#      wall at the ridge (Google 3D: tall chimney at the NW). Runs down the N gable (behind the N porch).
#   S: 17 returns u 165.91-166.90, v 198.80-199.95, z 19.50-19.61: a stack rising through the main S slope next to the
#      valley with the front block, its S face on the main S wall line.
# (name, u0, u1, v0, v1, z0 or None = from the base, z1)
STACKS = [
    ("M_Chimney_N", 161.65, 163.55, 205.70, 206.60, None, 19.85),
    ("M_Chimney_S", 165.90, 166.90, 198.80, 199.95, 14.0, 19.55),   # cap top 19.61 = lidar max (review)
]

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


_g = ring_ground(FRONT_WALL[0], WING_WALL[1], WING_WALL[2], FRONT_WALL[3])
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

# Shared names and values with the other Devonshire Rd brick heroes, so the runtime shares them.
MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),        # walls, chimneys: red brick (Street View 2023)
    "MAT_RoofTileRed": ((0.50, 0.24, 0.17, 1), 0.75, 0.0),    # all pitched roofs: red clay tile (Google 3D / top-down)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),       # fascia, soffits, rake boards, dormer faces, portico
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),    # low-slope porch / bay roofs (colour unseen: trees)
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


def ridge_of(planes):
    (a0, b0), (a1, b1) = planes
    return (b1 - b0) / (a0 - a1)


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


# ---- front block: brick walls to the soffit, tile gable roof with the ridge along v ----
fr = ridge_of(FRONT_PLANES)
sec, (zw, ze, zfr) = gable_section(FRONT_EAVE_U[0], FRONT_EAVE_U[1], FRONT_PLANES, fr)
Z_FRONT_SOFFIT = min(zw, ze) - FASCIA_D
add_box("M_Front_Walls", *FRONT_WALL, Z_BASE, Z_FRONT_SOFFIT, ["MAT_BrickRed"])
gable_roof("M_Front_Roof", sec, rake_section(FRONT_EAVE_U[0], FRONT_EAVE_U[1], FRONT_PLANES, fr), "v",
           FRONT_WALL[2], FRONT_WALL[3], FRONT_END_V[0], FRONT_END_V[1], "MAT_RoofTileRed")
print("front eaves z", round(zw, 2), round(ze, 2), "ridge u", round(fr, 2), "z", round(zfr, 2))

# ---- main body: ridge along u, W end buried in the front block's roof, E gable ----
mr = ridge_of(MAIN_PLANES)
sec, (zs, zn, zmr) = gable_section(MAIN_EAVE_V[0], MAIN_EAVE_V[1], MAIN_PLANES, mr)
Z_MAIN_SOFFIT = min(zs, zn) - FASCIA_D
add_box("M_Main_Walls", *MAIN_WALL, Z_BASE, Z_MAIN_SOFFIT, ["MAT_BrickRed"])
gable_roof("M_Main_Roof", sec, rake_section(MAIN_EAVE_V[0], MAIN_EAVE_V[1], MAIN_PLANES, mr), "u",
           MAIN_WALL[0], MAIN_WALL[1], MAIN_WALL[0], MAIN_RAKE_U, "MAT_RoofTileRed")
print("main eaves z", round(zs, 2), round(zn, 2), "ridge v", round(mr, 2), "z", round(zmr, 2))

# ---- rear wing: ridge along u, W end against the main E gable wall (rake only S of the main body) ----
wr = ridge_of(WING_PLANES)
sec, (zs, zn, zwr) = gable_section(WING_EAVE_V[0], WING_EAVE_V[1], WING_PLANES, wr)
Z_WING_SOFFIT = min(zs, zn) - FASCIA_D
add_box("M_Wing_Walls", *WING_WALL, Z_BASE, Z_WING_SOFFIT, ["MAT_BrickRed"])
gable_roof("M_Wing_Roof", sec, rake_section(WING_EAVE_V[0], WING_EAVE_V[1], WING_PLANES, wr), "u",
           WING_WALL[0], WING_WALL[1], WING_RAKE_U[0], WING_RAKE_U[1], "MAT_RoofTileRed")
print("wing eaves z", round(zs, 2), round(zn, 2), "ridge v", round(wr, 2), "z", round(zwr, 2))


# ---- one-storey lean-to volumes (S bay, N porch) ----
def lean_to(name, plan, axis, z_lo_hi, high_at_lo, roof_mat="MAT_RoofMembrane"):
    """Box from the base with a sloped top along `axis` ('v'): top z_hi at the wall side, z_lo at the free edge."""
    u0, u1, v0, v1 = plan
    zl, zh = z_lo_hi
    za, zb = (zh, zl) if high_at_lo else (zl, zh)     # z at v0, z at v1
    sec = [(v0, Z_BASE), (v1, Z_BASE), (v1, zb), (v0, za)]
    return prism(name, sec, "u", u0, u1, ["MAT_BrickRed", roof_mat], [0, 0, 1, 0], cap_mi=0)


lean_to("M_SBay", SBAY, "v", SBAY_Z, high_at_lo=False, roof_mat="MAT_RoofTileRed")   # red-brown (Google 3D S oblique)
lean_to("M_NPorch", NPORCH, "v", NPORCH_Z, high_at_lo=True)

# ---- entry portico: roof slab with a small W-facing pediment (open below; columns are facade detail) ----
pu0, pu1, pv0, pv1 = PORTICO
zsf, zev, zrg = PORTICO_Z
pvm = (pv0 + pv1) / 2
sec = [(pv0, zsf), (pv1, zsf), (pv1, zev), (pvm, zrg), (pv0, zev)]
prism("M_Portico", sec, "u", pu0, pu1, ["MAT_TrimWhite", "MAT_RoofTileRed"], [0, 0, 1, 1, 0], cap_mi=0)


# ---- gable dormers (45 deg, ridge running down the slope) ----
def dormer(name, slope, cen, wid, face, zr):
    h = wid / 2
    ze = zr - h
    if slope == "W":                       # face at u = face, runs +u into the front W slope
        a, b = FRONT_PLANES[0]
        back = (zr + 0.3 - b) / a
        zb = a * face + b - 0.25
        to3 = lambda s, d, z: P(d, s, z)
    else:                                  # "S": face at v = face, runs +v into the wing S slope
        a, b = WING_PLANES[0]
        back = (zr + 0.3 - b) / a
        zb = a * face + b - 0.25
        to3 = lambda s, d, z: P(s, d, z)
    sec = [(cen - h, zb), (cen + h, zb), (cen + h, ze), (cen, zr), (cen - h, ze)]
    bm = bmesh.new()
    r0 = [bm.verts.new(to3(s, face, z)) for s, z in sec]
    r1 = [bm.verts.new(to3(s, back, z)) for s, z in sec]
    f = bm.faces.new(r0); f.material_index = 1
    f = bm.faces.new(r1[::-1]); f.material_index = 1
    for i, mi in enumerate([1, 1, 0, 0, 1]):             # bottom, cheek, roof, roof, cheek
        j = (i + 1) % len(sec)
        f = bm.faces.new([r0[i], r0[j], r1[j], r1[i]]); f.material_index = mi
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, ["MAT_RoofTileRed", "MAT_TrimWhite"])


for d in DORMERS:
    dormer(*d)

# ---- chimneys ----
for name, u0, u1, v0, v1, z0, z1 in STACKS:
    add_box(name, u0, u1, v0, v1, Z_BASE if z0 is None else z0, z1, ["MAT_BrickRed"])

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
