# Richard King Mellon Hall of Sciences (CMU, 4644 Forbes Ave at S Craig St; OSM way/1511149577, tagged only
# building=construction) massing for CMU Sim.
# Re-runnable; rebuilds CONSTRUCTION_1511149577 > CONSTRUCTION_1511149577_MASSING, runs the lidar check and saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/construction_1511149577.blend \
#       --python blender/reference/construction_1511149577/src/massing.py
#
# SOURCE HIERARCHY (see NOTES.md). The building did not exist when the lidar flew (USGS 3DEP, Apr-May 2024: the
# site is a cleared lot / excavation, DSM - DEM < 2 m over 97.5 % of the footprint) and the newest Google imagery
# (3D mesh and Street View, Nov 2024) shows the excavation with a crawler crane. Structural steel topped out on
# 2026-06-08 and the building opens in 2027. So:
#   plan  = the OSM outline (traced from the site plan: AB is square to FA and to BC within 0.1 deg, i.e. the
#           tower block is a true rectangle) - nothing else gives the footprint;
#   form  = the published ZGF / Atchain renderings (CMU news Nov 2023, Archinect) checked against the building as built
#           (OxBlue construction cameras, 2026-12-03, cladding largely up) and the Pittsburgh Planning Commission minutes
#           (2024-04-02): a 7-storey brick "tower" (ground floor + 6 lab floors) over 4 lower storeys of parking /
#           loading / plant down to S Neville St, pushed back along Junction Hollow (E); wrapped on the W and N by the
#           3-storey "loop": a ground floor + 2 storeys of Fibonacci UHPC panels whose parapet "maintains the parapet
#           height" of the Carnegie Museum of Art's Scaife wing (lidar: 16.8), with a glazed setback storey and green
#           roofs on top (green roof "on part of the second floor and all of the third floor");
#   heights = Scaife parapet for the loop; tower from the camera views (tower parapet about 21 m over the loop
#           parapet on the coplanar NE end: 37.6-39.5) and lab floors of 4.75 m. No published height. The lidar cannot
#           check any of it; the IoU gate is waived with that reason.
#
# Frame T (tower grid): origin = OSM vertex A (S corner, -171.739, -156.436);
#   +u along AB (bearing 27.8 deg, NNE, the Junction Hollow / S Neville St face), +n = WNW (bearing 297.8 deg).
#   OSM vertices in T: A(0,0) B(64.58,0) C(64.81,50.86) D(29.0,95.0) E(4.29,72.4) F(0.09,49.3).
import json
import math

import bpy
import bmesh

import os

import numpy as np

# repo root = the folder above blender/ that holds this .blend (works in any checkout or worktree)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(bpy.data.filepath))).replace("\\", "/")
SLUG, TOP, COLL = "construction_1511149577", "CONSTRUCTION_1511149577", "CONSTRUCTION_1511149577_MASSING"

AX, AY = -171.739, -156.436
BX, BY = -141.603, -99.316
_L = math.hypot(BX - AX, BY - AY)
UX, UY = (BX - AX) / _L, (BY - AY) / _L          # +u (NNE)
NX, NY = -UY, UX                                   # +n (WNW), left of +u


def T(u, n):
    """frame T -> world xy"""
    return (AX + u * UX + n * NX, AY + u * UY + n * NY)


def Tinv(x, y):
    dx, dy = x - AX, y - AY
    return (dx * UX + dy * UY, dx * NX + dy * NY)


ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
FP = [Tinv(x, y) for x, y in ref["footprint"][0]]   # A B C D E F in frame T
A, B, C, D, E, F = FP

# ---------------- design dimensions (renderings + OSM plan; NOTES.md) ----------------
U_LEN = B[0]                 # 64.58 tower length along the hollow (whole AB edge)
N_TOWER = 24.0               # tower depth (lab slab): renderings show the slab about a third of the site depth
                             # (C is 50.9 m from AB); 24 m also closes the published GSF (NOTES.md)
Z_FFE = 3.8                  # ground floor = sidewalk grade at the S Craig corner (3.72) and the finished plaza
                             # (data/terrain_patches.json rkm_*); the lower Forbes / SW grade is met with steps in facades.py
