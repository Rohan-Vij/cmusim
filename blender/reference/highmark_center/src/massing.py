"""Highmark Center massing (PASS 1). Re-runnable; run headless:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/highmark_center.blend \
        --python blender/reference/highmark_center/src/massing.py

Rebuilds HIGHMARK_CENTER > HIGHMARK_CENTER_MASSING from the numbers below and saves the .blend.

Plan numbers are in the campus grid frame G, TH = -15.5 deg (same frame as ANSYS / Hamerschlag lanes):
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH        (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
u runs ESE (Tech Street -> Park Mansions), v runs NNE (Frew St / south end -> Margaret Morrison St).
Every number is from the 2024 USGS lidar (REF points; src/levels.py level map, src/lidar_probe.py edges/prof with
TH=-15.5). The lidar (Apr-May 2024) sees the finished roofs; Google 3D is construction-era (2023), Street View Nov 2024.

Building: Highmark Center for Health, Wellness and Athletics (Bohlin Cywinski Jackson, completed Aug 2024, ~160,000 gsf,
100 Tech St at Margaret Morrison St). Built into the slope: grade ~16.5-17 at the NW corner (Tech x Margaret Morrison)
rising to ~33 at the SE corner, so the south / east walls are short and the north / west walls tall.
  * M_North       - the north bar along Margaret Morrison St and its two arms (UHS / CaPS / wellness block): flat roof
                    36.60, u 436.9..490.2, v -270.2..-283.6; west arm down to v -302.4; east arm stepping 490.2 / 488.4
                    down to v -297.6.
  * M_West        - the west concourse along Tech St (glazed, fins): roof 33.85 (west) falling to 33.55 (east),
                    u 429.4..449.2, v -383.0..-279 (NW edge slanted, = OSM). West face steps in to u 433.0 at the mid-block
                    entry (v -346.5..-328.5).
  * M_Ledge       - the 30.65 lower roof / cantilever band west of the concourse (v -384..-346.5).
  * M_LedgeN      - the 27.6 lower roof at the mid-block entry (u 428.2..433, v -342.5..-328.5).
  * M_LedgeRamp   - the cascading sloped band from 27.6 (v -342.5) up to 30.65 (v -346.5).
  * M_HallN       - the north gym (auxiliary gym) and the NE tooth: flat 37.82, u 449.2..478.8, v -336.9..-300.0
                    (+ u 477.6..482.0, v -302.8..-297.6).
  * M_Joint       - the 37.17 strip between the two gyms (v -340.7..-336.9).
  * M_HallS       - the retained 1923 Skibo Gymnasium (now the field house; Street View 5299 Frew St, Sep 2022, and
                    review): low gable, ridge 38.44 at u 464.5 along v, eaves 37.88, v -397.6..-340.4 (south wall 2.3 m
                    south of the OSM line, lidar edge at every column). The south end is a small hip (ridge stops
                    HIP = 0.6 m short of the south wall) behind the green tile eave, not a brick gable.
  * M_Penthouse   - raised block at 38.15 north of the NE tooth (u 478..481.4, v -298.2..-293.3; lidar 38.1-38.3),
                    carrying the 39.5 exhaust stack (facades.py).
  * M_CourtW/N/E/S - the main hall's ring around the open court (wellness garden): 37.82 / 38.2 rims; the south rim has
                    a sloped face from 35.5 (v -297.3) up to 37.8 (v -299.7).
  * M_CourtGarden - the 4th-floor wellness garden floor in the court at 31.82 (u 455.8..476.9, v -292.4..-284.6).
  * M_CourtSlot   - the lower court floor at 27.87 (u 455.8..471.8, v -297.3..-292.4).
  * M_RTU1..4     - rooftop units on the north gym (38.4-39.2).
  * M_DockCanopy  - flat canopy (27.1) off the east wall at the service side, a slab clear of the grade.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/highmark_center/ref.json"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL, MCOLL = "HIGHMARK_CENTER", "HIGHMARK_CENTER_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


# ---- plan edges (lidar, first/last returns trimmed ~0.3 m for the 1 m DSM smear) ----
V_N = -270.2                     # north wall on Margaret Morrison St (columns: last -270.0..-271.1)
U_NW = 436.9                     # north bar west wall (rows: first 437.2-437.3)
U_NE, U_NE2, V_NE2 = 490.2, 488.4, -290.0     # east arm: 490.2 down to v -290, then 488.4 (rows last 489.7-490.3 / 488.4-488.5)
V_NES = -297.6                   # east arm south edge (cols 483..489: first -297.7..-298.2)
U_HW = 449.2                     # main hall west wall (rows first 448.8-449.0 south, 449.4-449.5 north)
U_HE = 478.8                     # main hall east wall (rows last 478.4-478.5 north gym; 478-479 col 37.5-37.7)
V_NWS = -302.4                   # north bar west arm south edge over the concourse (C last -302.2..-302.3)
V_HALLN = -283.6                 # main hall / court ring north edge (36.6 -> 38.2 step at v -283.5..-284.0)
TOOTH = (478.0, 482.0, -302.8, -297.2)        # NE tooth at 38.0 (cols 478-481 to v -302.5, rows last 481.3; 38.1 in
                                               # row v -298..-297 to u 480). u 478.0 = hall / east arm step (u 477: 38.19, 478: 36.62)
V_J1, V_J0 = -336.9, -340.4      # 37.17 joint strip between the gyms (v -337.0..-340.6)
V_S = -397.6                     # south wall (columns first -397.5..-398.0)
Z_N = 36.60
Z_HN = 37.82
Z_J = 37.17
Z_EAVE, Z_RIDGE, U_RIDGE = 37.88, 38.44, 464.5  # Skibo gym gable (u profile 37.90 @449.5 .. 38.43 @464.5 .. 37.89 @478.5)
HIP = 0.6                                        # the ridge stops 0.6 m short of the south wall (hip behind the eave)
PENTHOUSE = ("M_Penthouse", 477.9, 481.4, -298.2, -293.3, 38.15)   # lidar plateau 38.1-38.3 (u 478-481.4, v -298..-293.3)

# west concourse: (u, v) ring, CCW. NW slant = OSM (427.33,-281.37)->(436.48,-278.81) (lidar last v -280.8 @429, -279.2 @435)
U_W1, U_W2, U_W3 = 429.6, 433.0, 431.0       # west face north of / at / south of the mid-block entry
V_E1, V_E0 = -328.5, -346.5                  # mid-block entry recess
V_WS = -383.0                                # concourse south wall (cols first -382.7..-383.0)
# The entry recess face is slanted (33.7 roof edge: u 430 @ v -329, 432 @ -333..-341, 431.5 @ -344, 431 @ -346).
WEST_RING = [(U_W3, V_WS), (U_HW, V_WS), (U_HW, V_NWS), (U_NW, V_NWS), (U_NW, -278.95), (U_W1 - 0.2, -281.05),
             (U_W1, V_E1), (432.0, -333.0), (432.4, -341.0), (431.4, -344.5), (U_W3, V_E0)]
Z_W_WEST, Z_W_EAST = 33.85, 33.55            # cols 431: 33.83, 435: 33.76, 439: 33.68, 443: 33.60, 447: 33.52

Z_LEDGE = 30.65                              # 30.5-30.9 band
# west face u 427.0 (v -384..-371), 428.1 (-371..-363), 428.8 (-363..-346.5): 1 m cols, first 30.6 at u 427 / 428 / 429
LEDGE_RING = [(427.0, -384.0), (U_W3, -384.0), (U_W3, V_E0), (428.8, V_E0), (428.8, -363.0), (428.1, -363.0),
              (428.1, -371.0), (427.0, -371.0)]
Z_LEDGE_N = 27.6
LEDGE_N = ("M_LedgeN", 428.2, 432.2, -342.5, V_E1)   # under the slanted recess face
RAMP = (428.8, 431.6, V_E0, -342.5)           # 30.65 at v -346.5 -> 27.6 at v -342.5 (29.5-30.1 / 28.6-29.1 between)

# court (the OSM hole): open above the garden
U_CW, U_CE, U_CE2, V_CB = 455.8, 471.8, 476.9, -290.6    # court west / lower-east / upper-east edge, step at v -290.6
V_CN = -284.6                    # garden north edge (31.8 from v -285.0)
V_GS = -292.4                    # garden -> slot step (31.99 -> 27.9 at v -292.5)
V_CS = -297.3                    # slot south edge, foot of the sloped south face (35.5 at v -297.5)
V_SLOPE_TOP = -299.7             # top of the sloped face (37.6 at -299.5, 37.98 at -300.0)
V_RING_S = -300.0
Z_GARDEN, Z_SLOT, Z_RIM, Z_SLOPE0 = 31.82, 27.87, 38.20, 35.5

# rooftop units on the north gym (point clusters: bbox + 0.2 m, z p90)
RTUS = [("M_RTU1", 459.8, 462.2, -324.9, -322.8, 38.80), ("M_RTU2", 466.0, 472.0, -325.4, -322.5, 38.83),
        ("M_RTU3", 453.6, 456.0, -336.2, -334.9, 39.22), ("M_RTU4", 451.6, 455.7, -320.1, -316.2, 38.36)]
# canopy off the east wall at the service side (27.0-27.1 flat, u 480.2..488.0, v -316.0..-311.2; grade 23.5-26)
CANOPY = ("M_DockCanopy", U_HE, 488.0, -316.2, -311.0, 26.6, 27.1)

MATS = {
    "MAT_BuffBrick": ((0.80, 0.72, 0.58, 1), 0.85, 0.0),      # light brick / terracotta (BCJ: light brick + terracotta)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),
    "MAT_Paving": ((0.62, 0.60, 0.56, 1), 0.9, 0.0),
    "MAT_GreenRoof": ((0.24, 0.34, 0.15, 1), 0.95, 0.0),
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
            i, j = int(math.floor((x - X0) / CELL)), int(math.floor((y - Y0) / CELL))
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
    m.use_backface_culling = True        # opaque + closed/outward: single-sided (glTF doubleSided false)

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
    built.append((name, round(z0, 2), round(top, 2)))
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
    return finish(name, bm, wall, roof, min(zs), max(zs))


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_BuffBrick", roof="MAT_RoofMembrane"):
    return hull(name, [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)], wall, roof)


def prism(name, ring_uv, z0, ztop, wall="MAT_BuffBrick", roof="MAT_RoofMembrane"):
    """Closed prism over a simple (possibly concave) polygon given counter-clockwise in (u, v).
    ztop is a number or a function z(u, v) that is linear (planar top)."""
    zf = ztop if callable(ztop) else (lambda u, v: ztop)
    bm = bmesh.new()
    bot = [bm.verts.new((*W(u, v), z0)) for u, v in ring_uv]
    top = [bm.verts.new((*W(u, v), zf(u, v))) for u, v in ring_uv]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(ring_uv)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    return finish(name, bm, wall, roof, z0, max(zf(u, v) for u, v in ring_uv))


Z0 = ground_min_uv(U_W1, U_NE, V_S, V_N) - 1.0     # footing 1 m below the lowest grade (NW corner, ~16.3)

# ---- north bar (U/L shape around the hall's north end), CCW ----
north_ring = [(U_NW, V_NWS), (U_HW, V_NWS), (U_HW, V_HALLN), (TOOTH[0], V_HALLN), (TOOTH[0], V_NES),
              (U_NE2, V_NES), (U_NE2, V_NE2), (U_NE, V_NE2), (U_NE, V_N), (U_NW, V_N)]
prism("M_North", north_ring, Z0, Z_N)

# ---- west concourse (mono-pitch, falling east) ----
slope = (Z_W_EAST - Z_W_WEST) / (U_HW - U_W1)
prism("M_West", WEST_RING, Z0, lambda u, v: Z_W_WEST + (u - U_W1) * slope)
prism("M_Ledge", LEDGE_RING, Z0, Z_LEDGE, "MAT_MetalPanel", "MAT_MetalPanel")
n_, u0, u1, v0, v1 = LEDGE_N
box(n_, u0, u1, v0, v1, Z0, Z_LEDGE_N, "MAT_MetalPanel", "MAT_MetalPanel")
ru0, ru1, rv0, rv1 = RAMP
hull("M_LedgeRamp", [(u, v, z) for u in (ru0, ru1) for (v, zt) in ((rv0, Z_LEDGE), (rv1, Z_LEDGE_N)) for z in (Z0, zt)],
     "MAT_MetalPanel", "MAT_MetalPanel")

# ---- main hall: north gym + NE tooth ----
hn_ring = [(U_HW, V_J1), (U_HE, V_J1), (U_HE, TOOTH[2]), (TOOTH[1], TOOTH[2]), (TOOTH[1], TOOTH[3]),
           (TOOTH[0], TOOTH[3]), (TOOTH[0], V_RING_S), (U_HW, V_RING_S)]
prism("M_HallN", hn_ring, Z0, Z_HN)
box("M_Joint", U_HW, U_HE, V_J0, V_J1, Z0, Z_J)
# Skibo gym: low gable along v, small hip at the south end (the ridge point is pulled HIP m north of the south wall)
hall_s = []
for (u, z) in ((U_HW, Z_EAVE), (U_RIDGE, Z_RIDGE), (U_HE, Z_EAVE)):
    for v in (V_S, V_J0):
        vt = V_S + HIP if (v == V_S and u == U_RIDGE) else v
        hall_s += [(u, v, Z0), (u, vt, z)]
hull("M_HallS", hall_s, "MAT_BuffBrick", "MAT_RoofMembrane")
n_, u0, u1, v0, v1, zt = PENTHOUSE
box(n_, u0, u1, v0, v1, Z0, zt)

# ---- ring around the court ----
box("M_CourtW", U_HW, U_CW, V_RING_S, V_HALLN, Z0, Z_HN)
box("M_CourtN", U_CW, TOOTH[0], V_CN, V_HALLN, Z0, Z_RIM)
prism("M_CourtE", [(U_CE, V_RING_S), (TOOTH[0], V_RING_S), (TOOTH[0], V_CN), (U_CE2, V_CN), (U_CE2, V_CB), (U_CE, V_CB)],
      Z0, Z_RIM)
hull("M_CourtS", [(u, v, z) for u in (U_CW, U_CE) for (v, zt) in ((V_CS, Z_SLOPE0), (V_SLOPE_TOP, Z_HN), (V_RING_S, Z_HN))
                  for z in (Z0, zt)], "MAT_BuffBrick", "MAT_RoofMembrane")
prism("M_CourtGarden", [(U_CW, V_GS), (U_CE, V_GS), (U_CE, V_CB), (U_CE2, V_CB), (U_CE2, V_CN), (U_CW, V_CN)],
      Z0, Z_GARDEN, "MAT_BuffBrick", "MAT_GreenRoof")
box("M_CourtSlot", U_CW, U_CE, V_CS, V_GS, Z0, Z_SLOT, "MAT_BuffBrick", "MAT_Paving")

for name, u0, u1, v0, v1, zt in RTUS:
    box(name, u0, u1, v0, v1, Z_HN - 0.2, zt, "MAT_MetalPanel", "MAT_MetalPanel")
n_, u0, u1, v0, v1, zb, zt = CANOPY
box(n_, u0, u1, v0, v1, zb, zt, "MAT_MetalPanel", "MAT_MetalPanel")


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
