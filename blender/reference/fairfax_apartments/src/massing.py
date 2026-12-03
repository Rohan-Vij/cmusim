# Fairfax Apartments (4614 Fifth Ave / OSM way/152567349) + its Annex (OSM way/172944551) massing for CMU Sim.
# Re-runnable; rebuilds FAIRFAX_APARTMENTS > FAIRFAX_APARTMENTS_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fairfax_apartments.blend \
#       --python blender/reference/fairfax_apartments/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/fairfax_apartments/ref.json with
# src/fit.py (edge extremes per 1 m slice), src/zstat.py (z percentiles in a box) and src/grid.py (coded height grids);
# see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.55 deg (CCW) from world (the Fifth Ave grid, same as fifth_clyde):
#       u = x cos + y sin, v = -x sin + y cos;  x = u cos - v sin, y = u sin + v cos.
#       u runs east along Fifth Ave, v north (Fifth Ave side = high v). Lidar edges fit 5.0-5.8 deg.
# Building: Philip Morrison Jullien (Washington DC), 1926-27, Jacobethan Revival, 9 storeys, brown brick with
#   limestone spandrels / quoins / stringcourses, opened as the Fifth Avenue Apartments, renamed the Fairfax 1928,
#   CMU housing since ~2000, NRHP 2021. Plan: a 61 x 15 m main block on Fifth Ave and two 15 m rear wings (a U open
#   to the south, courtyard with a large tree). Symmetric 15-bay front with three slightly projecting pavilions
#   (W, centre, E) carrying shaped parapet gables with stone finials.
# Annex (4630 Fifth Ave, OSM way/172944551, building=yes): a separate 3-storey brick apartment block east of the
#   main block, part of the Fairfax (CMU floor plans "Annex 1st/2nd/3rd Floor", Strada 2023). Modelled here so the
#   manifest can hide it (hideProcedural: ["way/172944551"]).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "fairfax_apartments", "FAIRFAX_APARTMENTS", "FAIRFAX_APARTMENTS_MASSING"

TH = 5.55
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof outline (fit.py edge, roof points z 33-45, per-1 m slice extremes, p50 [p10..p90]); wall returns z 12-34
# agree within 0.1 m wherever trees and neighbours do not hide them (bar W end -233.51, E wing E face -180.02), so
# the brick walls rise flush to the parapet (no cornice overhang to speak of).
#   N face (Fifth Ave)    v 234.02 [233.91..234.18]   (OSM ~233.0: the OSM N edge sits ~1 m south of the lidar)
#   bar W end             u -233.56 [-233.60..-233.47]
#   bar E end             u -172.52 [-172.84..-172.44]
#   bar S face, W stub    v 221.15 (u -233.56..-226.14);  mid (courtyard) v 219.09 [218.97..219.18];
#                         E stub v 221.01 (u -180.0..-172.52)
#   W wing                u -226.14 [-226.29..-225.91] .. -211.12 [-211.22..-211.0], S end v 185.12 [185.07..185.16]
#   E wing                u -195.02 [-195.04..-194.88] .. -180.00 [-180.17..-179.84], S end v 185.04 [184.93..185.21]
# Bar centre u -203.04; wing centres -218.63 / -187.51 (+-15.5): the plan is symmetric to 0.1 m.
N_V, S_V_W, S_V_MID, S_V_E = 234.02, 221.15, 219.09, 221.01
U_W, U_E = -233.56, -172.52
WW0, WW1, WW_S = -226.14, -211.12, 185.12
EW0, EW1, EW_S = -195.02, -180.00, 185.04
U_RING = [(WW0, WW_S), (WW1, WW_S), (WW1, S_V_MID), (EW0, S_V_MID), (EW0, EW_S), (EW1, EW_S), (EW1, S_V_E),
          (U_E, S_V_E), (U_E, N_V), (U_W, N_V), (U_W, S_V_W), (WW0, S_V_W)]

# Roof levels (zstat.py, z 30-45, interior boxes): membrane p50 35.53-35.63 everywhere (bar W 35.56, bar centre 35.56,
#   bar E 35.63, W wing 35.53/35.54, E wing 35.56/35.55). Parapet ring p50 36.67-36.75 on every side (N 36.75,
#   wing S ends 36.72/36.71, wing sides 36.67-36.71, bar W end 36.69, courtyard face 36.65); ring ~0.5 m wide.
Z_ROOF = 35.56
Z_PARAPET, PARAPET_W = 36.73, 0.45

