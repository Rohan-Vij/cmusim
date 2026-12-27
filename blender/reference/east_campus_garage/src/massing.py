# East Campus Garage (OSM way/27574237, building=parking, 5040/5060 Forbes Ave) massing for CMU Sim.
# Re-runnable; rebuilds EAST_CAMPUS_GARAGE > EAST_CAMPUS_GARAGE_MASSING, runs the lidar check and saves the .blend:
#   blender -b blender/east_campus_garage.blend --python blender/reference/east_campus_garage/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar in blender/reference/east_campus_garage/ref.json with
# src/lidar_probe.py (see NOTES.md). The verify step reads ref_masked.json (src/mask_ref.py: the Gesling grandstand,
# which is its own hero, knocked out of the DSM).
#
# Frame G = the Gesling Stadium hero's frame, so the shared edge is exact in both files: origin O = (411.95, -131.83)
# (west end of the garage / grandstand shared edge), rotated -16.216 deg. u runs ESE along the garage, v NNE across it;
# v = 0 is the shared edge with the grandstand (u 0..99.9), v ~ 34 is the Forbes Avenue face.
#   x = Ox + u cos - v sin,  y = Oy + u sin + v cos   (cos 0.96021, sin -0.27929)
#
# What is here (closed, opaque volumes; this collection is also the shadow-proxy source):
#   M_Deck_*        the parking structure from grade to the roof deck. The roof deck is a heightfield sampled from the
#                   lidar deck returns (p35 of 26.8-27.9 m returns in a ~6 x 3 m window per node): 27.6 along the
#                   Forbes and stadium edges, a drainage valley at 27.2 along v ~14.5, 27.5 at the west/east ends.
#   M_Ramp          the open speed ramp in the roof (u 54.2-99.9, v 0-14.1): the level-3 ramp seen from above, the plane
#                   z = 20.876 + 0.06625 u - 0.02619 v (rms 0.03 m), 24.45 at its west end, meets the deck at u ~100.
#   M_RampWall_N    barrier between the roof deck and the ramp (v 14.1-14.6, top 28.1)
#   M_RampWall_W    roof-slab edge barrier over the ramp's low end (u 53.9-54.2, top 28.1), standing on the slab
#   M_Recess_*      the ramp's low end runs on under the roof slab into level 3 (review defect 1, Google 3D h286 / h16):
#                   a 4 m deep opening u 50.2-54.2, v 0.3-13.8 with the slab (soffit 26.75) over a floor that continues
#                   the ramp plane; the roof top above it is unchanged, so the lidar check does not move
#   M_Entry_*       the east entrance hall: level 1 behind the three Forbes openings at the NE corner is hollow (u 118.7-
#                   142.9, v 15-31.4, floor on the DEM, soffit 21.34). M_Deck_E keeps the whole roof but ends at that soffit;
#                   these boxes are the walls, piers and floor under it. The roof is unchanged, so is the lidar check.
#   M_Parapet_*     perimeter parapet, 0.3 m, top 28.08 (the edge returns are 28.0-28.1 all round)
#   M_Tower_W/E     the two stair (and elevator) towers at the ends of the grandstand, flat roofs 31.70
# Not here: the stadium's back wall / garage parapet strip v -1.3..0 along u 0..99.9 (gesling_stadium models it at
# the garage deck height), light poles, pilasters, openings, signs (facade pass).
import json
import math
import os

import bmesh
import bpy
import numpy as np

