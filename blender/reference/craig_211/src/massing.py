# 211 S. Craig St. (OSM way/173057617) massing for CMU Sim. Not CMU (cmu:false). Tenant (Google Maps, Dec 2026):
# Neuraville Inc (software company, floor 1); an office row house, no storefront.
# Re-runnable; rebuilds CRAIG_211 > CRAIG_211_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_211.blend \
#       --python blender/reference/craig_211/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_211/ref.json
# (src/_pts.npy; src/grid.py prints height grids in G, src/prof.py profiles along an axis, src/fit.py fits planes).
# NOTES.md has the tables.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.07 deg CCW from world (the OSM outline's long edges, 5.10 / 5.06 deg; the same frame
#       as craig_207, so the row's numbers line up): u = x cos + y sin, v = -x sin + y cos,
#       x = u cos - v sin, y = u sin + v cos. +u = east (rear, Zebina Way side; the S. Craig front faces -u),
#       +v = north (toward 209 S. Craig).
# Building: the third of the row of four flat-roofed 19th-c. brick row houses between 205 S. Craig and Winthrop St
# (207 Crepes Parisiennes = craig_207, 209 = way/173057616, 211 = this, the Winthrop corner way/173057618):
#   - main block (front 10 m): two brick storeys + a slate mansard storey on the street front with one gabled dormer,
#     a box cornice at the mansard foot, crowned flat roof behind; two party-wall chimneys on the N wall (shared
#     with 209);
#   - rear ell along the S party wall (6 m deep, 3.5 m wide): its roof is the N half of a gable whose ridge is the
#     party line with the corner house (the corner house's ell is the S half), a brick chimney at its rear wall;
#   - N of the ell: a shed roof sloping down to the E over the rear porches / galleries (Street View, Winthrop St
#     Nov 2024: two levels of wooden porches with a stair), shared with 209 (the roof runs on across the party line).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_211", "CRAIG_211", "CRAIG_211_MASSING"

TH = 5.07
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Side walls (both party walls, roofs run on across them with no seam).
#   S: the rear ell roofs of 211 (z = 82.204 + 0.0039 u - 0.51162 v, 142 returns, med |res| 0.012) and the corner
#      house (z = -49.459 - 0.0075 u + 0.49525 v, 77 returns, 0.018) meet in a ridge at v 127.90 (z 15.78);
#      OSM 128.00. The front roof shows a party-wall coping bump (16.33-16.38) at v 127.75-128.25. Set 127.95.
#   N: OSM 133.80, the middle of the two party-wall chimneys (v 133.42..134.29 and 133.44..134.46). The dormers of
#      the row (207 142.79 = its centre, 209 ~137.3, this ~130.4, the corner ~125.2) put the line within +-0.5 m.
V_S, V_N = 127.95, 133.80
# Street front: same row and same lines as craig_207. Box cornice + gutter top z 13.73-13.84 from u -266.30 to
#   -265.70 (n 7-12 per 0.2 m bin), nothing beyond -266.3 above 7.5 m. Brick face at u -265.98 as in craig_207
#   (Street View: the brick of 207 / 209 / 211 / corner runs flush under one continuous cornice line).
U_CORNICE, U_WALL = -266.32, -265.98
Z_EAVE = 13.76                      # cornice top / mansard foot (median 13.75-13.77)
Z_CORNICE_BOT = 13.20               # Street View: the cornice band sits on the 2nd-floor window heads, as at 207
# Mansard: 13.82 at u -265.6, 14.35 at -265.3, 14.76 at -265.0, 15.3-15.6 at -264.7, flat roof 16.23 from -264.4.
#   Line fit off the dormer (28 returns, med |res| 0.09): slope 1.62, foot 13.76 at u -265.55; the flat-roof returns
#   start at -264.4, so the top stays at -264.38 and the foot goes to -265.62 (slope 1.80, ~61 deg).
U_MANS_FOOT, U_MANS_TOP = -265.62, -264.38
# Flat main roof behind the mansard (436 returns u -264.3..-256.2, med |res| 0.019):
#   z = 16.31029 - 0.0058756 (u + 260) - 0.0073376 (u + 260)^2 - 0.000365 (v - 130.9) -> 16.20 at the mansard top,
#   crown 16.31 at u -260.4, 16.17 at the rear wall. Main block rear wall: the roof (p50 16.18-16.20) reaches
#   u -256.0 in both strips; the 0.25 m bin at -255.75 is mixed (ell side p50 15.54, porch side 16.19) and the ell
#   plane starts at -255.5 -> u -255.80.
U_MAIN_REAR = -255.80


def z_main(u, v=130.9):
    d = u + 260.0
    return 16.31029 - 0.0058756 * d - 0.0073376 * d * d - 0.000365 * (v - 130.9)


