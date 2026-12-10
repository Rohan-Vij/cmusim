# 1019 Devonshire Road (OSM way/544174655) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1019 > DEVONSHIRE_1019_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1019.blend \
#       --python blender/reference/devonshire_1019/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1019/ref.json
# (src/probe.py writes src/_pts.npy; src/grid.py prints height grids in G; src/fit.py fits the roof planes and
# edges; src/walls.py and src/dormers.py find wall returns, dormers and chimneys). NOTES.md has the tables.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +0.9 deg CCW from world (the OSM outline's long edges):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = east (away from Devonshire Rd: the street front faces -u), +v = north (toward 1011 Devonshire).
# Building: a 1935 red-brick Georgian Colonial Revival house: a two-storey side-gabled main block on the street
# (45 deg slate roof, ridge along v, interior end chimneys at both gables, three gable dormers front and back, a
# flat-roofed entry portico), a two-storey rear wing (E-W gable, lower ridge, small chimney at the junction) and a
# one-and-a-half-storey rear ell (same width, much lower eaves, gable dormers).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1019", "DEVONSHIRE_1019", "DEVONSHIRE_1019_MASSING"

TH = 0.9
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof planes (fit.py, iterative least squares on returns away from trees, med |res| 0.02-0.04 m):
#   main W slope  z = -147.821 + 1.0284 u  (118 returns, 45.8 deg)
#   main E slope  z =  181.261 - 0.9887 u  (160 returns S of the wing, 44.7 deg; 60 returns N of it agree: 45.9 deg)
#     -> ridge u 163.15 at z 19.96 (both ends give the same line)
#   wing S slope  z = -161.292 + 0.9861 v  (158), wing N slope z = 201.610 - 0.9994 v (243) -> ridge v 182.78, z 18.94
#   ell  S slope  z = -168.104 + 1.0105 v  (109), ell  N slope z = 202.779 - 1.0184 v (167) -> ridge v 182.80, z 16.61
# Roof edges (outermost on-plane returns, 0.5 / 99.5 percentile):
#   main: W eave u 159.04, E eave u 167.45-167.56, S gable edge v 173.91, N gable edge v 188.19-188.22
#   wing: S eave v 178.94, N eave v 186.58, E end u 174.41-174.52 (where the lower ell roof takes over)
#   ell:  S eave v 178.98, N eave v 186.68, E gable edge u 180.0-180.1 (returns per 0.25 m band stop at 180.25)
# Walls (walls.py): the N gable wall has 94 returns at v 187.6-188.0 (peak 187.8-187.95, z 10.5-15.9) spanning
#   u 159.65 .. 167.32 -> main W wall u 159.60, E wall u 167.25, N wall v 187.88. The S gable is behind shrubs; the
#   S chimney stands 0.32 m proud of its wall exactly as the N one does (N chimney v .. 188.20, wall 187.88) ->
#   S wall v 174.30. Wing/ell side walls: scattered returns v 178.9-179.9 under the S eave; set 0.32 m inside the
#   eaves like the gable rakes -> v 179.25 / 186.30. Ell E wall 0.25 m inside its gable edge -> u 179.85.
MAIN_WALL = (159.60, 167.25, 174.30, 187.88)
MAIN_EAVE_U = (159.00, 167.45)                # fascia lines (W front cornice is deeper: 0.60 m vs 0.20 m)
MAIN_END_V = (173.92, 188.22)                 # gable rakes
MAIN_RIDGE_U, MAIN_PLANES = 163.15, ((1.0284, -147.821), (-0.9887, 181.261))
WING_WALL = (MAIN_WALL[1], 174.45, 179.25, 186.30)
ELL_WALL = (174.45, 179.85, 179.25, 186.30)
WING_EAVE_V, WING_END_U = (178.93, 186.62), (164.30, 174.50)   # W end buried in the main E slope (ridge meets it at 164.1)
WING_PLANES = ((0.9861, -161.292), (-0.9994, 201.610))
ELL_EAVE_V, ELL_END_U = (178.95, 186.70), (174.40, 180.10)
ELL_PLANES = ((1.0105, -168.104), (-1.0184, 202.779))
FASCIA_D = 0.20                               # boxed cornice / fascia depth (white trim)

