# 5035 Forbes Ave (OSM way/27630242), the Greek Quad garage court off Morewood Pl: massing for CMU Sim.
# Re-runnable; rebuilds GREEK_HOUSE_27630242 > GREEK_HOUSE_27630242_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630242.blend \
#       --python blender/reference/greek_house_27630242/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/greek_house_27630242/ref.json with
# src/look.py (z grids) and src/pick.py (edge profiles / raw points); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -24.2 deg (clockwise) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the bars (larger u = ESE, toward Devon Rd),
#       v runs across them (larger v = NNE, up the hill toward the Greek Quad lawn). The OSM outline is at -24.2 deg too.
# Building: NOT a chapter house. A one-storey brick garage court (Google Maps: "5035 Forbes Ave, Building"; Street View
# Nov 2020 from Morewood Pl): two flat-roofed garage bars (S and N) facing each other across a paved court that opens W
# onto Morewood Pl, with cream sectional garage doors and a cream concrete fascia band; the E end of the court is a
# concrete retaining wall holding up a planted earth terrace (the E arm of the OSM outline) at Devon Rd level, with a
# brick pier at its SW corner. The N bar is dug into the hill: its roof is at grade on the N side.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "greek_house_27630242", "GREEK_HOUSE_27630242", "GREEK_HOUSE_27630242_MASSING"

TH = -24.2
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# S bar (pick.py): roof membrane 22.85 (p25-p75 22.83-22.91 over ~1,000 points), coping 23.15-23.3 on every edge.
# S face: coping v 126.6-127.1 with wall returns down to 20.9 at v 126.75; N face: coping v 134.25-134.5, returns to 21.3;
# W end: coping u 312.5-313.0 (returns to 20.9); E end: roof stops at u 336.75-337.0 against the terrace wall.
SOUTH = dict(u0=312.60, u1=336.95, v0=126.65, v1=134.65, roof=22.85, coping=23.22)
# N bar: S fascia top 23.2-23.3 at v 146.0-146.5 (u 313-336.5; returns from 22.4); W end coping u 312.75-313.25 at
# 23.1-23.2, roof behind it 22.9-23.0. The roof is at grade from the N (DEM 22.8-22.9 over v 147-156), so the lidar has
# no class-1 returns on it; the N face is the OSM line v 153.75 (bar depth 7.85 m, like the S bar's 8.0 m).
NORTH = dict(u0=312.60, u1=336.95, v0=145.90, v1=153.75, roof=22.95, coping=23.28)
CP = 0.35   # coping / fascia band depth
# E terrace: an earth terrace at 23.6-23.7 (DEM, and the lowest returns under the shrubs: 23.64-23.74) held by
# concrete retaining walls. W wall: coping 24.43-24.55 at u 337.0-337.5 beside the bars (v 122.5-134.65 and 145.9-149),
# and 24.5-24.6 at u 340.25-340.75 along the court (v 135-146, returns down to 22.1). S wall: face at v 122.4, coping
# 24.57-24.79 at v 122.5-123.25 from u 337 to 351 (Alpha Sigma Phi lot at 19.8-20.5 below it). E end: a pier/wall top
# 24.4-24.9 at u 349.0-351.0 (v 121.8-125); E of it the ground rises to Devon Rd at 24-26, so the terrace runs into the
# slope. N edge: the DEM continues at 23.4-23.7 over v 149-152; cut at v 149.0 past the NE wall returns (v 146-148.75).
TER = dict(u0=337.00, uc=340.25, u1=351.00, v0=122.45, v1=149.00, top=23.68, wall=24.57)
# SE corner of the terrace: a wider wall end / pier, 61 points z 24.2-24.9 (p50 24.6, top 24.87) over u 349.0-351.0,
# v 121.8-124.9 (pick.py), DEM 22.2 under it (the cells (370,-31) / (370,-30) of the first verify run).
PIER_E = dict(u0=349.10, u1=351.00, v0=122.45, v1=124.90, z1=24.80)
WT = 0.40   # retaining wall / parapet thickness
# Brick pier at the terrace's SW corner (aerial obliques: a tall brick pier at the S bar's E end): 53 points z 26.2-26.9
# (p50 26.68) over u 337.05-338.80, v 125.99-127.96, densest u 337.05-338.6, v 126.0-127.3.
# Export pass fix (REVIEW.md low 4): the lot pano shows the W face narrower than the 1.0 m steel door beside it; the
# lidar footprint includes the cap overhang and smear, so the shaft is trimmed to v 126.2-127.1 (0.9 m).
PIER = dict(u0=337.00, u1=338.60, v0=126.20, v1=127.10, z1=26.75)
# Export pass fix (REVIEW.md low 3): the court fascia band starts ~0.3 m over the man-door heads and the garage heads
# almost touch it (court-mouth panos), so its underside is 22.18 on both bars (was 22.30 / 22.35); tops stay lidar.
BAND_Z0 = 22.18