ROOT = os.environ.get("CMUSIM_ROOT", r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP, COLL = "east_campus_garage", "EAST_CAMPUS_GARAGE", "EAST_CAMPUS_GARAGE_MASSING"

OX, OY = 411.95, -131.83
TH = math.atan2(-27.90, 95.93)          # -16.216 deg, bearing of the garage / stadium shared edge
CG, SG = math.cos(TH), math.sin(TH)


def G(u, v):
    return (OX + u * CG - v * SG, OY + u * SG + v * CG)


def rect(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


# ---------------- measured lines (frame G) ----------------
# outer faces: dense parapet returns end at these lines (lidar_probe.py grid 0.5 n ...); OSM is ~0.3-1 m inside them
U_W = -42.7          # west face (Morewood / entrance drive side)
U_E = 143.2          # east face (Beeler St side)
V_S_W = -5.5         # south face of the west block (u -42.7..-9.0)
V_S_E = -5.1         # south face of the east block (u 109.75..143.2)
V_N_W = 31.0         # Forbes face of the west block
V_N_M = 34.2         # Forbes face of the middle (projects 3.2 m between the jogs)
V_N_E = 31.4         # Forbes face of the east block
U_JOG_W = -9.0       # north jog west (= W tower west face)
U_JOG_E = 109.75     # north jog east (returns stop at 109.5; E tower ends at 110.0)
U_STAND0, U_STAND1 = 0.0, 99.9   # grandstand ends (shared edge v = 0 between them)

# stair towers (half-metre masks of returns > 30 m): W u -9.0..0.5, v -5.6..2.0; E u 100.0..110.0, v -5.5..2.3.
# Clipped at the grandstand ends (u 0 / 99.9) so they butt onto the stands instead of overlapping them.
TOWER_W = (-9.0, U_STAND0, -5.6, 2.0)
TOWER_E = (U_STAND1, U_JOG_E, -5.5, 2.3)
Z_TOWER = 31.70      # flat roofs, returns 31.5-31.8 (p50 31.7) on both

# roof ramp (open to the sky): slab edge at u 54.2 (27.4 -> 24.4 within 0.5 m), barrier at v 14.1-14.6 (max 28.1)
RAMP_U0, RAMP_U1, RAMP_V1 = 54.2, U_STAND1, 14.1
RAMP_WALL_V1 = 14.6
# level-3 recess under the slab at the ramp's low end (review defect 1)
REC_U0, REC_V0, REC_V1 = 50.2, 0.3, 13.8
Z_SOFFIT = 26.75


def ramp_z(u, v):
    return 20.876 + 0.06625 * u - 0.02619 * v


Z_PARAPET = 28.08    # edge returns 28.0-28.1 on every face; the deck beside them is 27.5-27.6
PARAPET_T = 0.30
Z_BARRIER = 28.10

# heightfield tiles (u0, u1, v0, v1). Tiles meet at shared lines; each is its own closed volume.
TILES = {
    "M_Deck_W": (U_W, U_JOG_W, V_S_W, V_N_W),                 # west block
    "M_Deck_MW": (U_JOG_W, U_STAND0, TOWER_W[3], V_N_M),      # behind (north of) the W tower
    "M_Deck_M1": (U_STAND0, REC_U0, 0.0, V_N_M),              # middle, west of the ramp / recess
    "M_Deck_M1N": (REC_U0, RAMP_U0, REC_V1, V_N_M),           # middle, north of the recess
    "M_Deck_M2": (RAMP_U0, U_STAND1, RAMP_WALL_V1, V_N_M),    # middle, north of the ramp
    "M_Deck_ME": (U_STAND1, U_JOG_E, TOWER_E[3], V_N_M),      # behind (north of) the E tower
    "M_Deck_E": (U_JOG_E, U_E, V_S_E, V_N_E),                 # east block
}
# east entrance hall (level 1, NE corner). Forbes piers stand under every other pilaster (Street View Nov 2024):
# three openings of two bays each between them, the outer jamb of the easternmost on the NE corner pier.
Z_HALL = 21.34                                        # soffit = underside of the brick band under the screen sill
HALL = (118.7, U_E - 0.3, 15.0, V_N_E)                # u0, u1, v0, v1 (inner faces; v1 = the Forbes face)
_PNE = [111.4 + k * (142.3 - 111.4) / 8 for k in range(9)]        # east-block pilaster centres (facades.py PIL_NE)
HALL_PIERS = [(HALL[0], _PNE[2] + 0.6), (_PNE[4] - 0.6, _PNE[4] + 0.6), (_PNE[6] - 0.6, _PNE[6] + 0.6),
              (_PNE[8] - 0.6, HALL[1])]
HALL_PIER_D = 0.6
HALL_VS = [15.0, 18.0, 21.0, 24.0, 27.0, 30.0, V_N_E]                            # floor profile nodes
HALL_WIN = (17.3, 27.5, 18.80, 21.22)                 # open level-1 grille in the east wall: v0, v1, z0, z1

V_BREAKS = [-2.0, 1.0, 5.0, 9.0, 14.5, 20.0, 26.0, 31.0]   # deck cross-section breakpoints (valley at 14.5)
U_STEP = 6.0

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)
P = np.array(ref["points"], dtype=float).reshape(-1, 3)
_dx, _dy = P[:, 0] - OX, P[:, 1] - OY
PU, PV, PZ = _dx * CG + _dy * SG, -_dx * SG + _dy * CG, P[:, 2]
DECK = (PZ > 26.8) & (PZ < 27.9)


def deck_z(u, v, tile):
    """p35 of the deck returns around (u, v), kept 0.7 m inside the tile (off the parapets) and off the ramp."""
    u0, u1, v0, v1 = tile
    lo_u, hi_u, lo_v, hi_v = u0 + 0.7, u1 - 0.7, v0 + 0.7, v1 - 0.7
    for w in (1.0, 2.0, 3.5):
        m = DECK & (PU > max(lo_u, u - 3.2 * w)) & (PU < min(hi_u, u + 3.2 * w)) \
            & (PV > max(lo_v, v - 1.6 * w)) & (PV < min(hi_v, v + 1.6 * w)) \
            & ~((PU > RAMP_U0 - 0.5) & (PU < RAMP_U1 + 0.5) & (PV < RAMP_WALL_V1 + 0.4))
        if m.sum() >= 20:
            return float(np.percentile(PZ[m], 35))
    raise RuntimeError(f"no deck returns near u {u:.1f} v {v:.1f}")


def gz_at(u, v):
    """DEM height, bilinear"""
    x, y = G(u, v)
    fx, fy = (x - X0) / CELL, (y - Y0) / CELL
    i, j = int(fx), int(fy)
    a, b = fx - i, fy - j
    return float((DZ[j, i] * (1 - a) + DZ[j, i + 1] * a) * (1 - b) + (DZ[j + 1, i] * (1 - a) + DZ[j + 1, i + 1] * a) * b)


def ground_min(ring, buf=1.0):
    xs = np.array([p[0] for p in ring])
    ys = np.array([p[1] for p in ring])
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
    "MAT_BuffBrick": ((0.80, 0.71, 0.55, 1), 0.85, 0.0),   # buff brick walls, cast-stone caps (Street View 2024 Forbes)
    "MAT_Concrete": ((0.62, 0.60, 0.56, 1), 0.9, 0.0),     # slab soffits, tower roofs (same as gesling_stadium)
    "MAT_ConcreteHall": ((0.17, 0.165, 0.155, 1), 0.9, 0.0),  # concrete inside the entrance hall: dark, tyre-stained, unlit
    "MAT_ParkingDeck": ((0.70, 0.64, 0.52, 1), 0.9, 0.0),  # warm tan driving surface: deck and ramp tops only (review 4)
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


def heightfield(name, tile, zfun, us=None, vs=None, z0=None):
    """closed volume over a G-frame rectangle: top = grid of zfun nodes (MAT_ParkingDeck), flat concrete bottom at
    grade - 0.5 (or z0), brick sides"""
    u0, u1, v0, v1 = tile
    if us is None:
        n = max(1, round((u1 - u0) / U_STEP))
        us = [u0 + (u1 - u0) * k / n for k in range(n + 1)]
    if vs is None:
        vs = [v0] + [b for b in V_BREAKS if v0 + 0.5 < b < v1 - 0.5] + [v1]
    if z0 is None:
        z0 = ground_min(rect(u0, u1, v0, v1)) - 0.5
    bm = bmesh.new()
    T = [[bm.verts.new((*G(u, v), zfun(u, v))) for u in us] for v in vs]   # T[j][i]
    for j in range(len(vs) - 1):
        for i in range(len(us) - 1):
            # split each quad along its flatter diagonal (keeps the valley crease straight)
            a, b, c, d = T[j][i], T[j][i + 1], T[j + 1][i + 1], T[j + 1][i]
            if abs(a.co.z - c.co.z) <= abs(b.co.z - d.co.z):
                bm.faces.new((a, b, c)).material_index = 2
                bm.faces.new((a, c, d)).material_index = 2
            else:
                bm.faces.new((a, b, d)).material_index = 2
                bm.faces.new((b, c, d)).material_index = 2
    ring = [T[0][i] for i in range(len(us))] + [T[j][-1] for j in range(1, len(vs))] \
        + [T[-1][i] for i in range(len(us) - 2, -1, -1)] + [T[j][0] for j in range(len(vs) - 2, 0, -1)]
    bot = [bm.verts.new((t.co.x, t.co.y, z0)) for t in ring]
    n = len(ring)
    for k in range(n):
        bm.faces.new((bot[k], bot[(k + 1) % n], ring[(k + 1) % n], ring[k])).material_index = 0
    bm.faces.new(bot[::-1]).material_index = 1
    zt = max(t.co.z for t in ring)
    return finish(name, bm, ["MAT_BuffBrick", "MAT_Concrete", "MAT_ParkingDeck"], z0, zt)


def box(name, ring, top, base, mat="MAT_BuffBrick", roofmat="MAT_Concrete"):
    """vertical prism over a world ring (CCW or CW) from base to top"""
    a = 0.5 * sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(len(ring)))
    if a < 0:
        ring = ring[::-1]
    if base == "ground":
        base = ground_min(ring) - 0.5
    bm = bmesh.new()
    b = [bm.verts.new((x, y, base)) for x, y in ring]
    t = [bm.verts.new((x, y, top)) for x, y in ring]
    mats = [mat] + ([roofmat] if roofmat != mat else [])
    bm.faces.new(b[::-1]).material_index = mats.index(roofmat)
    bm.faces.new(t).material_index = mats.index(roofmat)
    n = len(ring)
    for i in range(n):
        bm.faces.new((b[i], b[(i + 1) % n], t[(i + 1) % n], t[i])).material_index = 0
    return finish(name, bm, mats, base, top)


