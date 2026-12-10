# 1026 Devonshire Road (CMU-owned house, 1935, brick; OSM way/544174668) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1026 > DEVONSHIRE_1026_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1026.blend \
#       --python blender/reference/devonshire_1026/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1026/ref.json with
# src/fit.py + src/edges.py (roof planes and their edge percentiles) and src/grid.py (z maps); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +1.1 deg (CCW) about O = (124, 160) so that u ~ x and v ~ y near the house:
#       u = (x-124) cos + (y-160) sin + 124,  v = -(x-124) sin + (y-160) cos + 160.
#       Both main roof planes ascend at 1.1 / -178.8 deg (fit.py); the OSM outline is drawn at 0.9-1.1 deg.
#   +u = east (front, Devonshire Rd), +v = north (toward 1020 Devonshire).
#   The OSM outline is about 1 m too far north and its rear wing is drawn 1.3 m too far west; the lidar wins.
# Building (Street View Sep 2023, Google 3D; the house is almost hidden by trees from above): a two-storey brick
# Colonial Revival house with a side-gabled main block (ridge N-S, 38 deg), a front-facing brick cross gable over the
# south half of the street front, two exterior end chimneys on the gable ends, a two-storey rear (west) wing with an
# asymmetric roof (shallow to the south, steep catslide to the north), a one-storey gabled wing on the north end
# (white siding, set back 0.75 m from the front) and a small lean-to canopy in the inside corner at the back.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1026", "DEVONSHIRE_1026", "DEVONSHIRE_1026_MASSING"

TH = 1.1
OX, OY = 124.0, 160.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    du, dv = u - OX, v - OY
    return (OX + du * _c - dv * _s, OY + du * _s + dv * _c)


# ---------------- measured lines (grid G) ----------------
# Main roof (edges.py): W plane z = -82.278 + 0.7813 u (416 inliers, 38.0 deg), E plane z = 117.579 - 0.7800 u
# (164 inliers); ridge u 127.75, z 17.63 (level along v to 0.01 m). W eave edge u p0.5 123.46 (z 14.23); the E eave
# is under the big street tree, last roof point u 131.84, so it is set symmetric to the W one: 127.75 +- 4.30.
# Gable verges (both planes): v p0.5 154.81 (S) and p99.5 166.2 (N).
RIDGE_U, RIDGE_Z, SLOPE = 127.75, 17.63, 0.781
ROOF = dict(u0=123.45, u1=132.05, v0=154.75, v1=166.20)
Z_EAVE = RIDGE_Z - SLOPE * (RIDGE_U - ROOF["u0"])                  # 14.27
# Walls: 0.30 m eave overhang, 0.20 m verge overhang (Street View: tight boxed eaves, thin rakes).
MAIN = dict(u0=123.75, u1=131.75, v0=154.95, v1=166.00)
# Front cross gable (brick, south half of the street front): its ridge shows on the E slope as a level band
# z 16.5-16.7 at v 157.0-157.8 (u 129.5-131.5); slope ~0.85 to both sides (15.7 at v 156.0 and v 158.5). Its S rake
# ends on the S gable wall; its N eave is at the main eave level (Street View: the gable is 46 % of the front).
XG = dict(v_ridge=157.35, z_ridge=16.68, v0=MAIN["v0"], v1=160.20, u0=129.0, u_face=MAIN["u1"])
# Front wall gable (facade pass, Street View head-on Sep 2023): wall v 162.75-164.35, centre 163.55, roof top 15.22 at
# the centre, 45 deg (k = 1.0). The facade pass adds its 0.13 m rakes and 0.2 m front overhang.
WG = dict(v0=162.75, v1=164.35, vc=163.55, zp=15.22, k=1.0)
# Exterior end chimneys (raw returns z > 17.7): S stack u 126.8-128.35, v 154.3-155.25, top 18.1-18.47;
# N stack u 126.85-128.2, v 165.85-166.6, top 18.0-18.22. Both stand 0.6 m proud of their gable walls.
# Review fix: the S stack narrowed to u 126.95-128.20 (same centre 127.57) after the SE Street View pano (visible S face
# ~1.1-1.3 m wide); the lidar top cluster includes ridge edge returns, so it does not pin the width to +-0.2 m.
CHIM_S = dict(u0=126.95, u1=128.20, v0=154.25, v1=155.25, z1=18.30)
CHIM_N = dict(u0=126.80, u1=128.25, v0=165.70, v1=166.65, z1=18.15)
# Rear (W) two-storey wing: S slope z = -21.519 - 0.0104 u + 0.2300 v (163 inliers, 13 deg) from the eave at
# v 161.25 (z 14.30) up to the ridge; N slope (z 14.55 at v 165, 13.5 at 166.25, 12.6 at 167.25, 11.8 at 168.2) is a
# 41 deg catslide to the eave at v 168.30. Ridge v 164.47, z 15.06 (where the two meet). W edge u 117.15-117.2; the
# N slope runs E past the main block's N wall to u 124.1 (returns to 124.07).
REAR = dict(u0=117.15, u1=124.10, v_s=161.25, z_s=14.30, v_r=164.47, z_r=15.06, v_n=168.30, z_n=11.75)
REAR_W = dict(u0=117.40, v0=161.45, v1=168.05)                     # walls (0.25 m overhang)
# North one-storey wing: W plane eave u 126.0 (z 11.55), E plane eave u 131.3 (z 11.78), ridge u 128.65 z 13.85;
# v from the main block's N wall to 169.17 (p99.5). 1020 Devonshire's garage starts at v 169.8.
WING = dict(u0=126.00, u1=131.30, u_r=128.65, z_r=13.85, z_e=11.65, v0=MAIN["v1"], v1=169.15)
WING_W = dict(u0=126.30, u1=131.00, v1=168.95)
# Lean-to canopy in the back inside corner (an L, about 1 m deep): W leg u 122.5-123.6, v 158.15-161.4,
# z 12.06 at u 122.5 -> 12.55 at 123.55; S leg v 160.0-161.25 along the rear wing, u 117.3-123.6, z 12.02 -> 12.33.
CAN_W = dict(u0=122.50, u1=MAIN["u0"], v0=158.15, v1=REAR_W["v0"], z_out=12.06, z_in=12.60)
CAN_S = dict(u0=117.30, u1=122.50, v0=160.00, v1=REAR_W["v0"], z_out=12.02, z_in=12.40)

