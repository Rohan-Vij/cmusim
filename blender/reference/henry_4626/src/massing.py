# 4626 Henry St. (OSM way/543159707, CMU-owned four-family house, 1915, 2.5 storeys, red brick) massing for CMU Sim.
# Re-runnable; rebuilds HENRY_4626 > HENRY_4626_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/henry_4626.blend \
#       --python blender/reference/henry_4626/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/henry_4626/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 4.92 and prints a height map; src/map.py prints
# p50 / max / min maps of a window, src/edges.py wall / roof extents per strip, src/prof2.py v-profiles + roof planes;
# NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (-186.85, 138.495) (the OSM SW corner), rotated TH = 5.31 deg (the OSM S wall
#       bearing). u = dx cos + dy sin (+u = E, toward the side drive / 4628), v = -dx sin + dy cos (+v = N, toward
#       Henry St; the street front is the NORTH face).
#   All heights are h = z - 4.92 (the median bare-earth level of ref.json); Z = 4.92 + h.
# Building (Street View Nov 2024, Google 3D): red-brick, two full storeys under a bracketed cream cornice, then a
#   dark front roof slope with one small gabled dormer, a low back slope to a flat (membrane) roof over the rear half,
#   a full-width front porch (columns on brick piers, flat roof), two chimneys on the E side wall, a black fire escape on
#   the E wall toward the rear, and a lower two-storey rear ell with a shed roof falling to the E.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "henry_4626", "HENRY_4626", "HENRY_4626_MASSING"

OX, OY, TH = -186.85, 138.495, 5.31
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 4.92


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 4.92) ----------------
# W party wall (edges.py): the W neighbour way/543159704 (h 11.5 flat roof) ends at u -0.1..+0.1 for v 4..13.5 and this
#   roof starts at u -0.3..+0.3 -> the two abut; wall u -0.05.
# E wall (edges.py + wall-face returns): roof returns run out to u 6.8-6.96 for v 5..12.5 and 11 wall-face returns at
#   h 1.7-6.9 sit at u 6.72-6.95 (v 6.4-11.7) -> u 6.85 (no eave overhang on the E side: a brick side wall).
# N (Henry St) wall: 25 wall-face returns between the porch roof and the cornice (h 4.5-5.6) at v 12.07-12.39 (median
#   12.25) -> front wall v 12.25; the roof / cornice edge is v 12.85-12.90 (max v of returns h > 7 for u 0.5..6.5),
#   so the bracketed cornice projects ~0.63 m.
# S wall of the main block: the flat roof (h 9.4) ends at v 2.25 (prof2.py: 9.37 at v 2.38, 8.85 at 2.12) -> v 2.20.
MAIN_W, MAIN_E, MAIN_S, MAIN_N = -0.05, 6.85, 2.20, 12.25
CORNICE_N = 12.88


# Main roof (prof2.py lstsq, chimneys / dormer / trees excluded):
#   flat rear roof   h = 9.370 + 0.0137 u + 0.0193 v   (175 returns, median |res| 0.023)  -> 9.41..9.58
#   back rise        h = 7.540 + 0.318 v               (71, 0.036; 17.6 deg)
#   front slope      h = 13.771 - 0.0103 u - 0.4843 v  (220, 0.032; 25.8 deg)
#   -> ridge v 7.77 / h 10.01; the rise leaves the flat at v 6.13; the front slope reaches the wall (v 12.25) at h 7.84.
def flat_h(u, v):
    return 9.370 + 0.0137 * u + 0.0193 * v


def rise_h(u, v):
    return 7.540 + 0.318 * v


def front_h(u, v):
    return 13.771 - 0.0103 * u - 0.4843 * v


def ridge_v(u):
    return (13.771 - 7.540 - 0.0103 * u) / (0.318 + 0.4843)


def kink_v(u):
    return (9.370 - 7.540 + 0.0137 * u) / (0.318 - 0.0193)


# Cornice: the returns over v 12.25..12.90 read 7.65-7.71 (p50) -> a flat-topped cornice box to h 7.70, 0.5 m deep
#   (the facade pass replaces it with the bracketed cornice).
CORNICE_TOP, CORNICE_BOT = 7.70, 7.20

