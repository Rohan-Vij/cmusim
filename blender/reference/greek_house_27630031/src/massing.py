# Greek Quad house, OSM way/27630031 (Delta Delta Delta + Alpha Chi Omega, 1069 / 1071 Morewood Ave) massing for CMU Sim.
# Re-runnable; rebuilds GREEK_HOUSE_27630031 > GREEK_HOUSE_27630031_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630031.blend \
#       --python blender/reference/greek_house_27630031/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/greek_house_27630031/ref.json with
# src/orient.py (frame), src/edges.py / src/pick.py (edges, heights) and src/zgrid.py (rooftop units); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -24.3 deg (clockwise) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the long front (larger u = ESE, toward Morewood Pl),
#       v runs from the front parking lot to the back (larger v = NNE, toward the Greek Quad lawn).
#       The OSM outline is at -23.0 deg; the lidar roof edges are straightest at -24.3 (orient.py: S edge sd 0.04 m,
#       W 0.06, E 0.08, against 0.17 / 0.10 / 0.10 at -23.0).
# Building: a 3-storey (plus a basement half out of the ground on the front) red-brick dormitory-style chapter house
# with a FLAT roof: a 31 m bar along the parking lot whose two end bays step 0.4 m forward, a 13.8 m rear block centred
# behind it (the entrance / stair wing facing Morewood Pl and the quad), a brick chimney stack on the front rising 1.5 m
# above the coping, two rooftop exhaust fans with white ducts that run over the front parapet, and two low brick lean-to
# enclosures (trash / storage) against the W and E end walls.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "greek_house_27630031", "GREEK_HOUSE_27630031", "GREEK_HOUSE_27630031_MASSING"

TH = -24.3
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof (edges.py, roof returns z 28.1-28.75, 2nd extreme per strip): membrane flat at 28.37 (p25-p75 28.35-28.40 over
# 5,100 points), coping 28.45-28.6 on every edge. One top at 28.42.
Z_ROOF = 28.42
# Main bar: W edge u 268.30-268.46 (v 126-138, n ~580 per metre), E edge 299.2-299.4, S face of the middle u 272-295
# v 126.26-126.43, N face (both sides of the rear block) v 138.2-138.6.
MAIN = dict(u0=268.30, u1=299.40, v0=126.35, v1=138.45)
# End bays step forward: S edge v 125.80-126.03 over u 268.3-271.75 (W) and u 295.5-299.25 (E); middle 126.3-126.5.
BAY_W = dict(u0=268.30, u1=271.95, v0=125.95)
BAY_E = dict(u0=295.45, u1=299.40, v0=125.95)
# Rear block, two widths: a neck v 138.45-143.9 (W edge u 276.78-276.99, E edge 290.58-290.80) and a wider N part
# v 143.9-147.8 (W u 276.15-276.40, E 291.23-291.43; N edge v 147.6-147.8 over u 277-283, coping 28.65).
REAR = dict(u0=276.85, u1=290.65, v0=MAIN["v1"] - 0.10, v1=143.95)
REAR_N = dict(u0=276.25, u1=291.35, v0=143.90, v1=147.80)
# Entrance canopy on the rear block's E side (Street View from Morewood Pl: dark flat canopy over the glazed entry in the
# recess): 141 points z 20.98-21.45 (p50 21.28) over u 291.2-292.5, v 143.0-147.6 (zgrid.py 0.5 m).
CANOPY = dict(u0=REAR["u1"], u1=292.50, v0=143.00, v1=147.60, z0=21.05, z1=21.42)
# Front chimney stack (pick.py, 77 points z 29.3-29.94, p50 29.80): u 282.82-284.94, v 125.04-126.90; it stands 1.05 m
# proud of the front wall (S edge v 125.28 against 126.35) from the ground up (Street View Nov 2020).
CHIM = dict(u0=282.85, u1=284.95, v0=125.10, v1=127.00, z1=29.88)
# Rooftop exhaust fans (zgrid.py 0.5 m): curb + fan boxes, tops 29.55-29.72, fan hoods to 29.96 / 30.10; the white
# ducts run from them over the front coping (tops 29.2-29.35) and down the wall (facade pass).
RTU = [
    ("M_RTU_W", 271.00, 273.00, 129.60, 133.25, 29.72),
    ("M_RTU_E", 294.50, 296.50, 129.80, 133.25, 29.72),
]
DUCTS = [
    ("M_Duct_W", 270.55, 272.00, 126.25, 129.60, 29.30),   # u 270.5-272.0, v 126.3-129.5 at 29.1-29.4
    ("M_Duct_E", 295.80, 297.25, 126.25, 129.80, 29.30),   # diagonal in plan (u 295.0-297.25), one box
]
# Lean-to enclosures (pick.py): W u 262.7-267.0 (roof returns 19.95 at u 263 rising to 20.45 at the wall, v 125.8-130.9);
# E u 299.4-301.9 (21.85 at the wall falling to 21.15, v 125.9-132.05). Brick walls, dark red roofing (Street View).
SHED_W = dict(u0=262.70, u1=MAIN["u0"] + 0.05, v0=125.80, v1=130.95, z_out=19.95, z_wall=20.45)
SHED_E = dict(u0=MAIN["u1"] - 0.05, u1=301.95, v0=125.90, v1=132.05, z_out=21.15, z_wall=21.85)
T = 0.20   # lean-to roof slab thickness

# Not modelled (NOTES.md): the entry recess glazing itself (facade pass), the big trees NW and NE of the rear block (crowns to z 34 over u 262-275 / 292-305,
# v 140-153), the trees across Morewood Pl, small roof vents (z 28.9-29.0 at u 281-282 / 285, v 134), AC units
# and louvres at the front base, the picnic plaza and brick planters on the E, cars in the front lot.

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.85, 0.0),        # all walls + chimney: red / orange-red brick (Street View
                                                               # Nov 2020, front lot and Morewood Pl)
    "MAT_RoofMembrane": ((0.74, 0.72, 0.68, 1), 0.85, 0.0),    # flat roof: light grey membrane, streaked (Google top-down)
    "MAT_MetalPanel": ((0.84, 0.84, 0.82, 1), 0.4, 0.5),       # exhaust fans + ducts: white / galvanised (Street View)
    "MAT_RoofShingle": ((0.36, 0.20, 0.16, 1), 0.85, 0.0),     # lean-to roofs: dark red roofing (Street View)
    "MAT_MetalDark": ((0.25, 0.26, 0.27, 1), 0.6, 0.3),        # entrance canopy: dark metal fascia (Street View)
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