U_CROWN = -260.0 - 0.0058756 / (2 * 0.0073376)
# Party-wall chimneys on the N wall (straddle the line with 209; built whole here, see NOTES.md):
#   C1: 9 returns z 17.10-17.36 at u -262.66..-262.11, v 133.42..134.29; C2: 13 returns 17.29-17.58 at
#   u -258.07..-257.34, v 133.44..134.46.
#   Boxes trimmed to the roof returns beside them (C1: roof 16.26 at (-262.68, 133.09), 16.38 at (-262.28, 134.42);
#   C2: roof 16.31 at (-257.31, 133.98), 16.25 at (-257.63, 133.29), 16.29 at (-258.18, 133.59)).
#   Facade pass: craig_209 builds the 209 halves (v 133.80..134.32 / ..134.48, u -262.75..-261.95 / -258.15..-257.25,
#   tops 17.32 / 17.45, its caps stop at v 133.80), so these are now the 211 halves only, on 209's u extents and tops,
#   meeting 209's at the party line with no coincident faces.
CHIMNEYS = [("M_Chimney_N1", -262.75, -261.95, 133.36, V_N, 17.32),
            ("M_Chimney_N2", -258.15, -257.25, 133.38, V_N, 17.45)]
# Gabled dormer in the mansard: 4 returns 1.1-1.5 m above the mansard at v 129.94..130.79, u -265.46..-265.33,
#   peak 15.77 at v 130.45. Same build as 207's (v 142.22..143.36, ridge 15.85, eaves 15.3).
DORMER_V = (129.86, 130.98)
DORMER_U = (-265.60, -264.45)
DORMER_EAVE, DORMER_RIDGE = 15.30, 15.80
# Rear ell (S half of the rear): roof plane z = 82.20430 + 0.0039 u - 0.51162 v (142 returns u -255.3..-250.5,
#   v 128.2..131.0, med |res| 0.012): 15.75 at the S party wall, 13.96 at its N eave v 131.45 (on-plane returns to
#   v 131.4: 13.95-14.08; the porch roof is above from v 131.5). Rear wall: shed returns to u -250.25, one at -250.0,
#   ground (6.84) from -249.75 -> u -249.90 (OSM -249.5).
V_ELL_N = 131.45
U_ELL_REAR = -249.90


def z_ell(v, u=-253.0):
    return 82.20430 + 0.0039 * u - 0.51162 * v


# Ell chimney at the rear wall: 7 returns z 16.75-16.83 at u -250.69..-250.05, v 129.15..130.08.
CHIMNEY_REAR = ("M_Chimney_Rear", -250.75, U_ELL_REAR, 129.10, 130.12, 16.83)
# Porch shed roof N of the ell (v 131.5..133.8 here; it runs on into 209 to v ~135.2): plane
#   z = -100.64417 - 0.47212 u - 0.02279 v (106 returns u -254.9..-249.2, med |res| 0.021), 23 deg down to the E:
#   top edge 16.8-17.0 at u -255.55..-255.3 (higher than the main roof 16.2: a 0.7 m upstand along the main block's
#   rear wall), eave 13.93-13.97 at u -249.0 (no returns beyond). No returns under it (range <= 0.2 m per cell):
#   a solid roof; Street View shows open wooden porches at two levels under it.
U_PORCH_TOP, U_PORCH_EAVE = -255.50, -248.90
V_PORCH_S = 131.50                  # porch roof returns from v 131.6, the ell plane to 131.4
U_UPSTAND0 = -255.70                # main roof returns (16.19) to u -255.75 on the porch side
PORCH_T = 0.22                      # roof build-up (rafters + fascia)


def z_porch(u, v=132.6):
    return -100.64417 - 0.47212 * u - 0.02279 * v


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


_g = ring_ground(U_CORNICE, U_PORCH_EAVE, V_S, V_N)
Z_GROUND_MIN, Z_GROUND_MAX = min(_g), max(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)
# ground under the rear porches (for the posts' foot in the facade pass)
Z_YARD = round(min(dem_at(*G(u, v)) for u in (-254, -252, -250) for v in (131.8, 132.8, 133.6)), 2)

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

# Shared names / values with the other heroes (craig_207 two doors up) so the runtime shares them.
MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),          # all brick walls (Street View Sep 2026; = craig_207)
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),             # front mansard: dark grey slate (= craig_207)
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),  # flat / shed / porch roofs (Google 3D: grey-white)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),         # dormer cheeks / face (white trim, = craig_207)
    "MAT_PaintNavy": ((0.09, 0.11, 0.22, 1), 0.6, 0.0),         # box cornice: dark navy (Street View; = shared name)
    "MAT_WoodDeck": ((0.36, 0.29, 0.21, 1), 0.85, 0.0),         # porch roof fascia / soffit: weathered wood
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


