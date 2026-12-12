# Rodef Shalom Congregation (now Beit Kulanu; Palmer & Hornbostel, 1906-07; religious school + Levy Hall 1938,
# Ingham & Boyd; social-hall / school wings 1950s) massing for CMU Sim. Not CMU (cmu:false).
# Re-runnable; rebuilds RODEF_SHALOM > RODEF_SHALOM_MASSING, runs the lidar check and saves:
#   blender -b blender/rodef_shalom.blend --python blender/reference/rodef_shalom/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in ref.json (EXTENDED past the sim AOI by
# src/extend_ref.py) with src/grid.py, src/zone.py and src/fit_edges.py in frame L (src/frame.py); see NOTES.md.
#   L = local building grid: origin O = (160, 300) world, rotated +5.05 deg CCW (the OSM walls sit at 5.04-5.05).
#       x = Ox + u cos - v sin, y = Oy + u sin + v cos.
#       u runs ~east (toward Morewood Ave), v ~north (away from Fifth Ave; the temple front faces -v).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "rodef_shalom", "RODEF_SHALOM"
COLL = TOP + "_MASSING"

OX, OY, TH = 160.0, 300.0, 5.05
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def L(u, v):
    """frame L -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def ellipse(cu, cv, ru, rv, n=24):
    return [(cu + ru * math.cos(2 * math.pi * k / n), cv + rv * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---------------- measured lines (frame L) ----------------
# 1907 temple: square-ish sanctuary block (buff brick + cream terra cotta), walls from z>20 returns (p1/p99).
S_W, S_E, S_S, S_N = -4.20, 25.10, -18.80, 7.80
Z_S_ROOF = 22.40                       # gutter behind the E/W arched parapets: lidar ~22.3 at the shoulders
Z_S_PARAPET = 25.60                    # cornice/parapet crown, p90 25.6 in a 1.0-1.5 m band on S and N
PAR_W = 1.30
# Review (pass 3): the east and west wall tops are segmental arches, not flat: 22.9 at the shoulders (v -14.5 / +3.0),
# 25.6 at the crown (v ~ -5.75; R ~ 15.5), with corner piers to ~26.0 (lidar p50 binned along both wall lines,
# Google 3D, Street View from the SE).
S_ARCH = dict(a=-14.50, b=3.00, zs=22.90, zc=25.60)
PIER = 1.40
Z_PIER = 26.00
# Squared dome (green glazed tile on a Guastavino-type double vault): four curved faces rising from the gutter
# (inset 1.3) to a square crown base; profile measured along u (v -7..-4) and along v (u 8.5..11.5), 0.5 m bins.
CROWN = (3.40, 17.30, -12.30, 1.20)    # crown base square (step 31.6 -> 34.0 at these lines)
DOME_PROFILE = [(0.00, 22.40), (0.00, 24.30), (0.07, 25.50), (0.15, 26.50), (0.23, 27.70), (0.31, 28.50), (0.39, 29.20),
                (0.48, 29.70), (0.56, 30.10), (0.64, 30.50), (0.72, 31.00), (0.80, 31.20), (0.89, 31.40),
                (1.00, 31.60)]
# Crown: vertical drum 31.6 -> 34.0, then a low glazed cap 34.3 -> 36.7 (inset, z), finial 38.0 at (10.3, -5.55).
CROWN_CAP = [(0.0, 34.00), (0.6, 34.30), (1.1, 34.90), (1.6, 35.20), (2.6, 35.70), (3.6, 36.00), (4.6, 36.30),
             (5.6, 36.60), (6.4, 36.70)]
FINIAL = (rect(9.80, 10.80, -6.05, -5.05), 38.00)

# Front (Fifth Ave) pavilion with the great arched portal: u -1.1..22.3, v -27.8..-18.8 (fit p1/p99).
F_W, F_E, F_S = -1.10, 22.30, -27.80
Z_F_SIDE = 22.40                       # side bays p50 22.3
# Segmental barrel over the portal bay, running N-S: 22.4 at u 3.5/16.8, crown 24.3 at u 10.1 (v -26.2 .. -19.5).
F_BARREL = dict(a=3.5, b=16.8, zs=22.40, zc=24.30)
# Front attic (the arched frontispiece crown, v -27.8..-26.6): 22.9 shoulders, segmental top 25.6 at u 10.6.
F_ATTIC = dict(a=1.5, b=19.8, zs=22.90, zc=25.60, v0=F_S, v1=-26.60)

V = []


def add(name, ring, top, base="ground", mat="MAT_BuffBrick", roofmat="MAT_RoofMembraneDark", **kw):
    d = dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
             roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- temple
add("M_Sanctuary", rect(S_W, S_E, S_S, S_N), Z_S_ROOF)
# flat S and N parapet legs between the corner piers (N leg lidar 25.3, S 25.6)
add("M_SanctuaryParapetS", rect(S_W + PIER, S_E - PIER, S_S, S_S + PAR_W), Z_S_PARAPET, base=Z_S_ROOF - 0.05,
    mat="MAT_TerraCotta", roofmat="MAT_TerraCotta")
add("M_SanctuaryParapetN", rect(S_W + PIER, S_E - PIER, S_N - PAR_W, S_N), Z_S_PARAPET, base=Z_S_ROOF - 0.05,
    mat="MAT_TerraCotta", roofmat="MAT_TerraCotta")
# corner piers standing above the cornice
for _i, (_u0, _u1) in enumerate(((S_W, S_W + PIER), (S_E - PIER, S_E))):
    for _j, (_v0, _v1) in enumerate(((S_S, S_S + PIER), (S_N - PIER, S_N))):
        add(f"M_SanctuaryPier{'WE'[_i]}{'SN'[_j]}", rect(_u0, _u1, _v0, _v1), Z_PIER, base=Z_S_ROOF - 0.05,
            mat="MAT_TerraCotta", roofmat="MAT_TerraCotta")
# segmental arched E and W parapet slabs between the piers (along v)
for _nm, _a, _b in (("M_SanctuaryArchW", S_W, S_W + PAR_W), ("M_SanctuaryArchE", S_E - PAR_W, S_E)):
    V.append(dict(kind="arch", axis="v", name=_nm, u0=S_S + PIER, u1=S_N - PIER, v0=_a, v1=_b, base=Z_S_ROOF - 0.10,
                  mat="MAT_TerraCotta", **S_ARCH))
V.append(dict(kind="dome", name="M_Dome", outer=rect(S_W + PAR_W, S_E - PAR_W, S_S + PAR_W, S_N - PAR_W),
              inner=rect(*CROWN), profile=DOME_PROFILE, mat="MAT_GlazedTileGreen", footmat="MAT_TerraCotta"))
V.append(dict(kind="crown", name="M_DomeCrown", base=rect(*CROWN), z0=DOME_PROFILE[-1][1] - 0.1, cap=CROWN_CAP,
              mat="MAT_TerraCotta", capmat="MAT_SkylightGlass"))
add("M_DomeFinial", FINIAL[0], FINIAL[1], base=36.40, mat="MAT_TerraCotta", roofmat="MAT_TerraCotta")
add("M_Front", rect(F_W, F_E, F_S, S_S + 0.3), Z_F_SIDE, roofmat="MAT_RoofMembraneDark")
V.append(dict(kind="arch", name="M_FrontBarrel", u0=F_BARREL["a"], u1=F_BARREL["b"], v0=F_ATTIC["v1"] - 0.05,
              v1=S_S + 0.3, base=Z_F_SIDE - 0.1, mat="MAT_RoofMembraneDark", **F_BARREL))
V.append(dict(kind="arch", name="M_FrontAttic", u0=F_W, u1=F_E, base=Z_F_SIDE - 0.1, mat="MAT_TerraCotta",
              **F_ATTIC))

# ---- behind the sanctuary (organ / bimah block, chimney, stair tower), u -2..24.6, v 7.8..17.5
add("M_RearOrgan", rect(-2.00, 18.00, S_N - 0.2, 11.30), 22.35)               # p50 22.25-22.36
add("M_RearUpper", rect(2.00, 16.00, 11.30, 15.80), 22.50)                    # p50 22.46
add("M_Chimney", rect(1.95, 4.60, 11.20, 13.60), 30.30, mat="MAT_BuffBrick")  # stack p50 30.3
add("M_StairTower", rect(16.00, 18.30, 11.00, 13.60), 24.65)                  # p50 24.6
add("M_RearEast", [(18.00, S_N - 0.2), (24.60, S_N - 0.2), (24.60, 17.50), (15.50, 17.50), (15.50, 13.60),
                   (18.00, 13.60)], 19.60)                                    # p50 19.3, p75 20.2

# ---- 1938 school / Levy Hall block and the later infill (flat roofs, buff brick)
WEST = [(-27.26, 11.30), (2.00, 11.30), (2.00, 50.70), (-27.61, 50.70), (-27.57, 43.41), (-28.20, 43.41),
        (-28.27, 21.86), (-27.53, 21.85)]
add("M_WestWing", WEST, 13.40)                                                # p50 13.39
V.append(dict(kind="ring", name="M_WestParapet", poly=WEST, width=0.80, base=13.35, top=15.10,
              mat="MAT_BuffBrick"))                                           # edge band p50/p75 15.05-15.1
add("M_WestUpper", rect(-24.60, 2.80, 23.80, 37.70), 17.10, base=13.30)       # third storey, p50 17.11
add("M_WestStrip", rect(-28.27, -24.60, 21.90, 40.50), 16.05, base=13.30)     # west edge band, p50 15.99-16.1
add("M_Middle", [(-1.00, 11.30), (2.00, 11.30), (2.00, 15.80), (4.50, 15.80), (4.50, 20.50), (15.50, 20.50),
                 (15.50, 17.50), (28.00, 17.50), (28.00, 50.70), (1.30, 50.70), (1.30, 41.50), (-1.00, 41.50)], 15.30)                       # p50 15.1-15.4
add("M_Court", rect(4.50, 15.50, 15.80, 20.50), 12.20)                        # low court roof, p50 12.19
add("M_MidRaised", rect(8.30, 19.50, 39.50, 43.50), 18.55, base=15.20)        # p50 18.55
add("M_MidRidge", rect(19.50, 28.00, 18.50, 21.60), 18.20, base=15.20)        # raised strip, p90 18.2
add("M_Oval", ellipse(22.80, 48.75, 4.60, 5.25), 17.00, base=15.20)           # oval hall roof, p50 16.7
add("M_Neck", rect(18.40, 27.10, 50.70, 55.80), 13.50)

# ---- hall east of the sanctuary (glazed gable skylight) and the 1950s east wing toward Morewood Ave
add("M_HallLink", rect(24.60, 28.00, 6.20, 17.50), 15.20)                     # p50 15.23
add("M_Hall", rect(28.00, 39.15, 6.20, 35.50), 16.80)                         # p50 16.78
add("M_HallRidge", rect(28.00, 39.15, 16.80, 19.60), 18.50, base=16.70)       # p50 18.52
V.append(dict(kind="frustum", name="M_HallSkylight", mat="MAT_SkylightGlass", base=rect(30.20, 36.80, 19.60, 35.30),
              z0=16.75, top=rect(32.80, 34.20, 20.80, 34.10), z1=18.30))
add("M_HallN", rect(28.00, 39.15, 35.50, 41.00), 15.20)
add("M_HallTower", rect(33.00, 38.00, 35.50, 41.30), 17.10)
add("M_E1", rect(39.15, 43.00, 12.45, 34.50), 14.40)                          # p50 14.38
add("M_E1b", rect(39.15, 43.00, 34.50, 41.00), 12.10)                         # p50 12.07
add("M_EastWing", rect(43.00, 59.30, 12.45, 42.10), 14.80)                    # p50 14.79
add("M_North", rect(28.00, 53.80, 41.00, 51.00), 15.10)                       # p50 15.06
# Rooftop units (p90 grid, 0.7-1 m above the roof)
add("M_RTU_North1", rect(37.80, 41.80, 44.30, 49.20), 16.00, base=15.00, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_RTU_North2", rect(50.80, 52.80, 43.30, 49.00), 15.85, base=15.00, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_RTU_East", rect(66.00, 69.00, 35.80, 39.80), 12.90, base=11.90, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_EastWing2", rect(59.30, 64.20, 12.45, 42.10), 14.45)                   # p50 14.43
add("M_EastWing3", rect(64.20, 73.92, 17.50, 36.00), 12.85)                   # p50 12.83
# The 1.85 m step out to u 75.77 (v 18.4..36.0) is the Morewood Ave entrance portico (Street View 2023): a flat
# concrete entablature on eight square piers in front of the recessed wall at u 73.92. Only the slab is massing
# (its top is the lidar roof); the piers are facade work (facades.py).
add("M_EastPortico", [(73.92, 18.38), (75.76, 18.41), (75.77, 36.00), (73.92, 36.00)], 12.85, base=11.70,
    mat="MAT_TerraCotta", roofmat="MAT_RoofMembraneDark")
add("M_EastWing3N", [(64.20, 36.00), (75.77, 36.00), (75.77, 36.72), (74.29, 36.74), (74.01, 42.10),
                     (64.20, 42.10)], 11.95)                                  # p50 11.91
add("M_EastWing3S", rect(64.20, 74.10, 12.45, 17.50), 12.05)                  # p50 12.06

# ---- north chapel (green tile roofs) and its entrance bay on the parking lot
# Chapel walls to the cornice (13.45) and two shallow green-tile barrel vaults along v either side of the spine
# (Street View from the lot, Nov 2020: ribbed green vaults rising just over the cornice). Crown 14.55, so the
# mean over each vault is ~14.1 = the lidar p50 14.07.
add("M_Chapel", rect(12.75, 32.60, 55.80, 67.30), 13.45, roofmat="MAT_RoofMembraneDark")
for _nm, _a, _b in (("M_ChapelVaultW", 12.75, 19.80), ("M_ChapelVaultE", 26.00, 32.60)):
    V.append(dict(kind="arch", name=_nm, u0=_a, u1=_b, v0=55.80, v1=67.30, a=_a, b=_b, zs=13.40, zc=14.55,
                  base=13.35, mat="MAT_GlazedTileGreen"))
add("M_ChapelRidge", rect(19.80, 26.00, 53.50, 67.30), 14.90, base=13.40, roofmat="MAT_GlazedTileGreen")
add("M_ChapelPorch", rect(18.00, 28.20, 67.30, 69.30), 13.00, roofmat="MAT_GlazedTileGreen")  # p50 13.15
# Flat entrance canopy over the drop-off on the parking-lot side: class-1 returns flat at 9.1-9.6 over u 18.5..25.5,
# v 69.3..72.3 (0.5 m p90 grid), ~4 m above the lot; outside the OSM outline. Floating slab, posts are facade work.
add("M_ChapelCanopy", rect(18.50, 25.50, 69.30, 72.30), 9.35, base=8.85, mat="MAT_TerraCotta", roofmat="MAT_RoofMembraneDark")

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
    "MAT_BuffBrick": ((0.80, 0.72, 0.56, 1), 0.85, 0.0),         # shared name: cream/yellow brick (Google 3D)
    "MAT_TerraCotta": ((0.86, 0.82, 0.70, 1), 0.6, 0.0),          # shared name: glazed ivory terra cotta trim
    "MAT_GlazedTileGreen": ((0.20, 0.42, 0.30, 1), 0.45, 0.0),    # green glazed tile of the dome and chapel roofs
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.85, 0.0),   # shared name: dark flat roofs
    "MAT_SkylightGlass": ((0.45, 0.55, 0.55, 1), 0.15, 0.3),      # shared name: dome crown + hall skylight
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),          # shared name: rooftop units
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




def zprof(prof, t):
    for (t0, z0), (t1, z1) in zip(prof, prof[1:]):
        if t <= t1:
            return z0 + (z1 - z0) * (t - t0) / (t1 - t0)
    return prof[-1][1]


def build_loft(name, rings, mats_band, mat_bottom, mat_top):
    """closed solid through concentric 4-vertex rings [(ring_uv, z), ...] (outer first): bottom = first ring,
    top cap = last ring; mats_band[i] is the material of the band between ring i and i+1"""
    verts, faces, fm = [], [], []
    for ring, z in rings:
        verts += [(*L(u, v), z) for u, v in ccw(ring)]
    faces.append((3, 2, 1, 0)); fm.append(mat_bottom)
    for k in range(len(rings) - 1):
        a, b = 4 * k, 4 * (k + 1)
        for i in range(4):
            j = (i + 1) % 4
            faces.append((a + i, a + j, b + j, b + i)); fm.append(mats_band[k])
    n = 4 * (len(rings) - 1)
    faces.append((n, n + 1, n + 2, n + 3)); fm.append(mat_top)
    return make_object(name, verts, faces, fm, rings[0][1], max(z for _, z in rings))


def lerp_rect(a, b, t):
    return [(pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t) for pa, pb in zip(ccw(a), ccw(b))]


def build_dome(vol):
    """squared dome: rings interpolated from `outer` to `inner` with z from `profile` (t, z)"""
    ts = [t for t, _ in vol["profile"]]
    rings = [(lerp_rect(vol["outer"], vol["inner"], t), z) for t, z in vol["profile"]]
    rings[0] = (rings[0][0], rings[0][1] - 0.1)
    bands = [vol["mat"]] * (len(rings) - 1)
    if vol.get("footmat") and ts[0] == ts[1]:      # vertical foot band behind the arched parapets
        bands[0] = vol["footmat"]
    return build_loft(vol["name"], rings, bands, vol["mat"], vol["mat"])


def inset_rect(r, d):
    us = [p[0] for p in r]; vs = [p[1] for p in r]
    return rect(min(us) + d, max(us) - d, min(vs) + d, max(vs) - d)


def build_crown(vol):
    """vertical drum from z0 up to the cap's first ring, then the cap rings (inset, z)"""
    rings = [(vol["base"], vol["z0"])] + [(inset_rect(vol["base"], d), z) for d, z in vol["cap"]]
    bands = [vol["mat"]] + [vol["capmat"]] * (len(rings) - 2)
    return build_loft(vol["name"], rings, bands, vol["mat"], vol["capmat"])


