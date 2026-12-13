# Pepper Space, 4609 Forbes Avenue (OSM way/172658860, building=retail, amenity=restaurant, NOT CMU) massing for CMU Sim.
# Re-runnable; rebuilds FORBES_4609 > FORBES_4609_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_4609.blend \
#       --python blender/reference/forbes_4609/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json (src/prof.py -> _pts.npy and height maps;
# NOTES.md has the tables).
#
# Frame: grid G = the forbes_4611_chipotle grid (shared party wall), origin O = (-223.20, -49.50), rotated 2.5 deg.
#   u = dx cos + dy sin (+u = east, toward Chipotle / Zebina Way); v = -dx sin + dy cos (+v = north, away from Forbes).
#   Pepper Space lies at NEGATIVE u (u -8.05..0.09). Heights are absolute Z (NAVD88 - 272).
#
# The building (Street View Nov 2024 + Google 3D obliques, Dec 2026): an 8.1 m wide infill between the Joseph Stern
#   Building (W, tall, procedural) and Chipotle (E, the forbes_4611_chipotle hero). Three parts, front to back:
#   1. Front block, v -0.20..3.30: one storey, white panel storefront with the black PEPPER SPACE sign; light flat roof
#      (6.76) behind a front parapet topped at 8.02.
#   2. Upper block, v 3.30..20.35: two storeys, white-painted walls; its front wall rises from the low roof to 9.90,
#      then a roof strip slopes up to 10.22 at v 5.30 (dark sloped metal edge in Street View), then the main flat roof
#      at 10.31 (light / silver coating). The SE corner (u -3.05..0.09, v 15.35..20.35) is a lower roof, 9.88 falling
#      to 9.06 toward Chipotle's wall.
#   3. Rear block, v 20.35..26.15: one storey (kitchen), dark flat roof at 6.8 with a long duct box and units. The
#      ground rises from 2.9 at Forbes to 5.3 at the rear wall, so the rear wall is only ~1.5 m tall outside.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "forbes_4609", "FORBES_4609", "FORBES_4609_MASSING"

OX, OY, TH = -223.20, -49.50, math.radians(2.5)
_c, _s = math.cos(TH), math.sin(TH)


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# West: the Joseph Stern Building's east wall. Stern's wall / parapet returns (Z > 11) reach u -7.9..-8.1 (p98 per 2 m
#   band); our roof returns start at u -7.8..-8.1. Party line u -8.05.
WEST = -8.05
# East: Chipotle's measured west face is u 0.10 (forbes_4611_chipotle NOTES); our roof returns stop at u -0.5..-0.75
#   because Chipotle's taller wall hides the strip from the scan. We stop 1 cm short of their face.
EAST = 0.09
# Front (Forbes): the front-parapet returns (Z > 7.3) reach v -0.14..-0.25 in every 1 m u-bin.
FRONT = -0.20
# Front parapet: top returns v -0.2..+0.4, top p90 7.94-8.04.
PARA_F_D, PARA_F_TOP = 0.50, 8.02
# Front wall of the upper block: wall returns (Z 7.7-9.9) start at v 3.2-3.4.
UP_F = 3.30
# Ridge of the front roof strip / start of the main roof: the strip rises 9.86 (v 3.4) -> 10.21 (v 5.2), main roof from
#   v 5.4.
UP_R0 = 5.30
# Rear wall of the upper block: wall returns Z 7.0-10.5 at v 20.2-20.4; low rear roof from v 20.45.
UP_B = 20.35
# Rear wall of the rear block: low-roof returns end at v 25.3-25.8 and the rear units / coping at v 26.06. North of it
#   the bare earth is 5.3-5.7, so a roof at 6.8 there would fall under the 1.5 m class-1 floor; the line is +-0.4 m.
REAR = 26.15
# SE lower roof of the upper block: from the main roof it steps down at u -3.05 (v 15.35..20.35).
SE_U0, SE_V0 = -3.05, 15.35


# Roofs (lstsq):
def roof_front(u, v):
    """front low roof: 128 returns u -7.6..-1.0, v 0.6..2.2, med |res| 0.035"""
    return 6.763 + 0.0026 * u + 0.0095 * v