# Not modelled (NOTES.md): the shrubs and trees on the terrace (crowns 25-35 over u 338-352), the roll-off dumpsters in the
# court (z ~21.5 over u 323-331, v 139-145), the low object W of the N bar (z 21.4 at u 309-311, v 145-150), cars.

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
    "MAT_BrickRed": ((0.42, 0.17, 0.12, 1), 0.85, 0.0),       # garage bar walls + SE pier: red brick (Street View Nov 2020)
    "MAT_Concrete": ((0.72, 0.66, 0.55, 1), 0.8, 0.0),        # fascia band / coping on both bars and the terrace walls:
                                                              # cream / beige precast concrete (Street View Nov 2020)
    "MAT_RoofMembrane": ((0.30, 0.27, 0.24, 1), 0.9, 0.0),    # bar roofs: dark, stained flat membrane (Google aerial)
    "MAT_GreenRoof": ((0.22, 0.28, 0.14, 1), 0.95, 0.0),      # terrace top: soil, grass and shrubs (Google aerial)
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


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0):
    verts = [(*G(u, v), z) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return add_mesh(name, verts, faces, mats, [side_mat, top_mat, side_mat, side_mat, side_mat, side_mat])


def add_prism(name, ring_uv, z0, z1, mats, top_mat=0, side_mat=0):
    """closed vertical prism over a simple polygon given CCW in (u, v); top face gets top_mat."""
    n = len(ring_uv)
    verts = [(*G(u, v), z0) for u, v in ring_uv] + [(*G(u, v), z1) for u, v in ring_uv]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    fm = [side_mat, top_mat]
    for i in range(n):
        k = (i + 1) % n
        faces.append([i, k, n + k, n + i])
        fm.append(side_mat)
    return add_mesh(name, verts, faces, mats, fm)


def add_ring(name, u0, u1, v0, v1, z0, z1, d, sides, mats):
    """coping / parapet strips of depth d along the named edges ('S', 'N', 'W', 'E') of a rectangle, as boxes."""
    for sd in sides:
        if sd == "S":
            add_box(f"{name}_S", u0, u1, v0, v0 + d, z0, z1, mats)
        elif sd == "N":
            add_box(f"{name}_N", u0, u1, v1 - d, v1, z0, z1, mats)
        elif sd == "W":
            add_box(f"{name}_W", u0, u0 + d, v0 + ("S" in sides) * d, v1 - ("N" in sides) * d, z0, z1, mats)
        elif sd == "E":
            add_box(f"{name}_E", u1 - d, u1, v0 + ("S" in sides) * d, v1 - ("N" in sides) * d, z0, z1, mats)


S, N, T = SOUTH, NORTH, TER
z_g_s = ground_min(rect(S["u0"], S["u1"], S["v0"], S["v1"])) - 1.0
z_g_n = ground_min(rect(N["u0"], N["u1"], N["v0"], N["v1"])) - 1.0
z_g_t = ground_min(rect(T["u0"], T["u1"], T["v0"], T["v1"])) - 1.0

# ---- the two garage bars: brick boxes with a roof membrane top, and the cream concrete coping / fascia band ----
add_box("M_Bar_S", S["u0"], S["u1"], S["v0"], S["v1"], z_g_s, S["roof"], ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
add_ring("M_Bar_S_Coping", S["u0"], S["u1"], S["v0"], S["v1"], BAND_Z0, S["coping"], CP, "SNW", ["MAT_Concrete"])
add_box("M_Bar_N", N["u0"], N["u1"], N["v0"], N["v1"], z_g_n, N["roof"], ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
add_ring("M_Bar_N_Fascia", N["u0"], N["u1"], N["v0"], N["v1"], BAND_Z0, N["coping"], CP, "SW", ["MAT_Concrete"])

# ---- the E terrace: earth fill held by concrete walls; the W wall steps back 3.25 m along the court ----
ring = [(T["u0"], T["v0"]), (T["u1"], T["v0"]), (T["u1"], T["v1"]), (T["u0"], T["v1"]),
        (T["u0"], N["v0"]), (T["uc"], N["v0"]), (T["uc"], S["v1"]), (T["u0"], S["v1"])]
add_prism("M_Terrace", ring, z_g_t, T["top"], ["MAT_Concrete", "MAT_GreenRoof"], top_mat=1)
zw0 = T["top"] - 0.30
add_box("M_TerraceWall_S", T["u0"], T["u1"], T["v0"], T["v0"] + WT, zw0, T["wall"], ["MAT_Concrete"])
add_box("M_TerraceWall_WS", T["u0"], T["u0"] + WT, T["v0"] + WT, S["v1"], zw0, T["wall"], ["MAT_Concrete"])
# court-side parapets sit on the terrace, flush with the court faces (facade pass fix: they were 0.4 m proud into the
# court; the lidar return walls are at v 134-134.5 and 146-146.5, i.e. behind the faces v 134.65 / 145.90)
add_box("M_TerraceWall_CS", T["u0"] + WT, T["uc"], S["v1"] - WT, S["v1"], zw0, T["wall"], ["MAT_Concrete"])
add_box("M_TerraceWall_C", T["uc"], T["uc"] + WT, S["v1"] - WT, N["v0"] + WT, zw0, T["wall"], ["MAT_Concrete"])
add_box("M_TerraceWall_CN", T["u0"] + WT, T["uc"], N["v0"], N["v0"] + WT, zw0, T["wall"], ["MAT_Concrete"])
add_box("M_TerraceWall_WN", T["u0"], T["u0"] + WT, N["v0"], T["v1"], zw0, T["wall"], ["MAT_Concrete"])

add_box("M_TerraceWall_SE", PIER_E["u0"], PIER_E["u1"], PIER_E["v0"], PIER_E["v1"], zw0, PIER_E["z1"], ["MAT_Concrete"])

# ---- brick pier at the terrace's SW corner ----
add_box("M_Pier_SE", PIER["u0"], PIER["u1"], PIER["v0"], PIER["v1"], z_g_s, PIER["z1"], ["MAT_BrickRed"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND S", round(z_g_s, 2), "N", round(z_g_n, 2), "TERRACE", round(z_g_t, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
