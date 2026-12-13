# PNC Bank, 4600 Fifth Avenue (OSM way/34264357, amenity=bank, NOT CMU) massing for CMU Sim.
# Re-runnable; rebuilds FIFTH_4600_PNC > FIFTH_4600_PNC_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_4600_pnc.blend \
#       --python blender/reference/fifth_4600_pnc/src/massing.py
# Roof numbers are measured from the USGS 3DEP 2024 lidar points in ref.json (src/prof.py -> _pts.npy). Everything under
# the roof (girders, columns, the glass banking hall) is scaled off Street View (Sep 2026 / Nov-Dec 2024) because the
# lidar cannot see under the slab; NOTES.md lists the evidence and the uncertainty.
#
# Frame: grid G, origin O = (-279.23, 160.42) (the OSM SW corner), rotated TH = 5.5 deg.
#   u = dx cos + dy sin (+u = east, toward Fairfax Apartments); v = -dx sin + dy cos (+v = north, toward Fifth Ave).
#   West face (u = 1.55) fronts S Craig St, north face (v = 43.85) Fifth Ave, south face (v = -1.35) Henry St.
#   Heights are absolute Z (NAVD88 - 272).
#
# The building: a late-modernist concrete pavilion. One long-span flat roof, 23.3 m x 45.2 m, carried by two deep
#   post-tensioned edge girders (W and E, full length, anchor plates on their end faces) on four columns. Transverse ribs
#   bear on the girders (the pier/void band above the girder on the long elevations) and the slab caps them at 13.77.
#   Under the north 60 % a glass-walled banking hall stands set back from the roof edge; the south part is an open
#   parking undercroft entered from Henry St. A small penthouse and a sunken mechanical well sit at mid-roof.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "fifth_4600_pnc", "FIFTH_4600_PNC", "FIFTH_4600_PNC_MASSING"

OX, OY, TH = -279.23, 160.42, math.radians(5.5)
_c, _s = math.cos(TH), math.sin(TH)


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ---------------- measured lines (grid G, lidar) ----------------
# Roof-edge returns (0.5 m bins in 3 m bands, 0th / 1st percentile at the start, 99th / 100th at the end):
#   W 1.53..1.76 in every band, E 24.43..24.96, S -1.30..-1.48 (1st pct -0.9), N 43.75..43.88. Rotation checked: the
#   W and E edges hold to 0.2 m over the full 45 m length. The OSM outline (u 0..23.4, v 0..44.4) sits 1.5 m west and
#   about 1 m north of the lidar; the model follows the lidar.
WEST, EAST, SOUTH, NORTH = 1.55, 24.85, -1.35, 43.85
# Roof plane: lstsq over the open roof (u 2..23, v 0..42, mechanical area excluded): 13.7694 + 0.00024 u + 0.00144 v,
#   median |res| 0.014 m, 1-99 % 13.74..13.86. Flat to 6 cm over the whole slab: model it level.
ROOF_TOP = 13.80
# Under the roof (Street View head-on from S Craig St, pano at u -6.5 v 19.45, f = 319.5 px; camera Z 9.75 from the
#   13.77 roof edge): girder soffit 11.45, girder top 12.97, rib band + slab 12.97..13.77.
GIRDER_BOT, GIRDER_TOP = 11.45, 12.97
GIRDER_W = 0.80            # end-face width in the Henry St view (40 px at 6.7 m)
# Columns: one under each girder at about v 10.5 (Craig St view 10.7, Henry St view 8-13.6), the north pair placed
#   symmetric about mid-length (v 21.25) -> v 32.0. 0.7 m square, centred under the girders. UNCERTAIN +/- 1.5 m in v.
COL = 0.70
COL_V = (10.5, 32.0)
# Glass banking hall (Street View): W face about u 4.4 (3.5..5.25), E face about 22.6 (22.1..23.7), N face about 41.6
#   (40.6..42.7), S face 19.3 (the end of the glazing in the head-on Craig St view). Up to the rib soffit. UNCERTAIN +/- 1 m.
HALL = (4.40, 22.60, 19.30, 41.60)
# Mechanical well, sunk into the roof: floor returns 11.91..12.04 (p50 11.96) at u 13.45..20.5, v 20.15..25.3.
WELL = (13.45, 20.50, 20.15, 25.35)
WELL_FLOOR = 11.96
# Penthouse west of the well: main top 15.65..15.76 (p50 15.72) at u 7.5..13.45, v 20.15..25.6; a higher strip on its
#   north side, 15.96..16.07 (p50 16.03) at u 7.6..13.5, v 24.0..25.15 (a unit or a raised roof hatch housing).
PENT = (7.50, 13.45, 20.15, 25.60, 15.72)
PENT_HI = (7.60, 13.45, 24.00, 25.15, 16.03)
# Units in the well (0.25 m map; u0, u1, v0, v1, top):
WELL_UNITS = [
    ("M_Well_Unit_1", 16.25, 17.50, 20.15, 21.15, 14.78),   # tall unit / fan, 14.63..14.80
    ("M_Well_Unit_2", 16.25, 17.25, 21.25, 22.30, 13.12),   # 13.0..13.2
    ("M_Well_Unit_3", 17.50, 18.10, 22.40, 24.85, 12.85),   # long low unit, 12.77..12.89
    ("M_Well_Duct", 13.45, 14.10, 20.60, 22.85, 14.05),     # duct / box against the penthouse wall, 13.97..14.07
]

