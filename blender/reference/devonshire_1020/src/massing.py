# 1020 Devonshire Road (private house, not CMU-owned; OSM way/544174662) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1020 > DEVONSHIRE_1020_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1020.blend \
#       --python blender/reference/devonshire_1020/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1020/ref.json with
# src/fit.py (roof planes), src/prof.py (sections), src/grid.py (z maps) and src/walls.py (returns under the eaves);
# see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +0.9 deg (CCW) about O = (125, 180) so that u ~ x and v ~ y near the house:
#       u = (x-125) cos + (y-180) sin + 125,  v = -(x-125) sin + (y-180) cos + 180.
#       The OSM outline is drawn at 0.92 deg and the roof planes ascend within 1-2 deg of these axes.
#   +u = east (front, Devonshire Rd), +v = north (toward 1016 Devonshire).
#   OSM is ~0.5 m off (its N wall v 187.3 vs the lidar N wall 186.77; its E wall u 130.8 vs the E eave 131.55).
#   The lidar wins.
# Building (Street View Sep 2023 from Devonshire Rd, Google 3D from 8 headings):
#   Main block (N): two storeys, white-painted brick with quoins, hipped roof (45 deg), a small gabled vent dormer on the
#     E hip, a flat-topped shed dormer on the N slope, a ridge chimney (with a TV antenna) and an exterior W chimney.
#   Link (middle): two storeys under a 42 deg hipped cross roof whose ridge runs S from the main roof.
#   S wing: one-storey eaves (z 12.5) under a steep 45 deg gable roof (S gable end); a double garage door in its E face,
#     a gabled dormer with one window over it (E) and a wide shed dormer (W).
#   Front porch: a low shed roof on iron posts in the corner between the wing and the main block (front door).
#   W addition: one storey with a near-flat roof against the S wing's W wall (sunroom with a row of windows).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1020", "DEVONSHIRE_1020", "DEVONSHIRE_1020_MASSING"

TH = 0.9
OX, OY = 125.0, 180.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    du, dv = u - OX, v - OY
    return (OX + du * _c - dv * _s, OY + du * _s + dv * _c)


