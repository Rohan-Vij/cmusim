# 400 S. Craig St. (OSM way/121054817, "BAO (CMU)", a Taiwanese restaurant; private retail, NOT a CMU building)
# massing for CMU Sim. Re-runnable; rebuilds CRAIG_400 > CRAIG_400_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_400.blend \
#       --python blender/reference/craig_400/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_400/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 6.30; src/map.py prints height maps;
# NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (-314.244, 8.835) (the OSM corner where the west stub meets the south wall),
#       rotated TH = 4.875 deg (the OSM south wall). u = dx cos + dy sin (+u = E, toward S Craig St),
#       v = -dx sin + dy cos (+v = N, toward Filmore St).
#   All heights below are h = Z - 6.30; Z = 6.30 + h.
# Building: a one-storey red-brick commercial block on the SW corner of S Craig St and Filmore St:
#   MAIN (u -2.35..29.5, v -0.60..12.0): brick walls to a 5.0 coping, flat roof 4.57 behind a 0.35 m parapet
#     (0.5 m on the S Craig front). A notch at the NW corner (u < 1.45, v > 8.05) and a cut at the NE corner
#     (u > 26.65, v > 9.25) where the corner entrance porch sits.
#   PORCH (NE corner, u 26.65..29.5, v 9.25..12.0): lower roof 3.6 over the raised corner entrance (steps + landing,
#     wooden rail), with a sign fascia ("芋见 BAO") on the S Craig face to 4.45 and a 0.5 m overhang on Filmore St.
#     Modelled as a closed solid here; the facade pass opens it.
#   WEST ANNEX (u -5.25..-2.35, v -0.45..3.7, stepped): a low flat-roofed box (roof 3.38) against the west wall
#     (white panelled walk-in / service box on the parking-lot side).
#   ROOF: five rooftop units (tops 5.55-5.65) and small vents along the south parapet.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_400", "CRAIG_400", "CRAIG_400_MASSING"

OX, OY, TH = -314.244, 8.835, 4.875
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 6.30


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 6.30) ----------------
# Outer faces (points with h 4.2-5.4, src/prof.py + edge scans):
#   E (S Craig St) 29.5 (max u 29.4-29.77 per 1 m band; the 0.5 m front parapet coping p50 4.97-5.03 at u 28.9-29.4)
#   W -2.35 (min u -2.03..-2.27 for v -1..7.5; coping p50 4.93 at u -2.2)
#   S -0.60 (party wall with way/324870286, whose roof is h 3.0-3.1 from v -0.75 south; coping 5.03 at v -0.6..-0.4)
#   N 12.0 (coping 4.86-5.01 at v 11.8-12.0; street-tree crowns over Filmore St beyond, h 6-9)
#   NW notch: west face u 1.45 (p5 1.50) for v > 8.05 (min u jumps from -1.73 at v 7.8 to 1.88 at v 8.2)
#   NE porch cut: parapets at u 26.1-26.5 (h 4.9-5.1) and v 8.9-9.2 (h 4.9-5.3); lower roof 3.5-3.9 beyond.
E_FACE, W_FACE, S_FACE, N_FACE = 29.50, -2.35, -0.60, 12.00
NOTCH_U, NOTCH_V = 1.45, 8.05
CUT_U, CUT_V = 26.65, 9.25
# Main roof: p50 4.56-4.58 over every 0.25 m band from v 0.25 to 11.25 (min 4.49, max 4.62 off the units).
ROOF, COPING = 4.57, 5.00
PARA, PARA_E = 0.35, 0.50

# Porch (NE corner): roof p50 3.6 (3.4-3.9) over u 26.75..29.3, v 9.4..12.6; the S Craig fascia u 29.2..29.9,
#   v 9.6..12.6 tops 4.4-4.5; the roof runs ~0.5 m past the north wall line (v 12.1-12.6 at 3.4-3.7).
PORCH_TOP = 3.60
FASCIA = (29.15, 29.75, CUT_V, 12.50, 2.90, 4.45)
CANOPY = (CUT_U, 29.15, N_FACE, 12.50, 3.30, 3.65)

