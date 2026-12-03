# Roselawn Houses, 10 Roselawn Terrace (OSM way/27591588) massing for CMU Sim.
# Re-runnable; rebuilds MM_HOUSE_27591588 > MM_HOUSE_27591588_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mm_house_27591588.blend \
#       --python blender/reference/mm_house_27591588/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/mm_house_27591588/ref.json
# (src/_uv.npy = the points in grid G; src/prof*.py print the profiles quoted below; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +28.55 deg from world (the OSM short edges run at 28.5 deg):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = ENE (toward Roselawn Terrace, the street front), +v = NNW (toward Margaret Morrison St).
# Building: one of the three 1930s-40s two-storey rows of the CMU Roselawn Houses (four townhouses per row, Mission /
# Arts and Crafts). Red-brick ground floor, cream stucco upper floor, a hipped shingle roof skirt round a flat white
# membrane deck, brick chimneys, and two full-height-wide one-storey porches on the Roselawn Terrace (E) front.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "mm_house_27591588", "MM_HOUSE_27591588", "MM_HOUSE_27591588_MASSING"

TH = 28.55
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof (prof.py / prof2.py, medians of 0.25 m bins):
#   flat deck z 29.07-29.35 (median 29.18), between u 366.9 and 374.6 and v -591.1 .. -568.2; a shallow drainage
#     dip of ~0.2 m runs along u 369-371 and across v -585 / -574 (the deck is not modelled warped).
#   hipped skirt all round: W 366.75 (29.14) -> 365.75 (28.34), then a flat 28.2 gutter/eave band to the last return at
#     u 365.0; E 374.75 (29.26) -> 376.25 (27.99), last return 376.3; S -591.0 (29.22) -> -592.75 (28.00), last return
#     -592.9; N -568.25 (29.31) -> -566.5 (28.12), last return -566.5.
EAVE = (365.00, 376.30, -592.90, -566.55)    # u0, u1, v0, v1: outer edge of the roof (fascia)
DECK = (366.90, 374.60, -591.15, -568.15)    # flat membrane deck
Z_EAVE = 28.10        # fascia top (W gutter band 28.19-28.23, E 27.99-28.23, S 28.0-28.13, N 28.12-28.30)
Z_SOFFIT = 27.90      # underside of the eave overhang (Street View: a ~0.25 m fascia)
Z_DECK = 29.20        # deck median over 3,000+ returns: 29.18; p10/p90 28.95/29.30

# Walls: the lidar cannot see under the eaves. Street View (Jul 2007, Roselawn Terrace, headings 150-300) shows a
# ~0.45 m eave overhang over a flush two-storey wall on every side, so the wall line is the eave line pulled in 0.45 m.
# The OSM outline (u 365.4-376.0, v -591.4 .. -565.4) is ~1 m north of the lidar roof and is not used.
OVERHANG = 0.45
WALL = (EAVE[0] + OVERHANG, EAVE[1] - OVERHANG, EAVE[2] + OVERHANG, EAVE[3] - OVERHANG)
Z_BELT = 25.65        # brick ground floor -> stucco upper floor, at the porch-roof line (Street View)

# Porches on the E (street) front, one per pair of townhouses; shed roofs falling E. Porch roof returns
# (prof3.py): S porch v -590.8 .. -580.25, N porch v -578.5 .. -568.3, both out to u 378.9-379.1; a gap
# v -580.2 .. -578.5 between them (no returns at 24.9-26.3). Plane fit over 1,064 returns:
# z = -0.1716 u + 90.429 (25.94 at the wall, 25.40 at the outer edge), median |res| 0.07.
PORCH_U1 = 379.00
PORCH_PLANE = (-0.1716, 0.0, 90.429)
PORCHES = [
    ("M_Porch_S", -590.85, -580.20),
    ("M_Porch_N", -578.50, -568.25),
]
PORCH_T = 0.35        # roof slab thickness (fascia); the posts, rails, steps and decks are facade-pass detail

# Brick chimneys and flues: clusters of returns above the deck (prof3.py "high points"):
STACKS = [
    # name,              u0,     u1,     v0,      v1,     z top
    ("M_Chimney_NW",   366.00, 366.95, -570.05, -568.65, 30.45),   # 40 returns u 366.02-366.91, v -570.0..-568.7,
    #                                                                 z 30.05-30.50 (p50 30.38)
    ("M_Chimney_N",    372.55, 374.25, -567.75, -567.00, 30.45),   # ends at the N wall (review: no coplanar soffit strip)
    #                                                                 20 returns u 372.5-374.2, v -567.65..-566.94,
    #                                                                 z 30.15-30.47; stands in the N roof skirt
    ("M_Chimney_S",    372.90, 374.10, -591.75, -590.95, 30.70),   # 14 returns u 372.98-374.03, v -591.66..-591.02,
    #                                                                 z 29.5-30.81 (the 32.2-32.5 returns just W of it,
    #                                                                 u 372.3-372.96, are the TV antenna mast in Street
    #                                                                 View; not modelled here)
    ("M_Flue_1",       368.20, 368.85, -585.75, -585.10, 30.75),   # u 368.32-368.73, v -585.55..-585.27, z 30.1-30.81
    ("M_Flue_2",       368.20, 368.85, -579.70, -579.05, 30.75),   # u 368.39-368.61, v -579.68..-579.07, z 30.24-30.77
    ("M_Flue_3",       368.10, 368.95, -573.55, -573.05, 30.75),   # u 368.07-368.92, v -573.47..-573.09, z 30.12-30.76
    ("M_Flue_4",       372.75, 373.35, -579.45, -578.85, 30.70),   # u 372.96-373.13, v -579.17..-578.99, z 29.5-30.72
]
# The three flues on u ~368.5 sit on the party walls between the four townhouses (v -585.4 / -579.4 / -573.3, about
# one 6.5 m house apart); Google top-down shows them as dark roof vents.

# Not modelled (NOTES.md): the flat 24.0-24.4 band 1.2-1.5 m above grade W of the W wall (u 362.9-364.9,
# v -594 .. -581: rear stoops / landings or a low wall; below the 2.5 m structure threshold), returns at 25.0-26.2 in
# front of the S porch (u 379-382, v -585 .. -579.3: shrubs and the notice-board kiosk on the lawn), the TV antenna,
# the tall Roselawn row 0.6 m S (roof 30.6-32.5 from v -593.5 south) and the trees.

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


# Base: 0.3 m below the lowest bare-earth cell within 1.5 m outside the walls (the ground falls ~1 m to the N end).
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

MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),        # ground floor and chimneys: dark red brick (Street View)
    "MAT_Stucco": ((0.80, 0.77, 0.68, 1), 0.9, 0.0),          # upper floor: cream stucco / render (Street View)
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

# ---- hipped roof skirt + flat deck (the eave overhang is part of this volume) ----
add_hip_roof("M_Roof", EAVE, DECK, Z_SOFFIT, Z_EAVE, Z_DECK, ["MAT_RoofShingle", "MAT_RoofMembrane", "MAT_Soffit"])

# ---- porch roofs (sloped slabs from the E wall to the porch edge) ----
pa, pb, pc = PORCH_PLANE
for name, v0, v1 in PORCHES:
    add_sloped(name, WALL[1], PORCH_U1, v0, v1, None, PORCH_PLANE, ["MAT_RoofShingle", "MAT_Soffit"],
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