# Front pavilion gables (max/median z per 0.5 m u-slice along v 232.8-234.3): three shaped parapet gables on the
#   N face, each ~0.6 m thick (only the outermost 1 m row of cells rises):
#   W: u -230.2..-220.9 (finials 39.0 at both ends, shoulders 38.3-38.9, peak 39.15 at u -225.8)
#   C: u -207.5..-199.3 (finials 39.1 / 39.0 at the ends, shoulders ~39.0, peak 40.12 at u -205.5..-203.5)
#   E: u -185.8..-176.3 (finials 39.0 / 39.0, shoulders 38.3-38.8, peak 39.07 at u -181.3)
# Centres taken symmetric about u -203.3 (W -225.55, E -181.05); the facade pass replaces these with the real
# Jacobethan outline + carved finials.
GABLES = [  # (name, centre u, half width, shoulder z, crest z, peak z, finial z)
    ("M_GableW", -225.55, 4.70, 37.90, 38.40, 39.10, 39.05),
    ("M_GableC", -203.30, 4.10, 38.00, 39.00, 40.05, 39.10),
    ("M_GableE", -181.05, 4.70, 37.90, 38.40, 39.05, 39.05),
]
GABLE_T = 0.60

# Rooftop (fit.py z > 38.5 edges; zstat.py tops):
#   W penthouse (elevator/stair, brick), L-shaped: u -224.10..-209.85, v 222.78..225.73, top p50 40.04 (coping
#     40.2-40.4) + u -220.00..-209.85, v 225.73..228.81, top 39.95.
#   E penthouse: u -191.47..-182.03, v 222.99..225.77, top p50 39.82 (coping to 40.3).
#   Stair bulkheads on the wing/bar junctions (sloping 37.9 -> 37.4 to the south, p50 37.88/37.89):
#     W u -221.6..-220.3, v 216.9..222.8;  E u -187.0..-185.3, v 216.9..223.0.
#   E-wing chimney u -190.5..-189.4, v 205.5..207.6, top 40.2.
#   W-wing roof hatch / skylight u -221.5..-218.6, v 203.0..207.6 top 36.97 + u -220.5..-218.6, v 200.5..202.9 top 37.30.
#   E-wing roof unit u -190.2..-187.4, v 198.0..202.0 top 37.10.
#   Bar roof: skylight u -207.0..-203.5, v 224.5..229.0 top 36.96; unit u -203.5..-201.3, v 225.0..226.6 top 37.15;
#     small units (top ~36.4) u -216.5..-213.5, v 220.0..221.5 and u -191.5..-190.0, v 220.0..222.0.
PH_W = [(-224.10, 222.78), (-209.85, 222.78), (-209.85, 228.81), (-220.00, 228.81), (-220.00, 225.73),
        (-224.10, 225.73)]
PH_W_TOP = 40.00
PH_E = (-191.47, -182.03, 222.99, 225.77, 39.82)
BOXES = [  # (name, u0, u1, v0, v1, top, material)
    ("M_StairW", -221.60, -220.30, 216.90, 222.80, 37.90, "MAT_BrickBrown"),
    ("M_StairE", -187.00, -185.30, 216.90, 223.00, 37.90, "MAT_BrickBrown"),
    ("M_ChimneyE", -190.50, -189.40, 205.50, 207.60, 40.20, "MAT_BrickBrown"),
    ("M_HatchW", -221.50, -218.60, 203.00, 207.60, 36.97, "MAT_MetalPanel"),
    ("M_HatchW2", -220.50, -218.60, 200.50, 202.90, 37.30, "MAT_MetalPanel"),
    ("M_UnitEWing", -190.20, -187.40, 198.00, 202.00, 37.10, "MAT_MetalPanel"),
    ("M_SkylightBar", -207.00, -203.50, 224.50, 229.00, 36.96, "MAT_MetalPanel"),
    ("M_UnitBar", -203.50, -201.30, 225.00, 226.60, 37.15, "MAT_MetalPanel"),
    ("M_UnitBarW", -216.50, -213.50, 220.00, 221.50, 36.40, "MAT_MetalPanel"),
    ("M_UnitBarE", -191.50, -190.00, 220.00, 222.00, 36.40, "MAT_MetalPanel"),
]

