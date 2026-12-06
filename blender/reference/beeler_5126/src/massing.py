# 5126 Beeler St (OSM way/544174164) massing for CMU Sim. Private house, not CMU (cmu:false).
# Re-runnable; rebuilds BEELER_5126 > BEELER_5126_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/beeler_5126.blend \
#       --python blender/reference/beeler_5126/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/beeler_5126/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 19.60; src/prof2.py / prof3.py print the
# profiles quoted below; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (665.52, -89.78) (the OSM rectangle's centre), rotated TH = 35.2 deg
#       (the lidar ridge and the SW wall line: wall fit u = -0.008 v - 3.43; the OSM rectangle runs at 36.8 deg).
#       u = dx cos + dy sin (+u = NE, along Beeler St), v = -dx sin + dy cos (+v = NW, toward Beeler St = the front).
#   All heights below are h = z - 19.60 (the median bare-earth level of ref.json); Z = 19.60 + h.
# Building: an early-1900s two-storey + attic brick house on the SE side of Beeler St. Side-GABLED (not hipped) dark
# grey asphalt-shingle roof, ridge parallel to the street; a front gabled dormer with two windows; a brick chimney
# rising through the front slope at the NE gable; dark red-brown brick walls with white trim; a full-width front porch
# with a low hipped roof on square brick piers; a small one-storey projection (red-painted) on the rear half of the NE
# side wall. Street View (Nov 2024) and the Google 3D obliques confirm the side gables: the NE gable end, with an
# attic window, faces 5130 Beeler St.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "beeler_5126", "BEELER_5126", "BEELER_5126_MASSING"

OX, OY, TH = 665.52, -89.78, 35.2
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 19.60


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 19.60) ----------------
# Walls (prof3.py: vertical stacks of wall returns 1.3-5.6 m under the eaves):
#   SW wall u -3.43 (59 returns, median |res| 0.04 m), NE wall u 3.85 (stacks at 3.82-3.84 / 3.78-3.89),
#   rear (SE) wall v -6.03 (stack at -6.02 .. -6.05), front (NW) wall v 2.45: the porch roof returns run up to
#   v 2.4 and the front eave overhang equals the rear one (0.57 m). The OSM rectangle (u -3.33..3.34,
#   v -6.35..6.35) is 0.95 m too narrow and includes the porch; it is not used.
WALL = (-3.43, 3.85, -6.03, 2.45)     # u0, u1, v0, v1

# Main roof: side gable, ridge along u. Median profile over u -3.3..3.0 (prof3 / profile table in NOTES.md):
#   front slope 0.614 (8.87 at v -1.4 -> 6.66 at v 2.2), rear slope 0.630 (8.86 at -2.2 -> 6.34 at -6.2);
#   ridge v -1.82, ridge returns h 8.92 / 9.01 / 9.06 (p10/50/90).
#   Eaves (98th / 2nd percentile of v of roof returns per 1 m of u): front v 3.05, rear v -6.62.
#   Rakes (u extent of returns h > 5.5 at every v): SW u -3.95, NE u 4.40 (0.52 / 0.55 m past the gable walls).
RIDGE_V, RIDGE_H = -1.82, 9.06
PITCH_F, PITCH_R = 0.614, 0.630
EAVE_F, EAVE_R = 3.05, -6.62
RAKE_SW, RAKE_NE = -3.95, 4.40
ROOF_T = 0.25          # roof slab: vertical depth from shingle to soffit / rake board


def roof_h(v):
    return RIDGE_H - PITCH_F * (v - RIDGE_V) if v >= RIDGE_V else RIDGE_H - PITCH_R * (RIDGE_V - v)


# Front gabled dormer (prof3.py: returns above the front plane + 0.3 m): u -1.13..1.40, v -0.36..2.39;
#   two slope fits (SW 0.64, NE 0.50; median |res| 0.03 / 0.05) meet at u 0.12, h 8.58. Street View: a small front
#   gable with two windows, its face set just behind the main eave. Modelled symmetric, pitch 0.57.
DORMER_ROOF = (-1.13, 1.40)            # u edges of the dormer roof (overhang included)
DORMER_WALL = (-0.98, 1.25)            # dormer cheek walls (0.15 m under the roof edges)
DORMER_RIDGE_U, DORMER_RIDGE_H = 0.13, 8.58
DORMER_PITCH = 0.57
DORMER_FRONT = 2.20                    # dormer face (roof edge 2.40, 0.2 m gable overhang)
DORMER_ROOF_FRONT = 2.40
DORMER_T = 0.18

# Chimney (prof3.py: 16 returns > roof + 0.4 m): top returns u 3.27..3.97, v -0.81..0.07, h 9.53-9.79 (12 of them
#   9.53-9.74: the cap; 9.79 a flue pot); returns at 8.5-8.8 inside that square are hits on its faces.
CHIMNEY = (3.27, 3.97, -0.82, 0.08, 9.70)

