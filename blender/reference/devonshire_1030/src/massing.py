# 1030 Devonshire Road (private house, not CMU-owned; OSM way/544174653) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1030 > DEVONSHIRE_1030_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1030.blend \
#       --python blender/reference/devonshire_1030/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1030/ref.json with
# src/fit.py (robust roof-plane fits), src/grid.py (z maps) and raw-point listings; see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +1.0 deg (CCW) about O = (127, 142) so that u ~ x and v ~ y near the house:
#       u = (x-127) cos + (y-142) sin + 127,  v = -(x-127) sin + (y-142) cos + 142.
#       The OSM outline is drawn at 0.99 deg; the main roof planes ascend at 0.4 / -178.1 deg in G (fit.py).
#   +u = east (front, Devonshire Rd), +v = north (toward 1026 Devonshire).
# Building (Street View Sep 2023; Google 3D shows only tree canopy): a two-storey brick Tudor Revival house. Side-gabled
# main block (ridge N-S, 45 deg) whose front (E) slope is one plane cut at two eave lines: the S section's front wall is
# recessed (eave z 14.35) and the N section's long front slope runs down to a low eave (z 12.95). A steep front cross
# gable (front door with a copper hood) projects between them; a second, higher cross gable runs out the back (W). A big
# chimney stands on the front slope N of the front gable and a second one at the ridge at the S end. A one-storey
# hip-roofed garage sits against the S gable (garage door to the street), a one-storey gabled wing runs W from the N
# end of the back, a small flat-roofed bay sits between it and the back gable, and a shallow lean-to covers the back of
# the S section.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1030", "DEVONSHIRE_1030", "DEVONSHIRE_1030_MASSING"

TH = 1.0
OX, OY = 127.0, 142.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    du, dv = u - OX, v - OY
    return (OX + du * _c - dv * _s, OY + du * _s + dv * _c)


# ---------------- measured lines (grid G) ----------------
# Main roof (fit.py, th 1.0): W plane z = -110.935 + 0.9975 u (285 inliers, mad 0.034, 44.9 deg, u 124.91-127.40,
# v 135.05-150.19); E plane z = 150.572 - 1.0023 u - 0.0337 v (80 inliers, N part) and z = 148.910 - 1.0070 u - 0.0192 v
# (87 inliers, S part), both 45 deg. Ridge band (u 127.3-127.9) z 17.05-17.49, level along v; the planes meet at
# u 127.8 / z 17.6, the ridge cap tops out at ~17.5. W eave: lowest W-plane return u 124.91, z 14.69.
# E eaves: S section lowest E return u 130.80 z 14.61 and no returns at all at u 131-133 for v 134.5-137 (bare lawn);
# N section lowest E return u 132.31 z 13.02 (v 147.2). Gable verges: ridge band v 136.0-150.27; W-plane returns at
# v 134.28-134.72 still on the plane; garage-roof returns start at v 134.4 below the plane.
RIDGE_U, RIDGE_Z, SLOPE = 127.75, 17.50, 0.983
ROOF = dict(u0=124.85, v0=134.20, v1=150.45, u1_s=130.90, u1_n=132.40)
Z_W = RIDGE_Z - SLOPE * (RIDGE_U - ROOF["u0"])                      # 14.65  W eave
Z_ES = RIDGE_Z - SLOPE * (ROOF["u1_s"] - RIDGE_U)                   # 14.40  S-section front eave
Z_EN = RIDGE_Z - SLOPE * (ROOF["u1_n"] - RIDGE_U)                   # 12.93  N-section front eave
T = 0.12                                                            # roof slab thickness at the eaves
# Walls: 0.20-0.25 m eave overhangs (Street View: tight eaves, thin rakes). The S-section front wall and the
# N-section front wall are 1.5 m apart (the front slope is one plane; the S eave is 1.5 m higher).
MAIN = dict(u0=125.05, v0=134.40, v1=150.25, u1_s=130.65, u1_n=132.15)
# NE notch (ptcheck.py --big): N gable wall-face returns (z 10.5-15.9) sit at v 150.03-150.43 for u 125.2-129.9 but at
# v 149.55-149.85 for u 130.5-132.3, with no roof returns over the latter; roof returns at v 149.0-149.5 there. So E of
# u 130.3 the N wall and the end of the long front slope step back to v 149.6 (no verge).
NE = dict(u=130.30, v=149.60)
# Front cross gable (raw returns above the E plane): level ridge z 16.4-16.6 at v 142.0-142.1 from u 129.6 to 131.6,
# 45 deg slopes ((131.45, 141.01) 15.74; (131.80, 144.26) 14.25; (132.15, 143.64) 14.83). Eaves at the S-section eave
# level both sides (Street View: symmetric rakes, eave above the S section's 2nd-floor windows); it runs back to where
# its ridge dies into the main E slope (u 128.7). Face: returns reach u 132.15 on the slope; the copper door hood
# (returns z 11.3-11.8 at u 132.7-132.85) stands 0.5 m proud of it.
XG = dict(v_r=142.05, z_r=16.55, v0=139.80, v1=144.30, z_e=14.30, u_back=128.70, u_face=132.35,
          w_v0=140.00, w_v1=144.10, w_u0=130.50)
