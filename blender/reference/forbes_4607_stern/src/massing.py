# Joseph Stern Building (Hillel Jewish University Center), 4607 Forbes Avenue (OSM way/172661098, building=civic,
# 3 levels, NOT CMU) massing for CMU Sim.
# Re-runnable; rebuilds FORBES_4607_STERN > FORBES_4607_STERN_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_4607_stern.blend \
#       --python blender/reference/forbes_4607_stern/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json (src/prof.py -> _pts.npy, src/rtu.py rooftop
# clusters; NOTES.md has the tables).
#
# Frame: grid G = the forbes_4611_chipotle / forbes_4609 (Pepper Space) grid, so the shared east party wall is one line:
#   origin O = (-223.20, -49.50), rotated TH = 2.5 deg. u = dx cos + dy sin (+u = east, toward Pepper Space);
#   v = -dx sin + dy cos (+v = north, away from Forbes Ave). Stern lies at u -22.65..-8.04. Heights are absolute Z.
#
# The building (Street View Nov 2024 + Google 3D obliques, 8 headings + top-down):
#   1. Front block, v 0.02..16.70: three tall storeys in buff brick, flat dark roof at 17.0-17.4 (falls north), a low
#      metal-panel front parapet with a railing. The Forbes front has a west part (glass wall behind two round columns,
#      a carved JEWISH UNIVERSITY CENTER band, three upper bays) and an east bay set back 0.6 m: white tube fins and
#      tall glazing, framed by a tall brick pylon (W, projects 0.75 m, top 19.8, its top wall runs back and down
#      diagonally) and a brick pier (E) whose top wall also runs back diagonally. Behind the east bay a narrow light
#      court opens against Pepper Space (no returns above 7.5 between the diagonal wall and the party line).
#   2. Rear block, v 16.70..26.90: one storey lower, roof 15.8-16.1 (falls east), rooftop units, plain rear wall over
#      Union Grill.
#   West: a 0.4-1.1 m slot (no returns) against the Starbucks / Sushi Fuku block's rear wall (craig_428_starbucks and
#   craig_417 heroes); a filler closes it below 16.0. East: Pepper Space (forbes_4609 hero), party line u -8.05.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "forbes_4607_stern", "FORBES_4607_STERN", "FORBES_4607_STERN_MASSING"

OX, OY, TH = -223.20, -49.50, math.radians(2.5)
_c, _s = math.cos(TH), math.sin(TH)


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Front (Forbes), west part: upper-wall returns (Z 12-17.6) start at v 0.01-0.07 (p2/p10); the carved band (top 11.65)
#   returns from v -0.12. Starbucks' front is v -0.11 at its SE corner, so the two read flush.
FRONT_W = 0.02
# East bay front (u -12.30..-8.04): the first returns of every 1 m bin are at v 0.46-0.74 (fin and pier faces).
FRONT_E = 0.60
# West face, front block: roof returns begin at u -22.6..-22.5 (0.1 m bins, v 1..16); the slot to Starbucks / 417 has none.
WEST_F = -22.64
# Rear block west: against craig_417's rear wall (its jog part): 417 line from (-22.34, 18.82) to (-22.65, 26.57); our
#   rear roof returns begin at u -22.45 for v 17.5..26.
WEST_R = -22.44
# East: the party line with Pepper Space (forbes_4609 uses u -8.05 for Stern's wall); 1 cm into Pepper, hidden.
EAST = -8.04
# Step between the blocks: front roof returns (16.9) end at v 16.65-16.75, rear roof (15.9-16.0) from 16.7.
STEP = 16.70
# Rear wall: rear-parapet returns at v 26.5-26.6 (top 16.2-16.36), wall-face returns to v 26.86-26.99.
REAR = 26.90

# Roof planes (iterated lstsq, |res| < 0.15):
#   front block: 1874 returns u -22.2..-9.8, v 1..16.3, med |res| 0.027 m, p95 0.087 m
#   rear block: 1131 returns u -22.2..-8.6, v 17.3..26.3, med |res| 0.025 m, p95 0.090 m
def roof_f(u, v):
    return 17.3825 + 0.0025 * u - 0.0239 * v


def roof_r(u, v):
    return 15.6507 - 0.0194 * u - 0.0004 * v


# Starbucks / craig_417 rear wall in G (from their NOTES world corners): (-23.06, -0.11) .. (-23.83, 17.71), jog
#   (-23.18, 17.73) / (-23.22, 18.78), then (-22.34, 18.82). The slot between that wall and ours has no returns at roof
#   level and only a few wall-face returns down to Z 9.8 (a deep, narrow gap). It does not show from the street (the
#   Starbucks cornice laps over it), so a filler closes it below 16.0, ~1 m under our roof and ~1.9 m under the
#   Starbucks parapet (the scattered slot returns reach 16.3-16.6; the DSM reads the slot cells at 17.8, smear).
def nb_w(v):
    return -23.06 - 0.0432 * (v + 0.11)


FILL_TOP = 16.0

