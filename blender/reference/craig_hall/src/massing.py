"""Craig Hall (University of Pittsburgh, 200 S Craig St), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_hall.blend \
        --python blender/reference/craig_hall/src/massing.py

Rebuilds CRAIG_HALL > CRAIG_HALL_MASSING and saves the .blend.  Not a CMU building (cmu:false).  OSM way/154387896,
building=university, building:levels=5, operator University of Pittsburgh.  Pitt office building (HR / payroll /
University Communications), acquired by Pitt 1988, "Modern" (Wikipedia list of Pitt buildings).  Five storeys: a
recessed ground floor under four cantilevered office floors clad in grey precast bands with red-framed ribbon windows
on S Craig St (east) and Henry St (north); the west wall (parking lot towards UTDC) is plain orange-red brick.

Plan frame TH = 6.2249 deg CCW from east (the OSM outline's long edges; the lidar edges are straight in it), origin at
world (0, 0):  u runs east (along Henry St), v runs north (along S Craig St).
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH
Every number is from the 2024 USGS 3DEP lidar points (ref.json) unless marked EST (estimated from Street View,
Sep 2026 / Nov 2024 / Nov 2020; the lidar cannot see under the cantilevered upper floors).  See NOTES.md.
The OSM outline sits ~0.9 m south and ~0.4 m east of the lidar roof (lidar used).

  M_Upper        four office floors over the recessed ground floor, WALL line, soffit 11.45 (EST) .. roof 26.00
  M_Base         ground floor, set back 3.0 m (EST) from the N (Henry St) and E (S Craig St) faces, flush W and S
  M_Pent_SW      low mechanical penthouse / screened plant at the SW, 27.62
  M_Pent_W       west mechanical penthouse 29.43 (flush with the west wall), M_Stack exhaust stack on it 34.00
  M_Pent_WN      low penthouse north of it 28.62
  M_Pent_M*      middle penthouse (elevator / stair): low west strip 28.53, main block 29.96 (L-shaped)
  M_Vent         small vent box 27.57
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/craig_hall/ref.json"
SLUG_COLL = "CRAIG_HALL"

TH = math.radians(6.2249)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


LIFT = 0.02                    # DSM (max surface) reads a few cm above the point medians on flat roofs

# ------------------------------------------------------------------------------------------------ numbers (lidar)
# WALL: outermost roof returns per 2 m strip + ~0.1 m (W -316.03, E -281.69, S 144.26, N 174.69)
WALL = (-316.10, -281.65, 144.20, 174.75)
Z_ROOF = 25.98 + LIFT          # main roof: points p5 25.93, median 25.98, p95 26.04; no raised parapet (edges 26.0)
Z_SOFFIT = 11.45               # EST: underside of the cantilevered office floors, ~4.5 m over the Craig St sidewalk
BASE_SET_N = 3.0               # EST: ground floor (lobby glass, garage portal, columns) behind the Henry St face
BASE_SET_E = 3.0               # EST: ground floor behind the Craig St face (terrace / areaway in front)

ROOFTOP = [
    # name, u0, u1, v0, v1, top, wall material
    ("M_Pent_SW", -315.70, -303.90, 145.85, 151.75, 27.60 + LIFT, "MAT_MetalPanel"),
    ("M_Pent_W", -316.10, -307.30, 151.90, 160.10, 29.41 + LIFT, "MAT_MetalPanel"),
    ("M_Pent_WN", -314.50, -308.75, 160.10, 163.10, 28.60 + LIFT, "MAT_MetalPanel"),
    ("M_Pent_M_W", -301.15, -299.55, 160.65, 165.70, 28.51 + LIFT, "MAT_MetalPanel"),
    ("M_Pent_M", -299.60, -293.60, 160.35, 166.05, 29.94 + LIFT, "MAT_MetalPanel"),
    ("M_Pent_M_N", -298.55, -293.65, 166.00, 167.30, 29.94 + LIFT, "MAT_MetalPanel"),
    ("M_Vent", -305.05, -303.90, 162.45, 163.75, 27.55 + LIFT, "MAT_MetalGrey"),
]
STACK = ("M_Stack", -315.95, -314.30, 151.95, 153.55, 33.98 + LIFT)   # points 31.97-34.10, median 33.93

MATS = {
    "MAT_Concrete": (0.62, 0.61, 0.58, 1),          # grey precast bands (Street View); facade pass re-materials
    "MAT_RoofMembrane": (0.78, 0.78, 0.76, 1),      # light grey / white roof (Google top-down)
    "MAT_MetalPanel": (0.66, 0.66, 0.64, 1),
    "MAT_MetalGrey": (0.45, 0.46, 0.47, 1),
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def dem_at(u, v):
    x, y = W(u, v)
    i = min(max(int(round((x - X0) / CELL)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / CELL)), 0), NY - 1)
    return float(DZ[j, i])


def gz(ring, buf=1.0):
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    best = min(dem_at(u, v) for u in np.linspace(min(us) - buf, max(us) + buf, 24)
               for v in np.linspace(min(vs) - buf, max(vs) + buf, 24))
    return best - 0.6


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
        bsdf.inputs["Roughness"].default_value = 0.85

PLAN = {}


def finish(name, bm, wall_mat, roof_mat, roof_min_nz=0.3):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > roof_min_nz else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_Concrete", roof_mat="MAT_RoofMembrane"):
    ring = rect(u0, u1, v0, v1)
    PLAN[name] = [W(u, v) for u, v in ring]
    bm = bmesh.new()
    lo = [bm.verts.new((*W(u, v), z0)) for u, v in ring]
    hi = [bm.verts.new((*W(u, v), z1)) for u, v in ring]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return finish(name, bm, wall_mat, roof_mat)


# ------------------------------------------------------------------------------------------------ the building
box("M_Upper", *WALL, Z_SOFFIT, Z_ROOF)
base = (WALL[0], WALL[1] - BASE_SET_E, WALL[2], WALL[3] - BASE_SET_N)
box("M_Base", *base, gz(rect(*base)), Z_SOFFIT + 0.05)

# ------------------------------------------------------------------------------------------------ roof
for n, a, b, c, d, top, wm in ROOFTOP:
    box(n, a, b, c, d, Z_ROOF - 0.1, top, wm)
n, a, b, c, d, top = STACK
box(n, a, b, c, d, 29.43 + LIFT - 0.1, top, "MAT_MetalGrey", "MAT_MetalGrey")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} tris")
(Path(__file__).resolve().parent / "_plan.json").write_text(json.dumps(PLAN))
bpy.ops.wm.save_mainfile()
