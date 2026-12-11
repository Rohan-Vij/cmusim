# 1004 Devonshire Road (CMU-owned house, 1940; OSM way/544174669) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1004 > DEVONSHIRE_1004_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1004.blend \
#       --python blender/reference/devonshire_1004/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1004/ref.json with
# src/edges.py (robust roof planes + inlier edge percentiles) and src/grid.py (z maps); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +0.9 deg (CCW) about O = (122.5, 233) so that u ~ x and v ~ y near the house:
#       u = (x-122.5) cos + (y-233) sin + 122.5,  v = -(x-122.5) sin + (y-233) cos + 233.
#       The roof planes' cross-slope terms are < 0.01 in this grid (edges.py); the OSM outline is drawn at 0.94 deg.
#   +u = east (front, Devonshire Rd), +v = north (Fifth Ave).
#   The OSM outline (v 227.7-237.9, u 117.9-127.1) puts the S wall 1.7 m too far north: the lidar S eave is at v 226.0
#   (300 inliers on one 28 deg plane from v 226.0 to the ridge). Its N and E/W edges agree to ~0.3 m. The lidar wins.
# Building (Street View Sep 2023 from Devonshire Rd; Sep 2026 from Fifth Ave; Google 3D): a 1.5/2-storey Tudor-revival
# cottage over a raised basement, white-painted walls, dark grey shingle roofs:
#   S block: street-facing (E) gable, ridge E-W, 28 deg; gable ends E and W.
#   N wing: cross gable, ridge N-S, 27 deg, gable end N toward Fifth Ave (white lap siding, one attic window);
#       its ridge dies into the S block's N slope.
#   Entry gable: steep (54 deg) narrow front gable on the E face N of centre, arched front door, black awning.
#   Garage projection: NE corner, basement-level garage door off the driveway (which drops to ~6.5 toward the NE),
#       one storey above it, low shed roof (22 deg) falling E, under the N wing's E eave.
#   Exterior chimney on the W side where the N wing meets the S block.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1004", "DEVONSHIRE_1004", "DEVONSHIRE_1004_MASSING"

TH = 0.9
OX, OY = 122.5, 233.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    du, dv = u - OX, v - OY
    return (OX + du * _c - dv * _s, OY + du * _s + dv * _c)


# ---------------- measured lines (grid G) ----------------
# S block gable (edges.py): S plane z = -107.550 + 0.0009 u + 0.5381 v (300 inliers, 28.3 deg),
# N plane (E of the N wing) z = 141.383 + 0.0008 u - 0.5430 v (153 inliers, 28.5 deg).
# Eaves (inlier p0.5 / p99.5): S v 226.01 (z 14.17 on the plane), N v 234.42 (z 14.18); gable rakes W u 118.30
# (inlier p0.5 118.35), E u 127.00 (p99.5 126.99). Ridge: plane intersection v 230.25 z 16.45; raw maxima 16.38-16.42
# over u 119.8-126.0 at v 229.97-230.33 -> 16.42.
SB = dict(u0=118.30, u1=127.00, v0=226.00, v1=234.42, zs=14.17, zn=14.18, vr=230.25, zr=16.42)
# Walls 0.25 m inside the eaves (tight boxed eaves, Street View) and 0.10 m inside the rakes.
SBW = dict(u0=118.40, u1=126.90, v0=226.25, v1=234.17)
# N wing gable: W plane z = -44.715 + 0.5155 u - 0.0082 v (135 inliers, 27.3 deg), E plane z = 80.151 - 0.5127 u
# - 0.0074 v (118, 27.1 deg). Eaves W u 117.79 (z 14.13), E u 125.37 (z 14.13); ridge u 121.60 z 16.06 (plane
# intersection at v 235); N gable rake v 237.70 (plane inliers to p99.5 v 237.62-237.64, roof-height returns
# z >= 13.8 to v 237.8; the returns below 13.8 at v 237.4-237.8 are the N gable wall face and the hedge). The ridge meets the S block's N slope at
# v 230.80 (141.383 - 0.543 v = 16.06). S end of its eaves: v 231.15, against the chimney (W) and inside the S block.
NW_ = dict(u0=117.79, u1=125.37, v0=231.15, v1=237.70, ze=14.13, ur=121.60, zr=16.06, vr0=230.80)
NWW = dict(u0=118.04, u1=125.12, v0=231.20, v1=237.52)
# Entry gable (front, E): S plane z = -290.751 - 0.1209 u + 1.3803 v (18), N plane z = 328.872 + 0.0491 u - 1.3817 v
# (50), both 54 deg. Ridge v 232.24 (intersection z 14.30 at u 128; raw max 14.17-14.2 -> 14.22). Eaves v 230.06
# (z 11.42) and v 234.42 (z 11.30) -> 11.35. Front (E) rake u 128.95 (inlier p99.5 128.88-128.98).
EN = dict(u0=126.80, u1=128.95, v0=230.06, v1=234.42, ze=11.35, vr=232.24, zr=14.22)
ENW = dict(u0=126.85, u1=128.85, v0=230.25, v1=234.23)
# Garage projection shed roof: z = 64.291 - 0.4072 u - 0.0034 v (29 inliers, 22 deg) over u 125.45-127.44,
# v 234.38-235.95 (a street tree hides the rest; min-z map shows the roof at 11.7-12.1 to v 237.0 and grade-level
# returns 9.0 from v 237.5). High edge against the N wing E wall, eave E u 127.45 z 11.59.
GA = dict(u0=NWW["u1"] - 0.02, u1=127.45, v0=234.00, v1=237.50)
GAW_U1 = 127.30


