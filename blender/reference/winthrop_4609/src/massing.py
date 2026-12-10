# 4609 Winthrop St. (CMU, map code GL; OSM way/44156183) massing for CMU Sim.
# Re-runnable; rebuilds WINTHROP_4609 > WINTHROP_4609_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/winthrop_4609.blend \
#       --python blender/reference/winthrop_4609/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/winthrop_4609/ref.json with
# src/ugrid.py (max/n grids), src/edges.py (outermost roof returns per strip) and src/fit.py (roof planes); TH = 4.96.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +4.96 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs east along Winthrop St (larger u = toward Zebina Way),
#       v runs north (larger v = toward the Henry St lot). Every OSM edge is axis-aligned in G.
# Building: a two-storey, flat-roofed block on the NW corner of Winthrop St and Zebina Way. White-painted brick
# ground storey, light grey metal-panel upper storey; recessed entrance on Winthrop St. Two roof levels: the south
# block (Winthrop front, full width) at 10.55 and the north block (west two thirds) 0.65 m higher at 11.2.
# A one-storey dark grey metal-clad annex with a roof falling east sits in the NE corner on Zebina Way; north of it
# (u > -229, v > 132.35) the OSM outline is open ground (no returns above the 1.5 m threshold; Street View 2020).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "winthrop_4609", "WINTHROP_4609", "WINTHROP_4609_MASSING"