# Not modelled here (NOTES.md): the small gable dormer / wall gable on the front slope over the front door, the
# front door hood, the low blob of returns W of the rear wing (u 113.3-117, v 165.3-166.8, z 13; under the W tree,
# no matching wall in OSM or Street View), and the trees (big street tree E crowns to z 34, trees W to z 22).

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
    "MAT_Brick": ((0.42, 0.17, 0.13, 1), 0.9, 0.0),             # red brick (Street View Sep 2023): walls, cross
                                                                 # gable, gable ends, chimneys; shared hero name
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),       # dark grey asphalt shingle (Street View); shared
                                                                 # name + colour with the other house heroes
    "MAT_SidingWhite": ((0.80, 0.80, 0.77, 1), 0.8, 0.0),        # white lap siding: N wing (and the upper front
                                                                 # storey N of the cross gable, facade pass)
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


def add_lean_to(name, u0, u1, v0, v1, z_lo, z_hi, side, t, mats):
    """slab of thickness t whose top rises from z_lo on the open edge to z_hi on the wall side ('+u' or '+v')."""
    if side == "+u":
        poly = [(u0, z_lo - t), (u1, z_hi - t), (u1, z_hi), (u0, z_lo)]
        return add_extrude(name, poly, v0, v1, "v", mats)
    poly = [(v0, z_lo - t), (v1, z_hi - t), (v1, z_hi), (v0, z_lo)]
    return add_extrude(name, poly, u0, u1, "u", mats)


M = MAIN
z_ground = ground_min(rect(M["u0"], M["u1"], M["v0"], M["v1"])) - 0.5
z_ground_rear = ground_min(rect(REAR_W["u0"], M["u0"], REAR_W["v0"], REAR_W["v1"])) - 0.5
z_ground_wing = ground_min(rect(WING_W["u0"], WING_W["u1"], M["v1"], WING_W["v1"])) - 0.5
z_base = min(z_ground, z_ground_rear, z_ground_wing)

