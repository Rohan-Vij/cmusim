# William Pitt Union (University of Pittsburgh; the former Hotel Schenley, Rutan & Russell, 1898) massing for CMU Sim.
# Re-runnable; rebuilds WILLIAM_PITT_UNION > WILLIAM_PITT_UNION_MASSING, runs the lidar check and saves:
#   blender -b blender/william_pitt_union.blend --python blender/reference/william_pitt_union/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in ref.json with src/grid.py and
# src/fit_edges.py (frame L, src/frame.py); see NOTES.md.
#   L = local building grid: origin O = (-790, -180) world, rotated +43.55 deg CCW.
#       x = Ox + u cos - v sin, y = Oy + u sin + v cos.
#       u runs toward NE (Bigelow Blvd / Schenley Plaza), v toward NW (Fifth Ave / Gallagher Plaza).
#       At 43.55 deg the slab walls are straight to < 0.15 m over 53 m (the OSM outline sits at ~43.0 deg).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "william_pitt_union", "WILLIAM_PITT_UNION"
COLL = TOP + "_MASSING"

OX, OY, TH = -790.0, -180.0, 43.55
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def L(u, v):
    """frame L -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ---------------- measured lines (frame L) ----------------
# Hotel slab (10 storeys, dark red brick): wall/cornice faces from wall returns z 16-46 (p1/p99 per 4-5 m slice).
S_SW, S_NE, S_SE, S_NW = -2.08, 24.42, -20.72, 32.15
S_NE_RECESS = 23.55                    # NE face steps back 0.87 m between v -6.6 and 17.2 (where the NE wing joins)
REC_V0, REC_V1 = -6.60, 17.20
# Light court cut into the SW side of the slab (the hotel's C plan): SW wall of the court u 9.15, court v -6.60..17.55.
N_U1, N_V0, N_V1 = 9.15, -6.60, 17.55
Z_SLAB = 44.30                         # flat roof p50 44.2-44.4
Z_PARAPET = 45.20                      # parapet / cornice crown p90 45.15-45.2 in a 0.6-1.2 m band on every edge
PARAPET_W = 0.60

# Penthouses on the slab roof (0.5 m p90 grid)
PH = [
    ("M_PH_West", rect(3.00, 8.60, 18.20, 26.10), 47.50),     # stair / tank house, p50 47.4-47.6
    ("M_PH_Machine", rect(9.00, 15.40, 16.40, 24.10), 49.90),  # elevator machine room, 49.8-50.0
    ("M_PH_Overrun", rect(7.40, 11.60, 20.20, 24.20), 52.55),  # elevator overrun, 52.5-52.6
    ("M_PH_South", [(10.60, -12.40), (15.60, -12.40), (15.60, -6.70), (13.20, -6.70), (13.20, -7.90),
                    (10.60, -7.90)], 47.40),                  # south stair house, 47.3-47.5
]

# Low SW block (the 1920s-60s additions: kitchens, offices, Assembly Room): roof 12.9-13.0.
# SW face at the lidar edge u -42.0 (a 13.8 parapet over u -42.0..-41.2, v -14.3..2.6), 2.1 m beyond the OSM edge
# (-39.85); past it a 1 m slot, then a separate flat 12.2 roof against Bruce Hall (not modelled, see NOTES.md).
LOW_SW = [(-29.73, -20.72), (S_SW, S_SE), (S_SW, 2.85), (-42.00, 2.60), (-42.00, -14.30), (-39.85, -15.49)]
Z_LOW_SW = 12.95
# Assembly Room (old ballroom) block: roof 14.6-15.1, west wall at the lidar edge u -29.2 (OSM -27.3; the strip
# between Bruce Hall and McCormick Hall is roofed at 15.1-15.6), north part narrows to the OSM edge u -26.0.
BALL = [(-29.20, 2.85), (-5.00, 2.85), (-5.00, 21.30), (-26.00, 21.30), (-26.00, 12.80), (-29.20, 12.80)]
Z_BALL = 15.10
# Hipped skylight over the Assembly Room: apex (u -16.0, v 10.5) at 18.7, 0.5 m/m on all four sides.
LANTERN = dict(base=rect(-23.20, -8.80, 3.30, 17.70), z0=Z_BALL, top=rect(-16.10, -15.90, 10.40, 10.60), z1=18.70)
# East wall of the Assembly Room standing above the court roof (p50 16.9-17.0 in a 1 m strip)
BALL_WALL = (rect(-5.30, -4.40, 2.00, 17.50), 16.95)
# North strip between the Assembly Room and the Fifth Ave side: roof 13.2-13.4; OSM NW edge v 28.1 west of u -18.7
# (the low link north of it, way/535897008, is a separate building).
NSTRIP = [(-26.00, 21.30), (S_SW, 21.30), (S_SW, S_NW), (-18.60, S_NW), (-18.60, 28.10), (-25.00, 28.10),
          (-25.00, 21.30)]
Z_NSTRIP = 13.30
# Light court roof (the hotel's light court, roofed over): a glazed hip, ridge 16.95 along v at u 0.4-0.6 from
# v 2.5 to 13.0, falling 0.45 m/m to the east eave (14.0 at u 7.4) and 0.47 m/m to the west eave (15.0 at u -4.4);
# north hip down to 14.6 at v 16.8. Below the east eave a flat 13.7 deck runs to the court's NE wall (u 9.15).
# The court's east corner stays OPEN to the ground (DSM = DEM 5.2-5.8 over u 3.4-9.15, v -6.6..-0.6, a light well
# cut on a diagonal from (3.4, -4.6) to (8.2, -0.6)); the south end west of it is a sloped roof (COURT_S).
COURT_BOX = ([(-4.40, N_V0), (3.40, N_V0), (3.40, -4.60), (8.20, -0.60), (N_U1, -0.60), (N_U1, N_V1),
              (-4.40, N_V1)], 13.70)
COURT_HIP = dict(base=rect(-4.40, 7.40, -1.00, 16.80), z_floor=13.70,
                 z_eave={(-4.40, -1.00): 15.60, (7.40, -1.00): 14.00, (7.40, 16.80): 14.00, (-4.40, 16.80): 15.60},
                 top=rect(0.40, 0.60, -0.80, 13.00), z1=16.95)
# South end of the court roof, west of the light well: falls from 16.6 at v -1.0 to 14.9 at the slab (v -6.6).
COURT_S = dict(ring=[(-4.40, N_V0), (3.40, N_V0), (3.40, -4.60), (7.72, -1.00), (-4.40, -1.00)],
               z_at=(-1.00, 16.60, N_V0, 14.90), axis="v")
# West of the court, between the Assembly Room and the slab, a lean-to roof rises 0.5 m/m from 13.2 (u -8.8) to
# 15.0 at the court's west eave (u -4.4), v -6.6..2.85 (p95 grid).
LEANTO = dict(ring=rect(-8.80, -4.40, N_V0, 2.85), z_at=(-8.80, 13.20, -4.40, 15.00))
# Raised parts of the low SW roof (p95 grid): the Assembly Room's south bay at 14.85, a rooftop unit at 15.65,
# a skylight cluster at 14.55, and the parapet along the Forbes (SE) side at 13.85.
LOW_EXTRA = [
    ("M_RoofRaisedS", rect(-23.50, -14.00, -2.00, 2.85), 14.85, "MAT_RoofMembraneDark"),
    ("M_RoofUnitC", rect(-22.20, -19.80, -9.20, -5.50), 15.30, "MAT_MetalPanel"),
    ("M_SkylightsW", rect(-36.60, -35.40, -14.00, -1.00), 14.60, "MAT_SkylightGlass"),
    ("M_RoofUnitW", rect(-32.00, -28.00, -8.50, -2.50), 15.65, "MAT_MetalPanel"),
    ("M_SkylightsSW", rect(-23.00, -15.00, -16.50, -9.50), 14.55, "MAT_SkylightGlass"),
    ("M_ParapetSE", rect(-29.40, S_SW, S_SE, -20.10), 13.85, "MAT_Limestone"),
    ("M_ParapetSW", rect(-42.00, -41.20, -14.30, 2.60), 13.80, "MAT_Limestone"),
]
PH_SOUTH_TOP = (rect(12.40, 14.20, -11.20, -9.30), 48.30)

# NE wing (one tall storey on Bigelow Blvd, entrance pavilion): u 24.42-39.20, v -7.45-18.85, roof 13.6-13.7.
WING = (rect(S_NE_RECESS, 39.20, -7.45, 18.85), 13.60)
# Porch roof along the wing's NE face: 10.25 at the wall falling to 9.30 at u 43.7 (0.23 m/m), v -6.2..17.6.
PORCH_NE = dict(ring=rect(39.20, 43.70, -6.20, 17.60), z_at=(39.20, 10.25, 43.70, 9.30))
# Flat terraces (one-storey loggias) along the slab's NE face either side of the wing: top 10.3.
TERR_S = (rect(S_NE - 0.20, 29.45, S_SE, -7.45), 10.30)
TERR_N = (rect(S_NE - 0.20, 29.45, 18.85, 31.30), 10.30)
# One-storey entrance projections: NW (Gallagher Plaza / Fifth Ave) and SE (Forbes Ave side), roof 13.3-13.4.
PORCH_NW = (rect(3.10, 19.30, S_NW - 0.20, 37.10), 13.35)
PORCH_SE = (rect(3.00, 22.90, -25.68, S_SE + 0.20), 13.35)
# Raised terrace on the Forbes (SE) side west of the SE porch: flat class-1 returns at 6.58-6.76 (p5-p75), 3.4 m
# above the bare earth (3.2) - the ground-floor level of the low block (grade on the Fifth Ave side is 6.5-7).
TERR_SE = (rect(-13.50, 3.00, -25.30, S_SE + 0.20), 6.70)
# Service court roof between the SW face and Bruce Hall: flat 12.2 (p5-p95 11.7-12.3, 3.2 m above grade), beyond a
# 1 m open slot; in neither OSM outline, modelled here so the gap is not left empty (ownership uncertain).
COURT_SW = ([(-43.40, -11.00), (-43.40, -0.60), (-51.60, -0.60), (-51.60, -9.80)], 12.20)

V = []


def add(name, ring, top, base="ground", mat="MAT_BrickRed", roofmat="MAT_RoofMembraneDark", **kw):
    d = dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
             roofmat=roofmat)
    d.update(kw)
    V.append(d)


SLAB = [(S_SW, S_SE), (S_NE, S_SE), (S_NE, REC_V0), (S_NE_RECESS, REC_V0), (S_NE_RECESS, REC_V1), (S_NE, REC_V1),
        (S_NE, S_NW), (S_SW, S_NW), (S_SW, N_V1), (N_U1, N_V1), (N_U1, N_V0), (S_SW, N_V0)]
add("M_Slab", SLAB, Z_SLAB)
V.append(dict(kind="ring", name="M_SlabParapet", poly=SLAB, width=PARAPET_W, base=Z_SLAB - 0.05, top=Z_PARAPET,
              mat="MAT_Limestone"))
for name, ring, z in PH:
    add(name, ring, z, base=Z_SLAB, mat="MAT_PaintedMasonry", roofmat="MAT_RoofMembrane")

add("M_LowSW", LOW_SW, Z_LOW_SW)
add("M_AssemblyRoom", BALL, Z_BALL)
V.append(dict(kind="frustum", name="M_AssemblySkylight", mat="MAT_SkylightGlass", **LANTERN))
add("M_AssemblyWallE", BALL_WALL[0], BALL_WALL[1])
add("M_NorthStrip", NSTRIP, Z_NSTRIP)
add("M_CourtRoof", COURT_BOX[0], COURT_BOX[1], roofmat="MAT_RoofMembrane")
V.append(dict(kind="hip", name="M_CourtSkylight", mat="MAT_SkylightGlass", **COURT_HIP))
V.append(dict(kind="slope", name="M_CourtSouth", mat="MAT_BrickRed", roofmat="MAT_RoofMembrane", **COURT_S))
V.append(dict(kind="slope", name="M_LeanTo", mat="MAT_BrickRed", roofmat="MAT_RoofMembraneDark", **LEANTO))
for name, ring, z, m in LOW_EXTRA:
    add(name, ring, z, base=Z_LOW_SW - 0.05, mat=m if m != "MAT_SkylightGlass" else "MAT_MetalPanel", roofmat=m)
add("M_PH_SouthTop", PH_SOUTH_TOP[0], PH_SOUTH_TOP[1], base=47.35, mat="MAT_PaintedMasonry", roofmat="MAT_RoofMembrane")

add("M_NEWing", WING[0], WING[1])
# Facade pass (Street View Sep 2022 from the Bigelow lawn): the NE porch is OPEN - a thin dark metal canopy on slim
# black posts over a deck in front of the glazed lower-lounge wall, with a wide flight of steps at its centre. Massing =
# the canopy (0.35 m thick, same top) + the deck at 6.50 (plaza 5.6-5.65, six 0.15 m risers).
PORCH_NE_DECK = (rect(39.20, 43.70, -6.20, 17.60), 6.50)
V.append(dict(kind="slope", name="M_PorchNE", mat="MAT_DarkBronze", roofmat="MAT_RoofMembraneDark", thick=0.35,
              **PORCH_NE))
add("M_PorchNEDeck", PORCH_NE_DECK[0], PORCH_NE_DECK[1], mat="MAT_Limestone", roofmat="MAT_Limestone")
add("M_TerraceS", TERR_S[0], TERR_S[1], mat="MAT_Limestone", roofmat="MAT_Limestone")
add("M_TerraceN", TERR_N[0], TERR_N[1], mat="MAT_Limestone", roofmat="MAT_Limestone")
# Facade pass (Street View Oct 2024 from Fifth Ave): the NW projection is an OPEN portico - four stone columns, three
# bays of double doors behind, a deep entablature 11.45-13.35, a deck at 7.15 (DEM under it 7.0-7.2) reached by four
# risers from Gallagher Plaza (6.55). Massing = the entablature slab + the deck; columns and steps are facade objects.
PORCH_NW_COL_TOP = 11.45
PORCH_NW_DECK = (rect(3.10, 19.30, S_NW - 0.20, 36.90), 7.15)
add("M_PorchNW", PORCH_NW[0], PORCH_NW[1], base=PORCH_NW_COL_TOP, mat="MAT_Limestone")
add("M_PorchNWDeck", PORCH_NW_DECK[0], PORCH_NW_DECK[1], mat="MAT_Limestone", roofmat="MAT_Limestone")
add("M_PorchSE", PORCH_SE[0], PORCH_SE[1], mat="MAT_Limestone")
add("M_TerraceSE", TERR_SE[0], TERR_SE[1], mat="MAT_Limestone", roofmat="MAT_Limestone")
add("M_ServiceCourtSW", COURT_SW[0], COURT_SW[1])

# =====================================================================================================
# Build
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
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
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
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
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_BrickRed": ((0.42, 0.20, 0.15, 1), 0.85, 0.0),          # shared name: dark red-brown hotel brick (Google 3D)
    "MAT_Limestone": ((0.80, 0.77, 0.70, 1), 0.8, 0.0),           # shared name: stone base, porches, cornice
    "MAT_RoofMembraneDark": ((0.22, 0.22, 0.23, 1), 0.85, 0.0),   # shared name: dark flat roofs (Google top-down)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),        # shared name: pale flat roofs
    "MAT_PaintedMasonry": ((0.84, 0.81, 0.74, 1), 0.9, 0.0),      # shared name: pale penthouses
    "MAT_SkylightGlass": ((0.45, 0.55, 0.55, 1), 0.15, 0.3),      # shared name: hipped skylights
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),          # shared name: rooftop units, skylight curbs
    "MAT_DarkBronze": ((0.12, 0.10, 0.08, 1), 0.45, 0.6),         # shared name: NE porch canopy, posts, door frames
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


def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def make_object(name, verts, faces, face_mats, z_base, z_top):
    """verts in world xyz, faces as index tuples, face_mats material names; normals are recalculated outward"""
    mats = []
    for fm in face_mats:
        if fm not in mats:
            mats.append(fm)
    bm = bmesh.new()
    bv = [bm.verts.new(v) for v in verts]
    for f, fm in zip(faces, face_mats):
        bf = bm.faces.new([bv[i] for i in f])
        bf.material_index = mats.index(fm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z_base, 2), round(z_top, 2)
    coll.objects.link(ob)
    return ob


def ccw(ring):
    ring = list(ring)
    return ring if signed_area(ring) > 0 else ring[::-1]


def base_z(vol, ringW):
    return (ground_min(ringW) - 1.0) if vol["base"] == "ground" else float(vol["base"])


def build_prism(vol):
    ringL = ccw(vol["poly"])
    ring = [L(u, v) for u, v in ringL]
    z0, z1 = base_z(vol, ring), vol["top"]
    n = len(ring)
    verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    mats = [vol["mat"], vol["roofmat"]]
    for i in range(n):
        faces.append((i, (i + 1) % n, n + (i + 1) % n, n + i))
        mats.append(vol["mat"])
    return make_object(vol["name"], verts, faces, mats, z0, z1)


def build_slope(vol):
    """prism whose top falls linearly along u (or v with axis="v"): z_at = (a, z_a, b, z_b)"""
    ringL = ccw(vol["ring"])
    ua, za, ub, zb = vol["z_at"]
    k = 1 if vol.get("axis", "u") == "v" else 0
    ring = [L(u, v) for u, v in ringL]
    n = len(ring)
    ztop = [za + (zb - za) * (p[k] - ua) / (ub - ua) for p in ringL]
    if vol.get("thick"):                      # floating canopy: bottom parallel to the top
        verts = [(*L(u, v), zt - vol["thick"]) for (u, v), zt in zip(ringL, ztop)]
        z0 = min(ztop) - vol["thick"]
    else:
        z0 = ground_min(ring) - 1.0
        verts = [(*L(u, v), z0) for u, v in ringL]
    verts += [(*L(*p), zt) for p, zt in zip(ringL, ztop)]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    mats = [vol["mat"], vol["roofmat"]]
    for i in range(n):
        faces.append((i, (i + 1) % n, n + (i + 1) % n, n + i))
        mats.append(vol["mat"])
    return make_object(vol["name"], verts, faces, mats, z0, max(za, zb))


def build_frustum(vol):
    """closed frustum: rectangle `base` at z0 to rectangle `top` at z1 (hipped skylights)"""
    b, t = ccw(vol["base"]), ccw(vol["top"])
    verts = [(*L(u, v), vol["z0"]) for u, v in b] + [(*L(u, v), vol["z1"]) for u, v in t]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)]
    mats = [vol["mat"], vol["mat"]]
    for i in range(4):
        j = (i + 1) % 4
        faces.append((i, j, 4 + j, 4 + i))
        mats.append(vol["mat"])
    return make_object(vol["name"], verts, faces, mats, vol["z0"], vol["z1"])


def build_hip(vol):
    """closed hipped roof: walls from z_floor to per-corner eave heights (z_eave), slopes up to the `top` rectangle"""
    b, t = ccw(vol["base"]), ccw(vol["top"])
    zf = vol["z_floor"]
    ze = [vol["z_eave"][(u, v)] for u, v in b]
    verts = ([(*L(u, v), zf) for u, v in b] + [(*L(u, v), z) for (u, v), z in zip(b, ze)]
             + [(*L(u, v), vol["z1"]) for u, v in t])
    faces = [(3, 2, 1, 0), (8, 9, 10, 11)]
    mats = [vol["mat"], vol["mat"]]
    for i in range(4):
        j = (i + 1) % 4
        faces += [(i, j, 4 + j, 4 + i), (4 + i, 4 + j, 8 + j, 8 + i)]
        mats += [vol["mat"], vol["mat"]]
    return make_object(vol["name"], verts, faces, mats, zf, vol["z1"])


def inset(ringL, d):
    """inward offset of a CCW rectilinear/convex-cornered ring by d (edge-line intersection)"""
    n = len(ringL)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ringL[i], ringL[(i + 1) % n]
        ln = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / ln, (x2 - x1) / ln        # left normal = inside for CCW
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + r[0] * t, p[1] + r[1] * t))
    return out


def build_ring(vol):
    """closed parapet band: the ring between the outline and its inset, from base to top"""
    o = ccw(vol["poly"])
    i_ = inset(o, vol["width"])
    n = len(o)
    z0, z1 = vol["base"], vol["top"]
    verts = ([(*L(u, v), z0) for u, v in o] + [(*L(u, v), z1) for u, v in o]
             + [(*L(u, v), z0) for u, v in i_] + [(*L(u, v), z1) for u, v in i_])
    OB, OT, IB, IT = 0, n, 2 * n, 3 * n
    faces, mats = [], []
    for a in range(n):
        b = (a + 1) % n
        faces += [(OB + a, OB + b, OT + b, OT + a),       # outer wall
                  (IB + b, IB + a, IT + a, IT + b),       # inner wall
                  (OT + a, OT + b, IT + b, IT + a),       # top
                  (OB + b, OB + a, IB + a, IB + b)]       # bottom
        mats += [vol["mat"]] * 4
    return make_object(vol["name"], verts, faces, mats, z0, z1)


built = []
for vol in V:
    ob = {"prism": build_prism, "slope": build_slope, "frustum": build_frustum, "ring": build_ring,
          "hip": build_hip}[vol["kind"]](vol)
    built.append((vol["name"], ob["z_base"], ob["z_top"]))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
