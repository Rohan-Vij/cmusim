# 4615 Forbes Avenue (OSM way/44157444) massing for CMU Sim. CMU building (former GATF building, CMU map code FRB;
# OSM still names it CTTEC). Re-runnable; rebuilds FORBES_4615 > FORBES_4615_MASSING, runs the lidar check, saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_4615.blend \
#       --python blender/reference/forbes_4615/src/massing.py
# Every plan number is measured from the USGS 3DEP 2024 lidar points in blender/reference/forbes_4615/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G; hmap.py / rtu.py / dem.py print the maps quoted below;
# NOTES.md has the tables). Heights are absolute Z (NAVD88 - 272).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local grid: origin O = (-212.136, -45.869) (the OSM SW corner), rotated TH = 1.87 deg (the OSM walls; the
#       lidar roof edges show no different trend): u = dx cos + dy sin (+u = east, along Forbes Ave),
#       v = -dx sin + dy cos (+v = north, away from Forbes Ave). The FRONT (Forbes Ave) is the SOUTH side, v = 0.
#   The OSM outline (u 0..33.79, v 0..31.09) sits 2.4 m east of the lidar roof (u -2.45..31.02): not used.
# Building: a 1960s modernist two-level box. A cantilevered upper storey wrapped on all four sides in deep, tapered
# white precast-concrete fins between a bottom ledge band and a top cornice band, over a recessed, mostly glazed
# ground floor on white columns, standing on a podium terrace (~2.6 m above the Forbes Ave sidewalk at the centre)
# with brick retaining walls, planters, white railings and a wide central stair. Flat roof with rooftop units; two
# full-height solid towers project 1.4 m from the rear (north, Flossie Way) wall.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "forbes_4615", "FORBES_4615", "FORBES_4615_MASSING"

OX, OY, TH = -212.136, -45.869, 1.87
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ---------------- measured lines (grid G, absolute Z) ----------------
# Upper box outer face (fin faces / ledge and cornice bands). Roof-return density half-points (prof in NOTES.md):
#   W u -2.45, E u 31.02, S v -0.12, N v 31.12 (no rotation trend over 5 m bands beyond +-0.15 m).
BOX = (-2.45, 31.02, -0.12, 31.30)
# Export pass (REVIEW 5): N face moved 31.12 -> 31.30: roof returns reach v 31.4-31.66 and the rear ledge-band
#   returns 31.3-31.6, while the S edge overshoots its face by only 0.1-0.2.
ROOF_Z = 12.47        # roof field: 19,130 returns 12.2-12.9, p25/50/75 12.44/12.46/12.48
COPING_Z = 12.60      # edge rows read 0.1-0.25 m above the field (fine map, rows v 30.5-31.0, -0.5..0)
COPING_W = 0.35
CORNICE_BOT = 12.00   # top band (fin heads flare into it); Street View: about 1/8 of the box height
LEDGE_TOP = 8.95      # bottom band: wall-return clusters at 8.50-9.00 on all four faces (S 224 / N 118 / W 60 / E 58)
SOFFIT_Z = 8.45       # lowest returns of that band (8.25-8.50)
CORE_IN = 0.90        # window wall behind the fins (Street View: fins about as deep as a window is wide); +-0.3 m

# Rear towers (north wall): roof-level returns reach v 32.4-32.8 at u 0.5..3.9 and u 24.2..27.5 (0.5 m bins),
#   tops 12.55-12.75 (fine map row v 32.0). Google 3D: plain solid blocks, full height, at both ends of the rear.
TOWERS = ((0.50, 3.90), (24.20, 27.50))
TOWER_N = 32.55
TOWER_TOP = 12.65

# Ground floor (under the cantilever): the lidar cannot see under the box; set from Street View (Nov 2024):
#   front glass about 2.7 m behind the fin face (the entry doors stand at the top of the stair landing), east wall
#   (glass at the south end, then brick) behind a ~3.5 m terrace walk, west side 1.5 m in, rear flush.
GF = (-0.95, 29.00, 2.60, BOX[3])
GF_Z = 5.18           # podium / terrace level: flat returns at 5.16-5.20 along the whole E side (u 29.5..32.5,
                      # 300+ returns) and W side (u -3.5..-1, v 0..19), seen obliquely under the box edge

# Podium: terrace slab at GF_Z wrapping S, E, W under the overhang (brick base walls, white railings: facade pass).
PODIUM = (-3.50, 32.00, -0.12, BOX[3])     # E edge 32.00 (REVIEW 4: the 5.69-5.83 parapet line at u 31..32,
                                           # returns fall off past u 32)
