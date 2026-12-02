"""Posner Hall massing (PASS 1). Re-runnable; run headless:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/posner_hall.blend \
        --python blender/reference/posner_hall/src/massing.py

Rebuilds POSNER_HALL > POSNER_HALL_MASSING from the numbers below and saves the .blend.

Plan numbers are in a grid frame G: u along TH = -15.8 deg (ESE, across the building, from the Kraus Campo side to
Tech St), v = 90 deg further (NNE, the long axis, from Hall of the Arts toward Margaret Morrison / the gym):
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH        (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
TH is the bounding-box minimum of the lidar roof returns; the west and south walls are parallel to it, the north wall
is 0.8 deg off and the Tech St (east) wall splays 2.84 deg (the building is 29.9 m wide at the north end and 25.2 m at
the south end). Every number is from the 2024 USGS lidar (REF points; src/lidar_probe.py prof/edges/grid/hist with
TH=-15.8 and src/walls.py wall-return histograms).

Building (Posner Hall, Tepper School; 1993 by Kallmann McKinnell & Wood, 3 storeys of buff brick with a trellised
metal cornice and a flat roof built for a future 4th floor; the 4th floor was added in 2000 by Design Alliance):
  * M_BodyN/M/S    - the brick block, walls to the roof deck. Three roof bands: north 37.59, middle 38.21
                     (v -312..-331), south 37.68. The low north-centre entrance recess (u 383.6..391.4, 2.9 m deep)
                     is cut out of M_BodyN below the cornice.
  * M_Cornice*     - the 1993 metal cornice, a 1.5 m projecting ledge at 33.35..33.97 on the west, north and east
                     faces (none on the south, where Hall of the Arts abuts at 33.4 / 31.4).
  * M_NorthBay     - the centre bay of the north front above the entrance recess, 33.35 -> 38.57.
  * M_RoofStrip    - the raised centre strip of the roof (38.21) from the north bay to the middle band.
  * M_Skylight     - the gabled atrium skylight on the strip: eaves 38.75, ridge 40.0 along u 387.35.
  * M_RoofBox      - flat-topped roof box south of the skylight, top 40.47.
  * M_MechDeck / M_MechScreen* / M_MechUnit / M_Fan1,2 - the mechanical yard: 39.5 deck inside a 42.95 screen
                     ring, an air-handler block to 43.8 with two fan stacks to 45.3.
  * M_SouthBox     - stair / elevator overrun at the south wall, top 40.5.
  * M_Duct1,2      - low duct casings on the roof south of the mechanical yard.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/posner_hall/ref.json"
TH = -15.8
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL, MCOLL = "POSNER_HALL", "POSNER_HALL_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


# ---- walls (roof-edge scanlines z 36.8-39 every 1-4 m, wall returns z 20-37 in src/walls.py) ----
U_W = 372.1             # west wall (Kraus Campo side): returns 372.0-372.25 at all heights, v -284..-343
U_WS = 373.0            # west wall south of the jog (v < -343.6): roof edge 372.95-373.09, returns 373.0-373.5
V_WJOG = -343.6         # jog between roof edge 372.44 (v -343) and 372.93 (v -344)
V_S = -359.35           # south wall (Hall of the Arts side): returns -359.5..-359.25, roof edge -359.3..-359.5


def U_E(v):
    """East (Tech St) wall: roof edge 398.44 at v -355 -> 401.81 at v -287, linear (residual < 0.15 m)."""
    return 398.44 + 0.04956 * (v + 355.0)


def V_N(u):
    """North wall: roof edge -284.0 at u 372-382, -283.6 at u 398-401; wall returns -284.25..-283.75."""
    return -284.0 + 0.0134 * (u - 372.1)


# ---- roof bands (prof rows at u 374-380: -311.5 37.62 | -312.5 38.21 ... -330.5 38.15 | -331.5 37.68) ----
V_MID_N, V_MID_S = -312.0, -331.0
Z_ROOF_N, Z_ROOF_M, Z_ROOF_S = 37.59, 38.21, 37.68

# ---- 1993 cornice ledge: top 33.92-34.0 (zmed of the ledge scanlines), 1.5 m out from the wall ----
Z_LEDGE_BOT, Z_LEDGE_TOP = 33.35, 33.97
LEDGE = 1.5             # W outer 370.5-370.8, N outer -282.4..-282.7, E outer = east wall + 1.47..1.58
V_LEDGE_E_S = -357.0    # east ledge ends at the SE corner block (ledge scanline v -355 reaches 400.02, -358 does not)

# ---- north-centre bay: no ledge over u 383.6..391.4; low wall returns at v -287..-286.75 (entrance recess) ----
U_BAY0, U_BAY1 = 383.6, 391.4
V_RECESS = -286.9
Z_BAY = 38.57           # rows v -284.5..-286.5: 38.52-38.59
V_BAY_S = -287.2        # 38.57 -> 38.21 step between rows -286.5 and -287.5

# ---- skylight (cols u 383.8..391.2; ridge 39.97-40.01 at u 387.2-387.8; slope 0.337) ----
SKY = dict(u0=383.6, u1=391.1, v0=-317.8, v1=-300.0, eave=38.75, ridge=40.0, ur=387.35)
ROOFBOX = (383.9, 390.2, -331.2, -317.9, 40.47)      # scanlines v -318..-331, top 40.43-40.53

# ---- mechanical yard (1 m max grid): screen ring u 380.6..392.7, v -347.9..-334.2, top 42.9-43.0; deck 39.5 ----
MECH = (380.6, 392.7, -347.9, -334.2)
Z_SCREEN, Z_MDECK, T_SCREEN = 42.95, 39.5, 0.4
MUNIT = (383.0, 390.0, -346.5, -335.5, 43.8)         # 43.6-44.1 plateau
FANS = [((386.7, -337.3), 1.6, 44.85), ((386.7, -343.4), 1.6, 44.85)]   # two fan stacks; DSM 44.8 at the worst cell (review fix: was 45.3)

SOUTHBOX = (378.0, 384.8, V_S, -356.8, 40.5)          # 40.4-40.6, 0.5 m grid
DUCTS = [(383.5, 385.5, -356.5, -348.0, 38.8), (385.5, 387.6, -353.8, -349.3, 38.6)]

MATS = {
    "MAT_BuffBrick": ((0.80, 0.70, 0.55, 1), 0.85, 0.0),     # buff brick (Street View, Tech St)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # cornice, screens, overruns: light grey metal
    "MAT_SkylightGlass": ((0.42, 0.55, 0.53, 1), 0.1, 0.2),   # green-grey tint (Google 3D; review fix)
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def ground_min_uv(u0, u1, v0, v1, buf=1.5):
    best = None
    u = u0 - buf
    while u <= u1 + buf:
        v = v0 - buf
        while v <= v1 + buf:
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
            v += 1.0
        u += 1.0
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

for n, (col, rough, metal) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal

built = []


def finish(name, bm, wall, roof, z0, top):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mats = [wall] + ([roof] if roof != wall else [])
    for f in bm.faces:
        f.material_index = mats.index(roof) if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob["ground"] = round(z0, 2)
    built.append((name, round(z0, 2), top))
    return ob


def hull(name, pts_uvz, wall, roof):
    """Closed convex solid from G-frame points (u, v, z); coplanar triangles merged into n-gons."""
    bm = bmesh.new()
    for u, v, z in pts_uvz:
        bm.verts.new((*W(u, v), z))
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    for g in res.get("geom_interior", []):
        if isinstance(g, bmesh.types.BMVert):
            bm.verts.remove(g)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts[:], edges=bm.edges[:])
    zs = [p[2] for p in pts_uvz]
    return finish(name, bm, wall, roof, min(zs), round(max(zs), 2))


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_MetalPanel", roof="MAT_RoofMembrane"):
    return hull(name, [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)], wall, roof)


def quad(name, corners_uv, z0, z1, wall, roof):
    """Convex prism over four (u, v) corners."""
    return hull(name, [(u, v, z) for (u, v) in corners_uv for z in (z0, z1)], wall, roof)


def prism(name, ring_uv, z0, z1, wall, roof):
    """Closed prism over a simple (possibly concave) polygon given counter-clockwise in (u, v)."""
    bm = bmesh.new()
    bot = [bm.verts.new((*W(u, v), z0)) for u, v in ring_uv]
    top = [bm.verts.new((*W(u, v), z1)) for u, v in ring_uv]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(ring_uv)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    return finish(name, bm, wall, roof, z0, z1)


Z0 = ground_min_uv(U_W, 402.0, V_S, -283.6) - 1.0   # footing 1 m below the lowest grade (NE corner, Tech St)

# ---- brick block in three roof bands (counter-clockwise rings in u, v) ----
ringN = [(U_W, V_MID_N), (U_E(V_MID_N), V_MID_N), (U_E(V_N(401.9)), V_N(401.9)),
         (U_BAY1, V_N(U_BAY1)), (U_BAY1, V_RECESS), (U_BAY0, V_RECESS), (U_BAY0, V_N(U_BAY0)), (U_W, V_N(U_W))]
prism("M_BodyN", ringN, Z0, Z_ROOF_N, "MAT_BuffBrick", "MAT_RoofMembrane")
quad("M_BodyM", [(U_W, V_MID_S), (U_E(V_MID_S), V_MID_S), (U_E(V_MID_N), V_MID_N), (U_W, V_MID_N)],
     Z0, Z_ROOF_M, "MAT_BuffBrick", "MAT_RoofMembrane")
ringS = [(U_WS, V_S), (U_E(V_S), V_S), (U_E(V_MID_S), V_MID_S), (U_W, V_MID_S), (U_W, V_WJOG), (U_WS, V_WJOG)]
prism("M_BodyS", ringS, Z0, Z_ROOF_S, "MAT_BuffBrick", "MAT_RoofMembrane")

# ---- north-centre bay over the entrance recess ----
quad("M_NorthBay", [(U_BAY0, V_BAY_S), (U_BAY1, V_BAY_S), (U_BAY1, V_N(U_BAY1)), (U_BAY0, V_N(U_BAY0))],
     Z_LEDGE_BOT, Z_BAY, "MAT_BuffBrick", "MAT_RoofMembrane")

# ---- 1993 cornice ledge (closed boxes, overlapping the walls by 0.1 m) ----
LB, LT = Z_LEDGE_BOT, Z_LEDGE_TOP
VNo = lambda u: V_N(u) + LEDGE      # noqa: E731  outer north edge
quad("M_CorniceW", [(U_W - LEDGE, V_WJOG), (U_W + 0.1, V_WJOG), (U_W + 0.1, VNo(U_W - LEDGE)), (U_W - LEDGE, VNo(U_W - LEDGE))],
     LB, LT, "MAT_MetalPanel", "MAT_MetalPanel")
quad("M_CorniceNW", [(U_W - LEDGE, V_N(U_W) - 0.1), (U_BAY0, V_N(U_BAY0) - 0.1), (U_BAY0, VNo(U_BAY0)), (U_W - LEDGE, VNo(U_W - LEDGE))],
     LB, LT, "MAT_MetalPanel", "MAT_MetalPanel")
uNE = U_E(V_N(401.9)) + LEDGE
quad("M_CorniceNE", [(U_BAY1, V_N(U_BAY1) - 0.1), (uNE, V_N(uNE) - 0.1), (uNE, VNo(uNE)), (U_BAY1, VNo(U_BAY1))],
     LB, LT, "MAT_MetalPanel", "MAT_MetalPanel")
vNE = VNo(uNE)
quad("M_CorniceE", [(U_E(V_LEDGE_E_S) - 0.1, V_LEDGE_E_S), (U_E(V_LEDGE_E_S) + LEDGE, V_LEDGE_E_S),
                    (U_E(vNE) + LEDGE, vNE), (U_E(vNE) - 0.1, vNE)],
     LB, LT, "MAT_MetalPanel", "MAT_MetalPanel")

# ---- roof: centre strip, skylight, roof box ----
box("M_RoofStrip", U_BAY0, U_BAY1, V_MID_N, V_BAY_S, Z_ROOF_N - 0.2, Z_ROOF_M, "MAT_BuffBrick", "MAT_RoofMembrane")
s = SKY
pts = [(u, v, Z_ROOF_M - 0.2) for u in (s["u0"], s["u1"]) for v in (s["v0"], s["v1"])]
pts += [(u, v, s["eave"]) for u in (s["u0"], s["u1"]) for v in (s["v0"], s["v1"])]
pts += [(s["ur"], v, s["ridge"]) for v in (s["v0"], s["v1"])]
hull("M_Skylight", pts, "MAT_MetalPanel", "MAT_SkylightGlass")
a = ROOFBOX
box("M_RoofBox", a[0], a[1], a[2], a[3], Z_ROOF_M - 0.2, a[4])

# ---- mechanical yard ----
u0, u1, v0, v1 = MECH
box("M_MechDeck", u0, u1, v0, v1, Z_ROOF_S - 0.2, Z_MDECK)
t = T_SCREEN
box("M_MechScreenS", u0, u1, v0, v0 + t, Z_MDECK - 0.1, Z_SCREEN, "MAT_MetalPanel", "MAT_MetalPanel")
box("M_MechScreenN", u0, u1, v1 - t, v1, Z_MDECK - 0.1, Z_SCREEN, "MAT_MetalPanel", "MAT_MetalPanel")
box("M_MechScreenW", u0, u0 + t, v0 + t, v1 - t, Z_MDECK - 0.1, Z_SCREEN, "MAT_MetalPanel", "MAT_MetalPanel")
box("M_MechScreenE", u1 - t, u1, v0 + t, v1 - t, Z_MDECK - 0.1, Z_SCREEN, "MAT_MetalPanel", "MAT_MetalPanel")
a = MUNIT
box("M_MechUnit", a[0], a[1], a[2], a[3], Z_MDECK - 0.1, a[4], "MAT_MetalPanel", "MAT_MetalPanel")
for k, ((cu, cv), r, ztop) in enumerate(FANS, 1):
    ring = [(cu + r * math.cos(math.radians(22.5 + 45 * i)), cv + r * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
    hull(f"M_Fan{k}", [(u, v, z) for (u, v) in ring for z in (MUNIT[4] - 0.1, ztop)], "MAT_MetalPanel", "MAT_MetalPanel")

# ---- south overrun and ducts ----
a = SOUTHBOX
box("M_SouthBox", a[0], a[1], a[2], a[3], Z_ROOF_S - 0.2, a[4])
for k, a in enumerate(DUCTS, 1):
    box(f"M_Duct{k}", a[0], a[1], a[2], a[3], Z_ROOF_S - 0.2, a[4], "MAT_MetalPanel", "MAT_MetalPanel")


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
print("MASSING built", len(coll.objects), "objects", tris, "tris, footing", round(Z0, 2))
for b in built:
    print("  ", b)
if __name__ != "__v__":          # a later pass may re-exec this file and save itself
    bpy.ops.wm.save_mainfile()