def build_arch(vol):
    """wall slab u0..u1 x v0..v1 from `base` up to a segmental top: z = zs outside [a, b], rising to zc at the
    middle on a circular segment"""
    a, b, zs, zc = vol["a"], vol["b"], vol["zs"], vol["zc"]
    h = (zc - zs); w = (b - a) / 2; m = (a + b) / 2
    R = (w * w + h * h) / (2 * h)
    us = sorted(set([vol["u0"], vol["u1"]] + [a + (b - a) * k / 16 for k in range(17)]))
    us = [u for u in us if vol["u0"] <= u <= vol["u1"]]

    def ztop(u):
        if u <= a or u >= b:
            return zs
        return zs + (math.sqrt(max(R * R - (u - m) ** 2, 0)) - (R - h))
    prof = [(vol["u0"], vol["base"]), (vol["u1"], vol["base"])] + [(u, ztop(u)) for u in reversed(us)]
    n = len(prof)
    v0, v1 = vol["v0"], vol["v1"]
    P = (lambda s_, w_: L(w_, s_)) if vol.get("axis", "u") == "v" else L   # axis v: profile along v, slab across u
    verts = [(*P(u, v0), z) for u, z in prof] + [(*P(u, v1), z) for u, z in prof]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    fm = [vol["mat"], vol["mat"]]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j)); fm.append(vol["mat"])
    return make_object(vol["name"], verts, faces, fm, vol["base"], zc)


def build_frustum_any(vol):
    return build_frustum(vol)


built = []
for vol in V:
    ob = {"prism": build_prism, "slope": build_slope, "frustum": build_frustum, "ring": build_ring,
          "hip": build_hip, "dome": build_dome, "crown": build_crown, "arch": build_arch}[vol["kind"]](vol)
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