def prism(name, section, axis, a0, a1, mats, mat_of_edge, cap_mi=0):
    """Closed prism: `section` is a list of (s, z) across the extrusion axis; extruded along `axis` ('u' or 'v')
    from a0 to a1. mat_of_edge[i] = material index of the side face from section[i] to section[i+1]; the two
    end caps take cap_mi."""
    bm = bmesh.new()

    def pt(s, z, a):
        return P(a, s, z) if axis == "u" else P(s, a, z)

    r0 = [bm.verts.new(pt(s, z, a0)) for s, z in section]
    r1 = [bm.verts.new(pt(s, z, a1)) for s, z in section]
    n = len(section)
    f = bm.faces.new(r0)
    f.material_index = cap_mi
    f = bm.faces.new(r1[::-1])
    f.material_index = cap_mi
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
        f.material_index = mat_of_edge[i]
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, mats)


# ---- main block: brick walls to the cornice, slate mansard on the street front, crowned flat roof ----
# section in (u, z), extruded along v over the full width
z_top_front = z_main(U_MANS_TOP)
main = [(U_WALL, Z_BASE), (U_MAIN_REAR, Z_BASE), (U_MAIN_REAR, z_main(U_MAIN_REAR)), (U_CROWN, z_main(U_CROWN)),
        (U_MANS_TOP, z_top_front), (U_MANS_FOOT, Z_EAVE), (U_WALL, Z_EAVE)]
# materials: 0 brick, 1 slate, 2 roof membrane, 3 navy (the ledge on top of the wall behind the cornice)
prism("M_Main", main, "v", V_S, V_N, ["MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneDark", "MAT_PaintNavy"],
      [0, 0, 2, 2, 1, 3, 0], cap_mi=0)
print("main roof z: mansard top", round(z_top_front, 2), "crown", round(z_main(U_CROWN), 2), "at u",
      round(U_CROWN, 2), "rear", round(z_main(U_MAIN_REAR), 2))
# box cornice at the mansard foot (projects 0.34 m from the brick); the red end brackets are facade detail
add_box("M_Cornice", U_CORNICE, U_WALL + 0.02, V_S, V_N, Z_CORNICE_BOT, Z_EAVE, ["MAT_PaintNavy"])
# party-wall chimneys on the N wall
for nm, cu0, cu1, cv0, cv1, cz in CHIMNEYS:
    add_box(nm, cu0, cu1, cv0, cv1, z_main(cu0) - 0.3, cz, ["MAT_BrickRed"])
# gabled dormer: section in (v, z) extruded along u from the front face back into the mansard
dv0, dv1 = DORMER_V
dmid = (dv0 + dv1) / 2
dsec = [(dv0, Z_EAVE + 0.1), (dv1, Z_EAVE + 0.1), (dv1, DORMER_EAVE), (dmid, DORMER_RIDGE), (dv0, DORMER_EAVE)]
prism("M_Dormer", dsec, "u", DORMER_U[0], DORMER_U[1], ["MAT_TrimWhite", "MAT_Slate"], [0, 0, 1, 1, 0], cap_mi=0)

# ---- rear ell along the S party wall: N half of the shared gable, roof down to the N ----
esec = [(V_S, Z_BASE), (V_ELL_N, Z_BASE), (V_ELL_N, z_ell(V_ELL_N)), (V_S, z_ell(V_S))]
prism("M_Ell", esec, "u", U_MAIN_REAR - 0.02, U_ELL_REAR, ["MAT_BrickRed", "MAT_RoofMembraneDark"], [0, 0, 1, 0],
      cap_mi=0)
print("ell roof z", round(z_ell(V_S), 2), "->", round(z_ell(V_ELL_N), 2))
nm, cu0, cu1, cv0, cv1, cz = CHIMNEY_REAR
add_box(nm, cu0, cu1, cv0, cv1, z_ell(cv1) - 0.3, cz, ["MAT_BrickRed"])

# ---- porch shed roof N of the ell (open porches under it are facade work) ----
# upstand along the main block's rear wall: brick from the main roof up to the porch roof's top edge
zp_top = z_porch(U_PORCH_TOP)
add_box("M_Porch_Upstand", U_UPSTAND0, U_PORCH_TOP + 0.02, V_PORCH_S, V_N, z_main(U_MAIN_REAR) - 0.3,
        zp_top, ["MAT_BrickRed", "MAT_RoofMembraneDark"], top_mi=1)
# the roof slab: section in (u, z) extruded along v; top = the fitted plane, PORCH_T thick
psec = [(U_PORCH_TOP, zp_top - PORCH_T), (U_PORCH_EAVE, z_porch(U_PORCH_EAVE) - PORCH_T),
        (U_PORCH_EAVE, z_porch(U_PORCH_EAVE)), (U_PORCH_TOP, zp_top)]
prism("M_PorchRoof", psec, "v", V_PORCH_S, V_N, ["MAT_WoodDeck", "MAT_RoofMembraneDark"], [0, 0, 1, 0], cap_mi=0)
print("porch roof z", round(zp_top, 2), "->", round(z_porch(U_PORCH_EAVE), 2), "yard", Z_YARD)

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
