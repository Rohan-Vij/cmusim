# Webster Hall Parking Garage (OSM way/103686985, building=parking, levels 6) massing for CMU Sim. Not CMU (cmu:false).
# Re-runnable; rebuilds WEBSTER_HALL_GARAGE > WEBSTER_HALL_GARAGE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/webster_hall_garage.blend \
#       --python blender/reference/webster_hall_garage/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/webster_hall_garage/ref.json (copied
# to src/_pts.npy) with src/uvgrid.py (coded height maps in frame G) and src/prof.py (edge / height profiles), and the
# shared edges with the two neighbouring heroes from their exported glbs (src/neighbors_probe.py). See NOTES.md.
# The verify step reads ref_masked.json (src/mask_ref.py: Webster Hall, Bellefield Towers and the unmapped brick building
# north of the deck knocked out of the DSM).
#
# Frame G: origin O = OSM vertex (-524.766, 257.883) (the garage's corner at Webster Hall's NW corner), u along 22.25 deg
# (the garage's south line = Webster Hall's rear-block north face), v along 112.25 deg (towards the north).
#   x = Ox + u cos - v sin,  y = Oy + u sin + v cos
#
# The structure is two parts (Google 3D obliques from 8 headings + Street View on N Bellefield Ave and N Dithridge St):
#   M_Block      the west part, u -26.75..21.95, v 17.7..42.8: 7 storeys to a flat roof at 33.43 (rust-brown coating,
#                rooftop units), on N Bellefield Ave (address 135 N Bellefield Ave). Open parking levels at the bottom
#                (columns, arched canopy over the Bellefield entrance, "MONTHLY PARKING" sign); above them a pale
#                windowed facade between brown-brick end bays. L-plan: the north wing (u < 1.1) is 5.9 m deeper.
#   M_Penthouse  extra storey on the north wing's west end, roof 36.95, with a sunken 34.3 well in its SW corner
#   M_Deck_*     the open parking deck between the block and Webster Hall's rear block, u -0.3..52.3, v -0.9..17.45,
#                3 levels + roof; the roof deck is a heightfield (20.27 low point at u ~10, 20.49 at the west end,
#                21.65 at N Dithridge St). The deck's N Dithridge St face holds the vehicle entrance (roll-up door).
#   M_Stair_SE   stair head at the deck's SE corner on Dithridge (24.65) and the lower box west of it (23.75)
#   M_PassageEnd the north end of the covered alley from Fifth Ave (roof 12.75) between Bellefield Towers and the deck;
#                webster_hall models the alley roof up to v 5.5, the lidar shows it to v 8.4
# Shared edges: the deck's south face sits 0.05 m inside Webster Hall's rear-block north face (webster_hall glb:
# (-0.58, -0.69) .. (43.67, -0.88) in G); the block's south face (v 17.7) is 0.5 m north of Bellefield Towers' low
# north wing (v 17.16); the deck's west face (u -0.3) is the alley's east side, 4 m from Bellefield Towers.
import json
import math

import bmesh
import bpy
import numpy as np

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "webster_hall_garage", "WEBSTER_HALL_GARAGE", "WEBSTER_HALL_GARAGE_MASSING"

OX, OY = -524.766, 257.883
TH = math.radians(22.25)
CG, SG = math.cos(TH), math.sin(TH)


def G(u, v):
    return (OX + u * CG - v * SG, OY + u * SG + v * CG)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ---------------- measured lines (frame G) ----------------
