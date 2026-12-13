# 201 S. Craig St. (OSM way/173057992) massing for CMU Sim.
# Re-runnable; rebuilds CRAIG_201 > CRAIG_201_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_201.blend \
#       --python blender/reference/craig_201/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_201/ref.json
# (src/_pts.npy; src/grid.py prints height grids in G, src/prof.py profiles along an axis, src/fits.py fits the
# roof planes). NOTES.md has the tables.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.525 deg CCW from world (the OSM long side):
#       u = x cos + y sin, v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos.
#       +u = east (toward the rear lot), -u = the S. Craig St front, +v = north (Henry St), -v = 203 S. Craig.
# Building: the "Craig-Henry Building" (c. 1895, private, cmu:false) at the SE corner of S. Craig St and Henry St
# (Fifth Ave is the next block N). Two parts:
#   - corner block (W, on Craig): 4 storeys of red brick with a flat roof at 17.2, low parapets on the Craig (W),
#     S and E edges, an L-shaped north bay that runs 2.9 m further E along Henry St, the "201" corner door;
#   - main block (E, along Henry): 2 storeys + basement of red brick with a steep grey-shingle gable roof (ridge
#     along u, gable end at the E with cream siding), a decorated north cross gable over a shallow bay, a south cross
#     gable, cream-sided flat-roofed dormers (2 N, 2 S; the SE one is a long shed dormer), a brick chimney at the
#     junction with the corner bay, the Henry St entrance with a flat white hood (z 9.7, left to the facade pass).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_201", "CRAIG_201", "CRAIG_201_MASSING"

TH = 5.525
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Corner block (prof.py u/v across the edges): flat roof 17.19-17.26 (median 17.23); W parapet (u -264.5..-264.2)
# 17.5-17.67; S parapet (v 164.5..164.9) 17.5-17.65; no parapet on the N: the 17.1-17.2 roof runs out to v 173.25
# (the wall is ~0.75 m N of the OSM edge 172.46; wall returns at z 8-14 under v 172.5-172.75 are windows / glass).
# The flat roof reaches u -256.4 for v > 170.2 (an L: the Henry St bay E of the corner block, Street View: it steps
# forward of the main block's wall and carries the wide cream-sided top-floor dormer).
CB = (-264.50, -259.35, 164.60, 173.20)
CB_TOP = 17.22
CBX = (-259.35, -256.40, 170.20, 173.20)
PAR_W = (-264.50, -264.20, 164.60, 173.20, 17.60)
PAR_S = (-264.50, -259.35, 164.60, 164.90, 17.60)
# E edge of the corner block = the W gable wall of the main roof: a stepped parapet 17.9-18.0 at v 165.8-168.2
# (u -259.6..-259.1), 17.3-17.6 elsewhere.
PAR_E = [(-259.60, -259.10, 164.60, 165.80, 17.55),
         (-259.60, -259.10, 165.80, 168.30, 17.98),
         (-259.60, -259.10, 168.30, 170.20, 17.55)]