# Back (W) cross gable, two storeys (wall at u 122.8: bay-roof and wall-face returns z 11.95-13.1 at u 122.58-122.79): S slope z = -126.866 + 0.0375 u + 0.9663 v (30 inliers), N slope
# z = 161.686 - 1.0047 v (84 inliers, 45 deg), ridge v 144.15 z 17.0-17.1 (ridge band 16.63-17.02 at u 122.55-126.97).
# W verge u 122.55 (lowest-u return); S eave: lowest S-slope return v 141.64 z 14.62. The N slope runs on down as a
# catslide to the wing ridge (z 14.3 at v 146.5, 13.85 at v 147.0, 13.35 at v 147.5).
WG = dict(v_r=144.15, z_r=17.10, v_s=141.55, z_s=14.50, v_n=147.60, z_n=13.55, u0=122.55,
          w_u0=122.80, w_v0=141.75, w_v1=146.55)
# One-storey W wing (gabled, ridge along u): S slope 43.6 deg (22 inliers), N slope 44.6 deg (75 inliers,
# v 147.71-149.77, z 11.52-13.57); ridge z 13.3-13.4 at v 147.5-147.7 (u 121-124.5); eaves z 11.55-11.6 at v 145.6
# and 149.75; W end gable at u 120.6 (returns to u 120.87 on both slopes, 12.9 at u 120.5).
WING = dict(u0=120.60, v0=145.60, v1=149.75, v_r=147.65, z_r=13.40, z_e=11.55, w_u0=120.80, w_v0=145.80, w_v1=149.55)
# Flat-roofed bay between the back gable and the wing: level returns z 11.6-12.2 at u 121.4-122.4, v 142.9-145.6.
BAY = dict(u0=121.40, u1=WG["w_u0"] + 0.05, v0=142.90, v1=WING["w_v0"] + 0.05, z1=11.75)
# Rear lean-to on the S section's back: z = -38.293 + 0.4122 u (88 inliers, 22 deg), u 122.85-124.66, v 135.6-141.0
# (z 11.89-12.66). OSM puts the back wall at u 123.3-123.4. It runs from the main S wall to the back gable.
LEAN = dict(u0=122.85, v0=MAIN["v0"] + 0.05, v1=WG["w_v0"] + 0.02, z_out=11.90, slope=0.4122)
# Chimneys (raw returns, flat clusters): S stack u 127.05-128.80, v 134.65-135.75, top 18.18-18.30 (at the ridge, the
# S end of the main block); front stack u 130.08-131.35, v 146.24-146.95, top 18.18-18.27 (on the front slope).
# Side-face returns (ptcheck.py --big) put the S stack's N face at v 135.6 and the front stack's N and E faces at
# v 146.85 / u 131.3.
CHIM_S = dict(u0=127.00, u1=128.85, v0=134.60, v1=135.60, z1=18.25)
# S chimney breast (review, Street View head-on pano heading 266/272 and the 300 oblique): the S stack shows unbroken
# from the garage roof past the main eave to its cap, its E face ~0.75 m wide with about half S of the verge line, and a
# shoulder near the ridge. Lidar: no E-slope returns S of v 135.42 (the breast top is under the plane-tree canopy) and
# the cap cluster (v 134.67-135.73) is the shaft. So a gable-end breast stands proud of the S verge (v 134.20) from
# below the garage roof and steps in at a sloped shoulder (z 17.2 at its S face, 17.5 at the shaft) into the shaft.
CHIM_SB = dict(u0=127.10, u1=128.75, v0=134.00, v1=CHIM_S["v0"] + 0.10, z0=12.50, z_out=17.20, z_in=17.50)
CHIM_F = dict(u0=130.00, u1=131.30, v0=146.20, v1=146.85, z1=18.25)
# Garage (one storey, hip roof, against the S gable; Street View: garage door to the street, hipped S end, its roof top
# meets the S gable above the main eave). E face z = 131.810 - 0.9747 u (38 inliers, 44 deg, u 127.36-129.43,
# z 12.58-14.56, v 131.89-133.92): E eave u 129.45 z 12.55. No roof returns S of v 131.1 at roof height (car roofs z 10.7
# in the driveway E of it). Returns z 14.96-15.59 at u 126.3-126.8, v 133.7-134.4 are the top of the roof by the gable.
# W part under a tree: W eave mirrored about the ridge u 126.4 (ASSUMED).
GAR = dict(u0=123.35, u1=129.45, v0=131.20, v1=MAIN["v0"] + 0.05, z_e=12.55, u_r=126.40, z_r=15.60, v_apex=133.70,
           w_u0=123.60, w_u1=129.20, w_v0=131.40)

