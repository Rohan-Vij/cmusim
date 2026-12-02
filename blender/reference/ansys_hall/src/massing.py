"""ANSYS Hall massing (PASS 1). Re-runnable; run headless:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/ansys_hall.blend \
        --python blender/reference/ansys_hall/src/massing.py

Rebuilds ANSYS_HALL > ANSYS_HALL_MASSING from the numbers below and saves the .blend.

Plan numbers are in the campus grid frame G, TH = -15.5 deg (the same frame as the Hamerschlag Hall lane):
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH        (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
u runs ESE (Scaife / Junction Hollow side -> Porter's pavilion), v runs NNE (Porter Hall -> Hamerschlag Hall).
Porter's lane uses TH = -15.0: its (u, v) maps to ours as u' = u - 0.00873 v, v' = v + 0.00873 u.
Every number is from the 2024 USGS lidar (REF points; src/lidar_probe.py grid/edges/section with TH=-15.5 and
src/dsm_g.py on the 1 m DSM).

Building (ANSYS Hall, College of Engineering maker building; Bohlin Cywinski Jackson, topped out Nov 2018, opened
2019; four storeys, 36,000 sf) wedged between Hamerschlag Hall (north), Porter Hall (south / east) and Scaife Hall
(west):
  * M_Main         - the four-storey block, flat roof 26.62, walls from the lower-court grade (~8.0 W, ~10-11 E).
                     West wall u -15.25, stepping out to u -16.65 south of v -359.5 (west prow). North wall v -343.8
                     faces the Mall-level deck. South it stops at v -370.9 (Porter's link strip; the Porter lane owns
                     v' < -371.1) and at v -368.4 east of u 1.5 (a light gap to Porter). East wall u 7.3, stepping in
                     to u 6.0 south of v -357.5 where Porter's pavilion (eave u 7.45) stands 1-1.5 m away.
  * M_ParapetE/S/S2 - the 27.2 curb along the east and south edge next to the Porter gap.
  * M_RoofUnitA/B, M_FanB1/B2, M_RoofBox1/2 - rooftop air handlers (27.9), two fan stacks (29.7-30.0) and two
                     small boxes (28.6).
  * M_DeckS        - the high bay under the Mall-level deck north of the block: roof 14.75 (u -14.5..6.5, v -343.6..-337.8).
  * M_DeckRimW/N/E - the 15.85 rim (rail / planter curb) framing the deck centre (u -13.1..-0.4, v -343.6..-337.8).
  * M_DeckM        - deck strip at 15.0 north of the rim, up to the walkway slot.
  * M_DeckN        - the north deck at 15.0 (u -14.5..0.3, v -333.8..-329.85), meeting Hamerschlag's arcade band
                     terrace (15.72, v -329.8; Hamerschlag lane).
  * M_Walk         - the open east-west walkway at 11.5 through the deck (a slanted slot u -14.5..0.3) and its wide
                     east landing (u 0.3..6.5, v -337.2..-331.0) toward Porter's terrace.
  * M_DeckSlab / M_Bridge - (review 2) the 14.4-15.0 deck overhang over the walkway and the deck-level bridge over it.
  * M_Ramp         - (review 1) the court stair: 19 risers from grade 8.0 at u -20.8 up to the walkway (11.5) at u -14.6.
  * M_PlanterFill  - (review 5) planting inside the deck rim at 15.55.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/ansys_hall/ref.json"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL, MCOLL = "ANSYS_HALL", "ANSYS_HALL_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


# ---- main block (edges scanlines z 25.8-27.3, 1 m rows / columns; wall returns z 10-25.5) ----
U_W, U_WP = -15.25, -16.65      # west wall north / south of the step (rows -358..-346: first -15.15..-15.4; -368..-360: -16.5..-16.7)
V_WSTEP = -359.5                # step between rows -359 (-15.27) and -360 (-16.46)
V_WS = -369.0                   # south wall of the prow (column u -16: first -368.8; row -369 first -15.6)
U_SW = -13.0                    # the roof continues south only east of u -13 (rows -370..-372 first -12.9..-13.1)
V_S = -370.9                    # south edge at Porter's link strip (Porter LinkN_A/B start at v' -371.15 / -371.47)
U_SE, V_SE = 1.5, -368.4        # light gap to Porter east of u 1.5 (no returns at u 2..6, v -371..-368.7)
U_E, U_EP, V_ESTEP = 7.3, 6.0, -357.5    # east wall (rows -357..-346 last 7.0-7.45; rows -368..-358 last 6.0-6.9)
V_N = -343.8                    # north wall (columns: last -343.3..-344.3)
Z_ROOF = 26.62                  # zmed 26.58-26.66 over the whole roof

PARAPETS = [("M_ParapetE", 5.3, U_EP, V_SE, V_ESTEP, 27.2),        # 27.0-27.3 strip, max-z grid
            ("M_ParapetS", 0.5, U_EP, V_SE, V_SE + 0.5, 27.25),
            ("M_ParapetS2", 0.5, U_SE, V_S, V_SE, 27.2)]
ROOF_UNITS = [("M_RoofUnitA", -3.0, 0.6, -368.3, -364.3, 27.9),     # 27.8-28.0 plateau
              ("M_RoofUnitA2", 0.6, 1.6, -368.3, -363.0, 27.95),   # review 6: the plateau runs on to u 1.6 (27.8-28.16)
              ("M_RoofUnitB", -4.6, -1.0, -362.8, -360.3, 27.9),    # base of the twin-fan unit
              ("M_RoofBox2", -6.2, -2.8, -366.8, -365.3, 28.6)]     # 28.3-28.8
# fans: (name, centre, r, top, base). Review 6: the old M_RoofBox1 is a third fan stack (lidar 29.0; the Google
# top-down shows three round fans in a row). It stands on the roof, not on unit B.
FANS = [("M_FanB1", (-3.75, -361.4), 0.55, 30.0, 27.8), ("M_FanB2", (-1.75, -361.5), 0.55, 29.7, 27.8),
        ("M_FanB3", (-5.5, -361.3), 0.55, 29.0, Z_ROOF - 0.2)]

# ---- Mall-level deck north of the block (DSM 1 m + 0.5 m point grid) ----
U_DW, U_DE = -14.5, 6.5         # deck west edge (DSM col -14 14.2-14.9, col -15 ground) / east edge (gap to Porter at u 7-8)
DECK_S = (U_DW, U_DE, V_N + 0.2, -337.8, 14.75)      # 14.6-14.8
RIM = (-13.1, -0.4, V_N + 0.2, -337.8, 15.85, 0.8)   # 15.6-15.9 frame on W, N, E sides; width
U_DM_E = 0.3                    # east edge of the 15.0 decks (0.5 m grid)
Z_DM = 15.0
V_SLOT_N = -333.8               # north edge of the walkway slot
# Review 2: the walkway below is a constant 2.6 m (v -336.4..-333.8). The deck edge above it is slanted (lidar 15.0 out
# to the line (-14.5, -336.4) -> (0.3, -334.4)): a 14.4-15.0 slab overhangs the walkway, and at u -3.5..0.3 a deck-level
# bridge spans the whole slot (DSM 14.5-15.1 from v -336 to -333.8; BCJ: "elevated outdoor bridge").
SLOT_S = ((-14.5, -336.4), (U_DM_E, -336.4))         # walkway south edge (= north face of M_DeckM)
DECK_EDGE = ((-14.5, -336.4), (U_DM_E, -334.4))      # slanted deck edge over the walkway
U_BRIDGE = -3.5                                      # bridge u -3.5..0.3
Z_SLAB = 14.4                                        # underside of the overhang / bridge (2.9 m headroom)
CAV = 0.3                                            # facades.py insets the glazed deck faces by this; the slab and
                                                     # bridge reach that far in so they close the cavity tops
V_DN_N = -329.85                # Hamerschlag arcade band starts at v -329.8 (15.72)
Z_WALK = 11.5                   # 11.39-11.55
WALK_E = (U_DM_E, U_DE, -337.8, -331.0)              # east landing (u 1..6: 11.4-12.6 DSM), run to the high-bay glass
U_WALK_W = -14.6                                     # walkway west end, where the stair head meets it
# Review 1: the court stair runs from grade 8.0 at u -20.8 to the walkway at 11.5 (DSM v -334..-338: 7.9-8.0 to u -21,
# 9.2-9.8 at u -18, 10.2-10.7 at u -16, 11.2 at u -15), over v -338.8..-333.8: 19 risers of 0.184 m, 0.326 m treads.
STAIR = (-20.8, U_WALK_W, -338.8, V_SLOT_N, 8.0, Z_WALK, 19)
PLANTER = (-12.3, -1.2, V_N + 0.2, -338.6, 14.90)    # review 5: planting bed inside the 15.85 rim. The DSM inside
                                                     # the rim is 14.8-15.0 on ~90 % of cells (deck level), so the bed is
                                                     # low; the few 15.6-16.1 spikes get shrubs in facades.py (_PLANT_DETAIL)

MATS = {
    "MAT_BuffBrick": ((0.78, 0.68, 0.53, 1), 0.85, 0.0),      # buff / tan masonry (Google 3D west face; same name as Posner)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),
    "MAT_Paving": ((0.62, 0.60, 0.56, 1), 0.9, 0.0),          # deck / walkway surfaces
    "MAT_GreenRoof": ((0.24, 0.34, 0.15, 1), 0.95, 0.0),      # planter planting (same name as the other heroes' sedum)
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


Z0 = ground_min_uv(U_WP, U_E, V_S, V_DN_N) - 1.0     # footing 1 m below the lowest grade (west court, ~7.8)

# ---- main block (counter-clockwise ring in u, v) ----
ring = [(U_W, V_N), (U_W, V_WSTEP), (U_WP, V_WSTEP), (U_WP, V_WS), (U_SW, V_WS), (U_SW, V_S),
        (U_SE, V_S), (U_SE, V_SE), (U_EP, V_SE), (U_EP, V_ESTEP), (U_E, V_ESTEP), (U_E, V_N)]
prism("M_Main", ring, Z0, Z_ROOF, "MAT_BuffBrick", "MAT_RoofMembrane")

for name, u0, u1, v0, v1, zt in PARAPETS:
    box(name, u0, u1, v0, v1, Z_ROOF - 0.1, zt, "MAT_MetalPanel", "MAT_MetalPanel")   # bottom clear of the 26.40 glass heads
for name, u0, u1, v0, v1, zt in ROOF_UNITS:
    box(name, u0, u1, v0, v1, Z_ROOF - 0.2, zt)
for name, (cu, cv), r, ztop, zb in FANS:
    ring8 = [(cu + r * math.cos(math.radians(22.5 + 45 * i)), cv + r * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
    hull(name, [(u, v, z) for (u, v) in ring8 for z in (zb, ztop)], "MAT_MetalPanel", "MAT_MetalPanel")

# ---- Mall-level deck, rim, walkway ----
a = DECK_S
# split at u 0.3 so facades.py can inset the east part's north face (glazing over the landing) on its own
box("M_DeckS", a[0], U_DM_E, a[2], a[3], Z0, a[4], "MAT_BuffBrick", "MAT_Paving")
box("M_DeckSE", U_DM_E, a[1], a[2], a[3], Z0, a[4], "MAT_BuffBrick", "MAT_Paving")
u0, u1, v0, v1, zr, w = RIM
box("M_DeckRimW", u0, u0 + w, v0, v1, a[4] - 0.2, zr, "MAT_MetalPanel", "MAT_MetalPanel")
box("M_DeckRimE", u1 - w, u1, v0, v1, a[4] - 0.2, zr, "MAT_MetalPanel", "MAT_MetalPanel")
box("M_DeckRimN", u0 + w, u1 - w, v1 - w, v1, a[4] - 0.2, zr, "MAT_MetalPanel", "MAT_MetalPanel")
(su0, sv0), (su1, sv1) = SLOT_S
prism("M_DeckM", [(U_DW, -337.8), (U_DM_E, -337.8), (su1, sv1), (su0, sv0)], Z0, Z_DM, "MAT_BuffBrick", "MAT_Paving")
prism("M_DeckN", [(U_DW, V_SLOT_N), (U_DM_E, V_SLOT_N), (U_DM_E, V_DN_N), (U_DW, V_DN_N)], Z0, Z_DM, "MAT_BuffBrick", "MAT_Paving")
(eu0, ev0), (eu1, ev1) = DECK_EDGE
V_BR = ev0 + (ev1 - ev0) * (U_BRIDGE - eu0) / (eu1 - eu0)          # deck edge at the bridge's west side (-334.91)
prism("M_DeckSlab", [(U_DW, sv0 - CAV), (U_BRIDGE, sv0 - CAV), (U_BRIDGE, V_BR), (U_DW, ev0)],
      Z_SLAB, Z_DM, "MAT_BuffBrick", "MAT_Paving")
prism("M_Bridge", [(U_BRIDGE, sv0 - CAV), (U_DM_E, sv0 - CAV), (U_DM_E, V_SLOT_N + CAV), (U_BRIDGE, V_SLOT_N + CAV)],
      Z_SLAB, Z_DM, "MAT_BuffBrick", "MAT_Paving")
wu0, wu1, wv0, wv1 = WALK_E
prism("M_Walk", [(U_WALK_W, sv0), (su1, sv1), (wu0, wv0), (wu1, wv0), (wu1, wv1), (wu0, wv1), (wu0, V_SLOT_N),
                 (U_WALK_W, V_SLOT_N)], Z0, Z_WALK, "MAT_BuffBrick", "MAT_Paving")


def stair(name, u0, u1, v0, v1, z0, z1, n):
    """Solid flight rising +u: n risers from grade z0 at u0 to z1 at u1; the top tread is level with the walkway.
    Profile in the (u, z) plane extruded over v0..v1, down to the footing; treads and risers paving, sides buff."""
    run, rise = (u1 - u0) / n, (z1 - z0) / n
    prof = [(u0, Z0)]
    for i in range(n):
        zt = z0 + (i + 1) * rise
        prof += [(u0 + i * run, zt), (u0 + (i + 1) * run, zt)]
    prof.append((u1, Z0))
    bm = bmesh.new()
    A = [bm.verts.new((*W(u, v0), z)) for u, z in prof]
    B = [bm.verts.new((*W(u, v1), z)) for u, z in prof]
    m = len(prof)
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        nv = -f.normal.x * S_ + f.normal.y * C_
        f.material_index = 0 if abs(nv) > 0.7 else 1
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials["MAT_BuffBrick"])
    me.materials.append(bpy.data.materials["MAT_Paving"])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob["ground"] = round(z0, 2)
    built.append((name, round(z0, 2), z1))
    return ob


su_0, su_1, sv_0, sv_1, sz0, sz1, sn = STAIR
stair("M_Ramp", su_0, su_1, sv_0, sv_1, sz0, sz1, sn)
pu0, pu1, pv0, pv1, pz = PLANTER
box("M_PlanterFill", pu0, pu1, pv0, pv1, DECK_S[4] - 0.2, pz, "MAT_GreenRoof", "MAT_GreenRoof")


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