# ---------------- measured lines (grid G) ----------------
# Main block hip roof (fit.py): N slope z = 211.336 + 0.0154u - 1.0622v (151 inliers, 46.7 deg); S slope (E of the link)
# z = -152.557 - 0.0512u + 0.9721v (41, 44.2); W hip z = -114.146 + 1.0383u + 0.0242v (68, 46.1); E hip
# z = 154.662 - 1.0530u - 0.0073v (125, 46.5). Eaves (raw sections, prof.py): N v 186.95, S v 178.9 (E of the link),
# W u 119.85 (W hip plane at z 14.75; massing iteration 2, the residual map put 119.65 0.2 m high), E u 131.55, all at
# z 14.70-14.85. Ridge: raw maxima 18.77-18.95 at v 182.9-183.1 over u 123.6-127.6.
MB = dict(u0=119.85, u1=131.55, v0=178.90, v1=186.95, ze=14.75, zr=18.85, vr=182.95)
MB["ur0"] = MB["u0"] + (MB["zr"] - MB["ze"]) / 1.035      # 123.81 (W hip slope 1.035)
MB["ur1"] = MB["u1"] - (MB["zr"] - MB["ze"]) / 1.053      # 127.66 (E hip slope 1.053)
# Walls: the N wall has 80 returns under the eave at v 186.68-186.92 (median 186.77, z 10.3-13.6), a 0.2 m overhang.
# The other walls are set 0.25 m in from their eaves (Street View: tight boxed eaves).
MBW = dict(u0=120.10, u1=131.30, v0=179.15, v1=186.77)
# Link cross roof (hipped, ridge N-S): ridge 18.30 (raw 18.0-18.4) at u 124.9 from the S hip apex v 179.6 N into the
# main roof; S hip plane z = -163.390 - 0.0148u + 1.0210v (13 inliers W of the wing ridge, mad 0.028) puts the S eave at
# v 176.25 (z 14.75; iteration 2, was 175.8); E slope z = 137.927 - 0.9839u (34). Eaves W u 121.0 / E u 128.6 at
# z 14.75 (sections v 176-179; side slopes 0.9).
LK = dict(u0=121.00, u1=128.60, v0=176.25, ze=14.75, ur=124.90, zr=18.30, vr0=179.60, vn=182.50)
# Shed dormer on the link's W slope (iteration 2, from the residual map): top plane z = -11.848 + 0.2342u (19 inliers,
# mad 0.014, z 16.84-17.13 over u 122.36-123.35, v 178.78-180.60); face u 122.05 (drop to 15.5 at u 121.9); v 178.35-180.7
# (N of 180.8 the returns follow the main W hip).
LD = dict(u0=122.05, u1=124.20, v0=178.35, v1=180.70)
# S wing steep gable (ridge N-S): W plane z = -110.169 + 1.0003u + 0.0083v (54 inliers, 45.0 deg), E plane
# z = 149.440 - 1.0492u - 0.0119v (66, 46.4); ridge (intersection, raw 16.16-16.30) u 124.95, z 16.25. Eaves (raw):
# W u 121.2 z 12.5-12.6, E u 128.7 z 12.4-12.5 (one-storey eaves). S gable end: the ridge holds 16.2 to v 170.0, last
# returns v 169.8; OSM S wall v 170.9 (-0.5 m shift) -> wall v 170.20, rake v 169.95.
WG = dict(u0=121.20, u1=128.70, ze=12.50, ur=124.95, zr=16.25, v0=169.95, vn=178.00)
WGW = dict(u0=121.45, u1=128.45, v0=170.20, v1=MBW["v0"] + 0.05)
# W shed dormer on the wing (fit.py: z = -12.822 + 0.2022u + 0.0147v, 54 inliers, 11.5 deg, z 14.25-14.72): from the
# face u 121.35 (z 14.25) up to the steep W slope at u ~123.4 (z 14.7); v 172.8-176.3 (runs into the link's S eave).
WD = dict(u0=121.35, u1=124.20, v0=172.80, v1=176.30, z0=14.25, slope=0.209)
# E box dormer on the wing over the garage (review: Street View shows a flat-topped box dormer with a dark cap and a
# pair of tall sashes; 39 raw returns level at 14.38-14.55 over v 173.4-174.7): face u 128.2, cheeks v 172.85 / 174.75,
# flat top z 14.50. (vc / zc / zp kept for the facade pass: window centre and the old cheek height.)
ED = dict(u0=125.90, u1=128.20, v0=172.85, v1=174.75, vc=173.80, zc=14.15, zp=14.60, zt=14.50)
# N shed dormer on the main N slope (fit: z = 63.323 + 0.0065u - 0.2532v, 64 inliers, mad 0.012, 14.2 deg): u 123.95-127.05
# (inliers), face v ~186.2 (z 16.99), dies into the N slope at v 184.3 (z 17.48).
ND = dict(u0=123.85, u1=127.15, v0=184.00, v1=186.20)
# Box dormer on the E hip (review: flat-topped box with a dark flared cap, Street View from both panos; raw returns
# level at 16.93-17.11 over u 129.3-130.4, v 182.5-183.5); face u 130.6 (drops to 15.6 at u 130.8); cheeks v 182.0 /
# 183.7; flat top z 17.00.
HD = dict(u0=128.60, u1=130.60, v0=182.00, v1=183.70, vc=182.85, zc=16.60, zp=17.05, zt=17.00)
# Front porch roof (shed falling E, iron posts): raw z 12.36 (u 129.0) to 11.88 (u 130.5) over v 175.5-178.6.
PO = dict(u0=WGW["u1"], u1=130.95, v0=175.55, v1=MBW["v0"] + 0.05, z_in=12.42, z_out=11.90)
# W addition (one storey, near-flat roof falling W): raw z 12.11 (u 121.0) to 11.60 (u 118.4) over v 171.9-179.2.
WA = dict(u0=118.35, u1=WGW["u0"] + 0.05, v0=171.90, v1=MBW["v0"] + 0.05, z_in=12.12, z_out=11.62)
# Chimneys: W exterior stack from grade, cap returns 19.5-19.69 (flue 19.88) over u 119.51-120.43, v 182.32-183.58;
# ridge stack (white, TV antenna; the antenna's 1 m crossbar is the line of returns at 21.4) cap returns 19.47-19.66
# over u 126.96-127.95, v 183.35-184.40.
CW = dict(u0=119.45, u1=120.45, v0=182.30, v1=183.60, z1=19.55)
CR = dict(u0=126.95, u1=127.95, v0=183.35, v1=184.40, z0=17.20, z1=19.50)

# Not modelled: the walled garden terrace W of the W addition (curved parapet, z 13-14; not a building), the TV
# antenna, the trees (front-lawn tree E, back-yard trees W/SW/NW crowns to z 21-35).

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
    "MAT_PaintedMasonry": ((0.84, 0.83, 0.79, 1), 0.85, 0.0),    # white-painted brick (Street View Sep 2023), all walls
                                                                  # and both chimneys; shared name, colour per hero
    "MAT_RoofShingleBrown": ((0.36, 0.27, 0.22, 1), 0.85, 0.0),  # weathered brown-grey shingle on every pitched roof
                                                                  # (Street View; Google 3D reads grey-brown); shared name
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.6, 0.0),           # fascias and soffits (shared)
    "MAT_MetalRoof": ((0.46, 0.43, 0.38, 1), 0.6, 0.3),           # porch roof: light standing-seam metal (Street View)
    "MAT_RoofMembraneDark": ((0.17, 0.17, 0.18, 1), 0.85, 0.0),   # W addition's near-flat roof (Google 3D: dark)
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