built = []
node_report = {}
for name, tile in TILES.items():
    zf = (lambda tl: (lambda u, v: deck_z(u, v, tl)))(tile)
    ob = heightfield(name, tile, zf, z0=Z_HALL if name == "M_Deck_E" else None)
    zs = [v.co.z for v in ob.data.vertices if v.co.z > 26]
    node_report[name] = (round(min(zs), 2), round(max(zs), 2))
    built.append((name, ob["z_base"], ob["z_top"]))

# east block below the hall soffit: solid west and south of the hall, walls and piers round it, a floor on grade
h0, h1, hv0, hv1 = HALL
_us = [h0 + (h1 - h0) * k / 12 for k in range(13)]


def hall_floor(v):
    """hall floor height: 5 cm over the highest DEM node across the hall, so it falls ~4 % from the street like the grade
    (and somebody put down at terrain height inside stands on it, not under it)"""
    return max(gz_at(u, v) for u in _us) + 0.05


w0, w1, wz0, wz1 = HALL_WIN
z_floor_front = lambda u: gz_at(u, hv1 + 0.05) + 0.03
ENTRY = {
    "M_Entry_SolidW": ((U_JOG_E, h0, V_S_E, V_N_E), None, Z_HALL),
    "M_Entry_SolidS": ((h0, U_E, V_S_E, hv0), None, Z_HALL),
    "M_Entry_WallE_S": ((h1, U_E, hv0, w0), None, Z_HALL),
    "M_Entry_WallE_N": ((h1, U_E, w1, hv1), None, Z_HALL),
    "M_Entry_WallE_Sill": ((h1, U_E, w0, w1), None, wz0),
    "M_Entry_WallE_Head": ((h1, U_E, w0, w1), wz1, Z_HALL),
}
for k, (p0, p1) in enumerate(HALL_PIERS):
    ENTRY[f"M_Entry_Pier_{k}"] = ((p0, p1, hv1 - HALL_PIER_D, hv1), None, Z_HALL)