# Front porch: low HIPPED roof, full width (fine height map in NOTES.md). Plane fit of the front slope over 271
#   returns: h = 4.253 - 0.160 v (median |res| 0.04): 3.86 at the wall, 3.30 at the front edge. Front edge v 5.95
#   (last returns 5.76-5.98), side edges u -4.0 and 4.40 (returns 3.22-3.35 at both ends), side hips about 0.2.
PORCH = (-4.00, 4.40, WALL[3], 5.95)
PORCH_EAVE_H, PORCH_TOP_H, PORCH_HIP = 3.30, 3.88, 0.20
PORCH_T = 0.22
# Porch floor: not visible to the lidar. Street View: four steps up from the front walk; the yard in front of the
# porch is ~19.85 (DEM). Floor top first taken as 20.55 (h 0.95), +-0.2 m; the facade pass measured it in Street View
# (Nov 2024, heading 146, square on): the door sill sits 3.27 m under the upper-window sills and 4.95 m under the white
# eave soffit (75.8 px/m on the wall plane), i.e. Z 20.43-20.45, and the walk at the steps is 19.75 (DEM): 4 risers
# of 0.175. Floor top now 20.45 (h 0.85), +-0.1 m.
PORCH_FLOOR_H = 0.85

# NE side projection (prof3.py: 35 returns h 3.27-3.74 at u 3.94-4.65, v -5.69..-1.76, falling outward;
#   Street View heading 200: a red-painted one-storey box on the rear half of the NE wall with a low shed roof).
SIDE = (WALL[1], 4.68, -5.75, -1.75)
SIDE_H_IN, SIDE_H_OUT = 3.66, 3.32

# Not modelled (NOTES.md): the 1.6-3.7 m returns 0.9-1.5 m behind the rear wall at u -1.7..-0.6 (rear stoop / door
# hood and steps), a 1.6-1.8 m line at u 4.0-4.5 behind the house (fence along the NE lot line), the 1.75 m
# returns at u 1.3-2.1 just in front of the porch (shrub), the tree over the SW rear corner (crown 9-14 m),
# the neighbours 1.6 m SW (5124, 544174211) and 1.1 m NE (5130, 544174210).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


def rect_ground(u0, u1, v0, v1, off=1.0):
    out = []
    for k in range(21):
        t = k / 20
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * t), (u1 + off, v0 + (v1 - v0) * t),
                       (u0 + (u1 - u0) * t, v0 - off), (u0 + (u1 - u0) * t, v1 + off)):
            out.append(dem_at(*G(u, v)))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (ground 19.33-19.93, falling to the SW).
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
    "MAT_BrickRed": ((0.30, 0.12, 0.09, 1), 0.9, 0.0),        # walls, piers, chimney: dark red-brown brick
    "MAT_RoofShingle": ((0.22, 0.23, 0.24, 1), 0.85, 0.0),    # main, dormer and porch roofs: dark grey shingle
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),       # soffits, fascias, rake boards, dormer cheeks
    "MAT_PaintRed": ((0.48, 0.13, 0.11, 1), 0.8, 0.0),        # NE side projection: red-painted cladding
    "MAT_Concrete": ((0.62, 0.61, 0.58, 1), 0.9, 0.0),        # porch floor / steps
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


def prism_u(name, u0, u1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: polygon prof [(v, h), ...] (counter-clockwise in v-h) extruded along u from u0 to u1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u0, v), Z(h))) for v, h in prof]
    b = [bm.verts.new((*G(u1, v), Z(h))) for v, h in prof]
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


