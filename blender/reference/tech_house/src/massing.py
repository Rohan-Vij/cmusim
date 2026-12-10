# Tech House (CMU housing, 31 Roselawn Terrace; OSM way/27591602) massing for CMU Sim.
# Re-runnable; rebuilds TECH_HOUSE > TECH_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/tech_house.blend \
#       --python blender/reference/tech_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/tech_house/ref.json with
# src/an.py / zmap.py (0.5 m height maps), src/planes.py (the four hip planes of the main roof), src/wing.py (the low
# hip of the E wing) and raw point listings (eave edges, wall returns, dormer, chimney); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +28.55 deg from world (same grid as the Roselawn rows): u = x cos + y sin,
#       v = -x sin + y cos, so x = u cos - v sin, y = u sin + v cos. +u = ENE (toward the garage / Gladstone side),
#       +v = NNW (toward the Roselawn Terrace parking court). The OSM outline sits on the same grid.
# Building: a two-storey 1940 house, nearly square, under a grey shingle hip roof (26 deg) with a central brick chimney
# and a small shed dormer on the W (street) slope; a one-storey E wing under a very low hip (10-11 deg) along the whole
# E wall; a flat-roofed one-storey garage (white walls) E of the wing, opening N onto the drive; a small entry hood
# over the W door near the S end. Street View Jul 2007 (Roselawn Terrace) shows cream clapboard on the W and N faces,
# Google 3D shows the hip roof, the wing and the garage from the N; the S and E faces are under a closed tree canopy.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "tech_house", "TECH_HOUSE", "TECH_HOUSE_MASSING"

TH = 28.55
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Main hip roof (planes.py, nearest-eave sectors, 228-491 inliers each, median |res| 0.024-0.034 m):
#   W z = -158.408 + 0.4879 u + 0.0068 v (26.0 deg)   E z = 225.174 - 0.4979 u - 0.0133 v (26.5 deg)
#   S z =  331.821 - 0.0049 u + 0.4858 v (25.9 deg)   N z = -262.307 + 0.0065 u - 0.4806 v (25.7 deg)
#   W = E at u 401.60, z 33.36; N = S at v -610.09, z 33.49, so the W/E slopes top out first: a near-pyramid with a
#   0.55 m ridge along v (N plane = 33.36 at v -609.77, S plane at -610.32).
# Eave edges = outermost roof returns at gutter height (z 30.80-30.95): W u 396.35 (first returns 396.32-396.44),
#   E u 406.85 (last main-roof returns 406.66-406.81 over the wing roof), N v -604.50 (-604.52..-604.61),
#   S v -615.30 (-615.22..-615.29, tree crowns beyond).
ROOF = dict(u0=396.35, u1=406.85, v0=-615.30, v1=-604.50, z_eave=30.82, z_soffit=30.60,
            u_ridge=401.60, v_r0=-610.32, v_r1=-609.77, z_ridge=33.36)
# Walls (lidar wall returns under the eaves: oblique hits that spread vertically at one line):
#   W u 397.10 (returns z 26.5-28.0 at u 397.08-397.48 the whole length), N v -605.15 (returns z 25.5-29.6 at
#   v -605.0..-605.45 for u 397-405.6), E u 405.60: the wing roof is still seen under the main eave down to u 405.64
#   (z 28.85, its flashing against the wall), so the E wall can't be further out. S: no wall returns (canopy); set
#   0.5 m in from the S eave. Overhangs then are 0.75 W / 0.65 N / 1.25 E / 0.5 S (NOTES.md: E and S uncertain).
MAIN = dict(u0=397.10, u1=405.60, v0=-614.80, v1=-605.15)
# W shed dormer: 64 points 1.0-1.5 m over the W plane, face edge u 396.86-396.99 at z 32.39-32.57, top rising to
#   32.85-32.92 at u 398-399.4 and dying into the main slope at u ~400.6 (W plane = 32.9); cheeks v -609.05 / -611.15
#   (residual drops to < 0.7 m at v -609.0 and -611.2).
DORMER = dict(u0=396.88, u1=400.70, v0=-611.15, v1=-609.05, z_face=32.45, z_back=32.92)
# Chimney: 14 returns z 33.41-34.23 (p75 34.15) over u 402.27-402.83, v -611.19..-610.11, 0.8-1.4 m over the planes.
CHIM = dict(u0=402.20, u1=402.90, v0=-611.25, v1=-610.05, z1=34.15)
# E wing low hip (wing.py: 560 returns, median |res| 0.027 m): E z = 111.960 - 0.1973 u + 0.0054 v (11 deg),
#   N z = -68.241 - 0.0213 u - 0.1734 v, S z = 139.221 - 0.0272 u + 0.1631 v (9-10 deg). All three reach the 27.85
#   eave at the edges u 409.60 (last returns 409.50-409.55, z 27.83-27.87), v -604.35 (27.70-27.94 at -604.35..
#   -604.46) and v -615.10 (27.8-28.0 on the map row -615.0). They meet against the main E wall (u 405.6) in a short
#   level ridge z 28.64 from v -610.35 (S) to -608.53 (N).
WING_ROOF = dict(u0=MAIN["u1"], u1=409.60, v0=-615.10, v1=-604.35, z_eave=27.85, z_soffit=27.65,
                 v_r0=-610.35, v_r1=-608.53, z_ridge=28.64)
