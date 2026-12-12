"""Bellefield Presbyterian Church bell tower (Fifth Ave / N Bellefield Ave, Pittsburgh), massing (PASS 1).
Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bellefield_church_tower.blend \
        --python blender/reference/bellefield_church_tower/src/massing.py

Rebuilds BELLEFIELD_CHURCH_TOWER > BELLEFIELD_CHURCH_TOWER_MASSING and saves the .blend. Not CMU (cmu:false).
OSM way/104206036. Free-standing Gothic sandstone bell tower (Frederick J. Osterling, 1889), all that was kept of
Bellefield Presbyterian Church when Bellefield Towers (hero `bellefield_towers`) replaced it in the mid-1980s. It
stands 1.6-1.7 m clear of that hero's curved SW corner (nearest: its slab / ribbon edge at 20.6 m and up).

Plan frame TH = 20.0 deg CCW from east, origin O = world (-539.40, 203.00). u runs ENE along the Fifth Ave (S) face,
v runs NNW along the N Bellefield Ave (W) face.  x = Ox + u cos TH - v sin TH,  y = Oy + u sin TH + v cos TH.
Numbers are fits on the 2024 USGS 3DEP points (src/lidar_grid.py top grid, src/walls.py wall returns):

  M_Shaft      square stone shaft u -3.05..3.12, v -3.42..2.62 (6.17 x 6.04 m) from below grade to the roof deck 42.80
               (inner returns 42.7-42.9).  N wall returns sit at v 2.55-2.64 from 16 to 42 m, E wall at u 2.9-3.1.
  M_Parapet    0.95 m crenellated parapet ring on the shaft edge, merlon tops 43.60 (rim returns 43.5-43.7; crenel
               returns 43.0-43.2 are left to the facade pass).
  M_Cornice    corbel-table / cornice band under the parapet, 40.95..41.35, 0.22 m proud (returns 41.1-41.4 just
               outside the N and E parapet lines).
  M_Turret     round stair turret engaged at the SW (Fifth / Bellefield) corner, centre (-2.60, -3.05), r 0.75, from
               the ground to its crown at 46.10 (16 returns 45.97-46.15 over a 1.3 m disc; the lidar maximum).
  M_Plinth     0.15 m water-table plinth to 10.70 round the base (Street View).
  M_Buttress_* stepped angle buttresses at the NW, NE and SE corners (Street View; the lidar cannot see them), two
               stages: 0.45 m proud to 15.0, 0.25 m proud to 19.0.  Heights are estimates: see NOTES.md.
Ground: DEM 10.25 at the N face falling to 9.75 at the S (Fifth Ave) face.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/bellefield_church_tower"
REF = HERE / "ref.json"
SLUG_COLL = "BELLEFIELD_CHURCH_TOWER"

TH = math.radians(20.0)
C, S = math.cos(TH), math.sin(TH)
OX, OY = -539.40, 203.00


def W(u, v):
    return (OX + u * C - v * S, OY + u * S + v * C)


LIFT = 0.03                     # DSM (max surface) reads a few cm above point medians on flat tops

# ------------------------------------------------------------------------------------------------ numbers
U0, U1, V0, V1 = -3.05, 3.12, -3.42, 2.62      # shaft faces (W, E, S, N)
ROOF = 42.80 + LIFT                            # roof deck inside the parapet
PARAPET_TOP = 43.60 + LIFT                     # merlon tops
PARAPET_W = 0.95                               # rim returns >= 43.0 form a ~1 m band (merlons 43.6, crenels 43.0-43.1)
CORNICE = (40.95, 41.35, 0.22)                 # z0, z1, projection
TURRET = dict(cu=-2.60, cv=-3.05, r=0.75, top=46.10 + LIFT, seg=16)
PLINTH = (10.70, 0.15)                         # top, projection
BUTT_W = 0.75                                  # buttress width along the face
BUTT_STAGES = [(15.0, 0.45), (19.0, 0.25)]     # (top, projection) bottom stage first

MATS = {
    "MAT_SandstoneRough": (0.62, 0.55, 0.45, 1),   # rough-faced buff / grey-brown sandstone (Street View)
    "MAT_RoofMembraneDark": (0.17, 0.17, 0.18, 1), # shared name: dark flat roofs
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(poly, buf=1.0):
    us = [p[0] for p in poly]
    vs = [p[1] for p in poly]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 16):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 16):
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
        bsdf.inputs["Roughness"].default_value = 0.9

PLAN = {}


def finish(name, bm, roof_mat=True):
    """bm in (u, v, z): to world, normals, material by normal (walls stone, flat tops membrane), link."""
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
        f.material_index = 1 if (roof_mat and f.normal.z > 0.98) else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for n in ("MAT_SandstoneRough", "MAT_RoofMembraneDark"):
        me.materials.append(bpy.data.materials[n])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def prism(name, poly, z0, z1, roof_mat=False):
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
    return finish(name, bm, roof_mat)


def ring(name, outer, inner, z0, z1):
    """closed ring solid between two CCW polygons with matching vertices."""
    PLAN[name] = [W(u, v) for u, v in outer]
    bm = bmesh.new()
    n = len(outer)
    ob_, oh = [bm.verts.new((u, v, z0)) for u, v in outer], [bm.verts.new((u, v, z1)) for u, v in outer]
    ib, ih = [bm.verts.new((u, v, z0)) for u, v in inner], [bm.verts.new((u, v, z1)) for u, v in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob_[i], ob_[j], oh[j], oh[i]))
        bm.faces.new((ib[j], ib[i], ih[i], ih[j]))
        bm.faces.new((oh[i], oh[j], ih[j], ih[i]))
        bm.faces.new((ob_[j], ob_[i], ib[i], ib[j]))
    return finish(name, bm, roof_mat=False)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def circle(cu, cv, r, seg):
    return [(cu + r * math.cos(2 * math.pi * k / seg), cv + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]


# ------------------------------------------------------------------------------------------------ build
shaft = rect(U0, U1, V0, V1)
g = ground_min(shaft)
prism("M_Shaft", shaft, g, ROOF, roof_mat=True)
ring("M_Parapet", shaft, rect(U0 + PARAPET_W, U1 - PARAPET_W, V0 + PARAPET_W, V1 - PARAPET_W),
     ROOF - 0.10, PARAPET_TOP)
cz0, cz1, cp = CORNICE
ring("M_Cornice", rect(U0 - cp, U1 + cp, V0 - cp, V1 + cp), rect(U0 + 0.1, U1 - 0.1, V0 + 0.1, V1 - 0.1), cz0, cz1)
pz, pp = PLINTH
ring("M_Plinth", rect(U0 - pp, U1 + pp, V0 - pp, V1 + pp), rect(U0 + 0.1, U1 - 0.1, V0 + 0.1, V1 - 0.1), g, pz)
t = TURRET
prism("M_Turret", circle(t["cu"], t["cv"], t["r"], t["seg"]), g, t["top"], roof_mat=True)

# corner buttresses: one on each face at the NW, NE and SE corners, flush with the corner
BUTTS = {
    # name: (face normal (du, dv), corner u, corner v, along-face direction sign)
    "M_Buttress_NW_W": ((-1, 0), U0, V1, -1), "M_Buttress_NW_N": ((0, 1), U0, V1, +1),
    "M_Buttress_NE_N": ((0, 1), U1, V1, -1), "M_Buttress_NE_E": ((1, 0), U1, V1, -1),
    "M_Buttress_SE_E": ((1, 0), U1, V0, +1), "M_Buttress_SE_S": ((0, -1), U1, V0, -1),
}
for name, ((nu, nv), cu, cv, sgn) in BUTTS.items():
    z0 = g
    for k, (top, proj) in enumerate(BUTT_STAGES):
        if nu:      # on an E / W face: projects in u, runs along v from the corner
            a, b = sorted((cu, cu + nu * proj))
            c0, c1 = sorted((cv, cv + sgn * BUTT_W))
            poly = rect(a, b, c0, c1)
        else:       # on a N / S face: projects in v, runs along u
            a, b = sorted((cv, cv + nv * proj))
            c0, c1 = sorted((cu, cu + sgn * BUTT_W))
            poly = rect(c0, c1, a, b)
        prism(f"{name}_{k}", poly, z0, top)
        z0 = top - 0.02

# box-projected UVs (1 unit = 1 m)
for o in coll.objects:
    me = o.data
    uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)
    o["cm_part"] = "massing"

(HERE / "src" / "_plan.json").write_text(json.dumps(PLAN))
tris = sum(len(p.vertices) - 2 for o in coll.objects for p in o.data.polygons)
print(f"MASSING {len(coll.objects)} objects, {tris} tris, ground base {g:.2f}")
bpy.ops.wm.save_mainfile()
