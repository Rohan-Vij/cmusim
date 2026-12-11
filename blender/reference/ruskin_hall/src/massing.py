"""Ruskin Hall (University of Pittsburgh, N Bellefield Ave at Ruskin Ave), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/ruskin_hall.blend \
        --python blender/reference/ruskin_hall/src/massing.py

Rebuilds RUSKIN_HALL > RUSKIN_HALL_MASSING and saves the .blend.  Not a CMU building (cmu:false).
OSM way/154400675.  H. L. Stevens & Co., 1921-22 as the Ruskin Apartments, annex on N Bellefield Ave 1925-26.
Buff-brick slab, 8 floors + attic storey above a cornice band, flat membrane roof inside a ~0.5 m parapet.

Plan frame TH = 43.6 deg (CCW from east): u runs NE along the long south wing (parallel to the parking lot
on the Music Building side), v runs NW (+v = towards Bigelow Blvd / Schenley Place).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
The Bellefield annex (east end) sits on a second grid turned PH = -24.5 deg from (u, v):
  s = u cos PH + v sin PH,  t = -u sin PH + v cos PH
Every number is a robust fit on the 2024 USGS 3DEP points (src/profiles.py, src/fit_skew.py, src/roof_objects.py).

Plan (a fat "E" laid on its back, open to the NE): south wing u -323.8..annex, v 571.6..587.22; west spine
u -312.3..-297.25; north wing v 605.95..621.15 out to u -294.35; light-well notch at the spine's SE foot
(u -297.25..-292.75, v 583.4..587.22); skewed annex s -486.85..-471.65, t 411.2..429.1.

  M_Body_W   west part (wings + spine) to roof 41.40 (points 41.30-41.50, drainage crickets)
  M_Body_E   south wing east of the spine + annex to roof 41.22 (points 41.17-41.25)
  M_LightwellRoof  one-storey roof (18.0) filling the light-well notch
  M_Parapet  0.5 m ring on the whole outline, coping 41.93
  M_PH_*     penthouses (stair/elevator heads, units) from 0.25 m point grids
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/ruskin_hall"
REF = HERE / "ref.json"
SLUG_COLL = "RUSKIN_HALL"

TH = math.radians(43.6)
C, S = math.cos(TH), math.sin(TH)
PH = math.radians(-24.5)
CP, SP = math.cos(PH), math.sin(PH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


def ST(s, t):
    """annex grid (s, t) -> plan (u, v)"""
    return (s * CP - t * SP, s * SP + t * CP)


# ------------------------------------------------------------------------------------------------ numbers
LIFT = 0.04                       # DSM (max surface) reads a few cm above the point medians on flat roofs
S_WALL, N_WALL, W_WALL = 571.6, 621.15, -323.8
SW_N = 586.8                      # north edge of the south wing, west of the spine
NW_S = 605.95                     # south edge of the north wing, west of the spine
SPINE_W, SPINE_E = -312.3, -297.25
NW_E, NW_STEP = -294.35, 613.8    # north wing east wall, its south return on the spine
NOTCH_S, NOTCH_E = 583.4, -292.75
SE_N = 587.22                     # north edge of the south wing, east of the spine
A_S0, A_S1, A_T0, A_T1 = -486.85, -471.65, 411.2, 429.1   # annex in (s, t)
ROOF_W, ROOF_E = 41.40, 41.22
LIGHTWELL = 18.0                  # flat roof filling the light-well notch (points 17.95-18.05; ground ~13)
PARAPET, PAR_W = 41.93, 0.5


def line_meet_v(fixed_v, s=None, t=None):
    """point on plan line v = fixed_v that lies on annex line s = const or t = const"""
    # u = s CP - t SP, v = s SP + t CP
    if s is not None:                   # t = (v - s SP) / CP
        t = (fixed_v - s * SP) / CP
        return ST(s, t)
    s = (fixed_v - t * CP) / SP         # s from v = s SP + t CP
    return ST(s, t)


J1 = line_meet_v(S_WALL, t=A_T0)       # south wall meets the annex south wall
J2 = line_meet_v(SE_N, s=A_S0)         # south wing north edge meets the annex west wall
A_SE, A_NE, A_NW = ST(A_S1, A_T0), ST(A_S1, A_T1), ST(A_S0, A_T1)

BODY_W = [(W_WALL, S_WALL), (SPINE_E, S_WALL), (SPINE_E, NW_STEP), (NW_E, NW_STEP), (NW_E, N_WALL),
          (W_WALL, N_WALL), (W_WALL, NW_S), (SPINE_W, NW_S), (SPINE_W, SW_N), (W_WALL, SW_N)]
BODY_E = [(SPINE_E, S_WALL), J1, A_SE, A_NE, A_NW, J2, (NOTCH_E, SE_N), (NOTCH_E, NOTCH_S), (SPINE_E, NOTCH_S)]
OUTLINE = [(W_WALL, S_WALL), J1, A_SE, A_NE, A_NW, J2, (NOTCH_E, SE_N), (NOTCH_E, NOTCH_S), (SPINE_E, NOTCH_S),
           (SPINE_E, NW_STEP), (NW_E, NW_STEP), (NW_E, N_WALL), (W_WALL, N_WALL), (W_WALL, NW_S),
           (SPINE_W, NW_S), (SPINE_W, SW_N), (W_WALL, SW_N)]

# penthouses: name, u0, u1, v0, v1, top  (point p50 tops; boxes start 0.3 m below the roof)
PH_BOXES = [
    ("M_PH_Spine", -306.2, -300.8, 593.3, 599.25, 46.20),        # big stair/elevator head on the spine
    ("M_PH_SpineUnit", -300.8, -297.75, 593.45, 599.4, 42.38),   # low unit against the spine's east parapet
    ("M_PH_North", -309.9, -306.5, 608.2, 611.45, 46.35),        # elevator overrun on the north wing ...
    ("M_PH_NorthBase", -311.0, -305.5, 608.05, 612.15, 44.42),   # ... on its lower machine room
    ("M_PH_NorthUnit", -308.0, -305.4, 612.4, 614.35, 42.86),
    ("M_PH_NorthUnit2", -305.0, -303.3, 606.5, 608.6, 42.88),
    ("M_PH_SouthW", -309.85, -306.45, 581.1, 584.35, 43.69),     # stair heads along the south wing
    ("M_PH_SouthMid", -304.2, -300.55, 576.8, 584.3, 44.09),
    ("M_PH_Notch", -295.7, -290.15, 579.4, 583.35, 45.45),
    ("M_PH_SouthVent", -313.0, -311.45, 581.15, 582.85, 42.55),
    ("M_PH_SouthVent2", -319.0, -318.0, 578.6, 579.6, 43.40),     # 14 returns, 1 m square stack
]
# annex penthouse on the skewed grid: (name, s0, s1, t0, t1, top)
PH_ANNEX = [
    ("M_PH_Annex", -483.95, -480.9, 419.35, 422.4, 46.35),
    ("M_PH_AnnexBase", -483.95, -480.85, 418.55, 423.3, 44.27),
]

MATS = {
    "MAT_BrickBuff": (0.62, 0.52, 0.38, 1),          # shared name: buff / tan brick
    "MAT_RoofMembraneDark": (0.16, 0.16, 0.17, 1),   # shared name: dark flat roofs
    "MAT_Limestone": (0.78, 0.74, 0.65, 1),          # shared name: parapet coping
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(poly, buf=1.0):
    us = [p[0] for p in poly]
    vs = [p[1] for p in poly]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 40):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 40):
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


def finish(name, bm, top_mat="MAT_RoofMembraneDark"):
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
        f.material_index = MAT_IDX[top_mat] if f.normal.z > 0.98 else MAT_IDX["MAT_BrickBuff"]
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


def prism(name, poly, z0, z1, top_mat="MAT_RoofMembraneDark"):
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
    return finish(name, bm, top_mat)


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


def ring(name, poly, d, z0, z1, top_mat="MAT_Limestone"):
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


def box(name, u0, u1, v0, v1, z0, z1):
    return prism(name, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1)


# ------------------------------------------------------------------------------------------------ build
g = ground_min(OUTLINE)
prism("M_Body_W", BODY_W, g, ROOF_W + LIFT)
prism("M_Body_E", BODY_E, g, ROOF_E + LIFT)
prism("M_LightwellRoof", [(SPINE_E, NOTCH_S), (NOTCH_E, NOTCH_S), (NOTCH_E, SE_N), (SPINE_E, SE_N)], g,
      LIGHTWELL + LIFT)
ring("M_Parapet", OUTLINE, PAR_W, ROOF_E - 0.3, PARAPET + LIFT)
for name, u0, u1, v0, v1, top in PH_BOXES:
    box(name, u0, u1, v0, v1, ROOF_E - 0.3, top + LIFT)
for name, s0, s1, t0, t1, top in PH_ANNEX:
    prism(name, [ST(s0, t0), ST(s1, t0), ST(s1, t1), ST(s0, t1)], ROOF_E - 0.3, top + LIFT)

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
print("J1", J1, "J2", J2, "A_SE", A_SE, "A_NE", A_NE, "A_NW", A_NW)
bpy.ops.wm.save_mainfile()
