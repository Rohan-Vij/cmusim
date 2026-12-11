"""Cathedral of Learning (Charles Z. Klauder, 1926-37), University of Pittsburgh, 4200 Fifth Ave - massing (PASS 1).
Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/cathedral_of_learning.blend \
        --python blender/reference/cathedral_of_learning/src/massing.py

Rebuilds CATHEDRAL_OF_LEARNING > CATHEDRAL_OF_LEARNING_MASSING and saves the .blend.  OSM way/30678664 (its
building:part ways 841117936-946 are children of the same outline, see NOTES.md).

Plan frame, TH = 43.5 deg (CCW from east): u runs NE (Bigelow Blvd at u min -> Heinz Chapel lawn at u max),
v runs NW (Forbes Ave side at v min -> Fifth Ave side at v max).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
Every number is from the 2024 USGS 3DEP lidar (ref.json points); see NOTES.md for the profiles.  The OSM outline
sits ~1 m north of the lidar walls, so the base is traced from the lidar, not from OSM.

Base (the 3-4 storey Commons Room block):
  M_Base           outer block to 21.3 (3 m roof strip inside a 1.3 m parapet that the facade pass adds)
  M_BaseW_S/N      the two west wings (Bigelow side) to 22.45, M_BaseW_Hump the raised bit on the north one
  M_Terrace        the 24.7 terrace, M_Deck the 25.4 inner deck round the tower (west half)
  M_Entry_S/N      Forbes / Fifth entrance pavilions to 26.2, M_Entry_W the Bigelow pavilion to 25.4
  M_Bay_*          the corner bays that project 1.2 m from the Forbes and Fifth fronts
  M_Annex_S/N      the low 18.55 strips along the east end (past the Forbes and Fifth fronts)
  M_Terr_W         the raised terrace (8.1) between the west wings, M_Stair_W its steps
  M_Sky_*          the two skylight lanterns (27.8) and the stair house (27.7) on the deck
Tower:
  M_Arm_S/N        the Forbes and Fifth arms of the cross to 67.0 (end gables 69.4)
  M_Wing_W         the Bigelow-side wing to 101.0, M_WingLow_W below it to 43.8
  M_Wing_E         the Heinz Chapel-side wing to 52.0
  M_Shaft          the main shaft, corners chamfered, to the corner piers at 120.9
  M_ShaftCross     the cross plan above the corner piers to the 128.8 roof terrace
  M_Upper          the upper shaft 128.8 -> 151.1 with its two side flanks (M_UpperFlank_W/E)
  M_Crown          the crown block 151.1 -> 158.2, M_Lantern 159.4 / M_LanternTop 161.2 / M_Spire 162.9
  M_Turret_*       the four octagonal corner turrets of the crown to 161.7
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

SLUG_COLL = "CATHEDRAL_OF_LEARNING"
TH = math.radians(43.5)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


BOT = 3.0               # below every grade (4.3 on Forbes / Bigelow, 8.2 on Fifth / the east lawn)

MATS = {
    "MAT_Limestone": (0.76, 0.72, 0.63, 1),       # shared name: Indiana limestone (weathered buff-grey)
    "MAT_RoofMembrane": (0.30, 0.30, 0.30, 1),    # shared name: flat roofs
    "MAT_SkylightGlass": (0.35, 0.42, 0.45, 1),   # skylight lanterns on the base deck
}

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
        bsdf.inputs["Roughness"].default_value = 0.2 if "Glass" in n else 0.8

PLAN = {}


def finish(name, bm, mats, face_mat):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = face_mat(f)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def prism(name, ring, z0, z1, wall="MAT_Limestone", roof="MAT_RoofMembrane"):
    """closed vertical prism over a (u, v) ring"""
    ring = ccw(ring)
    PLAN[name] = [W(u, v) for u, v in ring]
    bm = bmesh.new()
    b = [bm.verts.new((*W(u, v), z0)) for u, v in ring]
    t = [bm.verts.new((*W(u, v), z1)) for u, v in ring]
    n = len(ring)
    bm.faces.new(b[::-1])
    bm.faces.new(t)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((b[i], b[j], t[j], t[i]))
    return finish(name, bm, [wall, roof], lambda f: 1 if f.normal.z > 0.3 else 0)


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_Limestone", roof="MAT_RoofMembrane"):
    return prism(name, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, wall, roof)


def chamfered(u0, u1, v0, v1, ch):
    return [(u0 + ch, v0), (u1 - ch, v0), (u1, v0 + ch), (u1, v1 - ch),
            (u1 - ch, v1), (u0 + ch, v1), (u0, v1 - ch), (u0, v0 + ch)]


# ------------------------------------------------------------------------------------------------ base
# lidar wall lines: Forbes front 358.5 (bays 357.3), Fifth front 426.9 (bays 428.3), east end -491.9,
# west wings -570.8 / -571.0 (south / north), west recess face -562.1
VS, VN, UE = 358.5, 426.9, -491.9
UWR = -562.1                    # west face between the wings (behind the raised terrace)
WS_N, WN_S = 375.0, 412.3       # west wings: south wing v 360.3..375, north wing v 412.3..425.0
base = [(UWR, VS), (-556.9, VS), (-556.9, VS), (UE, VS),
        (UE, 389.8), (-488.5, 389.8), (-488.5, 395.8), (UE, 395.8),   # east-end projection on the wing axis
        (UE, VN), (-556.9, VN), (-556.9, WN_S), (UWR, WN_S)]
# (export pass) the NW notch u -562.1..-556.9, v 412.3..425 belongs to M_BaseW_N alone: M_Base used to run to v 425
# and shared the wing's north face (two coplanar walls with two window sets)
base = [p for i, p in enumerate(base) if p != base[i - 1]]
prism("M_Base", base, BOT, 21.35)
box("M_BaseW_S", -570.8, -556.9, 360.3, WS_N, BOT, 22.45)
box("M_BaseW_N", -571.0, -556.9, WN_S, 425.0, BOT, 22.45)
box("M_BaseW_Hump", -566.8, -561.0, 414.0, 422.6, 22.45, 24.3)
# (export pass) M_BaseW_Mid (u -562.1..-556.9, v 375..412.3) is gone: it lay inside M_Base, so the wall behind the
# raised terrace was built twice. M_Base's west face u -562.1 is that wall (the facades take its grade from the terrace).

box("M_Terrace", -556.7, -496.3, 362.7, 423.0, 21.35, 24.75)
box("M_Deck", -550.6, -507.6, 368.4, 416.8, 24.75, 25.4)
box("M_Deck_NWx", -550.6, -546.2, 416.8, 419.6, 24.75, 25.4)
box("M_Entry_S", -520.7, -512.2, 357.0, 367.9, BOT, 26.2)
box("M_Entry_N", -520.7, -512.2, 417.6, 428.3, BOT, 26.2)
box("M_Entry_W", UWR, -551.5, 388.3, 397.8, 21.35, 25.4)
for nm, u0, u1 in (("W", -528.4, -524.7), ("E", -507.7, -503.8)):
    box(f"M_Bay_S{nm}", u0, u1, 357.3, VS + 0.5, BOT, 21.35)
for nm, u0, u1 in (("W", -528.4, -524.7), ("E", -507.7, -503.8)):
    box(f"M_Bay_N{nm}", u0, u1, VN - 0.5, 428.1, BOT, 21.35)

box("M_Annex_S", -502.4, -492.1, 342.5, VS + 0.3, BOT, 18.55)
box("M_Annex_N", -502.4, -492.1, VN - 0.3, 443.2, BOT, 18.55)

box("M_Terr_W", -570.0, UWR + 0.1, WS_N, 411.8, BOT, 8.1)
box("M_Stair_W", -572.7, -570.0, 380.6, 407.6, BOT, 6.9)

box("M_Sky_SW1", -546.2, -542.9, 372.6, 379.4, 25.4, 27.8, "MAT_SkylightGlass", "MAT_SkylightGlass")
box("M_Sky_SW2", -536.2, -532.9, 372.6, 379.4, 25.4, 27.75, "MAT_SkylightGlass", "MAT_SkylightGlass")
box("M_StairHouse_NW", -536.2, -532.7, 401.8, 413.0, 25.4, 27.7)
box("M_StairHouse_NW2", -536.2, -532.7, 413.0, 415.6, 25.4, 26.9)

# ------------------------------------------------------------------------------------------------ tower
# shaft walls: u -529.8 .. -503.1, v 379.4 .. 406.1 (wall points 70-125 m)
SU0, SU1, SV0, SV1 = -529.8, -503.1, 379.4, 406.1
AU0, AU1 = -525.0, -507.8       # Forbes / Fifth arms (and the cross above the corner piers)
CR = 3.4                        # corner piers: the shaft corners are cut back 3.4 m above 120.9

box("M_Arm_S", AU0, AU1, 367.9, SV0 + 0.2, 21.35, 67.0)
box("M_Arm_N", AU0, AU1, SV1 - 0.2, 417.6, 21.35, 67.05)
box("M_Wing_W", -540.6, SU0 + 0.2, 383.8, 401.8, 21.35, 101.0)
box("M_WingLow_W", -551.5, -540.6, 383.8, 401.8, 21.35, 43.8)
box("M_Wing_E", SU1 - 0.2, -492.1, 383.8, 401.3, 21.35, 52.0)

prism("M_Shaft", chamfered(SU0, SU1, SV0, SV1, 1.2), 21.35, 120.9)
cross = [(SU0 + CR, SV0), (SU1 - CR, SV0), (SU1 - CR, SV0 + CR), (SU1, SV0 + CR), (SU1, SV1 - CR),
         (SU1 - CR, SV1 - CR), (SU1 - CR, SV1), (SU0 + CR, SV1), (SU0 + CR, SV1 - CR), (SU0, SV1 - CR),
         (SU0, SV0 + CR), (SU0 + CR, SV0 + CR)]
prism("M_ShaftCross", cross, 120.9, 128.8)

# upper shaft and crown: body u -525.3 .. -507.5, v 383.7 .. 401.7; flanks out to -529.3 / -503.6, v 388.3 .. 396.8
UB0, UB1, UV0, UV1 = -525.3, -507.5, 383.7, 401.7
box("M_Upper", UB0, UB1, UV0, UV1, 128.8, 151.1)
box("M_UpperFlank_W", -529.3, UB0 + 0.2, 388.3, 396.8, 128.8, 151.1)
box("M_UpperFlank_E", UB1 - 0.2, -503.6, 388.3, 396.8, 128.8, 151.1)
box("M_Crown", UB0, UB1, UV0, UV1, 151.1, 158.2)
box("M_Lantern", -521.0, -511.6, 388.0, 397.4, 158.2, 159.4)
box("M_LanternTop", -518.6, -514.1, 388.9, 395.6, 159.4, 161.2)
box("M_Spire", -517.8, -515.2, 389.4, 394.5, 161.2, 162.9)
for nm, cu, cv in (("SW", -522.1, 387.0), ("SE", -510.6, 387.0), ("NW", -522.1, 398.6), ("NE", -510.6, 398.6)):
    # turret bodies to 162.4 (lidar 75th percentile 162-163 over the turrets; review defect 3)
    prism(f"M_Turret_{nm}", chamfered(cu - 3.0, cu + 3.0, cv - 3.0, cv + 3.0, 1.0), 158.2, 162.4)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} tris")
(Path(__file__).resolve().parent / "_plan.json").write_text(json.dumps(PLAN))
bpy.ops.wm.save_mainfile()