WING = dict(u0=MAIN["u1"] - 0.05, u1=409.25, v0=-614.75, v1=-604.70)       # walls 0.35 m in from the eaves (assumed)
# Garage: flat roof (771 returns p10/50/90 26.24/26.34/26.49, slightly crowned) from u 410.10 (first returns past the
#   0.5 m shadow slot under the wing eave) to 417.05 (last returns 416.93-417.04), v -611.00 (first returns -610.92;
#   the SE corner is under tree crowns at z 30-34) to -604.05 (returns at -604.04..-604.15). OSM stops at u 416.2,
#   v -609.75; the lidar roof runs 0.9 m further E and 1.25 m further S. W side runs in under the wing eave to the
#   wing wall.
GARAGE = dict(u0=WING["u1"] - 0.05, u1=417.05, v0=-611.00, v1=-604.05, z1=26.36)
# W entry hood: 13 returns z 28.0-28.65 at u 396.14-397.19, v -614.26..-611.53, under / just outside the main eave
#   (Street View 2007: a small arched hood on two columns over the W door near the S corner).
#   The 2007 pano (zoomed) shows a small street-facing gable over the arch: eaves z_eave at v0 / v1, ridge z1 at the
#   door line (export pass, review defect 2). The peak stays under the sill of the upper window over the door (sill
#   bottom 28.49), so the ridge is 28.45; the top returns (to 28.65) at the wall line are that sill / window head.
HOOD = dict(u0=396.10, u1=MAIN["u0"], v0=-614.30, v1=-611.50, z0=27.95, z_eave=28.15, z1=28.45)

# Not modelled (NOTES.md): the flat 25.38-25.54 band along the N wall at u 403-407.5 under the eave (1.5 m over grade:
# a clipped hedge or a bulkhead), the hedge / shrub masses N of the garage (z 26-30) and W of the hood (u 392-394.5,
# z 27-30.5), the trees over the S and E sides (crowns to z 47), the basketball hoop by the drive.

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
    "MAT_SidingCream": ((0.80, 0.76, 0.64, 1), 0.85, 0.0),    # house + wing walls: cream clapboard (Street View 2007)
    "MAT_RoofShingle": ((0.30, 0.31, 0.32, 1), 0.85, 0.0),    # main hip, dormer, wing hip: grey asphalt shingle (3D);
                                                               # shared name with the Roselawn rows
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),        # chimney (shared name)
    "MAT_WhitePanel": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),      # garage walls, entry hood: white paint (3D, Street View)
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),  # garage flat roof: dark membrane (3D top-down)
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