# SE corner (u 5.7..6.85, v 2.2..4.7): a lower roof. The massing pass fitted h = 7.458 + 0.340 v (prof2.py "SE low"),
#   which took in flat-roof edge returns at u 5.7-5.9; the review (renders/review/probe_se.py: 20 roof returns at
#   u 5.76-6.75, v 2.37-4.48, all 0.30-0.66 m under that plane) refits it robustly as h = 6.634 + 0.458 v
#   (median |res| 0.035 with u included): 7.64 at v 2.2 -> 8.79 at v 4.7. The flat roof (h 9.4) stops at u 5.70 there
#   (edges.py: own max u 5.7-6.4 for v 2..4.5 at h > 9; the review puts the step at u 5.8-5.9, kept at 5.70). Street View shows the black fire escape on this part of the E wall (its landings are the
#   returns at u 7.0-7.4, v 2.1-4.4, h 4.8-6.0, outside the wall; not in the massing).
SE_U, SE_V = 5.70, 4.70


def se_h(v):
    return 6.634 + 0.458 * v


# Rear ell (prof2.py): shed roof falling to the E, h = 9.174 - 0.428 u (87 returns, med 0.032; the E part 2.4..5.2 fits
#   9.180 - 0.456 u - 0.128 v, the same plane within 0.1 m). S wall v -1.85 (min v of the roof returns at u 2.5..4.0
#   -1.71; S wall-face returns are sparse). It covers u -0.05..2.50 for v -1.85..2.20 and u 2.50..5.30 for v
#   -1.85..-0.20; E edge u 5.30 (edges.py own max u 5.14-5.46 for v -1.5..1.5).
# The notch u 2.50..5.30, v -0.20..2.20 is lower and flat: h = 7.149 - 0.100 v (38 returns, med 0.028) ~ 7.05: a flat
#   roof / deck (probably the roof of a two-storey rear porch; the facade pass decides whether it is open).
REAR_S, REAR_E, REAR_MID_U, REAR_MID_V = -1.85, 5.30, 2.50, -0.20
REAR_DECK_H = 7.05


def shed_h(u):
    return 9.174 - 0.428 * u


# Dormer (prof2.py dormer points, u 2.2..4.4, v 7.75..11.75): a gabled dormer with its ridge along v at u 3.30, ridge
#   h 9.93 (p90 of the crest returns), side eaves h 9.58 at u 2.40 / 4.20, front face v 11.80 (returns stop at 11.75;
#   the slope reads 8.0 at v 11.88). Its ridge dies into the front slope at v 7.95.
DORMER = dict(u0=2.40, u1=4.20, uc=3.30, eave=9.58, ridge=9.93, v_front=11.80, v_back=7.90)

# Chimneys (raw returns h > 10.2 on the E wall):
#   C1  12 returns u 5.94..6.93, v 4.76..5.99, h 10.52-10.63 (p50 10.57)
#   C2  11 returns u 6.23..6.80, v 8.93..10.02, h 10.48-10.69 (p50 10.62)
# The boxes are grown ~0.1 m past the outermost returns (lidar footprints under-read small stacks) and kept flush with
# the E wall.
CHIMNEYS = [
    ("M_Chimney_S", 5.85, MAIN_E, SE_V, 6.08, 10.60),      # S face on the SE-corner step (v 4.70)
    ("M_Chimney_N", 6.15, MAIN_E, 8.85, 10.10, 10.65),
]

# Front porch (full width; Street View: Tuscan columns on brick piers, a white entablature, flat roof). Roof plane
#   h = 6.573 - 0.045 u - 0.183 v (104 returns, med 0.05): 4.32 at the wall, 3.88 at the front edge v 14.70 (max v of
#   the porch returns 14.47-14.72); u -0.05..6.85 (returns u -0.07..6.77). Massing: the roof as a 0.30 m slab; the
#   columns, piers, floor and steps are the facade pass's.
PORCH_N, PORCH_T = 14.70, 0.30


def porch_h(u, v):
    return 6.573 - 0.045 * u - 0.183 * v


# W neighbour fill (review defect 1): the abutting W house way/543159704 stays procedural, but its OSM E wall is at
#   u -2.04 while the real house and the lidar run to the party wall (u -0.05): flat roof h 11.3-11.6 over v 3.7..13.8
#   (audit.txt LO cells u -1.2..-2.0, h 11.1-11.5), a lower rear part h 7.8 over v -1..3.5. Without a fill a 2 m slot
#   open to the sky shows this model's bare W wall. M_WestFill closes it from u -2.04 to the party wall: v 3.7..14.0 at
#   h 11.45 and v 1.54..3.7 (the OSM ring's S end) at h 7.8. White walls (the neighbour is white / cream clapboard,
#   Street View DBf... heading 160), membrane top. If the neighbour's outline is ever fixed the fill hides inside it.
WFILL_U0, WFILL_V0, WFILL_V1, WFILL_V2, WFILL_H_HI, WFILL_H_LO = -2.04, 1.54, 3.70, 14.00, 11.45, 7.80

