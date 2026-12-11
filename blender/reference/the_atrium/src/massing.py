# The Atrium (Atrium Condominium, 307 S Dithridge St / OSM way/855155659) massing for CMU Sim.
# Re-runnable; rebuilds THE_ATRIUM > THE_ATRIUM_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/the_atrium.blend \
#       --python blender/reference/the_atrium/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/the_atrium/ref.json with
# src/fit.py (edge extremes per 1 m slice), src/zstat.py (z percentiles in a box), src/sec.py (sections) and
# src/grid.py (coded height grids); see NOTES.md. Not CMU (private condominium; cmu:false).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.5 deg (CCW) from world (the Oakland / Fifth Ave grid):
#       u = x cos + y sin, v = -x sin + y cos;  x = u cos - v sin, y = u sin + v cos.
#       u runs east (Filmore St / Winthrop St direction), v north. Lidar edges fit 5.4-5.6 deg (E face p10-p90 0.2 m).
#   W face = S Dithridge St, S face = Filmore St, N face = Winthrop St, E face = service drive / parking.
# Building: 8 storeys (OSM building:levels 8; Street View: tall ground floor + 7 residential floors), red-orange
#   brick, projecting balcony stacks on every face and recessed balconies, flat white roof with a raised central
#   "atrium" roof: a hipped curb carrying three gable (A-frame) glazed ridges over the central atrium.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "the_atrium", "THE_ATRIUM", "THE_ATRIUM_MASSING"

TH = 5.5
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof outline = parapet outer edge (fit.py, points z 33.9-36, per-1 m slice extremes, p50 [p10..p90]):
#   S face (Filmore)      v 64.28 [64.18..64.37]
#   N face (Winthrop)     v 110.17 [110.09..110.23]
#   E face                u -343.62 [-343.80..-343.51]
#   W face, S wing        u -400.32 [-400.40..-400.21];  N wing u -400.15 [-400.27..-399.93]  -> -400.25
#   W entrance recess     face u -396.60 [-396.73..-396.50], v 75.78 [75.77..75.82] .. 98.67 [98.63..98.78]
# Points at z 25-33 reach 0.7 m further out (W -401.0, S 63.5, N 111.0): projecting balcony stacks (rail tops
#   13.8/16.6/19.5/22.3/25.1/28.0/30.9 -> 2.85 m floors). Not in the massing; facade pass (NOTES.md).
# OSM outline (u -400.5..-341.0, v 66.1..112.0) sits ~2 m north and its E edge ~2.6 m east of the lidar.
S_V, N_V, E_U, W_U = 64.28, 110.17, -343.62, -400.25
REC_U, REC_V0, REC_V1 = -396.60, 75.80, 98.65
U_RING = [(W_U, S_V), (E_U, S_V), (E_U, N_V), (W_U, N_V), (W_U, REC_V1), (REC_U, REC_V1), (REC_U, REC_V0),
          (W_U, REC_V0)]

# Roof (sec.py / zstat.py): membrane p50 33.58-33.76 (drains), parapet ring top 34.45-34.65, ring ~0.35 m wide.
Z_ROOF = 33.65
Z_PARAPET, PARAPET_W = 34.55, 0.35

# Atrium roof (sections at v 90 and u -381.5): a hipped curb rising 1.35 m over ~3 m from the membrane
#   base u -388.3 / -352.3, v 72.4 / 101.3  ->  top u -385.3 / -355.3, v 75.3 / 98.5, top 35.0 at the edges
#   rising to 35.3 along u -370 (a shallow drainage crown, N-S ridge).
CURB_BASE = (-388.30, -352.30, 72.40, 101.30)
CURB_TOP = (-385.30, -355.30, 75.30, 98.50)
Z_CURB_EDGE, Z_CURB_CROWN, U_CROWN = 35.02, 35.28, -370.30
# Three gable (A-frame) glazed ridges along u on the curb (sec.py v slices, z > 35.45):
#   u -381.1 [-381.2..-381.0] .. -357.8 [-358.1..-357.6]; ridges at v 81.1 / 87.0 / 93.05 (p50 36.28 / 36.23 /
#   36.25), eaves at ridge +-2.4 m (35.5). Row 1 runs into the penthouse N wall (u -372.2..-365.8).
SKY_U0, SKY_U1 = -381.10, -357.80
SKY_V = (81.10, 87.00, 93.05)
SKY_HW, Z_SKY_EAVE, Z_SKY_RIDGE = 2.40, 35.48, 36.25

