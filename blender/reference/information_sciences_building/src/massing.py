"""Information Sciences Building (University of Pittsburgh), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/information_sciences_building.blend \
        --python blender/reference/information_sciences_building/src/massing.py

Rebuilds INFORMATION_SCIENCES_BUILDING > INFORMATION_SCIENCES_BUILDING_MASSING and saves the .blend.
Not a CMU building (cmu:false).  OSM way/154905396, 135 N Bellefield Ave.  Tasso Katselas, brutalist, built 1965 for
the American Institute for Research, bought by Pitt 1968.  Floors 1-8 plus G1/G2 (Pitt safety handbook).

Plan frame TH = 19.2 deg CCW from east (fitted on the lidar roof edges; the OSM outline is at 18.83), origin at world
(-610, 264):  u runs ENE (the long axis, Bellefield Ave front at +u), v runs NNW.
    x = OX + u cos TH - v sin TH,   y = OY + u sin TH + v cos TH
Every number is from the 2024 USGS 3DEP lidar points (ref.json) unless marked EST (estimated from Nov 2024 Street View
and Google 3D obliques; the lidar cannot see under the cantilevered upper floors).  See NOTES.md.

  M_Top          recessed top floor + roof (roof membrane 39.50), CORE line, 36.25 .. 39.50
  M_Boxes        the precast window-box layer of floors 4-7 (staggered boxes + fins; solid here), OUT line, 23.95 .. 36.30
  M_Slab         heavy projecting floor slab under the first box row, OUT line, 23.30 .. 24.00 (top from lidar)
  M_Band         band floor: solid spandrel with a clerestory ribbon over it (EST), 0.5 m behind OUT, 20.50 .. 23.35
  M_Base         two-storey recessed base (entrance level + one floor, EST), 1.0 m inside CORE, ground .. 20.55
  M_Plinth_E     entrance landing on the Bellefield (east) side under the overhang (14.05; ramp: facade pass)
  M_Landing_E    the landing beyond the overhang (lidar 13.6-14.4)
  M_Exit_E       concrete block south of the entrance, door at sidewalk level ("EXIT"), top 15.6 (lidar)
  M_Pent_Lo/Hi   mechanical penthouse (41.80 / 44.65) with a raised west strip (45.15)
  M_Unit_SW/E/N  rooftop units 42.20 / 42.10 / 40.50
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/information_sciences_building/ref.json"
SLUG_COLL = "INFORMATION_SCIENCES_BUILDING"

TH = math.radians(19.2)
C, S = math.cos(TH), math.sin(TH)
OX, OY = -610.0, 264.0


def W(u, v):
    return (OX + u * C - v * S, OY + u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers (lidar)
# CORE: the roof (39.5) edge = the window wall line of the upper floors (1st/99th pct of roof points per strip)
CORE = (-17.80, 17.20, -10.45, 10.87)
# OUT: the face of the precast window boxes (ring of box tops at 36.3 m; 1st/99th pct + 0.05 for point spacing)
OUT = (-18.90, 18.40, -11.50, 12.05)
Z_ROOF = 39.50                 # roof membrane (quadrant medians 39.46-39.54)
Z_RING = 36.30                 # top of the top row of window boxes (all four sides 36.3-36.4)
Z_SLAB_TOP = 24.00             # lowest horizontal ledge seen by the lidar (23.5-24.0 on N and E)
Z_SLAB_BOT = 23.30             # EST: heavy slab depth ~0.7 m (Street View)
Z_BAND_BOT = 20.50             # EST: band floor spandrel underside = base soffit (Street View proportions, 3.0 m floors)
BAND_SET = 0.50                # EST: band spandrel face behind the box face
BASE_SET = 1.00                # EST: base walls 1.0 m inside CORE (2+ m under the box face; raked piers: facade pass)
Z_LANDING = 14.05              # entrance landing: class-1 points 13.6-14.4 at u 18.5-21, v -2.5..3 (street 12.2-12.5)
PLINTH_E = (CORE[1] - BASE_SET - 0.05, 19.40, -9.0, 9.9)      # EST extent: the landing under the overhang
LANDING_E = (19.35, 21.00, -2.60, 3.00)                         # landing beyond the overhang (lidar)
EXIT_E = (18.60, 22.20, -6.20, -2.60, 15.60)                    # exit block south of the entrance: lidar 15.0-16.0

PENT_LO = (-8.80, 7.95, -2.75, 2.75, 41.80)
PENT_HI = (-5.75, 3.75, -2.65, 2.60, 44.65)
PENT_HI_W = (-5.75, -4.75, -2.65, 2.60, 45.15)
UNITS = {
    "M_Unit_SW": (-12.30, -10.00, -5.90, -1.80, 42.20),
    "M_Unit_E": (10.20, 11.50, 4.00, 5.45, 42.10),
    "M_Unit_N": (-0.30, 1.60, 6.70, 7.40, 40.50),
}

MATS = {
    "MAT_Concrete": (0.62, 0.61, 0.58, 1),
    "MAT_RoofMembrane": (0.55, 0.55, 0.53, 1),
    "MAT_Paving": (0.60, 0.58, 0.54, 1),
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


def inset(r, d):
    return (r[0] + d, r[1] - d, r[2] + d, r[3] - d)


# ------------------------------------------------------------------------------------------------ the tower
box("M_Top", *CORE, Z_RING - 0.05, Z_ROOF)
box("M_Boxes", *OUT, Z_SLAB_TOP - 0.05, Z_RING)
box("M_Slab", *OUT, Z_SLAB_BOT, Z_SLAB_TOP)
box("M_Band", *inset(OUT, BAND_SET), Z_BAND_BOT, Z_SLAB_BOT + 0.05)
base = inset(CORE, BASE_SET)
box("M_Base", *base, gz(rect(*base)), Z_BAND_BOT + 0.05)
box("M_Plinth_E", *PLINTH_E, gz(rect(*PLINTH_E)), Z_LANDING, "MAT_Concrete", "MAT_Paving")
box("M_Landing_E", *LANDING_E, gz(rect(*LANDING_E)), Z_LANDING, "MAT_Concrete", "MAT_Paving")
box("M_Exit_E", *EXIT_E[:4], gz(rect(*EXIT_E[:4])), EXIT_E[4], "MAT_Concrete", "MAT_Paving")

# ------------------------------------------------------------------------------------------------ roof
box("M_Pent_Lo", *PENT_LO[:4], Z_ROOF - 0.1, PENT_LO[4])
box("M_Pent_Hi", *PENT_HI[:4], PENT_LO[4] - 0.1, PENT_HI[4])
box("M_Pent_Hi_W", *PENT_HI_W[:4], PENT_HI[4] - 0.1, PENT_HI_W[4])
for n, (a, b, c, d, top) in UNITS.items():
    box(n, a, b, c, d, Z_ROOF - 0.1, top)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} tris")
(Path(__file__).resolve().parent / "_plan.json").write_text(json.dumps(PLAN))
bpy.ops.wm.save_mainfile()
