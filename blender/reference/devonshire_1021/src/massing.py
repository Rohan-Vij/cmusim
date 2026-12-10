# 1021 Devonshire Road (CMU-owned house, 1940, brick; OSM way/544174666) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1021 > DEVONSHIRE_1021_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1021.blend \
#       --python blender/reference/devonshire_1021/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1021/ref.json with
# src/fit.py (roof planes), src/edges.py (edge percentiles of the plane inliers), src/walls.py (wall returns) and
# src/grid.py / src/sec.py (z maps and sections); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +0.9 deg (CCW) about O = (160, 165) so that u ~ x and v ~ y near the house:
#       u = (x-160) cos + (y-165) sin + 160,  v = -(x-160) sin + (y-165) cos + 165.
#       All ten fitted roof planes ascend within 0.6 deg of the grid axes at 0.9 deg (fit.py).
#   +u = east (away from Devonshire Rd; the front faces -u), +v = north (toward 1019 Devonshire).
#   The OSM outline is rough: its S wall is drawn 1.9 m too far N (v 159.38 vs the measured 157.50), its front line
#   (u 157.45) is the projecting centre pavilion only, and its rear wing is about 1 m too far N. The lidar wins.
# Building (Street View Sep 2023, Google 3D): a two-storey red-brick Georgian Colonial Revival house. Hipped main
# block (all four planes 33.5-34 deg) with a projecting centre pavilion on the street front under a pediment (26 deg)
# with an oculus, exterior end chimneys on the S and N walls, a 1.5-storey brick rear (E) wing with an E-W gable
# (39.5 deg) holding a garage in its S wall, a gable wall dormer on its S slope and a shed dormer on its N slope, a
# one-storey low-pitched rear addition on the wing's E end, and a small side-door hood in the SE inside corner.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1021", "DEVONSHIRE_1021", "DEVONSHIRE_1021_MASSING"

TH = 0.9
OX, OY = 160.0, 165.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    du, dv = u - OX, v - OY
    return (OX + du * _c - dv * _s, OY + du * _s + dv * _c)


