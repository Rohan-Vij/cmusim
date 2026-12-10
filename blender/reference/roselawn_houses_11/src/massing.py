# Roselawn Houses, 11 Roselawn Terrace (OSM way/27591583) massing for CMU Sim.
# Re-runnable; rebuilds ROSELAWN_HOUSES_11 > ROSELAWN_HOUSES_11_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/roselawn_houses_11.blend \
#       --python blender/reference/roselawn_houses_11/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/roselawn_houses_11/ref.json
# (src/_uv.npy = the points in grid G; src/prof*.py print the profiles quoted below; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +28.55 deg from world (same grid as the 10 Roselawn hero, mm_house_27591588):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = ENE (away from Roselawn Terrace: this row's street front faces -u, WSW), +v = NNW (toward Margaret
#       Morrison St).
# Building: the E row of CMU's Roselawn Houses, the mirror twin of 10 Roselawn across the street: four two-storey
# townhouses, brick ground floor, cream stucco upper floor, a hipped shingle roof skirt with deep eaves round a flat
# white membrane deck, brick chimneys and party-wall flues, and two shared one-storey porches on the street (W) front.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "roselawn_houses_11", "ROSELAWN_HOUSES_11", "ROSELAWN_HOUSES_11_MASSING"

TH = 28.55
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof (prof.py, medians of 0.25 m bins; eave = last roof returns at z 27.5-29 per 1 m band):
#   flat deck z 29.00-29.31 (median 29.21 over 3,723 returns), u 397.55 .. 405.45, v -590.80 .. -567.85; a shallow
#     ~0.2 m drainage dip runs along u 401-403 and across v -585 / -573 (as at 10 Roselawn; not modelled).
#   hipped skirt all round: W 397.5 (29.20) -> 396.0 (28.06-28.25), last return 395.85-395.93 (in the porch gap);
#     E 405.5 (29.2) -> 406.0 (28.62) -> 406.5 (28.2-28.3), last return 406.62-406.94 (trees beyond);
#     S -590.75 (29.27) -> -591.75 (28.5) -> -592.5 (28.15), last return -592.38 .. -592.64;
#     N -567.75 (29.2) -> -567.25 (28.7) -> -566.25 (28.03), last return -566.11 / -565.94.
EAVE = (395.85, 406.80, -592.50, -566.10)    # u0, u1, v0, v1: outer edge of the roof (fascia)
DECK = (397.55, 405.45, -590.80, -567.85)    # flat membrane deck
Z_EAVE = 28.10        # fascia top (S band p50 28.01-28.15, N 28.03, W 28.06-28.25 at u 396, E 28.18-28.3)
Z_SOFFIT = 27.90      # underside of the boxed eave (Street View: a ~0.2 m dark fascia, flat soffit)
Z_DECK = 29.20

# Walls from wall-face returns (prof3.py; z 22.5-27.3 under the eaves), so the eaves here are deeper than the
# 0.45 m assumed at 10 Roselawn:
#   W: the porch-roof plane runs on under the main eave to u 396.99-397.08 (returns at z 25.8-26.1 fit the porch
#      plane), and the porch gap (v -580.1 .. -578.45) has wall returns at u 396.86-396.97, z 23.5-25.35 -> 397.00
#      (1.15 m front overhang, as Street View suggests).
#   E: 20 returns u 405.81-406.23, z 23.2-26.2 (a few at 406.5 on a downspout) -> 406.20 (0.6 m overhang).
#   S: 40 returns v -591.29 .. -591.61, z 24.0-26.0 along the whole wall -> -591.45 (1.05 m overhang).
#   N: returns to v -566.75 .. -566.87 along u 397-401.5 and 404.5-406 -> -566.80 (0.7 m overhang).
#   The party-wall flues sit at v -585.1 / -579.3 / -573.05 (6.0-6.2 m lots), which puts the end walls ~6.1 m
#   beyond the outer flues: v -591.2 / -567.0, consistent with the wall returns.
WALL = (397.00, 406.20, -591.45, -566.80)
Z_BELT = 25.75        # brick ground floor -> stucco upper floor, just under the porch-roof soffit at the wall

# N-wall breast: full-height wall returns (z 22.6-27.6) stand out to v -566.34 .. -566.50 over u 402.5-404.5
# (31 returns); the rest of the N wall ends at -566.75 .. -566.87. A brick chimney breast like 10 Roselawn's (whose
# breast is on its N end too); no stack above the eave was returned, so it stops under the soffit.
BREAST_N = (402.50, 404.55, WALL[3], -566.40)

