# S Craig St storefront, Caliban Book Shop (OSM way/324870284, retail, NOT CMU) massing for CMU Sim. Re-runnable;
# rebuilds CRAIG_410 > CRAIG_410_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_410.blend \
#       --python blender/reference/craig_410/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_410/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 6.05 and prints a height map; NOTES.md has the
# tables and the per-strip edge / profile results).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (-312.031, -17.05) (the OSM SW corner), rotated TH = 4.7 deg (the OSM long
#       sides and the lidar wall lines run along it). u = dx cos + dy sin (+u = E, toward S Craig St; the street front
#       is the EAST face, u = 29.5), v = -dx sin + dy cos (+v = N, toward the white two-storey Phantom of the Attic
#       building; -v = S, toward the A2 Tacos y Tequila / Rose Tea block).
#   All heights below are h = z - 6.05 (the median bare-earth level of ref.json); Z = 6.05 + h.
# Building: a one-storey flat-roofed shop, 29 m deep and 14.9 m wide, on the west side of S Craig St (Caliban Book Shop
#   and Karen's Book Row). Party walls N and S; the rear (W) faces a car park that sits ~1.1 m above the sidewalk.
#   Dark membrane roof with white-sealed seams around flush skylight curbs, three small rooftop units along the S edge,
#   and a raised box (sign wall / parapet) behind the navy storefront fascia in the middle of the front.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_410", "CRAIG_410", "CRAIG_410_MASSING"

OX, OY, TH = -312.031, -17.05, 4.7
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 6.05


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 6.05) ----------------
# Outer faces (roof returns h 2.3-2.95 per 1 m strip):
#   W (rear) 0.95: min u 0.83-1.14 over v 0..13 (OSM 0.0).
#   E (S Craig St front) 29.50: max u 29.3-29.6 where the street trees leave the wall clear (v 0-1, 10-13.5); the
#     returns beyond (u 30-35, h 4.5-9) are the S Craig St street-tree crowns (Street View Sep 2026).
#   S -0.40: roof p50 2.47-2.57 at v -0.25, mixed 2.1-2.3 at v -0.5; the S neighbour's (way/324870282) own N parapet
#     is at v -1.0..-0.6 (h 3.7-4.1) and its roof at h 3.2-3.8. At u 1..6 (no neighbour) the same -0.4 edge holds.
#   N 14.45: max v 14.1-14.47 over u 8..26 (OSM 14.62). The h 8.2-9.5 returns from v 13.3 north are the eave of the
#     two-storey neighbour (way/324870286#auto1), which overhangs our roof edge; at u 0..6 the neighbour's low rear
#     ell (auto0, same roof level) continues north, so the lidar cannot split the line there: the model keeps 14.45.
W_, E_, S_, N_ = 0.95, 29.50, -0.40, 14.45

# Roof membrane plane (lstsq over 3,875 interior returns, median |res| 0.031 m): h = 2.589 + 0.00035 u - 0.00017 v,
#   i.e. flat at 2.59 (Z 8.64). Edge strips p75-p90 2.61-2.67: a low coping, taken 2.68 and 0.25 m wide.
PARA_TOP, PARA_W = 2.68, 0.25


def roof(u, v):
    return 2.589 + 0.00035 * u - 0.00017 * v


# Raised front box (u 26.3..30, h 3.5-4.3: u p1 26.93 / p99 29.42, v p1 3.34 / p99 9.90, h p10 3.85 p50 3.89 p90 3.96):
#   flush with the front wall. In Street View it is the grey rendered wall that rises behind the navy fascia over the
#   middle storefront bay.
FRONT_BOX = (27.00, E_, 3.50, 9.80, 3.92)

# Rooftop units along the S edge (box queries h 3.5-4.4, u/v p2..p98, top p50 4.02-4.05 / p90 4.08-4.10). Google 3D shows
#   three grey boxes on the S edge of the roof.
UNITS = [
    ("M_RTU_1", 3.55, 4.80, 0.10, 1.95, 4.07),
    ("M_RTU_2", 10.90, 12.10, 0.35, 2.05, 4.07),
    ("M_RTU_3", 21.50, 22.75, 0.45, 2.30, 4.07),
    # two vent stubs, a handful of returns each (u 5.3-5.5 v 5.7-5.8 h 3.72-3.86; u 8.8 v 8.5 h 3.90-3.93); the DSM cells
    #   over them read 9.07 / 9.15 (+0.4 / +0.5 over the roof), the two largest roof residuals before they were added
    ("M_Vent_1", 5.20, 5.70, 5.55, 6.00, 3.85),
    ("M_Vent_2", 8.55, 9.00, 8.30, 8.70, 3.90),
]

# Not modelled (NOTES.md): the flush skylight curbs (not in the lidar), the street trees.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


# NW notch (0.25 m slices): over u 1..5.9 the roof returns stop at v 13.2-13.45 and there are no returns > 1.5 m above
#   ground north of it to v 15.5 (an open areaway between us and the neighbour's low rear ell, way/324870286#auto0);
#   a 3.1-3.4 high wall/fence runs along u 0.8-1.4 there. At u 6.1-7.8, v 13.75-14 the returns run vertically from
#   h 2 to h 8: the west face of the two-storey neighbour, which closes the notch on the east. From u 6.05 east our roof
#   reaches v 14.1-14.45.
NOTCH_U, NOTCH_V = 6.05, 13.40
POLY = [(W_, S_), (E_, S_), (E_, N_), (NOTCH_U, N_), (NOTCH_U, NOTCH_V), (W_, NOTCH_V)]
# CCW; edges 0 S, 1 E (S Craig St), 2 N, 3 notch E side, 4 notch S side, 5 W (rear)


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


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (S Craig St sidewalk 5.1-5.5, rising N;
# the rear car park 6.25-6.65).
_g = ring_ground(POLY)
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
    "MAT_PaintedMasonry": ((0.62, 0.61, 0.58, 1), 0.85, 0.0),   # walls (grey render / painted block; facade pass splits)
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),  # flat roof (dark membrane, white-sealed seams)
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
    """Closed solid: rings = [(h or f(u, v), per-edge insets)], bottom ring first; base cap + top cap."""
    bm = bmesh.new()
    rv = []
    for h, offs in rings:
        pts = offset_ring(poly, offs)
        rv.append([bm.verts.new((*G(u, v), Z(h(u, v) if callable(h) else h))) for u, v in pts])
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


# ---- main block: walls to the coping, 0.25 m coping ring, flat membrane roof (one closed loft) ----
NE = len(POLY)
rings = [(hb, [0.0] * NE), (PARA_TOP, [0.0] * NE), (PARA_TOP, [PARA_W] * NE), (roof, [PARA_W] * NE)]
loft("M_Main", POLY, rings, ["MAT_PaintedMasonry", "MAT_RoofMembraneDark"], lambda r, k: 0, 1)

# ---- raised front box over the middle bay (front face 0.02 m behind the main front to avoid a shared face; bottom
#      buried 0.15 m in the roof) ----
u0, u1, v0, v1, top = FRONT_BOX
box("M_FrontBox", u0, u1 - 0.02, v0, v1, roof(u0, v0) - 0.15, top,
    ["MAT_PaintedMasonry", "MAT_RoofMembraneDark"], top_mat=1)

# ---- rooftop units (bottoms buried 0.15 m in the roof) ----
for nm, a0, a1, b0, b1, t in UNITS:
    box(nm, a0, a1, b0, b1, roof(a0, b0) - 0.15, t, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()