def add_leanto(name, S, z0, wall_side):
    """closed lean-to: brick walls up to the roof underside, a sloped slab (top z_wall at the building wall, z_out at
    the outer edge). wall_side 'E' = the building wall is at u1 (W enclosure), 'W' = at u0 (E enclosure)."""
    u0, u1, v0, v1 = S["u0"], S["u1"], S["v0"], S["v1"]
    zt = (lambda u: S["z_out"] + (S["z_wall"] - S["z_out"]) * (u - u0) / (u1 - u0)) if wall_side == "E" else \
         (lambda u: S["z_wall"] + (S["z_out"] - S["z_wall"]) * (u - u0) / (u1 - u0))
    # one closed solid: bottom, four walls, sloped top; the top face carries the roofing material
    pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    verts = [(*G(u, v), z0) for u, v in pts] + [(*G(u, v), zt(u)) for u, v in pts]
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return add_mesh(name, verts, faces, ["MAT_BrickRed", "MAT_RoofShingle"], [0, 1, 0, 0, 0, 0])


M = MAIN
z_ground = ground_min(rect(M["u0"], M["u1"], M["v0"], M["v1"])) - 1.0
z_ground_rear = ground_min(rect(REAR_N["u0"], REAR_N["u1"], REAR["v0"], REAR_N["v1"])) - 1.0
z_ground_w = ground_min(rect(SHED_W["u0"], SHED_W["u1"], SHED_W["v0"], SHED_W["v1"]), buf=0.5) - 0.5
z_ground_e = ground_min(rect(SHED_E["u0"], SHED_E["u1"], SHED_E["v0"], SHED_E["v1"]), buf=0.5) - 0.5

# ---- main bar, its two stepped-forward end bays, the rear block (all flat, top = roof) ----
add_box("M_Main", M["u0"], M["u1"], M["v0"], M["v1"], z_ground, Z_ROOF, ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
add_box("M_Bay_W", BAY_W["u0"], BAY_W["u1"], BAY_W["v0"], M["v0"] + 0.05, z_ground, Z_ROOF,
        ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
add_box("M_Bay_E", BAY_E["u0"], BAY_E["u1"], BAY_E["v0"], M["v0"] + 0.05, z_ground, Z_ROOF,
        ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
add_box("M_Rear", REAR["u0"], REAR["u1"], REAR["v0"], REAR["v1"], min(z_ground, z_ground_rear), Z_ROOF,
        ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
add_box("M_Rear_N", REAR_N["u0"], REAR_N["u1"], REAR_N["v0"], REAR_N["v1"], min(z_ground, z_ground_rear), Z_ROOF,
        ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
add_box("M_Canopy_E", CANOPY["u0"] - 0.05, CANOPY["u1"], CANOPY["v0"], CANOPY["v1"], CANOPY["z0"], CANOPY["z1"],
        ["MAT_MetalDark"])

# ---- front chimney stack, from the ground to 29.88 ----
add_box("M_Chimney", CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], z_ground, CHIM["z1"], ["MAT_BrickRed"])

# ---- rooftop fans and ducts ----
for nm, u0, u1, v0, v1, zt in RTU + DUCTS:
    add_box(nm, u0, u1, v0, v1, Z_ROOF - 0.10, zt, ["MAT_MetalPanel"])

# ---- lean-to enclosures against the end walls ----
add_leanto("M_Shed_W", SHED_W, z_ground_w, "E")
add_leanto("M_Shed_E", SHED_E, z_ground_e, "W")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "REAR", round(z_ground_rear, 2), "SHEDS", round(z_ground_w, 2), round(z_ground_e, 2),
      "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
