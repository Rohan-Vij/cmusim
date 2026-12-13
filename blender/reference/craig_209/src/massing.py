# 209 S. Craig St. (OSM way/173057616) massing for CMU Sim. Not CMU (cmu:false).
# Re-runnable; rebuilds CRAIG_209 > CRAIG_209_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_209.blend \
#       --python blender/reference/craig_209/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_209/ref.json
# (src/_pts.npy; src/grid.py prints height grids in G, src/prof.py profiles along an axis, src/fit.py fits the roof
# planes). NOTES.md has the tables.
# Frames (identical to craig_207 next door, so the shared party wall lines up exactly):
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.07 deg CCW from world: u = x cos + y sin, v = -x sin + y cos,
#       x = u cos - v sin, y = u sin + v cos. +u = east (rear, Zebina Way side; the S. Craig St front faces -u),
#       +v = north (toward 207 S. Craig).
# Building: the second of the row of four attached 19th-c. brick row houses between 205 S. Craig and Winthrop St
# (207, 209, 211 = way/173057617, the Winthrop corner way/173057618). Same street front as 207: two brick storeys,
# cream box cornice at 13.20-13.75, a slate mansard storey with one gabled dormer, a crowned flat roof behind.
#   - main block (front 10 m) over the full width;
#   - S ell (v 133.80..136.10, the S party-wall half of the rear): the flat roof runs on to u -252.85 a little higher
#     (16.36), then a lean-to roof falls to the E in two pitches (34 deg, then 19 deg) to an eave at u -247.9;
#   - N shed (v 136.10..139.92, u -256.02..-250.05): roof sloping down to the S (15.82 at the 207 party wall, 13.76
#     at the ell), the mirror of 207's shed (which slopes down to the N): together a butterfly roof over the party
#     wall. A steep strip off the main block's rear edge, and a brick rear parapet (flat 15.92 over its N half);
#   - rear one-storey addition behind the shed (u -250.05..-247.9, roof 9.53, beyond the OSM outline).
# 207 S. Craig (craig_207 hero) shares the N party wall v 139.92 (and models 209's half of the shared front stoop);
# 211 S. Craig (way/173057617) shares the S party wall v 133.80, where the two chimneys straddle the line (only the
# 209 halves are built here).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_209", "CRAIG_209", "CRAIG_209_MASSING"

