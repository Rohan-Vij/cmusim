# Greek house OSM way/27630035 (Alpha Epsilon Pi S half / Sigma Alpha Epsilon N half, 1085 Morewood Ave, CMU) massing
# for CMU Sim. Re-runnable; rebuilds GREEK_HOUSE_27630035 > GREEK_HOUSE_27630035_MASSING, runs the lidar check and saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630035.blend \
#       --python blender/reference/greek_house_27630035/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json with src/look.py (max-z grids) and
# src/edges.py (outermost roof points + wall-face returns per side); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -22.7 deg (clockwise) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs across the house (larger u = ESE, toward the Alumni House lot),
#       v along Morewood Ave (larger v = NNE, away from Forbes Ave). At -22.7 deg every OSM edge is axis-parallel
#       (edge bearings 157.3 / 67.1 deg).
# Building: a three-storey flat-roofed 1970s-style double chapter house. A long block parallel to Morewood Ave (u 235-248,
# v 67.9-98.8) with a wing toward Morewood Ave in the middle (u 226.3-235, v 76.6-91.1) whose W face is two red-brick
# stair towers either side of a recessed strip. Red brick ends and towers, tan stucco panels between (facade pass), a
# flat membrane roof with a low brick parapet (raised on the wing's W front), two rooftop units with ducts, a few vents,
# and a brick flue chase on the E wall.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "greek_house_27630035", "GREEK_HOUSE_27630035", "GREEK_HOUSE_27630035_MASSING"

TH = -22.7
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls (src/edges.py, wall-face returns z 16.5-23 and the outermost roof points):
#   S wall v 67.85 (return peak 67.8-68.0, 360 returns; coping edge 67.7)
#   N wall v 98.80 (peak 98.6-98.9; coping edge 98.95)
#   E wall in four steps (per-metre bands, roof p98 / wall-return median):
#       v 67.85-71.8  u 247.95 (247.84-247.91 / 247.79-247.83)
#       v 71.8-81.5   u 247.65 (247.49-247.79 / 247.49-247.74)   <- the step seen in Street View from the E lot
#       v 81.5-92.8   u 247.95 (247.86-248.07 / 247.80-247.99)
#       v 92.8-98.8   u 248.45 (248.16-248.60 / 248.02-248.55)
#   W wall of the long block: S part u 235.25 (v 69-76: 235.10-235.52 / 235.14-235.50), N part u 235.95
#       (v 92-98: 235.76-236.00 / 235.94-236.05)
#   Wing: W face u 226.30 (returns 226.2-226.5), S wall v 76.60 (returns 76.3-76.8), N wall v 91.10 (returns 91.0-91.2);
#       a recess in the W face between the two stair towers, v 83.2-85.0 back to u 227.95 (band v 83: min u 227.96)
PLAN = [  # counter-clockwise outline (u, v)
    (235.25, 67.85), (247.95, 67.85), (247.95, 71.80), (247.65, 71.80), (247.65, 81.50), (247.95, 81.50),
    (247.95, 92.80), (248.45, 92.80), (248.45, 98.80), (235.95, 98.80), (235.95, 91.10), (226.30, 91.10),
    (226.30, 85.00), (227.95, 85.00), (227.95, 83.20), (226.30, 83.20), (226.30, 76.60), (235.25, 76.60),
]
Z_ROOF = 24.18     # membrane: 1000s of points at 24.1-24.25 (look.py 0.5 m grid)
Z_PARAPET = 24.38  # brick parapet / coping all round: edge cells 24.3-24.45
PAR_W = 0.30       # parapet thickness
Z_WPAR = 24.82     # wing W front (stair towers): edge points 24.65-24.9 over u 226.2-226.9 and around the recess
WPAR_W = 0.50

# Rooftop equipment (look.py 0.5 m grid + raw points): (name, u0, u1, v0, v1, top)
RTU = [
    ("M_RTU_N", 241.10, 244.45, 94.10, 96.00, 25.65),     # points 25.4-25.8 (fan centre 25.8)
    ("M_Duct_N", 244.45, 247.75, 95.00, 96.50, 25.15),    # 25.1-25.2 strip running E to the parapet
    ("M_RTU_S", 241.05, 244.50, 70.60, 72.50, 25.65),     # points 25.4-25.9
    ("M_Duct_S", 244.50, 247.50, 70.00, 71.50, 25.15),    # 25.1-25.2
    ("M_Vent_1", 236.60, 237.55, 84.90, 86.25, 25.27),    # 25.2-25.3
    ("M_Vent_2", 236.60, 237.55, 81.30, 82.60, 25.32),    # 25.2-25.4
    ("M_Vent_3", 238.55, 239.10, 81.60, 82.45, 25.30),
    ("M_Vent_4", 239.95, 240.50, 81.30, 82.30, 25.00),
    ("M_Vent_5", 239.95, 240.50, 85.00, 86.00, 25.00),
    ("M_Vent_6", 238.50, 239.05, 72.10, 72.95, 25.20),
]
# Flue chase on the E wall: roof points 25.8-25.93 over u 247.5-249.1, v 82.0-84.6; wall returns at u 248.5-248.9.
CHASE = ("M_Chase_E", 247.80, 248.95, 82.00, 84.60, 25.92)