for name, (r, z0, z1) in ENTRY.items():
    ob = box(name, rect(*r), z1, "ground" if z0 is None else z0)
    built.append((name, ob["z_base"], ob["z_top"]))
ob = heightfield("M_Entry_Floor", HALL, lambda u, v: z_floor_front(u) if v > hv1 - 0.01 else hall_floor(v), us=_us, vs=HALL_VS)
ob.data.materials[2] = bpy.data.materials["MAT_ConcreteHall"]
bpy.data.objects["M_Deck_E"].data.materials[1] = bpy.data.materials["MAT_ConcreteHall"]       # the hall's soffit
built.append(("M_Entry_Floor", ob["z_base"], ob["z_top"]))

ob = heightfield("M_Ramp", (RAMP_U0, RAMP_U1, 0.0, RAMP_V1), ramp_z, us=[RAMP_U0, RAMP_U1], vs=[0.0, RAMP_V1])
built.append(("M_Ramp", ob["z_base"], ob["z_top"]))
ob = box("M_RampWall_N", rect(RAMP_U0 - 0.3, RAMP_U1, RAMP_V1, RAMP_WALL_V1), Z_BARRIER, 24.0)
built.append(("M_RampWall_N", ob["z_base"], ob["z_top"]))
ob = box("M_RampWall_W", rect(RAMP_U0 - 0.3, RAMP_U0, 0.0, RAMP_V1), Z_BARRIER, 27.0)   # on the slab, over the recess
built.append(("M_RampWall_W", ob["z_base"], ob["z_top"]))

