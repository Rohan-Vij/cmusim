"""Warner Hall massing (PASS 1). Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/warner_hall.blend \
        --python blender/reference/warner_hall/src/massing.py

Rebuilds collection WARNER_HALL > WARNER_HALL_MASSING from the numbers below and saves the .blend.

Plan numbers are in the building grid frame G: u along TH = -15.0 deg (15 deg clockwise from east, i.e. the long
Forbes-side axis is v), v = 90 deg further (x = u cos TH - v sin TH, y = u sin TH + v cos TH).
Every number comes from the 2024 USGS 3DEP lidar points in ref.json (src/edges.py, src/probe.py, src/uvmap.py):
  * main slab (M_Upper L2..roof over a recessed M_GroundFloor): roof-point extents u 187.4..206.15, v -59.5..-25.7 (walls placed ~0.05-0.1 m beyond the last points)
  * roof membrane 40.75 (p50 of 5.5k interior points, IQR 40.74-40.78); parapet ring 41.30 (p50 of edge points)
  * two pairs of full-height piers proud of both long faces by ~0.95 m, 3.5 m wide, top 40.45 (wall-hit points
    z 20-40.4 at u 186.3 / 207.1, v -56.5..-53.0 and -32.0..-28.5)
  * penthouse: solid north block roof 44.95, open-top screened mech enclosure south of it (rim 44.8), a lattice
    antenna mast at its NW corner with platforms at 50.1 / 52.9 / 55.7
  * east entrance canopy: flat 20.35, u 206.2..209.35, v -45.75..-39.65 (126 points, z p5-p95 20.08-20.37)
Grade is flat: DEM 16.3-16.8 all round (ground median 16.64).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/warner_hall/ref.json"
TOP, COLL = "WARNER_HALL", "WARNER_HALL_MASSING"
TH = -15.0
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


# ---- main slab -------------------------------------------------------------------------------
U0, U1, V0, V1 = 187.35, 206.20, -59.60, -25.65   # outer wall / roof-edge line
Z_ROOF = 40.75                                       # roof membrane
Z_PARAPET = 41.30                                    # parapet / coping top
PARAPET_T = 0.40                                     # parapet thickness (white coping band)
PIER_D = 0.95                                        # piers project this far beyond the long faces
PIERS_V = [(-56.50, -53.00), (-32.00, -28.50)]      # south pair, north pair (both long faces)
Z_PIER = 40.45
# ground floor (imagery, Street View 2013/2017): glass + expanded-metal screen walls set back under the upper floors;
# a deep soffit on the short ends (N walkway / S lawn), shallower on the long faces. Depths are estimates from photos.
Z_L2 = 20.35                                         # underside of the white L2 band = soffit (facade pass: W-face Street View
                                                     # 2017 photogrammetry, band 1.0 m, 5 storeys of 3.82 m to the 40.45 coping line;
                                                     # flush with the 20.35 lidar top of the east canopy). Was 21.60 in pass 1.
RECESS = dict(n=2.0, s=2.5, e=1.0, w=1.0)

# ---- rooftop ---------------------------------------------------------------------------------
PH_SOLID = dict(name="M_Penthouse", r=(193.25, 200.45, -43.60, -34.40), top=44.95)
# PASS 4 (review defect 8): the lidar shows a notch in the penthouse's SW corner (u 193.25..196.0, v -43.6..-42.0,
# raw z 41.5-42.4): a stair landing ~1.15 m above the membrane. The penthouse is an L in plan; the landing is its own box.
PH_NOTCH = dict(u1=196.00, v1=-42.00, top=41.90)
PH_RING = [(PH_NOTCH["u1"], -43.60), (200.45, -43.60), (200.45, -34.40), (193.25, -34.40),
           (193.25, PH_NOTCH["v1"]), (PH_NOTCH["u1"], PH_NOTCH["v1"])]   # CCW in the grid frame
ENCL = dict(r=(192.60, 200.80, -50.60, -43.60), top=44.80, t=0.30)   # screened mech enclosure walls
ROOF_ITEMS = [
    # name, (u0,u1,v0,v1), top      -- all sit on the roof membrane (z0 = Z_ROOF - 0.05)
    ("M_PH_NorthLouver", (193.60, 197.40, -34.60, -33.45), 46.90),   # duct/louver housing on the PH north edge
    ("M_Encl_UnitWest", (193.00, 195.90, -47.60, -44.60), 43.70),   # equipment inside the enclosure
    ("M_Encl_CoolingEast", (199.40, 200.495, -48.80, -44.80), 47.00),  # cooling units along the enclosure's east side
                                                                    # (PASS 4: trimmed 5 mm short of M_Encl_WallE's inner face, no coplanar overlap)
    ("M_Encl_UnitsSouth", (192.80, 196.30, -50.40, -48.00), 46.80),  # PASS 4: was 46.30; raw p90 46.96  # units along the enclosure's south side
    ("M_Encl_EquipCentre", (196.00, 199.40, -48.00, -45.00), 41.80),  # low equipment / pads in the middle
    ("M_RoofStack_South", (196.50, 197.40, -51.80, -50.60), 46.80),  # exhaust stack just south of the enclosure
    ("M_RoofUnit_West", (190.80, 192.30, -41.60, -38.90), 42.25),    # rooftop unit west of the penthouse
    ("M_RoofUnit_West2", (191.30, 192.50, -36.00, -34.80), 42.00),
    ("M_RoofVent_NW", (189.95, 190.45, -26.60, -26.20), 42.35),      # small vent near the NW parapet
]
MAST = dict(name="M_AntennaMast", r=(192.40, 194.20, -45.50, -43.80), z0=44.80, top=55.75)

# ---- entrance canopy (east face) ---------------------------------------------------------------
CANOPY = dict(name="M_CanopyEast", r=(206.20, 209.35, -45.75, -39.65), z0=19.95, top=20.35)

MATS = {
    "MAT_CurtainWall": ((0.10, 0.11, 0.12, 1), 0.25, 0.3),     # dark glass + dark spandrel bands (facade pass)
    "MAT_WhitePanel": ((0.86, 0.86, 0.84, 1), 0.7, 0.0),       # white piers, corner piers, coping band
    "MAT_RoofMembrane": ((0.45, 0.33, 0.27, 1), 0.85, 0.0),    # brown-red membrane (imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),
    "MAT_MetalDark": ((0.25, 0.26, 0.27, 1), 0.5, 0.6),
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
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    return ob


built = []
slab = rect(U0, U1, V0, V1)
ZB = ground_min(slab, buf=3.0) - 1.0
prism("M_Upper", slab, Z_L2, Z_ROOF, "MAT_CurtainWall", "MAT_RoofMembrane")
base = rect(U0 + RECESS["w"], U1 - RECESS["e"], V0 + RECESS["s"], V1 - RECESS["n"])
prism("M_GroundFloor", base, ZB, Z_L2 + 0.05, "MAT_CurtainWall", "MAT_WhitePanel")
built.append(("M_Upper", Z_L2, Z_ROOF))
built.append(("M_GroundFloor", "u %.2f..%.2f v %.2f..%.2f" % (U0 + RECESS["w"], U1 - RECESS["e"], V0 + RECESS["s"], V1 - RECESS["n"]), round(ZB, 2), Z_L2))

# parapet ring (four strips; the long strips run the full length, the short ones fit between them)
T = PARAPET_T
z0p = Z_ROOF - 0.05
for nm, r in (("M_Parapet_W", (U0, U0 + T, V0, V1)), ("M_Parapet_E", (U1 - T, U1, V0, V1)),
              ("M_Parapet_S", (U0 + T, U1 - T, V0, V0 + T)), ("M_Parapet_N", (U0 + T, U1 - T, V1 - T, V1))):
    prism(nm, rect(*r), z0p, Z_PARAPET, "MAT_WhitePanel")

# piers on both long faces (west = u0 side, east = u1 side)
for i, (pv0, pv1) in enumerate(PIERS_V):
    tag = "S" if i == 0 else "N"
    prism("M_Pier_W" + tag, rect(U0 - PIER_D, U0 + 0.05, pv0, pv1), ZB, Z_PIER, "MAT_WhitePanel")
    prism("M_Pier_E" + tag, rect(U1 - 0.05, U1 + PIER_D, pv0, pv1), ZB, Z_PIER, "MAT_WhitePanel")
    built.append(("M_Pier_*" + tag, pv0, pv1, Z_PIER))

# penthouse
p = PH_SOLID
prism(p["name"], [W(u, v) for u, v in PH_RING], Z_ROOF - 0.05, p["top"], "MAT_MetalPanel", "MAT_RoofMembrane")
prism("M_PH_Landing", rect(p["r"][0], PH_NOTCH["u1"], p["r"][2], PH_NOTCH["v1"]), Z_ROOF - 0.05, PH_NOTCH["top"],
      "MAT_MetalPanel", "MAT_RoofMembrane")
built.append((p["name"], p["r"], p["top"]))
eu0, eu1, ev0, ev1 = ENCL["r"]
t = ENCL["t"]
for nm, r in (("M_Encl_WallW", (eu0, eu0 + t, ev0, ev1)), ("M_Encl_WallE", (eu1 - t, eu1, ev0, ev1)),
              ("M_Encl_WallS", (eu0 + t, eu1 - t, ev0, ev0 + t))):
    prism(nm, rect(*r), Z_ROOF - 0.05, ENCL["top"], "MAT_MetalPanel")
built.append(("M_Encl_* (screen)", ENCL["r"], ENCL["top"]))
for nm, r, top in ROOF_ITEMS:
    prism(nm, rect(*r), Z_ROOF - 0.05, top, "MAT_MetalPanel")
    built.append((nm, r, top))
m = MAST
prism(m["name"], rect(*m["r"]), m["z0"], m["top"], "MAT_MetalDark")
built.append((m["name"], m["r"], m["top"]))

c = CANOPY
prism(c["name"], rect(*c["r"]), c["z0"], c["top"], "MAT_WhitePanel")
built.append((c["name"], c["r"], c["z0"], c["top"]))

tris = sum(sum(len(pp.vertices) - 2 for pp in o.data.polygons) for o in coll.objects)
print("MASSING built", len(coll.objects), "objects", tris, "tris")
for b in built:
    print("  ", b)
bpy.ops.wm.save_mainfile()
