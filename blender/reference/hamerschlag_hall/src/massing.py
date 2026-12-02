"""Hamerschlag Hall massing (PASS 1). Re-runnable; run headless:

    blender -b blender/hamerschlag_hall.blend --python blender/reference/hamerschlag_hall/src/massing.py

Rebuilds HAMERSCHLAG_HALL > HAMERSCHLAG_HALL_MASSING from the numbers below and saves the .blend.
Plan numbers are in the campus grid frame G: u along TH = -15.5 deg (ESE, parallel to the east wing and the Mall),
v = 90 deg further (NNE):   x = u cos TH - v sin TH,   y = u sin TH + v cos TH.
Every number comes from the 2024 USGS lidar (src/lidar_probe.py, src/tower_probe.py with TH=-15.5): outermost roof
returns per 1-2 m strip, roof levels from point medians, the drum radius from a circle fit. The OSM outline
(way/27551077) is badly off here: it puts the hollow-side wing ~6 m too far east and the east wing ~9 m too far
north (it includes the Mall-level roof north of the wing). See NOTES.md.

Building (Machinery Hall, Palmer & Hornbostel, 1906-1914; renamed for Arthur Hamerschlag): a buff-brick
Beaux-Arts block on the lip of Junction Hollow, shaped like a T:
  * M_WingN / M_WingS  - the two hipped pavilions along the hollow (u -49.0..-31.7), eaves 22.6, ridge 26.4,
                         six storeys on the hollow side (grade ~1) and three above the Mall (~15).
  * M_TowerBase        - the square, corner-chamfered tower block between them (20.75 x 20.45 m), roof 30.9,
                         parapet 31.85 (M_TowerParapet). Big arched window on each face above the wing roofs.
  * M_TowerTier        - octagonal attic stage, 30.9 -> 34.4.
  * M_DrumPlinth, M_Drum, M_DrumCornice - the round colonnaded "tempietto" drum that hides the old boiler-plant
                         chimney: plinth r 5.3 to 36.3, colonnade r 4.6 to 45.0, cornice r 5.25 to 46.0.
  * M_Stack            - the cream terra-cotta crown that encases the old flue, r 2.55 to 48.9, solid top.
  * M_EastWing         - the long gabled wing toward the Mall (u -29.85..13.3), eaves 27.05, ridge 31.6,
                         gable end on the Mall, hipped against the tower.
  * M_SouthBand        - one-storey arcade band along the south of the east wing (roof terrace 15.72) over the
                         lower court (grade ~8-10).
  * M_EntryN, M_Skylight, M_WingNFlat, M_WingSFlat - small pieces (see below).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/hamerschlag_hall/ref.json"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL, MCOLL = "HAMERSCHLAG_HALL", "HAMERSCHLAG_HALL_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


# --- hollow-side wings (hipped) -------------------------------------------------------------------
U_WW, U_WE = -49.0, -31.7          # west (hollow) / east (Mall) faces of both wings (lidar -49.0..-49.15 / -31.6..-31.9)
Z_EAVE = 22.6                      # eave line all round (lidar outermost roof returns 22.5-22.97)
Z_RIDGE = 26.4                     # hip ridge (lidar 26.3-26.6); slope 3.8 / 8.65 = 0.44 (24 deg)
V_N_N = -272.5                     # north face of the north wing (lidar -272.55..-272.75)
V_TN, V_TS = -299.95, -320.4       # tower base north / south faces (wings butt into it)
V_S_S = -348.4                     # south face of the south wing (lidar -348.2..-348.7)
HALF = (U_WE - U_WW) / 2
U_RIDGE = (U_WW + U_WE) / 2
# north wing: symmetric hip, south eave line at the tower face
RIDGE_N = (V_N_N - HALF, V_TN + HALF)          # -281.15 .. -291.3
# south wing: the ridge starts 9.9 m south of the tower face (lidar: flat 24.5 to -326, ridge from ~-330.3)
RIDGE_S = (-330.3, V_S_S + HALF)               # -330.3 .. -339.75
# flat 24.5 gutter decks between the hips and the tower (lidar 24.37-24.51, u -45..-36)
Z_FLAT = 24.5
FLAT_N = (-46.0, -35.0, V_TN, -295.5)
FLAT_S = (-46.0, -35.0, -325.8, V_TS)

# --- tower ---------------------------------------------------------------------------------------
TU0, TU1 = -50.6, -29.85           # base west / east faces (lidar -50.5..-50.67 / -29.78..-29.98)
CHAMF = 2.8                        # 45-degree corner chamfer (lidar: -47.76/-32.62 at the v -300 row)
Z_BASE_ROOF, Z_PARAPET = 30.9, 31.85
PARAPET_T = 0.55
TC = (-40.2, -310.2)               # drum centre (circle fit -40.23, -310.13; base centre -40.23, -310.18)
TIER_APO, Z_TIER = 7.8, 34.4       # octagon: flats u -48.9..-32.8, v -318..-303; top 34.0-34.5
PLINTH_R, Z_PLINTH = 5.3, 36.3     # r 4.8-5.5 returns at 35.5-36.5
DRUM_R, Z_DRUM = 4.6, 45.0         # colonnade line r 4.4-4.6 from 36.5 to 45
CORN_R, Z_CORN = 5.25, 46.0        # cornice / deck r 4.9-5.3; deck median 45.95-46.05 (review: ring r 3.0-4.5, n~1800)
STACK_R, Z_STACK = 2.55, 48.9      # cream crown body r ~2.4-2.66 (HABS), solid top 48.5-49.0 (cap band r 2.75: facades.py)

# --- east wing (gabled) --------------------------------------------------------------------------
EU0, EU1 = TU1, 13.3               # tower face .. Mall gable end (lidar 13.1-13.6)
EV_N, EV_S = -299.4, -320.9        # north / south eaves (lidar -299.4..-299.7 / -320.6..-321.0)
EZ_EAVE, EZ_RIDGE = 27.05, 31.6    # lidar 27.15 / 27.0 eaves, ridge 31.43-31.6 at v -310.15
EV_RIDGE = -310.15

# --- low pieces ---------------------------------------------------------------------------------
BAND = (-31.7, EU1, -329.8, EV_S, 15.72)       # arcade band, roof terrace 15.66-15.75 (east of u 10.2 grade rises
                                               # to ~14.5, so the lidar loses it there; it runs to the gable line)
ENTRY_N = (U_WE, -30.1, V_TN, -290.8, 20.2)    # 1.6 m deep Mall-side porch / stair bay on the north wing (lidar 20.2)
SKY = (-27.2, -23.5, -296.3, -291.9, 17.1)     # skylight / stair head on the Mall-level roof (lidar 17.0-17.16)
# north end of the north wing: a 1.3 m deep base storey projects past the upper wall, top 8.6 (lidar strip
# v -271.2..-272.4 at 7.8-8.9 along the whole face, hollow-side grade ~0.6)
PLINTH_N = (U_WW, U_WE, V_N_N, -271.2, 8.6)
# south end of the south wing: entrance porch / canopy at the lower (Porter Hall) level, lidar 8.8-10.6 sloping
# away from the wall over grade ~6.7
PORCH_S = (-43.5, -37.5, -351.6, V_S_S, 10.0)

MATS = {
    "MAT_BuffBrick": (0.74, 0.64, 0.48, 1),       # Hornbostel buff brick (the facade pass adds terra-cotta trim)
    "MAT_TerraCotta": (0.80, 0.75, 0.64, 1),      # cream glazed terra cotta / cast stone of the tower stages
    "MAT_MetalRoof": (0.60, 0.61, 0.58, 1),       # standing-seam metal roofs (light grey in the top-down imagery)
    "MAT_RoofMembrane": (0.70, 0.70, 0.68, 1),
    "MAT_StackDark": (0.36, 0.34, 0.31, 1),       # soot-dark chimney crown
    "MAT_SkylightGlass": (0.35, 0.42, 0.46, 1),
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

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85
        if n == "MAT_MetalRoof":
            bsdf.inputs["Metallic"].default_value = 0.4

built = []


def finish(name, bm, wall, roof, z0, top):
    """Assign wall/roof materials by face normal, link the object, record it."""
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
        x, y = W(u, v)
        bm.verts.new((x, y, z))
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    for g in res.get("geom_interior", []):
        if isinstance(g, bmesh.types.BMVert):
            bm.verts.remove(g)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts[:], edges=bm.edges[:])
    zs = [p[2] for p in pts_uvz]
    return finish(name, bm, wall, roof, min(zs), round(max(zs), 2))


def box(name, u0, u1, v0, v1, z0, z1, wall, roof):
    return hull(name, [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)], wall, roof)


def prism_uv(name, ring_uv, z0, z1, wall, roof):
    return hull(name, [(u, v, z) for u, v in ring_uv for z in (z0, z1)], wall, roof)


def circle(cu, cv, r, n=24, apothem=False):
    rr = r / math.cos(math.pi / n) if apothem else r
    off = math.pi / n if apothem else 0.0
    return [(cu + rr * math.cos(off + 2 * math.pi * k / n), cv + rr * math.sin(off + 2 * math.pi * k / n)) for k in range(n)]


def chamfered(u0, u1, v0, v1, c):
    return [(u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c), (u1 - c, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c)]


def ring_solid(name, outer_uv, inner_uv, z0, z1, mat):
    """Closed ring (parapet): outer and inner loops with the same vertex count."""
    bm = bmesh.new()
    n = len(outer_uv)
    ob_, ot_, ib_, it_ = [], [], [], []
    for (uo, vo), (ui, vi) in zip(outer_uv, inner_uv):
        ob_.append(bm.verts.new((*W(uo, vo), z0)))
        ot_.append(bm.verts.new((*W(uo, vo), z1)))
        ib_.append(bm.verts.new((*W(ui, vi), z0)))
        it_.append(bm.verts.new((*W(ui, vi), z1)))
    for k in range(n):
        k1 = (k + 1) % n
        bm.faces.new((ob_[k], ob_[k1], ot_[k1], ot_[k]))      # outer wall
        bm.faces.new((ib_[k1], ib_[k], it_[k], it_[k1]))      # inner wall
        bm.faces.new((ot_[k], ot_[k1], it_[k1], it_[k]))      # top
        bm.faces.new((ob_[k1], ob_[k], ib_[k], ib_[k1]))      # bottom
    return finish(name, bm, mat, mat, z0, z1)


def hip_wing(name, u0, u1, v0, v1, ridge_v, z0):
    """Wing with a hipped roof: eave rectangle at Z_EAVE, ridge at Z_RIDGE along v from ridge_v[0] to [1]."""
    ra, rb = ridge_v
    pts = [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, Z_EAVE)]
    pts += [(U_RIDGE, ra, Z_RIDGE), (U_RIDGE, rb, Z_RIDGE)]
    return hull(name, pts, "MAT_BuffBrick", "MAT_MetalRoof")


# ---- wings ----
zg_w = ground_min_uv(U_WW, U_WE, V_TS, V_N_N) - 1.0
hip_wing("M_WingN", U_WW, U_WE, V_TN, V_N_N, RIDGE_N, zg_w)
hip_wing("M_WingS", U_WW, U_WE, V_S_S, V_TS, RIDGE_S, zg_w)
box("M_WingNFlat", FLAT_N[0], FLAT_N[1], FLAT_N[2], FLAT_N[3], Z_EAVE - 0.3, Z_FLAT, "MAT_BuffBrick", "MAT_RoofMembrane")
box("M_WingSFlat", FLAT_S[0], FLAT_S[1], FLAT_S[2], FLAT_S[3], Z_EAVE - 0.3, Z_FLAT, "MAT_BuffBrick", "MAT_RoofMembrane")

# ---- tower ----
base_ring = chamfered(TU0, TU1, V_TS, V_TN, CHAMF)
prism_uv("M_TowerBase", base_ring, zg_w, Z_BASE_ROOF, "MAT_BuffBrick", "MAT_RoofMembrane")
inner_ring = chamfered(TU0 + PARAPET_T, TU1 - PARAPET_T, V_TS + PARAPET_T, V_TN - PARAPET_T, CHAMF - PARAPET_T * (2 - math.sqrt(2)))
ring_solid("M_TowerParapet", base_ring, inner_ring, Z_BASE_ROOF - 0.05, Z_PARAPET, "MAT_TerraCotta")
prism_uv("M_TowerTier", circle(*TC, TIER_APO, n=8, apothem=True), Z_BASE_ROOF - 0.05, Z_TIER, "MAT_TerraCotta", "MAT_RoofMembrane")
prism_uv("M_DrumPlinth", circle(*TC, PLINTH_R), Z_TIER - 0.05, Z_PLINTH, "MAT_TerraCotta", "MAT_TerraCotta")
prism_uv("M_Drum", circle(*TC, DRUM_R), Z_PLINTH - 0.05, Z_DRUM, "MAT_TerraCotta", "MAT_TerraCotta")
prism_uv("M_DrumCornice", circle(*TC, CORN_R), Z_DRUM - 0.05, Z_CORN, "MAT_TerraCotta", "MAT_RoofMembrane")
prism_uv("M_Stack", circle(*TC, STACK_R, n=16), Z_CORN - 0.05, Z_STACK, "MAT_TerraCotta", "MAT_RoofMembrane")

# ---- east wing: gable to the Mall, hip truncated by the tower face ----
k_slope = (EZ_RIDGE - EZ_EAVE) / (EV_N - EV_RIDGE)            # 0.423
z_wall = EZ_EAVE + k_slope * 2.36                              # hip meets the tower face at ~28.05
u_apex = EU0 + (EZ_RIDGE - z_wall) / k_slope                   # -21.46
dv = (z_wall - EZ_EAVE) / k_slope
zg_e = ground_min_uv(EU0, EU1, EV_S, EV_N) - 1.0
pts = [(u, v, z) for u in (EU0, EU1) for v in (EV_S, EV_N) for z in (zg_e, EZ_EAVE)]
pts += [(EU1, EV_RIDGE, EZ_RIDGE), (u_apex, EV_RIDGE, EZ_RIDGE), (EU0, EV_N - dv, z_wall), (EU0, EV_S + dv, z_wall)]
hull("M_EastWing", pts, "MAT_BuffBrick", "MAT_MetalRoof")

# ---- low pieces ----
bu0, bu1, bv0, bv1, bz = BAND
box("M_SouthBand", bu0, bu1, bv0, bv1, ground_min_uv(bu0, bu1, bv0, bv1) - 1.0, bz, "MAT_BuffBrick", "MAT_RoofMembrane")
eu0, eu1, ev0, ev1, ez = ENTRY_N
box("M_EntryN", eu0, eu1, ev0, ev1, 13.5, ez, "MAT_BuffBrick", "MAT_RoofMembrane")
su0, su1, sv0, sv1, sz = SKY
box("M_Skylight", su0, su1, sv0, sv1, 14.0, sz, "MAT_BuffBrick", "MAT_SkylightGlass")
pu0, pu1, pv0, pv1, pz = PLINTH_N
box("M_PlinthN", pu0, pu1, pv0, pv1, ground_min_uv(pu0, pu1, pv0, pv1) - 1.0, pz, "MAT_BuffBrick", "MAT_TerraCotta")
qu0, qu1, qv0, qv1, qz = PORCH_S
box("M_PorchS", qu0, qu1, qv0, qv1, ground_min_uv(qu0, qu1, qv0, qv1) - 1.0, qz, "MAT_BuffBrick", "MAT_RoofMembrane")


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
if __name__ != "__v__":          # a later pass may re-exec this file and save itself
    bpy.ops.wm.save_mainfile()
