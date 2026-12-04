# Craig Center (Berry Fresh II) massing for CMU Sim: OSM way/543159680 (311 S Craig St, building=commercial).
# Not a CMU building. The OSM way covers the whole east side of S Craig St between Winthrop St and the lot north of
# Filmore St: a cluster of joined buildings, modelled as separate volumes here.
# Re-runnable; rebuilds CRAIG_CENTER > CRAIG_CENTER_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_center.blend \
#       --python blender/reference/craig_center/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json with src/ana.py (edge extremes per
# slice, z percentiles in a box, coded height grids); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.05 deg (CCW) from world (the S Craig St grid; every OSM edge is within 0.15 deg):
#       u = x cos + y sin, v = -x sin + y cos;  x = u cos - v sin, y = u sin + v cos.
#       u runs east (away from Craig St), v north (toward Winthrop St). The Craig St fronts are the low-u faces.
import json
import math
import os

import bpy
import bmesh

ROOT = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), ".."))
SLUG, TOP, COLL = "craig_center", "CRAIG_CENTER", "CRAIG_CENTER_MASSING"

TH = 5.05
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines and levels (grid G, z in the Z frame) ----------------
# Ground (DEM): Craig St sidewalk 5.7-6.0, courtyard 5.65-5.75, Winthrop St falls from 5.56 (Craig corner) to 4.4 (E).
#
# A. South row (red-brick Victorian row with a slate mansard, 313-327 S Craig): front wall u -261.3 (wall-face points
#    to z 8.5 in the -261.5/-261.0 cells; OSM -261.2), a cornice band at 13.45 projecting ~0.6 m (raw points at 13.4 out
#    to u -262.0), mansard rising to the flat top 16.15-16.2 at u -259.6 (p50 16.2, n 1151). Rear wall u -251.9
#    (rear top edge p50 -251.9). South wall v 60.7 (wall-face points 8-13.6 in v 60.5-61.0, cornice 13.4 at 60.0-60.5;
#    OSM 62.41 is 1.7 m short), mansard on the S end too (16.1 at v 61.5). North end v 84.4 (then an open gap with no
#    returns above 1.5 m at v 84.5-86.3: a passage / light well between the S and N rows).
#    Dormer roofs reach 16.3-16.8 at v ~62.5, 70.3, 74.8, 81.5 on the front slope (facade pass).
RS = (-261.3, -251.9, 60.7, 84.4)
RS_CORNICE, RS_TOP = 13.45, 16.17
RS_INSET_W, RS_INSET_S = 1.7, 0.8
#    Rear ell: u -251.9 .. -245.0 (E edge p50 -244.98), v 60.0 .. 83.4, flat-ish roofs p50 13.37 (patches to 14.2).
#    A tree crown (z spread 7-10 m per cell) covers its S end (v 59-64.5) and the yard E of it (u -245..-241, v 61-71).
RS_REAR = (-251.9, -245.0, 60.0, 83.4, 13.37)
#    Two higher rear-wing roofs next to the main block (0.1 m coded grid: 14.1-14.4 against 13.2-13.4 around them):
#    u -251.9 .. -247.3, v 65.0 .. 69.6 (14.25) and u -251.9 .. -249.3, v 75.0 .. 80.6 (14.2).
RS_REAR_HI = [(-251.9, -247.3, 65.0, 69.6, 14.25), (-251.9, -249.3, 75.0, 80.6, 14.20)]
#    One-storey link behind the passage: u -251.9 .. -245.0, v 83.4 .. 86.4, top 10.15.
LINK = (-251.9, -245.0, 83.4, 86.4, 10.15)
#
# B. North row (taller brick house with mansard): u -260.9 (front: 10.3 stucco roof at -261.0, 14.6 at -260.5,
#    17.3 at -260.0) .. -249.8 (rear top edge), v 86.4 .. 93.5, flat top p50 17.41 (chimney bumps to 18.9).
RN = (-260.9, -249.8, 86.4, 93.5)
RN_EAVE, RN_TOP, RN_INSET_W = 14.5, 17.42, 0.8
#    Rear ell: u -249.8 .. -242.3, v 86.4 .. 93.5; roof flat 13.1-13.2 to v 89, then rising north to 15.2 at v 93.4
#    (1 m rows: 13.25, 13.5, 13.75, 14.0, 14.25, 14.5, 14.75, 15.25).
RN_REAR_U = (-249.8, -242.3)
RN_REAR_VZ = [(86.4, 13.12), (89.0, 13.22), (93.5, 15.2)]
#
# C. Low one-storey back buildings (z 9.75-9.8, 4.0 m): E strip along CMU's 311 S Craig (u -245.0 .. -241.15,
#    v 74.6 .. 93.5; the neighbour's roof at 18.1 starts at u -241.0), and the strip N of the rows
#    (u -255.5/-256.4 .. -241.15, v 93.5 .. 98.9; N edge p50 98.92).
LOW_E = [(-245.0, 74.6), (-241.15, 74.6), (-241.15, 93.5), (-242.3, 93.5), (-242.3, 86.4), (-245.0, 86.4)]
LOW_E_TOP = 9.75
#    Its W end (v 96.3 .. 98.9) is the Berry Fresh II storefront: the massing face sits at u -256.1 and the facade pass
#    builds the 0.3 m deep door-bay surround out to the courtyard wall line u -256.4.
STRIP = [(-255.5, 93.5), (-241.15, 93.5), (-241.15, 98.9), (-256.1, 98.9), (-256.1, 96.3), (-255.5, 96.3)]
STRIP_TOP = 9.80
#    A rooftop box on the strip at u -255.0 .. -252.0, v 94.0 .. 95.6, top 10.6-10.7 (rooftop unit).
STRIP_UNIT = (-255.0, -252.0, 94.0, 95.6, 10.65)
#
# D. Stucco block (EatUnique Cafe, 305 S Craig): front u -265.3 (OSM -265.05; front coping 10.6 at the edge),
#    S edge v 84.4 (p50 85.06 at z>9.8, coping smear), N edge v 96.3 (p50 96.26), back against the N row u -260.9;
#    behind the N row it continues E to u -255.5 for v 93.5 .. 96.3. Flat roof p50 10.22-10.30.
#    The "Craig Center" entry is a corner recess at its NW corner (Street View Sep 2026: a slim dark column at the
#    corner, a door at the back, two steps): u -265.3 .. -263.7, v 94.4 .. 96.3, open to Craig St and the courtyard,
#    head at 8.7 (the roof slab over it stays in the massing as M_StuccoEntryHead).
STUCCO = [(-265.3, 84.4), (-260.9, 84.4), (-260.9, 93.5), (-255.5, 93.5), (-255.5, 96.3), (-263.7, 96.3),
          (-263.7, 94.4), (-265.3, 94.4)]