# west block: parapet returns end at these lines (prof.py, 0.25 m slices)
B_W = -26.75         # N Bellefield Ave face (OSM -25.8)
B_E = 21.95          # east face over the deck / next to the brick building (OSM 21.7)
B_S = 17.7           # south face (OSM 17.9); Bellefield Towers' low wing is at v 17.16
B_N = 36.9           # north face east of the step (OSM 36.75)
B_NW = 42.8          # north wing face (OSM 42.68)
B_STEP = 1.1         # u of the north-face step (OSM 1.2)
Z_BLOCK = 33.43      # roof (p50 33.40-33.48, slightly higher in the east)
Z_BLOCK_PAR = 33.70  # edge returns 33.65-33.77 all round
PAR_W = 0.45
# penthouse (37.0 returns): u -26.75..-10.0, v 35.75..42.8; sunken well 34.3 at u -26.3..-21.6, v 36.2..39.8
PH = (B_W, -10.0, 35.75, B_NW)
Z_PH, Z_PH_PAR = 36.95, 37.22
WELL = (-26.3, -21.6, 36.2, 39.8)
Z_WELL = 34.30
# rooftop units on the block (35.7-35.9 and 34.0-34.3 clusters)
RTUS = {"M_RTU_1": ((-16.0, -11.0, 28.0, 32.2), 35.75), "M_RTU_2": ((-6.0, 3.2, 26.3, 30.2), 35.75),
        "M_RTU_3": ((-9.2, -7.0, 22.2, 24.0), 34.20), "M_RTU_4": ((-2.4, -0.5, 32.0, 34.0), 34.20)}

# deck
D_W = -0.30          # west face: parapet returns 21.5-21.7 at u -0.25..0.25, alley roof 12.7 west of it
D_E = 52.30          # N Dithridge St face (deck returns to u 52.25, street trees beyond; OSM 52.28)
D_N_W, D_N_E = 16.45, 17.45     # north face: open slot v 16.5..17.6 west of u 12, deck returns to v 17.4 east of it
D_N_STEP = 12.0
# south face: on Webster Hall's rear-block north face, 0.05 m inside it
WH_A, WH_B = (-0.58, -0.69), (43.67, -0.88)


def v_south(u):
    return WH_A[1] + (u - WH_A[0]) * (WH_B[1] - WH_A[1]) / (WH_B[0] - WH_A[0]) - 0.05


U_NODES = [D_W, 4.0, 8.0, 12.0, 16.0, 20.0, 24.0, 28.0, 32.0, 36.0, 40.0, 44.0, 48.0, D_E]
PARAPET_T = 0.25
PARAPET_H = 1.10     # south parapet 21.46 over deck 20.38 (u 2-12), 22.44-22.6 over 21.5 (u 44-49)
# SE stair head (24.6-24.7) and the lower box west of it (23.4-23.8)
STAIR = (49.0, D_E, None, 5.3)
Z_STAIR = 24.65
STAIR_LOW = (46.2, 49.0, 1.6, 5.4)
Z_STAIR_LOW = 23.75
# alley roof north end; its south edge is webster_hall's alley-roof north edge (glb: (-4.81, 5.76) .. (0.28, 5.46) in G),
# so the two roofs (both 12.75) meet without overlapping
PASS = (-4.40, D_W, None, 8.40)
WH_PASS_A, WH_PASS_B = (-4.81, 5.76), (0.28, 5.46)


def v_pass(u):
    return WH_PASS_A[1] + (u - WH_PASS_A[0]) * (WH_PASS_B[1] - WH_PASS_A[1]) / (WH_PASS_B[0] - WH_PASS_A[0])


Z_PASS, PASS_T = 12.75, 0.40

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)
P = np.array(ref["points"], dtype=float).reshape(-1, 3)
_dx, _dy = P[:, 0] - OX, P[:, 1] - OY
PU, PV, PZ = _dx * CG + _dy * SG, -_dx * SG + _dy * CG, P[:, 2]
DECK = (PZ > 19.5) & (PZ < 23.0)


def deck_z(u, v):
    """p25 of the deck returns within 2 m in u of the node, in a 5 m band in v (cars sit above the p25)"""
    uc = min(max(u, D_W + 0.5), D_E - 0.3)
    vc = min(max(v, 3.0), 13.0)
    for w in (1.0, 1.5, 2.5):
        m = DECK & (np.abs(PU - uc) < 2.0 * w) & (PU > D_W + 0.5) & (PU < D_E - 0.2) \
            & (np.abs(PV - vc) < 2.5 * w) & (PV > 0.5) & (PV < 16.0) \
            & ~((PU > STAIR_LOW[0] - 0.5) & (PV < STAIR[3] + 0.5))
        if m.sum() >= 15:
            return float(np.percentile(PZ[m], 25))
    raise RuntimeError(f"no deck returns near u {u:.1f} v {v:.1f}")