# East bay and light court (0.25 m max-Z map, NOTES.md):
#   - pylon: brick pier u -13.00..-12.30, projects to v -0.75; top 19.80 at the face falling to 19.45 at v 1.6.
#   - its top wall runs back diagonally (centre (-12.6, 1.2) -> (-13.65, 6.4)), ~0.65 m thick, top 19.45 -> 18.70.
#   - fin tops: u -11.90..-10.90 and -10.40..-9.70, v 0.6..2.0, Z 19.10-19.13 (p90).
#   - east pier + diagonal wall: outer face (-8.04, 1.0) -> (-9.10, 7.0), inner face (-8.80, 1.0) -> (-9.90, 7.0); top
#     18.10 at the street end falling to 17.50 at v 7.0.
#   - light court: u (diagonal / -9.10)..EAST, v 1.0..12.15. Returns only at 7.4-7.5 (u -8.5..-8.25, v 3..6) and on its
#     west face (u -9.1..-9.3, Z 9.5-15) and north face (v 12.2-12.5, Z 9-18). Floor modelled at 7.50.
#   - court north parapet: u -9.60..EAST, v 12.15..12.55, top 18.00 (returns 17.9-18.1).
COURT_FLOOR = 7.50
COURT_N = 12.15
PYLON = (-13.00, -12.30, -0.75, 1.60, 19.80, 19.45)

# Rooftop objects (src/rtu.py clusters, residual > 0.3 m; u0, u1, v0, v1, top Z = cluster p90):
RTUS = [
    ("M_RTU_F1", -20.90, -17.40, 6.30, 8.10, 19.30),    # n 150, big unit on the front roof
    ("M_RTU_F2", -12.90, -10.40, 8.20, 9.95, 18.64),    # n 86
    ("M_RTU_F3", -21.90, -17.65, 10.45, 12.95, 18.51),  # n 187
    ("M_RTU_R1", -13.65, -11.65, 19.95, 21.45, 17.52),  # n 185 cluster (rear roof), north part (0.5 m map v 20..21.5)
    ("M_RTU_R1b", -14.40, -11.65, 17.20, 19.95, 17.50),  # its south part, u -14.5..-11.5 at 17.4-17.6 for v 17.5..20
    ("M_RTU_R2", -16.65, -14.90, 17.70, 19.95, 17.44),  # n 72
    ("M_RTU_R3", -21.15, -18.65, 20.70, 24.20, 17.86),  # n 159
    ("M_RTU_R4", -13.00, -10.90, 23.00, 24.90, 17.40),  # cluster -13.9..-9.15 x 22.2..24.7 split: box
    ("M_Duct_R", -13.70, -9.20, 22.25, 22.95, 16.95),   # long duct box along v 22.6 (returns 16.8-17.0, u -13.7..-9.2)
    ("M_Stack_R", -13.20, -12.70, 22.20, 22.75, 18.05),  # stack on the duct (5 returns 17.9-18.1)
    ("M_RTU_R5", -10.90, -9.15, 20.45, 21.45, 16.72),   # n 20
    ("M_RTU_R6", -10.30, -9.40, 17.80, 19.00, 17.95),   # n 10, p90 17.99
    ("M_RTU_R7", -14.90, -14.15, 24.45, 25.45, 17.00),  # n 12
    ("M_RTU_R8", -22.40, -21.70, 17.45, 18.45, 17.40),  # n 8, box against the west wall
    ("M_RTU_R9", -20.40, -19.20, 16.75, 18.45, 16.80),  # two small clusters by the step
]

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# Base: 0.3 m below the lowest bare-earth cell 1-2 m out from the Forbes front.
_ring = [dem_at(*G(u, FRONT_W - d)) for u in range(-22, -7) for d in (1.0, 2.0)]
Z_GROUND_MIN = min(_ring)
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
    "MAT_BuffBrick": ((0.80, 0.71, 0.55, 1), 0.85, 0.0),        # buff / tan brick (Street View Nov 2024)
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),  # shared name: dark flat roofs (Google top-down)
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),         # rooftop units
    "MAT_StuccoGrey": ((0.62, 0.61, 0.58, 1), 0.9, 0.0),        # plain grey rear / filler walls (Google 3D north view)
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