# Not modelled here (NOTES.md): the copper door hood, the verges/rakes, the low returns z 11.65-12.4 at
# u 127.8-130.4, v 129.0-130.8 S of the garage (rising to the S, mad 0.07: a vehicle or a shed in the driveway), car roofs
# z 10.6-10.8 E of the garage, the trees (big plane tree E crowns to z 30, trees W/S to z 25).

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
    "MAT_Brick": ((0.42, 0.17, 0.13, 1), 0.9, 0.0),             # red-brown brick (Street View Sep 2023): every wall
                                                                 # and both chimneys; shared hero name + value
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),       # dark grey-brown roofing (Street View); shared name
                                                                 # + colour with the other Devonshire heroes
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


BR, SH = ["MAT_Brick"], ["MAT_RoofShingle", "MAT_Brick"]
M = MAIN
z_ground = ground_min(rect(M["u0"], M["u1_n"], M["v0"], M["v1"])) - 0.5
z_ground_g = ground_min(rect(GAR["w_u0"], GAR["w_u1"], GAR["w_v0"], M["v0"])) - 0.5
z_ground_w = ground_min(rect(WING["w_u0"], M["u0"], LEAN["v0"], WING["w_v1"])) - 0.5
z_base = min(z_ground, z_ground_g, z_ground_w)

# --- main block: S section (recessed front) and N section (long low front slope); one E roof plane cut at two eaves.
# Walls follow the roof underside so no gap opens under the eaves. All gable triangles (main S/N, back gable W, wing W)
# sit in their gable-wall planes: the facade pass adds the rakes out to the verges (main v 134.20 / 150.45, back gable
# u 122.55, wing u 120.60), as on the other Devonshire heroes.
VS = XG["v_r"]                                     # S/N split inside the front cross gable (hidden by it)
zw_w = Z_W - T                                       # wall top at the W wall = W eave underside (flat soffit)
zw_es = Z_ES - T
zw_en = Z_EN - T
add_extrude("M_Main_Walls_S", [(M["u0"], z_base), (M["u1_s"], z_base), (M["u1_s"], zw_es), (M["u0"], zw_w)],
            M["v0"], VS, "v", BR)
add_extrude("M_Main_Walls_N", [(M["u0"], z_base), (M["u1_n"], z_base), (M["u1_n"], zw_en), (M["u0"], zw_w)],
            VS, NE["v"], "v", BR)
