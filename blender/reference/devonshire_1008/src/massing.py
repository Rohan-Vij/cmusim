# 1008 Devonshire Road (CMU-owned house, 1960, brick; OSM way/544174649) massing for CMU Sim.
# Re-runnable; rebuilds DEVONSHIRE_1008 > DEVONSHIRE_1008_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1008.blend \
#       --python blender/reference/devonshire_1008/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devonshire_1008/ref.json with
# src/fit.py (roof planes and edge percentiles), src/walls.py (wall returns) and src/grid.py (z maps); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +0.9 deg (CCW) about O = (124, 215) so that u ~ x and v ~ y near the house:
#       u = (x-124) cos + (y-215) sin + 124,  v = -(x-124) sin + (y-215) cos + 215.
#       All four fitted roof planes ascend within 0.6 deg of the grid axes at 0.9 deg (fit.py).
#   +u = east (toward Devonshire Rd; the front faces +u), +v = north (toward 1004 Devonshire).
# Building (Street View Sep 2023 from Devonshire Rd, head-on and from the NE): a 1960 modernist two-storey house.
#   S part: a street-facing gable (ridge E-W, 28 deg), orange-red brick to the 2nd-floor window heads, rust-brown
#           vertical wood boards in the gable; exterior brick chimney on the S wall near the front.
#   N part: a wood-clad block under a shed roof rising N (19.5 deg) to a high N wall; it meets the gable's N slope in
#           a valley. A sloped (parallelogram) clerestory window under the roof edge on the front; the garage door
#           sits in its brick base below grade level (the driveway drops to it from the NE).
#   Entry: a projecting brick vestibule / porch with a low shingle roof and a wood fascia in front of the red door,
#          reached by steps with black iron rails.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devonshire_1008", "DEVONSHIRE_1008", "DEVONSHIRE_1008_MASSING"

TH = 0.9
OX, OY = 124.0, 215.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    du, dv = u - OX, v - OY
    return (OX + du * _c - dv * _s, OY + du * _s + dv * _c)


# ---------------- measured lines (grid G) ----------------
# Roof planes (fit.py, robust LSQ, tol 0.10; inliers / median |res|):
#   gable S   z = -96.476 - 0.0031u + 0.5361v   (284, 0.018)  28.2 deg
#   gable N   z = 133.155 + 0.0016u - 0.5434v   (314, 0.015)  28.5 deg
#   shed N    z = -61.928 + 0.0035u + 0.3551v   (283, 0.019)  19.5 deg, rising N
#   porch     z = 56.496 - 0.3078u - 0.0181v    (61, 0.031)   17 deg, falling E
# Ridge (S x N) v 213.25 z 17.48; valley (N x shed) v 216.88 z 15.51. Edges (p0.5 / p99.5 of the inliers): all three
# main planes run u 118.30 .. 127.56; S eave v 209.09 (z 15.26); shed top edge v 220.55 (z 16.80, it stops dead there:
# no N slope, and wall returns at v 220.37-220.77 down to z 11.9 sit right under it, so the N wall is flush).
U_RW, U_RE = 118.30, 127.56     # rake (gable / shed end) lines, W rear and E front
V_EAVE_S, V_RIDGE, V_VALLEY, V_TOP_N = 209.09, 213.25, 216.88, 220.55
# The u terms (< 0.004 m/m, i.e. < 2 cm over the house) are evaluated at the house centre u 123, so the planes stay
# exactly level along u (clean ridge / valley lines) and match the fits there.
_uc = 123.0
zS = lambda v: -96.476 - 0.0031 * _uc + 0.5361 * v
zN = lambda v: 133.155 + 0.0016 * _uc - 0.5434 * v
zSH = lambda v: -61.928 + 0.0035 * _uc + 0.3551 * v
Z_EAVE_S = zS(V_EAVE_S)          # 15.26
Z_RIDGE = zS(V_RIDGE)            # 17.48
Z_VALLEY = zN(V_VALLEY)          # 15.51
Z_TOP_N = zSH(V_TOP_N)           # 16.80
# Walls. The rear (W) and S walls are hidden by shrubs and trees; the S wall takes v 209.35 (0.26 m eave overhang),
# which also puts the exterior chimney (lidar v 208.75-209.55) 0.6 m proud of it; the gable ends take a 0.15 m rake
# overhang (Street View head-on: thin rake boards). The N wall is flush with the shed edge (v 220.50).
MAIN = dict(u0=118.45, u1=127.40, v0=209.35, v1=220.50)
# Exterior S chimney: 13 returns u 125.02-126.11, v 208.75-209.55, z 17.28-17.49 (p50 17.45); brick stack from grade
# on the S wall, 1.5 m behind the front (Street View: left of the front gable, top well above the S eave).
CHIM = dict(u0=124.98, u1=126.15, v0=208.72, v1=MAIN["v0"] + 0.10, z1=17.45)
# Entry vestibule / porch: roof plane above; edges u 127.54 (into the wall) .. 129.93, v 213.26 .. 217.14
# (p0.5 / p99.5). Brick piers / side walls 0.15 m in from the roof edges (Street View: brick both sides, a wood fascia
# band under the shingle roof, red door recessed in between).
PORCH_R = dict(u0=MAIN["u1"] - 0.05, u1=129.93, v0=213.26, v1=217.14)
PORCH_W = dict(u0=MAIN["u1"] - 0.10, u1=129.75, v0=213.42, v1=216.98)
zP = lambda u: 56.496 - 0.3078 * u - 0.0181 * 215.2