# Not modelled: the street tree in front (crown h 9-13.6 over v 13.5..22), the rear trees (h 12-15.5 at u 4.5+, v < 2),
#   the fire escape, the E-wall parapet blip at the ridge (4 returns h 10.25-10.43 at v 7.47-7.89, u 6.52-6.68).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(poly, off=1.0):
    out = []
    n = len(poly)
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / L, -(u1 - u0) / L          # outward normal of a CCW polygon
        for t in range(21):
            f = t / 20
            out.append(dem_at(*G(u0 + (u1 - u0) * f + nu * off, v0 + (v1 - v0) * f + nv * off)))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls. The W side is the party wall (the ring
# there samples the neighbour's footprint DEM, which is interpolated ground, so it is harmless).
OUTLINE = [(MAIN_W, REAR_S), (REAR_E, REAR_S), (REAR_E, MAIN_S), (MAIN_E, MAIN_S), (MAIN_E, MAIN_N), (MAIN_W, MAIN_N)]
_g = ring_ground(OUTLINE)
Z_GROUND_MIN, Z_GROUND_MAX = min(_g), max(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)
hb = Z_BASE - H0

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
    "MAT_BrickRed": ((0.36, 0.14, 0.10, 1), 0.9, 0.0),          # walls, chimneys: red brick (Street View Nov 2024)
    "MAT_RoofShingle": ((0.22, 0.23, 0.24, 1), 0.85, 0.0),      # front slope + dormer roof: dark grey (Street View)
    "MAT_RoofMembraneDark": ((0.10, 0.10, 0.11, 1), 0.9, 0.0),  # flat rear roof, ell shed, porch roof (Google 3D black)
    "MAT_TrimWhite": ((0.86, 0.85, 0.81, 1), 0.8, 0.0),         # cornice, porch entablature, dormer cheeks (cream/white)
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
    built.append((name, round(min(zs), 2), round(max(zs), 2), len(me.polygons)))
    return ob


def prism_u2(name, u0, u1, prof0, prof1, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism along u: section prof0 [(v, h), ...] at u0 and prof1 (same vertex count, same order) at u1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u0, v), Z(h))) for v, h in prof0]
    b = [bm.verts.new((*G(u1, v), Z(h))) for v, h in prof1]
    f = bm.faces.new(a)
    f.material_index = cap_mat
    f = bm.faces.new(b[::-1])
    f.material_index = cap_mat
    n = len(prof0)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def prism_v2(name, v0, v1, prof0, prof1, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism along v: section prof0 [(u, h), ...] at v0 and prof1 (same vertex count, same order) at v1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v0), Z(h))) for u, h in prof0]
    b = [bm.verts.new((*G(u, v1), Z(h))) for u, h in prof1]
    f = bm.faces.new(a)
    f.material_index = cap_mat
    f = bm.faces.new(b[::-1])
    f.material_index = cap_mat
    n = len(prof0)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def box(name, u0, u1, v0, v1, h0, h1, mats):
    p = [(u0, h0), (u1, h0), (u1, h1), (u0, h1)]
    return prism_v2(name, v0, v1, p, p, mats)


def roof_box(name, u0, u1, v0, v1, top, mats, top_mat=1):
    """Closed box from hb to the roof plane top(u, v) (4 top corners)."""
    bm = bmesh.new()
    corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    lo = [bm.verts.new((*G(u, v), Z(hb))) for u, v in corners]
    hi = [bm.verts.new((*G(u, v), Z(top(u, v)))) for u, v in corners]
    bm.faces.new(lo[::-1]).material_index = 0
    bm.faces.new(hi).material_index = top_mat
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]]).material_index = 0
    return finish(name, bm, mats)


# ---- main block: section along v (S wall .. flat .. kink .. ridge .. front slope .. N wall), one prism over u for the
#      full width north of the SE corner (v >= SE_V), and a flat box over the rear strip u <= SE_U ----
def main_section(u, vs):
    vk, vr = kink_v(u), ridge_v(u)
    return [(vs, hb), (MAIN_N, hb), (MAIN_N, front_h(u, MAIN_N)), (vr, front_h(u, vr)), (vk, flat_h(u, vk)),
            (vs, flat_h(u, vs))]