def add_hip_v(name, R, mats, w_wall=False):
    """closed hip roof over the eave rect R: soffit plane, fascia band (z_soffit..z_eave), ridge along v at u_ridge
    (v_r0..v_r1). With w_wall the ridge sits on the W edge (u0) and that side is a vertical wall face (lean-to hip)."""
    u0, u1, v0, v1 = R["u0"], R["u1"], R["v0"], R["v1"]
    ze, zs, zr = R["z_eave"], R["z_soffit"], R["z_ridge"]
    ur = u0 if w_wall else R["u_ridge"]
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    verts = [(*G(u, v), zs) for u, v in ring] + [(*G(u, v), ze) for u, v in ring]
    verts += [(*G(ur, R["v_r0"]), zr), (*G(ur, R["v_r1"]), zr)]
    # 0..3 soffit, 4..7 eave (SW, SE, NE, NW), 8 ridge S end, 9 ridge N end
    faces = [[0, 3, 2, 1], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],      # soffit + fascia
             [4, 5, 8], [6, 7, 9], [5, 6, 9, 8]]                                         # S, N triangles, E slope
    fm = [1, 1, 1, 1, 1, 0, 0, 0]
    if w_wall:
        faces.append([7, 4, 8, 9])            # W: vertical face against the main wall
        fm.append(1)
    else:
        faces.append([7, 4, 8, 9])            # W slope
        fm.append(0)
    return add_mesh(name, verts, faces, mats, fm)


g_main = ground_min(rect(MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]))
g_wing = ground_min(rect(WING["u0"], WING["u1"], WING["v0"], WING["v1"]))
g_gar = ground_min(rect(GARAGE["u0"], GARAGE["u1"], GARAGE["v0"], GARAGE["v1"]))
z_base = min(g_main, g_wing, g_gar) - 0.3

# main block: walls up to the soffit, hip roof with a 0.22 m fascia band
add_box("M_Main_Walls", MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"], z_base, ROOF["z_soffit"] + 0.02,
        ["MAT_SidingCream"])
add_hip_v("M_Main_Roof", ROOF, ["MAT_RoofShingle", "MAT_SidingCream"])

# W shed dormer: from inside the roof to a shed top falling 0.47 m to its face
D = DORMER
add_mesh("M_Dormer_W", [(*G(u, v), z) for u, v, z in (
    (D["u0"], D["v0"], 30.70), (D["u1"], D["v0"], 30.70), (D["u1"], D["v1"], 30.70), (D["u0"], D["v1"], 30.70),
    (D["u0"], D["v0"], D["z_face"]), (D["u1"], D["v0"], D["z_back"]), (D["u1"], D["v1"], D["z_back"]),
    (D["u0"], D["v1"], D["z_face"]))], BOX_FACES, ["MAT_SidingCream", "MAT_RoofShingle"], [0, 1, 0, 0, 0, 0])

add_box("M_Chimney", CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], 32.60, CHIM["z1"], ["MAT_BrickRed"])

# E wing: walls to the soffit, low hip leaning on the main E wall
add_box("M_Wing_Walls", WING["u0"], WING["u1"], WING["v0"], WING["v1"], z_base, WING_ROOF["z_soffit"] + 0.02,
        ["MAT_SidingCream"])
add_hip_v("M_Wing_Roof", WING_ROOF, ["MAT_RoofShingle", "MAT_SidingCream"], w_wall=True)

# garage: one flat-roofed box (parapet / coping is facade work)
add_box("M_Garage", GARAGE["u0"], GARAGE["u1"], GARAGE["v0"], GARAGE["v1"], z_base, GARAGE["z1"],
        ["MAT_WhitePanel", "MAT_RoofMembraneDark"], top_mat=1)

# W entry hood: a gable prism running u (gable end facing the street), white sides, shingle top
# (columns, the arch and the rake trim are facade work)
H = HOOD
_vm = 0.5 * (H["v0"] + H["v1"])
_prof = [(H["v0"], H["z0"]), (H["v1"], H["z0"]), (H["v1"], H["z_eave"]), (_vm, H["z1"]), (H["v0"], H["z_eave"])]
add_mesh("M_Entry_Hood", [(*G(u, v), z) for u in (H["u0"], H["u1"]) for v, z in _prof],
         [[0, 1, 2, 3, 4], [5, 9, 8, 7, 6],                       # W gable end, E end (against the wall)
          [0, 5, 6, 1], [1, 6, 7, 2], [4, 9, 5, 0],               # bottom, N side, S side
          [2, 7, 8, 3], [3, 8, 9, 4]],                            # N slope, S slope
         ["MAT_WhitePanel", "MAT_RoofShingle"], [0, 0, 0, 0, 0, 1, 1])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("GROUND main", round(g_main, 2), "wing", round(g_wing, 2), "garage", round(g_gar, 2), "base", round(z_base, 2),
      "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