# Not modelled here (NOTES.md): the window and door openings, the wood fascia and rake boards, the sloped clerestory,
# the garage door, the front steps and iron rails, the low stone wall along the driveway, the tall clipped hedge at the
# NE corner (lidar z ~11.3 at u 126.5-128, v 220.3-221.7) and the trees (a big conifer SE of the house, crowns to
# z 25 over the S yard; a tree over the NW corner to z 24).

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
    "MAT_Brick": ((0.46, 0.20, 0.14, 1), 0.9, 0.0),             # orange-red brick (Street View Sep 2023): ground
                                                                 # floor, S part to the 2nd-floor heads, chimney, porch
    "MAT_WoodRedBrown": ((0.36, 0.17, 0.10, 1), 0.8, 0.0),      # rust-brown vertical wood boards: the front gable,
                                                                 # the whole N block above the garage (shared name)
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),       # dark grey asphalt shingle; shared name + colour
                                                                 # with the other house heroes
    "MAT_TrimDark": ((0.12, 0.10, 0.09, 1), 0.8, 0.0),           # dark soffits / fascias (shared name / value)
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
z_ground = ground_min(rect(M["u0"], M["u1"], M["v0"], M["v1"]))
z_base = z_ground - 0.5                       # the driveway drops to ~7.6 at the garage door (NE): base under it

# --- main walls: one brick box up to the S eave level (the facade pass splits brick / wood by elevation)
add_box("M_Main_Walls", M["u0"], M["u1"], M["v0"], M["v1"], z_base, Z_EAVE_S, ["MAT_Brick"])

# --- S gable roof: prism along u from the rear rake to the front rake; flat underside at the S eave level.
#     Its N slope runs down to the valley line (z 15.51, still above the eave plane), closed vertically there.
#     Caps (the gable triangles, 0.15 m proud of the walls) are wood boards.
add_extrude("M_Gable_Roof", [(V_EAVE_S, Z_EAVE_S), (V_RIDGE, Z_RIDGE), (V_VALLEY, Z_VALLEY), (V_VALLEY, Z_EAVE_S)],
            U_RW, U_RE, "u", ["MAT_RoofShingle", "MAT_WoodRedBrown", "MAT_TrimDark"], cap_mat=1,
            side_mats=[0, 0, 1, 2])

# --- N block above the eave plane: wood-clad walls rising with the shed roof to the high N wall (tops 0.15 m under
#     the roof plane so the roof slab carries the surface), then the shed roof slab (0.20 m) to the rake lines.
add_extrude("M_North_Upper", [(V_VALLEY, Z_EAVE_S), (M["v1"], Z_EAVE_S), (M["v1"], zSH(M["v1"]) - 0.15),
                              (V_VALLEY, zSH(V_VALLEY) - 0.15)],
            M["u0"], M["u1"], "u", ["MAT_WoodRedBrown"])