STUCCO_TOP = 10.25
STUCCO_ENTRY = (-265.3, -263.7, 94.4, 96.3, 8.70)
#
# E. Courtyard (open, OSM notch u -265.67 .. -256.43, v 96.92 .. 104.29): steel pergola beams at 8.0-8.6 (facade pass).
#    Berry Fresh II unit = the courtyard's back (E) wall at u -256.4 (OSM -256.43), one storey:
#    W part u -256.4 .. -250.3, v 98.9 .. 103.6, roof p50 9.41; E part u -250.3 .. -241.15, v 98.9 .. 103.4, p50 8.63.
#    (0.5 m grid: the 9.25-9.5 roof runs from u -255.5 to -250.5, then 8.5-8.75 from -250.0.)
BF = (-256.4, -250.3, 98.9, 103.6, 9.42)
BF_E = (-250.3, -241.15, 98.9, 103.4, 8.65)
#    Small back structures N of it: u -245.2 .. -241.15, v 103.4 .. 105.7 at 9.8; u -243.4 .. -241.15, v 105.7 .. 108.5
#    at 9.0 (inside the OSM outline; Winthrop St ground here is 4.4-4.6).
SHED1 = (-245.2, -241.15, 103.4, 105.7, 9.80)
SHED2 = (-243.4, -241.15, 105.7, 108.5, 9.00)
#
# F. Irish Design Center (Craig x Winthrop corner): u -265.3 (front edge p50 -264.78 at the mansard top; 12.6 already
#    in the -265.5 cell) .. -254.8 (12.8-13.0 points end at -255.0, then 11.9), v 103.6 (S edge 103.5-104.1) ..
#    109.75 (N edge 109.44-109.83). Roof p50 12.95 (p75 13.0). Two storeys (Street View Sep 2026 / Nov 2024): the
#    blue-grey shopfront and a tan brick band to the main cornice ~10.35, then a steep slate mansard with dormers on the
#    Craig (W) and Winthrop (N) faces up to 12.97 (lidar: 12.6 already in the outer 0.5 m, so ~75 deg).
IDC = (-265.3, -254.8, 103.6, 109.75)
IDC_CORNICE, IDC_TOP, IDC_INSET = 10.35, 12.97, 0.60
#    Lower block E of it along Winthrop: u -254.8 .. -245.2 (E edge p50 -245.19), v 103.4 .. 110.05, roof p50 11.96
#    (p25 11.86); a 6 m block over the falling Winthrop grade.
WIN = (-254.8, -245.2, 103.4, 110.05, 11.92)
#
# Not modelled: street trees on Craig St (u -272 .. -265, z 11-20), the tree over the rear yards (u -251 .. -241,
#   v 58-71, z to 18.7), CMU's 311 S Craig (way/44156182, u > -241.1) and the small buildings way/543159678/9 N-E.