def prism_v(name, v0, v1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: polygon prof [(u, h), ...] extruded along v from v0 to v1."""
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


def box(name, u0, u1, v0, v1, h0, h1, mats, top_mat=0, side_mat=0):
    """h0 / h1 are heights above H0; h0 may be an absolute Z if abs_base."""
    return prism_u(name, u0, u1, [(v0, h0), (v1, h0), (v1, h1), (v0, h1)], mats,
                   cap_mat=side_mat, mat_of_edge=lambda i: top_mat if i == 2 else side_mat)


hb = Z_BASE - H0      # base as a height

# ---- house body: walls + both gable ends in one closed pentagonal prism, up to the roof's underside (+0.05) ----
u0, u1, v0, v1 = WALL
body_prof = [(v0, hb), (v1, hb), (v1, roof_h(v1) - ROOF_T + 0.05), (RIDGE_V, RIDGE_H - ROOF_T + 0.05),
             (v0, roof_h(v0) - ROOF_T + 0.05)]
prism_u("M_Body", u0, u1, body_prof, ["MAT_BrickRed"])

# ---- main roof: one closed side-gable slab from the front eave over the ridge to the rear eave, rake to rake ----
roof_prof = [(EAVE_F, roof_h(EAVE_F) - ROOF_T), (EAVE_F, roof_h(EAVE_F)), (RIDGE_V, RIDGE_H),
             (EAVE_R, roof_h(EAVE_R)), (EAVE_R, roof_h(EAVE_R) - ROOF_T), (RIDGE_V, RIDGE_H - ROOF_T)]
# edges: 0 front fascia, 1 front slope, 2 rear slope, 3 rear fascia, 4 rear soffit, 5 front soffit
prism_u("M_Roof", RAKE_SW, RAKE_NE, roof_prof, ["MAT_RoofShingle", "MAT_TrimWhite"], cap_mat=1,
        mat_of_edge=lambda i: 0 if i in (1, 2) else 1)

# ---- front dormer: cheeks + face (pentagon along v), then its own gable roof slab ----
dw0, dw1 = DORMER_WALL
dr0, dr1 = DORMER_ROOF
d_eave = DORMER_RIDGE_H - DORMER_PITCH * (DORMER_RIDGE_U - dr0)
d_wall_top = DORMER_RIDGE_H - DORMER_PITCH * (DORMER_RIDGE_U - dw0) - DORMER_T + 0.03
d_low = roof_h(DORMER_FRONT) - 0.15                          # buried in the main roof slab
v_back = RIDGE_V + (RIDGE_H - DORMER_RIDGE_H) / PITCH_F      # where the dormer ridge meets the main roof
prism_v("M_Dormer", DORMER_FRONT, v_back - 0.05,
        [(dw0, d_low), (dw1, d_low), (dw1, d_wall_top), (DORMER_RIDGE_U, DORMER_RIDGE_H - DORMER_T + 0.03),
         (dw0, d_wall_top)], ["MAT_TrimWhite"])
prism_v("M_Dormer_Roof", DORMER_ROOF_FRONT, v_back,
        [(dr0, d_eave - DORMER_T), (dr0, d_eave), (DORMER_RIDGE_U, DORMER_RIDGE_H), (dr1, d_eave),
         (dr1, d_eave - DORMER_T), (DORMER_RIDGE_U, DORMER_RIDGE_H - DORMER_T)],
        ["MAT_RoofShingle", "MAT_TrimWhite"], cap_mat=1, mat_of_edge=lambda i: 0 if i in (1, 2) else 1)

# ---- chimney: from inside the roof slab up to the measured top ----
cu0, cu1, cv0, cv1, ch = CHIMNEY
box("M_Chimney", cu0, cu1, cv0, cv1, roof_h(cv1) - 0.6, ch, ["MAT_BrickRed"])

# ---- porch: low hipped roof against the front wall (soffit, fascia, front slope, two hip triangles) ----
pu0, pu1, pv0, pv1 = PORCH
run = (PORCH_TOP_H - PORCH_EAVE_H) / PORCH_HIP
bm = bmesh.new()
ring = ((pu0, pv0), (pu1, pv0), (pu1, pv1), (pu0, pv1))
sof = [bm.verts.new((*G(u, v), Z(PORCH_EAVE_H - PORCH_T))) for u, v in ring]
fas = [bm.verts.new((*G(u, v), Z(PORCH_EAVE_H))) for u, v in ring]
ra = bm.verts.new((*G(pu0 + run, pv0), Z(PORCH_TOP_H)))
rb = bm.verts.new((*G(pu1 - run, pv0), Z(PORCH_TOP_H)))
faces = [
    (sof[::-1], 1),                                      # soffit
    ([sof[1], sof[2], fas[2], fas[1]], 1),               # NE fascia
    ([sof[2], sof[3], fas[3], fas[2]], 1),               # front fascia
    ([sof[3], sof[0], fas[0], fas[3]], 1),               # SW fascia
    ([sof[0], sof[1], fas[1], rb, ra, fas[0]], 1),       # back face against the wall
    ([fas[3], fas[2], rb, ra], 0),                       # front slope
    ([fas[2], fas[1], rb], 0),                           # NE hip
    ([fas[0], fas[3], ra], 0),                           # SW hip
]
for vs, mi in faces:
    f = bm.faces.new(vs)
    f.material_index = mi
finish("M_Porch_Roof", bm, ["MAT_RoofShingle", "MAT_TrimWhite"])

# porch floor platform (brick knee walls and piers stand on it: facade pass)
box("M_Porch_Floor", pu0 + 0.30, pu1 - 0.30, pv0, pv1 - 0.20, hb, PORCH_FLOOR_H, ["MAT_BrickRed", "MAT_Concrete"],
    top_mat=1, side_mat=0)

# ---- NE side projection with a shed roof falling NE ----
su0, su1, sv0, sv1 = SIDE
prism_v("M_Side_NE", sv0, sv1, [(su0 - 0.05, hb), (su1, hb), (su1, SIDE_H_OUT), (su0 - 0.05, SIDE_H_IN)],
        ["MAT_PaintRed", "MAT_RoofShingle"], cap_mat=0, mat_of_edge=lambda i: 1 if i == 2 else 0)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("WALL", WALL, "Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