# Main gable roof (prof.py v, u -243..-240 and u -258.5..-254.5; 237 / 302 returns):
#   S slope z = 19.02 - 1.095 (168.78 - v) (47.6 deg), N slope z = 19.02 - 1.12 (v - 168.78) (48.2 deg);
#   ridge v 168.78, raw ridge returns 18.97-19.08 -> 19.02. Box gutters: flat 15.05-15.18 from the slope foot
#   (S v 165.20, N v 172.28) out to v 164.75 / 172.55.
#   W end at the corner block's E parapet (ridge returns from u -258.75); E gable end: verge at u -235.65
#   (no returns E of -235.5), wall returns down to z 8.4 at u -236.0 -> wall at -235.95.
RIDGE_V, RIDGE_Z = 168.78, 19.02
SL_S, SL_N = 1.095, 1.12
Z_EAVE = 15.10
EAVE_S_V, EAVE_N_V = 164.75, 172.55
FOOT_S_V = round(RIDGE_V - (RIDGE_Z - Z_EAVE) / SL_S, 3)   # 165.20
FOOT_N_V = round(RIDGE_V + (RIDGE_Z - Z_EAVE) / SL_N, 3)   # 172.28
ROOF_W_U, ROOF_E_U = -259.20, -235.65
FASCIA_D = 0.25
# Walls: N wall returns (z 8-14, v 171.75-172.25) -> 172.00; S wall hidden by 203 (0.5 m gap at the eaves): set with
# the N overhang, 165.20; E wall -235.95.
WALL = (-259.35, -235.95, 165.20, 172.00)
# North cross gable (decorated, Street View from the NE): ridge u -246.60, z 18.58 (max-return slices), sides 1.1/m
# (15.86 at u -249.25, 15.71 at -244.0), gable face v 172.95 (18.5 at v 172.75, 17.45 at 173.0); wall returns at
# v 172.5-172.75 under it -> a shallow bay to v 172.70.
NG = dict(u=-246.60, z=18.58, sl=1.10, v0=168.20, v1=172.95)
NBAY = (-249.40, -243.80, 171.90, 172.70)
# South cross gable: E side fit z = -256.786 - 1.1057 u (19 returns, 0.033), ridge u -248.28, z 17.74 (max 17.9);
# face on the eave line v 164.85.
SG = dict(u=-248.28, z=17.74, sl=1.106, v0=168.00, v1=164.85)
# Dormers, flat tops (grid.py max 0.25): (name, u0, u1, v_face, z_top); bodies run back under the main roof.
#   N_B 16.84-16.92, u -256.1..-252.55, face 172.30 (the 16.8 returns stop at v 172.25; raw check: 16.8 at u -253, v 172)
#   N_C 17.1-17.2,   u -240.1..-237.8, face 172.25 (grid.py max 0.25, rows 170.5-172.2)
#   S_1 16.9-17.1,   u -253.8..-249.6, face 165.15; its E cheek dies into the S cross gable's W slope (17.0-17.3 at
#       u -250.0..-249.75), so the box runs on to u -249.2 inside the gable
DORMERS = [("M_Dormer_N_B", -256.10, -252.55, 172.30, 16.88),
           ("M_Dormer_N_C", -240.10, -237.80, 172.25, 17.15),
           ("M_Dormer_S_1", -253.80, -249.20, 165.15, 16.97)]
# SE shed dormer (u -244.1..-235.65): 17.10 at the face v 164.85 rising to 17.25-17.33 at v 166.75-167.0, where it
# meets the main S slope.
SHED = dict(u0=-244.10, u1=-235.65, v_face=164.85, z_face=17.10, v_back=167.05, z_back=17.30)
# Chimney at the junction of the Henry St bay and dormer N_B: 18.3-18.6 at u -256.9..-256.1, v 171.15..172.1
# (raw check: the bay roof, 17.2, at u -257).
CHIMNEY = ("M_Chimney", -256.85, -256.10, 171.15, 172.10, 18.60)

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


_g = ring_ground(CB[0], WALL[1], CB[2], CB[3])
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

