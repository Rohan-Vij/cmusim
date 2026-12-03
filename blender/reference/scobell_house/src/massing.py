# Scobell House (5120 Margaret Morrison St / OSM way/27591482) massing for CMU Sim.
# Re-runnable; rebuilds SCOBELL_HOUSE > SCOBELL_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/scobell_house.blend \
#       --python blender/reference/scobell_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/scobell_house/ref.json with
# src/fit.py, src/walls.py, src/zgrid.py, src/demgrid.py and src/roofplanes.py (TH = 28.96); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +28.96 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs ALONG the bar (ENE, larger u = east), v ACROSS it
#       (larger v = north, NNW, toward the lawn and Margaret Morrison St). At 28.96 deg the 3D plane fits of both
#       roof slopes have dz/du = -0.0002 (the ridge is level and parallel to u to < 0.01 m over 35 m).
# Building: a WHeSco-community residence hall (with Welch and Henderson), ground + three floors per CMU Housing.
# A plain rectangular bar, 35.35 x 9.90 m at the walls, under one symmetric gable roof (26.5 deg) whose ridge runs
# the full length; gable ends face WSW (Skibo Dr path) and ENE. Eaves overhang 1.0 m, rakes 0.9 m. No chimneys,
# dormers or penthouses in the lidar. A steel fire escape on the W gable and a low object at the N wall's E end
# are left to the facade pass (NOTES.md).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "scobell_house", "SCOBELL_HOUSE", "SCOBELL_HOUSE_MASSING"

TH = 28.96
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Gable roof (src/roofplanes.py): planes on raw points (tree crown over the N eave at u 238.5-245 excluded,
# 0.25 m outlier trim): N slope -0.5018 (26.6 deg) rms 0.031 over 3525 pts, S slope +0.4969 (26.4 deg) rms 0.036
# over 2896 pts; they meet at v -597.10, z 38.16. Raw ridge points (|v - vR| < 0.4) p50 38.04 / p95 38.12 /
# p99 38.14; ridge p95 per 4 m along u 38.08..38.12 (level).
# Eave edges (fit.py edge u, z 34.6-36.2): N extreme v -591.09..-591.32 where no crown hangs over, taken -591.15;
#   S extreme -602.93..-603.26, taken -603.06. Ridge v = (N + S) / 2 = -597.105: the roof is symmetric.
# Rakes (fit.py edge v, z 34.6-38.5): W extreme u 220.75..220.96 (median 220.85), E 257.78..258.07 (258.02).
#   The OSM outline traces the roof edge (u 220.9..257.9, v -601.85..-590.3), not the walls.
ROOF = dict(u0=220.85, u1=258.02, v0=-603.06, v1=-591.15, vr=-597.10, ridge=38.13, t=0.28)
SN, SS = 0.5018, 0.4969          # slope fall per metre (N, S)

# Walls (src/walls.py, wall-face returns under the eaves, z 26.5-34.6): N face v -592.15 (peak -592.3..-592.1,
# 595 returns), S -602.05 (peak -602.2..-601.9, 601 returns), W u 221.75 (peak 221.5-221.9, the fire escape
# returns lie at 220.3-221.5), E u 257.10 (peak 256.9-257.2). Overhangs: 1.00 (N), 1.01 (S), 0.90 (W), 0.92 (E).
WALL = dict(u0=221.75, u1=257.10, v0=-602.05, v1=-592.15)

# Not modelled (lidar-checked, NOTES.md): the W-gable steel fire escape (landings at z 26.9 / 29.8 / 32.7,
# u 220.4-221.5, v -596.3..-597.9; flights at v -598..-599.6): open steelwork for the facade pass; a 2.7 m high
# domed object against the N wall at u 252.1-255.7, v -592.1..-588.8 (z 26.2-27.4, rough, rms 0.37 to a plane:
# shrub or a small gabled entrance canopy, check Street View); tree crowns over the N lawn (to 43.0) hanging over
# the N eave at u 236-247 and 251-254; low returns 5 m E of the E gable (z 26.3-26.9, 1.5 m over grade: fence /
# shrubs); the slope W of the W gable (z 29-31, DEM 26-28: shrubs on the bank).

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
    "MAT_BuffBrick": ((0.80, 0.72, 0.56, 1), 0.85, 0.0),     # walls: buff / tan brick (Street View Sep 2022, facade
                                                              # pass; shared name + colour with Baker)
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),   # gable roof: grey shingle (Google top-down)
    "MAT_Soffit": ((0.80, 0.78, 0.74, 1), 0.85, 0.0),        # eave / rake underside and fascia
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


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def roof_z(v):
    """top surface of the gable roof at v (planes through the ridge line)."""
    R = ROOF
    return R["ridge"] - (SN * (v - R["vr"]) if v >= R["vr"] else SS * (R["vr"] - v))


def add_prism_u(name, sec, u0, u1, mats, side_mats=None, cap_mat=0):
    """Extrude a convex (v, z) section along u0..u1 (end caps are single n-gons; pass a convex section)."""
    n = len(sec)
    verts = [(*G(u0, v), z) for v, z in sec] + [(*G(u1, v), z) for v, z in sec]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    fm = [cap_mat, cap_mat]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, n + i, n + j, j])
        fm.append(side_mats[i] if side_mats else 0)
    return add_mesh(name, verts, faces, mats, fm)


# ---- walls: pentagonal prism (gable walls rise to the roof underside; tops 0.05 into the roof slab) ----
R, Wl = ROOF, WALL
z_ground = ground_min([G(u, v) for u, v in rect(Wl["u0"], Wl["u1"], Wl["v0"], Wl["v1"])]) - 1.0
under = lambda v: roof_z(v) - R["t"] + 0.05
sec = [(Wl["v0"], z_ground), (Wl["v1"], z_ground), (Wl["v1"], under(Wl["v1"])), (R["vr"], under(R["vr"])),
       (Wl["v0"], under(Wl["v0"]))]
add_prism_u("M_Walls", sec, Wl["u0"], Wl["u1"], ["MAT_BuffBrick"])

# ---- gable roof slab: two sloped slabs (thickness t measured vertically), closed, rakes + eaves overhanging ----
# Two convex quads-in-section (S half, N half) sharing the ridge line; face material 0 = shingle (top),
# 1 = soffit (underside, fascia, rake ends).
t = R["t"]
zr = R["ridge"]
secS = [(R["v0"], roof_z(R["v0"]) - t), (R["vr"], zr - t), (R["vr"], zr), (R["v0"], roof_z(R["v0"]))]
secN = [(R["vr"], zr - t), (R["v1"], roof_z(R["v1"]) - t), (R["v1"], roof_z(R["v1"])), (R["vr"], zr)]
add_prism_u("M_Roof_S", secS, R["u0"], R["u1"], ["MAT_RoofShingle", "MAT_Soffit"], side_mats=[1, 1, 0, 1], cap_mat=1)
add_prism_u("M_Roof_N", secN, R["u0"], R["u1"], ["MAT_RoofShingle", "MAT_Soffit"], side_mats=[1, 1, 0, 1], cap_mat=1)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "EAVE N/S", round(roof_z(R["v1"]), 2), round(roof_z(R["v0"]), 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