# Gable dormers (dormers.py: returns > 0.3 m above the fitted slope). Each: centre along the slope's eave line,
# width across, face position, ridge z. Dormer roofs are 45 deg gables with the ridge perpendicular to the slope.
#   front (W slope): N dormer 20 returns v 184.33-185.65, u 160.08-161.69, z 18.51-18.82; the other two are under
#     the big front tree and are placed by symmetry about the facade centre v 181.09 (Street View: three dormers
#     over the three bays, the middle one over the door).
#   back (E slope): S 15 returns v 176.29-177.45, mid 25 returns v 179.24-180.74, N 39 returns v 184.86-186.01,
#     all z max 18.79-18.83, faces at u 166.2-166.3.
#   ell N slope: two dormers, returns u 174.5-175.9 and 177.4-178.9 (z max 15.53-15.60), faces at v 185.5-185.7.
#   ell S slope: one dormer, returns u 176.6-177.8 (z max 15.39-15.52), face at v 179.9.
# (name, slope, centre, width, face, ridge z)
DORMERS = [
    ("M_Dormer_W_S", "W", 177.21, 1.45, 159.95, 18.85),
    ("M_Dormer_W_M", "W", 181.09, 1.45, 159.95, 18.85),
    ("M_Dormer_W_N", "W", 184.97, 1.45, 159.95, 18.85),
    ("M_Dormer_E_S", "E", 176.88, 1.40, 166.30, 18.80),
    ("M_Dormer_E_M", "E", 179.95, 1.40, 166.30, 18.80),
    ("M_Dormer_E_N", "E", 185.25, 1.40, 166.30, 18.80),
    ("M_Dormer_EllN_W", "EN", 175.25, 1.30, 185.60, 15.60),
    ("M_Dormer_EllN_E", "EN", 178.05, 1.30, 185.60, 15.60),
    ("M_Dormer_EllS", "ES", 177.15, 1.30, 179.90, 15.50),
]

# Chimneys (returns above the roof): N 32 returns u 162.15-164.49, v 186.93-188.20, z p50 21.05 max 21.33;
# S 24 returns u 162.56-164.28, v 173.99-175.20, z p50 21.06 max 21.34 (Street View: interior end chimneys
# rising through the ridge at each gable); wing 13 returns u 167.74-168.58, v 182.65-183.77, z 20.12-20.14.
# Facade pass: the gable-wall returns in the chimney zone (u 162.3-164.45) sit at v 187.91-187.94 from z 10 to 18.8, the
# same as the rest of the N wall, so there is no chimney breast: the stacks' outer faces are set 2 cm inside the facade
# skin (wall + 0.10) instead of at the rake edge (the 188.20 maxima are the cap / rake), so nothing hangs under the rake.
STACKS = [
    ("M_Chimney_N", 162.30, 164.45, 186.95, 187.96, 21.20),
    ("M_Chimney_S", 162.30, 164.45, 174.22, 175.23, 21.20),
    ("M_Chimney_Wing", 167.70, 168.65, 182.60, 183.80, 20.15),
]

# Front portico (Street View: white flat-roofed entablature on two columns + pilasters, centred on the door).
# 5 returns at z 12.63-12.69 at u 158.83-159.24, v 181.81-183.11 (the rest is under the front tree). The facade
# centre is v 181.09; Street View puts the entablature at ~2.3-2.6 m wide. Slab only: columns are facade work.
# Facade pass: Street View Sep 2023 head-on (pano 40.4466785,-79.9438183) shows the entablature spanning the whole
# quoined centre bay, ~3.7 m (two round columns at its outer corners), and the 5 returns run to v 183.11: widened from
# the massing pass's 2.7 m to v 179.25..182.95 (centred on the door, 181.10).
PORTICO = (158.45, MAIN_WALL[0], 179.25, 182.95, 12.20, 12.70)
# Rear entry canopy in the NE inside corner (main N-E corner / wing N wall): returns z 12.99-13.05 at
# u 167.2-168.1, v 186.5-188.05 (5-9 per 0.5 m cell), 2.8 m below the main eave. Slab only.
REAR_PORCH = (MAIN_WALL[1], 168.45, WING_WALL[3], 188.05, 12.80, 13.05)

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


