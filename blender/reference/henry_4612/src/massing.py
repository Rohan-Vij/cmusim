# 4612 Henry St. (OSM way/173059417, CMU-owned, map code UT) massing for CMU Sim. Re-runnable; rebuilds
# HENRY_4612 > HENRY_4612_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/henry_4612.blend \
#       --python blender/reference/henry_4612/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/henry_4612/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 6.60 and prints a height map; src/map.py prints
# p50 / max / min maps of a window, src/prof2.py cross profiles, src/edges.py wall extents, src/fit.py the roof planes;
# NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (-245.064, 131.335) (the OSM SW corner), rotated TH = 4.96 deg (the OSM S wall
#       bearing; the lidar eave lines are straight in G to +-0.15 m). u = dx cos + dy sin (+u = E, toward Zebina Way),
#       v = -dx sin + dy cos (+v = N, toward Henry St; the street front is the NORTH face; siding v = 14.95, roof edge 15.35).
#   All heights are h = z - 6.60 (the median bare-earth level of ref.json); Z = 6.60 + h.
# Building: a two-storey wood-frame house (slate blue-grey clapboard, cream trim; Street View Nov 2024) with a side-gabled
#   roof (ridge E-W, parallel to Henry St, dark asphalt shingles), a brick chimney on each slope, and a lower two-storey
#   rear (S) wing with a low cross-gabled roof flanked by a shallow lean-to (W) and a long shallow shed (E).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "henry_4612", "HENRY_4612", "HENRY_4612_MASSING"

OX, OY, TH = -245.064, 131.335, 4.96
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 6.60


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 6.60) ----------------
# Main block (edges.py, returns h > 4.5 per 1 m strip): W gable end 0.98 (min u 0.96-1.14 for v 6..15; the OSM outline
#   puts it at 1.53), E gable end 9.85 (max u 9.55-9.85), N eave (Henry St) 15.40 (max v 15.23-15.40 for u 1..9),
#   S eave 4.45 (prof2.py: the main slope ends at v 4.5 h 6.8-7.1 where the rear wing roof steps down to 6.2 at u 7.5-9.5).
# Export pass (REVIEW.md defect 1): those are the lidar ROOF edges, not the walls. 54 wall-face returns (h 2.9-5.4,
#   u 1.9-8.9; renders/review/wall_returns.py) put the real Henry St wall at v 14.95 (p25-p75 14.88-15.00) under a
#   0.40 m box cornice, and Street View shows ~0.2 m boxed rakes on both gables. Those are the visible siding faces, so
#   the massing walls stand one skin offset (0.08) inside them: N 14.87 (siding 14.95), W 1.26 / E 9.57 (siding 1.18 /
#   9.65). The roof edges (ROOF_*) stay on the lidar edge: facades.py runs the overhang slabs out to them.
ROOF_W, ROOF_E, ROOF_N = 0.98, 9.85, 15.35
MAIN_W, MAIN_E, MAIN_S, MAIN_N = 1.26, 9.57, 4.45, 14.87


# Main roof planes (fit.py lstsq, chimneys excluded):
#   S slope h = 4.002 + 0.0033 u + 0.6202 v  (308 returns, median |res| 0.03 m; 31.8 deg)
#   N slope h = 16.281 + 0.0168 u - 0.6078 v (368 returns, median |res| 0.03 m; 31.3 deg)
#   -> ridge v 10.02 / h 10.22 at u 1.5 .. v 10.10 / h 10.30 at u 9.5; eaves h 6.77 (S) and 6.92-7.07 (N).
def roof_s(u, v):
    return 4.002 + 0.0033 * u + 0.6202 * v


def roof_n(u, v):
    return 16.281 + 0.0168 * u - 0.6078 * v


def ridge_v(u):
    return (16.281 - 4.002 + (0.0168 - 0.0033) * u) / (0.6202 + 0.6078)


# Rear (S) wing (map.py p50 0.5 m, prof2.py along u over v 0.5..4): S wall -0.30 (min v -0.36..-0.05 per strip),
#   W edge -0.70 (lean-to, min u -0.45..-0.72), E wall 9.75 (max u 9.55-9.68 + edge smear); runs north under the main
#   S eave; the lean-to (west of the main block's W wall) ends at v 5.20 (map.py max: 5.7-6.0 up to v 5.2, then a
#   landing at h 3.3). Roof profile across u (the v-term is < 0.03 m/m, dropped):
#     lean-to   u -0.70 .. 1.40  h 5.74 -> 6.02
#     cross gable u 1.40 .. 5.45  h 6.02 -> ridge 7.33 at u 4.15 -> 6.70 (fit.py: W rise h = 5.30 + 0.481 u, med 0.01)
#     shed      u 5.45 .. 9.75  h 6.70 -> 5.90 (fit.py: h = 7.75 - 0.195 u, med 0.03)
# Export pass: -0.30 / 9.68 (the max raw returns, without the 1 m DSM edge smear) are the roof edges (ROOF_S_R /
#   ROOF_E_R); the wing's S and E walls stand 0.15 m inside them under the low-roof overhang (REVIEW.md defect 1: keep
#   the roof edge on the lidar line), the E wall 0.04 m inside the main E wall as before. The open porch keeps its
#   roof edge at REAR_W.
ROOF_S_R, ROOF_E_R = -0.30, 9.68
REAR_S, REAR_W, REAR_E, REAR_N = -0.15, -0.70, 9.53, 5.20
REAR_PROFILE = [(-0.70, 5.74), (1.40, 6.02), (4.15, 7.33), (5.45, 6.70), (9.75, 5.90)]


def rear_h(u):
    P = REAR_PROFILE
    for (u0, h0), (u1, h1) in zip(P, P[1:]):
        if u <= u1 or (u1, h1) == P[-1]:
            return h0 + (h1 - h0) * (u - u0) / (u1 - u0)

