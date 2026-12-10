# 1016 Devonshire Road (CMU-owned house, 1920, brick; OSM way/544174660) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1016 > DEVONSHIRE_1016_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1016.blend \
#       --python blender/reference/devonshire_1016/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1016/ref.json with
# src/fit.py + src/edges.py (roof planes and their edge percentiles) and src/grid.py (z maps); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +0.9 deg (CCW) about O = (125, 197) so that u ~ x and v ~ y near the house:
#       u = (x-125) cos + (y-197) sin + 125,  v = -(x-125) sin + (y-197) cos + 197.
#       The roof planes ascend at 0.2..2.1 deg off the axes (fit.py) and the OSM outline is drawn at 0.9 deg.
#   +u = east (front, Devonshire Rd), +v = north (toward 1012 Devonshire).
#   The OSM outline puts the north block 1.9 m too far north (OSM N wall y 205.1, lidar N eave v 203.45); its S and
#   E edges agree with the lidar to ~0.3 m. The lidar wins.
# Building (Street View Sep 2023, Google 3D): a two-storey Colonial Revival house in two hipped parts.
#   North block: red brick, 2 storeys, hipped roof (35 deg) with a short E-W ridge; exterior brick chimney on the W wall.
#   South wing: set back 3 m from the front, low-pitch (18 deg) hipped roof whose ridge runs N into the north block's
#   S slope; ground floor brick with the garage (2 dark doors) on the street side, upper storey white lap siding.
#   A small gabled dormer (white, window facing S) sits in the valley on the S wing's E slope.
#   A one-storey flat-roofed back entry on the W side, under the S wing's W eave.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1016", "DEVONSHIRE_1016", "DEVONSHIRE_1016_MASSING"

TH = 0.9
OX, OY = 125.0, 197.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    du, dv = u - OX, v - OY
    return (OX + du * _c - dv * _s, OY + du * _s + dv * _c)


# ---------------- measured lines (grid G) ----------------
# North block hip roof (edges.py): N plane z = 157.468 + 0.0027 u - 0.7052 v (209 inliers, 35 deg),
# E plane z = 103.069 - 0.6730 u - 0.0011 v (139), W plane z = -70.631 + 0.7061 u - 0.0020 v (70).
# Eave edges (inlier p0.5 / p99.5): N v 203.38, E u 131.40, W u 121.14; S eave v 195.52 (E of the S wing).
# Ridge: raw max 17.03-17.07 over u 124.6-127.6 at v 199.25-199.67; plane intersection 17.12 at v 199.475.
# All four eaves are at z 14.36-14.48.
NB = dict(u0=121.05, u1=131.45, v0=195.50, v1=203.45, ze=14.38, zr=17.12, vr=199.475, ur0=124.85, ur1=127.40)
# Walls 0.30 m inside the eave line (Street View: tight boxed eaves).
NBW = dict(u0=121.35, u1=131.15, v0=195.80, v1=203.15)
# South wing hip roof: W plane z = -27.084 + 0.3302 u + 0.0094 v (167 inliers, 18 deg), E plane z = 57.307 - 0.3346 u
# (150), S plane z = -45.275 - 0.0061 u + 0.3197 v (94). Eaves: W u 120.17, E u 128.42, S v 189.19, all z 14.40-14.45.
# Ridge u 124.32, z 15.77 (W/E intersection) from the S hip apex v 193.31 N to where it dies into the north block's
# S slope (v 197.52). Its W and E eaves end on the north block's S eave line.
SW_ = dict(u0=120.20, u1=128.42, v0=189.20, ze=14.42, ur=124.32, zr=15.77, vr0=193.31)
SWW = dict(u0=120.50, u1=128.12, v0=189.50, v1=NBW["v0"] + 0.05)
Z_FLOOR2 = 11.40            # facade pass: underside of the upper storey (Street View head-on: siding from ~11.45 over a
                            # white header band; garage door heads ~11.12). Brick ground floor below, white lap siding above
