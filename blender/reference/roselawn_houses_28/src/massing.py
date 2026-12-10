# Roselawn Houses, 28 Roselawn Terrace (OSM way/27591593) massing for CMU Sim.
# Re-runnable; rebuilds ROSELAWN_HOUSES_28 > ROSELAWN_HOUSES_28_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/roselawn_houses_28.blend \
#       --python blender/reference/roselawn_houses_28/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/roselawn_houses_28/ref.json
# (src/an.py writes src/_uv.npy = the points in grid G; src/prof.py, prof2.py and walls.py print the profiles and
# fits quoted below; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +28.55 deg from world (the same grid as the 10 and 11 Roselawn heroes):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = ENE (toward Roselawn Terrace: this row's street front faces +u, like 10 Roselawn's), +v = NNW (toward
#       10 Roselawn, 1.6 m away wall to wall, and Margaret Morrison St).
# Building: the S row of CMU's Roselawn Houses, on the bank S of 10 Roselawn and E of Margaret Morrison Apartments:
# four two-storey townhouses, the same design as 10 / 11 Roselawn (brick ground floor, cream stucco upper floor, a
# hipped shingle roof skirt round a white membrane deck, brick chimneys and party-wall flues, two shared one-storey
# porches on the street front) but sitting ~2.5 m higher on the slope, with a slightly crowned deck and a deeper,
# lower front eave.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "roselawn_houses_28", "ROSELAWN_HOUSES_28", "ROSELAWN_HOUSES_28_MASSING"

TH = 28.55
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls from wall-face returns (walls.py; z 25-30.3, under the eaves):
#   W (back): 98 returns u 366.3-366.75 along the whole wall (z 25.8-28.1) -> 366.45 (0.80 m back eave).
#   E (street): the porch gap (v -607.15 .. -605.55) has returns at u 375.69-375.84 (z 25.9-26.7), and the N end
#     returns stop at u 375.6-375.85 -> 375.80 (1.15 m front eave, as at 11 Roselawn's front).
#   N: returns in the 1.6 m gap to 10 Roselawn at v -594.04 .. -594.25 (outermost, z 24.7-29.1) over u 370-375.5
#     -> -594.12 (0.57 m eave). Over u 367.4-369.8 they stand out to -593.80 .. -593.85: a 0.28 m breast (below).
#   S: hidden by the bank and the big trees S of the row; 2 returns at v -618.67 / -618.90 (z 28.0, under the
#     eave), and the mirror of the N wall about the middle party wall (flues at -606.35) gives -618.58 -> -618.70.
WALL = (366.45, 375.80, -618.70, -594.12)
# Roof (prof.py / prof2.py):
#   outer edge (last skirt returns): W u 365.65 (z 30.6-30.9), E u 376.95 (z 30.43-30.5), N v -593.55 (z 30.6-30.7),
#     S v -619.35 (z 30.7-30.9). The front (E) eave is deeper and ends ~0.2 m lower than the other three.
#   skirt planes: W z = 0.8334 u - 274.204 (407 returns, med |res| 0.04); E z = -0.7833 u + 325.588 (510, 0.10).
#   deck: a low crown along v, W half z = 0.0631 u + 8.781, E half z = -0.0634 u + 55.722 (1,495 / 1,617 returns,
#     med |res| 0.015) -> ridge u 371.08 at 32.20, deck edges 31.95; it runs the full length (v -595.2 .. -618.0,
#     long profile 32.00-32.10 at both ends over u 368-374).
EAVE = (365.65, 376.95, -619.35, -593.55)    # u0, u1, v0, v1: outer edge of the roof (fascia)
FASCIA_W, FASCIA_E = 30.70, 30.50            # fascia top at the u0 / u1 corners (N and S fascias slope between)
FASCIA_D = 0.20                              # fascia depth: soffit = fascia - 0.2 (boxed eave, as at 10 / 11)
DECK = (367.30, 374.95, -618.00, -595.20)    # where the skirt meets the deck
Z_DECK_EDGE, Z_RIDGE, U_RIDGE = 31.95, 32.20, 371.08

Z_BELT = 28.15        # brick ground floor -> stucco upper floor, 0.33 m under the porch roof at the wall (28.48), the
#                       same relation as 11 Roselawn (belt 25.75, porch roof at the wall 26.07)

# N-wall breast: full-height returns (z 25.2-29.9) at v -593.80 .. -593.85 over u 367.4-369.8 (60 returns), 0.28 m
# proud of the rest of the N wall. Brick, like 10 and 11 Roselawn's N breasts; no stack above it (the N chimney is at
# u 373, over the flush part of the wall).
BREAST_N = (367.35, 369.85, WALL[3], -593.84)

# Porches on the E (street) front, one per pair of townhouses; shed roofs falling E toward the street.
# Plane fit over 788 porch-roof returns (u 376.3-379.3, z 27.4-28.8): z = -0.1839 u + 97.588, med |res| 0.023
# (28.48 at the wall, 27.88 at the edge). Outer edge: the last returns per 1 m band reach u 378.8-379.1 -> 379.05.
# S porch v -617.30 .. -607.15, N porch v -605.55 .. -595.35 (no porch returns in the gap between).
PORCH_U1 = 379.05
PORCH_PLANE = (-0.1839, 0.0, 97.588)
PORCHES = [
    ("M_Porch_S", -617.30, -607.15),
    ("M_Porch_N", -605.55, -595.35),
]
PORCH_T = 0.20        # roof slab thickness, as 11 Roselawn after its review (posts, rails, steps: facade pass)

