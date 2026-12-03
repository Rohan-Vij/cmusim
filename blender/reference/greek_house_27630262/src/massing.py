# Greek Quad house OSM way/27630262 (Alpha Sigma Phi, 5031 Forbes Ave, CMU) massing for CMU Sim.
# Re-runnable; rebuilds GREEK_HOUSE_27630262 > GREEK_HOUSE_27630262_MASSING, runs the lidar check and saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630262.blend \
#       --python blender/reference/greek_house_27630262/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json with src/look.py (max-z grids),
# src/edges.py / src/bands.py (outermost roof points + wall-face returns) and src/pick.py (box stats); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -23.7 deg (clockwise) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the long block (larger u = ESE, toward Devon Rd),
#       v across it (larger v = NNE, away from Forbes Ave). At -23.7 deg every OSM edge is axis-parallel.
# Building: a three-storey flat-roofed T-plan chapter house. A long block (u 311.2-342.25, v 98.95-111.1) with a wing
# toward Forbes Ave in the middle (u 319.85-333.6, its S end widened to u 319.3-334.2 for v 89.6-92.85). Red brick
# ends, wing end and N side; cream stucco panels on the S faces of the long block and the wing's side faces (facade
# pass). Flat membrane roof with a low parapet and dark coping (raised along the wing's S front), two mushroom
# exhaust fans, a long rooftop unit at the E end, a brick chimney on the N wall and a one-storey shed-roof annex at
# the NW corner.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "greek_house_27630262", "GREEK_HOUSE_27630262", "GREEK_HOUSE_27630262_MASSING"

TH = -23.7
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls (bands.py per 1 m band: roof-edge p98 / wall-return median, z 22.8-28.2):
#   W wall u 311.2 (returns peak 311.2-311.4, roof from 311.0-311.2)
#   E wall u 342.25 (returns peak 342.0-342.3, roof to 342.3)
#   S wall of the long block v 98.95 both sides of the wing (98.88-99.03 / 98.91-99.03)
#   N wall v 111.10 (111.00-111.22 / 111.02-111.18); end bays project to v 111.50 over u 311.2-314.85 and
#       338.95-342.25 (111.49-111.58 both, edges.py: returns stop at u 314.6-314.8 and start at 339.0)
#   Wing: W face u 319.85 (319.79-319.97) and E face u 333.6 (333.53-333.84) for v 92.85-98.95; its S end widens
#       to u 319.3 (319.23-319.35) / 334.2 (334.17-334.32) for v 89.6-92.85 (wall returns at v 92.9-93.0 both
#       sides); S face v 89.6 (returns 89.58-89.68; trees in front reach z 33)
PLAN = [  # counter-clockwise outline (u, v)
    (311.20, 98.95), (319.85, 98.95), (319.85, 92.85), (319.30, 92.85), (319.30, 89.60), (334.20, 89.60),
    (334.20, 92.85), (333.60, 92.85), (333.60, 98.95), (342.25, 98.95), (342.25, 111.50), (338.95, 111.50),
    (338.95, 111.10), (314.85, 111.10), (314.85, 111.50), (311.20, 111.50),
]
Z_ROOF = 29.30     # membrane: 3619 points u 314-338 v 101-109, p5 29.23 / p50 29.29 / p95 29.36; wing p50 29.34
Z_PARAPET = 29.50  # coping all round: edge strips p95 29.46-29.52
PAR_W = 0.30
Z_SPAR = 29.85     # wing S front: a raised band v 89.5-90.1 at 29.65-30.06 (p50 29.80), u 319.4-334
SPAR_W = 0.50

