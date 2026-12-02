"""Smith Hall massing (PASS 1). Re-runnable; run in background Blender:

    blender -b blender/smith_hall.blend --python blender/reference/smith_hall/src/massing.py

Rebuilds collection SMITH_HALL > SMITH_HALL_MASSING from the numbers below and saves the .blend.
Plan numbers are in the building grid frame G: u along TH = 2.5 deg (CCW from east, i.e. the long axis,
roughly ENE), v = 90 deg further (NNW):  x = u cos TH - v sin TH,  y = u sin TH + v cos TH.
Every number comes from the 2024 USGS lidar (src/roof_fit.py, src/lidar_probe.py): the hip roof is a
four-plane fit (median |residual| 0.015 m), eave lines are the raw-point extents, the wall lines are
the clusters of wall-height returns under the eaves. See ../NOTES.md.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/smith_hall/ref.json"
TH = 2.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


# ---------------------------------------------------------------------------------------------
# Key lines (G frame, lidar)
EAVE = dict(u0=-36.60, u1=19.42, v0=-124.18, v1=-104.46)   # outer edge of the roof (raw-point extents)
WALL = dict(u0=-35.50, u1=18.32, v0=-123.10, v1=-105.60)   # brick wall faces: S/N from wall returns, E/W = same ~1.1 m overhang
# Raw-point plane fit: eave 12.70 (all four planes 12.68-12.70), ridge 15.97. The model roof sits ROOF_LIFT above
# that fit = the standing-seam rib tops (the fit runs through ribs and pans alike). The 1 m max-surface DSM reads
# +0.16 above the fit everywhere on these 18-20 deg slopes (0.5 m x tan 18.4 deg = 0.166), which is a DSM artefact,
# not a height error; the lift splits nothing beyond the rib height. Set ROOF_LIFT = 0 to model the raw fit.
ROOF_LIFT = 0.05
Z_EAVE = 12.70 + ROOF_LIFT
Z_SOFFIT = Z_EAVE - 0.25   # underside of the eave / bottom of the fascia (assumed 0.25 m fascia)
Z_RIDGE = 15.97 + ROOF_LIFT
RIDGE = dict(u0=-27.72, u1=10.59, v=-114.34)   # hip apexes (south/north planes 18.4 deg, hips 20.3 deg)

# rooftop objects (clusters of points > 0.35 m above the fitted roof planes)
#  name, (u0, u1, v0, v1), top, base, mat
ROOF_OBJ = [
    ("M_RoofVent_SW1", (-28.02, -26.02, -117.46, -115.63), 16.47),   # louvred ventilator boxes, south slope by the ridge
    ("M_RoofVent_SW2", (-23.26, -21.86, -117.42, -115.66), 16.44),
    ("M_RoofVent_SE", (2.47, 4.53, -117.43, -115.73), 16.47),
    ("M_RoofVent_NW", (-21.20, -19.30, -113.40, -112.20), 16.86),     # north slope by the ridge
    ("M_RoofVent_NC", (-2.40, -0.45, -113.40, -112.20), 16.80),
    ("M_RidgeVent_W", (-24.40, -19.40, -114.75, -113.90), 16.45),      # low ridge-mounted ventilators
    ("M_RidgeVent_C", (-2.50, -0.40, -114.75, -113.90), 16.45),
    ("M_RidgeVent_E", (4.40, 7.40, -114.85, -113.85), 16.55),
    ("M_RoofHatch", (-10.28, -9.28, -111.08, -110.05), 15.26),          # flat hatch / skylight, north slope
    ("M_RoofPipe_S", (-3.31, -2.49, -117.95, -117.13), 15.89),
    ("M_RoofPipe_E", (13.29, 14.00, -114.74, -113.98), 15.61),          # east hip, by the apex
]
CHIMNEY = ("M_Chimney", (-16.10, -14.97, -106.52, -105.40), 16.59)     # brick stack at the north eave

MATS = {
    "MAT_Brick": (0.78, 0.66, 0.48, 1),         # buff / tan brick (matches Hamburg Hall, same campus group)
    "MAT_MetalRoof": (0.22, 0.48, 0.40, 1),     # verdigris-green standing-seam metal hip roof
    "MAT_Trim": (0.86, 0.84, 0.78, 1),          # cream fascia / cornice
    "MAT_MetalPanel": (0.80, 0.80, 0.78, 1),    # light grey / white rooftop ventilator housings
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


def ground_min(ring, buf=1.5):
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


parent = bpy.data.collections.get("SMITH_HALL")
if parent is None:
    parent = bpy.data.collections.new("SMITH_HALL")
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get("SMITH_HALL_MASSING")
if coll is None:
    coll = bpy.data.collections.new("SMITH_HALL_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.45 if "Metal" in n else 0.85
        bsdf.inputs["Metallic"].default_value = 0.5 if "Metal" in n else 0.0


def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def make_obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def prism(name, ring, z0, z1, wall, roof=None):
    ring = list(ring)
    if signed_area(ring) < 0:
        ring = ring[::-1]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    mats = [wall] + ([roof] if roof and roof != wall else [])
    if roof and roof != wall:
        ft.material_index = 1
    return make_obj(name, bm, mats)


def hip_roof(name, e, z_soffit, z_eave, ridge, z_ridge):
    """Closed hip-roof solid: flat soffit at z_soffit over the eave rectangle, vertical fascia to z_eave,
    four roof planes up to a ridge along u (ridge u0..u1 at v)."""
    bm = bmesh.new()
    cs = [(e["u0"], e["v0"]), (e["u1"], e["v0"]), (e["u1"], e["v1"]), (e["u0"], e["v1"])]   # CCW
    lo = [bm.verts.new((*W(u, v), z_soffit)) for u, v in cs]
    hi = [bm.verts.new((*W(u, v), z_eave)) for u, v in cs]
    rw = bm.verts.new((*W(ridge["u0"], ridge["v"]), z_ridge))
    re = bm.verts.new((*W(ridge["u1"], ridge["v"]), z_ridge))
    bm.faces.new(lo[::-1])                                   # soffit (down)
    fascia = [bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i])) for i in range(4)]
    slopes = [
        bm.faces.new((hi[0], hi[1], re, rw)),                # south plane
        bm.faces.new((hi[1], hi[2], re)),                    # east hip
        bm.faces.new((hi[2], hi[3], rw, re)),                # north plane
        bm.faces.new((hi[3], hi[0], rw)),                    # west hip
    ]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 1
    for f in slopes:
        f.material_index = 0
    return make_obj(name, bm, ["MAT_MetalRoof", "MAT_Trim"])


built = []
wall_ring = rect(WALL["u0"], WALL["u1"], WALL["v0"], WALL["v1"])
z0 = ground_min(wall_ring) - 1.0
prism("M_MainBlock", wall_ring, z0, Z_SOFFIT + 0.05, "MAT_Brick")
built.append(("M_MainBlock", round(z0, 2), Z_SOFFIT + 0.05))

hip_roof("M_HipRoof", EAVE, Z_SOFFIT, Z_EAVE, RIDGE, Z_RIDGE)
built.append(("M_HipRoof", Z_SOFFIT, Z_EAVE, Z_RIDGE))

for name, (u0, u1, v0, v1), top in ROOF_OBJ:
    prism(name, rect(u0, u1, v0, v1), 13.5, top, "MAT_MetalPanel")
    built.append((name, 13.5, top))

name, (u0, u1, v0, v1), top = CHIMNEY
prism(name, rect(u0, u1, v0, v1), 12.5, top, "MAT_Brick")
built.append((name, 12.5, top))

for o in coll.objects:
    o["cm_part"] = "massing"
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print("SMITH_HALL massing built:", len(coll.objects), "objects,", tris, "tris")
for b in built:
    print("  ", b)
bpy.ops.wm.save_mainfile()