def shed_z(u):
    return 64.291 - 0.4072 * u - 0.0034 * 235.8


# Exterior chimney, W side: returns z 16.87-16.92 at u 117.52-118.11, v 231.30-231.80. Body top 16.89 so that the
# cap (facades.py, z1 - 0.02 .. z1 + 0.04) tops out at 16.93 (review defect 7). S face at v 231.14, 1 cm S of the N
# wing roof's S closing face (v 231.15), so the two are no longer coplanar (review defect 5).
CHIM = dict(u0=117.42, u1=SBW["u0"] + 0.05, v0=231.14, v1=231.95, z1=16.89)

# Not modelled (NOTES.md): evergreen hedge / arborvitae and trees on the terraced bank N of the house (v 238-247,
# returns z 11-14), the front-lawn and street trees (z 19-25), the W yard trees (z 18-24).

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
    "MAT_PaintedMasonry": ((0.86, 0.85, 0.81, 1), 0.85, 0.0),   # white-painted walls (Street View Sep 2023, E front);
                                                                 # shared name. Facade pass: brick vs siding per face
    "MAT_SidingWhite": ((0.80, 0.80, 0.77, 1), 0.8, 0.0),        # white lap siding: N wing (Sep 2026, N gable), soffits
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),       # dark grey asphalt shingle; shared with the other houses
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


FASCIA = 0.18       # eave edge thickness (fascia + boxed soffit); fascia/soffit faces are white


def add_roof(name, ring, tops, top_faces, top_mats, mats):
    """roof solid: `ring` = eave outline [(u, v, z)] (top of the fascia), extruded down FASCIA for the fascia, flat
    soffit underneath; `tops` = apex points (u, v, z); top_faces = loops over indices where 0..n-1 are the ring points
    and n.. the apexes; top_mats = slot per top face. Fascia + soffit use slot 1."""
    n = len(ring)
    verts = [(*G(u, v), z) for u, v, z in ring]
    verts += [(*G(u, v), z) for u, v, z in tops]
    nb = len(verts)
    verts += [(*G(u, v), z - FASCIA) for u, v, z in ring]
    faces, fm = [], []
    for f, tm in zip(top_faces, top_mats):
        faces.append(f)
        fm.append(tm)
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, nb + k2, nb + k])
        fm.append(1)
    faces.append([nb + k for k in range(n)][::-1])
    fm.append(1)
    return add_mesh(name, verts, faces, list(mats), fm)


z_ground_s = ground_min(rect(SBW["u0"], SBW["u1"], SBW["v0"], SBW["v1"]))
z_ground_n = ground_min(rect(NWW["u0"], NWW["u1"], NWW["v0"], NWW["v1"]))
z_ground_g = ground_min(rect(NWW["u1"], GAW_U1, GA["v0"], GA["v1"]))
z_base = min(z_ground_s, z_ground_n, z_ground_g) - 0.5

ROOF_MATS = ("MAT_RoofShingle", "MAT_SidingWhite", "MAT_PaintedMasonry")

