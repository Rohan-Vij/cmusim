# Spirit House (CMU housing, 5170 Margaret Morrison St; OSM way/27591497) massing for CMU Sim.
# Re-runnable; rebuilds SPIRIT_HOUSE > SPIRIT_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/spirit_house.blend \
#       --python blender/reference/spirit_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/spirit_house/ref.json with
# src/edges.py (planes, eave edges, wall-face returns), src/dormers.py (dormer planes, chimney), src/planes.py
# (porch roof) and src/grid.py (z maps); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +29.5 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. +u = ENE (toward Woodlawn Apartments / Forbes Ave), +v = NNW (toward
#       Margaret Morrison St). The OSM outline is drawn at 25.0 deg, but both roof slopes give level contours only at
#       29-30 deg (contour.py: u of the z 28 contour drifts 0.5 m over 7 m at 25 deg, < 0.1 m at 29.5 deg); Margaret
#       Morrison St runs at 29.8 deg and Woodlawn Apartments at 29.1 deg. The OSM outline is also 3.4 m too far
#       toward the street at the rear: the main block is v -583.83..-570.40, OSM v -581.8..-566.7.
# Building: a 2.5-storey buff-brick house (1920) with a 42 deg front-gable roof (ridge along v, gable to the street),
# a full-height two-storey front porch under a low shed roof (arched brick loggia below, open porch above), a big shed
# wall dormer on each long side (E toward the front, W toward the rear) and a small chimney on the E dormer face.
# Street View (Margaret Morrison St, Nov 2024) and Google 3D (8 headings) confirm the forms.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "spirit_house", "SPIRIT_HOUSE", "SPIRIT_HOUSE_MASSING"

TH = 29.5
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls (wall-face returns z 19.5-25, medians per 0.5 m slice): W 407.5-407.7 -> 407.60, E 415.45-415.75 -> 415.60,
# S (rear) 51 returns at v -583.80..-583.86 -> -583.83, N (street gable, above the porch roof) 40 returns z 26.8-28.7 at
# v -570.30..-570.45 -> -570.40. The body is 8.00 x 13.43 m.
MAIN = dict(u0=407.60, u1=415.60, v0=-583.83, v1=-570.40)
# Main roof: E plane z = 393.03 - 0.8821 u (369 inliers, mad 0.04, 41.4 deg), W plane z = -336.41 + 0.8902 u (rear,
# 41.7 deg; the W front slope is 39.7 deg); ridge cap 134 points within 0.3 m of u 411.6: p90 29.92, p95 29.95.
# Eave edges (last roof point on each plane): E 415.70-416.10, median 415.85; W 407.20-407.70, median 407.40. Verge
# (gable rake) points end at v -570.05..-570.20 (N) and -584.03..-584.22 (S), i.e. 0.3 m past the gable walls.
RIDGE_U, RIDGE_Z = 411.62, 29.95
ROOF = dict(u0=407.40, u1=415.85, v0=-584.15, v1=-570.10)
SLOPE = 0.886                                  # mean of the two planes (41.5 deg)
Z_EAVE = RIDGE_Z - SLOPE * (RIDGE_U - ROOF["u0"])          # 26.21 (lidar eave points 26.2-26.3)
# E shed wall dormer (dormers.py: 287 inliers, mad 0.028): z = 140.516 - 0.2686 u (15 deg), springs from the ridge
# (meets the E slope at u 411.67, z 29.94) and runs out to its face in the E wall plane; its roof edge is at u 415.80,
# z 28.84 (points to 415.82). v -575.40..-570.45: its N cheek is flush with the street gable wall. The main eave and
# gutter carry on below it (returns z 26.2-26.5 at u 415.5-416.1 under the dormer face).
DORM_E = dict(u_in=RIDGE_U, u_face=MAIN["u1"], u_edge=415.80, v0=-575.40, v1=MAIN["v1"])
DORM_E_Z = lambda u: 140.516 - 0.2686 * u          # noqa: E731
# W shed wall dormer (268 inliers, mad 0.024): z = -89.820 + 0.2910 u (16 deg) from the ridge to u 407.45 (z 28.77);
# v -581.05..-575.15 (points v -581.11..-575.25; its N half is under the W tree canopy, which the DSM sees as 31-38 m).
DORM_W = dict(u_in=RIDGE_U, u_face=MAIN["u0"], u_edge=407.45, v0=-581.05, v1=-575.15)
DORM_W_Z = lambda u: -89.820 + 0.2910 * u          # noqa: E731
# Chimney on the E dormer face: 25 flat-topped returns z 29.93-30.13 (p50 30.04) over u 415.03-415.96, v -573.41..
# -572.22. No wall returns below it on the E face (415.45-415.75 down to z 19), so it is a stack through the dormer,
# not an outside chimney.
CHIM = dict(u0=415.05, u1=415.85, v0=-573.40, v1=-572.25, z1=30.05)
# Front porch (two storeys, full height to the main eave): shed roof z = -64.077 - 0.0130 u - 0.1686 v (194 inliers,
# 9.6 deg, falling to the street: 26.74 at the gable wall, 26.24 at the front edge). Roof points u 408.78..414.70,
# v front edge -567.45 (p1 -567.47). Pier returns z 19-23 at u 409.24-409.48, v -567.93..-568.10 (the NW pier) put the
# piers 0.5 m in from the roof edge on every side: u 409.25..414.25, front face v -567.95. The roof's W edge is under
# the canopy; it is set from the NW pier (+0.45 m overhang, the E side's measured overhang).
PORCH_ROOF = dict(u0=408.80, u1=414.70, v0=MAIN["v1"], v1=-567.45, t=0.30)
PORCH_Z = lambda u, v: -64.077 - 0.0130 * u - 0.1686 * v    # noqa: E731
PORCH = dict(u0=409.25, u1=414.25, v0=MAIN["v1"], v1=-567.95)