def ground_min(ring_uv, buf=1.0):
    pts = [G(u, v) for u, v in ring_uv]
    xs = np.array([p[0] for p in pts])
    ys = np.array([p[1] for p in pts])
    i0 = max(int((xs.min() - buf - X0) / CELL), 0)
    i1 = min(int((xs.max() + buf - X0) / CELL) + 1, NX - 1)
    j0 = max(int((ys.min() - buf - Y0) / CELL), 0)
    j1 = min(int((ys.max() + buf - Y0) / CELL) + 1, NY - 1)
    return float(DZ[j0:j1 + 1, i0:i1 + 1].min())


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
    "MAT_Stucco": ((0.80, 0.77, 0.68, 1), 0.9, 0.0),          # pale upper facade of the block (Street View 2024)
    "MAT_Concrete": ((0.62, 0.60, 0.56, 1), 0.9, 0.0),        # deck edges, slabs, stair head (as east_campus_garage)
    "MAT_ParkingDeckGrey": ((0.58, 0.58, 0.56, 1), 0.9, 0.0),  # grey driving surface of the roof deck (Google 3D)
    "MAT_RoofBrownCoat": ((0.45, 0.26, 0.18, 1), 0.85, 0.0),  # rust-brown coated roof of the block (Google 3D)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.9, 0.0),    # penthouse roof, units
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.9, 0.0),  # alley roof (as webster_hall's west passage)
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


def finish(name, bm, mats, z0, ztop):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(ztop, 2)
    coll.objects.link(ob)
    return ob


def prism(name, ring_uv, top, base, wall="MAT_Stucco", roof="MAT_Concrete"):
    """vertical prism over a G-frame ring from base ('ground' = DEM min - 1.0) to top"""
    ring = [G(u, v) for u, v in ring_uv]
    a = 0.5 * sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(len(ring)))
    if a < 0:
        ring = ring[::-1]
    if base == "ground":
        base = ground_min(ring_uv) - 1.0
    bm = bmesh.new()
    b = [bm.verts.new((x, y, base)) for x, y in ring]
    t = [bm.verts.new((x, y, top)) for x, y in ring]
    mats = [wall] + ([roof] if roof != wall else [])
    bm.faces.new(b[::-1]).material_index = mats.index(roof)
    bm.faces.new(t).material_index = mats.index(roof)
    n = len(ring)
    for i in range(n):
        bm.faces.new((b[i], b[(i + 1) % n], t[(i + 1) % n], t[i])).material_index = 0
    return finish(name, bm, mats, base, top)


def strip(name, u0, u1, v0f, v1f, ztop, base, wall="MAT_Concrete", roof="MAT_ParkingDeckGrey", us=None, vs=(0.0, 1.0)):
    """closed volume over u0..u1 between v0f(u)..v1f(u) with top ztop(u, v) sampled at the U_NODES inside u0..u1;
    vs are fractions across v (0 = v0f, 1 = v1f). Flat bottom at base."""
    if us is None:
        us = [u0] + [u for u in U_NODES if u0 + 0.5 < u < u1 - 0.5] + [u1]
    if base == "ground":
        base = ground_min([(u0, v0f(u0)), (u1, v0f(u1)), (u1, v1f(u1)), (u0, v1f(u0))]) - 1.0
    bm = bmesh.new()
    T = []
    for f in vs:
        row = []
        for u in us:
            v = v0f(u) + f * (v1f(u) - v0f(u))
            row.append(bm.verts.new((*G(u, v), ztop(u, v))))
        T.append(row)
    for j in range(len(vs) - 1):
        for i in range(len(us) - 1):
            a, b, c, d = T[j][i], T[j][i + 1], T[j + 1][i + 1], T[j + 1][i]
            if abs(a.co.z - c.co.z) <= abs(b.co.z - d.co.z):
                bm.faces.new((a, b, c)).material_index = 1
                bm.faces.new((a, c, d)).material_index = 1
            else:
                bm.faces.new((a, b, d)).material_index = 1
                bm.faces.new((b, c, d)).material_index = 1
    ring = [T[0][i] for i in range(len(us))] + [T[j][-1] for j in range(1, len(vs))] \
        + [T[-1][i] for i in range(len(us) - 2, -1, -1)] + [T[j][0] for j in range(len(vs) - 2, 0, -1)]
    bot = [bm.verts.new((t.co.x, t.co.y, base)) for t in ring]
    n = len(ring)
    for k in range(n):
        bm.faces.new((bot[k], bot[(k + 1) % n], ring[(k + 1) % n], ring[k])).material_index = 0
    bm.faces.new(bot[::-1]).material_index = 0
    zt = max(t.co.z for t in ring)
    mats = [wall, roof]
    return finish(name, bm, mats, base, zt)


