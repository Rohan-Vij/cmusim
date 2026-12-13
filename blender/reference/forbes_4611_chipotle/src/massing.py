# Chipotle, 4611 Forbes Avenue (OSM way/171843174, amenity=fast_food, NOT CMU) massing for CMU Sim.
# Re-runnable; rebuilds FORBES_4611_CHIPOTLE > FORBES_4611_CHIPOTLE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_4611_chipotle.blend \
#       --python blender/reference/forbes_4611_chipotle/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json (src/prof.py -> _pts.npy, src/rtu.py
# rooftop clusters; NOTES.md has the tables).
#
# Frame: grid G, origin O = (-223.20, -49.50) (front SW corner), rotated TH = 2.5 deg.
#   u = dx cos + dy sin (+u = east, toward Zebina Way); v = -dx sin + dy cos (+v = north, away from Forbes Ave).
#   The front (Forbes Ave) is the SOUTH face at v = -0.45. Heights are absolute Z (NAVD88 - 272).
#
# The building (Street View Nov 2024 + Google 3D obliques): a narrow 6.0 m x 29 m infill between Pepper Space (W, party
#   wall) and Zebina Way (E, a narrow alley; 4615 Forbes beyond).
#   1. Front block, v -0.45..15.25: a white metal-panel box, two storeys over the sidewalk (storefront + transom band +
#      upper picture window), flat dark roof (11.82 at the front falling to 11.52 at the back) inside a thick parapet ring
#      topped at 12.85.
#   2. Rear block, v 15.25..28.50: one storey (kitchen), dark grey metal siding, roof 7.6 -> 7.4 falling north inside a
#      1.5 m parapet ring at 9.00, with rooftop units. The ground climbs 2.5 m from Forbes to the rear.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "forbes_4611_chipotle", "FORBES_4611_CHIPOTLE", "FORBES_4611_CHIPOTLE_MASSING"

OX, OY, TH = -223.20, -49.50, math.radians(2.5)
_c, _s = math.cos(TH), math.sin(TH)


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# West: the party wall with Pepper Space. Our parapet-top returns start at u 0.1-0.2 (all along, 0.1 m bins); Pepper Space's
#   roofs (10.3 front, 6.8-9.7 rear) end at u -0.6..-1.0 with an empty strip between (its own parapet shadow).
WEST = 0.10
# East: Zebina Way wall. Parapet-top returns end at u 5.95-6.05 on both blocks.
EAST = 6.00
# Front (Forbes): parapet-top returns from v -0.35; the blade sign returns at v -0.45..-0.55 hang just off the face.
FRONT = -0.42
# Back wall of the front block: parapet-top returns v 14.75..15.40, wall returns at v 15.07..15.41 (Z 9.5-12.4).
MID = 15.35
# Rear (north) wall: rear-parapet returns end at v 28.40-28.45.
REAR = 28.45

# Front-block roof plane (lstsq over 613 returns u 1..5, v 0.8..14.4; med |res| 0.024 m, p95 0.088 m):
def roof_f(u, v):
    return 11.817 - 0.0020 * u - 0.0208 * v


# Rear-block roof plane (lstsq over 307 returns u 0.9..5.1, v 15.8..27.8; med |res| 0.046, p95 0.16):
def roof_r(u, v):
    return 7.9528 + 0.0082 * u - 0.0212 * v


# Parapets. Tops: front block W p50 12.85 / E 12.83 / S 12.88 / back 12.88; rear block W 9.00 / E 9.00 / N 9.00.
#   Thickness from the spread of the parapet-top returns (0.1 m bins): front W u 0.15..0.85, E 5.25..6.0, S v -0.35..0.45
#   (+ a lip to 0.6), back v 14.75..15.35; rear W u 0.15..0.85, E 5.3..6.0, N v 27.75..28.45. The low-roof returns stop
#   0.0-0.1 m inside those faces. The walls read 0.65-0.85 m thick at the top (panel cladding on masonry + coping).
PARA_F_TOP, PARA_R_TOP = 12.86, 9.00
T_W, T_E, T_S, T_MID, T_N = 0.75, 0.72, 0.85, 0.65, 0.73

# Party-wall filler: Pepper Space's procedural model ends on the shared OSM edge, u = -0.50 at v 0.86 to -0.35 at
#   v 27.44, 0.45-0.6 m west of our measured west face (the strip between has no returns: our taller wall hides it from
#   the scan). A slab from that line to our wall, topped below Pepper Space's roofs (lidar 10.3 front, 6.8-9.7 rear),
#   closes the slot at street level without changing our roofline.
def osm_w(v):
    return -0.50 + 0.15 * (v - 0.86) / 26.58


