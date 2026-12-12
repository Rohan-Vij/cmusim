"""Rand Building (4570 Fifth Ave at S Craig St, Oakland), massing (PASS 1).
Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/rand_building.blend \
        --python blender/reference/rand_building/src/massing.py

Rebuilds RAND_BUILDING > RAND_BUILDING_MASSING and saves the .blend. Not a CMU building (cmu:false; CMU's
SEI only leases space). OSM way/44150736 (building=office, 6 levels, operator University of Pittsburgh).
Class-A office building completed 2006 (Elmhurst Group; RAND Corporation anchor), ~110,000 sf.

Plan frame TH = 5.23 deg (CCW from east): u runs ENE along Henry St / the south wall, v runs NNW.
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
The Fifth Ave (north) wall is skewed a further 4.44 deg: v = 0.0776 u + b.
Every number is a robust fit on the 2024 USGS 3DEP points (src/fit_edges.py and the inline numpy queries
written up in NOTES.md): 1st/99th percentile of roof-level points per wall, pushed out by EDGE.

Form: a 6-storey flat-roofed block.
  * Floors G-5 (ground to the ledge at 29.9) of the Fifth Ave (N) and S Craig St (E) precast facades stand
    0.95 m proud of the 6th floor (wall points at d = +0.9 m from z 10 to 29, d = 0 at z 32).
  * The NE corner (Fifth & Craig) is a full-height curved glass drum: quarter circle r = 10.0 m centred at
    (u -293.7, v 217.69), tangent to the lower N and E facade planes, running to the roof (crown 34.35).
  * The NW corner steps in twice (v 218.5 then 222.9), and the SE corner (Henry & Craig) steps twice
    (u -288.6 then -286.2) before the E wall: both are glazed corners in the imagery, flush full height.
  * Roof membrane 33.78; S/W parapet coping 34.08; N/E roof edge ~33.85 (no real parapet).
  * Penthouse: an open-top mechanical screen enclosure (top 39.55) with a unit inside (39.3), and a solid
    lower machine room east of it (37.35). Rooftop units ~35.2-35.6.

  M_Lower      floors G-5, lower outline (incl. the drum), ground .. 29.9
  M_Top        6th floor, set-back outline (incl. the drum), 29.9 .. 33.78
  M_Parapet_*  coping strips on the S and W walls and the NW step walls, top 34.08
  M_DrumCrown  0.35 m fascia band along the drum's roof edge, top 34.35
  M_PH_*       penthouse screen ring / inner unit / machine room
  M_RTU_*      rooftop units
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/rand_building"
REF = HERE / "ref.json"
SLUG_COLL = "RAND_BUILDING"

TH = math.radians(5.23)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
LIFT = 0.03          # DSM (max surface) reads a few cm above the point medians on flat roofs
EDGE = 0.10          # roof points stop ~0.1 m inside the wall face
K_N = 0.0776         # Fifth Ave wall slope in (u, v)
B_TOP = 249.56 + EDGE          # 6th-floor N wall: v = K_N u + B_TOP   (roof-edge p99 line + EDGE)
B_LOW = 249.56 + 0.95          # floors G-5 N wall (wall points d = +0.9..+1.0)
S_V = 183.55                   # south wall (Henry St side)
W_U = -329.45                  # west wall
NW1_V, NW1_U = 218.50, -324.25     # NW step 1: north wall of the west strip, and its east end
NW2_V, NW2_U = 222.90, -320.80     # NW step 2
SE1_U, SE1_V = -288.60, 186.00     # SE step 1 (east wall of the southmost strip, its north end)
SE2_U, SE2_V = -286.20, 192.60     # SE step 2
E_TOP = -284.50                # 6th-floor E wall (roof-edge p99 -284.6 + EDGE)
E_LOW = -283.70                # floors G-5 E wall (wall points -283.6..-283.8)
DRUM_C = (-293.70, 217.69)     # NE corner drum centre, radius DRUM_R (fit to 411 wall points, median |d| 0.16)
DRUM_R = 10.0
DRUM_SEG = 14

LEDGE = 29.90        # top of floors G-5 / 6th-floor set-back terrace (ledge points 29.8-30.05)
ROOF = 33.78
PARAPET = 34.08
CROWN = 34.35

# penthouse / roof objects: name, u0, u1, v0, v1, top
PH_BOXES = [
    ("M_PH_MachineRoom", -302.30, -292.76, 200.60, 209.35, 37.35),
    ("M_PH_Unit", -308.80, -304.25, 203.40, 207.12, 39.30),
    ("M_RTU_1", -319.25, -316.50, 209.00, 214.40, 35.20),
    ("M_RTU_2", -314.25, -312.75, 209.00, 211.80, 35.32),
    ("M_RTU_3", -311.15, -309.00, 209.00, 214.30, 35.39),
    ("M_RTU_4a", -309.45, -305.85, 196.10, 198.50, 35.60),
    ("M_RTU_4b", -304.70, -301.25, 196.00, 197.75, 35.62),
    ("M_RTU_5", -298.85, -296.60, 196.25, 200.00, 34.83),
    ("M_RTU_6", -311.50, -309.20, 197.70, 199.40, 35.46),
]
SCREEN = (-311.35, -302.20, 201.15, 209.35, 39.55, 0.35)   # u0, u1, v0, v1, top, wall thickness

MATS = {
    "MAT_PrecastLight": (0.74, 0.71, 0.65, 1),       # cream precast panels (Fifth / Craig / Henry facades)
    "MAT_RoofMembraneDark": (0.16, 0.16, 0.17, 1),   # shared name: dark flat roofs
    "MAT_Concrete": (0.62, 0.61, 0.58, 1),           # shared name: coping, ledges
    "MAT_MetalPanelDark": (0.20, 0.27, 0.28, 1),     # dark teal-grey penthouse / screen panels
}


def n_line(u, b):
    return K_N * u + b


def drum(n=DRUM_SEG):
    """arc points from the N tangent point (top) clockwise to the E tangent point"""
    cu, cv = DRUM_C
    return [(cu + DRUM_R * math.sin(a), cv + DRUM_R * math.cos(a))
            for a in np.linspace(0.0, math.pi / 2, n + 1)]


ARC = drum()
LOWER = [
    (W_U, S_V), (SE1_U, S_V), (SE1_U, SE1_V), (SE2_U, SE1_V), (SE2_U, SE2_V),
    (E_LOW, SE2_V), *reversed(ARC),             # E wall up to the drum, round the drum to the N tangent
    (NW2_U, n_line(NW2_U, B_LOW)), (NW2_U, NW2_V), (NW1_U, NW2_V), (NW1_U, NW1_V), (W_U, NW1_V),
]
TOP = [
    (W_U, S_V), (SE1_U, S_V), (SE1_U, SE1_V), (SE2_U, SE1_V), (SE2_U, SE2_V),
    (E_TOP, SE2_V), (E_TOP, DRUM_C[1]), *reversed(ARC), (DRUM_C[0], n_line(DRUM_C[0], B_TOP)),
    (NW2_U, n_line(NW2_U, B_TOP)), (NW2_U, NW2_V), (NW1_U, NW2_V), (NW1_U, NW1_V), (W_U, NW1_V),
]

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


def finish(name, bm, top_mat="MAT_RoofMembraneDark", side_mat="MAT_PrecastLight"):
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


def prism(name, poly, z0, z1, top_mat="MAT_RoofMembraneDark", side_mat="MAT_PrecastLight"):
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


def band(name, path, d, z0, z1, top_mat="MAT_Concrete", side_mat="MAT_Concrete"):
    """closed strip of width d on the LEFT of an open polyline (left = inside for a CCW outline)"""
    inner = []
    n = len(path)
    for i in range(n):
        a = Vector(path[max(i - 1, 0)])
        b = Vector(path[min(i + 1, n - 1)])
        t = (b - a).normalized()
        nl = Vector((-t.y, t.x))
        if 0 < i < n - 1:     # miter on interior vertices
            t1 = (Vector(path[i]) - Vector(path[i - 1])).normalized()
            t2 = (Vector(path[i + 1]) - Vector(path[i])).normalized()
            nm = (Vector((-t1.y, t1.x)) + Vector((-t2.y, t2.x))).normalized()
            nl = nm / max(nm.dot(Vector((-t1.y, t1.x))), 0.3)
        p = Vector(path[i]) + nl * d
        inner.append((p.x, p.y))
    poly = list(path) + list(reversed(inner))
    return prism(name, poly, z0, z1, top_mat, side_mat)


def box(name, u0, u1, v0, v1, z0, z1, top_mat="MAT_RoofMembraneDark", side_mat="MAT_MetalPanelDark"):
    return prism(name, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, top_mat, side_mat)


def ring_box(name, u0, u1, v0, v1, t, z0, z1, mat="MAT_MetalPanelDark"):
    """open-top rectangular screen wall of thickness t (closed solid: outer, inner, top, bottom)"""
    outer = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    inner = [(u0 + t, v0 + t), (u1 - t, v0 + t), (u1 - t, v1 - t), (u0 + t, v1 - t)]
    PLAN[name] = outer
    bm = bmesh.new()
    ol = [bm.verts.new((u, v, z0)) for u, v in outer]
    oh = [bm.verts.new((u, v, z1)) for u, v in outer]
    il = [bm.verts.new((u, v, z0)) for u, v in inner]
    ih = [bm.verts.new((u, v, z1)) for u, v in inner]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((ol[i], ol[j], oh[j], oh[i]))
        bm.faces.new((ih[i], ih[j], il[j], il[i]))
        bm.faces.new((oh[i], oh[j], ih[j], ih[i]))
        bm.faces.new((il[i], il[j], ol[j], ol[i]))
    return finish(name, bm, mat, mat)


# ------------------------------------------------------------------------------------------------ build
g = ground_min(LOWER)
prism("M_Lower", LOWER, g, LEDGE + LIFT, top_mat="MAT_Concrete")
prism("M_Top", TOP, LEDGE, ROOF + LIFT)
# coping on the S and W walls and the NW step walls (CCW order so the strip lies inside)
band("M_Parapet_SW", [(W_U, NW1_V), (W_U, S_V), (SE1_U, S_V)], 0.30, ROOF - 0.2, PARAPET + LIFT)
band("M_Parapet_NW", [(NW2_U, NW2_V), (NW1_U, NW2_V), (NW1_U, NW1_V), (W_U, NW1_V)], 0.30,
     ROOF - 0.2, PARAPET + LIFT)
# fascia band along the drum's roof edge
band("M_DrumCrown", list(reversed(ARC)), 0.35, ROOF - 0.2, CROWN + LIFT)
ring_box("M_PH_Screen", *SCREEN[:4], SCREEN[5], ROOF - 0.2, SCREEN[4] + LIFT)
for name, u0, u1, v0, v1, top in PH_BOXES:
    box(name, u0, u1, v0, v1, ROOF - 0.2, top + LIFT)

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
print("drum N tangent (u,v):", tuple(round(c, 2) for c in ARC[0]), " E tangent:", tuple(round(c, 2) for c in ARC[-1]))
bpy.ops.wm.save_mainfile()