def prism(name, poly, z0, z1, mats, top_mat=0, side_mat=0, bot_mat=0):
    """Closed solid over a CCW polygon in G; z0 / z1 are absolute Z or f(u, v)."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), z0(u, v) if callable(z0) else z0)) for u, v in poly]
    b = [bm.verts.new((*G(u, v), z1(u, v) if callable(z1) else z1)) for u, v in poly]
    f = bm.faces.new(a[::-1]); f.material_index = bot_mat
    f = bm.faces.new(b); f.material_index = top_mat
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]]); f.material_index = side_mat
    return finish(name, bm, mats)


def lerp_v(v, v0, z0, v1, z1):
    t = max(0.0, min(1.0, (v - v0) / (v1 - v0)))
    return z0 + t * (z1 - z0)


WR = ["MAT_BuffBrick", "MAT_RoofMembraneDark"]

# ---- front block: west part to FRONT_W, east bay set back to FRONT_E, light court cut out along the east side ----
FRONT_POLY = [(WEST_F, FRONT_W), (PYLON[1], FRONT_W), (PYLON[1], FRONT_E), (EAST, FRONT_E), (EAST, 1.0),
              (-9.10, 7.0), (-9.10, COURT_N), (EAST, COURT_N), (EAST, STEP), (WEST_F, STEP)]
prism("M_Front", FRONT_POLY, Z_BASE, roof_f, WR, top_mat=1)

# light court floor (open to the sky above 7.50)
prism("M_Court", [(EAST, 1.0), (EAST, COURT_N), (-9.10, COURT_N), (-9.10, 7.0)], Z_BASE, COURT_FLOOR, WR, top_mat=1)

# front parapet (west part): returns v 0.0..0.8, top p50 17.39-17.46 / p90 17.5-17.7 (metal panel band + railing above)
_pb = lambda u, v: roof_f(u, v) - 0.10
prism("M_Parapet_S", rect(WEST_F + 0.01, PYLON[0] + 0.01, FRONT_W + 0.01, 0.60), _pb, 17.55, ["MAT_BuffBrick"])

# pylon (full height, projecting) and its diagonal top wall
pu0, pu1, pv0, pv1, pz0, pz1 = PYLON
prism("M_Pylon", rect(pu0, pu1, pv0, pv1), Z_BASE, lambda u, v: lerp_v(v, pv0, pz0, pv1, pz1), ["MAT_BuffBrick"])
prism("M_Pylon_Wall", [(-12.92, 1.20), (-12.28, 1.20), (-13.33, 6.40), (-13.97, 6.40)], _pb,
      lambda u, v: lerp_v(v, 1.2, 19.45, 6.4, 18.70), ["MAT_BuffBrick"])

# fin tops of the east bay (white tube fins rise above the roof; the facade pass replaces these with the real fins)
prism("M_Fins_1", rect(-11.90, -10.90, FRONT_E + 0.01, 2.00), _pb, 19.12, ["MAT_MetalGrey"])
prism("M_Fins_2", rect(-10.40, -9.70, FRONT_E + 0.01, 2.00), _pb, 19.12, ["MAT_MetalGrey"])

# east pier + diagonal wall along the light court (top falls 18.10 -> 17.50)
prism("M_Pier_E", [(-8.80, FRONT_E + 0.01), (EAST - 0.01, FRONT_E + 0.01), (EAST - 0.01, 1.00), (-9.09, 7.0),
                   (-9.90, 7.0), (-8.80, 1.00)], _pb, lambda u, v: lerp_v(v, 1.0, 18.10, 7.0, 17.50), ["MAT_BuffBrick"])

# court north parapet and the front block's east parapet over Pepper Space
prism("M_Parapet_CourtN", rect(-9.60, EAST - 0.01, COURT_N + 0.01, 12.55), _pb, 18.00, ["MAT_BuffBrick"])
prism("M_Parapet_FE", rect(-8.60, EAST - 0.01, 12.54, STEP - 0.01), _pb, 17.60, ["MAT_BuffBrick"])

# ---- rear block: body to its roof plane, rear and east parapets ----
REAR_POLY = [(WEST_R, STEP), (EAST, STEP), (EAST, REAR), (-22.66, REAR), (-22.65, 26.57), (-22.34, 18.82),
             (WEST_R, 18.80)]
prism("M_Rear", REAR_POLY, Z_BASE, roof_r, ["MAT_StuccoGrey", "MAT_RoofMembraneDark"], top_mat=1)
_rb = lambda u, v: roof_r(u, v) - 0.10
prism("M_Parapet_RN", rect(-22.64, EAST - 0.01, 26.50, REAR - 0.01), _rb, 16.30, ["MAT_StuccoGrey"])
prism("M_Parapet_RE", rect(-8.45, EAST - 0.01, STEP + 0.01, 26.50), _rb, 16.35, ["MAT_StuccoGrey"])

# ---- slot filler toward the Starbucks / Sushi Fuku block (2 cm into their rear wall) ----
FILL = [(nb_w(FRONT_W) - 0.02, FRONT_W), (WEST_F + 0.01, FRONT_W), (WEST_F + 0.01, STEP), (WEST_R + 0.01, STEP),
        (WEST_R + 0.01, 18.80), (-23.24, 18.80), (-23.20, 17.73), (nb_w(17.71) - 0.02, 17.71)]
prism("M_Fill_W", FILL, Z_BASE, FILL_TOP, ["MAT_StuccoGrey"])

# ---- rooftop objects ----
for nm, u0, u1, v0, v1, t in RTUS:
    rf = roof_f if v1 <= STEP + 0.01 else roof_r
    prism(nm, rect(u0, u1, v0, v1), lambda u, v, rf=rf: rf(u, v) - 0.10, t, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("CORNERS W", [tuple(round(c, 3) for c in G(u, v)) for u, v in
                    [(WEST_F, FRONT_W), (EAST, FRONT_E), (EAST, REAR), (-22.66, REAR)]])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()