# Shared names / values with the other heroes so the runtime shares them.
MATS = {
    "MAT_BrickRed": ((0.42, 0.18, 0.13, 1), 0.9, 0.0),          # all walls, parapets, chimney: red brick (Street View)
    "MAT_RoofShingle": ((0.22, 0.23, 0.24, 1), 0.85, 0.0),      # pitched roofs: dark grey shingle (Google top-down)
    "MAT_RoofMembrane": ((0.55, 0.55, 0.53, 1), 0.9, 0.0),      # flat roofs: grey membrane (Google top-down)
    "MAT_SidingCream": ((0.78, 0.72, 0.58, 1), 0.85, 0.0),      # dormer cheeks / faces, E gable: cream siding (SV)
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),         # fascias, soffits, rakes, cornice (Street View)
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
    """Box in G. Side faces in order S (v0), E (u1), N (v1), W (u0)."""
    bm = bmesh.new()
    lo = [bm.verts.new(P(u, v, z0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    hi = [bm.verts.new(P(u, v, z1)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    bm.faces.new(hi).material_index = top_mi
    bm.faces.new(lo[::-1]).material_index = side_mi
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]]).material_index = side_mi
    return finish(name, bm, mats)


def prism(name, section, axis, a0, a1, mats, mat_of_edge, cap0_mi=0, cap1_mi=None):
    """Closed prism: `section` is a list of (s, z) across the extrusion axis; extruded along `axis` ('u' or 'v')
    from a0 to a1. mat_of_edge[i] = material index of the side face from section[i] to section[i+1]; the end cap at
    a0 takes cap0_mi and the one at a1 cap1_mi (default cap0_mi)."""
    bm = bmesh.new()

    def pt(s, z, a):
        return P(a, s, z) if axis == "u" else P(s, a, z)

    r0 = [bm.verts.new(pt(s, z, a0)) for s, z in section]
    r1 = [bm.verts.new(pt(s, z, a1)) for s, z in section]
    n = len(section)
    bm.faces.new(r0).material_index = cap0_mi
    bm.faces.new(r1[::-1]).material_index = cap0_mi if cap1_mi is None else cap1_mi
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([r0[i], r0[j], r1[j], r1[i]]).material_index = mat_of_edge[i]
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return finish(name, bm, mats)


Z_SOFFIT = round(Z_EAVE - FASCIA_D, 2)   # 14.85
BRICK = ["MAT_BrickRed", "MAT_RoofMembrane"]

# ---- corner block (4 storeys, flat) + its Henry St bay ----
add_box("M_Corner", *CB, Z_BASE, CB_TOP, BRICK, top_mi=1)
add_box("M_Corner_Bay", *CBX, Z_BASE, CB_TOP, BRICK, top_mi=1)
for nm, p in (("M_Parapet_W", PAR_W), ("M_Parapet_S", PAR_S)):
    add_box(nm, *p[:4], CB_TOP - 0.05, p[4], ["MAT_BrickRed"])
for k, p in enumerate(PAR_E):
    add_box(f"M_Parapet_E{k + 1}", *p[:4], CB_TOP - 0.05, p[4], ["MAT_BrickRed"])

# ---- main block walls (2 storeys + basement) ----
add_box("M_Main_Walls", *WALL, Z_BASE, Z_SOFFIT, ["MAT_BrickRed"])
add_box("M_NBay_Walls", *NBAY, Z_BASE, Z_SOFFIT, ["MAT_BrickRed"])

# ---- main gable roof: ridge along u, box gutters both sides; W cap brick (gable wall), E cap cream siding ----
sec = [(EAVE_S_V, Z_SOFFIT), (EAVE_N_V, Z_SOFFIT), (EAVE_N_V, Z_EAVE), (FOOT_N_V, Z_EAVE), (RIDGE_V, RIDGE_Z),
       (FOOT_S_V, Z_EAVE), (EAVE_S_V, Z_EAVE)]
prism("M_Main_Roof", sec, "u", ROOF_W_U, ROOF_E_U, ["MAT_RoofShingle", "MAT_TrimWhite", "MAT_BrickRed",
                                                    "MAT_SidingCream"],
      [1, 1, 0, 0, 0, 0, 1], cap0_mi=2, cap1_mi=3)


# ---- cross gables (ridge along v) ----
def cross_gable(name, g, face_cap_mi):
    hw = (g["z"] - Z_EAVE) / g["sl"]
    xs = [(g["u"] - hw, Z_SOFFIT), (g["u"] + hw, Z_SOFFIT), (g["u"] + hw, Z_EAVE), (g["u"], g["z"]),
          (g["u"] - hw, Z_EAVE)]
    # cap at v0 is buried in the main roof; the cap at v1 is the gable face
    prism(name, xs, "v", g["v0"], g["v1"], ["MAT_RoofShingle", "MAT_TrimWhite", "MAT_SidingCream"],
          [1, 1, 0, 0, 1], cap0_mi=0, cap1_mi=face_cap_mi)
    print(name, "u", round(g["u"] - hw, 2), "..", round(g["u"] + hw, 2))


cross_gable("M_CrossGable_N", NG, 2)
cross_gable("M_CrossGable_S", SG, 2)

# ---- dormers: flat roofs, cream siding; bodies run back under the main roof to the ridge line ----
DM = ["MAT_SidingCream", "MAT_RoofMembrane"]
for name, du0, du1, dv_face, dz in DORMERS:
    if dv_face > RIDGE_V:
        add_box(name, du0, du1, RIDGE_V, dv_face, Z_SOFFIT, dz, DM, top_mi=1)
    else:
        add_box(name, du0, du1, dv_face, RIDGE_V, Z_SOFFIT, dz, DM, top_mi=1)
shs = [(SHED["v_face"], Z_SOFFIT), (RIDGE_V, Z_SOFFIT), (RIDGE_V, SHED["z_back"]), (SHED["v_back"], SHED["z_back"]),
       (SHED["v_face"], SHED["z_face"])]
prism("M_Dormer_S_Shed", shs, "u", SHED["u0"], SHED["u1"], DM, [0, 0, 1, 1, 0], cap0_mi=0)

# ---- chimney ----
add_box(CHIMNEY[0], *CHIMNEY[1:5], Z_SOFFIT, CHIMNEY[5], ["MAT_BrickRed"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b_ in built:
    print("built", b_)
print("Z_GROUND", round(Z_GROUND_MIN, 2), "..", round(Z_GROUND_MAX, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps({k: v for k, v in r.items() if k != "worst_cells"}))
    print("WORST", json.dumps(r.get("worst_cells", [])[:15]))
    bpy.ops.wm.save_mainfile()