# Porches on the W (street) front, one per pair of townhouses; shed roofs falling W toward the street.
# Porch-roof returns (z 24.8-26.2, u 393-395.7): S porch v -590.59 .. -580.12, N porch v -578.45 .. -568.12, both
# out to u 393.08-393.42 (median ~393.2); no returns in the gap v -580.1 .. -578.45. Plane fit over 890 returns
# (u 392.5-395.8): z = 0.2073 u - 56.228, median |res| 0.02 m (25.25 at the outer edge, 26.07 at the wall).
PORCH_U0 = 393.20
PORCH_PLANE = (0.2073, 0.0, -56.228)
PORCHES = [
    ("M_Porch_S", -590.60, -580.10),
    ("M_Porch_N", -578.45, -568.10),
]
PORCH_T = 0.20        # roof slab thickness (fascia); the posts, rails, steps and decks are facade-pass detail.
#   Review defect 1: 0.35 put the post-line beam 1.74 m over the deck (in the collider, so a 1.8 m player could
#   not walk onto either porch). 0.20 keeps the lidar top plane and still carries a fascia and rafters.

# Brick chimneys and flues: clusters of returns above the deck (prof3.py, z 29.5-31.2):
STACKS = [
    # name,              u0,     u1,     v0,      v1,     z top
    ("M_Chimney_N",    398.35, 399.50, -567.45, -566.80, 30.80),   # 9 returns u 398.41-399.45, v -567.39..-566.79,
    #                                                                 z 29.96-30.84 (top 30.71-30.84); ends at the N
    #                                                                 wall (no breast below it: N wall returns flush)
    ("M_Chimney_S",    399.15, 400.05, -591.45, -590.70, 30.45),   # 4 returns u 399.40-399.77, v -591.40..-590.90,
    #                                                                 z 30.00-30.41; ends at the S wall
    ("M_Flue_1",       403.50, 404.20, -585.45, -584.80, 30.80),   # 4 returns u 403.62-404.08, v -585.20..-585.01,
    #                                                                 z 29.77-30.84
    ("M_Flue_2",       403.25, 403.90, -579.60, -578.95, 30.75),   # 1 return (403.59, -579.26, 29.78): side of the flue
    ("M_Flue_3",       403.35, 404.00, -573.40, -572.75, 30.75),   # 1 return (403.66, -573.05, 30.74)
    ("M_Flue_4",       398.55, 399.20, -579.15, -578.50, 30.75),   # 2 returns (398.85-398.92, -578.84, 30.62-30.78)
]
# The flues on u ~403.7 stand on the three party walls between the four townhouses (v -585.1 / -579.3 / -573.05);
# Google top-down shows them as dark vents on the white deck. M_Flue_4 near the front pairs with 10 Roselawn's.

# Not modelled (NOTES.md): the canopy layer at z 29.6-30.5 over the SE roof corner (u 405.9-409, v -589.8..-587.7;
# it runs on past the eave to u 409, so it is a tree, not a chimney), the trees over the E skirt (z 31-37) and the NW
# corner (34.7), a flat 2 m strip at z 24.5-24.96 just S of the S eave (v -593.3 .. -595.4, u 392-410, 1.5-2.3 m over
# grade, separate from this building: a hedge or a pergola), and the shrubs in front of the porches.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = int((x - X0) / C)
    j = int((y - Y0) / C)
    i = min(max(i, 0), NX - 1)
    j = min(max(j, 0), NY - 1)
    return DZ[j * NX + i]


def rect_ground(u0, u1, v0, v1, off=1.5):
    out = []
    for k in range(41):
        t = k / 40
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * t), (u1 + off, v0 + (v1 - v0) * t),
                       (u0 + (u1 - u0) * t, v0 - off), (u0 + (u1 - u0) * t, v1 + off)):
            out.append(dem_at(*G(u, v)))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1.5 m outside the walls (the ground falls to the N end).
_g = rect_ground(*WALL)
Z_GROUND_MIN = min(_g)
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