# Front lower tier (planters / brick walls) in front of the box face: returns 4.2-4.5 at v -1.6..-0.3 (u 7-10,
#   18-21), 4.5-5.2 at u -3..3 (walls + railings), 4.0-4.4 out to v -3.0 at u 26-31 (shrub planters).
#   The east planter is lower (wall top 4.10; the 4.0-4.4 returns over it are its shrubs, Street View heading 315).
# Export pass (REVIEW 1, 2): the front is split (0.5 m bins of returns below 8 m, src/_pts.npy):
#   u -3.5..3.5   west terrace at GF_Z out to v -1.6 (returns 5.1-5.3, parapet line 5.6-5.8 at v -1.5..-1.0);
#   u 3.5..7.0    WEST RECESS: no returns above ~4.3 from v -2.0 to 2.5 -> sunken court at sidewalk grade in front of
#                 a lower (sidewalk-level) storey (Street View head-on: glazed lower storey under a white parapet);
#   u 7.0..8.58   cheek terrace (4.97-5.15) behind the 4.4 brick block;
#   u 8.58..20.83 ENTRY LANDING: one flat surface at 4.45-4.65 (about 60 bins) from v ~0.3 back to the glass at v 2.6,
#                 the two outer mullions of the lowered glass bay (lidar edge u 8.5 / 20.5);
#   u 20.83..21.5 cheek terrace (4.9-5.0) behind the 4.4 brick block;
#   u 21.5..25.0  EAST RECESS: no returns above ~4.3 (Street View: dark sunken doorway with brick side walls);
#   u 25.0..32.0  east terrace at GF_Z, shrub planter (4.10) out to v -3.0.
LAND_Z = 4.55
LAND_U = (8.58, 20.83)
LAND_V1 = 6.00        # lowered lobby floor depth behind the glass (interior; not seen)
RECESSES = ((3.50, 7.00), (21.50, 25.00))
RECESS_V0, RECESS_V1 = -1.60, 2.60
TIERS = ((7.00, LAND_U[0], -1.60, -0.07, 4.40), (LAND_U[0], 10.00, -1.60, None, 4.40),
         (18.50, LAND_U[1], -1.60, None, 4.40), (LAND_U[1], 21.50, -1.60, -0.07, 4.40),
         (25.00, 32.00, -3.00, -0.07, 4.10))      # (u0, u1, v front, v back (None: the landing front), top)
# Central stair: u 10.0..18.5; 13 risers of 0.150 / treads 0.306 from the sidewalk (2.60) at v -3.4 up to the landing
#   (4.55) at v 0.27; the top tread (0.27..0.58) is the landing's front edge. (The massing pass read the 4.4-4.5 front
#   edge of the landing as mid-flight and ran 17 risers to 5.18.)
STAIR = (10.00, 18.50, -3.40, 0.58)
STAIR_N = 13
SIDEWALK_Z = 2.60     # DEM at the stair foot (2.55-2.66)

# Rooftop items (rtu.py clusters + 0.5 m fine map), boxes (u0, u1, v0, v1, top Z):
RTUS = {
    "M_RTU_AHU": (6.50, 11.50, 10.30, 12.00, 15.20),     # tall air handler: 26-28 dm above the roof
    "M_RTU_B": (5.50, 8.00, 12.50, 14.50, 13.90),
    "M_RTU_C": (10.50, 16.00, 14.50, 16.50, 14.10),
    "M_RTU_D": (13.50, 16.50, 17.00, 19.50, 14.10),
    "M_RTU_E": (15.50, 18.50, 11.00, 15.50, 13.25),      # low unit / curb (+0.8); lidar 13.2 from v 11.0 (REVIEW 6)
    "M_RTU_I": (9.00, 10.00, 8.50, 9.50, 13.75),         # small unit (REVIEW 6: worst cells (-203,-37), (-202,-37))
    "M_RTU_Duct": (18.50, 19.00, 13.00, 15.00, 13.25),   # duct between E and F (lidar 13.07-13.3)
    "M_RTU_F": (19.00, 21.00, 13.00, 16.00, 13.90),
    "M_RTU_G": (17.50, 20.50, 22.50, 24.00, 14.20),
    "M_RTU_H": (7.50, 9.00, 19.50, 21.00, 13.75),
    "M_Skylight": (12.00, 16.50, 3.00, 6.00, 12.88),     # flat hatch/skylight near the front (Google 3D: a box)
}
STACK = (14.00, 14.50, 15.00, 16.00, 14.85)               # exhaust stack on unit C (+2.3-2.4)