# Not modelled here (NOTES.md): the steel fire stair on the E side of the porch (u 414.3-416.5, v -566.8..-570),
# the brick steps and retaining walls from the sidewalk (landscape), the small tree in front of the porch, and the
# trees W and S of the house (crowns to z 39).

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
    "MAT_BrickBuff": ((0.55, 0.45, 0.32, 1), 0.9, 0.0),         # walls, porch piers, chimney: buff / tan brick
                                                                 # (Street View Nov 2024); same name + colour as Woodlawn
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),       # main roof + dormer roofs: dark grey shingle (3D);
                                                                 # shared name + colour with the other house heroes
    "MAT_SidingGrey": ((0.36, 0.37, 0.38, 1), 0.8, 0.0),         # street gable + dormer cheeks: grey shingle siding
    "MAT_RoofMembraneRed": ((0.55, 0.30, 0.24, 1), 0.8, 0.0),    # porch shed roof: red (Google top-down / 3D)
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


def add_topped(name, u0, u1, v0, v1, z0, ztop, mats, face_mats=None):
    """box with a flat bottom at z0 and a planar top ztop(u, v) (shed roofs, slabs)."""
    q = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    verts = [(*G(u, v), z0) for u, v in q] + [(*G(u, v), ztop(u, v)) for u, v in q]
    return add_mesh(name, verts, BOX_FACES, mats, face_mats)


def add_slab(name, u0, u1, v0, v1, t, ztop, mats, face_mats=None):
    """sloping slab of thickness t under a planar top ztop(u, v)."""
    q = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    verts = [(*G(u, v), ztop(u, v) - t) for u, v in q] + [(*G(u, v), ztop(u, v)) for u, v in q]
    return add_mesh(name, verts, BOX_FACES, mats, face_mats)


def add_gable_v(name, u0, u1, v0, v1, z_eave, u_ridge, z_ridge, mats):
    """closed gable prism, ridge along v at u_ridge: bottom at z_eave, two slopes (slot 0), two gable triangles (slot 1)."""
    verts = [(*G(u0, v0), z_eave), (*G(u1, v0), z_eave), (*G(u_ridge, v0), z_ridge),
             (*G(u0, v1), z_eave), (*G(u1, v1), z_eave), (*G(u_ridge, v1), z_ridge)]
    faces = [[0, 1, 4, 3], [0, 3, 5, 2], [1, 2, 5, 4], [0, 2, 1], [3, 4, 5]]
    return add_mesh(name, verts, faces, mats, [0, 0, 0, 1, 1])


M = MAIN
z_ground = ground_min(rect(M["u0"], M["u1"], M["v0"], M["v1"])) - 0.5
z_ground_porch = ground_min(rect(PORCH["u0"], PORCH["u1"], PORCH["v0"], PORCH["v1"])) - 0.5
z_base = min(z_ground, z_ground_porch)