# ---------------- measured lines (grid G) ----------------
# Main hipped roof (fit.py, inliers / median |res|): W z = -92.000 + 0.6711u + 0.0069v (74, 0.020); E z = 127.868 -
# 0.6699u - 0.0074v (303, 0.016); S hip z = -90.065 + 0.6739v (90, 0.029); N hip z = 125.655 - 0.6623v (138, 0.016).
# Eave edges (edges.py, p0.5 of the inliers): W u 158.07 (z 15.21), E u 166.31 (15.23), S v 157.09 (15.22),
# N v 170.02 (15.14). One eave level 15.21, one pitch 0.67 (33.8 deg): ridge 17.98 at u 162.18 from v 161.22 to 165.87.
# The real ridge returns sit 0.05-0.15 m lower (rounded ridge cap: p50 17.80-17.93).
SLOPE = 0.67
ROOF = dict(u0=158.05, u1=166.31, v0=157.09, v1=170.00)
Z_EAVE = 15.21
RIDGE_U = 0.5 * (ROOF["u0"] + ROOF["u1"])                                     # 162.18
_half = 0.5 * (ROOF["u1"] - ROOF["u0"])                                       # 4.13
RIDGE_Z = Z_EAVE + SLOPE * _half                                              # 17.98
RIDGE_V0, RIDGE_V1 = ROOF["v0"] + _half, ROOF["v1"] - _half                   # 161.22, 165.87
# Walls: the N wall shows as a sharp sheet of returns at v 169.45-169.70 (z 11.3-13.7, walls.py; ptcheck.py sees them
# under the eave down to v 169.66) under the N eave at 170.00, i.e. a 0.35 m boxed-eave overhang. The other three walls
# are hidden by shrubs, so they take 0.40 m.
# Review fix (REVIEW.md defect 1): the 12.15 m main block is centred on the pavilion / door axis v 163.40, as the
# calibrated head-on pano shows (main front v ~157.3-169.4; outer brick margins ~1.15 m N / ~1.3 m S). The N face at
# 169.47 still sits inside the lidar wall sheet (169.45-169.70; its outer returns are the K-gutter and downspouts).
# Was v 157.50-169.65. Eave overhangs become 0.23 m S / 0.53 m N; the lidar eaves stay at 157.09 / 170.00.
MAIN = dict(u0=158.45, u1=165.90, v0=157.32, v1=169.47)
# Centre pavilion (Street View head-on: about 47 % of the front, under a brick pediment with an oculus, door in a
# pedimented surround): pediment planes S z = -71.782 + 0.0594u + 0.4839v (40), N z = 95.339 + 0.0071u - 0.4879v (69),
# 26 deg; apex 16.70 at v 163.40; rakes at v 160.63 / 166.17 (z 15.35); the pediment ridge runs out to u 156.89 (p0.5)
# and back into the main W slope at u 160.27. The pavilion face sits 0.2 m behind the rake front: u 157.10, so it
# projects 1.35 m from the main wall (the OSM front line u 157.45 traces this face). Side walls v 160.90 / 165.90
# (returns at z 12.1-14.0 at v 165.92-166.12 just N of the pavilion; 0.27 m rake overhang, symmetric about 163.40).
PED = dict(u_front=156.90, v0=160.63, v1=166.17, vc=163.40, z_apex=16.70, z_rake=15.35)
PAV = dict(u0=157.10, v0=160.90, v1=165.90)
# Exterior end chimneys (returns z > 18): S u 161.48-163.18, v 156.72-157.79, p50 18.66 max 18.71 (26);
# N u 161.37-163.27, v 169.20-170.30, p50 18.95 max 18.99 (25). Both stand on the gable-end walls (Street View: brick
# stacks from grade).
# Review fix (defect 4): the lidar top is the concrete cap, so the brick massing stops one cap (0.06 m) lower and the
# cap top lands on the return p50 (S 18.66, N 18.95). Was z1 18.68 / 18.95.
CHIM_S = dict(u0=161.45, u1=163.20, v0=156.70, v1=157.85, z1=18.60)
CHIM_N = dict(u0=161.35, u1=163.30, v0=169.20, v1=170.35, z1=18.89)
# Rear (E) wing, 1.5 storeys: S plane z = -116.949 - 0.0130u + 0.8267v (146, 0.025), N plane z = 149.460 + 0.0033u -
# 0.8195v (194, 0.017), 39.5 deg; eaves v 160.00 (z 13.09) / 167.09 (13.11); ridge 16.02 at v 163.545 (returns 15.9:
# rounded cap). E rake: the wing-plane inliers reach u 175.54-175.87 (p95-p99.5), but the addition roof (z 12.8-13.0)
# is seen at u 175.62-175.86 under it, so the rake is at u 175.65 and the gable wall 0.2 m in. N wall: a sheet of
# wall-face returns (z 11.6-11.75) at v 166.62-166.77 under the N eave puts it at v 166.72 (0.37 m overhang); the S wall
# (garage front, hidden by the hood and shrubs) takes the same.
WING = dict(u_w=165.00, u_e=175.65, v0=160.00, v1=167.09, z_e=13.10, v_r=163.545, z_r=16.02)
WING_W = dict(u1=175.45, v0=160.37, v1=166.72)
# S gable wall dormer (returns 15.0-15.3 over u 172.55-174.15 from v 160.2 back to v 161.7; returns at z 13.3 at
# v 160.32-160.38 put its face on the wall line v 160.37): ridge 15.25 along v; it dies into the wing S slope at v 162.65.
DORM_S = dict(u0=172.55, u1=174.15, z_r=15.25, z_e=14.55, v0=WING_W["v0"])
# N shed dormer: plane z = 39.302 - 0.0156u - 0.1307v (33 inliers, 0.008). Sections (sec.py u 167.8 170.2) are all
# dormer roof (14.9) to v 166.40 and mostly wing roof (13.2-13.6) from v 166.50, with a few edge returns at 14.8 out to
# 166.85; so the roof edge is at v 166.45 and the face 0.2 m behind it, 0.47 m back from the wing's N wall. Cheeks:
# wing-slope returns (14.2-14.7) at u 167.67-168.09 put the W cheek at u 167.95; the E cheek is at u 170.40. The roof
# meets the wing N slope at v 164.5 (z 15.2).
DORM_N = dict(u0=167.95, u1=170.40, v_face=166.25, v_edge=166.45)
# One-storey rear addition on the wing's E gable: plane z = 28.676 - 0.0765u - 0.0141v (112, 0.045), 4.4 deg, falling
# E; roof edges u 175.65-178.57, v 161.45-165.62 (p0.5); its W edge tucks under the wing's E rake to the gable wall;
# walls 0.2 m in.
ADD = dict(u0=WING_W["u1"], u1=178.57, v0=161.45, v1=165.62)
ADD_W = dict(u1=178.37, v0=161.65, v1=165.42)
# Side-door hood in the SE inside corner (main E wall / wing S wall): 22 sparse returns u 166.2-167.35, v 157.9-160.0,
# z 12.75 at the wall falling to 12.15 at the outer edge.
HOOD = dict(u0=MAIN["u1"], u1=167.35, v0=157.90, v1=WING_W["v0"], z_in=12.85, z_out=12.15)