def roof_slope(u, v):
    """front strip of the upper block: 9.90 at the front wall rising to 10.22 at v 5.30 (fits the 0.1 m bins +-0.05)"""
    return 9.90 + 0.16 * (v - UP_F)


def roof_main(u, v):
    """main roof: 1065 returns, med |res| 0.015, p95 0.051"""
    return 10.3255 + 0.0009 * u - 0.0014 * v


def roof_rear(u, v):
    """rear low roof: 219 returns u -7.6..-0.5, v 20.6..25.4 (duct box excluded), med |res| 0.034"""
    return 6.8384 + 0.0062 * u


# SE lower roof: 9.85 at u -2.9, 9.73 at -2.0, 9.6 at -1.5, 9.25 at -1.0, 9.05 at -0.75 (0.25 m bins, v 15.5..20).
# Export pass (review low 4): the last two points sit 2 cm under the 9.06 fit (still inside the lidar scatter) so the
#   SE roof is not coplanar with the top of Chipotle's rear coping (Z 9.06 over u 0.03..0.09), which z-fought.
SE_PROFILE = [(SE_U0, 9.88), (-1.40, 9.58), (-0.80, 9.04), (EAST, 9.04)]

# Rear coping of the upper block: returns 10.38-10.47 at v 20.2-20.4 across u -7.8..-3.2.
UP_B_COPE = (UP_B - 0.35, 10.45)
# Rear parapet of the rear block: returns 7.25-7.44 at v 25.75..26.06.
REAR_COPE = (REAR - 0.40, 7.30)

# Rooftop objects (excess maps over each roof; u0, u1, v0, v1, top Z):
RTUS = [
    ("M_RTU_1", -5.85, -3.55, 12.95, 15.15, 11.15, roof_main),   # unit on the main roof, excess 0.5-1.0 (p50 11.1)
    ("M_RoofCurb", -6.60, -2.40, 5.32, 5.85, 10.46, roof_main),  # raised curb behind the slope, returns 10.39-10.48
    #   (v0 5.32, not 5.30: review low 5, its south face was coplanar with the main roof's exposed lip at v 5.30)
    ("M_Vent_1", -8.04, -7.45, 4.60, 5.15, 11.10, roof_slope),  # brown turbine vent by Stern's wall (Street View), 11.1
    ("M_RTU_F", -3.70, -1.35, 2.35, 3.29, 7.55, roof_front),     # low box on the front roof against the wall, 7.3-7.7
    ("M_Duct_R", -7.45, -2.25, 21.55, 22.95, 8.20, roof_rear),   # long duct box on the rear roof, 8.1-8.27
    ("M_RTU_R1", -7.60, -6.35, 25.15, 26.10, 8.00, roof_rear),   # unit at the rear wall, 7.7-8.02
    ("M_RTU_R2", -3.70, -2.70, 24.60, 25.95, 7.32, roof_rear),   # small unit, 7.0-7.38
]

# Party-wall filler toward the procedural Joseph Stern Building (way/172661098). Its OSM east edge runs from u -7.94 at
#   v 0.77 to -9.05 at v 28.19, so north of v 3.5 it is west of the real wall (u -8.05) and would leave an open slot up
#   to 0.95 m wide over our roofs. The filler closes it just under our roof lines. Remove it if Stern becomes a hero.
def osm_stern(v):
    return -7.94 - 1.11 * (v - 0.77) / 27.42


V_STERN = 3.49     # osm_stern(v) = WEST here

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


# Base: 0.3 m below the lowest bare-earth cell 1 m in front of the Forbes face (the sidewalk).
_ring = [dem_at(*G(u, FRONT - 1.0)) for u in (-8, -7, -6, -5, -4, -3, -2, -1, 0)]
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

