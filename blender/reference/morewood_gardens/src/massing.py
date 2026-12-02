"""Morewood Gardens massing (PASS 1). Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/morewood_gardens.blend \
        --python blender/reference/morewood_gardens/src/massing.py

Rebuilds collection MOREWOOD_GARDENS > MOREWOOD_GARDENS_MASSING from the numbers below and saves the .blend.

Plan numbers are in the building grid frame G: u along TH = -24.3 deg (24.3 deg clockwise from east: the wings' long
axis, pointing ESE toward Morewood Ave), v = 90 deg further (the main slab's long axis, NNE):
    x = u cos TH - v sin TH,  y = u sin TH + v cos TH
Every number comes from the 2024 USGS 3DEP lidar points in ref.json (src/lidar_probe.py, src/charmap.py):
  * main west slab (8 storeys, flat roof 35.85 = p50 of 1.8k points, crenellated brick parapet ~36.9), spine penthouses
    38.3-39.85, a west-facade chimney stack to 41.95
  * SE wing and north wing + NE block: slate mansard rings, eave 32.3, ridge 35.0 about 2.5 m in, flat well 32.45-32.55;
    a cross gable in each (ridge along v) and stair/elevator penthouses 35.0-36.7
  * podium (south-west, 1-2 storeys): 14.86 / 16.4 / 17.63 / 17.08 / 13.8 flat roofs, a gabled entrance pavilion (ridge 17.1)
  * south-east podium 14.23
Grade: DEM 10.1-13.3 (ground median 11.35); every block's base is 1 m below the lowest DEM cell under/around it.
Morewood E-Tower (way/1002531075, separate hero) abuts the podium at v 88.7; nothing here crosses v 89.2.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/morewood_gardens/ref.json"
TOP, COLL = "MOREWOOD_GARDENS", "MOREWOOD_GARDENS_MASSING"
TH = -24.3
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rectG(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ---- levels ----------------------------------------------------------------------------------
# The parapet is crenellated (Street View, Dec 2026): the solid massing parapet stops at the crenel level 36.45 and
# facades.py adds the merlons up to the lidar top 36.90 (ROOF_Merlons).
Z_MAIN_ROOF, Z_MAIN_PARAPET, PARAPET_T = 35.85, 36.45, 0.45
Z_MERLON = 36.90
Z_EAVE, Z_RIDGE, RIDGE_IN, RIDGE_W, WELL_IN = 32.30, 35.00, 2.50, 0.80, 3.50
Z_WELL_SE, Z_WELL_N = 32.45, 32.55

# ---- main west slab (G polygon, CCW) ---------------------------------------------------------
MAIN = [(142.2, 124.2), (162.8, 124.2), (162.8, 134.6), (160.0, 134.6), (160.0, 146.4), (157.6, 146.4),
        (157.6, 158.6), (159.9, 158.6), (159.9, 168.6), (162.3, 168.6), (162.3, 179.2), (145.3, 179.2),
        (145.3, 169.3), (143.2, 169.3), (143.2, 131.3), (142.2, 131.3)]
MAIN_ITEMS = [
    # name, (u0,u1,v0,v1), top     -- boxes standing on the main roof
    ("M_PH_Spine1", (148.4, 151.6, 139.2, 142.4), 39.84),
    ("M_PH_Spine1Low", (147.3, 152.3, 137.0, 139.2), 38.30),
    ("M_PH_Spine2", (149.5, 157.0, 143.2, 146.4), 38.70),
    ("M_PH_Spine3", (149.3, 154.3, 146.9, 158.5), 39.40),
    ("M_PH_Spine4", (149.8, 155.6, 158.6, 161.0), 38.90),
    ("M_PH_Spine5", (148.3, 151.8, 162.4, 166.4), 39.84),
    ("M_PH_Spine5Low", (147.2, 152.0, 166.4, 168.6), 38.40),
    ("M_Chimney_Roof1", (152.8, 154.3, 136.5, 137.6), 39.50),
    ("M_Chimney_Roof2", (155.0, 156.5, 134.6, 135.6), 38.40),
    ("M_Chimney_Roof3", (153.6, 155.2, 174.3, 176.3), 39.60),
]
CHIMNEY_W = ("M_Chimney_West", (141.9, 144.4, 151.5, 154.0), 41.95)   # stack on the west (parking-lot) facade

# ---- mansard wings (G polygons, CCW) ---------------------------------------------------------
SE_WING = rectG(159.8, 187.0, 119.3, 134.3)
N_WING = [(159.8, 171.8), (170.5, 171.8), (170.5, 170.3), (186.4, 170.3), (186.4, 190.8), (170.8, 190.8),
          (170.8, 185.0), (159.8, 185.0)]
GABLES = [
    # name, u0, u1, ridge u, v0, v1, base z, ridge z    -- cross gables (ridge along v) inside the mansard wells
    ("M_SE_CrossGable", 165.6, 170.6, 168.1, 121.8, 131.8, Z_WELL_SE - 0.05, 35.00),
    ("M_N_CrossGable", 164.2, 168.8, 166.5, 172.5, 180.0, Z_WELL_N - 0.05, 35.00),
]
WING_ITEMS = [
    ("M_SE_PH_Elevator", (172.8, 175.9, 123.4, 126.6), Z_WELL_SE, 36.70),
    ("M_SE_PH_Stair", (172.9, 176.1, 126.6, 131.2), Z_WELL_SE, 35.00),
    ("M_N_PH_Elevator", (172.3, 175.6, 178.7, 182.0), Z_WELL_N, 36.70),
    ("M_N_Chimney", (173.5, 175.0, 173.7, 175.0), Z_WELL_N, 37.20),
]

# ---- podium (south-west) and south-east podium -----------------------------------------------
PODIUM = [
    # name, G polygon, top, parapet (top, thickness) or None
    # L: the 14.86 roof also fills u 143-152.3 north to the link (v 117.0), lidar 762 pts p50 14.87
    ("M_Podium_West", [(137.2, 89.2), (152.3, 89.2), (152.3, 117.0), (143.0, 117.0), (143.0, 111.5), (137.2, 111.5)],
     14.86, (15.25, 0.35)),
    # review fix: the cream louvre enclosure reaches ~0.5 m past u 143.0 (lidar cell world (178, 46) at 16.49)
    ("M_Podium_NW", rectG(137.2, 143.5, 111.5, 118.6), 16.40, None),
    # review fix: rooftop plant / louvre units on the SW podium roof (lidar p90 15.7-16.0 over u 141-143.4, v 106-111.5
    # while the p50 stays on the 14.86 roof): a louvred box abutting the NW enclosure, top 16.0
    ("M_Podium_RoofUnit", rectG(141.0, 143.4, 106.5, 111.5), 16.00, None),
    ("M_Podium_South", rectG(152.3, 157.0, 89.2, 118.6), 17.63, None),
    ("M_Podium_Link", [(157.0, 107.4), (163.0, 107.4), (163.0, 124.2), (142.2, 124.2), (142.2, 118.6), (143.0, 118.6),
                       (143.0, 117.0), (152.3, 117.0), (152.3, 118.6), (157.0, 118.6)],
     17.08, None),
    ("M_Porch", rectG(137.2, 142.2, 118.6, 124.2), 13.80, None),
    ("M_Podium_SE", rectG(163.0, 179.2, 107.6, 119.3), 14.23, None),
]
PAVILION = ("M_EntrancePavilion", 134.4, 140.6, 137.5, 124.2, 135.2, 14.00, 16.10, 17.10)  # u0,u1,ridge u,v0,v1,eaveW,eaveE,ridge
# review fix (lidar p50 by u strip: 134.5 -> 14.11, 135.5 -> 16.07, 136.5 -> 16.59, 137.5 -> 17.05): the lounge's west
# wall stands at u 135.3 with its eave at 15.9; only the outer 0.9 m (u 134.4-135.3) is a low glazed tier / sunshade
# whose flat roof is the old 14.0 eave. Section: (u0,zb) (u1,zb) (u1,eaveE) (ridge u,ridge) (PAV_STEP_U,PAV_STEP_Z)
# (PAV_STEP_U,eaveW) (u0,eaveW).
PAV_STEP_U, PAV_STEP_Z = 135.30, 15.90

MATS = {
    "MAT_Brick": ((0.36, 0.16, 0.11, 1), 0.85, 0.0),          # dark red-brown brick (imagery)
    "MAT_Limestone": ((0.78, 0.74, 0.66, 1), 0.8, 0.0),       # trim, coping, parapet caps
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),           # mansard slate (grey, copper-green ridge caps)
    "MAT_RoofMembrane": ((0.62, 0.60, 0.56, 1), 0.9, 0.0),    # light grey/beige flat roofs (imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),
    "MAT_WhiteSteel": ((0.86, 0.86, 0.84, 1), 0.4, 0.1),     # cream louvre enclosures (facades.py uses the same)
}

# ---------------------------------------------------------------------------------------------
ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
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


def ground_min(ringG, buf=1.5):
    ring = [W(u, v) for u, v in ringG]
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / CELL), int((max(ys) + buf - Y0) / CELL) + 2):
        for i in range(int((min(xs) - buf - X0) / CELL), int((max(xs) + buf - X0) / CELL) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * CELL, Y0 + j * CELL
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
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met


def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def inset(ring, d):
    """Inset a CCW polygon by d (offset every edge to its left and intersect neighbours). Fine for the rectilinear
    rings here as long as no edge between two convex corners is shorter than 2d."""
    if d == 0:
        return list(ring)
    n = len(ring)
    lines = []
    for i in range(n):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % n]
        L = math.hypot(bx - ax, by - ay)
        nx_, ny_ = -(by - ay) / L, (bx - ax) / L
        lines.append(((ax + nx_ * d, ay + ny_ * d), ((bx - ax) / L, (by - ay) / L)))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-9:
            out.append(p2)
            continue
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + d1[0] * t, p1[1] + d1[1] * t))
    return out


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (world frame: the massing is modelled in place)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def new_obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    box_uv(me)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def profiled(name, ringG, z0, profile, cap_mat, side_mats=None):
    """Closed solid: the outer ring at z0 rises as a wall to profile[0], then steps inward through the profile
    [(inset, z), ...] (parapets, mansard slopes, wells) and is capped at the last ring.
    side_mats[k] is the material of the band between ring k and ring k+1 (k=0 is the outer wall)."""
    ringG = list(ringG)
    if signed_area(ringG) < 0:
        ringG = ringG[::-1]
    mats = []

    def mi(m):
        if m not in mats:
            mats.append(m)
        return mats.index(m)

    side_mats = side_mats or ["MAT_Brick"] * len(profile)
    rings = [(0.0, z0)] + list(profile)
    bm = bmesh.new()
    vr = []
    for d, z in rings:
        vr.append([bm.verts.new((*W(u, v), z)) for u, v in inset(ringG, d)])
    n = len(ringG)
    f = bm.faces.new(vr[0][::-1])
    f.material_index = mi("MAT_Brick")
    for k in range(len(vr) - 1):
        a, b = vr[k], vr[k + 1]
        for i in range(n):
            f = bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
            f.material_index = mi(side_mats[k])
    f = bm.faces.new(vr[-1])
    f.material_index = mi(cap_mat)
    ob = new_obj(name, bm, mats)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(max(z for _, z in rings), 2)
    return ob


def box(name, r, z0, z1, wall="MAT_Brick", roof="MAT_RoofMembrane"):
    return profiled(name, rectG(*r), z0, [(0.0, z1)], roof, [wall])


def gable(name, u0, u1, ur, v0, v1, zb, ze0, ze1, zr, wall="MAT_Brick", roof="MAT_Slate", step=None):
    """Prism along v: section (u0,zb)-(u1,zb)-(u1,ze1)-(ur,zr)-(u0,ze0).
    step=(us, zs): the west slope ends at (us, zs) and a wall drops to a flat low roof at ze0 over u0..us."""
    sec = [(u0, zb), (u1, zb), (u1, ze1), (ur, zr)]
    roof_edges = {2, 3}
    if step:
        sec += [step, (step[0], ze0), (u0, ze0)]
        roof_edges |= {5}
    else:
        sec += [(u0, ze0)]
    n = len(sec)
    bm = bmesh.new()
    a = [bm.verts.new((*W(u, v0), z)) for u, z in sec]
    b = [bm.verts.new((*W(u, v1), z)) for u, z in sec]
    f = bm.faces.new(a[::-1])          # south gable end (normal -v)
    f.material_index = 0
    f = bm.faces.new(b)                # north gable end (normal +v)
    f.material_index = 0
    for i in range(n):
        f = bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        f.material_index = 1 if i in roof_edges else 0
    ob = new_obj(name, bm, [wall, roof])
    ob["z_base"], ob["z_top"] = round(zb, 2), round(zr, 2)
    return ob


built = []

# main slab
zb = ground_min(MAIN, 3.0) - 1.0
profiled("M_MainTower", MAIN, zb,
         [(0.0, Z_MAIN_PARAPET), (PARAPET_T, Z_MAIN_PARAPET), (PARAPET_T, Z_MAIN_ROOF)], "MAT_RoofMembrane",
         ["MAT_Brick", "MAT_Limestone", "MAT_Brick"])
built.append(("M_MainTower", round(zb, 2), Z_MAIN_ROOF, Z_MAIN_PARAPET))
for nm, r, top in MAIN_ITEMS:
    box(nm, r, Z_MAIN_ROOF - 0.05, top)
    built.append((nm, r, top))
nm, r, top = CHIMNEY_W
box(nm, r, ground_min(rectG(*r), 2.0) - 1.0, top, roof="MAT_Limestone")
built.append((nm, r, top))

# mansard wings
for nm, ring, zw in (("M_SE_Wing", SE_WING, Z_WELL_SE), ("M_N_Wing", N_WING, Z_WELL_N)):
    zb = ground_min(ring, 3.0) - 1.0
    profiled(nm, ring, zb,
             [(0.0, Z_EAVE), (RIDGE_IN, Z_RIDGE), (RIDGE_IN + RIDGE_W, Z_RIDGE), (WELL_IN, zw)], "MAT_RoofMembrane",
             ["MAT_Brick", "MAT_Slate", "MAT_Slate", "MAT_Slate"])
    built.append((nm, round(zb, 2), Z_EAVE, Z_RIDGE, zw))
for nm, u0, u1, ur, v0, v1, zbg, zr in GABLES:
    gable(nm, u0, u1, ur, v0, v1, zbg, zbg + 0.05, zbg + 0.05, zr)
    built.append((nm, u0, u1, v0, v1, zr))
for nm, r, z0, top in WING_ITEMS:
    box(nm, r, z0 - 0.05, top)
    built.append((nm, r, top))

# podium
for nm, ring, top, par in PODIUM:
    zb = ground_min(ring, 2.0) - 1.0
    if nm == "M_Podium_RoofUnit":                      # stands on the M_Podium_West roof
        zb = 14.86 - 0.05
        profiled(nm, ring, zb, [(0.0, top)], "MAT_RoofMembrane", ["MAT_WhiteSteel"])
    elif par:
        profiled(nm, ring, zb, [(0.0, par[0]), (par[1], par[0]), (par[1], top)], "MAT_RoofMembrane",
                 ["MAT_Brick", "MAT_Limestone", "MAT_Brick"])
    else:
        profiled(nm, ring, zb, [(0.0, top)], "MAT_RoofMembrane")
    built.append((nm, round(zb, 2), top))
nm, u0, u1, ur, v0, v1, ew, ee, zr = PAVILION
zb = ground_min(rectG(u0, u1, v0, v1), 2.0) - 1.0
gable(nm, u0, u1, ur, v0, v1, zb, ew, ee, zr, wall="MAT_Brick", roof="MAT_MetalPanel", step=(PAV_STEP_U, PAV_STEP_Z))
built.append((nm, round(zb, 2), ew, ee, zr, (PAV_STEP_U, PAV_STEP_Z)))

tris = sum(sum(len(pp.vertices) - 2 for pp in o.data.polygons) for o in coll.objects)
print("MASSING built", len(coll.objects), "objects", tris, "tris")
for b in built:
    print("  ", b)
bpy.ops.wm.save_mainfile()