# Brick chimneys and flues (clusters above the deck / skirt):
STACKS = [
    # name,              u0,     u1,     v0,      v1,     z top
    ("M_Chimney_N",    372.85, 373.90, -594.80, WALL[3], 33.00),   # 13 returns u 372.94-373.83, v -594.74..-594.25,
    #                                                                 z 32.36-33.08; stands on the N wall (flush there)
    ("M_Chimney_S",    372.95, 373.90, WALL[2], -618.05, 32.50),   # 4 returns u 373.07-373.82, v -618.46..-618.11,
    #                                                                 z 32.34-32.47 (trees just S hide the rest)
    ("M_Flue_1",       368.45, 369.10, -606.70, -606.05, 33.05),   # 3 returns u 368.67-368.94, v -606.41..-606.24,
    #                                                                 z 32.33-33.08: on the middle party wall
    ("M_Flue_2",       372.95, 373.60, -606.75, -606.10, 32.65),   # 3 returns u 373.05-373.55, v -606.46..-606.36,
    #                                                                 z 32.60-32.62: the same party wall, front half
]
# The middle party wall at v ~-606.35 lines up with the porch gap; the outer party walls (porch centres ~-612.2 and
# -600.45) have no flue returns.

# Not modelled (NOTES.md): the big trees over the S end and SW corner (z 32-42, beyond the S eave), sparse returns at
# z 32.1-32.6 over the E skirt and porch roofs (u 375.5-377.6, v -617..-595; ~1 per m, nothing beyond the row: wires
# or branches, not a parapet: the skirt under them is returned densely at 30.5-31.9), 2 returns at z 32.27-32.29 on
# the SW skirt (u 367, v -616.6: a vent), a single return at 32.98 on the W skirt (u 366.8, v -597.0), and a few
# returns at z 27.2-28.0 2.9-3.2 m behind the W wall (u 363.1-363.6, v -611/-610 and -594: shrubs or a small canopy
# at a back door).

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

# Same names and values as the 10 / 11 Roselawn heroes, so the runtime shares them.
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


# ---- walls: brick ground floor and stucco upper floor; the upper wall top follows the sloping soffit ----
SOFF_W, SOFF_E = FASCIA_W - FASCIA_D, FASCIA_E - FASCIA_D
_sa = (SOFF_E - SOFF_W) / (EAVE[1] - EAVE[0])
SOFFIT_PLANE = (_sa, 0.0, SOFF_W - _sa * EAVE[0])
add_box("M_Body_Ground", *WALL, Z_BASE, Z_BELT, ["MAT_BrickRed"])
add_sloped("M_Body_Upper", *WALL, Z_BELT, SOFFIT_PLANE, ["MAT_Stucco"])
add_sloped("M_Breast_N", *BREAST_N, Z_BASE, SOFFIT_PLANE, ["MAT_BrickRed"])


def add_roof(name, mats):
    """Closed hipped skirt round a low-crowned deck: soffit ring (EAVE) -> fascia -> skirt -> deck edge, with the
    deck ridge along v at U_RIDGE. mats: [skirt, deck, soffit]."""
    u0, u1, v0, v1 = EAVE
    d0, d1, e0, e1 = DECK
    bm = bmesh.new()
    ring_e = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    fz = (FASCIA_W, FASCIA_E, FASCIA_E, FASCIA_W)
    bot = [bm.verts.new((*G(u, v), z - FASCIA_D)) for (u, v), z in zip(ring_e, fz)]
    fas = [bm.verts.new((*G(u, v), z)) for (u, v), z in zip(ring_e, fz)]
    # deck ring with the ridge points on the S and N deck edges: SW, ridge S, SE, NE, ridge N, NW
    dk = [bm.verts.new((*G(u, v), z)) for u, v, z in (
        (d0, e0, Z_DECK_EDGE), (U_RIDGE, e0, Z_RIDGE), (d1, e0, Z_DECK_EDGE),
        (d1, e1, Z_DECK_EDGE), (U_RIDGE, e1, Z_RIDGE), (d0, e1, Z_DECK_EDGE))]
    f = bm.faces.new(bot[::-1]); f.material_index = 2
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new([bot[i], bot[j], fas[j], fas[i]]); f.material_index = 0
    # skirts: S (fas0, fas1 -> dk2, dk1, dk0), E (fas1, fas2 -> dk3, dk2), N (fas2, fas3 -> dk5, dk4, dk3),
    # W (fas3, fas0 -> dk0, dk5)
    for vs in ([fas[0], fas[1], dk[2], dk[1], dk[0]], [fas[1], fas[2], dk[3], dk[2]],
               [fas[2], fas[3], dk[5], dk[4], dk[3]], [fas[3], fas[0], dk[0], dk[5]]):
        f = bm.faces.new(vs); f.material_index = 0
    for vs in ([dk[0], dk[1], dk[4], dk[5]], [dk[1], dk[2], dk[3], dk[4]]):
        f = bm.faces.new(vs); f.material_index = 1
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, mats, min(fz) - FASCIA_D, Z_RIDGE)


add_roof("M_Roof", ["MAT_RoofShingle", "MAT_RoofMembrane", "MAT_Soffit"])

# ---- porch roofs (sloped slabs from the E wall to the porch edge) ----
pa, pb, pc = PORCH_PLANE
for name, v0, v1 in PORCHES:
    add_sloped(name, WALL[1], PORCH_U1, v0, v1, None, PORCH_PLANE, ["MAT_RoofShingle", "MAT_Soffit"],
               top_mat=0, side_mat=0, bottom_mat=1, bottom_plane=(pa, pb, pc - PORCH_T))

# ---- chimneys and flues: from the soffit level through the roof ----
for name, u0, u1, v0, v1, z1 in STACKS:
    add_box(name, u0, u1, v0, v1, SOFF_E, z1, ["MAT_BrickRed"])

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