TH = 5.07
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Party walls: N with 207 at v 139.92 (OSM; = craig_207's V_S), S with 211 at v 133.80 (OSM; both chimneys straddle it,
#   centred at v 133.83 / 133.95).
V_S, V_N = 133.80, 139.92
# Street front: identical to 207 (one continuous facade). Cornice ledge z 13.72 (n 8-11 per 0.25 m bin) from u -266.30
#   to -265.70, nothing in front of -266.30. Brick face set at u -265.98 like 207 (OSM -265.61).
U_CORNICE, U_WALL = -266.32, -265.98
Z_EAVE = 13.75
Z_CORNICE_BOT = 13.20
# Mansard: same slope as 207 (returns 14.18 at u -265.50, 14.98 at -265.00, 15.53 at -264.75, 16.16 at -264.50).
U_MANS_FOOT, U_MANS_TOP = -265.65, -264.32
# Main flat roof: 376 returns u -264.1..-256.5, v 134.5..139.7:
#   z = -700.468289 - 5.503619 u - 0.010576 u^2 + 0.005942 v (med |res| 0.029). Crown 16.35 at u -260.19, 16.18 at the
#   N-half rear wall u -256.02 (roof edge: 16.2 at u -256.15, 15.7-15.8 from -256.08).
U_MAIN_REAR = -256.02
U_CROWN = -260.19


def z_main(u, v=136.86):
    return -700.468289 - 5.503619 * u - 0.010576 * u * u + 0.005942 * v


# Chimneys on the S party wall (209 halves only; 211 S. Craig owns the rest):
#   A: 11 returns 17.10-17.36 at u -262.66..-262.11, v 133.42..134.29 -> u -262.75..-261.95, v ..134.32, top 17.32
#   B: 14 returns 17.29-17.58 at u -258.07..-257.34, v 133.44..134.46 -> u -258.15..-257.25, v ..134.48, top 17.45
CHIMNEYS = [("M_Chimney_A", -262.75, -261.95, V_S, 134.32, 17.32),
            ("M_Chimney_B", -258.15, -257.25, V_S, 134.48, 17.45)]
# Raised parts on the main roof (returns 0.12-0.28 m above the fit, flat-topped):
#   ridge / skylight curb: 34 returns 16.46-16.58 at u -260.13..-259.38, v 135.44..138.64 (a 3.2 m-long strip running
#     across the roof; the DSM's worst cells sat on it before it was modelled);
#   roof hatch: 13 returns 16.38-16.57 at u -258.24..-257.13, v 136.70..137.62.
ROOF_BOXES = [("M_RoofRidge", -260.15, -259.35, 135.40, 138.70, 16.52),
              ("M_RoofHatch", -258.25, -257.10, 136.65, 137.70, 16.48)]
# Gabled dormer in the mansard: returns 0.6-1.3 m above the mansard plane at v 136.81..137.77, u -265.44..-264.98;
#   ridge 15.82 at v 137.37, eave-height returns 15.2-15.36 at the cheeks. Like 207's (ridge 15.85, eave 15.30).
DORMER_V = (136.70, 137.90)
DORMER_U = (-265.58, -264.45)
DORMER_EAVE, DORMER_RIDGE = 15.30, 15.85
# S ell (v 133.80..136.10): flat part 16.36 (40 returns u -255.8..-253.2, med |res| 0.04) to u -252.85; then
#   pitch 1: z = -157.739419 - 0.67095 u + 0.031854 v (40 returns u -252.6..-249.9, med |res| 0.026): 16.21 at
#            u -252.85, 14.16 at -249.85 (v 135);
#   pitch 2: z = -72.314697 - 0.345938 u (27 returns u -249.8..-247.9, med |res| 0.013): 13.44 at the eave u -247.9
#            (last returns 13.47 at u -248.0; nothing beyond).
#   N edge: max 16.39 in the v 136.00 bin, 14.29 in the 136.25 bin (the shed) -> v 136.10.
V_ELL_N = 136.10
U_ELL_FLAT, Z_ELL_FLAT = -252.85, 16.36
U_ELL_KINK, U_ELL_EAVE = -249.85, -247.90


def z_ell1(u, v=135.0):
    return -157.739419 - 0.67095 * u + 0.031854 * v


def z_ell2(u):
    return -72.314697 - 0.345938 * u


# N shed (v 136.10..139.92): z = -64.479439 + 0.539419 v - 0.019059 u (105 returns u -255.2..-250.8, med |res| 0.04):
#   15.82 at the N party wall (207's shed: 15.89 there), 13.76 at the ell's N wall (u -253).
#   Steep strip off the main block's rear edge: returns fall from 16.2 at u -256.15 to the shed plane by u -255.35
#   (S end: 15.34 at -255.76, 14.80 at -255.54, 14.29 at -255.21); modelled as a slope from 16.05 at u -256.02 to the
#   shed plane at -255.35. Rear wall face u -250.05 (shed returns to u -250.7, the low roof's from -250.00).
U_STRIP, U_SHED_REAR = -255.35, -250.05


def z_shed(v, u=-253.0):
    return -64.479439 + 0.539419 * v - 0.019059 * u


# Rear brick parapet of the shed: flat top 15.92 over v 138.0..139.92 (11 returns 15.65-15.96 at u -250.58..-250.03);
#   S of v 138.0 it follows the shed plane + 0.2 (returns 14.0-14.5).
U_PARAPET0 = -250.55
V_PARAPET_STEP, Z_PARAPET = 138.0, 15.92
# Rear one-storey addition (Zebina Way side; not in the OSM outline): flat roof 9.53 (66 returns u -249.9..-246.8,
#   med |res| 0.04); clean 9.4-9.6 returns from u -250.00 to -248.25 over v 136.3..139.9, mixed 8.1-9.9 beyond
#   (yard clutter, not modelled). E face set at u -247.90 (the ell's eave line).
LOW = (U_SHED_REAR, -247.90, V_ELL_N, V_N, 9.53)

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int(round((x - X0) / C)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / C)), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(u0, u1, v0, v1, off=1.5):
    out = []
    for k in range(41):
        t = k / 40
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * t), (u1 + off, v0 + (v1 - v0) * t),
                       (u0 + (u1 - u0) * t, v0 - off), (u0 + (u1 - u0) * t, v1 + off)):
            out.append(dem_at(*G(u, v)))
    return out


