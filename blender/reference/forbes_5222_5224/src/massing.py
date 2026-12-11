# 5222-5224 Forbes Avenue (OSM way/544174046, CMU-owned brick twin house, 1928) massing for CMU Sim. Re-runnable;
# rebuilds FORBES_5222_5224 > FORBES_5222_5224_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_5222_5224.blend \
#       --python blender/reference/forbes_5222_5224/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/forbes_5222_5224/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 20.61 and prints maps; src/map.py prints
# max / p50 / min / n maps of a window; src/fit.py the plane fits, extents and wall lines; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (684.232, -334.442) (the OSM S corner), rotated TH = 28.95 deg CCW. The OSM
#       outline edges run at 30.8 deg, but both lidar gable-wall lines fit at -1.85 deg to that (123 + 164 wall returns,
#       mad 0.06 m), so G follows the lidar. u = dx cos + dy sin (+u = ENE, toward Forbes Ave), v = -dx sin + dy cos
#       (+v = NNW). The street front (Forbes Ave) is the +u face; the side walls are the SE (v -) and NW (v +) gables.
#   All heights are h = z - 20.61 (the median bare-earth level of ref.json); Z = 20.61 + h.
# Building: a two-storey red-brick side-gabled twin (two units side by side along v, split at v ~4.98), 1928. Deep
#   eaves (~0.75 m) and rakes (~0.45 m), dark grey shingle roof, a wide rear shed dormer that runs up to the ridge, two
#   chimneys on the front slope near the gable walls, and a full-width front porch with a low shed roof that meets the
#   front wall below the second-floor sills. The ground falls ~2.5 m from the rear yard to Forbes Ave.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "forbes_5222_5224", "FORBES_5222_5224", "FORBES_5222_5224_MASSING"

OX, OY, TH = 684.232, -334.442, 28.95
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 20.61


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 20.61) ----------------
# Walls (wall-face returns, src/fit.py):
#   SE gable wall v -0.03 (p10/50/90 -0.13 / -0.03 / 0.09, 123 returns h 1.7..6.8)
#   NW gable wall v 9.99 (p10/50/90 9.88 / 9.99 / 10.12, 164 returns)
#   rear wall u 1.25 (16 returns h 2.6..4.7 at u 1.06..1.59, p50 1.24; the eave hides the upper wall)
#   front wall u 12.90: not seen directly; the porch roof returns reach u 12.92 (h 5.1-5.3) under the main eave, so the
#   wall stands at or just behind that (eave overhang 0.90 vs 0.75 at the rear)
WALL_SE, WALL_NW, WALL_R, WALL_F = -0.03, 9.99, 1.25, 12.90

# Main roof (plane fits, chimneys / dormer excluded): rear h = 6.688 + 0.4493 u (573 returns, med |res| 0.033),
#   front h = 13.195 - 0.4446 u (914 returns, med |res| 0.024); the small v terms (+0.0074 / -0.0072 m/m) are
#   evaluated at the mid-width v 5 (rear 6.725, front 13.159). -> ridge u 7.20 h 9.96, ~24 deg pitch.
#   Eave edges: rear u 0.50 (min 0.50, p2 0.55), front u 13.80 (p98 13.76, max 13.86); rake edges v -0.45 (p2 -0.30, min -0.68) and 10.45 (p98 10.35, max 10.69).
def roof_r(u):
    return 6.725 + 0.4493 * u


def roof_f(u):
    return 13.159 - 0.4446 * u


RIDGE_U = (13.159 - 6.725) / (0.4493 + 0.4446)
RIDGE_H = roof_r(RIDGE_U)
EAVE_R, EAVE_F, RAKE_SE, RAKE_NW = 0.50, 13.80, -0.45, 10.45
T_ROOF = 0.22                      # vertical roof-slab thickness (fascia depth)

# Rear shed dormer (both units): roof h = 9.16 + 0.1038 u + 0.0084 v (284 returns, med |res| 0.025; the v term is
#   folded in at v 4.8), v 2.45..7.15 (min/max 2.41 / 7.18), roof edge u 0.80 (p2 0.81). It meets the main rear plane
#   at the ridge, so the dormer roof runs from its eave up to the ridge. Its face is assumed at the rear wall line +0.05.
def dorm(u):
    return 9.20 + 0.1038 * u