# Facade pass (Street View Sep 2023, head-on + SE oblique): the S wing's ground floor (garage front) is set back under a
# garrison overhang of the siding upper storey. The side door on the north block's S wall shows W of the siding corner from
# the SE, and the garage doors read ~8 % smaller than the siding at the same width scale: front ground face at u 127.35.
GAR_U = 127.35
# Exterior W chimney (raw returns z 17.6-18.0, median 17.91): u 120.86-121.42, v 198.68-200.10. Export pass (review):
# brick top 17.95 so the concrete cap top lands at 18.01, the highest return; no flue tile above it.
CHIM = dict(u0=120.75, u1=NBW["u0"] + 0.05, v0=198.60, v1=200.18, z1=17.95)
# Back entry (one storey, flat roof): returns z 12.02-12.15 (12.4 at the N wall) at u 119.59-121.22, v 193.64-197.53.
BACK = dict(u0=119.55, u1=NBW["u0"] + 0.05, v0=193.55, v1=197.60, z1=12.12)
# Dormer in the valley on the S wing's E slope (front faces S): returns peak 16.6-16.7 at u 126.0-126.25 over
# v 196.5-198.5; cheeks ~16.15 at u 125.35 / 127.15 (ptcheck: returns 16.16 at u 127.1, 15.73 = S wing slope at
# u 125.3); front face v ~196.0 (Google 3D from S: small white gable dormer with one window).
DORM = dict(u0=125.35, u1=127.15, uc=126.20, v0=196.05, v1=198.95, zc=16.15, zp=16.68)

# Not modelled here (NOTES.md): a low roof (z 12.4-12.9) between this house and 1020 at u 127.5-130.5, v 187.5-190.7
# (outside the OSM outline, under the shared driveway's edge; probably 1020's side canopy), and the trees
# (NW crowns to z 25, street trees E).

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
    "MAT_Brick": ((0.42, 0.17, 0.13, 1), 0.9, 0.0),             # red brick (Street View Sep 2023): north block,
                                                                 # S wing ground floor, chimney; shared hero name
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),       # grey asphalt shingle; shared with the other houses
    "MAT_SidingWhite": ((0.80, 0.80, 0.77, 1), 0.8, 0.0),        # white lap siding: S wing upper storey, dormer,
                                                                 # back entry (colour unverified), soffits
    "MAT_RoofMembraneDark": ((0.17, 0.17, 0.18, 1), 0.85, 0.0),  # export pass: the back entry's flat roof (shared name)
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


def add_extrude(name, poly, a0, a1, axis, mats, cap_mat=0, side_mats=None):
    """prism: closed polygon `poly` of (s, z) in the plane across `axis`, extruded along it from a0 to a1.
    axis 'u': s = v, extruded along u.  axis 'v': s = u, extruded along v."""
    n = len(poly)

    def P(a, s, z):
        return (*G(a, s), z) if axis == "u" else (*G(s, a), z)

    verts = [P(a0, s, z) for s, z in poly] + [P(a1, s, z) for s, z in poly]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    fm = [cap_mat, cap_mat]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, n + k2, n + k])
        fm.append(side_mats[k] if side_mats else 0)
    return add_mesh(name, verts, faces, mats, fm)


FASCIA = 0.18       # eave edge thickness (fascia + boxed soffit); soffit faces are white


def add_roof(name, ring, tops, top_faces, mats=("MAT_RoofShingle", "MAT_SidingWhite")):
    """roof solid: `ring` = eave outline [(u, v)] at the eave z (z per point in ring_z), extruded down FASCIA for the
    fascia, flat soffit underneath; `tops` = extra apex points (u, v, z); top_faces = loops over indices where
    0..n-1 are the eave-ring points (top) and n.. are the apex points."""
    n = len(ring)
    verts = [(*G(u, v), z) for u, v, z in ring]                      # eave ring (top of the fascia)
    verts += [(*G(u, v), z) for u, v, z in tops]                     # apexes
    nb = len(verts)
    verts += [(*G(u, v), z - FASCIA) for u, v, z in ring]            # soffit ring
    faces, fm = [], []
    for f in top_faces:
        faces.append(f)
        fm.append(0)
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, nb + k2, nb + k])                       # fascia
        fm.append(1)
    faces.append([nb + k for k in range(n)][::-1])                   # soffit
    fm.append(1)
    return add_mesh(name, verts, faces, list(mats), fm)