# Review fix (REVIEW.md defect 1): the front filler stops at 8.75, just under the procedural Pepper Space part 1 (8.78),
#   as the brick strip does in Street View (pano 9O0d, Nov 2024: it tops out just under Pepper Space's parapet). Only
#   where Pepper Space part 2 (11.11) meets our edge, v 3.68..8.03, is the filler raised to 11.08 so no slot opens.
PARTY_F_TOP, PARTY_R_TOP = 8.75, 7.40
PARTY_F2 = (3.68, 8.03, 11.08)               # v0, v1, top of the raised filler under Pepper Space part 2
PEPPER_FRONT = 0.86                          # Pepper Space's set-back facade meets our edge here

# Rooftop objects (src/rtu.py clusters and the 0.5 m map; u0, u1, v0, v1, top Z):
RTUS = [
    ("M_RTU_1", 1.65, 4.35, 21.55, 23.70, 8.85),   # condensing unit, 8.7-8.9 returns (0.25 m map)
    ("M_RTU_1b", 2.00, 4.40, 20.00, 21.55, 8.50),  # lower unit in front of it, 8.3-8.6
    ("M_RTU_6", 0.90, 2.00, 19.80, 21.10, 8.05),   # n 20, low box / curb, p50 7.96 p90 8.07
    ("M_RTU_2", 2.25, 4.75, 25.30, 26.90, 8.64),   # n 93, p50 8.57 p90 8.64
    ("M_RTU_3", 3.95, 5.40, 16.00, 19.60, 8.96),   # unit / curb against the east parapet, 8.8-9.0
    ("M_RTU_4", 4.00, 5.40, 19.60, 21.20, 8.70),   # lower unit, 8.4-8.8
    ("M_RTU_5", 1.20, 2.55, 17.75, 19.10, 9.25),   # n 48, tall fan / hood, p90 9.21 (9.4-9.6 cells)
    ("M_Stack_1", 1.75, 2.30, 24.05, 24.85, 9.70),  # n 15, exhaust stack p50 9.61 p90 9.75
    ("M_Vent_2", 4.40, 5.02, 24.15, 24.70, 8.60),   # n 17, small vent p90 8.63
    ("M_Vent_F", 4.80, 5.15, 12.55, 12.95, 12.30),  # n 5 on the front roof, p90 12.33
    ("M_RTU_7", 1.00, 1.55, 26.45, 27.05, 9.00),   # review defect 6: small unit, DSM 8.84 at (-223, -23)
]
# Box on the back wall of the front block, over the rear roof: flat returns Z 10.83-10.93 at u 3.8..5.2, v 15.5..15.8
#   (an exhaust hood or duct box; nothing below it in the lidar, so it is hung, 0.7 m deep).
WALLBOX = (3.70, 5.25, MID - 0.02, 15.85, 10.20, 10.92)

# Not modelled here (facade pass): the red CHIPOTLE blade sign at the SE corner (returns Z 8.7-10.5 at u 5.4-5.7,
#   v -0.45..-0.55), the dark steel canopy over the storefront, the fence along Zebina Way behind the building
#   (Z 7.0-7.1 at u 6.0-6.5, v 28..31, outside the footprint), the tree NW of the rear wall (13.9).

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