TH = 4.96
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls = outermost roof-level returns (edges.py, 1 m strips; the roof has no parapet, so the edge returns are the
# wall/fascia line):
#   W (alley side, toward the S Craig St shops) u -241.15 (strip minima -240.95..-241.29, v 121.5-133.5)
#   S (Winthrop St) v 121.60 (strip minima 121.46..121.81 except two tree strips at u -236..-235)
#   E of the south block (Zebina Way) u -222.60 (strip maxima -222.53..-222.74)
#   E of the north block u -229.05 (strip maxima -228.95..-229.13)
#   N (Henry St lot side) v 137.50 (strip maxima 137.30..137.54)
#   Step between the roof levels v 128.25 (S-roof maxima 127.9-128.3, N-roof minima 128.2-128.5)
#   OSM (u -240.40..-223.58, v 121.65..138.40) is ~0.75 m short on the W, ~1 m short on the E and 0.9 m long on the N.
WW, WS, WE_S, WE_N, WN, STEP = -241.15, 121.60, -222.60, -229.05, 137.50, 128.25

# Roof planes (fit.py, iterative least squares, |r| median 0.017 m on both):
#   south block z = 10.551 (flat; 749 points, p5..p95 10.50..10.60)
#   north block z = 11.203 - 0.0113 (v - 132.80) (852 points): 11.26 at the step, 11.15 at the N wall.
ROOF_S = 10.55


def roof_n(u, v):
    return 11.203 - 0.0113 * (v - 132.80)


# NE annex (one storey, dark grey metal cladding on Zebina Way; ugrid.py 0.25 m, edges.py):
#   E face u -223.70 (maxima -223.45..-224.0, 1.1 m behind the south block's E face), N face v 132.35 (maxima
#   132.16..132.42). Roof: a flat strip v 128.25..129.55 at 10.45 (fit.py, 54 pts, |r| med 0.03) along the step,
#   then west part flat 10.45 to u -226.60, falling to 8.70 at u -224.60 and flat 8.70 to the E face (rows v 130-132:
#   10.4-10.5 at u <= -226.75, 9.2-9.6 at u -225.25, 8.6-8.8 at u >= -224.5). NW of the annex a low projection
#   u -229.05..-226.60, v 131.30..132.35 with returns at 7.6-7.8 (entry canopy / vestibule roof on the N side).
ANNEX = dict(e=-223.70, n=132.35, strip_n=129.55, flat_z=10.45, knee0=-226.60, knee1=-224.60, low_z=8.70)
ANNEX_LOW = dict(u0=WE_N, u1=-226.60, v0=131.30, v1=132.35, top=7.75)

# Rooftop equipment (points > 0.2 m above the roof planes, clustered on a 0.5 m grid):
#   RTU on the south roof against the step: 56 returns over u -232.33..-228.69, v 125.63..128.04, p50 11.45, max 11.64.
#   Exhaust stack on the north roof: 3 returns at 13.69-13.73 over u -231.07..-230.73, v 130.36..130.57.
#   Fan / vent box on the north roof: 6 returns over u -232.92..-232.18, v 129.20..130.63, p50 11.75, max 12.09.
RTU = dict(u0=-232.35, u1=-228.70, v0=125.60, v1=128.25, top=11.50)
STACK = dict(u=-230.90, v=130.47, r=0.20, top=13.70)
FAN = dict(u0=-232.95, u1=-232.15, v0=129.20, v1=130.65, top=11.85)

# Not modelled here (lidar-checked; for the facade / landscape passes): the large tree west/north-west of the building
# (crown 10-12 at u -246..-241, v 133-141; it overhangs the NW corner), the street tree on Winthrop St in front of
# the west half (crown 8-10.6 at u -237..-233, v 118.8..121), a 2.5-3 m object north of the N wall
# (u -238..-236.5, v 137.5..139, z 8.3-8.7), a straight line of returns at v 139.5, z 7.6-7.8 (overhead cable or a
# fence/shed edge in the Henry St lot), and the sheds further north (v > 140).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def ground_min(pts_g, buf=1.0):
    us = [p[0] for p in pts_g]
    vs = [p[1] for p in pts_g]
    best = None
    u = min(us) - buf
    while u <= max(us) + buf:
        v = min(vs) - buf
        while v <= max(vs) + buf:
            x, y = G(u, v)
            i, j = int(round((x - X0) / C)), int(round((y - Y0) / C))
            if 0 <= i < NX and 0 <= j < NY:
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
            v += 0.5
        u += 0.5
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
    "MAT_PaintedMasonry": ((0.80, 0.80, 0.77, 1), 0.85, 0.0),   # ground storey: white-painted brick (Street View 2024)
    "MAT_AluminiumPanel": ((0.70, 0.71, 0.71, 1), 0.45, 0.4),   # upper storey: light grey metal panels
    "MAT_RoofMembraneDark": ((0.20, 0.20, 0.21, 1), 0.9, 0.0),  # flat roofs: dark membrane (Google top-down)
    "MAT_MetalPanelDark": ((0.30, 0.31, 0.32, 1), 0.5, 0.4),    # NE annex: dark grey metal cladding (Street View)
    "MAT_MetalGrey": ((0.55, 0.56, 0.57, 1), 0.5, 0.6),         # RTU, fan, stack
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


def add_block(name, poly, z0, ztop, mats, top_mat=0, side_mat=0, bottom_mat=0):
    """Vertical prism over a G-frame polygon (any winding, may be concave) from z0 up to ztop(u, v) (or a constant)."""
    zt = ztop if callable(ztop) else (lambda u, v, _z=ztop: _z)
    n = len(poly)
    verts = [(*G(u, v), z0) for u, v in poly] + [(*G(u, v), zt(u, v)) for u, v in poly]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [bottom_mat, top_mat]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(side_mat)
    return add_mesh(name, verts, faces, mats, fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


WALL = ["MAT_PaintedMasonry", "MAT_RoofMembraneDark"]
z_ground = ground_min(rect(WW, WE_S, WS, WN)) - 0.4

# ---- south block: full width on Winthrop St, flat roof 10.55 ----
# Facade pass: the ground storey has the entrance recess cut in (Street View Nov 2024, pano 40.44588,-79.94831
# head-on; NOTES.md "Facades"): u -231.55..-227.87, 1.40 m deep (back wall v 123.00), under the metal panel band
# whose underside (the recess soffit) is at 7.28. The band block above keeps the full lidar outline.
REC = dict(u0=-231.55, u1=-227.87, v1=123.00, soffit=7.28)
low = [(WW, WS), (REC["u0"], WS), (REC["u0"], REC["v1"]), (REC["u1"], REC["v1"]), (REC["u1"], WS), (WE_S, WS),
       (WE_S, STEP), (WW, STEP)]
add_block("M_SouthBlock_Low", low, z_ground, REC["soffit"], WALL, top_mat=1)
add_block("M_SouthBlock", rect(WW, WE_S, WS, STEP), REC["soffit"], ROOF_S, WALL, top_mat=1)
# ---- north block: west part, roof 11.26 -> 11.15 falling north; starts 0.1 m inside the south block ----
add_block("M_NorthBlock", rect(WW, WE_N, STEP - 0.10, WN), z_ground, roof_n, WALL, top_mat=1)

# ---- NE annex (dark metal cladding): strip along the step, flat west part, falling east part ----
A = ANNEX
AM = ["MAT_MetalPanelDark", "MAT_RoofMembraneDark"]
add_block("M_Annex_Strip", rect(WE_N - 0.05, A["e"], STEP - 0.10, A["strip_n"]), z_ground, A["flat_z"], AM, top_mat=1)


def annex_roof(u, v):
    if u <= A["knee0"]:
        return A["flat_z"]
    if u >= A["knee1"]:
        return A["low_z"]
    t = (u - A["knee0"]) / (A["knee1"] - A["knee0"])
    return A["flat_z"] + t * (A["low_z"] - A["flat_z"])


# three closed prisms with planar tops: flat west part, the falling middle, flat low east part
v0a = A["strip_n"] - 0.05
add_block("M_Annex_W", rect(WE_N - 0.05, A["knee0"], v0a, ANNEX_LOW["v0"]), z_ground, A["flat_z"], AM, top_mat=1)
add_block("M_Annex_Slope", rect(A["knee0"] - 0.02, A["knee1"], v0a, A["n"]), z_ground, annex_roof, AM, top_mat=1)
add_block("M_Annex_E", rect(A["knee1"] - 0.02, A["e"], v0a, A["n"]), z_ground, A["low_z"], AM, top_mat=1)
L = ANNEX_LOW
add_block("M_Annex_LowNW", rect(WE_N - 0.05, L["u1"] + 0.05, L["v0"] - 0.05, L["v1"]), z_ground, L["top"], AM,
          top_mat=1)

# ---- rooftop equipment ----
R = RTU
add_block("M_RTU", rect(R["u0"], R["u1"], R["v0"], R["v1"]), ROOF_S - 0.10, R["top"], ["MAT_MetalGrey"])
F = FAN
add_block("M_RoofFan", rect(F["u0"], F["u1"], F["v0"], F["v1"]), roof_n(F["u0"], F["v0"]) - 0.10, F["top"],
          ["MAT_MetalGrey"])
S_ = STACK
ring = [(S_["u"] + S_["r"] * math.cos(2 * math.pi * k / 8), S_["v"] + S_["r"] * math.sin(2 * math.pi * k / 8))
        for k in range(8)]
add_block("M_ExhaustStack", ring, roof_n(S_["u"], S_["v"]) - 0.10, S_["top"], ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
