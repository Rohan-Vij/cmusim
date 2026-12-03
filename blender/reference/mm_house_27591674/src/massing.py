# Margaret Morrison Apartments 131-134 (OSM way/27591674) massing for CMU Sim.
# Re-runnable; rebuilds MM_HOUSE_27591674 > MM_HOUSE_27591674_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mm_house_27591674.blend \
#       --python blender/reference/mm_house_27591674/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/mm_house_27591674/ref.json
# (src/an.py writes src/_uv.npy = the points in grid G; src/prof.py, prof2.py and ground.py print the profiles quoted
# below; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +29.0 deg from world (the OSM edges run at 29.0 / 119.0 deg):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = ENE (toward the Margaret Morrison Apartments row, 5148), +v = NNW (toward the courtyard / plaza and
#       Margaret Morrison St).
# Building: CMU Housing's "Margaret Morrison Apartments 131-134" (floor plans: entry level, 2nd level, 3rd level; four
# apartment doubles side by side, the courtyard on the N side). A square three-storey red-brick block with a flat
# brown membrane roof, a light coping rim and a T-shaped duct run on the roof (Google 3D obliques + top-down).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "mm_house_27591674", "MM_HOUSE_27591674", "MM_HOUSE_27591674_MASSING"

TH = 29.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls (prof2.py, wall returns z 26-33.2 in 1.4 m bands; median, 5-95 % spread in brackets):
#   W u 315.60 (315.49-315.76, 70 returns), E u 330.76 (330.64-330.89, 166), N v -605.32 (-605.53..-605.16, 278),
#   S v -620.99 (-621.13..-620.82, 48). The OSM outline (u 315.55-330.88, v -619.98 .. -604.22) is ~1 m N of the
#   lidar walls on the N and S sides and is not used.
WALL = (315.60, 330.76, -620.99, -605.32)     # u0, u1, v0, v1 (15.16 x 15.67 m)
# Roof (prof.py): flat membrane, 4,872 returns over the roof: median 33.41, p10 33.36, p90 33.64 (rim + duct);
#   inner area (1.5 m in from the walls) p5-p90 33.36-33.47.
Z_ROOF = 33.41
# Coping rim: returns within ~0.4 m of each edge sit at median 33.53-33.58, p95 33.83-33.87, max 33.92-34.02; the
#   0.25 m u-bins at the W / E edges peak at 33.80 / 33.83. Outermost roof returns reach ~0.1 m past the wall line
#   (W 315.49, E 330.90, S -621.04, N -605.25 at the 0.5 % / 99.5 % levels), so the coping overhangs by ~0.05.
RIM_W, RIM_TOP, RIM_OUT = 0.30, 33.85, 0.05
# Rooftop duct (prof2.py, returns > 33.65): a T in plan (Google top-down shows a light duct run).
#   bar u 318.15-328.08, v -613.55 .. -612.34 (p5-p95 -613.34 .. -612.52), z p50 34.07, p90 34.15
#   stem u 322.36-323.19, v -614.57 .. -613.78, z 34.0-34.24 (runs S from the bar)
DUCTS = [
    # name,          u0,     u1,     v0,      v1,     z top
    ("M_Duct_Bar",  318.15, 328.10, -613.40, -612.55, 34.12),
    ("M_Duct_Stem", 322.35, 323.20, -614.60, -613.40, 34.12),
]

# Not modelled (NOTES.md): the entry band on the N (courtyard) side - two stoops with steps up to the entry level,
# low side walls and planters (floor plan "entry level"; lidar returns 26.0-27.0 at v -603.2..-604.5 near u 317 and
# u 329-330.6, < 2.5 m over the plaza); the small tree / shrubs between the E wall and the Margaret Morrison
# Apartments W wall (u 332-336, v -611..-605, z 26.3-28.9, irregular); the tall crowns S and SW of the building
# (36-50 m); and the neighbours (Hamerschlag House wings W/SW, Margaret Morrison Apartments E).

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


# Base: 0.3 m below the lowest bare-earth cell within 1.5 m outside the walls. The site slopes ~3 m: the courtyard on
# the N is at 24.0-25.2 (falling E), the hill on the S at 26.6-27.4, the W side 25.3-26.9, the E side 24.1-27.3.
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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),          # walls: red-brown brick (same value as the
    #                                                              Margaret Morrison Apartments row next door)
    "MAT_RoofMembraneBrown": ((0.36, 0.26, 0.21, 1), 0.85, 0.0),  # flat roof: brown membrane (Google top-down)
    "MAT_CastStone": ((0.80, 0.77, 0.69, 1), 0.85, 0.0),        # coping rim: light (metal or stone: facade pass)
    "MAT_MetalGrey": ((0.55, 0.56, 0.57, 1), 0.5, 0.6),         # rooftop duct run (light in imagery)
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


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0, bottom_mat=0):
    """Closed box over a grid-G rectangle."""
    bm = bmesh.new()
    corners = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    lo = [bm.verts.new((*G(u, v), z0)) for u, v in corners]
    hi = [bm.verts.new((*G(u, v), z1)) for u, v in corners]
    f = bm.faces.new(hi)
    f.material_index = top_mat
    f = bm.faces.new(lo[::-1])
    f.material_index = bottom_mat
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        f.material_index = side_mat
    return finish(name, bm, mats, z0, z1)


def add_rim(name, u0, u1, v0, v1, w, z0, z1, mat):
    """Closed rectangular ring (outer rectangle u0..u1 x v0..v1, width w) from z0 to z1."""
    bm = bmesh.new()
    outer = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    inner = ((u0 + w, v0 + w), (u1 - w, v0 + w), (u1 - w, v1 - w), (u0 + w, v1 - w))
    ol = [bm.verts.new((*G(u, v), z0)) for u, v in outer]
    oh = [bm.verts.new((*G(u, v), z1)) for u, v in outer]
    il = [bm.verts.new((*G(u, v), z0)) for u, v in inner]
    ih = [bm.verts.new((*G(u, v), z1)) for u, v in inner]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([ol[i], ol[j], oh[j], oh[i]])       # outer face
        bm.faces.new([il[j], il[i], ih[i], ih[j]])       # inner face
        bm.faces.new([oh[i], oh[j], ih[j], ih[i]])       # top
        bm.faces.new([ol[j], ol[i], il[i], il[j]])       # bottom
    return finish(name, bm, [mat], z0, z1)


# ---- the brick block: from below grade to the roof membrane ----
add_box("M_Body", *WALL, Z_BASE, Z_ROOF, ["MAT_RoofMembraneBrown", "MAT_BrickRed"], top_mat=0, side_mat=1,
        bottom_mat=1)

# ---- coping rim round the roof edge ----
u0, u1, v0, v1 = WALL
add_rim("M_Coping", u0 - RIM_OUT, u1 + RIM_OUT, v0 - RIM_OUT, v1 + RIM_OUT, RIM_W, Z_ROOF - 0.05, RIM_TOP,
        "MAT_CastStone")

# ---- rooftop duct run (T in plan) ----
for name, a0, a1, b0, b1, z1 in DUCTS:
    add_box(name, a0, a1, b0, b1, Z_ROOF - 0.02, z1, ["MAT_MetalGrey"])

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