def const(c):
    return lambda u: c


built = []
# ---------------- west block ----------------
block = [(B_W, B_S), (B_E, B_S), (B_E, B_N), (B_STEP, B_N), (B_STEP, B_NW), (B_W, B_NW)]
ob = prism("M_Block", block, Z_BLOCK, "ground", roof="MAT_RoofBrownCoat")
built.append(("M_Block", ob["z_base"], ob["z_top"]))
# parapet: four strips inside the outer faces (the penthouse stands on the NW corner)
for name, (u0, u1, v0, v1) in {
    "M_BlockPar_S": (B_W, B_E, B_S, B_S + PAR_W),
    "M_BlockPar_E": (B_E - PAR_W, B_E, B_S, B_N),
    "M_BlockPar_N": (B_STEP, B_E, B_N - PAR_W, B_N),
    "M_BlockPar_Step": (B_STEP - PAR_W, B_STEP, B_N - PAR_W, B_NW),
    "M_BlockPar_NW": (PH[1], B_STEP, B_NW - PAR_W, B_NW),
    "M_BlockPar_W": (B_W, B_W + PAR_W, B_S, PH[2]),
}.items():
    ob = prism(name, rect(u0, u1, v0, v1), Z_BLOCK_PAR, Z_BLOCK - 0.2)
    built.append((name, ob["z_base"], ob["z_top"]))

# ---------------- penthouse ----------------
pu0, pu1, pv0, pv1 = PH
wu0, wu1, wv0, wv1 = WELL
for name, (u0, u1, v0, v1) in {
    "M_Penthouse_E": (wu1, pu1, pv0, pv1),          # east of the well
    "M_Penthouse_N": (pu0, wu1, wv1, pv1),          # north of the well
}.items():
    ob = prism(name, rect(u0, u1, v0, v1), Z_PH, Z_BLOCK - 0.2, roof="MAT_RoofMembrane")
    built.append((name, ob["z_base"], ob["z_top"]))
for name, (u0, u1, v0, v1) in {
    "M_PenthouseWall_W": (pu0, wu0, pv0, wv1),      # west wall of the well (Bellefield face carried up)
    "M_PenthouseWall_S": (wu0, wu1, pv0, wv0),      # south wall of the well
}.items():
    ob = prism(name, rect(u0, u1, v0, v1), Z_PH_PAR, Z_BLOCK - 0.2)
    built.append((name, ob["z_base"], ob["z_top"]))
ob = prism("M_PenthouseWell", rect(wu0, wu1, wv0, wv1), Z_WELL, Z_BLOCK - 0.2, roof="MAT_RoofMembrane")
built.append(("M_PenthouseWell", ob["z_base"], ob["z_top"]))
for name, (u0, u1, v0, v1) in {
    "M_PenthousePar_N": (pu0, pu1, pv1 - 0.3, pv1),
    "M_PenthousePar_E": (pu1 - 0.3, pu1, pv0, pv1),
    "M_PenthousePar_S": (wu1, pu1, pv0, pv0 + 0.3),
    "M_PenthousePar_WellE": (wu1, wu1 + 0.3, wv0, wv1),   # east edge of the well
    "M_PenthousePar_WellN": (wu0, wu1 + 0.3, wv1, wv1 + 0.3),
}.items():
    ob = prism(name, rect(u0, u1, v0, v1), Z_PH_PAR, Z_PH - 0.2)
    built.append((name, ob["z_base"], ob["z_top"]))