# Not modelled here (facade pass or landscape): the overhead wires 2.8 m south of the south face (a sagging line of returns,
#   Z 12.2..13.0, at v -4.1 across the whole width), the bus shelter on the S Craig St sidewalk (flat returns 10.0..10.1 at
#   u -1.9..-0.7, v 17.5..22.4), street trees, the PNC sign pylon in the Fifth Ave plaza, and the sloped canopy against the
#   east edge (returns 11.45 at u 25.1 falling to 10.8 at u 28.4, v 23.9..26.8; see NOTES.md).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the roof edge (Henry St side, about 6.7).
_ring = [dem_at(*G(u, SOUTH - 1.0)) for u in range(2, 25, 2)] + [dem_at(*G(u, NORTH + 1.0)) for u in range(2, 25, 2)] + \
        [dem_at(*G(WEST - 1.0, v)) for v in range(0, 44, 2)] + [dem_at(*G(EAST + 1.0, v)) for v in range(0, 44, 2)]
Z_GROUND_MIN = min(_ring)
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
    "MAT_Concrete": ((0.72, 0.71, 0.68, 1), 0.85, 0.0),           # shared name: board-smooth light grey concrete
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),   # shared name: dark flat roofs
    "MAT_GlassDark": ((0.10, 0.13, 0.15, 1), 0.1, 0.0),       # banking hall glazing (massing stand-in)
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),          # rooftop units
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


def prism(name, poly, z0, z1, mats, top_mat=0, side_mat=0, bot_mat=0):
    """Closed solid over a CCW polygon in G; z0 / z1 absolute Z."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), z0)) for u, v in poly]
    b = [bm.verts.new((*G(u, v), z1)) for u, v in poly]
    f = bm.faces.new(a[::-1]); f.material_index = bot_mat
    f = bm.faces.new(b); f.material_index = top_mat
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]]); f.material_index = side_mat
    return finish(name, bm, mats)


RM = ["MAT_Concrete", "MAT_RoofMembraneDark"]
wu0, wu1, wv0, wv1 = WELL

# ---- roof slab + rib band (GIRDER_TOP..ROOF_TOP), a ring around the mechanical well ----
prism("M_Roof_S", rect(WEST, EAST, SOUTH, wv0), GIRDER_TOP, ROOF_TOP, RM, top_mat=1)
prism("M_Roof_N", rect(WEST, EAST, wv1, NORTH), GIRDER_TOP, ROOF_TOP, RM, top_mat=1)
prism("M_Roof_W", rect(WEST, wu0, wv0, wv1), GIRDER_TOP, ROOF_TOP, RM, top_mat=1)
prism("M_Roof_E", rect(wu1, EAST, wv0, wv1), GIRDER_TOP, ROOF_TOP, RM, top_mat=1)

# ---- edge girders (full length, under the slab) ----
prism("M_Girder_W", rect(WEST, WEST + GIRDER_W, SOUTH, NORTH), GIRDER_BOT, GIRDER_TOP + 0.01, ["MAT_Concrete"])
prism("M_Girder_E", rect(EAST - GIRDER_W, EAST, SOUTH, NORTH), GIRDER_BOT, GIRDER_TOP + 0.01, ["MAT_Concrete"])

# ---- columns under the girders ----
for side, uc in (("W", WEST + GIRDER_W / 2), ("E", EAST - GIRDER_W / 2)):
    for k, vc in enumerate(COL_V, 1):
        prism(f"M_Col_{side}{k}", rect(uc - COL / 2, uc + COL / 2, vc - COL / 2, vc + COL / 2), Z_BASE,
              GIRDER_BOT + 0.01, ["MAT_Concrete"])

# ---- glass banking hall, split round the well (whose floor hangs below the slab into the hall's ceiling) ----
hu0, hu1, hv0, hv1 = HALL
HM = ["MAT_GlassDark", "MAT_RoofMembraneDark"]
prism("M_Hall_N", rect(hu0, hu1, wv1, hv1), Z_BASE, GIRDER_TOP + 0.01, HM, top_mat=1)
prism("M_Hall_W", rect(hu0, wu0, hv0, wv1), Z_BASE, GIRDER_TOP + 0.01, HM, top_mat=1)
prism("M_Hall_E", rect(wu1, hu1, hv0, wv1), Z_BASE, GIRDER_TOP + 0.01, HM, top_mat=1)
prism("M_Hall_S", rect(wu0, wu1, hv0, wv0), Z_BASE, GIRDER_TOP + 0.01, HM, top_mat=1)
prism("M_Hall_Well", rect(wu0, wu1, wv0, wv1), Z_BASE, WELL_FLOOR, HM, top_mat=1)

# ---- penthouse and mechanical units ----
pu0, pu1, pv0, pv1, pt = PENT
prism("M_Penthouse", rect(pu0, pu1, pv0, pv1), ROOF_TOP - 0.10, pt, ["MAT_Concrete", "MAT_RoofMembraneDark"],
      top_mat=1)
qu0, qu1, qv0, qv1, qt = PENT_HI
prism("M_Penthouse_Hi", rect(qu0, qu1, qv0, qv1), pt - 0.10, qt, ["MAT_MetalGrey"])
for nm, u0, u1, v0, v1, t in WELL_UNITS:
    prism(nm, rect(u0, u1, v0, v1), WELL_FLOOR - 0.05, t, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("CORNERS W", [tuple(round(c, 3) for c in G(u, v)) for u, v in rect(WEST, EAST, SOUTH, NORTH)])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()