# level-3 recess: slab over it (same deck top as before), a floor continuing the ramp plane, a pier strip at v 0..0.3
REC = (REC_U0, RAMP_U0, REC_V0, REC_V1)
zf = (lambda tl: (lambda u, v: deck_z(u, v, tl)))(REC)
ob = heightfield("M_Recess_Slab", REC, zf, z0=Z_SOFFIT)
node_report["M_Recess_Slab"] = (round(ob["z_top"], 2),)
built.append(("M_Recess_Slab", ob["z_base"], ob["z_top"]))
ob = heightfield("M_Recess_Floor", REC, lambda u, v: ramp_z(RAMP_U0, v), us=[REC_U0, RAMP_U0], vs=[REC_V0, REC_V1])
built.append(("M_Recess_Floor", ob["z_base"], ob["z_top"]))
Z_REC_PIER = round(deck_z(0.5 * (REC_U0 + RAMP_U0), 1.0, REC), 2)
ob = box("M_Recess_Pier", rect(REC_U0, RAMP_U0, 0.0, REC_V0), Z_REC_PIER, "ground", roofmat="MAT_ParkingDeck")
built.append(("M_Recess_Pier", ob["z_base"], ob["z_top"]))

# perimeter parapets (inside the outer faces; base 27.0 sits inside the deck volumes)
T = PARAPET_T
PARAPETS = {
    "M_Parapet_S_W": (U_W, U_JOG_W, V_S_W, V_S_W + T),
    "M_Parapet_W": (U_W, U_W + T, V_S_W, V_N_W),
    "M_Parapet_N_W": (U_W, U_JOG_W, V_N_W - T, V_N_W),
    "M_Parapet_Jog_W": (U_JOG_W, U_JOG_W + T, V_N_W - T, V_N_M),
    "M_Parapet_N_M": (U_JOG_W, U_JOG_E, V_N_M - T, V_N_M),
    "M_Parapet_Jog_E": (U_JOG_E - T, U_JOG_E, V_N_E - T, V_N_M),
    "M_Parapet_N_E": (U_JOG_E, U_E, V_N_E - T, V_N_E),
    "M_Parapet_E": (U_E - T, U_E, V_S_E, V_N_E),
    "M_Parapet_S_E": (U_JOG_E, U_E, V_S_E, V_S_E + T),
}
for name, (u0, u1, v0, v1) in PARAPETS.items():
    ob = box(name, rect(u0, u1, v0, v1), Z_PARAPET, 27.0)
    built.append((name, ob["z_base"], ob["z_top"]))

for name, (u0, u1, v0, v1) in (("M_Tower_W", TOWER_W), ("M_Tower_E", TOWER_E)):
    ob = box(name, rect(u0, u1, v0, v1), Z_TOWER, "ground")
    built.append((name, ob["z_base"], ob["z_top"]))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for bl in built:
    print("built", bl)
print("DECK_NODES", json.dumps(node_report))
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref_masked.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst))
    bpy.ops.wm.save_mainfile()