_g = ring_ground(MAIN_WALL[0], ELL_WALL[1], MAIN_WALL[2], MAIN_WALL[3])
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
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),        # walls, chimneys: red brick (Street View Sep 2023)
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),           # all roof planes and dormer roofs: grey slate
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),       # cornice, fascia, soffits, portico, dormer cheeks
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
    """Closed prism: `section` is a CCW list of (s, z) across the ridge axis; extruded along `axis` ('u' or 'v')
    from a0 to a1. mat_of_edge[i] = material index of the side face from section[i] to section[i+1]; the two
    end caps take index 0."""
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
    """Cross-section of a gable roof with a boxed fascia: soffit e0 -> fascia e0 -> ridge -> fascia e1 -> soffit e1."""
    (a0, b0), (a1, b1) = planes
    z0, z1 = a0 * e0 + b0, a1 * e1 + b1
    zr = a0 * ridge_s + b0
    return [(e0, z0 - FASCIA_D), (e1, z1 - FASCIA_D), (e1, z1), (ridge_s, zr), (e0, z0)], (z0, z1, zr)


ROOF_MATS = ["MAT_Slate", "MAT_TrimWhite", "MAT_BrickRed"]


def rake_section(e0, e1, planes, ridge_s):
    """Cross-sections of a rake overhang plate, one convex slab per slope (a chevron cap would triangulate across its
    notch): each the slope on top, FASCIA_D thick (vertical)."""
    (a0, b0), (a1, b1) = planes
    z0, z1, zr = a0 * e0 + b0, a1 * e1 + b1, a0 * ridge_s + b0
    return [[(e0, z0), (ridge_s, zr), (ridge_s, zr - FASCIA_D), (e0, z0 - FASCIA_D)],
            [(ridge_s, zr), (e1, z1), (e1, z1 - FASCIA_D), (ridge_s, zr - FASCIA_D)]]


def gable_roof(name, sec_eave, sec_rake, axis, wall0, wall1, rake0, rake1):
    """Facade pass: a solid roof between the two gable walls with brick end caps (the gable triangles), plus a thin rake
    overhang plate (slate top, white rake board and soffit) out to each measured rake edge. Same top surface as one
    prism from rake to rake, so the lidar fit is unchanged."""
    prism(name, sec_eave, axis, wall0, wall1, ROOF_MATS, [1, 1, 0, 0, 1], cap_mi=2)
    for tag, a0, a1 in (("0", rake0, wall0), ("1", wall1, rake1)):
        if a1 - a0 > 1e-3:
            for k, sec in enumerate(sec_rake):     # slope on top, ridge end, soffit, fascia end
                prism(f"{name}_Rake{tag}{'WE'[k] if axis == 'v' else 'SN'[k]}", sec, axis, a0, a1, ROOF_MATS,
                      [0, 1, 1, 1], cap_mi=1)

# ---- main block: brick walls to the soffit, slate gable roof with the ridge along v ----
sec, (zw, ze, zr) = gable_section(MAIN_EAVE_U[0], MAIN_EAVE_U[1], MAIN_PLANES, MAIN_RIDGE_U)
Z_MAIN_SOFFIT = min(zw, ze) - FASCIA_D
add_box("M_Main_Walls", *MAIN_WALL, Z_BASE, Z_MAIN_SOFFIT, ["MAT_BrickRed"])
# section order: soffit W, soffit E, fascia E, ridge, fascia W -> edges: soffit, fascia E, slope E, slope W, fascia W
gable_roof("M_Main_Roof", sec, rake_section(MAIN_EAVE_U[0], MAIN_EAVE_U[1], MAIN_PLANES, MAIN_RIDGE_U), "v",
           MAIN_WALL[2], MAIN_WALL[3], MAIN_END_V[0], MAIN_END_V[1])
print("main eaves z", round(zw, 2), round(ze, 2), "ridge", round(zr, 2))

# ---- rear wing (two storeys) and ell (one and a half storeys): ridges along u ----
for tag, wall, eave, ends, planes in (("Wing", WING_WALL, WING_EAVE_V, WING_END_U, WING_PLANES),
                                      ("Ell", ELL_WALL, ELL_EAVE_V, ELL_END_U, ELL_PLANES)):
    (a0, b0), (a1, b1) = planes
    ridge_v = (b1 - b0) / (a0 - a1)
    sec, (zs0, zs1, zr) = gable_section(eave[0], eave[1], planes, ridge_v)
    # gable_section returns a CW order when the section runs along v; prism() recalculates normals anyway
    add_box(f"M_{tag}_Walls", *wall, Z_BASE, min(zs0, zs1) - FASCIA_D, ["MAT_BrickRed"])
    if tag == "Wing":     # W end buried in the main slope, E end = the wing's brick gable over the ell roof
        prism(f"M_{tag}_Roof", sec, "u", ends[0], ends[1], ROOF_MATS, [1, 1, 0, 0, 1], cap_mi=2)
    else:                 # the ell's E gable: wall at 179.85, rake edge at 180.10
        gable_roof(f"M_{tag}_Roof", sec, rake_section(eave[0], eave[1], planes, ridge_v), "u",
                   ends[0], wall[1], ends[0], ends[1])
    print(tag, "eaves z", round(zs0, 2), round(zs1, 2), "ridge v", round(ridge_v, 2), "z", round(zr, 2))