# --- main block: brick walls up to the roof underside, side-gabled roof (gable triangles in the gable wall planes;
# the facade pass adds the 0.2 m rakes out to the lidar verges ROOF v0 / v1)
# Review fix: the walls stop at the roof slab's flat underside (Z_EAVE), so their brick front face no longer rises behind
# the front wall gable's rake feet (it z-fought the roof's step face there).
z_wall = Z_EAVE                                                                  # 14.27
add_box("M_Main_Walls", M["u0"], M["u1"], M["v0"], M["v1"], z_base, z_wall, ["MAT_Brick"])
# Facade pass: the E eave overhang stops where the brick cross gable and the front wall gable rise flush from the
# front wall (Street View: the fascia / gutter breaks there), so the main roof is built in v segments; the segments
# without the overhang end in a vertical step at the wall plane (hidden by the gable faces).
z_front = Z_EAVE + SLOPE * (ROOF["u1"] - M["u1"])                                # 14.50 (main E plane at the wall)
_cuts = [(M["v0"], XG["v1"], False), (XG["v1"], WG["v0"], True), (WG["v0"], WG["v1"], False),
         (WG["v1"], M["v1"], True)]
_step = {0: 1, 2: 2}                    # step face at the wall plane: brick behind the cross gable, siding behind the wall gable
for k, (va, vb, over) in enumerate(_cuts):
    prof = ([(ROOF["u0"], Z_EAVE), (ROOF["u1"], Z_EAVE), (RIDGE_U, RIDGE_Z)] if over else
            [(ROOF["u0"], Z_EAVE), (M["u1"], Z_EAVE), (M["u1"], z_front), (RIDGE_U, RIDGE_Z)])
    # caps: brick on the two gable ends (behind the facade skin), white at the inner segment joints (they show as
    # the eave-overhang returns); the no-overhang step at the wall plane is shingle (it reads as the valley)
    add_extrude("M_Main_Roof" if k == 0 else f"M_Main_Roof.{k}", prof, va, vb, "v",
                ["MAT_RoofShingle", "MAT_Brick", "MAT_SidingWhite"], cap_mat=2,
                side_mats=[1, 0, 0] if over else [1, _step[k], 0, 0])
# front wall gable over the N 2nd-floor window (Street View head-on: v 162.6-164.4 over the rakes, peak 15.24 at the
# front, 45 deg rakes that come down to the main eave line; siding face flush with the front wall). Hidden from the
# lidar by the street tree. Solid from the wall plane back to where its ridge dies into the main E slope.
WG_top = lambda v: WG["zp"] - WG["k"] * abs(v - WG["vc"])
u_wg_back = (117.579 - WG["zp"]) / 0.7800 - 0.08                                 # ridge meets the main E plane
add_extrude("M_WallGable", [(WG["v0"], Z_EAVE), (WG["v1"], Z_EAVE), (WG["v1"], WG_top(WG["v1"])), (WG["vc"], WG["zp"]),
                            (WG["v0"], WG_top(WG["v0"]))], u_wg_back, M["u1"], "u", ["MAT_RoofShingle", "MAT_SidingWhite"],
            cap_mat=1, side_mats=[0, 1, 0, 0, 1])

# --- front cross gable: ridge along u from inside the main roof out to the front wall plane; flat bottom at the
# main eave so the S corner (rake 0.2 m above the main eave there) closes onto the main roof slab.
X = XG
pitch_n = (X["z_ridge"] - Z_EAVE) / (X["v1"] - X["v_ridge"])
z_xs = X["z_ridge"] - pitch_n * (X["v_ridge"] - X["v0"])                        # S rake foot on the S wall
add_extrude("M_CrossGable_Roof", [(X["v0"], Z_EAVE), (X["v1"], Z_EAVE), (X["v_ridge"], X["z_ridge"]), (X["v0"], z_xs)],
            X["u0"], X["u_face"], "u", ["MAT_RoofShingle", "MAT_Brick"], cap_mat=1, side_mats=[1, 0, 0, 1])

# --- exterior end chimneys (from the ground: brick stacks on the gable walls)
for nm, ch in (("M_Chimney_S", CHIM_S), ("M_Chimney_N", CHIM_N)):
    add_box(nm, ch["u0"], ch["u1"], ch["v0"], ch["v1"], z_base, ch["z1"], ["MAT_Brick"])

# --- rear (W) two-storey wing: walls under the asymmetric roof, roof prism extruded along u.
R, RW = REAR, REAR_W