# West annex (h 2.9-3.8 west of the west wall): u -5.25..-2.35 for v -0.45..1.9, u -4.35..-2.35 for v 1.9..3.7;
#   roof p50 3.38 (p10 3.22, p90 3.46).
ANNEX_POLY = [(-5.25, -0.45), (W_FACE, -0.45), (W_FACE, 3.70), (-4.35, 3.70), (-4.35, 1.90), (-5.25, 1.90)]
ANNEX_TOP = 3.38

# Rooftop units (clusters of h > 4.85 on the roof, 0.25 m cells; boxes grown 0.1 m for cell binning):
#   RTU_1 u 12.75..15.0 v 0.25..1.75 p90 5.65   RTU_2 u 15.75..17.25 v 2.75..5.25 p90 5.61
#   RTU_3 u 5.75..7.25 v 6.25..8.75 p90 5.59    RTU_4 u 19.5..21.5 v 8.0..9.5 p90 5.64
#   RTU_5 u -0.25..1.0 v 2.5..3.75 p90 5.56
#   vents on the S parapet: u -1.25..-0.25 v 0..0.75 5.75; u 0.75..1.5 v 0.25..0.75 5.83; u 6.0..7.0 v 0.25..1.0 5.65;
#   u 8.75..9.5 v 0..0.75 5.69; small curbs u 7.5..8.5 v 1.75..2.75 5.44; u 2.5..3.0 v 1.75..2.75 5.48.
UNITS = {
    "M_RTU_1": (12.65, 15.10, 0.15, 1.85, 5.65),
    "M_RTU_2": (15.65, 17.35, 2.65, 5.35, 5.60),
    "M_RTU_3": (5.65, 7.35, 6.15, 8.85, 5.59),
    "M_RTU_4": (19.40, 21.60, 7.90, 9.60, 5.64),
    "M_RTU_5": (-0.35, 1.10, 2.40, 3.85, 5.56),
    "M_Vent_1": (-1.30, -0.20, 0.0, 0.80, 5.75),
    "M_Vent_2": (0.70, 1.55, 0.15, 0.80, 5.80),
    "M_Vent_3": (5.95, 7.05, 0.15, 1.05, 5.62),
    "M_Vent_4": (8.70, 9.55, 0.0, 0.80, 5.66),
    "M_Curb_5": (7.45, 8.55, 1.70, 2.80, 5.42),
    "M_Curb_6": (2.45, 3.05, 1.70, 2.80, 5.46),
}

# Not modelled (NOTES.md): street-tree crowns along Filmore St (v 12-17, h 6-9.4) and S Craig St, a vehicle at the
#   S Craig curb (u 32.5-35.5, h 3.0-3.4), the red awnings on S Craig (u 29.5-30.2, h 2.4-3.0, facade pass).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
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


MAIN_POLY = [(W_FACE, S_FACE), (E_FACE, S_FACE), (E_FACE, CUT_V), (CUT_U, CUT_V), (CUT_U, N_FACE),
             (NOTCH_U, N_FACE), (NOTCH_U, NOTCH_V), (W_FACE, NOTCH_V)]
PORCH_POLY = [(CUT_U, CUT_V), (E_FACE, CUT_V), (E_FACE, N_FACE), (CUT_U, N_FACE)]

# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (S Craig sidewalk 5.79 at the south end,
# rising to 6.15 at Filmore; Filmore 6.25 (E) .. 6.85 (W); the west lot ~6.95).
_g = ring_ground(MAIN_POLY) + ring_ground(ANNEX_POLY)
Z_GROUND_MIN = min(_g)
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
    "MAT_BrickRed": ((0.36, 0.13, 0.09, 1), 0.9, 0.0),           # walls, parapets: red brick
    "MAT_RoofMembraneLight": ((0.62, 0.62, 0.60, 1), 0.85, 0.0),  # flat roofs (light grey / white membrane)
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),          # rooftop units, vents
    "MAT_PaintWhite": ((0.80, 0.80, 0.78, 1), 0.7, 0.0),         # porch sign fascia, annex walls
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