DORM_V0, DORM_V1, DORM_EAVE, DORM_FACE = 2.45, 7.15, 0.80, WALL_R + 0.05

# Chimneys (returns > 0.3 m above the front plane):
#   SE u 10.08..11.20, v -0.13..0.42, top 9.82-9.87 (21 returns): stands on the SE gable wall line.
#   NW u 10.46..10.78, v 9.61..10.04, top 8.89-9.03 (7 returns): a short stub on the NW gable wall line.
CHIMNEYS = [
    ("M_Chimney_SE", 10.05, 11.20, -0.15, 0.45, 9.86),
    ("M_Chimney_NW", 10.38, 10.88, 9.55, 10.08, 9.02),
]

# Front porch: low shed roof h = 7.561 - 0.215 u (284 returns, med |res| 0.068) from u 13.40 to the front edge
#   u 16.20 (p98 16.17, max 16.24; h 4.08), v -0.40..10.40 (min -0.42, max 10.43). Next to the wall it steepens: returns
#   at u 12.92..13.30 sit 0.3-0.6 m above the plane (h 5.0-5.35), so the top runs (12.90, 5.20) -> (13.40, 4.80) -> plane.
#   Floor level h 0.70 is NOT measured (the lidar keeps only returns > 1.5 m above bare earth): it comes from Street View
#   Nov 2024 (porch roof just under the second-floor sills, 2 storeys to the eave) +- 0.3 m. Brick corner piers and a
#   middle pier between the two entrance stairs (Street View); positions are estimates for the facade pass.
def porch(u):
    return 7.561 - 0.215 * u


PORCH_U1, PORCH_V0, PORCH_V1, PORCH_T = 16.20, -0.40, 10.40, 0.30
PORCH_KINK_U, PORCH_KINK_H, PORCH_WALL_H = 13.40, 4.80, 5.20
PORCH_FLOOR, PORCH_DECK_U1 = 0.70, 16.00
PIERS = [("M_PorchPier_SE", -0.03, 0.42), ("M_PorchPier_Mid", 4.76, 5.20), ("M_PorchPier_NW", 9.54, 9.99)]
PIER_U0 = 15.55

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(poly, off=1.0):
    out = []
    n = len(poly)
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / L, -(u1 - u0) / L          # outward normal of a CCW polygon
        for t in range(21):
            f = t / 20
            out.append(dem_at(*G(u0 + (u1 - u0) * f + nu * off, v0 + (v1 - v0) * f + nv * off)))
    return out


# Bases: 0.3 m below the lowest bare-earth cell within 1 m outside each footprint.
_g = ring_ground([(WALL_R, WALL_SE), (WALL_F, WALL_SE), (WALL_F, WALL_NW), (WALL_R, WALL_NW)])
Z_BASE = round(min(_g) - 0.3, 2)
_gp = ring_ground([(WALL_F, WALL_SE), (PORCH_DECK_U1, WALL_SE), (PORCH_DECK_U1, WALL_NW), (WALL_F, WALL_NW)])
Z_BASE_PORCH = round(min(_gp) - 0.3, 2)
hb, hbp = Z_BASE - H0, Z_BASE_PORCH - H0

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
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),         # walls, chimneys, porch piers: red brick (SV Nov 2024)
    "MAT_RoofShingle": ((0.22, 0.23, 0.24, 1), 0.85, 0.0),     # main, dormer and porch roofs: dark grey shingle (G3D)
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),        # soffits / fascias (facade pass refines)
    "MAT_SidingWhite": ((0.80, 0.80, 0.77, 1), 0.8, 0.0),      # rear dormer face + cheeks: light siding (G3D, unsure)
    "MAT_Concrete": ((0.62, 0.61, 0.58, 1), 0.9, 0.0),         # porch deck / front steps: concrete (SV Nov 2024)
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


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def prism_v(name, v0, v1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: section prof [(u, h), ...] extruded along v from v0 to v1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v0), Z(h))) for u, h in prof]
    b = [bm.verts.new((*G(u, v1), Z(h))) for u, h in prof]
    f = bm.faces.new(a)
    f.material_index = cap_mat
    f = bm.faces.new(b[::-1])
    f.material_index = cap_mat
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def box(name, u0, u1, v0, v1, h0, h1, mats):
    return prism_v(name, v0, v1, [(u0, h0), (u1, h0), (u1, h1), (u0, h1)], mats)