_g = ring_ground(U_CORNICE, U_ELL_EAVE, V_S, V_N)
Z_GROUND_MIN, Z_GROUND_MAX = min(_g), max(_g)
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

# Shared names / values with craig_207 / craig_205 so the runtime shares them.
MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),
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
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    zs = [v.co.z for v in bm.verts]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def P(u, v, z):
    return (*G(u, v), z)


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mi=0, side_mi=0):
    bm = bmesh.new()
    lo = [bm.verts.new(P(u, v, z0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    hi = [bm.verts.new(P(u, v, z1)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    bm.faces.new(hi).material_index = top_mi
    bm.faces.new(lo[::-1]).material_index = side_mi
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]]).material_index = side_mi
    return finish(name, bm, mats)


def loft(name, sec0, sec1, axis, a0, a1, mats, mat_of_edge, cap_mi=0):
    """Closed solid between two sections with the same vertex count: sec0 at a0, sec1 at a1, each a list of (s, z)
    across the extrusion axis ('u' or 'v'). mat_of_edge[i] = material index of the side from vertex i to i+1."""
    bm = bmesh.new()

    def pt(s, z, a):
        return P(a, s, z) if axis == "u" else P(s, a, z)

    r0 = [bm.verts.new(pt(s, z, a0)) for s, z in sec0]
    r1 = [bm.verts.new(pt(s, z, a1)) for s, z in sec1]
    n = len(sec0)
    bm.faces.new(r0).material_index = cap_mi
    bm.faces.new(r1[::-1]).material_index = cap_mi
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([r0[i], r0[j], r1[j], r1[i]]).material_index = mat_of_edge[i]
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    return finish(name, bm, mats)


def prism(name, section, axis, a0, a1, mats, mat_of_edge, cap_mi=0):
    return loft(name, section, section, axis, a0, a1, mats, mat_of_edge, cap_mi)


# ---- main block: brick walls to the cornice, slate mansard on the street front, crowned flat roof ----
main = [(U_WALL, Z_BASE), (U_MAIN_REAR, Z_BASE), (U_MAIN_REAR, z_main(U_MAIN_REAR)), (U_CROWN, z_main(U_CROWN)),
        (U_MANS_TOP, z_main(U_MANS_TOP)), (U_MANS_FOOT, Z_EAVE), (U_WALL, Z_EAVE)]
# materials: 0 brick, 1 slate, 2 roof membrane, 3 trim (the ledge on top of the wall behind the cornice)
prism("M_Main", main, "v", V_S, V_N, ["MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneDark", "MAT_TrimWhite"],
      [0, 0, 2, 2, 1, 3, 0], cap_mi=0)
print("main roof z: mansard top", round(z_main(U_MANS_TOP), 2), "crown", round(z_main(U_CROWN), 2), "rear",
      round(z_main(U_MAIN_REAR), 2))
add_box("M_Cornice", U_CORNICE, U_WALL + 0.02, V_S, V_N, Z_CORNICE_BOT, Z_EAVE, ["MAT_TrimWhite"])
for nm, cu0, cu1, cv0, cv1, cz in CHIMNEYS:
    add_box(nm, cu0, cu1, cv0, cv1, z_main(cu0) - 0.3, cz, ["MAT_BrickRed"])
for nm, ru0, ru1, rv0, rv1, rz in ROOF_BOXES:
    add_box(nm, ru0, ru1, rv0, rv1, z_main(ru0) - 0.2, rz, ["MAT_RoofMembraneDark"])
dv0, dv1 = DORMER_V
dmid = (dv0 + dv1) / 2
dsec = [(dv0, Z_EAVE + 0.1), (dv1, Z_EAVE + 0.1), (dv1, DORMER_EAVE), (dmid, DORMER_RIDGE), (dv0, DORMER_EAVE)]
prism("M_Dormer", dsec, "u", DORMER_U[0], DORMER_U[1], ["MAT_TrimWhite", "MAT_Slate"], [0, 0, 1, 1, 0], cap_mi=0)

# ---- S ell: flat roof run-on, then a two-pitch lean-to falling to the E ----
esec = [(U_MAIN_REAR - 0.02, Z_BASE), (U_ELL_EAVE, Z_BASE), (U_ELL_EAVE, z_ell2(U_ELL_EAVE)),
        (U_ELL_KINK, 0.5 * (z_ell1(U_ELL_KINK) + z_ell2(U_ELL_KINK))), (U_ELL_FLAT, z_ell1(U_ELL_FLAT)),
        (U_ELL_FLAT, Z_ELL_FLAT), (U_MAIN_REAR - 0.02, Z_ELL_FLAT)]
prism("M_Ell_S", esec, "v", V_S, V_ELL_N, ["MAT_BrickRed", "MAT_RoofMembraneDark"], [0, 0, 1, 1, 0, 1, 0], cap_mi=0)
print("ell roof z: flat", Z_ELL_FLAT, "pitch top", round(z_ell1(U_ELL_FLAT), 2), "kink",
      round(0.5 * (z_ell1(U_ELL_KINK) + z_ell2(U_ELL_KINK)), 2), "eave", round(z_ell2(U_ELL_EAVE), 2))


# ---- N shed: roof sloping down to the S, steep strip off the main block's rear edge ----
def shed_sec(v):
    return [(U_MAIN_REAR - 0.02, Z_BASE), (U_SHED_REAR, Z_BASE), (U_SHED_REAR, z_shed(v, U_SHED_REAR)),
            (U_STRIP, z_shed(v, U_STRIP)), (U_MAIN_REAR - 0.02, max(16.05, z_shed(v, U_MAIN_REAR) + 0.05))]


loft("M_Shed_N", shed_sec(V_ELL_N), shed_sec(V_N), "v", V_ELL_N, V_N, ["MAT_BrickRed", "MAT_RoofMembraneDark"],
     [0, 0, 1, 1, 0], cap_mi=0)
print("shed roof z", round(z_shed(V_N), 2), "(N) ->", round(z_shed(V_ELL_N), 2), "(S)")
# rear brick parapet: shed + 0.2 S of the step, flat 15.92 N of it
pu0, pu1 = U_PARAPET0, U_SHED_REAR
loft("M_Parapet_E_S", [(V_ELL_N, z_shed(V_ELL_N, pu0) - 0.3), (V_PARAPET_STEP, z_shed(V_PARAPET_STEP, pu0) - 0.3),
                       (V_PARAPET_STEP, z_shed(V_PARAPET_STEP, pu0) + 0.2), (V_ELL_N, z_shed(V_ELL_N, pu0) + 0.2)],
     [(V_ELL_N, z_shed(V_ELL_N, pu1) - 0.3), (V_PARAPET_STEP, z_shed(V_PARAPET_STEP, pu1) - 0.3),
      (V_PARAPET_STEP, z_shed(V_PARAPET_STEP, pu1) + 0.2), (V_ELL_N, z_shed(V_ELL_N, pu1) + 0.2)],
     "u", pu0, pu1, ["MAT_BrickRed"], [0, 0, 0, 0], cap_mi=0)
add_box("M_Parapet_E_N", pu0, pu1, V_PARAPET_STEP, V_N, z_shed(V_PARAPET_STEP, pu0) - 0.3, Z_PARAPET,
        ["MAT_BrickRed"])

# ---- rear one-storey addition ----
lu0, lu1, lv0, lv1, lz = LOW
add_box("M_Rear_Low", lu0 - 0.02, lu1, lv0, lv1, Z_BASE, lz, ["MAT_BrickRed", "MAT_RoofMembraneDark"], top_mi=1)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b_ in built:
    print("built", b_)
print("Z_GROUND", round(Z_GROUND_MIN, 2), "..", round(Z_GROUND_MAX, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