def add_shed_box(name, u0, u1, v0, v1, z0, z_u0, z_u1, mats, top_mat=0):
    """box whose top slopes along u: z_u0 at u0, z_u1 at u1."""
    verts = [(*G(u, v), z0) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    verts += [(*G(u0, v0), z_u0), (*G(u1, v0), z_u1), (*G(u1, v1), z_u1), (*G(u0, v1), z_u0)]
    return add_mesh(name, verts, BOX_FACES, mats, [0, top_mat, 0, 0, 0, 0])


def add_extrude(name, poly, a0, a1, axis, mats, cap_mat=0, side_mats=None):
    """prism: closed polygon `poly` of (s, z) in the plane across `axis`, extruded along it from a0 to a1.
    axis 'u': s = v, extruded along u.  axis 'v': s = u, extruded along v."""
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


FASCIA = 0.18       # eave edge thickness (fascia + boxed soffit); soffit faces are white
ROOF_MATS = ("MAT_RoofShingleBrown", "MAT_TrimWhite")


def add_roof(name, ring, tops, top_faces, mats=ROOF_MATS):
    """roof solid: `ring` = eave outline [(u, v, z)], extruded down FASCIA for the fascia, flat soffit underneath;
    `tops` = apex points (u, v, z); top_faces = loops over indices where 0..n-1 are the eave-ring points and n.. the
    apex points."""
    n = len(ring)
    verts = [(*G(u, v), z) for u, v, z in ring]
    verts += [(*G(u, v), z) for u, v, z in tops]
    nb = len(verts)
    verts += [(*G(u, v), z - FASCIA) for u, v, z in ring]
    faces, fm = [], []
    for f in top_faces:
        faces.append(f)
        fm.append(0)
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, nb + k2, nb + k])
        fm.append(1)
    faces.append([nb + k for k in range(n)][::-1])
    fm.append(1)
    return add_mesh(name, verts, faces, list(mats), fm)


z_ground = min(ground_min(rect(MBW["u0"], MBW["u1"], MBW["v0"], MBW["v1"])),
               ground_min(rect(WGW["u0"], WGW["u1"], WGW["v0"], WGW["v1"])),
               ground_min(rect(WA["u0"], WA["u1"], WA["v0"], WA["v1"])))
z_base = z_ground - 0.5

# --- main block: painted-brick walls up to the soffit, hipped roof
M = MB
add_box("M_Main_Walls", MBW["u0"], MBW["u1"], MBW["v0"], MBW["v1"], z_base, M["ze"] - FASCIA + 0.02,
        ["MAT_PaintedMasonry"])
ze = M["ze"]
add_roof("M_Main_Roof",
         [(M["u0"], M["v0"], ze), (M["u1"], M["v0"], ze), (M["u1"], M["v1"], ze), (M["u0"], M["v1"], ze)],
         [(M["ur0"], M["vr"], M["zr"]), (M["ur1"], M["vr"], M["zr"])],
         [[0, 1, 5, 4],          # S slope
          [1, 2, 5],             # E hip
          [2, 3, 4, 5],          # N slope
          [3, 0, 4]])            # W hip

# --- link: two storeys between the wing and the main block, under the hipped cross roof
L = LK
add_box("M_Link_Walls", WGW["u0"], WGW["u1"], L["v0"] + 0.25, MBW["v0"] + 0.05, z_base, L["ze"] - FASCIA + 0.02,
        ["MAT_PaintedMasonry"])
add_roof("M_Link_Roof",
         [(L["u0"], L["v0"], L["ze"]), (L["u1"], L["v0"], L["ze"]), (L["u1"], L["vn"], L["ze"]),
          (L["u0"], L["vn"], L["ze"])],
         [(L["ur"], L["vr0"], L["zr"]), (L["ur"], L["vn"], L["zr"])],
         [[0, 1, 4],             # S hip
          [1, 2, 5, 4],          # E slope
          [2, 3, 5],             # N closing face (inside the main roof)
          [3, 0, 4, 5]])         # W slope

# --- S wing: one-storey walls, steep gable roof (S gable end, rake 0.25 m); N end buried in the link roof.
# The E eave overhang stops at the porch canopy's S edge (PO v0 175.55, review): N of it the canopy meets the wall
# above the wing eave, so the roof there ends flush with the E wall (u 128.45) under the canopy.
W = WG
add_box("M_Wing_Walls", WGW["u0"], WGW["u1"], WGW["v0"], WGW["v1"], z_base, W["ze"] - FASCIA + 0.02,
        ["MAT_PaintedMasonry"])