H_GROUND = 4.8               # tall ground floor (ICA gallery, restaurant, lobby, teaching labs)
H_LOOP = 4.0                 # loop L2 / L3 (ICA galleries, classrooms): the camera views show two storeys of panels
H_FLOOR = 4.75               # tower lab floor-to-floor (L2-L7)
Z_L2 = Z_FFE + H_GROUND      # 8.6
Z_L3 = Z_L2 + H_LOOP         # 12.6
Z_LOOP_ROOF = Z_L2 + 2 * H_LOOP           # 16.6  loop: ground + 2 panel-clad storeys
LOOP_PARAPET = 0.8                        # loop parapet top 17.4 = the Scaife wing's Forbes parapet (lidar 16.8-17.5)
H_SETBACK = 4.2
Z_SETBACK_ROOF = Z_LOOP_ROOF + H_SETBACK  # 20.8  glazed setback storey (L4) under the upper green roof
Z_TOWER_ROOF = Z_L2 + 6 * H_FLOOR         # 37.1  tower: ground floor + 6 lab floors = "seven stories"
PARAPET = 1.0                # tower parapet (top 38.1)
PAR_T = 0.35                 # parapet thickness
Z_CORE_TOP = Z_TOWER_ROOF + PARAPET + 5.5  # 43.6  light-grey core / penthouse box at the S end of the tower
U_CORE = 16.0                # core box length along u from the S end (renderings: about a quarter of the tower)
# setback storey inset from the loop faces: the aerial rendering shows the glazed setback storey along Forbes and the
# NE end; on the plaza, SW and S sides the green roof steps down to a planted terrace on the loop roof (review defect 7)
SETBACK = {"NE": 4.0, "FORBES": 4.0, "W": 8.0, "SW": 8.0, "SSW": 8.0}

# rooftop plant on the tower (renderings: a block of air handlers + lab exhaust stacks over the N two-thirds)
MECH = (20.0, 54.0, 4.0, 18.0, Z_TOWER_ROOF + 3.5)
STACKS = [(23.0, 6.0), (27.0, 6.0), (31.0, 6.0)]   # (u, n) centres, 1.6 m square, to roof + 6.5
STACK_W, Z_STACK_TOP = 1.6, Z_TOWER_ROOF + 6.5

# ---------------- base: below the lowest ground the sim can show around the building ----------------
# The sim's own terrain (public/data/terrain.bin = the 2024 DEM with the finished-grade rkm_* patches of
# data/terrain_patches.json; rebuild the terrain first), not the 2024 lidar DEM in ref.json (the excavation).
_meta = json.load(open(ROOT + "/public/data/meta.json"))["terrain"]
TERRAIN = np.fromfile(ROOT + "/public/data/terrain.bin", dtype="<f4").reshape(_meta["ny"], _meta["nx"])
dem = {"x0": _meta["x0"], "y0": _meta["y0"], "nx": _meta["nx"], "ny": _meta["ny"], "cell": _meta["cell"]}


def dem_at(x, y):
    """bilinear sample of the sim terrain at local (x, y)"""
    fx, fy = (x - dem["x0"]) / dem["cell"], (y - dem["y0"]) / dem["cell"]
    i, j = min(max(int(math.floor(fx)), 0), dem["nx"] - 2), min(max(int(math.floor(fy)), 0), dem["ny"] - 2)
    tx, ty = min(max(fx - i, 0.0), 1.0), min(max(fy - j, 0.0), 1.0)
    a = TERRAIN[j, i] * (1 - tx) + TERRAIN[j, i + 1] * tx
    b = TERRAIN[j + 1, i] * (1 - tx) + TERRAIN[j + 1, i + 1] * tx
    return float(a * (1 - ty) + b * ty)


def ring_ground(poly, off=1.0):
    out = []
    for k in range(len(poly)):
        (u0, n0), (u1, n1) = poly[k], poly[(k + 1) % len(poly)]
        L = math.hypot(u1 - u0, n1 - n0)
        m = max(2, int(L / 0.5))
        for t in range(m + 1):
            u, n = u0 + (u1 - u0) * t / m, n0 + (n1 - n0) * t / m
            for du in (-off, 0, off):
                for dn in (-off, 0, off):
                    out.append(dem_at(*T(u + du, n + dn)))
    return out