# Annex (z 12-20 points): roof u -170.78 [-170.92..-170.64] .. -159.14 [-159.27..], v 191.90 [191.82..192.03] ..
#   229.46 [229.42..229.49]; membrane p50 14.84 (p5-p95 14.82-14.87); parapet edge p50 14.9-15.0, p95 15.4 ->
#   thin parapet top 15.30. Its N face sits 4.56 m behind the main block's Fifth Ave face; a 1.7 m gap (no returns)
#   separates it from the bar E end, and a 9 m light court (no structure, low points ~2 m = railings/units)
#   from the E wing. Roof hatch u -163.2..-161.6, v 193.4..194.8, top 16.6.
AX = (-170.78, -159.14, 191.90, 229.46)
Z_AX_ROOF, Z_AX_PARAPET, AX_PARAPET_W = 14.84, 15.30, 0.30
AX_HATCH = (-163.20, -161.60, 193.40, 194.80, 16.60)
# One-storey pieces found by iou_cells.py (lidar-only cells with flat raw points, p90-p10 < 1 m):
#   Light-court building between the E wing and the annex: flat top 7.58 at u -176.6..-174.4, v 201.2..208.0 and
#     7.85 at u -176.8..-173.6, v 208.0..215.3 (ground 4.75 -> ~3 m: a one-storey service / link block).
#   Annex entry pavilion in the 1.7 m slot at the Fifth Ave corner of the bar and the annex: u -172.52..-169.70,
#     v 229.4..234.6, top p50 9.2 (z 8.8-9.4; ground 6.45 -> one storey), and a canopy strip along the annex front
#     at v 229.46..230.4, z 8.9-9.2 (row of returns u -171..-163.5).
LOW_BOXES = [  # (name, u0, u1, v0, v1, top)
    ("M_CourtLinkS", -176.60, -174.40, 201.20, 208.00, 7.58),
    ("M_CourtLinkN", -176.80, -173.60, 208.00, 215.30, 7.85),
]
# Review (REVIEW.md defect 1): the "annex entry pavilion" returns are a ~3 m round clipped shrub (lidar dome 9.53 at
#   u -171.5, v 232.5 falling to 8.4-8.6 at the rim; Street View pano ikAouDoT heading 200) plus a ~1.5 m grey utility
#   cabinet, not a building: removed. The slot between the bar E end and the annex is open to Fifth Ave.
# Annex front canopy (review defect 3, pano ikAouDoT heading 200; lidar 9.2-9.9 at v 229.5-230.0): a dark
#   standing-seam hipped canopy against the annex front, u -171.5..-165.0, out to v 230.9, eaves 9.0, top 9.8 at
#   the wall, hipped ends. (u0, u1, v_wall, v_out, z_eave, z_top)
AX_CANOPY = (-171.50, -165.00, 229.46 + 0.10, 230.90, 9.00, 9.80)

# Not modelled (NOTES.md): courtyard tree (crown to z ~29, fills the S half of the courtyard and spills south of the
#   wings); trees W and S of the W wing and S of the E wing; Fifth Ave street trees (v > 235); trees E of the annex
#   (u -158..-150); PNC Bank roof (z 13.6, u < -236); a ~2.5 m object in the nook W of the W wing (u -234..-232,
#   v 215.5, 2 cells).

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
    "MAT_BrickBrown": ((0.27, 0.17, 0.13, 1), 0.88, 0.0),    # main block: dark brown brick (Google 3D, all sides)
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),       # annex: red-brown brick (shared name)
    "MAT_Limestone": ((0.78, 0.74, 0.66, 1), 0.8, 0.0),      # gables, coping, quoins, stringcourses (shared name)
    "MAT_RoofMembrane": ((0.45, 0.33, 0.27, 1), 0.85, 0.0),  # brown-red stained flat roofs (imagery, shared name)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # hatches, skylight curbs, rooftop units (shared name)
    "MAT_DarkBronze": ((0.12, 0.10, 0.08, 1), 0.45, 0.6),    # annex canopy (dark standing seam; shared name)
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