# ---- gable dormers ----
def slope_z(kind, s):
    if kind == "W":
        a, b = MAIN_PLANES[0]
    elif kind == "E":
        a, b = MAIN_PLANES[1]
    elif kind == "EN":
        a, b = ELL_PLANES[1]
    else:
        a, b = ELL_PLANES[0]
    return a * s + b


for name, kind, cen, wid, face, zr in DORMERS:
    h = wid / 2
    ze = zr - h                                # 45 deg dormer roof
    # depth: from the face back into the main slope until the slope is above the dormer ridge (+0.3 m buried)
    if kind == "W":
        back = (zr + 0.3 - MAIN_PLANES[0][1]) / MAIN_PLANES[0][0]
    elif kind == "E":
        back = (zr + 0.3 - MAIN_PLANES[1][1]) / MAIN_PLANES[1][0]
    elif kind == "EN":
        back = (zr + 0.3 - ELL_PLANES[1][1]) / ELL_PLANES[1][0]
    else:
        back = (zr + 0.3 - ELL_PLANES[0][1]) / ELL_PLANES[0][0]
    zb = slope_z(kind, face) - 0.25            # bottom buried below the slope at the face
    if kind in ("W", "E"):
        # Facade pass: the main-block dormers have segmental-arched roofs (Street View Sep 2023: the white face is
        # topped by a shallow arch, rise ~0.30 m over 1.45 m; the N dormer's 20 returns at z 18.51-18.82 fit an arch
        # better than a 45 deg gable, whose eaves would be at 18.12). Same ridge.
        rise = 0.30
        ze = zr - rise
        R = (h * h + rise * rise) / (2 * rise)
        a_max = math.asin(h / R)
        arc = [(cen + R * math.sin(a_max * (1 - 2 * k / 8)), zr - R + R * math.cos(a_max * (1 - 2 * k / 8)))
               for k in range(9)]
        sec = [(cen - h, zb), (cen + h, zb)] + arc
        edge_mi = [1, 0] + [0] * 8 + [0]           # export pass (review defect 2): slate cheeks, white face
    else:
        sec = [(cen - h, zb), (cen + h, zb), (cen + h, ze), (cen, zr), (cen - h, ze)]
        edge_mi = [1, 0, 0, 0, 0]                  # export pass: slate cheeks (Street View / Google 3D)
    # ridge axis runs down the slope: along u for W/E dormers (section along v), along v for the ell dormers
    bm = bmesh.new()

    def pt(s, z, a):
        return P(a, s, z) if kind in ("W", "E") else P(s, a, z)

    r0 = [bm.verts.new(pt(s, z, face)) for s, z in sec]
    r1 = [bm.verts.new(pt(s, z, back)) for s, z in sec]
    f = bm.faces.new(r0); f.material_index = 1           # dormer face (white: window surround, pediment)
    f = bm.faces.new(r1[::-1]); f.material_index = 1
    for i, mi in enumerate(edge_mi):                      # bottom, cheek, roof..., cheek
        j = (i + 1) % len(sec)
        f = bm.faces.new([r0[i], r0[j], r1[j], r1[i]]); f.material_index = mi
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    finish(name, bm, ROOF_MATS)

# ---- chimneys: from below the eaves through the roof ----
for name, u0, u1, v0, v1, z1 in STACKS:
    add_box(name, u0, u1, v0, v1, Z_MAIN_SOFFIT - 1.0, z1, ["MAT_BrickRed"])

# ---- porch slabs ----
# export pass (review defect 6): flat porch roofs read as dark membrane/metal from above; sides and soffit stay white
add_box("M_Portico", PORTICO[0], PORTICO[1], PORTICO[2], PORTICO[3], PORTICO[4], PORTICO[5],
        ["MAT_TrimWhite", "MAT_Slate"], top_mi=1)
add_box("M_RearCanopy", *REAR_PORCH, ["MAT_TrimWhite", "MAT_Slate"], top_mi=1)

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