def rear_roof_z(v):
    if v <= R["v_r"]:
        return R["z_s"] + (R["z_r"] - R["z_s"]) * (v - R["v_s"]) / (R["v_r"] - R["v_s"])
    return R["z_r"] + (R["z_n"] - R["z_r"]) * (v - R["v_r"]) / (R["v_n"] - R["v_r"])


zw_s, zw_n = rear_roof_z(RW["v0"]) - 0.02, rear_roof_z(RW["v1"]) - 0.02
add_extrude("M_Rear_Walls", [(RW["v0"], z_base), (RW["v1"], z_base), (RW["v1"], zw_n), (R["v_r"], R["z_r"] - 0.30),
                             (RW["v0"], zw_s)], RW["u0"], M["u0"] + 0.05, "u", ["MAT_Brick"])
# roof: underside flat at each eave and then along the walls' top; extends E under the main roof to where its ridge
# meets the main W slope (u 124.58) only S of the main N wall; N of it, it stops at the measured u 124.10.
rear_poly = [(R["v_s"], R["z_s"]), (R["v_s"], R["z_s"] - 0.12), (RW["v0"], zw_s - 0.10), (R["v_r"], R["z_r"] - 0.40),
             (RW["v1"], zw_n - 0.10), (R["v_n"], R["z_n"] - 0.12), (R["v_n"], R["z_n"]), (R["v_r"], R["z_r"])]
# Review fix: white gable ends (as on M_Wing_Roof / the main roof) and white undersides (soffits; inside the walls except
# under the W verge and the eaves), so no brick strip or dark shingle band shows under the W rake.
add_extrude("M_Rear_Roof", rear_poly, R["u0"], R["u1"], "u", ["MAT_RoofShingle", "MAT_SidingWhite"], cap_mat=1,
            side_mats=[0, 1, 1, 1, 1, 0, 0, 0])
# the ridge runs on into the main W slope: a short S-of-the-N-wall cap from u 124.10 to 124.60 (all inside the main
# roof except the ridge tip, which meets the slope)
u_meet = (R["z_r"] + 82.278) / SLOPE                                            # 124.58
cap_poly = [(R["v_s"], R["z_s"]), (R["v_s"], R["z_s"] - 0.12), (M["v1"] - 0.01, rear_roof_z(M["v1"]) - 0.12),
            (M["v1"] - 0.01, rear_roof_z(M["v1"])), (R["v_r"], R["z_r"])]
add_extrude("M_Rear_Roof_Tie", cap_poly, R["u1"] - 0.01, u_meet, "u", ["MAT_RoofShingle"])

# --- north one-storey wing (white siding), gabled, ridge along v
W_ = WING
zwing_wall = W_["z_e"] + (W_["z_r"] - W_["z_e"]) * (WING_W["u0"] - W_["u0"]) / (W_["u_r"] - W_["u0"]) - 0.02
add_box("M_Wing_Walls", WING_W["u0"], WING_W["u1"], M["v1"] - 0.05, WING_W["v1"], z_base, zwing_wall,
        ["MAT_SidingWhite"])
add_extrude("M_Wing_Roof", [(W_["u0"], W_["z_e"]), (W_["u1"], W_["z_e"]), (W_["u_r"], W_["z_r"])],
            M["v1"] - 0.05, WING_W["v1"], "v", ["MAT_RoofShingle", "MAT_SidingWhite"], cap_mat=1, side_mats=[1, 0, 0])

# --- back lean-to canopy (L): shingle slabs 0.15 m thick
add_lean_to("M_Canopy_W", CAN_W["u0"], CAN_W["u1"], CAN_W["v0"], CAN_W["v1"], CAN_W["z_out"], CAN_W["z_in"], "+u",
            0.15, ["MAT_RoofShingle"])
add_lean_to("M_Canopy_S", CAN_S["u0"], CAN_S["u1"], CAN_S["v0"], CAN_S["v1"], CAN_S["z_out"], CAN_S["z_in"], "+v",
            0.15, ["MAT_RoofShingle"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND main", round(z_ground, 2), "rear", round(z_ground_rear, 2), "wing", round(z_ground_wing, 2),
      "base", round(z_base, 2), "Z_EAVE", round(Z_EAVE, 2), "z_wall", round(z_wall, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
