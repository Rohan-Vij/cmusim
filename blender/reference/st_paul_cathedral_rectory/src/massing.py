"""St. Paul Cathedral Rectory (N Dithridge St at Fifth Ave, Oakland; Tudor-Gothic stone rectory of Saint Paul Cathedral)
massing (PASS 1).  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/st_paul_cathedral_rectory.blend \
        --python blender/reference/st_paul_cathedral_rectory/src/massing.py

Rebuilds ST_PAUL_CATHEDRAL_RECTORY > ST_PAUL_CATHEDRAL_RECTORY_MASSING and saves the .blend.  Not CMU (cmu:false).

Plan frame TH = 24.0 deg CCW from east (the OSM outline and every lidar eave edge are straight in it):
  u runs ~ENE, from the N Dithridge St front (west, u -296.6) toward the cathedral garden (east, u -278);
  v runs ~NNW along Dithridge St, from the Fifth Ave gable (south, v 373.4) to the north end (v 415.4).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
Every number is from the 2024 USGS 3DEP lidar (src/grid.py, src/sec.py; see NOTES.md).  Grade 10.4 (Fifth Ave) .. 10.9
(north end), 11.1 on the garden side.

  M_NorthBlock      3-storey main house: walls u -296.6..-283.9, v 395.8..415.4, eaves 20.2, steep (1.1-1.2) slate
                    slopes to a flat deck 23.5 (u -293.85..-286.85).  The ends are vertical gable-like walls.
  M_NorthChimney    stack on the deck's east edge, south end: top 26.2
  M_Porch           stone gabled entrance porch on Dithridge St: u -299.15..-296.6, v 401.3..405.9, ridge 15.9 (along u)
  M_Middle          2-storey link between the north block and the cross gable: flat roof 17.9 (east part)
  M_MiddleRoof      its west range: gable along v, ridge 20.65 at u -293.6, eave 17.55 on Dithridge St
  M_CrossGable      big gable facing Dithridge St (and the garden): ridge 21.65 along u at v 387.2, eaves 17.6
                    at v 383.7 / 390.7, u -296.3..-281.0 (gable copings rise to 22.2 at both ends)
  M_CrossGableEast  lower east extension of the cross gable: ridge 19.1, eaves 15.6, u -281.0..-277.8
  M_Catslide        the cross gable's south roof plane carried down to 13.65 at v 380.3 over the SW corner
  M_SouthWing       1.5-storey wing toward Fifth Ave: ridge 18.5 along v at u -290.0, eaves 13.4, u -294.2..-285.8,
                    south gable wall at v 374.4
  M_SouthBay        flat-topped window bay on the Fifth Ave gable: top 15.9
  M_SouthChimney    tall stack at the SW corner of the Fifth Ave gable: top 21.3
  M_EastChimney     stack at the cross gable / link junction on the garden side: top 22.7
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/st_paul_cathedral_rectory/ref.json"
SLUG_COLL = "ST_PAUL_CATHEDRAL_RECTORY"

TH = math.radians(24.0)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
NB = dict(u0=-296.6, u1=-283.9, v0=395.8, v1=415.4, eave=20.2, deck=23.5, d0=-293.85, d1=-286.85)
N_CHIM = dict(u0=-289.6, u1=-288.2, v0=397.3, v1=399.6, top=26.2)
PORCH = dict(u0=-299.15, u1=NB["u0"] + 0.2, v0=401.3, v1=405.9, eave=14.1, ridge=15.9, vc=403.6)

MID = dict(u0=-296.3, u1=-284.0, v0=390.7, v1=NB["v0"] + 0.2, top=17.9)
MID_ROOF = dict(u0=-296.3, u1=-290.9, v0=388.6, v1=NB["v0"] + 0.2, eave=17.55, ridge=20.65, uc=-293.6)

CROSS = dict(u0=-296.3, u1=-281.0, v0=383.7, v1=390.7, eave=17.6, ridge=21.65, vc=387.2)
CROSS_E = dict(u0=CROSS["u1"] - 0.2, u1=-277.8, v0=384.4, v1=390.0, eave=15.6, ridge=19.1, vc=387.2)
SLOPE_X = (CROSS["ridge"] - CROSS["eave"]) / (CROSS["vc"] - CROSS["v0"])          # 1.157
CATSLIDE = dict(u0=-296.3, u1=-294.0, v0=380.3, v1=CROSS["v0"])   # export pass: no overlap strip with the cross gable

SW = dict(u0=-294.2, u1=-285.8, v0=374.4, v1=384.6, eave=13.4, ridge=18.5, uc=-290.0)
S_BAY = dict(u0=-292.1, u1=-287.9, v0=373.4, v1=SW["v0"] + 0.2, top=15.9)
S_CHIM = dict(u0=-294.5, u1=-293.0, v0=374.8, v1=376.3, top=21.3)
E_CHIM = dict(u0=-285.0, u1=-283.6, v0=389.9, v1=390.9, top=22.7)

MATS = {
    "MAT_Limestone": (0.74, 0.71, 0.64, 1),     # buff-grey rough-faced stone walls (shared name AND colour with the cathedral)
    "MAT_SlateBrown": (0.29, 0.25, 0.22, 1),    # mottled brown-grey slate roofs (Google 3D; same as the cathedral)
    "MAT_RoofMembraneDark": (0.22, 0.22, 0.23, 1),
    "MAT_RoofMembrane": (0.62, 0.61, 0.58, 1),     # light-grey flat deck of the north block (Google 3D)
    "MAT_LeadCopper": (0.22, 0.24, 0.25, 1),     # lead roof of the Fifth Ave bay (same name / colour as the cathedral)
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(u0, u1, v0, v1, buf=1.0):
    best = 1e9
    for u in np.linspace(u0 - buf, u1 + buf, 10):
        for v in np.linspace(v0 - buf, v1 + buf, 10):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


def gz(d):
    return ground_min(d["u0"], d["u1"], d["v0"], d["v1"]) - 1.0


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


def finish(name, bm, wall_mat, roof_mat):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def mesh(name, verts_uvz, faces, wall_mat="MAT_Limestone", roof_mat="MAT_SlateBrown"):
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    return finish(name, bm, wall_mat, roof_mat)


def extrude_v(name, sec_uz, v0, v1, wall_mat="MAT_Limestone", roof_mat="MAT_SlateBrown"):
    """closed solid: a (u, z) section polygon swept along v from v0 to v1"""
    n = len(sec_uz)
    vs = [(a, v0, z) for a, z in sec_uz] + [(a, v1, z) for a, z in sec_uz]
    faces = [list(range(n)), list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def extrude_u(name, sec_vz, u0, u1, wall_mat="MAT_Limestone", roof_mat="MAT_SlateBrown"):
    """closed solid: a (v, z) section polygon swept along u from u0 to u1"""
    n = len(sec_vz)
    vs = [(u0, a, z) for a, z in sec_vz] + [(u1, a, z) for a, z in sec_vz]
    faces = [list(range(n)), list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def loft_v(name, sections, wall_mat="MAT_Limestone", roof_mat="MAT_SlateBrown"):
    """closed solid lofted along v through [(v, [(u, z), ...]), ...] (same point count): every side quad is split
    into two triangles (the end-band quads are not planar)"""
    n = len(sections[0][1])
    vs = [(a, v, z) for v, sec in sections for a, z in sec]
    faces = [list(range(n))[::-1], list(range((len(sections) - 1) * n, len(sections) * n))]
    for k in range(len(sections) - 1):
        b0, b1 = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            faces += [(b0 + i, b0 + j, b1 + j), (b0 + i, b1 + j, b1 + i)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def box(name, d, z0, z1, wall_mat="MAT_Limestone", roof_mat="MAT_RoofMembraneDark"):
    return extrude_v(name, [(d["u0"], z0), (d["u1"], z0), (d["u1"], z1), (d["u0"], z1)], d["v0"], d["v1"],
                     wall_mat, roof_mat)


def gable_v(name, d, z0):
    return extrude_v(name, [(d["u0"], z0), (d["u1"], z0), (d["u1"], d["eave"]), (d["uc"], d["ridge"]),
                            (d["u0"], d["eave"])], d["v0"], d["v1"])


def gable_u(name, d, z0):
    return extrude_u(name, [(d["v0"], z0), (d["v1"], z0), (d["v1"], d["eave"]), (d["vc"], d["ridge"]),
                            (d["v0"], d["eave"])], d["u0"], d["u1"])


# ------------------------------------------------------------------------------------------------ build
g = gz(NB)
# PASS 2 (facades): both ends are TWIN coped gables (Street View Nov 2024 from the north; lidar sections in src/sec.py):
# apexes ~24.0 at u -293.75 / -287.0 (the deck edges), valley 21.2-21.7 at u -291.6..-289.2 on the end walls, and the
# valley rises back to the 23.5 deck 2.5 m (south) / 2.8 m (north) in from the ends.  Lofted: end-wall M section ->
# deck section -> deck section -> end-wall M section.
NB_VAL = dict(a=-291.6, b=-289.2, z=21.2, in_s=2.5, in_n=2.8)


def nb_sec(zv):
    return [(NB["u0"], g), (NB["u1"], g), (NB["u1"], NB["eave"]), (NB["d1"], NB["deck"]), (NB_VAL["b"], zv),
            (NB_VAL["a"], zv), (NB["d0"], NB["deck"]), (NB["u0"], NB["eave"])]


_nb = loft_v("M_NorthBlock", [(NB["v0"], nb_sec(NB_VAL["z"])), (NB["v0"] + NB_VAL["in_s"], nb_sec(NB["deck"])),
                              (NB["v1"] - NB_VAL["in_n"], nb_sec(NB["deck"])), (NB["v1"], nb_sec(NB_VAL["z"]))])
# export pass (review): the flat 23.5 deck is a light-grey membrane with vents in Google 3D, not slate
_nb.data.materials.append(bpy.data.materials["MAT_RoofMembrane"])
for _p in _nb.data.polygons:
    if _p.normal.z > 0.99 and _p.center.z > NB["deck"] - 0.01:
        _p.material_index = 2
box("M_NorthChimney", N_CHIM, NB["deck"] - 1.0, N_CHIM["top"], "MAT_Limestone", "MAT_Limestone")
# PASS 2: the porch is OPEN (Street View): a pointed-arch opening v 402.75..404.45 into a recess up to the house door
# at u -296.6, so the massing is a gabled cap over the recess (ceiling 13.95) on two side walls, plus the floor slab.
PORCH_OPEN = dict(v0=402.75, v1=404.45, ceil=13.95, floor=11.35)
gp = gz(PORCH)
extrude_u("M_Porch", [(PORCH["v0"], PORCH_OPEN["ceil"]), (PORCH["v1"], PORCH_OPEN["ceil"]), (PORCH["v1"], PORCH["eave"]),
                      (PORCH["vc"], PORCH["ridge"]), (PORCH["v0"], PORCH["eave"])], PORCH["u0"], PORCH["u1"])
extrude_u("M_PorchWallS", [(PORCH["v0"], gp), (PORCH_OPEN["v0"], gp), (PORCH_OPEN["v0"], PORCH_OPEN["ceil"]),
                           (PORCH["v0"], PORCH_OPEN["ceil"])], PORCH["u0"], PORCH["u1"])
extrude_u("M_PorchWallN", [(PORCH_OPEN["v1"], gp), (PORCH["v1"], gp), (PORCH["v1"], PORCH_OPEN["ceil"]),
                           (PORCH_OPEN["v1"], PORCH_OPEN["ceil"])], PORCH["u0"], PORCH["u1"])
extrude_u("M_PorchFloor", [(PORCH_OPEN["v0"], gp), (PORCH_OPEN["v1"], gp), (PORCH_OPEN["v1"], PORCH_OPEN["floor"]),
                           (PORCH_OPEN["v0"], PORCH_OPEN["floor"])], PORCH["u0"], PORCH["u1"], "MAT_Limestone",
          "MAT_Limestone")

box("M_Middle", MID, gz(MID), MID["top"])
gable_v("M_MiddleRoof", MID_ROOF, MID["top"] - 1.0)

gable_u("M_CrossGable", CROSS, gz(CROSS))
gable_u("M_CrossGableEast", CROSS_E, gz(CROSS_E))
cs = CATSLIDE
zc = lambda v: CROSS["ridge"] - SLOPE_X * (CROSS["vc"] - v)      # the cross gable's south roof plane
# PASS 2: the catslide plane runs on east until it meets the south wing's west slope (z = 13.4 + 1.21 (u + 294.2)), so its
# east edge is the valley line from (u -294.2, v 380.3) up to the cross gable, not a vertical cut (that left a stone
# triangle standing on the wing roof; the lidar band u -294..-292.4 also reads 15.4-17 at v 381-383.5, above the wing slope)
def cat_u1(v):
    return SW["u0"] + (zc(v) - SW["eave"]) / ((SW["ridge"] - SW["eave"]) / (SW["uc"] - SW["u0"]))


gcs = gz(cs)
cat_pl = [(cs["u0"], cs["v0"]), (SW["u0"] + 0.05, cs["v0"]), (cat_u1(cs["v1"]), cs["v1"]), (cs["u0"], cs["v1"])]
mesh("M_Catslide", [(u, v, gcs) for u, v in cat_pl] + [(u, v, zc(v)) for u, v in cat_pl],
     [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

gable_v("M_SouthWing", SW, gz(SW))
# PASS 2: the bay has a hipped lead roof (Street View Dec 2024 from Fifth Ave): walls to 15.25, roof up to 15.9 at the wall
sb, zb = S_BAY, 15.25
mesh("M_SouthBay", [(sb["u0"], sb["v0"], gz(sb)), (sb["u1"], sb["v0"], gz(sb)), (sb["u1"], sb["v1"], gz(sb)),
                    (sb["u0"], sb["v1"], gz(sb)), (sb["u0"], sb["v0"], zb), (sb["u1"], sb["v0"], zb),
                    (sb["u1"], sb["v1"], zb), (sb["u0"], sb["v1"], zb), (sb["u0"] + 0.55, sb["v1"], sb["top"]),
                    (sb["u1"] - 0.55, sb["v1"], sb["top"])],
     [(0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 9, 8), (5, 6, 9), (6, 7, 8, 9),
      (7, 4, 8)], "MAT_Limestone", "MAT_LeadCopper")
box("M_SouthChimney", S_CHIM, gz(S_CHIM), S_CHIM["top"], "MAT_Limestone", "MAT_Limestone")
box("M_EastChimney", E_CHIM, MID["top"] - 0.5, E_CHIM["top"], "MAT_Limestone", "MAT_Limestone")

for o in coll.objects:
    o["cm_massing"] = 1

print("massing objects:", len(coll.objects), "tris:",
      sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects))
bpy.ops.wm.save_mainfile()