# --- S block: painted walls up to the soffit, street-facing gable roof (gable triangles = slot 2)
S = SB
add_box("M_SouthBlock_Walls", SBW["u0"], SBW["u1"], SBW["v0"], SBW["v1"], z_base, min(S["zs"], S["zn"]) - FASCIA + 0.02,
        ["MAT_PaintedMasonry"])
add_roof("M_SouthBlock_Roof",
         [(S["u0"], S["v0"], S["zs"]), (S["u1"], S["v0"], S["zs"]), (S["u1"], S["v1"], S["zn"]), (S["u0"], S["v1"], S["zn"])],
         [(S["u0"], S["vr"], S["zr"]), (S["u1"], S["vr"], S["zr"])],
         [[0, 1, 5, 4],          # S slope
          [1, 2, 5],             # E gable
          [2, 3, 4, 5],          # N slope
          [3, 0, 4]],            # W gable
         [0, 2, 0, 2], ROOF_MATS)

# --- N wing: cross gable, ridge N-S, gable end N; its S end (eaves at v 231.15, ridge at 230.80) closes inside the
# S block's N slope (S block roof at the closing face: z >= 15.87 > the wing's 16.06 ridge only S of v 230.8).
N = NW_
add_box("M_NorthWing_Walls", NWW["u0"], NWW["u1"], NWW["v0"], NWW["v1"], z_base, N["ze"] - FASCIA + 0.02,
        ["MAT_SidingWhite"])
add_roof("M_NorthWing_Roof",
         [(N["u0"], N["v0"], N["ze"]), (N["u1"], N["v0"], N["ze"]), (N["u1"], N["v1"], N["ze"]), (N["u0"], N["v1"], N["ze"])],
         [(N["ur"], N["vr0"], N["zr"]), (N["ur"], N["v1"], N["zr"])],
         [[0, 4, 5, 3],          # W slope
          [1, 2, 5, 4],          # E slope
          [2, 3, 5],             # N gable
          [0, 1, 4]],            # S closing face (inside the S block roof)
         [0, 0, 1, 0], ("MAT_RoofShingle", "MAT_SidingWhite"))

# --- entry gable on the E front (steep, low eaves); W end buried in the S block's E wall
E = EN
add_box("M_Entry_Walls", ENW["u0"], ENW["u1"], ENW["v0"], ENW["v1"], z_base, E["ze"] - FASCIA + 0.02, ["MAT_PaintedMasonry"])
add_roof("M_Entry_Roof",
         [(E["u0"], E["v0"], E["ze"]), (E["u1"], E["v0"], E["ze"]), (E["u1"], E["v1"], E["ze"]), (E["u0"], E["v1"], E["ze"])],
         [(E["u0"], E["vr"], E["zr"]), (E["u1"], E["vr"], E["zr"])],
         [[0, 1, 5, 4],          # S slope
          [1, 2, 5],             # E gable (front)
          [2, 3, 4, 5],          # N slope
          [3, 0, 4]],            # W gable (inside the S block)
         [0, 2, 0, 2], ROOF_MATS)

# --- garage projection (NE): basement garage + one storey, shed roof falling E; closed body under the sloped roof
zb_hi, zb_lo = shed_z(GA["u0"]) - FASCIA + 0.02, shed_z(GAW_U1) - FASCIA + 0.02
add_extrude("M_Garage_Body", [(GA["u0"], z_base), (GAW_U1, z_base), (GAW_U1, zb_lo), (GA["u0"], zb_hi)],
            SBW["v1"] - 0.05, NWW["v1"] - 0.02, "v", ["MAT_PaintedMasonry"])
add_extrude("M_Garage_Roof",
            [(GA["u0"], shed_z(GA["u0"]) - FASCIA), (GA["u1"], shed_z(GA["u1"]) - FASCIA),
             (GA["u1"], shed_z(GA["u1"])), (GA["u0"], shed_z(GA["u0"]))],
            GA["v0"], GA["v1"], "v", ["MAT_RoofShingle", "MAT_SidingWhite"], cap_mat=1, side_mats=[1, 1, 0, 1])

# --- exterior chimney on the W side (from the ground; passes the N wing's W eave)
add_box("M_Chimney_W", CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], z_base, CHIM["z1"], ["MAT_PaintedMasonry"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND south", round(z_ground_s, 2), "north", round(z_ground_n, 2), "garage", round(z_ground_g, 2),
      "base", round(z_base, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