# Not modelled (NOTES.md): the trees along the east side (crowns 5-10 m, u 31.5..36) and on Forbes Ave, the
# Chipotle building west of Zebina Way (u -12..-6; NOT CMU, never hidden or modelled), the rear canopy and the low
# roof-curb outline (Google 3D only, < 0.1 m in the lidar), small ducts (+0.3-0.5 m).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


def rect_ground(u0, u1, v0, v1, off=1.0):
    out = []
    for k in range(21):
        t = k / 20
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * t), (u1 + off, v0 + (v1 - v0) * t),
                       (u0 + (u1 - u0) * t, v0 - off), (u0 + (u1 - u0) * t, v1 + off)):
            out.append(dem_at(*G(u, v)))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the podium (ground 2.13-5.2: the site falls ~3 m
# from the NW (Flossie Way / Zebina Way) to the SE (Forbes Ave by TCS Hall)).
_g = rect_ground(PODIUM[0], PODIUM[1], -3.4, PODIUM[3])
Z_GROUND_MIN = min(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)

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
    "MAT_PrecastWhite": ((0.80, 0.79, 0.75, 1), 0.85, 0.0),  # fins, ledge, cornice, columns: white precast
    "MAT_Glass": ((0.10, 0.13, 0.15, 1), 0.08, 0.3),          # window walls (massing stand-in for the facade pass)
    "MAT_RoofMembrane": ((0.18, 0.18, 0.18, 1), 0.9, 0.0),    # dark flat roof
    "MAT_Brick": ((0.36, 0.20, 0.15, 1), 0.9, 0.0),           # podium walls, east ground-floor wall, planters
    "MAT_Concrete": ((0.62, 0.61, 0.58, 1), 0.9, 0.0),        # terrace paving, stair treads
    "MAT_RooftopMetal": ((0.66, 0.67, 0.66, 1), 0.6, 0.4),    # rooftop units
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


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0, bot_mat=None):
    bm = bmesh.new()
    lo = [bm.verts.new((*G(u, v), z0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    hi = [bm.verts.new((*G(u, v), z1)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    f = bm.faces.new(lo[::-1]); f.material_index = side_mat if bot_mat is None else bot_mat
    f = bm.faces.new(hi); f.material_index = top_mat
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]]); f.material_index = side_mat
    return finish(name, bm, mats)


def ring(name, outer, inner, z0, z1, mats, mat=0):
    """Closed rectangular frame (outer rect minus inner rect), z0..z1."""
    u0, u1, v0, v1 = outer
    a0, a1, b0, b1 = inner
    bm = bmesh.new()
    O = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    I = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    ol = [bm.verts.new((*G(*p), z0)) for p in O]
    oh = [bm.verts.new((*G(*p), z1)) for p in O]
    il = [bm.verts.new((*G(*p), z0)) for p in I]
    ih = [bm.verts.new((*G(*p), z1)) for p in I]
    for i in range(4):
        j = (i + 1) % 4
        for vs in ([ol[i], ol[j], oh[j], oh[i]], [ih[i], ih[j], il[j], il[i]],
                   [oh[i], oh[j], ih[j], ih[i]], [il[i], il[j], ol[j], ol[i]]):
            f = bm.faces.new(vs); f.material_index = mat
    return finish(name, bm, mats)


def prism_u(name, u0, u1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: polygon prof [(v, z), ...] extruded along u from u0 to u1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u0, v), z)) for v, z in prof]
    b = [bm.verts.new((*G(u1, v), z)) for v, z in prof]
    f = bm.faces.new(a); f.material_index = cap_mat
    f = bm.faces.new(b[::-1]); f.material_index = cap_mat
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


bu0, bu1, bv0, bv1 = BOX
core = (bu0 + CORE_IN, bu1 - CORE_IN, bv0 + CORE_IN, bv1 - CORE_IN)

# ---- upper storey: window-wall core, bottom ledge band, top cornice band + roof slab, coping ----
box("M_Upper_Core", *core, LEDGE_TOP - 0.05, CORNICE_BOT + 0.05, ["MAT_Glass"])
box("M_Upper_Ledge", *BOX, SOFFIT_Z, LEDGE_TOP, ["MAT_PrecastWhite"])
box("M_Upper_Cornice", *BOX, CORNICE_BOT, ROOF_Z, ["MAT_PrecastWhite", "MAT_RoofMembrane"], top_mat=1)
ring("M_Roof_Coping", BOX, (bu0 + COPING_W, bu1 - COPING_W, bv0 + COPING_W, bv1 - COPING_W),
     ROOF_Z - 0.05, COPING_Z, ["MAT_PrecastWhite"])

