"""Bellefield Towers (100 N Bellefield Ave / Fifth Ave, Pittsburgh), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bellefield_towers.blend \
        --python blender/reference/bellefield_towers/src/massing.py

Rebuilds BELLEFIELD_TOWERS > BELLEFIELD_TOWERS_MASSING and saves the .blend.  Not a CMU building (cmu:false).
OSM way/104205387.  Mid-1980s office tower (National Development Corp.) on the site of the 1889 Bellefield
Presbyterian Church, whose bell tower (OSM way/104206036, separate building) stands free 1.5-2 m in front of the
curved SW corner and is NOT part of this model.

Plan frame TH = 18.8 deg (CCW from east): u runs along the north wall (ESE), v along the N Bellefield Ave (west)
wall (NNW).  x = u cos TH - v sin TH,  y = u sin TH + v cos TH.  Every number is a fit on the 2024 USGS 3DEP
points (src/edges.py, src/fit_curve.py, src/rot_grid.py).  Wall lines are the outermost roof returns + ~0.1 m.

  M_Body        main 8-storey slab to the main roof 41.02: W wall u -444.85, E wall u -423.50, N wall v 420.65,
                straight S wall (Fifth Ave, ~E-W in world) v = 363.05 - 0.243 (u + 423.50), and a R 14.75 arc
                (centre u -430.10, v 379.85) joining the W wall to the S wall: the rounded Fifth / Bellefield corner.
  M_Parapet     0.7 m parapet ring on the whole slab edge, top 42.56 (points 42.35-42.60).
  (facade pass) M_Body is the slab above the 20.60 soffit only; M_BodyMid / M_BodyBaseHi / M_BodyBaseLo under it
                have the curved lobby, the colonnade terrace and the garage porch / vehicle bay cut back (NOTES.md).
  Wall materials: M_Core, M_Overrun and M_LowSE_* are maroon-brown brick (MAT_BrickRed, as webster_hall).
  M_Core        taller east block (stair / elevator core and mechanical floor), u -430.85..-418.45 (projects 5 m
                past the slab's E wall), v 378.75..405.65, roof 45.55, rounded SW corner R 4; from the ground.
  M_Overrun     elevator overrun on the core, top 50.0.   M_Deck / M_Unit: raised NE deck 43.1 and a unit 43.9.
  M_LowNorth    2-storey north wing to 18.02, v 420.65..428.55 (the Webster Hall garage abuts it at v ~429).
  M_LowEast*    1-2 storey strip along the slab's E wall north of the core (19.45 / 17.9).
  M_LowSE*      low block on the slab's E wall at the Fifth Ave end (15.42 / 18.22): continues east (4.5 m) as
                Webster Hall's hero M_WestAnnex, so it stops at u -418.75 (Webster's PASS_W).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/bellefield_towers"
REF = HERE / "ref.json"
SLUG_COLL = "BELLEFIELD_TOWERS"

TH = math.radians(18.8)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


LIFT = 0.03                       # DSM (max surface) reads a few cm above the point medians on flat roofs

# ------------------------------------------------------------------------------------------------ numbers
UW, UE, VN = -444.85, -423.50, 420.65        # slab W / E / N walls
VSE, KS = 363.05, -0.243                     # S wall: v = VSE + KS (u - UE)
ARC_R, ARC_CU, ARC_CV = 14.75, -430.10, 379.85
ROOF = 41.02 + LIFT                          # main roof (points p5 40.94, med 41.02, p95 41.09)
PARAPET_TOP = 42.56 + LIFT                   # parapet crown (W 42.56, N 42.53)
PARAPET_W = 0.70                             # crown returns span 0.75 m in from the wall line

CORE = dict(u0=-430.85, u1=-418.45, v0=378.75, v1=405.65, r=4.0, top=45.62 + LIFT)   # export pass: DSM median 45.66
CORE_BASE_TOP, CORE_BASE_U1 = 12.75, -418.75   # export pass: below Webster's passage roof stop at its PASS_W line
TOPS = [
    # name, u0, u1, v0, v1, top
    ("M_Overrun", -425.60, -423.40, 393.90, 399.40, 50.00),   # returns 48.6-50.5, med 49.85
    ("M_Deck", -429.00, -424.10, 406.30, 415.80, 43.09),      # raised NE deck / screened plant
    ("M_Unit", -433.60, -430.40, 406.20, 409.40, 43.89),
]
LOWS = [
    # name, u0, u1, v0, v1, top
    ("M_LowNorth", UW, -418.55, VN, 428.55, 18.02),
    ("M_LowEast_S", UE, -418.75, CORE["v1"], 411.60, 19.44),     # u1 -418.75: stop at Webster's PASS_W
    ("M_LowEast_N", UE, -418.75, 411.60, VN, 17.90),
    ("M_LowSE_S", UE, -418.75, 365.60, 371.10, 15.42),
    ("M_LowSE_N", UE, -418.75, 371.10, CORE["v0"], 18.22),
]

MATS = {
    "MAT_PrecastTan": (0.80, 0.76, 0.68, 1),        # cream/tan precast spandrel bands and tile walls (Street View)
    "MAT_RoofMembraneDark": (0.17, 0.17, 0.18, 1),  # shared name: dark flat roofs
    "MAT_BrickRed": (0.45, 0.20, 0.15, 1),          # shared with webster_hall: the maroon-brown core / vestibule brick
}
BRICK_OBJS = {"M_Core", "M_CoreBase", "M_Overrun", "M_LowSE_S", "M_LowSE_N"}

# ---- facade pass (Street View Nov/Dec 2024): the slab is carried on round columns over a recessed lobby along the
# curve and the south part of the N Bellefield wall, and over a recessed colonnade terrace on top of the 2-storey
# parking podium further north. The massing renders and is the collider's exact core, so those recesses are cut here.
ZS = 20.60                 # slab soffit (bottom of the band under the lowest ribbon row)
Z_POD = 18.02 + LIFT       # podium / terrace top = M_LowNorth roof
Z_GAR = 13.70              # garage porch head ("CLEARANCE" header)
INSET = 2.50               # lobby / colonnade wall behind the slab face
POD_S = 397.5              # south end of the podium on the W wall (v)
GAR_PORCH = (398.8, 414.6, 1.5)   # v0, v1, depth: covered porch at the garage mouth
GAR_BAY = (405.6, 414.6, 6.0)     # vehicle entrance (dark bay)

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(poly, buf=1.0):
    us = [p[0] for p in poly]
    vs = [p[1] for p in poly]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 24):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 24):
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


def finish(name, bm):
    """bm in (u, v, z): to world, recalc normals, materials by normal (walls precast / brick, tops membrane), link."""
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
        f.material_index = 1 if f.normal.z > 0.98 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    wall = "MAT_BrickRed" if name in BRICK_OBJS else "MAT_PrecastTan"
    for n in (wall, "MAT_RoofMembraneDark"):
        me.materials.append(bpy.data.materials[n])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def prism(name, poly, z0, z1):
    """CCW polygon [(u, v), ...] extruded z0..z1 (closed)."""
    PLAN[name] = [W(u, v) for u, v in poly]
    bm = bmesh.new()
    lo = [bm.verts.new((u, v, z0)) for u, v in poly]
    hi = [bm.verts.new((u, v, z1)) for u, v in poly]
    n = len(poly)
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return finish(name, bm)


def ring(name, outer, inner, z0, z1):
    """closed ring solid between two CCW polygons with matching vertices (inner = outer offset inward)."""
    bm = bmesh.new()
    n = len(outer)
    ob_, oh = [bm.verts.new((u, v, z0)) for u, v in outer], [bm.verts.new((u, v, z1)) for u, v in outer]
    ib, ih = [bm.verts.new((u, v, z0)) for u, v in inner], [bm.verts.new((u, v, z1)) for u, v in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob_[i], ob_[j], oh[j], oh[i]))      # outer face
        bm.faces.new((ib[j], ib[i], ih[i], ih[j]))        # inner face
        bm.faces.new((oh[i], oh[j], ih[j], ih[i]))        # crown
        bm.faces.new((ob_[j], ob_[i], ib[i], ib[j]))      # underside
    return finish(name, bm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def offset_convex(poly, d):
    """inward offset of a convex CCW polygon by d (miter joins)."""
    n = len(poly)
    lines = []
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        tx, ty = bx - ax, by - ay
        L = math.hypot(tx, ty)
        nx, ny = -ty / L, tx / L                       # left normal = inward for CCW
        lines.append(((ax + nx * d, ay + ny * d), (tx / L, ty / L)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        if abs(den) < 1e-9:
            out.append(q)                              # collinear edges: the offset start point
            continue
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + r[0] * t, p[1] + r[1] * t))
    return out


# ------------------------------------------------------------------------------------------------ slab outline
def south_v(u):
    return VSE + KS * (u - UE)


# arc from the W-wall tangent (180 deg) round to the S-wall tangent (outward normal of the S wall)
a_end = math.degrees(math.atan2(-1.0, KS)) + 360.0      # ~256.3
NSEG = 12
arc = [(ARC_CU + ARC_R * math.cos(math.radians(a)), ARC_CV + ARC_R * math.sin(math.radians(a)))
       for a in np.linspace(180.0, a_end, NSEG + 1)]
slab = [(UE, south_v(UE)), (UE, VN), (UW, VN)] + arc

g_body = ground_min(slab)
body = prism("M_Body", slab, ZS, ROOF)                      # the slab above the soffit
PLAN["M_Body"] = [W(u, v) for u, v in slab]
inner_arc = [(ARC_CU + (ARC_R - INSET) * math.cos(math.radians(a)), ARC_CV + (ARC_R - INSET) * math.sin(math.radians(a)))
             for a in np.linspace(180.0, a_end, NSEG + 1)]
SE, NE = (UE, south_v(UE)), (UE, VN)
mid = [SE, NE, (UW + INSET, VN)] + inner_arc + [arc[-1]]
base_hi = [SE, NE, (UW, VN), (UW, POD_S), (UW + INSET, POD_S)] + inner_arc + [arc[-1]]
pv0, pv1, pd = GAR_PORCH
bv0, bv1, bd = GAR_BAY
base_lo = [SE, NE, (UW, VN), (UW, bv1), (UW + bd, bv1), (UW + bd, bv0), (UW + pd, bv0), (UW + pd, pv0), (UW, pv0),
           (UW, POD_S), (UW + INSET, POD_S)] + inner_arc + [arc[-1]]
prism("M_BodyMid", mid, Z_POD, ZS)                          # colonnade / lobby storey behind the columns
prism("M_BodyBaseHi", base_hi, Z_GAR, Z_POD)                 # podium over the garage mouth; lobby behind the arcade
prism("M_BodyBaseLo", base_lo, g_body, Z_GAR)                # with the garage porch and vehicle bay cut out
inner = offset_convex(slab, PARAPET_W)
ring("M_Parapet", slab, inner, ROOF - 0.10, PARAPET_TOP)

# ------------------------------------------------------------------------------------------------ core block
c = CORE
core = [(c["u1"], c["v0"]), (c["u1"], c["v1"]), (c["u0"], c["v1"])]
for a in np.linspace(180.0, 270.0, 5):                  # rounded SW corner
    core.append((c["u0"] + c["r"] + c["r"] * math.cos(math.radians(a)),
                 c["v0"] + c["r"] + c["r"] * math.sin(math.radians(a))))
# export pass: the core runs 0.3 m into Webster Hall's M_WestPassage (u -418.75..-418.45) below that passage's
# roof (12.75); its base stops at the PASS_W line and the full-width core starts above it
core_base = [(CORE_BASE_U1, p[1]) if abs(p[0] - c["u1"]) < 1e-6 else p for p in core]
prism("M_CoreBase", core_base, ground_min(core), CORE_BASE_TOP)
prism("M_Core", core, CORE_BASE_TOP, c["top"])

for name, u0, u1, v0, v1, top in TOPS:
    prism(name, rect(u0, u1, v0, v1), ROOF - 0.3, top + LIFT)
PLAN["M_Arc"] = [list(p) for p in arc]
PLAN["M_InnerArc"] = [list(p) for p in inner_arc]

for name, u0, u1, v0, v1, top in LOWS:
    p = rect(u0, u1, v0, v1)
    prism(name, p, ground_min(p), top + LIFT)

# box-projected UVs (1 unit = 1 m) on every massing mesh
for o in coll.objects:
    me = o.data
    uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)

for o in coll.objects:
    o["cm_part"] = "massing"
(HERE / "src" / "_plan.json").write_text(json.dumps(PLAN))
tris = sum(len(p.vertices) - 2 for o in coll.objects for p in o.data.polygons)
print(f"MASSING {len(coll.objects)} objects, {tris} tris, body ground {g_body:.2f}")
bpy.ops.wm.save_mainfile()