# section edges: 0 base, 1 N wall, 2 front slope, 3 back rise, 4 flat, 5 S cap
prism_u2("M_Main", MAIN_W, MAIN_E, main_section(MAIN_W, SE_V), main_section(MAIN_E, SE_V),
         ["MAT_BrickRed", "MAT_RoofShingle", "MAT_RoofMembraneDark"], cap_mat=0,
         mat_of_edge=lambda i: 1 if i == 2 else (2 if i in (3, 4) else 0))
roof_box("M_MainRear", MAIN_W, SE_U, MAIN_S, SE_V, flat_h, ["MAT_BrickRed", "MAT_RoofMembraneDark"])
roof_box("M_SECorner", SE_U, MAIN_E, MAIN_S, SE_V, lambda u, v: se_h(v), ["MAT_BrickRed", "MAT_RoofMembraneDark"])

# ---- cornice (front, full width) ----
box("M_Cornice", MAIN_W, MAIN_E, MAIN_N - 0.15, CORNICE_N, CORNICE_BOT, CORNICE_TOP, ["MAT_TrimWhite"])

# ---- dormer (gabled, on the front slope) ----
d = DORMER
dbot = front_h(d["uc"], d["v_front"]) - 0.25
dsec = [(d["u0"], dbot), (d["u1"], dbot), (d["u1"], d["eave"]), (d["uc"], d["ridge"]), (d["u0"], d["eave"])]
# edges: 0 base, 1 E cheek, 2 E roof, 3 W roof, 4 W cheek
prism_v2("M_Dormer", d["v_back"], d["v_front"], dsec, dsec, ["MAT_TrimWhite", "MAT_RoofShingle"], cap_mat=0,
         mat_of_edge=lambda i: 1 if i in (2, 3) else 0)

# ---- rear ell: shed falling to the E ----
roof_box("M_RearEll", MAIN_W, REAR_MID_U, REAR_S, MAIN_S, lambda u, v: shed_h(u),
         ["MAT_BrickRed", "MAT_RoofMembraneDark"])
roof_box("M_RearEllE", REAR_MID_U, REAR_E, REAR_S, REAR_MID_V, lambda u, v: shed_h(u),
         ["MAT_BrickRed", "MAT_RoofMembraneDark"])
roof_box("M_RearDeck", REAR_MID_U, REAR_E, REAR_MID_V, MAIN_S, lambda u, v: REAR_DECK_H,
         ["MAT_BrickRed", "MAT_RoofMembraneDark"])

# ---- front porch roof slab ----
bm = bmesh.new()
cs = [(MAIN_W, MAIN_N), (MAIN_E, MAIN_N), (MAIN_E, PORCH_N), (MAIN_W, PORCH_N)]
lo = [bm.verts.new((*G(u, v), Z(porch_h(u, v) - PORCH_T))) for u, v in cs]
hi = [bm.verts.new((*G(u, v), Z(porch_h(u, v)))) for u, v in cs]
bm.faces.new(lo[::-1]).material_index = 0
bm.faces.new(hi).material_index = 1
for i in range(4):
    j = (i + 1) % 4
    bm.faces.new([lo[i], lo[j], hi[j], hi[i]]).material_index = 0
finish("M_PorchRoof", bm, ["MAT_TrimWhite", "MAT_RoofMembraneDark"])

# ---- chimneys (bottoms buried in the roof below) ----
for nm, u0, u1, v0, v1, top in CHIMNEYS:
    bot = min(flat_h(u0, v0), front_h(u1, v1), rise_h(u0, v0)) - 0.4
    box(nm, u0, u1, v0, v1, bot, top, ["MAT_BrickRed"])

# ---- W neighbour fill (closes the slot to the procedural W neighbour; see WFILL above) ----
roof_box("M_WestFill", WFILL_U0, MAIN_W, WFILL_V1, WFILL_V2, lambda u, v: WFILL_H_HI,
         ["MAT_TrimWhite", "MAT_RoofMembraneDark"])
roof_box("M_WestFillRear", WFILL_U0, MAIN_W, WFILL_V0, WFILL_V1, lambda u, v: WFILL_H_LO,
         ["MAT_TrimWhite", "MAT_RoofMembraneDark"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_GROUND_MAX", round(Z_GROUND_MAX, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("ridge v", round(ridge_v(0), 3), "h", round(front_h(0, ridge_v(0)), 3), "kink v", round(kink_v(0), 3),
      "front wall top h", round(front_h(0, MAIN_N), 3))

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