# ---- rear towers (solid, full height, from grade) ----
for k, (t0, t1) in enumerate(TOWERS):
    zg = min(dem_at(*G(t0, TOWER_N + 0.5)), dem_at(*G(t1, TOWER_N + 0.5))) - 0.3
    box(f"M_Tower_N{k + 1}", t0, t1, bv1 - 0.30, TOWER_N, zg, TOWER_TOP, ["MAT_PrecastWhite"])

# ---- ground floor (recessed, under the cantilever); the entry bay's floor is the lowered landing ----
box("M_GroundFloor", *GF, GF_Z - 0.05, SOFFIT_Z + 0.05, ["MAT_Glass"])
box("M_GroundFloor_Lobby", LAND_U[0], LAND_U[1], GF[2], LAND_V1, LAND_Z - 0.05, GF_Z + 0.05, ["MAT_Glass"])

# ---- podium: terrace slabs at GF_Z, the lowered entry landing, the two sunken recesses ----
pu0, pu1, pv0, pv1 = PODIUM
su0, su1, sv0, sv1 = STAIR
(ru0w, ru1w), (ru0e, ru1e) = RECESSES
PB = ["MAT_Brick", "MAT_Concrete"]
box("M_Podium_W", pu0, LAND_U[0], RECESS_V1, pv1, Z_BASE, GF_Z, PB, top_mat=1)        # behind the glass line
box("M_Podium_W_Front", pu0, ru0w, RECESS_V0, RECESS_V1, Z_BASE, GF_Z, PB, top_mat=1)  # west terrace (to v -1.6)
box("M_Podium_W_Cheek", ru1w, LAND_U[0], pv0, RECESS_V1, Z_BASE, GF_Z, PB, top_mat=1)
box("M_Podium_E", LAND_U[1], pu1, RECESS_V1, pv1, Z_BASE, GF_Z, PB, top_mat=1)
box("M_Podium_E_Cheek", LAND_U[1], ru0e, pv0, RECESS_V1, Z_BASE, GF_Z, PB, top_mat=1)
box("M_Podium_E_Front", ru1e, pu1, pv0, RECESS_V1, Z_BASE, GF_Z, PB, top_mat=1)
box("M_Podium_C", LAND_U[0], LAND_U[1], LAND_V1, pv1, Z_BASE, GF_Z, PB, top_mat=1)      # interior, behind the lobby
box("M_Landing", LAND_U[0], LAND_U[1], sv1, LAND_V1, Z_BASE, LAND_Z, PB, top_mat=1)    # entry landing at 4.55
# sunken recesses: courts at sidewalk grade (front edge DEM), brick-sided by the neighbouring blocks
RECESS_Z = {}
for k, (r0, r1) in enumerate(RECESSES):
    zf = round(dem_at(*G((r0 + r1) / 2, RECESS_V0 - 0.5)), 2)
    RECESS_Z[k] = zf
    box(f"M_Recess_{'WE'[k]}", r0, r1, RECESS_V0, RECESS_V1, Z_BASE, zf, PB, top_mat=1)

# ---- front lower tier (planters / brick walls) ----
for k, (t0, t1, tv, tb, tz) in enumerate(TIERS):
    box(f"M_FrontTier_{k + 1}", t0, t1, tv, sv1 if tb is None else tb, Z_BASE, tz, PB, top_mat=1)

# ---- central stair: stepped prism along v, extruded across its width ----
rise = (LAND_Z - SIDEWALK_Z) / STAIR_N
tread = (sv1 - sv0) / STAIR_N
prof = [(sv1, Z_BASE), (sv0, Z_BASE), (sv0, SIDEWALK_Z)]
for k in range(STAIR_N):
    z = SIDEWALK_Z + (k + 1) * rise
    prof += [(sv0 + k * tread, z), (sv0 + (k + 1) * tread, z)]
# polygon order (v, z): back-bottom, front-bottom, foot, then up the steps to the landing at sv1
prism_u("M_Stair", su0, su1, prof, ["MAT_Concrete"])

# ---- rooftop units ----
for n, (a0, a1, b0, b1, zt) in RTUS.items():
    box(n, a0, a1, b0, b1, ROOF_Z - 0.05, zt, ["MAT_RooftopMetal"])
box("M_RTU_Stack", *STACK[:4], ROOF_Z, STACK[4], ["MAT_RooftopMetal"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("RECESS_Z", RECESS_Z, "RISE", round(rise, 3), "TREAD", round(tread, 3))
print("BOX", BOX, "Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