# ---- brick body with the gable triangles, up to the underside of the roof slab ----
prism_v("M_Body", WALL_SE, WALL_NW,
        [(WALL_R, hb), (WALL_F, hb), (WALL_F, roof_f(WALL_F) - T_ROOF), (RIDGE_U, RIDGE_H - T_ROOF),
         (WALL_R, roof_r(WALL_R) - T_ROOF)], ["MAT_BrickRed"])

# ---- main roof slab with the measured eave / rake overhangs ----
# section edges: 0 rear slope (top), 1 front slope (top), 2 front fascia, 3 front soffit, 4 rear soffit, 5 rear fascia
prism_v("M_Roof", RAKE_SE, RAKE_NW,
        [(EAVE_R, roof_r(EAVE_R)), (RIDGE_U, RIDGE_H), (EAVE_F, roof_f(EAVE_F)), (EAVE_F, roof_f(EAVE_F) - T_ROOF),
         (RIDGE_U, RIDGE_H - T_ROOF), (EAVE_R, roof_r(EAVE_R) - T_ROOF)],
        ["MAT_RoofShingle", "MAT_TrimWhite"], cap_mat=1, mat_of_edge=lambda i: 0 if i in (0, 1) else 1)

# ---- rear shed dormer: face at the rear wall line, roof from its eave up to the ridge (bottom buried in the body) ----
DH = dorm(DORM_EAVE) - 0.18
prism_v("M_Dormer", DORM_V0, DORM_V1,
        [(DORM_FACE, 6.6), (RIDGE_U - 0.05, 6.6), (RIDGE_U - 0.05, dorm(RIDGE_U - 0.05)), (DORM_EAVE, dorm(DORM_EAVE)),
         (DORM_EAVE, DH), (DORM_FACE, DH)],
        ["MAT_SidingWhite", "MAT_RoofShingle", "MAT_TrimWhite"], cap_mat=0,
        mat_of_edge=lambda i: {2: 1, 3: 2, 4: 2}.get(i, 0))

# ---- chimneys (bottoms buried in the roof) ----
for nm, u0, u1, v0, v1, top in CHIMNEYS:
    box(nm, u0, u1, v0, v1, 7.6, top, ["MAT_BrickRed"])

# ---- front porch: deck block, piers, shed roof ----
box("M_PorchDeck", WALL_F - 0.02, PORCH_DECK_U1, WALL_SE, WALL_NW, hbp, PORCH_FLOOR, ["MAT_Concrete"])
for nm, v0, v1 in PIERS:
    box(nm, PIER_U0, PORCH_DECK_U1, v0, v1, PORCH_FLOOR - 0.05, porch(PORCH_DECK_U1) - PORCH_T + 0.02, ["MAT_BrickRed"])
prism_v("M_PorchRoof", PORCH_V0, PORCH_V1,
        [(WALL_F - 0.02, PORCH_WALL_H), (PORCH_KINK_U, PORCH_KINK_H), (PORCH_U1, porch(PORCH_U1)),
         (PORCH_U1, porch(PORCH_U1) - PORCH_T), (PORCH_KINK_U, PORCH_KINK_H - PORCH_T),
         (WALL_F - 0.02, PORCH_WALL_H - PORCH_T)],
        ["MAT_RoofShingle", "MAT_TrimWhite"], cap_mat=1, mat_of_edge=lambda i: 0 if i in (0, 1) else 1)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_BASE", Z_BASE, "(h %.2f)" % hb, "Z_BASE_PORCH", Z_BASE_PORCH, "(h %.2f)" % hbp, "RIDGE", round(RIDGE_U, 3),
      round(RIDGE_H, 3), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