# Not modelled here (NOTES.md): the front door surround and steps, the oculus, cornices / fascias, shutters, the
# white fence and gate on the N side, the patio N of the wing, and the trees (front lawn tree SW of the house crowns
# to z 30, the street tree N, the tree line E of the addition crowns to z 24).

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
    "MAT_Brick": ((0.42, 0.17, 0.13, 1), 0.9, 0.0),             # red brick (Street View Sep 2023): every wall, the
                                                                 # pediment tympanum and both chimneys; shared name
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),       # dark grey asphalt shingle (Street View); shared
                                                                 # name + colour with the other house heroes
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),          # white trim: side-door hood, dormer-N fascia,
                                                                 # addition fascia (shared value with the 1026 hero)
    "MAT_TrimDark": ((0.12, 0.10, 0.09, 1), 0.8, 0.0),           # facade pass: the boxed cornices, soffits and rake
                                                                 # boards are dark brown (Street View head-on and NW);
                                                                 # shared name / value (4914 Fifth)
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


BOX_FACES = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0):
    verts = [(*G(u, v), z) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    return add_mesh(name, verts, BOX_FACES, mats, [side_mat, top_mat, side_mat, side_mat, side_mat, side_mat])


def add_extrude(name, poly, a0, a1, axis, mats, cap_mat=0, side_mats=None):
    """prism: closed polygon `poly` of (s, z) in the plane across `axis`, extruded along it from a0 to a1.
    axis 'u': s = v, extruded along u.  axis 'v': s = u, extruded along v.
    side_mats[k] = material slot of the side face from poly[k] to poly[k+1] (default 0); caps get cap_mat."""
    n = len(poly)

    def P(a, s, z):
        return (*G(a, s), z) if axis == "u" else (*G(s, a), z)

    verts = [P(a0, s, z) for s, z in poly] + [P(a1, s, z) for s, z in poly]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    fm = [cap_mat, cap_mat]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, n + k2, n + k])
        fm.append(side_mats[k] if side_mats else 0)
    return add_mesh(name, verts, faces, mats, fm)


M = MAIN
z_ground = ground_min(rect(M["u0"], M["u1"], M["v0"], M["v1"])) - 0.5
z_ground_wing = ground_min(rect(M["u1"], ADD_W["u1"], WING_W["v0"], WING_W["v1"])) - 0.5
z_base = min(z_ground, z_ground_wing)

# --- main block: brick walls up to the eave plane, hipped roof solid with a flat underside at the eave level
# (the facade pass adds the boxed cornice / soffit under the 0.4 m overhang).
add_box("M_Main_Walls", M["u0"], M["u1"], M["v0"], M["v1"], z_base, Z_EAVE, ["MAT_Brick"])
R_ = ROOF
hip_v = [(*G(R_["u0"], R_["v0"]), Z_EAVE), (*G(R_["u1"], R_["v0"]), Z_EAVE), (*G(R_["u1"], R_["v1"]), Z_EAVE),
         (*G(R_["u0"], R_["v1"]), Z_EAVE), (*G(RIDGE_U, RIDGE_V0), RIDGE_Z), (*G(RIDGE_U, RIDGE_V1), RIDGE_Z)]
hip_f = [[0, 3, 2, 1],            # underside (soffit)
         [0, 1, 4],               # S hip
         [1, 2, 5, 4],            # E plane
         [2, 3, 5],               # N hip
         [3, 0, 4, 5]]            # W plane
add_mesh("M_Main_Roof", hip_v, hip_f, ["MAT_RoofShingle", "MAT_TrimDark"], [1, 0, 0, 0, 0])

# --- centre pavilion: brick box from the main front wall out to u 157.10, then the pediment prism (ridge along u)
# from the rake front u 156.90 back to where its ridge dies into the main W slope (u 160.27; 160.35 keeps it buried).
add_box("M_Pavilion_Walls", PAV["u0"], M["u0"] + 0.10, PAV["v0"], PAV["v1"], z_base, Z_EAVE, ["MAT_Brick"])
u_ped_back = ROOF["u0"] + (PED["z_apex"] - Z_EAVE) / SLOPE + 0.08                 # 160.35
add_extrude("M_Pediment", [(PED["v0"], Z_EAVE), (PED["v1"], Z_EAVE), (PED["v1"], PED["z_rake"]),
                           (PED["vc"], PED["z_apex"]), (PED["v0"], PED["z_rake"])],
            PED["u_front"], u_ped_back, "u", ["MAT_RoofShingle", "MAT_Brick", "MAT_TrimDark"], cap_mat=1,
            side_mats=[2, 2, 0, 0, 2])