z_ne = RIDGE_Z - SLOPE * (NE["u"] - RIDGE_U)                       # 14.99: front slope at the notch line
zb_ne = zw_w + (zw_en - zw_w) * (NE["u"] - M["u0"]) / (M["u1_n"] - M["u0"])   # roof underside there
add_extrude("M_Main_Walls_NW", [(M["u0"], z_base), (NE["u"], z_base), (NE["u"], zb_ne), (M["u0"], zw_w)],
            NE["v"] - 0.02, M["v1"], "v", BR)
for nm, u1, ze, va, vb, uw, zb in (("M_Main_Roof_S", ROOF["u1_s"], Z_ES, M["v0"], VS, M["u1_s"], Z_ES - T),
                                   ("M_Main_Roof_N", ROOF["u1_n"], Z_EN, VS, NE["v"], M["u1_n"], Z_EN - T)):
    prof = [(ROOF["u0"], Z_W - T), (ROOF["u0"], Z_W), (RIDGE_U, RIDGE_Z), (u1, ze), (u1, ze - T), (uw, zb),
            (M["u0"], zw_w)]
    # caps are brick (gable triangles); the step cap at the split is hidden inside the cross gable
    add_extrude(nm, prof, va, vb, "v", SH, cap_mat=1, side_mats=[0] * 7)
# NW end of the main roof (to the N verge), cut at the notch line u 130.3 (its E end face is shingle)
add_extrude("M_Main_Roof_NW", [(ROOF["u0"], Z_W - T), (ROOF["u0"], Z_W), (RIDGE_U, RIDGE_Z), (NE["u"], z_ne),
                               (NE["u"], zb_ne), (M["u0"], zw_w)], NE["v"], M["v1"], "v", SH, cap_mat=1,
            side_mats=[0] * 6)

# --- front cross gable: walls from the S-section front out to the gable face, roof prism from where its ridge dies
# into the main E slope out to the face (gable triangle flush with the wall; facade pass adds the 0.2 m rake overhang)
X = XG
add_box("M_FrontGable_Walls", X["w_u0"], X["u_face"], X["w_v0"], X["w_v1"], z_base, X["z_e"] - T, BR)
add_extrude("M_FrontGable_Roof", [(X["v0"], X["z_e"] - T), (X["v1"], X["z_e"] - T), (X["v1"], X["z_e"]),
                                  (X["v_r"], X["z_r"]), (X["v0"], X["z_e"])],
            X["u_back"], X["u_face"], "u", SH, cap_mat=1, side_mats=[0, 0, 0, 0, 0])

# --- back (W) cross gable, two storeys: walls to the S eave underside; roof with a N catslide down to the wing ridge
W_ = WG
u_wg_e = RIDGE_U - (RIDGE_Z - W_["z_r"]) / SLOPE                    # its ridge meets the main W slope (u 127.34)
add_box("M_BackGable_Walls", W_["w_u0"], M["u0"] + 0.05, W_["w_v0"], W_["w_v1"], z_base, W_["z_s"] - T, BR)
k_n = (W_["z_r"] - W_["z_n"]) / (W_["v_n"] - W_["v_r"])
z_wvn = W_["z_r"] - k_n * (W_["w_v1"] - W_["v_r"]) - T              # slab underside above the N wall
add_extrude("M_BackGable_Roof", [(W_["v_s"], W_["z_s"] - T), (W_["w_v1"], min(W_["z_s"] - T, z_wvn)),
                                 (W_["v_n"], W_["z_n"] - T), (W_["v_n"], W_["z_n"]), (W_["v_r"], W_["z_r"]),
                                 (W_["v_s"], W_["z_s"])],
            W_["w_u0"], u_wg_e, "u", SH, cap_mat=1, side_mats=[0, 0, 0, 0, 0, 0])

# --- W wing (one storey, gabled, ridge along u): walls with the W gable triangle, roof prism into the main W wall
Wg = WING
kw_s = (Wg["z_r"] - Wg["z_e"]) / (Wg["v_r"] - Wg["v0"])
kw_n = (Wg["z_r"] - Wg["z_e"]) / (Wg["v1"] - Wg["v_r"])
zws = Wg["z_e"] + kw_s * (Wg["w_v0"] - Wg["v0"]) - T
zwn = Wg["z_e"] + kw_n * (Wg["v1"] - Wg["w_v1"]) - T
add_extrude("M_Wing_Walls", [(Wg["w_v0"], z_base), (Wg["w_v1"], z_base), (Wg["w_v1"], zwn), (Wg["v_r"], Wg["z_r"] - T),
                             (Wg["w_v0"], zws)], Wg["w_u0"], M["u0"] + 0.05, "u", BR)