add_extrude("M_Shed_Roof", [(V_VALLEY, zSH(V_VALLEY) - 0.20), (V_TOP_N, zSH(V_TOP_N) - 0.20), (V_TOP_N, zSH(V_TOP_N)),
                            (V_VALLEY, zSH(V_VALLEY))],
            U_RW, U_RE, "u", ["MAT_RoofShingle", "MAT_TrimDark", "MAT_WoodRedBrown"], cap_mat=2,
            side_mats=[1, 2, 0, 1])

# --- exterior S chimney (brick stack from grade)
add_box("M_Chimney_S", CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], z_base, CHIM["z1"], ["MAT_Brick"])

# --- entry vestibule: brick walls with a level top under a HIPPED lean-to roof (review defect 1: Street View head-on
#     and NE show a level eave / constant fascia on all three sides and a shingled N hip facet; the lidar falls
#     0.12-0.25 m toward both side edges within 0.8 m of them and sits on the lean-to plane in the centre band).
#     Front facet = the measured lean-to plane (13.40 at the wall u 127.35, 12.67 at the front edge u 129.93); the
#     eave holds 12.67 along the N and S edges too; hip lines run from the front corners up to the wall at
#     v 214.30 / 216.10. Slab 0.25 m (shingle over a dark fascia).
P_ = PORCH_W
R_ = PORCH_R
Z_PEAVE = zP(R_["u1"])                        # 12.67, level eave on all three sides
Z_PTOP = zP(R_["u0"])                         # 13.40 at the wall
V_PH0, V_PH1 = 214.30, 216.10                 # hip lines meet the wall here
Z_PSOFF = Z_PEAVE - 0.25                      # soffit / slab underside, level (12.42)


def zPH(u, v):
    """hipped vestibule roof surface (grid G); valid inside the roof's plan u 127.35..129.93, v 213.26..217.14"""
    zf = Z_PEAVE + (Z_PTOP - Z_PEAVE) * (R_["u1"] - u) / (R_["u1"] - R_["u0"])
    zs = Z_PEAVE + (Z_PTOP - Z_PEAVE) * (v - R_["v0"]) / (V_PH0 - R_["v0"])
    zn = Z_PEAVE + (Z_PTOP - Z_PEAVE) * (R_["v1"] - v) / (R_["v1"] - V_PH1)
    return max(Z_PEAVE, min(zf, zs, zn, Z_PTOP))


z_porch_ground = ground_min(rect(P_["u0"], P_["u1"], P_["v0"], P_["v1"]), buf=0.5) - 0.5
add_box("M_Porch_Walls", P_["u0"], P_["u1"], P_["v0"], P_["v1"], z_porch_ground, Z_PSOFF - 0.01, ["MAT_Brick"])
_pv = [(*G(u, v), z) for u, v, z in (
    (R_["u0"], R_["v0"], Z_PSOFF), (R_["u1"], R_["v0"], Z_PSOFF), (R_["u1"], R_["v1"], Z_PSOFF), (R_["u0"], R_["v1"], Z_PSOFF),
    (R_["u0"], R_["v0"], Z_PEAVE), (R_["u1"], R_["v0"], Z_PEAVE), (R_["u1"], R_["v1"], Z_PEAVE), (R_["u0"], R_["v1"], Z_PEAVE),
    (R_["u0"], V_PH0, Z_PTOP), (R_["u0"], V_PH1, Z_PTOP))]
add_mesh("M_Porch_Roof", _pv,
         [[0, 3, 2, 1],                    # soffit
          [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6],      # fascia S, E, N
          [5, 6, 9, 8],                    # front facet
          [4, 5, 8], [6, 7, 9],            # S / N hip facets
          [0, 4, 8, 9, 7, 3]],             # back, into the wall
         ["MAT_RoofShingle", "MAT_TrimDark"], [1, 1, 1, 1, 0, 0, 0, 1])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "base", round(z_base, 2), "EAVE_S", round(Z_EAVE_S, 2), "RIDGE",
      round(Z_RIDGE, 2), "VALLEY", round(Z_VALLEY, 2), "TOP_N", round(Z_TOP_N, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
