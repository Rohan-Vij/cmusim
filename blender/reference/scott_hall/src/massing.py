"""Scott Hall massing (PASS 1). Re-runnable; run headless:

    blender -b blender/scott_hall.blend --python blender/reference/scott_hall/src/massing.py

Rebuilds collection SCOTT_HALL > SCOTT_HALL_MASSING from the numbers below and saves the .blend.
Plan numbers are in the building grid frame G: u along TH = -15.5 deg (CCW from east, i.e. ESE, parallel to the
long north wall on Hamerschlag Dr), v = 90 deg further (NNE):
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH.
Every number comes from the 2024 USGS lidar (src/lidar_probe.py with TH=-15.5, src/facade_returns.py): raw points
rotated into G, outermost roof returns per 1-2 m strip, roof levels from point medians, wall bands from
facade returns. The OSM outline (relation/13441031) agrees to ~0.3 m except where noted in NOTES.md.

Building (Sherman and Joyce Bowie Scott Hall, OFFICE 52 + Stantec, 2016): a four-storey glass "North Wing"
box lifted over the Junction Hollow slope on sloped white columns, tied to grade on the east by a dark
split-face masonry block and stair/mechanical tower against Wean Hall.
  * M_Box / M_BoxWest - the glazed box, soffit Z_SOFFIT (open undercroft: ground falls from 0 at the south
                        wall to -14 at the NW corner), roof 23.0 (west bay u < -61.1 is 22.25).
  * M_Tower           - masonry tower u -29.6..-22.0, full depth, grade -> 28.55 (lidar 28.5-28.6).
  * M_East            - masonry block east of the tower (incl. the 5.7 m bump-out toward Wean), grade -> 23.0.
  * M_Base            - enclosed masonry base under the box, u -52.6 .. tower, grade -> soffit; west of it the
                        undercroft is open (sloped white V-columns, fenced equipment yard).
  * M_YardEnclosureW/E, M_PadN - north service yard: grey metal equipment enclosures on a platform above
                        Hamerschlag Dr and a solid equipment pad / landing (top -5.3) against the base wall.
  * rooftop: mechanical screens (25.45), equipment blocks (26.2-27.8) on the box; on the tower a 30.65
    penthouse with exhaust stacks to 33.3.
  * M_Bridge          - open walkway deck from the Mall level (13.85) over the service court to Hamerschlag Hall.
  * M_Pavilion        - glazed entry pavilion of the (underground) Bertucci Nanotechnology Wing, second OSM ring,
                        on the Mall-level green roof; folded roof 18.4 (NW/SE corners) .. 19.4 (NE/SW ridge).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/scott_hall/ref.json"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL, MCOLL = "SCOTT_HALL", "SCOTT_HALL_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# --- levels ------------------------------------------------------------------------------------
Z_ROOF = 23.0        # main roof (lidar median 22.95-23.05)
Z_ROOF_W = 22.25     # west bay roof (u -68.05..-61.1, lidar 22.2-22.3)
Z_SOFFIT = 4.0       # underside of the glass box (yard cage tops out ~3.5-4.0 under it; south-wall
                     # shade bands at 8.25 / 12.6 / 17.0 / 21.0 give a 4.4 m floor rhythm from ~3.9)
Z_TOWER = 28.55      # tower roof (lidar 28.47-28.60)

# --- plan edges (G) ----------------------------------------------------------------------------
U_W = -68.05         # west wall (lidar -67.9..-68.15 over v -256..-228)
U_WBAY = -61.1       # step between the 22.25 west bay and the 23.0 roof
V_N = -227.85        # north wall of the box (lidar -227.75..-227.95)
U_T0, U_T1 = -29.6, -22.0      # tower west / east faces (lidar -29.5..-29.8 / -21.9..-22.0)
V_TN, V_TS = -227.35, -260.6   # tower north (0.5 m proud of the box) / south roof edge
U_E1 = -16.3         # bump-out east face toward Wean (lidar -16.24..-16.44)
V_EN, V_ES = -232.7, -254.0    # bump-out north face / step back to U_E2
U_E2 = -18.8         # east face south of the bump-out (lidar -18.6..-18.9)


def v_south(u):
    """South wall: two straight runs meeting at u -32.83 (lidar outermost returns, OSM vertex at -33.66)."""
    if u <= -32.83:
        return -256.38 - 0.1472 * (u + 66.0)
    return -263.49 - 0.461 * (u + 28.0)


U_KINK = -32.83

BOX_W = [(U_W, v_south(U_W)), (U_WBAY, v_south(U_WBAY)), (U_WBAY, V_N), (U_W, V_N)]
BOX = [(U_WBAY, v_south(U_WBAY)), (U_KINK, v_south(U_KINK)), (U_T0, v_south(U_T0)), (U_T0, V_N), (U_WBAY, V_N)]
TOWER = rect(U_T0, U_T1, V_TS, V_TN)
EAST = [(U_T0, v_south(U_T0)), (U_T0, V_TS), (U_T1, V_TS), (U_T1, V_EN), (U_E1, V_EN), (U_E1, V_ES),
        (U_E2, V_ES), (U_E2, v_south(U_E2))]

# rooftop: name, (u0, u1, v0, v1), top, wall   (all sit on the roof below them)
ROOFTOP = [
    ("M_ScreenN", (-57.0, -32.0, -236.0, -234.0), 25.45, "MAT_MetalScreen"),
    ("M_ScreenW", (-57.0, -55.0, -248.0, -236.0), 25.45, "MAT_MetalScreen"),
    ("M_ScreenE1", (-35.0, -33.0, -244.0, -236.0), 25.6, "MAT_MetalScreen"),
    ("M_ScreenE2", (-35.0, -33.0, -251.0, -247.0), 25.6, "MAT_MetalScreen"),
    ("M_EquipW", (-54.0, -49.0, -250.0, -238.0), 26.2, "MAT_MetalPanel"),
    ("M_EquipC", (-42.0, -35.0, -251.0, -238.0), 26.3, "MAT_MetalPanel"),
    ("M_EquipCW", (-44.0, -42.0, -251.0, -238.0), 27.8, "MAT_MetalPanel"),
    ("M_EquipS", (-44.0, -29.6, -254.0, -251.0), 27.8, "MAT_MetalPanel"),
    ("M_EquipE", (-33.0, -29.6, -251.0, -235.0), 26.3, "MAT_MetalPanel"),
    ("M_EquipTS", (-31.6, -29.6, -256.0, -254.0), 26.6, "MAT_MetalPanel"),
]
TOWER_TOP = [
    ("M_Penthouse", (-28.0, -22.0, -247.0, -238.0), Z_TOWER, 30.65, "MAT_MetalPanel"),
    ("M_StacksN", (-27.0, -25.0, -246.0, -239.0), 30.65, 33.4, "MAT_MetalPanel"),
    ("M_StacksS", (-25.0, -22.0, -252.0, -247.0), Z_TOWER, 33.2, "MAT_MetalPanel"),
]

# walkway to Hamerschlag Hall: deck/roof top 13.85 (lidar 13.80-13.88), u -33.1..-30.8, v -274.5 .. south wall
BRIDGE = ((-33.1, -30.8, -274.5, v_south(-30.8) + 0.05), 12.9, 13.85)

# enclosed masonry base under the box, east of the open V-column undercroft: north face recessed 0.42 m behind
# the glass (lidar wall returns v -228.27 from grade to 3.9 over u -52.9..-29.6), west face u -52.6 (u-histogram
# peak of sub-soffit returns). Street View (Hamerschlag Dr, Sep 2023): same dark brick with white accent bars as
# the tower; west of it the box is carried on sloped white columns over a fenced equipment yard.
U_BASE_W = -52.6
V_BASE_N = -228.27
# service yard on the north (Hamerschlag Dr side), raised over the road (DEM -10..-12):
#   grey metal-panel equipment enclosures (Street View) and a canopy off the base wall
YARD = [
    ("M_YardEnclosureW", (-58.4, -50.5, -226.6, -221.4), -7.7, "MAT_MetalPanel"),   # lidar top -8.2..-7.3
    ("M_YardEnclosureE", (-46.6, -33.8, -227.6, -219.0), -8.1, "MAT_MetalPanel"),   # lidar top -8.4..-7.9
]
# flat -5.3 return off the base wall, only over u -38..-30.7 (over -46..-38 the lidar reads the -7..-9 enclosure
# roof / yard). 1.4 m above grade at its east end and no canopy in Street View (Sep 2023) over the base door, so it
# is modelled as a solid equipment pad / landing from grade (review fix; was a thin canopy u -45.3..-30.7).
PAD_N = ((-38.5, -30.7, -225.0, V_BASE_N), -5.3)

# Bertucci entry pavilion (OSM ring 1): u -28.65..-18.4, v -288.3..-278.25, folded roof
PAV = (-28.65, -18.4, -288.3, -278.25)
PAV_Z = {"NW": 18.4, "NE": 19.4, "SE": 18.4, "SW": 19.4}

MATS = {
    "MAT_CurtainGlass": (0.32, 0.42, 0.46, 1),   # blue-green curtain wall (facade pass splits glass/shades)
    "MAT_MasonryDark": (0.30, 0.30, 0.31, 1),    # dark grey split-face CMU (Street View, north side)
    "MAT_RoofMembrane": (0.78, 0.78, 0.76, 1),   # white membrane roof (top-down imagery)
    "MAT_MetalPanel": (0.62, 0.64, 0.66, 1),
    "MAT_MetalScreen": (0.70, 0.71, 0.72, 1),
    "MAT_Concrete": (0.72, 0.71, 0.68, 1),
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


parent = bpy.data.collections.get(COLL)
if parent is None:
    parent = bpy.data.collections.new(COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(MCOLL)
if coll is None:
    coll = bpy.data.collections.new(MCOLL)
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
        bsdf.inputs["Roughness"].default_value = 0.85
        if n in ("MAT_MetalPanel", "MAT_MetalScreen"):
            bsdf.inputs["Metallic"].default_value = 0.5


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


def prism(name, ring_g, z0, z1, wall, roof="MAT_RoofMembrane", bottom=None):
    ring = [W(u, v) for u, v in ring_g]
    if signed_area(ring) < 0:
        ring = ring[::-1]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    fb = bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    mats = [wall]
    for extra in (roof, bottom):
        if extra and extra not in mats:
            mats.append(extra)
    if roof:
        ft.material_index = mats.index(roof)
    if bottom:
        fb.material_index = mats.index(bottom)
    ob = make_obj(name, bm, mats)
    ob["ground"] = round(z0, 2)
    return ob


built = []


def add(name, ring_g, z0, z1, wall, roof="MAT_RoofMembrane", bottom=None):
    prism(name, ring_g, z0, z1, wall, roof, bottom)
    built.append((name, round(z0, 2), z1))


def grade(ring_g):
    return ground_min([W(u, v) for u, v in ring_g]) - 1.0


# glass box (floating over the slope; soffit is a concrete underside)
add("M_BoxWest", BOX_W, Z_SOFFIT, Z_ROOF_W, "MAT_CurtainGlass", bottom="MAT_Concrete")
add("M_Box", BOX, Z_SOFFIT, Z_ROOF, "MAT_CurtainGlass", bottom="MAT_Concrete")
# masonry tower and east block down to grade
add("M_Tower", TOWER, grade(TOWER), Z_TOWER, "MAT_MasonryDark")
add("M_East", EAST, grade(EAST), Z_ROOF, "MAT_MasonryDark")

for name, (u0, u1, v0, v1), top, wall in ROOFTOP:
    add(name, rect(u0, u1, v0, v1), Z_ROOF - 0.05, top, wall)
for name, (u0, u1, v0, v1), zb, zt, wall in TOWER_TOP:
    add(name, rect(u0, u1, v0, v1), zb - 0.05, zt, wall)

BASE = [(U_BASE_W, v_south(U_BASE_W)), (U_KINK, v_south(U_KINK)), (U_T0, v_south(U_T0)), (U_T0, V_BASE_N),
        (U_BASE_W, V_BASE_N)]
add("M_Base", BASE, grade(BASE), Z_SOFFIT, "MAT_MasonryDark", roof=None)
for name, (u0, u1, v0, v1), top, wall in YARD:
    ring = rect(u0, u1, v0, v1)
    add(name, ring, grade(ring), top, wall, roof=wall)
(cu0, cu1, cv0, cv1), cz1 = PAD_N
_pad = rect(cu0, cu1, cv0, cv1)
add("M_PadN", _pad, grade(_pad), cz1, "MAT_MetalPanel", roof="MAT_MetalPanel")

(bu0, bu1, bv0, bv1), bz0, bz1 = BRIDGE
add("M_Bridge", rect(bu0, bu1, bv0, bv1), bz0, bz1, "MAT_Concrete")


def pavilion():
    u0, u1, v0, v1 = PAV
    corners = {"SW": (u0, v0), "SE": (u1, v0), "NE": (u1, v1), "NW": (u0, v1)}
    ring = [W(*corners[k]) for k in ("SW", "SE", "NE", "NW")]
    z0 = ground_min(ring) - 1.0
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, PAV_Z[k])) for (x, y), k in zip(ring, ("SW", "SE", "NE", "NW"))]
    bm.faces.new(bot[::-1])
    # roof folded along the SW-NE ridge
    r1 = bm.faces.new((top[0], top[1], top[2]))
    r2 = bm.faces.new((top[0], top[2], top[3]))
    for i in range(4):
        bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    r1.material_index = r2.material_index = 1
    make_obj("M_Pavilion", bm, ["MAT_CurtainGlass", "MAT_MetalPanel"])
    built.append(("M_Pavilion", round(z0, 2), (18.4, 19.4)))


pavilion()


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (object space; massing objects sit at the identity transform)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


for o in coll.objects:
    o.data.update()
    box_uv(o.data)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print("MASSING built", len(coll.objects), "objects", tris, "tris")
for b in built:
    print("  ", b)
if __name__ != "__v__":          # facades.py re-execs this file and saves itself
    bpy.ops.wm.save_mainfile()