def offset_ring(poly, offs):
    """Inset a CCW polygon: edge k moves inward by offs[k]; vertices are the intersections of adjacent offset lines."""
    n = len(poly)
    lines = []
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        du, dv = (u1 - u0) / L, (v1 - v0) / L
        iu, iv = -dv, du                                   # inward (left) normal
        lines.append(((u0 + iu * offs[k], v0 + iv * offs[k]), (du, dv)))
    out = []
    for k in range(n):
        (pa, da), (pb, db) = lines[k - 1], lines[k]
        den = da[0] * db[1] - da[1] * db[0]
        t = ((pb[0] - pa[0]) * db[1] - (pb[1] - pa[1]) * db[0]) / den
        out.append((pa[0] + da[0] * t, pa[1] + da[1] * t))
    return out


def loft(name, poly, rings, mats, mat_fn, cap_mat):
    """Closed solid: rings = [(h, per-edge insets)], bottom ring first; base cap + top cap."""
    bm = bmesh.new()
    rv = []
    for h, offs in rings:
        pts = offset_ring(poly, offs)
        rv.append([bm.verts.new((*G(u, v), Z(h))) for u, v in pts])
    n = len(poly)
    f = bm.faces.new(rv[0][::-1])
    f.material_index = 0
    for r in range(len(rings) - 1):
        a, b = rv[r], rv[r + 1]
        for k in range(n):
            f = bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
            f.material_index = mat_fn(r, k)
    f = bm.faces.new(rv[-1])
    f.material_index = cap_mat
    return finish(name, bm, mats)


def box(name, u0, u1, v0, v1, h0, h1, mats, top_mat=0, side_mat=0):
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), Z(h0))) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    b = [bm.verts.new((*G(u, v), Z(h1))) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    f = bm.faces.new(a[::-1])
    f.material_index = side_mat
    f = bm.faces.new(b)
    f.material_index = top_mat
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = side_mat
    return finish(name, bm, mats)


# ---- main block: brick walls to the coping, parapet, flat roof (one closed loft) ----
# edges: 0 S (party wall), 1 E (S Craig St), 2 porch-cut S side, 3 porch-cut W side, 4 N (Filmore St),
#        5 notch W face, 6 notch S face, 7 W (parking lot)
para = [PARA, PARA_E, PARA, PARA, PARA, PARA, PARA, PARA]
main_rings = [(hb, [0.0] * 8), (COPING, [0.0] * 8), (COPING, para), (ROOF, para)]
# ring 0->1 outer walls (brick), 1->2 coping top (brick), 2->3 parapet inner face (brick); roof cap membrane
loft("M_Main", MAIN_POLY, main_rings, ["MAT_BrickRed", "MAT_RoofMembraneLight"], lambda r, k: 0, 1)

# ---- corner entrance porch (closed placeholder solid, lower roof) + S Craig sign fascia + Filmore overhang ----
loft("M_Porch", PORCH_POLY, [(hb, [0.0] * 4), (PORCH_TOP, [0.0] * 4)],
     ["MAT_BrickRed", "MAT_RoofMembraneLight"], lambda r, k: 0, 1)
box("M_PorchFascia", *FASCIA, ["MAT_PaintWhite"])
box("M_PorchCanopy", *CANOPY, ["MAT_PaintWhite", "MAT_RoofMembraneLight"], top_mat=1)

# ---- west annex (low flat-roofed service box) ----
loft("M_Annex_W", ANNEX_POLY, [(hb, [0.0] * 6), (ANNEX_TOP, [0.0] * 6)],
     ["MAT_PaintWhite", "MAT_RoofMembraneLight"], lambda r, k: 0, 1)

# ---- rooftop units and vents (bottoms buried 0.1 m in the roof) ----
for nm, (u0, u1, v0, v1, top) in UNITS.items():
    box(nm, u0, u1, v0, v1, ROOF - 0.1, top, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