def gable(name, uc, hw, z_sh, z_cr, z_pk, z_fin, z0, v0, v1, mat="MAT_Limestone"):
    """shaped parapet gable: a (u, z) profile extruded from v0 to v1, plus a finial post at each end."""
    prof = [(-hw, z0), (hw, z0), (hw, z_sh), (hw * 0.72, z_sh), (hw * 0.72, z_cr), (hw * 0.24, z_cr), (0.0, z_pk),
            (-hw * 0.24, z_cr), (-hw * 0.72, z_cr), (-hw * 0.72, z_sh), (-hw, z_sh)]
    n = len(prof)
    V = [(*G(uc + du, v0), z) for du, z in prof] + [(*G(uc + du, v1), z) for du, z in prof]
    F = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        F.append([i, n + i, n + j, j])
    # the profile is concave; the glTF export triangulates the two cap n-gons
    add_mesh(name, V, F, [mat])
    for k, sgn in enumerate((-1, 1)):
        u_f = uc + sgn * (hw - 0.25)
        box(f"{name}_Finial{k}", u_f - 0.25, u_f + 0.25, v0 + 0.05, v1 - 0.05, z_sh - 0.1, z_fin, mat, mat)


# ---- main block ----
z_ground = ground_min([G(u, v) for u, v in U_RING]) - 1.0
prism("M_Main", U_RING, z_ground, Z_ROOF, "MAT_BrickBrown", "MAT_RoofMembrane")
ring_wall("M_Parapet", U_RING, PARAPET_W, Z_ROOF - 0.10, Z_PARAPET, "MAT_BrickBrown")
for nm, uc, hw, zs, zc, zp, zf in GABLES:
    gable(nm, uc, hw, zs, zc, zp, zf, Z_PARAPET - 0.30, N_V - GABLE_T, N_V)

# ---- rooftop ----
prism("M_PenthouseW", PH_W, Z_ROOF - 0.10, PH_W_TOP, "MAT_BrickBrown", "MAT_RoofMembrane")
pu0, pu1, pv0, pv1, pz = PH_E
box("M_PenthouseE", pu0, pu1, pv0, pv1, Z_ROOF - 0.10, pz, "MAT_BrickBrown", "MAT_RoofMembrane")
for nm, u0, u1, v0, v1, zt, mat in BOXES:
    box(nm, u0, u1, v0, v1, Z_ROOF - 0.10, zt, mat, "MAT_RoofMembrane" if mat == "MAT_BrickBrown" else mat)

# ---- annex (way/172944551) ----
au0, au1, av0, av1 = AX
ax_ring = rect(au0, au1, av0, av1)
z_ax_ground = ground_min([G(u, v) for u, v in ax_ring]) - 1.0
prism("M_Annex", ax_ring, z_ax_ground, Z_AX_ROOF, "MAT_BrickRed", "MAT_RoofMembrane")
ring_wall("M_AnnexParapet", ax_ring, AX_PARAPET_W, Z_AX_ROOF - 0.10, Z_AX_PARAPET, "MAT_BrickRed")
hu0, hu1, hv0, hv1, hz = AX_HATCH
box("M_AnnexHatch", hu0, hu1, hv0, hv1, Z_AX_ROOF - 0.10, hz)
for nm, u0, u1, v0, v1, zt in LOW_BOXES:
    zg = ground_min([G(u, v) for u, v in rect(u0, u1, v0, v1)]) - 1.0
    box(nm, u0, u1, v0, v1, zg, zt, "MAT_BrickRed" if "Annex" in nm else "MAT_BrickBrown", "MAT_RoofMembrane")
cu0, cu1, cvw, cvo, cze, czt = AX_CANOPY
_run = cvo - cvw                                   # hip ends at the same pitch as the front slope
_FAS = 0.15                                        # fascia depth under the eaves
_cv = [(cu0, cvw, cze), (cu1, cvw, cze), (cu1, cvo, cze), (cu0, cvo, cze),               # 0-3 eave ring
       (cu0 + _run, cvw, czt), (cu1 - _run, cvw, czt),                                   # 4-5 top line at the wall
       (cu0, cvw, cze - _FAS), (cu1, cvw, cze - _FAS), (cu1, cvo, cze - _FAS), (cu0, cvo, cze - _FAS)]  # 6-9 soffit
add_mesh("M_AnnexCanopy", [(*G(u, v), z) for u, v, z in _cv],
         [[3, 2, 5, 4], [0, 3, 4], [2, 1, 5], [0, 4, 5, 1],                               # slope, hips, back
          [3, 0, 6, 9], [2, 3, 9, 8], [1, 2, 8, 7], [0, 1, 7, 6], [6, 7, 8, 9]],         # fascia, back strip, soffit
         ["MAT_DarkBronze"])

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "Z_AX_GROUND", round(z_ax_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