add_extrude("M_Wing_Roof", [(Wg["v0"], Wg["z_e"] - T), (Wg["w_v0"], zws), (Wg["v_r"], Wg["z_r"] - T), (Wg["w_v1"], zwn),
                            (Wg["v1"], Wg["z_e"] - T), (Wg["v1"], Wg["z_e"]), (Wg["v_r"], Wg["z_r"]), (Wg["v0"], Wg["z_e"])],
            Wg["w_u0"], M["u0"] + 0.05, "u", SH, cap_mat=1, side_mats=[0] * 8)

# --- flat-roofed bay in the corner between the back gable and the wing
add_box("M_West_Bay", BAY["u0"], BAY["u1"], BAY["v0"], BAY["v1"], z_base, BAY["z1"], ["MAT_Brick", "MAT_RoofShingle"],
        top_mat=1)

# --- rear lean-to on the S section's back (shallow shed roof against the main W wall)
L = LEAN
z_in = L["z_out"] + L["slope"] * (M["u0"] - L["u0"])                 # 12.83 at the main W wall
uw_l = L["u0"] + 0.20
add_extrude("M_Lean_Walls", [(uw_l, z_base), (M["u0"] + 0.05, z_base), (M["u0"] + 0.05, z_in - T + 0.02),
                             (uw_l, L["z_out"] + L["slope"] * 0.20 - T)], L["v0"], L["v1"], "v", BR)
add_extrude("M_Lean_Roof", [(L["u0"], L["z_out"] - T), (M["u0"] + 0.05, z_in - T + 0.02), (M["u0"] + 0.05, z_in + 0.02),
                            (L["u0"], L["z_out"])], L["v0"], L["v1"], "v", SH, cap_mat=0)

# --- chimneys (closed stacks; the S one at the ridge over the S gable, the front one on the front slope)
add_box("M_Chimney_S", CHIM_S["u0"], CHIM_S["u1"], CHIM_S["v0"], CHIM_S["v1"], 14.6, CHIM_S["z1"], BR)
B_ = CHIM_SB
add_extrude("M_Chimney_S_Breast", [(B_["v0"], B_["z0"]), (B_["v1"], B_["z0"]), (B_["v1"], B_["z_in"]),
                                   (B_["v0"], B_["z_out"])], B_["u0"], B_["u1"], "u", BR)
add_box("M_Chimney_Front", CHIM_F["u0"], CHIM_F["u1"], CHIM_F["v0"], CHIM_F["v1"], 13.8, CHIM_F["z1"], BR)

# --- garage: walls to the eave, hip roof against the S gable (E and W faces 45 deg, S hip 51 deg, short N-S ridge)
g = GAR
add_box("M_Garage_Walls", g["w_u0"], g["w_u1"], g["w_v0"], g["v1"], z_base, g["z_e"], BR)
gv = [(*G(g["u1"], g["v0"]), g["z_e"]), (*G(g["u0"], g["v0"]), g["z_e"]), (*G(g["u0"], g["v1"]), g["z_e"]),
      (*G(g["u1"], g["v1"]), g["z_e"]), (*G(g["u_r"], g["v_apex"]), g["z_r"]), (*G(g["u_r"], g["v1"]), g["z_r"])]
add_mesh("M_Garage_Roof", gv, [[0, 1, 4], [0, 4, 5, 3], [1, 2, 5, 4], [3, 5, 2], [0, 3, 2, 1]], SH, [0, 0, 0, 1, 0])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND main", round(z_ground, 2), "garage", round(z_ground_g, 2), "back", round(z_ground_w, 2),
      "base", round(z_base, 2), "Z_W", round(Z_W, 2), "Z_ES", round(Z_ES, 2), "Z_EN", round(Z_EN, 2), "TRIS", tris)

if __name__ != "__v__":
    g_ = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g_)
    r = dict(g_["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