# Chimneys (raw returns above the roof):
#   C1 brick, on the main S slope at the rear wing's ridge: 18 returns u 3.54..4.68, v 4.88..5.89, h 9.29-9.54 (p50 9.42)
#   C2 brick, on the N slope near the W gable: 6 returns u 1.84..2.16, v 11.49..12.41, h 10.84-11.06 (p50 10.96)
CHIMNEYS = [
    ("M_Chimney_S", 3.45, 4.75, 4.75, 5.95, 9.45),
    ("M_Chimney_N", 1.75, 2.30, 11.35, 12.50, 11.00),
]

# Not modelled (NOTES.md): the front shrubs along Henry St (u 1..9, v 15.3..17, h 1.8-2.3; below the 2.5 m lidar
#   structure mask), the front stoop + steps at the NE entrance, the side landing / stair W of the main block (u -0.5..1,
#   v 5..6.5, h 3.3), the street tree W of the rear wing (u -3..-1, h 6-9.6).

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


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (the outline of both parts).
OUTLINE = [(REAR_W, REAR_S), (REAR_E, REAR_S), (REAR_E, MAIN_S), (MAIN_E, MAIN_S), (MAIN_E, MAIN_N), (MAIN_W, MAIN_N),
           (MAIN_W, REAR_N), (REAR_W, REAR_N)]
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
    "MAT_SidingBlueGrey": ((0.25, 0.33, 0.36, 1), 0.8, 0.0),   # slate blue-grey clapboard (Street View Nov 2024)
    "MAT_RoofShingle": ((0.17, 0.17, 0.18, 1), 0.9, 0.0),      # dark grey asphalt shingles (Google 3D)
    "MAT_RoofMembraneGrey": ((0.45, 0.45, 0.44, 1), 0.9, 0.0),  # rear wing low roofs (grey, Google 3D)
    "MAT_Brick": ((0.42, 0.17, 0.13, 1), 0.9, 0.0),            # red brick chimneys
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


def prism_v(name, v0, v1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: section prof [(u, h), ...] extruded along v from v0 to v1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v0), Z(h))) for u, h in prof]
    b = [bm.verts.new((*G(u, v1), Z(h))) for u, h in prof]
    f = bm.faces.new(a)
    f.material_index = cap_mat
    f = bm.faces.new(b[::-1])
    f.material_index = cap_mat
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def box(name, u0, u1, v0, v1, h0, h1, mats):
    return prism_v(name, v0, v1, [(u0, h0), (u1, h0), (u1, h1), (u0, h1)], mats)


# ---- main block: side-gabled, walls to the eaves, roof planes from fit.py (one closed prism along u) ----
def main_section(u):
    vr = ridge_v(u)
    return [(MAIN_S, hb), (MAIN_N, hb), (MAIN_N, roof_n(u, MAIN_N)), (vr, roof_s(u, vr)), (MAIN_S, roof_s(u, MAIN_S))]


# section edges: 0 base, 1 N wall, 2 N slope, 3 S slope, 4 S wall
prism_u2("M_Main", MAIN_W, MAIN_E, main_section(MAIN_W), main_section(MAIN_E),
         ["MAT_SidingBlueGrey", "MAT_RoofShingle"], cap_mat=0, mat_of_edge=lambda i: 1 if i in (2, 3) else 0)

# ---- rear wing: lean-to + cross gable + shed in one section across u, extruded along v (its N end is buried in the
#      main block east of MAIN_W) ----
# Facade pass (Street View Nov 2020 from Zebina Way, Nov 2024 from Henry St): the W "lean-to" strip u -0.70 .. 0.98 is an
# OPEN two-level wooden porch (posts, an upper deck with a rail, an exterior stair to the landing the lidar sees at h 3.3),
# not a room. The enclosed wing starts at the main block's W wall line (u 0.98); the lean-to roof stays as a slab with the
# same top surface (so the lidar fit is unchanged); the porch posts / deck / stair are in facades.py.
H_LT = REAR_PROFILE[0][1] + (REAR_PROFILE[1][1] - REAR_PROFILE[0][1]) * (MAIN_W - REAR_W) / (REAR_PROFILE[1][0] - REAR_W)
sec = ([(REAR_E, hb), (MAIN_W, hb), (MAIN_W, H_LT)] + [p for p in REAR_PROFILE[1:] if p[0] < REAR_E - 1e-6]
       + [(REAR_E, rear_h(REAR_E))])                     # CCW in u-h seen from +v
# edges: 0 base, 1 W wall, 2..5 roof pieces, 6 E wall
prism_v("M_RearWing", REAR_S, REAR_N, sec, ["MAT_SidingBlueGrey", "MAT_RoofMembraneGrey"], cap_mat=0,
        mat_of_edge=lambda i: 1 if 2 <= i <= 5 else 0)
PORCH_T = 0.18                                            # porch roof slab thickness
prism_v("M_PorchRoof", REAR_S, REAR_N, [(MAIN_W, H_LT - PORCH_T), (REAR_W, REAR_PROFILE[0][1] - PORCH_T),
                                        (REAR_W, REAR_PROFILE[0][1]), (MAIN_W, H_LT)],
        ["MAT_RoofMembraneGrey"], cap_mat=0)

# ---- chimneys (bottoms buried 0.3 m below the lowest roof point they stand on) ----
for nm, u0, u1, v0, v1, top in CHIMNEYS:
    if v0 > 8:
        bot = min(roof_n(u, v) for u in (u0, u1) for v in (v0, v1)) - 0.3
    else:
        bot = 6.5
    box(nm, u0, u1, v0, v1, bot, top, ["MAT_Brick"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_GROUND_MAX", round(Z_GROUND_MAX, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
