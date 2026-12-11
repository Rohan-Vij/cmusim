"""University Square (4625 Fifth Ave, North Oakland, between N Craig St and N Neville St), massing (PASS 1).
Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/university_square.blend \
        --python blender/reference/university_square/src/massing.py

Rebuilds UNIVERSITY_SQUARE > UNIVERSITY_SQUARE_MASSING and saves the .blend. Not a CMU building (cmu:false).
OSM way/167499007 (tags: name "University Square", building=apartments, addr 4615 Fifth Ave; listings give
4625 Fifth Ave, 9 storeys, 1957, 125 units). Red-brown brick slab blocks, flat dark membrane roofs with a low
parapet, brick stair/elevator penthouses.

Plan frame TH = 5.51 deg (CCW from east): u runs ENE along Fifth Ave, v runs NNW (+v = away from Fifth).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
The NE arm is on a second grid turned PHI = 15.8 deg from (u, v):
  s = u cos PHI + v sin PHI,  t = -u sin PHI + v cos PHI     (u = s cos PHI - t sin PHI, v = s sin PHI + t cos PHI)
Every number is a robust fit on the 2024 USGS 3DEP points (src/fit_edges.py, src/roof_objects.py): the
1st/99th percentile of roof-level points per wall, pushed out by EDGE for the point spacing.

Plan: a double "H": main bar along Fifth (v 280.61..294.20) with an end block at each end, two legs south
toward Fifth (u -245.69..-232.12 and -196.38..-182.89, down to v ~261.1), a short north leg in the west
(to v 308.36), and in the east a north leg that turns into the skewed NE arm toward N Neville St. Between the
east leg, the arm and the east end block sits a one-storey podium (garage deck) with its roof at 10.54.

  M_Body        the whole 9-storey block, roof 32.52 (points 32.47-32.59)
  M_Parapet     0.35 m ring on the whole outline, coping 32.95 (edge points 32.9-33.0)
  M_Firewall_*  full-height fin walls where the end blocks meet the bar (top 33.70), proud of both faces
  M_Podium      one-storey deck NE, roof 10.54
  M_Chase_WN    0.55 m deep full-height chase on the west block's north face, against the W fin
  M_PH_*        brick stair / elevator penthouses and their machine rooms, from point boxes
  M_Vent_*      small roof hatches / vents
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/university_square"
REF = HERE / "ref.json"
SLUG_COLL = "UNIVERSITY_SQUARE"

TH = math.radians(5.51)
C, S = math.cos(TH), math.sin(TH)
PHI = math.radians(15.8)
CP, SP = math.cos(PHI), math.sin(PHI)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


def ST(s, t):
    """arm grid (s, t) -> plan (u, v)"""
    return (s * CP - t * SP, s * SP + t * CP)


def on_u_t(u, t):
    """point on plan line u = const that lies on arm line t = const"""
    # t = -u SP + v CP  ->  v = (t + u SP) / CP
    return (u, (t + u * SP) / CP)


def on_v_s(v, s):
    """point on plan line v = const that lies on arm line s = const"""
    # s = u CP + v SP  ->  u = (s - v SP) / CP
    return ((s - v * SP) / CP, v)


# ------------------------------------------------------------------------------------------------ numbers
LIFT = 0.04          # DSM (max surface) reads a few cm above the point medians on flat roofs
EDGE = 0.12          # roof points stop ~0.1 m inside the wall face
BAR_S, BAR_N = 280.73 - EDGE, 294.08 + EDGE
WB_W, WB_S, WB_N = -273.54 - EDGE, 277.28 - EDGE, 297.53 + EDGE       # west end block
WB_ES = WB_EN = -263.0       # its east face = outer face of the W firewall (roof points stop at the wall's inner face)
SLW_W, SLW_E, SLW_S = -245.57 - EDGE, -232.24 + EDGE, 261.15 - EDGE    # south leg W
NLW_W, NLW_E, NLW_N = -245.52 - EDGE, -232.23 + EDGE, 308.24 + EDGE    # north leg W
SLE_W, SLE_E, SLE_S = -196.26 - EDGE, -183.01 + EDGE, 261.28 - EDGE    # south leg E
NLE_W, NLE_E = -196.24 - EDGE, -183.03 + EDGE                          # north leg E (runs into the arm)
EB_E, EB_S, EB_N = -155.03 + EDGE, 277.39 - EDGE, 297.40 + EDGE        # east end block
EB_W_NOTCH = EB_W_STEP = -165.7   # its west face = outer face of the E firewall (firewall points u -165.64..-164.75)
ARM_N, ARM_S, ARM_E = 365.23 + EDGE, 352.04 - EDGE, -67.18 + EDGE      # NE arm in (s, t)
POD_N, POD_E = 348.85 + EDGE, -67.71 + EDGE                            # podium edges in (s, t)
ROOF = 32.52
PARAPET, PAR_W = 32.95, 0.35
POD_TOP = 10.54

OUTLINE = [
    (WB_W, WB_S), (WB_ES, WB_S), (WB_ES, BAR_S),
    (SLW_W, BAR_S), (SLW_W, SLW_S), (SLW_E, SLW_S), (SLW_E, BAR_S),
    (SLE_W, BAR_S), (SLE_W, SLE_S), (SLE_E, SLE_S), (SLE_E, BAR_S),
    (EB_W_NOTCH, BAR_S), (EB_W_NOTCH, EB_S), (EB_E, EB_S), (EB_E, EB_N),
    (EB_W_STEP, EB_N), (EB_W_STEP, BAR_N), (NLE_E, BAR_N),
    on_u_t(NLE_E, ARM_S), ST(ARM_E, ARM_S), ST(ARM_E, ARM_N), on_u_t(NLE_W, ARM_N),
    (NLE_W, BAR_N), (NLW_E, BAR_N), (NLW_E, NLW_N), (NLW_W, NLW_N), (NLW_W, BAR_N),
    (WB_EN, BAR_N), (WB_EN, WB_N), (WB_W, WB_N),
]

PODIUM = [
    (NLE_E - 0.05, BAR_N - 0.05), (EB_W_STEP, BAR_N - 0.05), (EB_W_STEP, EB_N - 0.05),
    on_v_s(EB_N - 0.05, POD_E), ST(POD_E, POD_N), on_u_t(NLE_E - 0.05, POD_N),
]

# penthouses / roof objects: name, u0, u1, v0, v1, top   (point p50 tops; boxes start 0.3 m below the roof)
PH_BOXES = [
    ("M_PH_W", -245.4, -239.15, 286.0, 292.45, 38.24),          # west stair/elevator penthouse
    ("M_PH_W_Lift", -241.1, -239.45, 291.2, 293.6, 40.55),       # its elevator overrun
    ("M_PH_W_North", -245.4, -240.15, 292.45, 293.9, 34.39),     # low machine room on its north side
    ("M_PH_W_South", -243.8, -240.75, 282.2, 285.8, 35.51),      # low room south of it
    ("M_PH_E", -189.2, -183.2, 286.05, 293.55, 37.87),           # east stair/elevator penthouse
    ("M_PH_E_Lift", -188.95, -187.45, 291.2, 293.65, 41.53),     # its elevator overrun
    ("M_PH_E_EastWall", -184.4, -183.2, 286.1, 292.45, 39.41),   # raised strip on its east side
    ("M_PH_E_West", -194.75, -191.4, 287.85, 290.75, 35.51),     # low room west of it
    ("M_Vent_Arm", -184.15, -183.1, 318.15, 319.4, 33.55),
    ("M_Vent_SLegW", -240.85, -239.55, 267.95, 268.9, 33.45),
    ("M_Vent_Mid", -222.4, -220.35, 286.2, 288.3, 33.49),
]
# fin walls where the end blocks meet the bar: full height, ~0.7 m thick, standing 0.5-0.8 m proud of both faces
# (points z 33.6-33.7: W u -263.6..-263.0 v 276.80..298.2, E u -165.64..-164.75 v 276.73..298.33)
FIREWALLS = [
    ("M_Firewall_W", -263.7, -263.0, 276.75, 298.22, 33.68),
    ("M_Firewall_E", -165.7, -164.85, 276.68, 298.35, 33.69),
]

MATS = {
    "MAT_BrickRed": (0.45, 0.20, 0.15, 1),           # shared name: red-brown face brick
    "MAT_RoofMembraneDark": (0.16, 0.16, 0.17, 1),   # shared name: dark flat roofs
    "MAT_Concrete": (0.62, 0.61, 0.58, 1),           # shared name: parapet coping, podium deck
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(poly, buf=1.0):
    us = [p[0] for p in poly]
    vs = [p[1] for p in poly]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 60):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 60):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best) - 0.6


# ------------------------------------------------------------------------------------------------ collections
parent = bpy.data.collections.get(SLUG_COLL)
if parent is None:
    parent = bpy.data.collections.new(SLUG_COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUG_COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUG_COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.8

PLAN = {}
MAT_IDX = {n: i for i, n in enumerate(MATS)}


def finish(name, bm, top_mat="MAT_RoofMembraneDark", side_mat="MAT_BrickRed"):
    """bm in (u, v, z): to world, recalc normals, materials by normal, link."""
    for vt in bm.verts:
        u, v, z = vt.co
        x, y = W(u, v)
        vt.co = Vector((x, y, z))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = MAT_IDX[top_mat] if f.normal.z > 0.98 else MAT_IDX[side_mat]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for n in MATS:
        me.materials.append(bpy.data.materials[n])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
            for i in range(len(poly)))
    return poly if a > 0 else list(reversed(poly))


def prism(name, poly, z0, z1, top_mat="MAT_RoofMembraneDark", side_mat="MAT_BrickRed"):
    """simple polygon poly [(u, v), ...] extruded z0..z1 (concave allowed: the caps are polyfilled)"""
    poly = ccw(poly)
    PLAN[name] = poly
    bm = bmesh.new()
    lo = [bm.verts.new((u, v, z0)) for u, v in poly]
    hi = [bm.verts.new((u, v, z1)) for u, v in poly]
    n = len(poly)
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return finish(name, bm, top_mat, side_mat)


def inset(poly, d):
    """inward offset of a CCW simple polygon by d (each edge line moved left by d, consecutive lines met)"""
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        t = (b - a).normalized()
        nl = Vector((-t.y, t.x))                    # left normal = inward for CCW
        lines.append((a + nl * d, t))
    out = []
    for i in range(n):
        p1, t1 = lines[i - 1]
        p2, t2 = lines[i]
        den = t1.x * t2.y - t1.y * t2.x
        k = ((p2.x - p1.x) * t2.y - (p2.y - p1.y) * t2.x) / den
        q = p1 + t1 * k
        out.append((q.x, q.y))
    return out


def ring(name, poly, d, z0, z1, top_mat="MAT_Concrete"):
    """closed parapet ring: outer = poly, inner = poly inset by d, z0..z1"""
    outer = ccw(poly)
    inner = inset(outer, d)
    PLAN[name] = outer
    bm = bmesh.new()
    n = len(outer)
    ol = [bm.verts.new((u, v, z0)) for u, v in outer]
    oh = [bm.verts.new((u, v, z1)) for u, v in outer]
    il = [bm.verts.new((u, v, z0)) for u, v in inner]
    ih = [bm.verts.new((u, v, z1)) for u, v in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ol[i], ol[j], oh[j], oh[i]))     # outer wall
        bm.faces.new((ih[i], ih[j], il[j], il[i]))     # inner wall
        bm.faces.new((oh[i], oh[j], ih[j], ih[i]))     # coping
        bm.faces.new((il[i], il[j], ol[j], ol[i]))     # underside
    return finish(name, bm, top_mat)


def box(name, u0, u1, v0, v1, z0, z1, top_mat="MAT_RoofMembraneDark"):
    return prism(name, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, top_mat)


# ------------------------------------------------------------------------------------------------ build
g = ground_min(OUTLINE)
prism("M_Body", OUTLINE, g, ROOF + LIFT)
ring("M_Parapet", OUTLINE, PAR_W, ROOF - 0.3, PARAPET + LIFT)
for name, u0, u1, v0, v1, z1 in FIREWALLS:
    box(name, u0, u1, v0, v1, g, z1 + LIFT, top_mat="MAT_Concrete")
prism("M_Podium", PODIUM, g, POD_TOP + LIFT, top_mat="MAT_Concrete")
# shallow full-height chase on the west block's north face, against the W fin wall (wall returns at
# v 297.75-298.21, z 9.6-31.3; roof points stop at 297.5)
box("M_Chase_WN", -267.6, -263.7, WB_N - 0.02, 298.22, g, 31.45)
for name, u0, u1, v0, v1, top in PH_BOXES:
    box(name, u0, u1, v0, v1, ROOF - 0.3, top + LIFT)

# box-projected UVs (1 unit = 1 m) on every massing mesh
for o in coll.objects:
    me = o.data
    uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        nrm = p.normal
        ax = max(range(3), key=lambda k: abs(nrm[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)

for o in coll.objects:
    o["cm_part"] = "massing"
(HERE / "src" / "_plan.json").write_text(json.dumps(PLAN))
tris = sum(len(p.vertices) - 2 for o in coll.objects for p in o.data.polygons)
print(f"MASSING {len(coll.objects)} objects, {tris} tris, ground base {g:.2f}")
print("arm corners (u,v):", [tuple(round(c, 2) for c in p) for p in OUTLINE[18:22]])
print("podium (u,v):", [tuple(round(c, 2) for c in p) for p in PODIUM])
bpy.ops.wm.save_mainfile()