zs = W["ze"] - FASCIA
V_EAVE_END = 175.55
add_extrude("M_Wing_Roof",
            [(W["u0"], zs), (W["u1"], zs), (W["u1"], W["ze"]), (W["ur"], W["zr"]), (W["u0"], W["ze"])],
            W["v0"], V_EAVE_END, "v", list(ROOF_MATS) + ["MAT_PaintedMasonry"], cap_mat=2,
            side_mats=[1, 1, 0, 0, 1])
_ue = WGW["u1"]
_ze = W["ze"] + (W["u1"] - _ue) * (W["zr"] - W["ze"]) / (W["u1"] - W["ur"])     # E slope at the wall line
add_extrude("M_Wing_RoofN",
            [(W["u0"], zs), (_ue, zs), (_ue, _ze), (W["ur"], W["zr"]), (W["u0"], W["ze"])],
            V_EAVE_END, W["vn"], "v", list(ROOF_MATS) + ["MAT_PaintedMasonry"], cap_mat=2,
            side_mats=[1, 1, 0, 0, 1])

# --- W shed dormer on the wing (face u 121.35; roof falls W at 11.5 deg; back end buried in the steep W slope)
D = WD
add_extrude("M_Wing_DormerW",
            [(D["u0"], 12.30), (D["u1"], 12.30), (D["u1"], D["z0"] + D["slope"] * (D["u1"] - D["u0"])), (D["u0"], D["z0"])],
            D["v0"], D["v1"], "v", ["MAT_PaintedMasonry", "MAT_RoofShingleBrown"], cap_mat=0, side_mats=[0, 0, 1, 0])

# --- shed dormer on the link's W slope (face u 122.05; fitted top plane, back end buried in the link's W slope)
D = LD
zl = lambda u: -11.848 + 0.2342 * u
add_extrude("M_Link_DormerW",
            [(D["u0"], 15.50), (D["u1"], 15.50), (D["u1"], zl(D["u1"])), (D["u0"], zl(D["u0"]))],
            D["v0"], D["v1"], "v", ["MAT_PaintedMasonry", "MAT_RoofShingleBrown"], cap_mat=0, side_mats=[0, 0, 1, 0])

# --- E box dormer on the wing over the garage (window pair faces E; flat top, the facade pass adds the dark cap)
D = ED
add_extrude("M_Wing_DormerE",
            [(D["v0"], 12.90), (D["v1"], 12.90), (D["v1"], D["zt"]), (D["v0"], D["zt"])],
            D["u0"], D["u1"], "u", ["MAT_PaintedMasonry", "MAT_RoofMembraneDark"], cap_mat=0, side_mats=[0, 0, 1, 0])

# --- N shed dormer on the main roof (face v 186.2; roof plane fitted, back end buried in the N slope)
D = ND
zd = lambda v: 64.139 - 0.2532 * v          # fitted plane at u ~125.5
add_extrude("M_Main_DormerN",
            [(D["v0"], 15.40), (D["v1"], 15.40), (D["v1"], zd(D["v1"])), (D["v0"], zd(D["v0"]))],
            D["u0"], D["u1"], "u", ["MAT_PaintedMasonry", "MAT_RoofShingleBrown"], cap_mat=0, side_mats=[0, 0, 1, 0])

# --- box dormer on the E hip (face u 130.6; flat top, the facade pass adds the dark flared cap)
D = HD
add_extrude("M_Main_DormerE",
            [(D["v0"], 15.50), (D["v1"], 15.50), (D["v1"], D["zt"]), (D["v0"], D["zt"])],
            D["u0"], D["u1"], "u", ["MAT_PaintedMasonry", "MAT_RoofMembraneDark"], cap_mat=0, side_mats=[0, 0, 1, 0])

# --- chimneys
add_box("M_Chimney_W", CW["u0"], CW["u1"], CW["v0"], CW["v1"], z_base, CW["z1"], ["MAT_PaintedMasonry"])
add_box("M_Chimney_Ridge", CR["u0"], CR["u1"], CR["v0"], CR["v1"], CR["z0"], CR["z1"], ["MAT_PaintedMasonry"])

# --- front porch (shed roof falling E; closed volume for the massing / shadow, the facade pass opens it on posts)
add_shed_box("M_Porch", PO["u0"], PO["u1"], PO["v0"], PO["v1"], z_base, PO["z_in"], PO["z_out"],
             ["MAT_PaintedMasonry", "MAT_MetalRoof"], top_mat=1)

# --- W addition (one storey, near-flat roof falling W)
add_shed_box("M_WestAddition", WA["u0"], WA["u1"], WA["v0"], WA["v1"], z_base, WA["z_out"], WA["z_in"],
             ["MAT_PaintedMasonry", "MAT_RoofMembraneDark"], top_mat=1)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "base", round(z_base, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