_ins = []
for j in range(int(-182 - dem["y0"]), int(-50 - dem["y0"])):
    for i in range(int(-268 - dem["x0"]), int(-116 - dem["x0"])):
        x, y = dem["x0"] + i * dem["cell"], dem["y0"] + j * dem["cell"]
        u, n = Tinv(x, y)
        if -1 <= u <= U_LEN + 1 and -1 <= n <= 96:
            _ins.append(float(TERRAIN[j, i]))
# The volumes run down below the lowest sim ground in and around the outline (S Neville St at the S corner, -17).
Z_BASE = round(min(min(ring_ground(FP)), min(_ins)) - 0.3, 2)

# ---------------- collections / materials ----------------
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
    "MAT_DarkBrick": ((0.20, 0.20, 0.21, 1), 0.9, 0.0),       # tower: charcoal-grey brick "tartan" (renderings)
    "MAT_Concrete": ((0.70, 0.69, 0.66, 1), 0.85, 0.0),       # loop: light UHPC panels (Fibonacci "thistle" facade)
    "MAT_WhitePanel": ((0.80, 0.80, 0.79, 1), 0.6, 0.1),      # S core / penthouse box: light grey metal panel
    "MAT_GreenRoof": ((0.22, 0.32, 0.14, 1), 0.95, 0.0),      # loop green roof
    "MAT_RoofMembrane": ((0.55, 0.55, 0.54, 1), 0.9, 0.0),    # tower roof, loop roof ledge (grey gravel / membrane)
    "MAT_MetalGrey": ((0.62, 0.63, 0.64, 1), 0.5, 0.6),       # rooftop air handlers, exhaust stacks
}
for nm, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
    m.diffuse_color = col
    m.use_backface_culling = True
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met

built = []


def finish(name, bm, mats, z0, z1):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    coll.objects.link(ob)
    built.append((name, round(z0, 2), round(z1, 2)))
    return ob


def prism(name, poly, z0, z1, mats, top_mat=0, side_mat=0):
    """Closed prism over a polygon given in frame T (any winding; normals recalculated)."""
    bm = bmesh.new()
    lo = [bm.verts.new((*T(u, n), z0)) for u, n in poly]
    hi = [bm.verts.new((*T(u, n), z1)) for u, n in poly]
    ft = bm.faces.new(hi)
    ft.material_index = top_mat
    fb = bm.faces.new(lo[::-1])
    fb.material_index = side_mat
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        f.material_index = side_mat
    return finish(name, bm, mats, z0, z1)


def ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    return poly if a > 0 else poly[::-1]


def inset(poly, offs):
    """Offset each edge k (poly[k] -> poly[k+1]) of a CCW polygon inward by offs[k]; returns the new corners."""
    lines = []
    m = len(poly)
    for k in range(m):
        (u0, n0), (u1, n1) = poly[k], poly[(k + 1) % m]
        L = math.hypot(u1 - u0, n1 - n0)
        du, dn = (u1 - u0) / L, (n1 - n0) / L
        iu, inn = -dn, du                     # inward normal of a CCW ring (left of the edge)
        lines.append(((u0 + iu * offs[k], n0 + inn * offs[k]), (du, dn)))
    out = []
    for k in range(m):
        (p, d), (q, e) = lines[k - 1], lines[k]
        den = d[0] * e[1] - d[1] * e[0]
        t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
        out.append((p[0] + d[0] * t, p[1] + d[1] * t))
    return out


def parapet_ring(prefix, poly, edges, z0, z1, mats):
    """Parapet strips on the listed edge indices of a CCW polygon: each strip is a closed mitred prism."""
    inner = inset(poly, [PAR_T] * len(poly))
    m = len(poly)
    for k in edges:
        j = (k + 1) % m
        prism(f"{prefix}_{k}", [poly[k], poly[j], inner[j], inner[k]], z0, z1, mats)