z_ground = ground_min(rect(NBW["u0"], NBW["u1"], NBW["v0"], NBW["v1"]))
z_ground_s = ground_min(rect(SWW["u0"], SWW["u1"], SWW["v0"], SWW["v1"]))
z_ground_b = ground_min(rect(BACK["u0"], BACK["u1"], BACK["v0"], BACK["v1"]))
z_base = min(z_ground, z_ground_s, z_ground_b) - 0.5

# --- north block: brick walls up to the soffit, hipped roof
N = NB
add_box("M_North_Walls", NBW["u0"], NBW["u1"], NBW["v0"], NBW["v1"], z_base, N["ze"] - FASCIA + 0.02, ["MAT_Brick"])
ze = N["ze"]
add_roof("M_North_Roof",
         [(N["u0"], N["v0"], ze), (N["u1"], N["v0"], ze), (N["u1"], N["v1"], ze), (N["u0"], N["v1"], ze)],
         [(N["ur0"], N["vr"], N["zr"]), (N["ur1"], N["vr"], N["zr"])],
         [[0, 1, 5, 4],          # S slope
          [1, 2, 5],             # E hip
          [2, 3, 4, 5],          # N slope
          [3, 0, 4]])            # W hip

# --- exterior chimney on the W wall (from the ground; passes through the W eave)
add_box("M_Chimney_W", CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], z_base, CHIM["z1"], ["MAT_Brick"])

# --- south wing: brick ground floor, white siding upper storey; low hipped roof whose ridge runs into the
# north block's S slope. Its north edge (eaves NW/NE and the ridge end) is set 0.05 m N of the valley so the
# closing face stays just under the north block's S slope.
S = SW_
pitch_ns = (N["zr"] - N["ze"]) / (N["vr"] - N["v0"])                          # north block S slope
v_eave_n = N["v0"] + (S["ze"] - N["ze"]) / pitch_ns + 0.05                    # 195.61
v_ridge_n = N["vr"] - (N["zr"] - S["zr"]) / pitch_ns + 0.05                   # 197.57
add_box("M_South_Walls", SWW["u0"], GAR_U, SWW["v0"], SWW["v1"], z_base, Z_FLOOR2, ["MAT_Brick"])
add_box("M_South_Walls_Upper", SWW["u0"], SWW["u1"], SWW["v0"], SWW["v1"], Z_FLOOR2, S["ze"] - FASCIA + 0.02,
        ["MAT_SidingWhite"])
add_roof("M_South_Roof",
         [(S["u0"], S["v0"], S["ze"]), (S["u1"], S["v0"], S["ze"]), (S["u1"], v_eave_n, S["ze"]),
          (S["u0"], v_eave_n, S["ze"])],
         [(S["ur"], S["vr0"], S["zr"]), (S["ur"], v_ridge_n, S["zr"])],
         [[0, 1, 4],             # S hip
          [1, 2, 5, 4],          # E slope
          [2, 3, 5],             # N closing face (under the north block's S slope)
          [3, 0, 4, 5]])         # W slope

# --- dormer (S-facing gable) in the valley on the S wing's E slope; bottom buried in the roofs
D = DORM
Z_DORM_BOT = 14.70          # export pass (review): below both roofs at the front plane (wing E slope 14.76 at u 127.15)
add_extrude("M_Dormer", [(D["u0"], Z_DORM_BOT), (D["u1"], Z_DORM_BOT), (D["u1"], D["zc"]), (D["uc"], D["zp"]), (D["u0"], D["zc"])],
            D["v0"], D["v1"], "v", ["MAT_SidingWhite", "MAT_RoofShingle"], cap_mat=0, side_mats=[0, 0, 1, 1, 0])

# --- one-storey back entry on the W side (flat roof)
add_box("M_BackEntry", BACK["u0"], BACK["u1"], BACK["v0"], BACK["v1"], z_base, BACK["z1"],
        ["MAT_SidingWhite", "MAT_RoofMembraneDark"], top_mat=1)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND north", round(z_ground, 2), "south", round(z_ground_s, 2), "back", round(z_ground_b, 2),
      "base", round(z_base, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