# brick walls up to the roof plane at the wall line (the roof prism sits on them and overhangs 0.20-0.25 m)
z_wall = Z_EAVE + SLOPE * (M["u0"] - ROOF["u0"]) - 0.02                     # 26.37
add_box("M_Main_Walls", M["u0"], M["u1"], M["v0"], M["v1"], z_base, z_wall, ["MAT_BrickBuff"])
# main gable: eaves at the lidar eave edges, gable triangles in the gable wall planes (facade pass: the 0.3 m verges
# out to the lidar rakes ROOF v0 / v1 are shingle slabs with rake boards in SPIRIT_HOUSE_ROOFS)
add_gable_v("M_Main_Roof", ROOF["u0"], ROOF["u1"], M["v0"], M["v1"], Z_EAVE, RIDGE_U, RIDGE_Z,
            ["MAT_RoofShingle", "MAT_SidingGrey"])

# shed wall dormers: cheeks + face from inside the main roof up to the dormer roof, roof slab to the lidar roof edge
D = DORM_E
add_topped("M_Dormer_E", D["u_in"], D["u_face"], D["v0"], D["v1"], z_wall - 0.3,
           lambda u, v: DORM_E_Z(u) - 0.10, ["MAT_SidingGrey"])
add_slab("M_Dormer_E_Roof", D["u_in"], D["u_edge"], D["v0"] - 0.10, D["v1"] + 0.05, 0.15, lambda u, v: DORM_E_Z(u),
         ["MAT_RoofShingle"])
D = DORM_W
add_topped("M_Dormer_W", D["u_face"], D["u_in"], D["v0"], D["v1"], z_wall - 0.3,
           lambda u, v: DORM_W_Z(u) - 0.10, ["MAT_SidingGrey"])
add_slab("M_Dormer_W_Roof", D["u_edge"], D["u_in"], D["v0"] - 0.10, D["v1"] + 0.10, 0.15, lambda u, v: DORM_W_Z(u),
         ["MAT_RoofShingle"])

add_box("M_Chimney", CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], 28.0, CHIM["z1"], ["MAT_BrickBuff"])

# front porch (facade pass, Street View Nov 2024 scaled to the 9.34 m grade -> porch-roof height, +-0.3 m): a brick
# plinth up to the loggia floor, four corner piers + a front centre pier (loggia only) + two rear pilasters against the
# gable wall, and the upper-porch deck (loggia ceiling .. upper porch floor). The loggia arches (2 front, 1 each side)
# and the open upper porch are the gaps between them; the arch spandrels are in SPIRIT_HOUSE_PORCH.
P = PORCH
LOGGIA_Z = 19.55                                   # loggia floor (Street View: rail foot; lidar E landing 18.9-19.0)
DECK = (22.30, 23.25)                              # loggia ceiling (just over the 22.26 arch crowns) / upper porch floor
PIER, PIER_C, PIL = 0.64, 0.68, 0.28               # corner piers, front centre pier, rear pilasters (Street View)
UC = (P["u0"] + P["u1"]) / 2
PIERS = [  # (u0, u1, v0, v1, top): top None = under the roof slab
    (P["u0"], P["u0"] + PIER, P["v1"] - PIER, P["v1"], None),                 # NW corner
    (P["u1"] - PIER, P["u1"], P["v1"] - PIER, P["v1"], None),                 # NE corner
    (UC - PIER_C / 2, UC + PIER_C / 2, P["v1"] - PIER, P["v1"], DECK[0] + 0.02),   # front centre (loggia)
    (P["u0"], P["u0"] + PIER, P["v0"], P["v0"] + PIL, None),                  # W rear pilaster
    (P["u1"] - PIER, P["u1"], P["v0"], P["v0"] + PIL, None),                  # E rear pilaster
]
add_box("M_Porch_Plinth", P["u0"], P["u1"], P["v0"], P["v1"], z_base, LOGGIA_Z, ["MAT_BrickBuff"])
for k, (a0, a1, b0, b1, top_) in enumerate(PIERS):
    ztop = (lambda u, v: PORCH_Z(u, v) - PORCH_ROOF["t"] + 0.02) if top_ is None else (lambda u, v, _t=top_: _t)
    add_topped(f"M_Porch_Pier_{k}", a0, a1, b0, b1, LOGGIA_Z - 0.02, ztop, ["MAT_BrickBuff"])
add_box("M_Porch_Deck", P["u0"], P["u1"], P["v0"], P["v1"], DECK[0], DECK[1], ["MAT_BrickBuff"])
R = PORCH_ROOF
add_slab("M_Porch_Roof", R["u0"], R["u1"], R["v0"], R["v1"], R["t"], PORCH_Z,
         ["MAT_RoofMembraneRed", "MAT_BrickBuff"], [1, 0, 1, 1, 1, 1])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND main", round(z_ground, 2), "porch", round(z_ground_porch, 2), "base", round(z_base, 2),
      "Z_EAVE", round(Z_EAVE, 2), "z_wall", round(z_wall, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