# =====================================================================================================
ref = json.load(open(os.path.join(ROOT, "blender", "reference", SLUG, "ref.json")))
Z_BASE = ref["ground"]["min"] - 1.0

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),        # red brick rows (shared name)
    "MAT_BuffBrick": ((0.78, 0.68, 0.53, 1), 0.85, 0.0),      # tan / buff brick: Irish Design Center sides, BF piers
    "MAT_Stucco": ((0.80, 0.74, 0.62, 1), 0.9, 0.0),          # beige stucco (Berry Fresh court, EatUnique block)
    "MAT_Slate": ((0.33, 0.35, 0.37, 1), 0.7, 0.0),           # slate mansards (shared name with alumni_house)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.85, 0.0),   # flat roofs (shared name)
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),  # dark tar / rolled roofs on the row tops
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),      # rooftop units (shared name)
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met

built = []


def add_mesh(name, verts, faces, mats, face_mats=None):
    """verts in world xyz; faces = vertex index loops; face_mats = material slot per face (default 0)."""
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for k, f in enumerate(faces):
        face = bm.faces.new([bv[i] for i in f])
        face.material_index = face_mats[k] if face_mats else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [p[2] for p in verts]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def stack(name, levels, mats, level_mats):
    """closed solid through rings at increasing z: levels = [(ring_uv CCW, z), ...], all rings with the same vertex
    count. level_mats[k] = material slot of the side band between level k and k+1; the top cap takes slot -1 of
    mats (len(mats) - 1) and the bottom cap slot 0."""
    n = len(levels[0][0])
    verts = []
    for ring, z in levels:
        verts += [(*G(u, v), z) for u, v in ring]
    faces, fm = [list(range(n - 1, -1, -1))], [0]
    for k in range(len(levels) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            faces.append([a + i, a + j, b + j, b + i])
            fm.append(level_mats[k])
    top = (len(levels) - 1) * n
    faces.append(list(range(top, top + n)))
    fm.append(len(mats) - 1)
    return add_mesh(name, verts, faces, mats, fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def prism(name, ring, z1, wall, roof):
    return stack(name, [(ring, Z_BASE), (ring, z1)], [wall, roof], [0])


def extrude_vz(name, poly_vz, u0, u1, wall, roof):
    """prism along u from u0 to u1 with a cross-section polygon (v, z) (CCW seen from -u); the sloped / top faces take
    the roof material."""
    n = len(poly_vz)
    verts = [(*G(u0, v), z) for v, z in poly_vz] + [(*G(u1, v), z) for v, z in poly_vz]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [0, 0]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        (va, za), (vb, zb) = poly_vz[i], poly_vz[j]
        fm.append(1 if (za > Z_BASE + 0.1 and zb > Z_BASE + 0.1 and abs(va - vb) > 0.01) else 0)
    return add_mesh(name, verts, faces, [wall, roof], fm)


# ---- A. south row ----
u0, u1, v0, v1 = RS
ring = rect(u0, u1, v0, v1)
top_ring = rect(u0 + RS_INSET_W, u1, v0 + RS_INSET_S, v1)
stack("M_RowS", [(ring, Z_BASE), (ring, RS_CORNICE), (top_ring, RS_TOP)],
      ["MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneDark"], [0, 1])
a = RS_REAR
prism("M_RowS_Rear", rect(*a[:4]), a[4], "MAT_BrickRed", "MAT_RoofMembraneDark")
for k, a in enumerate(RS_REAR_HI):
    prism(f"M_RowS_RearHi{k}", rect(*a[:4]), a[4], "MAT_BrickRed", "MAT_RoofMembraneDark")
a = LINK
prism("M_Link", rect(*a[:4]), a[4], "MAT_BrickRed", "MAT_RoofMembrane")

# ---- B. north row ----
u0, u1, v0, v1 = RN
ring = rect(u0, u1, v0, v1)
stack("M_RowN", [(ring, Z_BASE), (ring, RN_EAVE), (rect(u0 + RN_INSET_W, u1, v0, v1), RN_TOP)],
      ["MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneDark"], [0, 1])
poly = [(RN[2], Z_BASE), (RN[3], Z_BASE)] + [(v, z) for v, z in reversed(RN_REAR_VZ)]
extrude_vz("M_RowN_Rear", poly, RN_REAR_U[0], RN_REAR_U[1], "MAT_BrickRed", "MAT_RoofMembraneDark")

# ---- C. low back buildings ----
prism("M_LowEast", LOW_E, LOW_E_TOP, "MAT_BrickRed", "MAT_RoofMembrane")
prism("M_Strip", STRIP, STRIP_TOP, "MAT_Stucco", "MAT_RoofMembrane")
prism("M_StripUnit", rect(*STRIP_UNIT[:4]), STRIP_UNIT[4], "MAT_MetalPanel", "MAT_MetalPanel")

# ---- D. stucco block ----
prism("M_Stucco", STUCCO, STUCCO_TOP, "MAT_Stucco", "MAT_RoofMembrane")
a = STUCCO_ENTRY
stack("M_StuccoEntryHead", [(rect(*a[:4]), a[4]), (rect(*a[:4]), STUCCO_TOP)], ["MAT_Stucco", "MAT_RoofMembrane"], [0])

# ---- E. Berry Fresh II unit and the back structures ----
for nm, a, wall in (("M_BerryFresh", BF, "MAT_Stucco"), ("M_BerryFreshE", BF_E, "MAT_Stucco"),
                    ("M_Shed1", SHED1, "MAT_BuffBrick"), ("M_Shed2", SHED2, "MAT_BuffBrick")):
    prism(nm, rect(*a[:4]), a[4], wall, "MAT_RoofMembrane")

# ---- F. Irish Design Center + Winthrop block ----
u0, u1, v0, v1 = IDC
ring = rect(u0, u1, v0, v1)
stack("M_IrishDesign", [(ring, Z_BASE), (ring, IDC_CORNICE), (rect(u0 + IDC_INSET, u1, v0, v1 - IDC_INSET), IDC_TOP)],
      ["MAT_BuffBrick", "MAT_Slate", "MAT_RoofMembrane"], [0, 1])
a = WIN
prism("M_Winthrop", rect(*a[:4]), a[4], "MAT_BuffBrick", "MAT_RoofMembrane")

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_BASE", round(Z_BASE, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": os.path.join(ROOT, "blender", "reference", SLUG, "ref.json"), "MODEL_COLLECTION": TOP,
         "__name__": "__v__"}
    exec(open(os.path.join(ROOT, "blender", "scripts", "verify_against_lidar.py")).read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
