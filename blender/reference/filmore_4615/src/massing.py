# 4615 Filmore St. (OSM way/543159691, CMU-owned, 1886) massing for CMU Sim. Re-runnable; rebuilds
# FILMORE_4615 > FILMORE_4615_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/filmore_4615.blend \
#       --python blender/reference/filmore_4615/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/filmore_4615/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 4.45 and prints a height map; src/map.py prints
# p50 / max / min / n maps of a window, src/edges.py roof extents per strip, src/prof2.py the front / rear v-h profiles,
# src/fit.py the roof planes and the rear deck; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (-223.29, 44.043) (the OSM SW corner), rotated TH = 5.79 deg (the OSM S edge
#       bearing; the lidar wall lines are straight in G). u = dx cos + dy sin (+u = E), v = -dx sin + dy cos (+v = N).
#       The street front (Filmore St) is the SOUTH face (-v). The OSM outline (u 0..6.71, v 0..9.35) sits ~1.5 m north
#       of and is ~0.9 m narrower than the real house; the lidar is used throughout.
#   All heights are h = z - 4.45 (the median bare-earth level of ref.json); Z = 4.45 + h.
# Building: a three-storey Second Empire brick row house (1886): two red-brick storeys on a raised rough-stone basement,
#   an olive-painted bracketed wood cornice, and a third storey in a near-vertical grey slate mansard (hexagon pattern)
#   on the front (S) and rear (N) faces only; the side walls are brick to the low-pitched membrane roof, with two
#   chimneys in each side wall. An open wooden deck at second-floor level on the rear (Street View Nov 2024, Google 3D).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "filmore_4615", "FILMORE_4615", "FILMORE_4615_MASSING"

OX, OY, TH = -223.29, 44.043, 5.79
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 4.45


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 4.45) ----------------
# Walls (wall-face returns h 1.5..8.5, p50 per 1 m band; src/prof2.py, NOTES.md):
#   S (Filmore St) brick face v -1.62 (p50 -1.55..-1.62 for h 1.5..6.5, p10 -1.66..-1.75)
#   N (rear) brick face v 8.20 (p50 8.16..8.26 for h 2.5..6.5)
#   E side wall u 7.25 (p50 7.19..7.30 for h 1.5..8.5, 49 returns; the open lawn side)
#   W side wall u -0.38 (only 8 returns, -0.33..-0.55 at h 6.5..7.5: the 2.8 m gap to 311 S. Craig is deep and narrow;
#     the roof edge is at -0.50..-0.60 (edges.py), the E roof edge sits 0.15-0.2 m outside the E wall, same here)
WALL_W, WALL_E, WALL_S, WALL_N = -0.38, 7.25, -1.62, 8.20
# Export pass (REVIEW.md "Fixes after review"): the facade pass hangs a brick skin SKIN_OFF m outside the massing body,
# so the body walls (h < 8.55) stand SKIN_OFF inside the measured S / N / E faces, and the skins land on the lidar
# lines (S -1.62, N 8.20, E 7.25). The W skin already sat on its lidar line (-0.47), so the W body wall stays at -0.38.
# The mansards, the top roof, the cornices and the chimneys keep the measured lines above (WALL_* = mansard base).
SKIN_OFF = 0.09
BODY_S, BODY_N, BODY_E = WALL_S + SKIN_OFF, WALL_N - SKIN_OFF, WALL_E - SKIN_OFF        # -1.53 / 8.11 / 7.16

# Cornice (wood, bracketed; olive paint): top h 8.55 on both long faces.
#   Front: returns h 8.4-8.5 out to v -2.00 (prof2.py v -2.0..-1.8), u -0.15..6.56 seen (the ends are in the wall line).
#   Rear: a 0.45 m band at h 8.65 (v 8.30) -> 8.40 (v 8.75) over u -0.63..7.39 (a sloped cornice top / gutter).
H_CORNICE_TOP, H_CORNICE_BOT = 8.55, 7.95
CORNICE_S, CORNICE_N = -2.00, 8.75

# Mansard (front + rear only): from the cornice top at the wall line up to the flat top.
#   Front face: v -1.62 at h 8.55 -> v -1.38 at the top edge (the top edge: max v of h >= 10.9 returns is -1.30..-1.40;
#   the face returns v -1.6..-1.5 at h 9..10.8). ~84 deg, slate.
#   Rear face: v 8.20 -> 7.95 (top returns h 10.9-11.0 end at v 7.9-7.95; v 8.0-8.2 has h 10.6-10.8 on the face).
MANS_S_TOP, MANS_N_TOP = -1.38, 7.95


# Top roof (fit.py lstsq, chimneys excluded, 907 returns): a very low gable, ridge parallel to the street:
#   front half h = 11.068 - 0.0054 u + 0.0490 v (426 returns, med |res| 0.032)
#   rear half  h = 11.417 - 0.0007 u - 0.0632 v (410 returns, med |res| 0.024)
#   -> ridge v 3.26 h 11.21, top edges h 10.98 (front, v -1.38) and 10.91 (rear, v 7.95). The u-term (< 0.006 m/m) is
#   dropped (h at u = 3.5).
def roof_s(v):
    return 11.049 + 0.0490 * v


def roof_n(v):
    return 11.415 - 0.0632 * v


RIDGE_V = (11.415 - 11.049) / (0.0490 + 0.0632)