# Rooftop (fit.py z > 36.6 edges, zstat.py tops):
#   Elevator penthouse (brick): u -372.22 [-372.32..-372.17] .. -365.82 [-365.94..-365.78],
#     v 72.90 [72.86..72.95] .. 81.52 [81.49..81.58]; top p50 40.32 (coping p95 40.58, max 40.9).
#   S annex to the penthouse: u -377.52 .. -372.22, v 70.56 .. 75.73, top p50 37.23 (a ~0.5 m line at z 38.0
#     runs along v 71.5-72.2 from u -379.5 to -357.5: a duct or screen, not modelled).
#   Stair bulkhead SE of the penthouse: u -366.2 .. -361.4, v 69.8 .. 71.0 top 39.0 (p50 38.92, max 39.10);
#     its lower N part v 71.0 .. 72.9 top 38.05.
#   Box on the N slope of the curb: u -373.6 .. -367.9, v 99.0 .. 101.8, top p50 37.33.
PH = (-372.22, -365.82, 72.90, 81.52, 40.32)
BOXES = [  # (name, u0, u1, v0, v1, top, wall material)
    ("M_PenthouseS", -377.52, -372.22, 70.56, 75.73, 37.23, "MAT_BrickRed"),
    # review defect 6: the SE item is a grey mechanical unit with two round fans (satellite top-down), not brick
    ("M_StairSE", -366.20, -361.40, 69.80, 71.00, 39.00, "MAT_MetalPanel"),
    ("M_StairSE_N", -366.20, -361.40, 71.00, 72.90, 38.05, "MAT_MetalPanel"),
    ("M_CurbBoxN", -373.60, -367.90, 99.00, 101.80, 37.33, "MAT_MetalPanel"),
]

# East one-storey wing (grid.py base 9: flat top p50 10.59, p5-p95 10.49-10.84; ground ~7.3 -> one storey):
#   against the E face from v 64.23 (S end) to 110.6 (N end, p10 110.45); out to u -340.46 [-340.57..-340.40]
#   for v < 100.9, then u -336.6 [-336.9..-336.4] for v 100.9 [100.89..101.07] .. 110.6.
#   Imagery: a long narrow light-grey roof against the E wall, brick base (Street View Nov 2020 from Filmore St).
#   Not in OSM: modelled as part of the hero.
E_WING = [(E_U, 64.23), (-340.46, 64.23), (-340.46, 100.90), (-336.60, 100.90), (-336.60, 110.60), (E_U, 110.60)]
Z_E_WING = 10.60

# W entrance (S Dithridge St; Street View Nov 2024): the court in the W recess is open to the sky (DSM 7.4-7.6 at
#   u -399..-397), fronted at the street line by a brick band carrying "ATRIUM" lettering and the 307 number on
#   brick piers (DSM 10.4-10.7 in the u -400 cells for v 77-93, none at u -401). Drive-in to the garage on the S
#   half, pedestrian loggia with planters on the N half, centre pier near v 86 (Street View bearing).
#   Massing: lintel u -400.25..-399.35, z 9.60..10.60 across the recess, piers at both ends and the centre.
ENTRY = (-400.25, -399.35, 9.60, 10.60)
ENTRY_PIERS = [(REC_V0, REC_V0 + 0.80), (85.60, 86.40), (REC_V1 - 0.80, REC_V1)]

# Not modelled (NOTES.md): balcony stacks (all faces, 0.7 m), street trees along S Dithridge (z 12-15.4,
#   u -406..-402) and Winthrop / Filmore, the duct line at z 38 on the roof, parked cars.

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),        # orange-red brick, all faces (Street View, shared)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.85, 0.0),   # white membrane roof + curb (imagery, shared)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),      # rooftop box (shared)
    "MAT_AtriumGlass": ((0.10, 0.14, 0.18, 1), 0.1, 0.0),     # A-frame atrium glazing (dark blue-grey in imagery)
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),  # E wing low roof (light-grey, shared)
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


def prism(name, ring_uv, z0, z1, wall, top, bottom=None):
    """closed vertical prism over a (possibly concave) CCW ring in grid G; slots: 0 walls, 1 top, 2 bottom."""
    n = len(ring_uv)
    verts = [(*G(u, v), z0) for u, v in ring_uv] + [(*G(u, v), z1) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_MetalPanel", roof=None):
    return prism(name, rect(u0, u1, v0, v1), z0, z1, wall, roof or wall)


def inset(ring, d):
    """offset a CCW orthogonal ring inward by d (edge lines shifted left of travel, re-intersected)."""
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L          # left normal = inward for CCW
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


def ring_wall(name, outer, d, z0, z1, mat):
    """closed parapet ring: outer ring, inward offset by d, from z0 to z1."""
    inner = inset(outer, d)
    n = len(outer)
    V = ([(*G(u, v), z0) for u, v in outer] + [(*G(u, v), z1) for u, v in outer] +
         [(*G(u, v), z0) for u, v in inner] + [(*G(u, v), z1) for u, v in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])      # outer face
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])      # inner face
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])      # top
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])      # bottom
    return add_mesh(name, V, F, [mat])