# --- exterior end chimneys (brick stacks from grade on the S and N walls)
for nm, ch in (("M_Chimney_S", CHIM_S), ("M_Chimney_N", CHIM_N)):
    add_box(nm, ch["u0"], ch["u1"], ch["v0"], ch["v1"], z_base, ch["z1"], ["MAT_Brick"])

# --- rear wing: brick walls to the eave, gable roof prism along u (W end buried in the main roof: at u 165.00 the
# main E slope is 16.09, above the wing ridge 16.02)
add_box("M_Wing_Walls", M["u1"] - 0.10, WING_W["u1"], WING_W["v0"], WING_W["v1"], z_base, WING["z_e"], ["MAT_Brick"])
W_ = WING
add_extrude("M_Wing_Roof", [(W_["v0"], W_["z_e"]), (W_["v1"], W_["z_e"]), (W_["v_r"], W_["z_r"])],
            W_["u_w"], W_["u_e"], "u", ["MAT_RoofShingle", "MAT_Brick", "MAT_TrimDark"], cap_mat=1,
            side_mats=[2, 0, 0])

# --- S gable wall dormer: brick front on the wall line, gable roof (ridge along v) back into the wing S slope
D = DORM_S
uc = 0.5 * (D["u0"] + D["u1"])
v_back = (D["z_r"] + 116.949 + 0.0130 * uc) / 0.8267 + 0.05                       # 162.70
add_extrude("M_Dormer_S", [(D["u0"], W_["z_e"] - 0.2), (D["u1"], W_["z_e"] - 0.2), (D["u1"], D["z_e"]), (uc, D["z_r"]),
                           (D["u0"], D["z_e"])], D["v0"], v_back, "v", ["MAT_RoofShingle", "MAT_Brick"], cap_mat=1,
            side_mats=[1, 1, 0, 0, 1])

# --- N shed dormer: face on the wall line, shed roof (measured plane) from the 0.2 m front overhang back to the slope
DN = DORM_N
zr = lambda v: 39.302 - 0.0156 * 0.5 * (DN["u0"] + DN["u1"]) - 0.1307 * v
v_meet = 164.50
add_extrude("M_Dormer_N", [(DN["v_edge"], zr(DN["v_edge"])), (DN["v_edge"], zr(DN["v_edge"]) - 0.15),
                           (DN["v_face"], zr(DN["v_face"]) - 0.15), (DN["v_face"], W_["z_e"] - 0.2),
                           (v_meet, W_["z_e"] - 0.2), (v_meet, zr(v_meet))],
            DN["u0"], DN["u1"], "u", ["MAT_RoofShingle", "MAT_Brick", "MAT_TrimWhite"], cap_mat=1,
            side_mats=[2, 2, 1, 1, 1, 0])

# --- one-storey rear addition: brick walls under a low lean-to roof falling east (measured plane)
za = lambda u: 28.676 - 0.0765 * u - 0.0141 * 163.5
add_extrude("M_Addition_Walls", [(WING_W["u1"] - 0.10, z_base), (ADD_W["u1"], z_base), (ADD_W["u1"], za(ADD_W["u1"]) - 0.20),
                                 (WING_W["u1"] - 0.10, za(WING_W["u1"] - 0.10) - 0.20)],
            ADD_W["v0"], ADD_W["v1"], "v", ["MAT_Brick"])
add_extrude("M_Addition_Roof", [(ADD["u0"], za(ADD["u0"]) - 0.20), (ADD["u1"], za(ADD["u1"]) - 0.20),
                                (ADD["u1"], za(ADD["u1"])), (ADD["u0"], za(ADD["u0"]))],
            ADD["v0"], ADD["v1"], "v", ["MAT_RoofShingle", "MAT_TrimWhite"], cap_mat=1, side_mats=[1, 1, 0, 1])

# --- side-door hood (white lean-to slab 0.15 m thick, falling east from the main E wall)
H = HOOD
add_extrude("M_SideHood", [(H["u0"], H["z_in"] - 0.15), (H["u1"], H["z_out"] - 0.15), (H["u1"], H["z_out"]),
                           (H["u0"], H["z_in"])], H["v0"], H["v1"], "v", ["MAT_TrimWhite"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND main", round(z_ground, 2), "wing", round(z_ground_wing, 2), "base", round(z_base, 2),
      "Z_EAVE", Z_EAVE, "RIDGE", round(RIDGE_Z, 2), RIDGE_V0, RIDGE_V1, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