# Chimneys (raw returns above h 11.45), all four stand in the side walls:
#   W front: 13 returns u -0.47..0.12, v -0.15..0.73, h 12.06-12.33 (p50 12.22)
#   W rear : 20 returns u -0.57..0.42, v 4.95..6.14, h 12.22-12.36 (p50 12.29)
#   E front: 15 returns u 6.59..7.39, v 0.53..1.89, h 12.20-12.50 (p50 12.30)
#   E rear : 10 returns u 6.86..7.38, v 5.59..6.48, h 12.22-12.53 (p50 12.30)
CHIMNEYS = [
    ("M_Chimney_WF", -0.50, 0.15, -0.20, 0.78, 12.27),
    ("M_Chimney_WR", -0.58, 0.45, 4.92, 6.18, 12.30),
    ("M_Chimney_EF", 6.57, 7.40, 0.50, 1.92, 12.37),
    ("M_Chimney_ER", 6.84, 7.40, 5.55, 6.52, 12.37),
]
# The last number is the top of the brick shaft; facades.py puts a cast cap CAP_UP m above it (cap tops W 12.30 /
# 12.33, E 12.40: the review read the E tops at 12.38-12.53, the W ones at ~12.33), so only the cap has a top face.
CAP_UP = 0.03

# Rear deck (fit.py): open wooden deck at second-floor level, floor h 4.76 (66 returns, p50), u 2.25..7.00
#   (the rail tops h 5.5-5.7 run along u 2.22-2.30, v 9.72-10.01 and u 6.79-7.06), v 8.20..9.95.
DECK_U0, DECK_U1, DECK_V1, DECK_TOP, DECK_T = 2.25, 7.00, 9.95, 4.76, 0.25

# Not modelled here (facade pass, NOTES.md): the front stoop (landing ~1.2 m above the sidewalk at the door bay, steps
#   down to the W along the wall, iron rail; below the 1.5 m lidar mask), basement areaways, the deck posts / rails /
#   stair (lidar: rail tops 5.6, a stair W of the deck around u 0.4..2.2), the cornice brackets and dentils,
#   dormers, the evergreen tree E of the house (u 8..14, v -4..3, h up to 14).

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


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls.
OUTLINE = [(WALL_W, WALL_S), (WALL_E, WALL_S), (WALL_E, WALL_N), (WALL_W, WALL_N)]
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
    "MAT_BrickRed": ((0.42, 0.17, 0.12, 1), 0.9, 0.0),         # walls, chimneys: red brick (Street View Nov 2024)
    "MAT_Slate": ((0.62, 0.63, 0.63, 1), 0.8, 0.0),            # mansard faces: pale silver-grey hexagon slate (SV Nov
                                                                #   2024; lighter than the membrane, REVIEW.md)
    "MAT_RoofMembraneGrey": ((0.50, 0.50, 0.49, 1), 0.9, 0.0),  # low top roof: silver-grey coating (Google 3D)
    "MAT_TrimOlive": ((0.29, 0.29, 0.18, 1), 0.7, 0.0),        # cornice, window trim: olive green paint
    "MAT_WoodDeck": ((0.36, 0.29, 0.21, 1), 0.85, 0.0),        # rear deck: weathered brown wood (Google 3D)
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


def prism_u(name, u0, u1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: section prof [(v, h), ...] (CCW seen from -u) extruded along u from u0 to u1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u0, v), Z(h))) for v, h in prof]
    b = [bm.verts.new((*G(u1, v), Z(h))) for v, h in prof]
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
    return prism_u(name, u0, u1, [(v0, h0), (v1, h0), (v1, h1), (v0, h1)], mats)


# ---- main house: brick walls to the cornice top, slate mansard faces front + rear, low gable top; the side (W, E)
#      end caps are brick to the roof (no side mansard) ----
#      Two closed parts: the brick body (set back SKIN_OFF on S / N / E, see BODY_*) up to the cornice top, and the
#      mansard + roof part on the measured lines from the cornice top up (its W / E end caps are the brick gable ends).
box("M_Main", WALL_W, BODY_E, BODY_S, BODY_N, hb, H_CORNICE_TOP, ["MAT_BrickRed"])
SEC = [(WALL_S, H_CORNICE_TOP), (WALL_N, H_CORNICE_TOP), (MANS_N_TOP, roof_n(MANS_N_TOP)),
       (RIDGE_V, roof_s(RIDGE_V)), (MANS_S_TOP, roof_s(MANS_S_TOP))]
# section edges: 0 base (on the body), 1 N mansard, 2 rear roof, 3 front roof, 4 S mansard
prism_u("M_Mansard", WALL_W, WALL_E, SEC, ["MAT_BrickRed", "MAT_Slate", "MAT_RoofMembraneGrey"], cap_mat=0,
        mat_of_edge=lambda i: {1: 1, 4: 1, 2: 2, 3: 2}.get(i, 0))

# ---- cornices (solid blocks for the shadow / lidar; facades.py replaces their faces with the bracketed profile) ----
box("M_Cornice_S", WALL_W - 0.05, WALL_E + 0.05, CORNICE_S, BODY_S + 0.02, H_CORNICE_BOT, H_CORNICE_TOP,
    ["MAT_TrimOlive"])
box("M_Cornice_N", WALL_W - 0.05, WALL_E + 0.05, BODY_N - 0.02, CORNICE_N, H_CORNICE_BOT, H_CORNICE_TOP,
    ["MAT_TrimOlive"])

# ---- chimneys (bottoms buried 0.4 m in the top roof) ----
for nm, u0, u1, v0, v1, top in CHIMNEYS:
    box(nm, u0, u1, v0, v1, 10.5, top, ["MAT_BrickRed"])

# ---- rear deck slab (second-floor level; posts / rails / stair in facades.py) ----
box("M_RearDeck", DECK_U0, DECK_U1, BODY_N - 0.02, DECK_V1, DECK_TOP - DECK_T, DECK_TOP, ["MAT_WoodDeck"])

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