# Base: 0.3 m below the lowest bare-earth cell within 1 m in front / east of the walls (the Forbes sidewalk, 2.87).
_ring = [dem_at(*G(u, FRONT - 1.0)) for u in (0, 1, 2, 3, 4, 5, 6)] + \
        [dem_at(*G(EAST + 1.0, v)) for v in range(0, 29, 2)]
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
    "MAT_WhitePanel": ((0.86, 0.86, 0.84, 1), 0.5, 0.1),        # front block: white aluminium composite panels
    "MAT_MetalSidingDark": ((0.30, 0.31, 0.32, 1), 0.6, 0.4),   # rear block + back of the east wall: grey ribbed siding
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),  # shared name: dark flat roofs
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),         # rooftop units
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
    """Closed solid over a CCW polygon in G; z0 / z1 are absolute Z or f(u, v)."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), z0(u, v) if callable(z0) else z0)) for u, v in poly]
    b = [bm.verts.new((*G(u, v), z1(u, v) if callable(z1) else z1)) for u, v in poly]
    f = bm.faces.new(a[::-1]); f.material_index = bot_mat
    f = bm.faces.new(b); f.material_index = top_mat
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]]); f.material_index = side_mat
    return finish(name, bm, mats)


# ---- front block: body to the roof plane, then the parapet ring (W, E full depth; S, back between them) ----
prism("M_Front", rect(WEST, EAST, FRONT, MID), Z_BASE, roof_f, ["MAT_WhitePanel", "MAT_RoofMembraneDark"], top_mat=1)
_pb = lambda u, v: roof_f(u, v) - 0.10
prism("M_Parapet_FW", rect(WEST + 0.01, WEST + T_W, FRONT + 0.01, MID - 0.01), _pb, PARA_F_TOP, ["MAT_WhitePanel"])
prism("M_Parapet_FE", rect(EAST - T_E, EAST - 0.01, FRONT + 0.01, MID - 0.01), _pb, PARA_F_TOP, ["MAT_WhitePanel"])
prism("M_Parapet_FS", rect(WEST + T_W - 0.01, EAST - T_E + 0.01, FRONT + 0.01, FRONT + T_S), _pb, PARA_F_TOP,
      ["MAT_WhitePanel"])
prism("M_Parapet_FN", rect(WEST + T_W - 0.01, EAST - T_E + 0.01, MID - T_MID, MID - 0.01), _pb, PARA_F_TOP,
      ["MAT_WhitePanel"])

# ---- rear block: body to the roof plane, parapets W / E / N (the front block's back wall closes the south side) ----
prism("M_Rear", rect(WEST, EAST, MID, REAR), Z_BASE, roof_r, ["MAT_MetalSidingDark", "MAT_RoofMembraneDark"],
      top_mat=1)
_rb = lambda u, v: roof_r(u, v) - 0.10
prism("M_Parapet_RW", rect(WEST + 0.01, WEST + T_W, MID + 0.01, REAR - 0.01), _rb, PARA_R_TOP, ["MAT_MetalSidingDark"])
prism("M_Parapet_RE", rect(EAST - T_E, EAST - 0.01, MID + 0.01, REAR - 0.01), _rb, PARA_R_TOP, ["MAT_MetalSidingDark"])
prism("M_Parapet_RN", rect(WEST + T_W - 0.01, EAST - T_E + 0.01, REAR - T_N, REAR - 0.01), _rb, PARA_R_TOP,
      ["MAT_MetalSidingDark"])

# ---- party-wall filler toward Pepper Space (front and rear) ----
# (a vertex at Pepper Space's facade line splits the west side: the facades pass clads the exposed part in brick)
prism("M_PartyWall_WF", [(osm_w(FRONT), FRONT), (WEST + 0.01, FRONT), (WEST + 0.01, MID), (osm_w(MID), MID),
                         (osm_w(PEPPER_FRONT), PEPPER_FRONT)],
      Z_BASE, PARTY_F_TOP, ["MAT_WhitePanel", "MAT_RoofMembraneDark"], top_mat=1)
_p2v0, _p2v1, _p2t = PARTY_F2
prism("M_PartyWall_WF2", [(osm_w(_p2v0), _p2v0), (WEST + 0.01, _p2v0), (WEST + 0.01, _p2v1), (osm_w(_p2v1), _p2v1)],
      PARTY_F_TOP, _p2t, ["MAT_WhitePanel", "MAT_RoofMembraneDark"], top_mat=1)
prism("M_PartyWall_WR", [(osm_w(MID + 0.01), MID + 0.01), (WEST + 0.01, MID + 0.01), (WEST + 0.01, REAR),
                         (osm_w(REAR), REAR)], Z_BASE, PARTY_R_TOP, ["MAT_MetalSidingDark"])

# ---- rooftop objects ----
for nm, u0, u1, v0, v1, t in RTUS:
    rf = roof_f if v1 < MID else roof_r
    prism(nm, rect(u0, u1, v0, v1), lambda u, v, rf=rf: rf(u, v) - 0.10, t, ["MAT_MetalGrey"])

# ---- box hung on the back wall of the front block ----
bu0, bu1, bv0, bv1, bz0, bz1 = WALLBOX
prism("M_WallBox", rect(bu0, bu1, bv0, bv1), bz0, bz1, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("CORNERS W", [tuple(round(c, 3) for c in G(u, v)) for u, v in rect(WEST, EAST, FRONT, REAR)])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()