# Same names and values as the 10 Roselawn hero, so the runtime shares them.
MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),        # ground floor, chimneys, breast: dark red brick
    "MAT_Stucco": ((0.80, 0.77, 0.68, 1), 0.9, 0.0),          # upper floor: cream stucco (Street View)
    "MAT_RoofShingle": ((0.22, 0.23, 0.24, 1), 0.85, 0.0),    # hipped roof skirt and porch roofs: dark grey shingle
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),    # flat deck: white membrane (Google top-down)
    "MAT_Soffit": ((0.30, 0.33, 0.30, 1), 0.8, 0.0),          # eave and porch soffits: dark painted boards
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


def finish(name, bm, mats, z0, z1):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    coll.objects.link(ob)
    built.append((name, round(z0, 2), round(z1, 2)))
    return ob


def add_sloped(name, u0, u1, v0, v1, z0, plane, mats, top_mat=0, side_mat=0, bottom_mat=0, bottom_plane=None):
    """Closed box over a grid-G rectangle from z0 (or bottom_plane) up to the plane z = a*u + b*v + c."""
    a, b, c = plane
    bm = bmesh.new()
    corners = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    if bottom_plane:
        ba, bb, bc = bottom_plane
        lo = [bm.verts.new((*G(u, v), ba * u + bb * v + bc)) for u, v in corners]
    else:
        lo = [bm.verts.new((*G(u, v), z0)) for u, v in corners]
    hi = [bm.verts.new((*G(u, v), a * u + b * v + c)) for u, v in corners]
    ft = bm.faces.new(hi)
    ft.material_index = top_mat
    fb = bm.faces.new(lo[::-1])
    fb.material_index = bottom_mat
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        f.material_index = side_mat
    ztop = max(a * u + b * v + c for u, v in corners)
    zbot = min(v.co.z for v in lo)
    return finish(name, bm, mats, zbot, ztop)


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0, bottom_mat=0):
    return add_sloped(name, u0, u1, v0, v1, z0, (0.0, 0.0, z1), mats, top_mat, side_mat, bottom_mat)


def add_hip_roof(name, eave, deck, z_soffit, z_eave, z_deck, mats):
    """Closed hipped skirt with a flat deck: soffit rectangle (eave) -> fascia -> sloped skirt -> deck.
    mats: [skirt, deck, soffit]."""
    u0, u1, v0, v1 = eave
    d0, d1, e0, e1 = deck
    bm = bmesh.new()
    ring_e = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    ring_d = ((d0, e0), (d1, e0), (d1, e1), (d0, e1))
    bot = [bm.verts.new((*G(u, v), z_soffit)) for u, v in ring_e]
    fas = [bm.verts.new((*G(u, v), z_eave)) for u, v in ring_e]
    top = [bm.verts.new((*G(u, v), z_deck)) for u, v in ring_d]
    f = bm.faces.new(bot[::-1])
    f.material_index = 2
    f = bm.faces.new(top)
    f.material_index = 1
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new([bot[i], bot[j], fas[j], fas[i]])
        f.material_index = 0
        f = bm.faces.new([fas[i], fas[j], top[j], top[i]])
        f.material_index = 0
    return finish(name, bm, mats, z_soffit, z_deck)


# ---- walls: brick ground floor and stucco upper floor ----
add_box("M_Body_Ground", *WALL, Z_BASE, Z_BELT, ["MAT_BrickRed"])
add_box("M_Body_Upper", *WALL, Z_BELT, Z_SOFFIT, ["MAT_Stucco"])
add_box("M_Breast_N", *BREAST_N, Z_BASE, Z_SOFFIT, ["MAT_BrickRed"])

# ---- hipped roof skirt + flat deck (the eave overhang is part of this volume) ----
add_hip_roof("M_Roof", EAVE, DECK, Z_SOFFIT, Z_EAVE, Z_DECK, ["MAT_RoofShingle", "MAT_RoofMembrane", "MAT_Soffit"])

# ---- porch roofs (sloped slabs from the porch edge to the W wall) ----
pa, pb, pc = PORCH_PLANE
for name, v0, v1 in PORCHES:
    add_sloped(name, PORCH_U0, WALL[0], v0, v1, None, PORCH_PLANE, ["MAT_RoofShingle", "MAT_Soffit"],
               top_mat=0, side_mat=0, bottom_mat=1, bottom_plane=(pa, pb, pc - PORCH_T))

# ---- chimneys and flues: from the soffit level through the roof (no interior faces are seen) ----
for name, u0, u1, v0, v1, z1 in STACKS:
    add_box(name, u0, u1, v0, v1, Z_SOFFIT, z1, ["MAT_BrickRed"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("WALL", [round(w, 2) for w in WALL], "Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