def curb(name, base, top, z0, z_edge, z_crown, u_crown, mat):
    """hipped curb: base rectangle at z0, sloped sides up to the top rectangle at z_edge, whose top face rises
    to a N-S crown line at u_crown (z_crown). Closed."""
    bu0, bu1, bv0, bv1 = base
    tu0, tu1, tv0, tv1 = top
    V = [(bu0, bv0, z0), (bu1, bv0, z0), (bu1, bv1, z0), (bu0, bv1, z0),            # 0-3 base
         (tu0, tv0, z_edge), (tu1, tv0, z_edge), (tu1, tv1, z_edge), (tu0, tv1, z_edge),  # 4-7 top edge
         (u_crown, tv0, z_crown), (u_crown, tv1, z_crown)]                            # 8-9 crown
    F = [[3, 2, 1, 0],                       # bottom
         [0, 1, 5], [0, 5, 8], [0, 8, 4], [1, 2, 6, 5],                             # S (fanned: crown), E
         [2, 3, 7], [2, 7, 9], [2, 9, 6], [3, 0, 4, 7],                             # N (fanned), W
         [4, 8, 9, 7], [8, 5, 6, 9]]         # top, two planes meeting at the crown
    return add_mesh(name, [(*G(u, v), z) for u, v, z in V], F, [mat])


def gable_ridge(name, u0, u1, vc, hw, z0, z_eave, z_ridge, mat):
    """A-frame glazed ridge along u: pentagon profile (v, z) extruded from u0 to u1. Closed."""
    prof = [(vc - hw, z0), (vc + hw, z0), (vc + hw, z_eave), (vc, z_ridge), (vc - hw, z_eave)]
    n = len(prof)
    V = [(*G(u0, v), z) for v, z in prof] + [(*G(u1, v), z) for v, z in prof]
    F = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        F.append([i, j, n + j, n + i])
    return add_mesh(name, V, F, [mat])


# ---- main block ----
z_ground = ground_min([G(u, v) for u, v in U_RING]) - 1.0
prism("M_Main", U_RING, z_ground, Z_ROOF, "MAT_BrickRed", "MAT_RoofMembrane")
ring_wall("M_Parapet", U_RING, PARAPET_W, Z_ROOF - 0.10, Z_PARAPET, "MAT_BrickRed")

# ---- atrium roof ----
curb("M_AtriumCurb", CURB_BASE, CURB_TOP, Z_ROOF - 0.10, Z_CURB_EDGE, Z_CURB_CROWN, U_CROWN, "MAT_RoofMembrane")
for k, vc in enumerate(SKY_V):
    gable_ridge(f"M_AtriumRidge{k + 1}", SKY_U0, SKY_U1, vc, SKY_HW, Z_CURB_EDGE - 0.10, Z_SKY_EAVE, Z_SKY_RIDGE,
                "MAT_AtriumGlass")

# ---- rooftop ----
pu0, pu1, pv0, pv1, pz = PH
box("M_Penthouse", pu0, pu1, pv0, pv1, Z_ROOF - 0.10, pz, "MAT_BrickRed", "MAT_RoofMembrane")
for nm, u0, u1, v0, v1, zt, mat in BOXES:
    box(nm, u0, u1, v0, v1, Z_ROOF - 0.10, zt, mat, "MAT_RoofMembrane" if mat == "MAT_BrickRed" else mat)

# ---- east one-storey wing ----
z_e_ground = ground_min([G(u, v) for u, v in E_WING]) - 1.0
prism("M_EastWing", E_WING, z_e_ground, Z_E_WING, "MAT_BrickRed", "MAT_RoofMembraneDark")

# ---- W entrance band ----
eu0, eu1, ez0, ez1 = ENTRY
box("M_EntryLintel", eu0, eu1, REC_V0, REC_V1, ez0, ez1, "MAT_BrickRed", "MAT_BrickRed")
for k, (v0, v1) in enumerate(ENTRY_PIERS):
    box(f"M_EntryPier{k}", eu0, eu1, v0, v1, z_ground, ez0 + 0.05, "MAT_BrickRed", "MAT_BrickRed")

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "Z_E_GROUND", round(z_e_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