for name, ((u0, u1, v0, v1), zt) in RTUS.items():
    ob = prism(name, rect(u0, u1, v0, v1), zt, Z_BLOCK - 0.2, wall="MAT_RoofMembrane", roof="MAT_RoofMembrane")
    built.append((name, ob["z_base"], ob["z_top"]))

# ---------------- parking deck ----------------
node_report = {}


def deck_top(u, v):
    z = deck_z(u, v)
    node_report[f"{u:.1f}/{v:.1f}"] = round(z, 2)
    return z


ob = strip("M_Deck_W", D_W, D_N_STEP, v_south, const(D_N_W), deck_top, "ground", vs=(0.0, 0.5, 1.0))
built.append(("M_Deck_W", ob["z_base"], ob["z_top"]))
ob = strip("M_Deck_E", D_N_STEP, D_E, v_south, const(D_N_E), deck_top, "ground", vs=(0.0, 0.5, 1.0))
built.append(("M_Deck_E", ob["z_base"], ob["z_top"]))


def par_top(u, v):
    return deck_z(u, v) + PARAPET_H


T = PARAPET_T
z_par_base = 19.5
for name, (u0, u1, v0f, v1f) in {
    "M_DeckPar_S": (D_W, D_E, v_south, lambda u: v_south(u) + T),
    "M_DeckPar_NW": (D_W, D_N_STEP, const(D_N_W - T), const(D_N_W)),
    "M_DeckPar_NE": (D_N_STEP, D_E, const(D_N_E - T), const(D_N_E)),
    "M_DeckPar_W": (D_W, D_W + T, v_south, const(D_N_W)),
    "M_DeckPar_E": (D_E - T, D_E, v_south, const(D_N_E)),
}.items():
    us = None if u1 - u0 > 1.0 else [u0, u1]
    ob = strip(name, u0, u1, v0f, v1f, par_top, z_par_base, wall="MAT_Concrete", roof="MAT_Concrete", us=us)
    built.append((name, ob["z_base"], ob["z_top"]))
# the step in the north face at u 12: a short parapet across it
ob = prism("M_DeckPar_Step", rect(D_N_STEP - T, D_N_STEP, D_N_W - T, D_N_E), round(par_top(D_N_STEP, 16.0), 2),
           z_par_base, wall="MAT_Concrete")
built.append(("M_DeckPar_Step", ob["z_base"], ob["z_top"]))

# SE stair head and the lower box (from the ground, through the deck)
su0, su1, _, sv1 = STAIR
ob = prism("M_Stair_SE", [(su0, v_south(su0)), (su1, v_south(su1)), (su1, sv1), (su0, sv1)], Z_STAIR, "ground",
           wall="MAT_Concrete")
built.append(("M_Stair_SE", ob["z_base"], ob["z_top"]))
ob = prism("M_Stair_SE_Low", rect(*STAIR_LOW), Z_STAIR_LOW, "ground", wall="MAT_Concrete")
built.append(("M_Stair_SE_Low", ob["z_base"], ob["z_top"]))

# alley roof north end (a 0.4 m slab, the alley stays open beneath it)
pu0_, pu1_, _, pv1_ = PASS
ob = prism("M_PassageEnd", [(pu0_, v_pass(pu0_)), (pu1_, v_pass(pu1_)), (pu1_, pv1_), (pu0_, pv1_)], Z_PASS, Z_PASS - PASS_T, wall="MAT_Concrete", roof="MAT_RoofMembraneDark")
built.append(("M_PassageEnd", ob["z_base"], ob["z_top"]))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for bl in built:
    print("built", bl)
print("DECK_NODES", json.dumps(node_report))
print("TRIS", tris)

if __name__ != "__v__":
    import os
    refp = ROOT + f"/blender/reference/{SLUG}/ref_masked.json"
    if not os.path.exists(refp):
        refp = ROOT + f"/blender/reference/{SLUG}/ref.json"
    g = {"REF_JSON": refp, "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", os.path.basename(refp), json.dumps(r))
    print("WORST", json.dumps(worst))
    bpy.ops.wm.save_mainfile()