# Shared names and colours (forbes_4611_chipotle, craig_417 / 428).
MATS = {
    "MAT_WhitePanel": ((0.86, 0.86, 0.84, 1), 0.5, 0.1),         # white panel storefront front (Street View)
    "MAT_PaintedMasonry": ((0.80, 0.79, 0.76, 1), 0.85, 0.0),    # white-painted walls of the upper / rear blocks
    "MAT_RoofMembraneLight": ((0.62, 0.62, 0.60, 1), 0.9, 0.0),  # light / silver-coated roofs (Google top-down)
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),   # dark rear roof
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),          # rooftop units, ducts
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
    """Closed solid over a CCW polygon in G; z0 / z1 are absolute Z or f(u, v). Tops must be planar over the polygon."""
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


def lin(p0, p1):
    """top that is linear in u between two (u, z) points"""
    (u0, z0), (u1, z1) = p0, p1
    return lambda u, v: z0 + (z1 - z0) * (u - u0) / (u1 - u0)


# ---- 1. front block + front parapet ----
prism("M_Front", rect(WEST, EAST, FRONT, UP_F), Z_BASE, roof_front,
      ["MAT_WhitePanel", "MAT_RoofMembraneLight"], top_mat=1)
prism("M_Parapet_F", rect(WEST + 0.01, EAST - 0.01, FRONT + 0.01, FRONT + PARA_F_D),
      lambda u, v: roof_front(u, v) - 0.10, PARA_F_TOP, ["MAT_WhitePanel"])

# ---- 2. upper block: front slope strip, main roof (L-shape), SE lower roof (three planar strips) ----
prism("M_Upper_Slope", rect(WEST, EAST, UP_F, UP_R0), Z_BASE, roof_slope,
      ["MAT_PaintedMasonry", "MAT_RoofMembraneLight"], top_mat=1)
prism("M_Upper_Main", [(WEST, UP_R0), (EAST, UP_R0), (EAST, SE_V0), (SE_U0, SE_V0), (SE_U0, UP_B), (WEST, UP_B)],
      Z_BASE, roof_main, ["MAT_PaintedMasonry", "MAT_RoofMembraneLight"], top_mat=1)
for k in range(len(SE_PROFILE) - 1):
    p0, p1 = SE_PROFILE[k], SE_PROFILE[k + 1]
    prism(f"M_Upper_SE{k + 1}", rect(p0[0], p1[0], SE_V0, UP_B), Z_BASE, lin(p0, p1),
          ["MAT_PaintedMasonry", "MAT_RoofMembraneLight"], top_mat=1)
prism("M_Upper_RearCoping", rect(WEST + 0.01, SE_U0, UP_B_COPE[0], UP_B - 0.01),
      lambda u, v: roof_main(u, v) - 0.10, UP_B_COPE[1], ["MAT_PaintedMasonry"])

# ---- 3. rear block + rear coping ----
prism("M_Rear", rect(WEST, EAST, UP_B, REAR), Z_BASE, roof_rear,
      ["MAT_PaintedMasonry", "MAT_RoofMembraneDark"], top_mat=1)
prism("M_Rear_Coping", rect(WEST + 0.01, EAST - 0.01, REAR_COPE[0], REAR - 0.01),
      lambda u, v: roof_rear(u, v) - 0.10, REAR_COPE[1], ["MAT_PaintedMasonry"])

# ---- rooftop objects ----
for nm, u0, u1, v0, v1, t, rf in RTUS:
    prism(nm, rect(u0, u1, v0, v1), lambda u, v, rf=rf: rf(u, v) - 0.10, t, ["MAT_MetalGrey"])

# ---- party-wall filler toward the procedural Stern Building (tops 3 cm under our roofs) ----
for nm, v0, v1, rf in (("M_PartyWall_W_Slope", V_STERN, UP_R0, roof_slope), ("M_PartyWall_W_Main", UP_R0, UP_B, roof_main),
                       ("M_PartyWall_W_Rear", UP_B, REAR, roof_rear)):
    prism(nm, [(osm_stern(v0), v0), (WEST + 0.01, v0), (WEST + 0.01, v1), (osm_stern(v1), v1)],
          Z_BASE, lambda u, v, rf=rf: rf(WEST, v) - 0.03, ["MAT_PaintedMasonry"])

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