# Not modelled (NOTES.md): the raised decks / terraces with railings off the wing's S and N faces (rail tops z 17.0-17.4
# at u 227-231, v 70-76 and v 92-93.5), the entrance canopies, steps and ramps, shrubs and trees along Morewood Ave
# (z 15.5-22.6 at u < 226), the trees S of the house (z 18-23 at v 63-66.5).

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),       # end walls, stair towers, E side: red-brown face brick
                                                              # (Street View Apr 2023 / Nov 2024); shared name
    "MAT_RoofMembrane": ((0.62, 0.62, 0.60, 1), 0.85, 0.0),  # flat roof: light grey membrane (Google top-down)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # rooftop units, ducts, vents, parapet coping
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


def add_poly_prism(name, ring, z0, z1, mats, top_mat=0, side_mat=0):
    """Closed prism over a (possibly concave) ring of (u, v), ring counter-clockwise."""
    n = len(ring)
    verts = [(*G(u, v), z0) for u, v in ring] + [(*G(u, v), z1) for u, v in ring]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [side_mat, top_mat]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(side_mat)
    return add_mesh(name, verts, faces, mats, fm)


z_ground = ground_min([G(u, v) for u, v in PLAN]) - 1.0

# ---- main volume: walls to the roof membrane (slot 0 brick sides, slot 1 membrane top) ----
add_poly_prism("M_Walls", PLAN, z_ground, Z_ROOF, ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)

# ---- parapet ring: one box per outline edge, PAR_W inside the wall line, Z_ROOF - 0.05 .. Z_PARAPET ----
# (the wing's W front and the recess get the taller tower parapet below instead)
n = len(PLAN)
k = 0
for i in range(n):
    (ua, va), (ub, vb) = PLAN[i], PLAN[(i + 1) % n]
    tower = (ua <= 228.0 and ub <= 228.0)     # W front of the wing incl. the recess walls
    if tower:
        continue
    w = PAR_W
    if va == vb:   # edge along u; interior is to the left of a CCW edge
        d = 1 if ub > ua else -1               # going +u -> interior is +v
        u0, u1 = min(ua, ub), max(ua, ub)
        v0, v1 = (va, va + w) if d > 0 else (va - w, va)
    else:          # edge along v
        d = 1 if vb > va else -1               # going +v -> interior is -u
        v0, v1 = min(va, vb), max(va, vb)
        u0, u1 = (ua - w, ua) if d > 0 else (ua, ua + w)
    if (u1 - u0) < 0.05 or (v1 - v0) < 0.05:
        continue
    k += 1
    add_box(f"M_Parapet_{k:02d}", u0, u1, v0, v1, Z_ROOF - 0.05, Z_PARAPET, ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)

# ---- wing W front: the two stair towers' raised parapet (W face + both sides of the recess and its back) ----
TW = [
    ("M_TowerParapet_S", 226.30, 226.30 + WPAR_W, 76.60, 83.20),
    ("M_TowerParapet_SR", 226.30, 227.95 + WPAR_W, 83.20 - WPAR_W, 83.20),   # S side of the recess
    ("M_TowerParapet_R", 227.95, 227.95 + WPAR_W, 83.20, 85.00),             # recess back
    ("M_TowerParapet_NR", 226.30, 227.95 + WPAR_W, 85.00, 85.00 + WPAR_W),   # N side of the recess
    ("M_TowerParapet_N", 226.30, 226.30 + WPAR_W, 85.00, 91.10),
]
for nm, u0, u1, v0, v1 in TW:
    add_box(nm, u0, u1, v0, v1, Z_ROOF - 0.05, Z_WPAR, ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)

# ---- rooftop units, ducts, vents ----
for nm, u0, u1, v0, v1, ztop in RTU:
    add_box(nm, u0, u1, v0, v1, Z_ROOF - 0.05, ztop, ["MAT_MetalPanel"])

# ---- flue chase on the E wall, ground to above the parapet ----
add_box(CHASE[0], CHASE[1], CHASE[2], CHASE[3], CHASE[4], z_ground, CHASE[5], ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