# Rooftop equipment (pick.py, points above the membrane): (name, u0, u1, v0, v1, top)
RTU = [
    ("M_Fan_W", 324.05, 325.60, 99.25, 100.90, 30.80),     # mushroom exhaust fan (brown, top-down), 30.5-30.85
    ("M_Fan_E", 328.00, 329.50, 99.30, 101.00, 30.80),     # second fan, 30.3-30.86
    ("M_Vent_1", 324.60, 325.20, 103.40, 103.90, 30.15),   # small vent, 29.8-30.18
    ("M_Unit_E1", 337.70, 339.65, 104.60, 107.90, 30.70),  # long white unit / duct run (top-down): 30.6-30.7
    ("M_Unit_E2", 337.70, 339.65, 107.90, 111.25, 30.30),  # its lower N part: 30.1-30.35
]
# Brick chimney on the N wall: points 30.3-30.89 over u 325.6-327.9, v 110.6-112.35 (wall returns to 112.25);
# Street View from Morewood Pl (Nov 2020) shows it standing proud of the N face and above the roof.
CHIMNEY = ("M_Chimney_N", 325.60, 327.95, 110.60, 112.35, 30.85)
# One-storey brick annex at the NW corner with a shed roof falling N: points 21.95 at v 111.85 down to 21.1 at
# v 114.2, u 311.15-315.08 (Street View Nov 2020: small brick lean-to with a dark roof beside the NW stair).
ANNEX = ("M_Annex_NW", 311.15, 315.10, 111.50, 114.25, 22.00, 21.10)
# Lean-to on the E wall (Devon Rd side): a solid plane (point spread 0.07) falling E from 23.1 at the wall to 22.4,
# u 342.25-345.0, v 105.0-108.3 (look.py 0.25 m grid); grade 20.06. Shed roof, axis along u (high end at the wall).
LEANTO = ("M_LeanTo_E", 342.25, 345.00, 105.00, 108.30, 23.10, 22.40)

# Not modelled (NOTES.md): the raised terraces with white railings off the wing's W side (rail tops 22.2-22.5 at
# u 317-319.2, v 90.5-93) and E side (a flat surface 21.8-22.3 at u 334-341.4, v 88-99, deck or canopy), steps,
# ramps, and the trees along Forbes Ave (z to 33) and W of the house.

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),       # end walls, wing end, N side: red-brown face brick
                                                              # (Street View Nov 2020 / Nov 2024); shared name
    "MAT_RoofMembrane": ((0.62, 0.62, 0.60, 1), 0.85, 0.0),  # flat roof: light grey membrane (Google top-down)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # fans, rooftop unit, vents, coping, annex roof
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
# (the wing's S front gets the raised parapet below instead)
n = len(PLAN)
k = 0
for i in range(n):
    (ua, va), (ub, vb) = PLAN[i], PLAN[(i + 1) % n]
    if va == vb == 89.60:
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

# ---- wing S front: raised parapet ----
add_box("M_Parapet_S_Wing", 319.30, 334.20, 89.60, 89.60 + SPAR_W, Z_ROOF - 0.05, Z_SPAR,
        ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)

# ---- rooftop fans, vents, unit ----
for nm, u0, u1, v0, v1, ztop in RTU:
    add_box(nm, u0, u1, v0, v1, Z_ROOF - 0.05, ztop, ["MAT_MetalPanel"])

# ---- chimney on the N wall, ground to above the roof ----
add_box(CHIMNEY[0], CHIMNEY[1], CHIMNEY[2], CHIMNEY[3], CHIMNEY[4], z_ground, CHIMNEY[5],
        ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)

# ---- NW annex: shed roof falling N (verts: bottom ring, then top ring with the N edge lower) ----
FACES6 = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
nm, u0, u1, v0, v1, zhi, zlo = ANNEX
verts = [(*G(u0, v0), z_ground), (*G(u1, v0), z_ground), (*G(u1, v1), z_ground), (*G(u0, v1), z_ground),
         (*G(u0, v0), zhi), (*G(u1, v0), zhi), (*G(u1, v1), zlo), (*G(u0, v1), zlo)]
add_mesh(nm, verts, FACES6, ["MAT_BrickRed", "MAT_MetalPanel"], [0, 1, 0, 0, 0, 0])

# ---- E lean-to: shed roof falling E (+u) ----
nm, u0, u1, v0, v1, zhi, zlo = LEANTO
verts = [(*G(u0, v0), z_ground), (*G(u1, v0), z_ground), (*G(u1, v1), z_ground), (*G(u0, v1), z_ground),
         (*G(u0, v0), zhi), (*G(u1, v0), zlo), (*G(u1, v1), zlo), (*G(u0, v1), zhi)]
add_mesh(nm, verts, FACES6, ["MAT_BrickRed", "MAT_MetalPanel"], [0, 1, 0, 0, 0, 0])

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