# ---- tower: the whole AB edge, N_TOWER deep, base to the roof ----
tower = ccw([(0.0, 0.0), (U_LEN, 0.0), (U_LEN, N_TOWER), (0.0, N_TOWER)])
prism("M_Tower", tower, Z_BASE, Z_TOWER_ROOF, ["MAT_DarkBrick", "MAT_RoofMembrane"], top_mat=1)
parapet_ring("M_TowerParapet", tower, range(4), Z_TOWER_ROOF, Z_TOWER_ROOF + PARAPET, ["MAT_DarkBrick"])

# ---- S core / penthouse box (light grey panels), full tower depth, rises over the parapet ----
prism("M_Core", ccw([(0.0, 0.0), (U_CORE, 0.0), (U_CORE, N_TOWER), (0.0, N_TOWER)]),
      Z_TOWER_ROOF, Z_CORE_TOP, ["MAT_WhitePanel"])

# ---- rooftop plant ----
u0, u1, n0, n1, zt = MECH
prism("M_Mech", ccw([(u0, n0), (u1, n0), (u1, n1), (u0, n1)]), Z_TOWER_ROOF, zt, ["MAT_MetalGrey"])
for k, (uc, nc) in enumerate(STACKS):
    h = STACK_W / 2
    prism(f"M_Stack_{k}", ccw([(uc - h, nc - h), (uc + h, nc - h), (uc + h, nc + h), (uc - h, nc + h)]),
          zt, Z_STACK_TOP, ["MAT_MetalGrey"])

# ---- loop: the rest of the OSM outline (W and N of the tower), base to the loop roof ----
# corners (CCW): P1 tower NW-face S end, F (SSW face), E (SW), D (W plaza / Forbes corner), C (Forbes / NE), P2.
loop = [(0.0, N_TOWER), (U_LEN, N_TOWER), C, D, E, F]
loop = ccw(loop)
prism("M_Loop", loop, Z_BASE, Z_LOOP_ROOF, ["MAT_Concrete", "MAT_RoofMembrane"], top_mat=1)
# parapet on every loop edge except the one against the tower
_tw = [k for k in range(len(loop))
       if abs(loop[k][1] - N_TOWER) < 1e-6 and abs(loop[(k + 1) % len(loop)][1] - N_TOWER) < 1e-6]
parapet_ring("M_LoopParapet", loop, [k for k in range(len(loop)) if k not in _tw],
             Z_LOOP_ROOF, Z_LOOP_ROOF + LOOP_PARAPET, ["MAT_Concrete"])


# ---- glazed setback storey with the green roof: loop inset per face, flush against the tower ----
def _face_name(p, q):
    if abs(p[1] - N_TOWER) < 1e-6 and abs(q[1] - N_TOWER) < 1e-6:
        return "TOWER"
    if abs(p[0] - U_LEN) < 0.5 and abs(q[0] - U_LEN) < 0.5:
        return "NE"
    names = {frozenset((C, D)): "FORBES", frozenset((D, E)): "W", frozenset((E, F)): "SW"}
    return names.get(frozenset((p, q)), "SSW")


offs = []
for k in range(len(loop)):
    nm = _face_name(loop[k], loop[(k + 1) % len(loop)])
    offs.append(0.0 if nm == "TOWER" else SETBACK[nm])
setback = inset(loop, offs)
prism("M_Setback", setback, Z_LOOP_ROOF, Z_SETBACK_ROOF, ["MAT_Concrete", "MAT_GreenRoof"], top_mat=1)
parapet_ring("M_SetbackParapet", setback, [k for k in range(len(setback)) if k not in _tw],
             Z_SETBACK_ROOF, Z_SETBACK_ROOF + 0.6, ["MAT_Concrete"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("FRAME T: u", (round(UX, 5), round(UY, 5)), "n", (round(NX, 5), round(NY, 5)))
print("FP_T", [(round(u, 2), round(n, 2)) for u, n in FP])
print("SETBACK_T", [(round(u, 2), round(n, 2)) for u, n in setback])
print("Z_BASE", Z_BASE, "Z_FFE", Z_FFE, "loop roof", Z_LOOP_ROOF, "setback roof", Z_SETBACK_ROOF,
      "tower roof", Z_TOWER_ROOF, "core top", Z_CORE_TOP, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
