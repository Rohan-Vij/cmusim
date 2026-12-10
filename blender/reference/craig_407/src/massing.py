# 407 S. Craig St. (OSM way/44157443, CMU map code 4SC) massing for CMU Sim. Re-runnable; rebuilds
# CRAIG_407 > CRAIG_407_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_407.blend \
#       --python blender/reference/craig_407/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_407/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 5.80; src/map.py prints height maps,
# src/edges.py wall extents, src/prof2.py cross-wall profiles; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (-266.0, -8.75) (the OSM SW corner), rotated TH = 5.0 deg (the lidar wall
#       lines are straight in G to +-0.15 m). u = dx cos + dy sin (+u = E, away from S Craig St; the street front is
#       the WEST face, u = 1.0), v = -dx sin + dy cos (+v = N, toward 317-319 S Craig; -v = S, toward 411 S Craig).
#   All heights below are h = z - 5.80 (the median bare-earth level of ref.json); Z = 5.80 + h.
# Building: a two-storey flat-roofed commercial block, painted white (stucco / painted masonry) on the S Craig St
#   front, brick at the rear (E). It shares its S wall with 411 S Craig (Grapow, roof 7.15-7.25) and the W part of its
#   N wall with 317-319 S Craig (brick Victorian, taller). Flat membrane roof with a low parapet, a large south-tilted
#   solar array on a white-skirted rack along the middle, and four rooftop units.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_407", "CRAIG_407", "CRAIG_407_MASSING"

OX, OY, TH = -266.0, -8.75, 5.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 5.80


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 5.80) ----------------
# Outer faces (edges.py, roof / parapet returns h 7.4-8.3):
#   W (S Craig St front) 1.0: min u 0.83-1.27 per 1 m strip (the 0.1..-1.4 returns at v 6-9.5 are the street tree's
#     crown, confirmed in Street View Sep 2026); E (rear) 39.65: max u 39.33-39.68; S (party wall with 411) -1.25:
#     min v -1.03..-1.41 (411's own roof is 7.15-7.25 south of it); N 14.45: max v 14.05-14.52 (the 15.5-16 returns
#     at u 19-25 are 317-319's lower rear roof, which abuts). The OSM outline (u 0..37.9, v 0..15.5) is ~1.2 m north
#     and ~1.8 m short at the east; the model follows the lidar.
W_, E_, S_, N_ = 1.00, 39.65, -1.25, 14.45

# Roof membrane plane (lstsq over 5,598 interior returns, median |res| 0.04 m): h = 7.72 + 0.00206 u - 0.00716 v,
#   i.e. 7.73 at the SW corner, 7.80 at the SE, 7.63 at the NW. Parapet coping 7.97 (S p75 7.91 / p90 8.00, N p75 7.86 /
#   p90 7.98, E p50 7.94, W p75 7.95); taken 0.30 m wide.
PARA_TOP, PARA_W = 7.97, 0.30


def roof(u, v):
    return 7.72 + 0.00206 * u - 0.00716 * v


# Solar array (prof2.py along v over u 12..28; edges.py h > 9.5): u 9.55 .. 31.20; the panel plane rises north from its
#   low edge at v 1.75 / h 9.15 to v 7.40 / h 12.27 (0.555 per m, 29 deg; p50 9.35 @2.12, 10.51 @4.12, 11.58 @6.12,
#   12.19 @7.12); a flat cap to the vertical north skirt at v 7.85 (white sheet in Google 3D). Returns through the
#   panels (p10 6.0-7.5) show it is a rack, not a solid block: the facade pass models panels + skirt, the massing keeps
#   it closed so it shades.
ARR_U0, ARR_U1 = 9.55, 31.20
ARR_V_LO, ARR_H_LO, ARR_V_HI, ARR_H_HI, ARR_V_N = 1.75, 9.15, 7.40, 12.27, 7.85

# Rooftop units (map.py 0.5 m max; box queries p50 / p90):
#   R1 u 3.0..8.85, v 8.9..12.4 (p50 9.01, p90 9.24) + a lower W piece u 3.0..6.0 to v 12.95
#   R2 u 5.5..8.4, v -0.1..4.2 (p50 9.01, p90 9.18) + a duct u 3.85..5.5, v 1.35..2.25 (9.05-9.15)
#   R3 (E, the big HVAC) low tier u 32.1..37.5, v 0.05..2.6 (9.5-9.6); high tier u 32.25..37.5, v 1.25..2.6 (10.28-10.48);
#      S return u 34.5..37.5, v 2.6..4.75 (9.4-9.5)
#   R4 vent u 34.5..35.45, v 8.55..12.0 (8.80-9.09)
#   R5 curb u 34.0..36.2, v 4.75..7.0 (top ~8.45; added after review)
UNITS = [
    ("M_RTU_1", 3.00, 8.85, 8.90, 12.40, 9.15),
    ("M_RTU_1b", 3.00, 6.00, 12.40, 12.95, 9.05),
    ("M_RTU_2", 5.50, 8.40, -0.10, 4.20, 9.10),
    ("M_Duct_2", 3.85, 5.50, 1.35, 2.25, 9.05),
    ("M_RTU_3", 32.10, 37.50, 0.05, 2.60, 9.55),
    ("M_RTU_3_hi", 32.25, 37.48, 1.25, 2.60, 10.40),     # u1 inset 0.02 off M_RTU_3's E face (review)
    ("M_RTU_3_s", 34.50, 37.50, 2.60, 4.75, 9.45),
    ("M_Vent_4", 34.50, 35.45, 8.55, 12.00, 8.95),       # v1 11.1 -> 12.0: its returns run to v 12 (review)
    # R5 curb / unit north of the SE fan box (review: lidar +0.6..0.8 over the roof at u 34-36, v 5-7; worst verify
    #   cells (-232,1) +0.67, (-231,1) +0.60, (-232,6) +0.63); starts 0.02 north of M_RTU_3_s to avoid a shared face
    ("M_Curb_5", 34.00, 36.20, 4.77, 7.00, 8.45),
]

# Not modelled (NOTES.md): the street trees on S Craig St (u -6..1, h 4-8.4), skylights flush with the roof, 411's
#   roof units at u 34-37 / v -2.3.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


POLY = [(W_, S_), (E_, S_), (E_, N_), (W_, N_)]   # CCW; edges 0 S, 1 E, 2 N, 3 W (S Craig St)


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


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (S Craig St sidewalk 5.0-5.5, falling S;
# the rear alley 5.9-6.2).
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
    "MAT_PaintedMasonry": ((0.80, 0.79, 0.76, 1), 0.85, 0.0),   # walls (white-painted front; the facade pass splits brick)
    "MAT_RoofMembraneLight": ((0.62, 0.62, 0.60, 1), 0.9, 0.0),  # flat roof (light grey / white membrane)
    "MAT_SolarPanel": ((0.06, 0.09, 0.16, 1), 0.25, 0.3),       # PV panel plane
    "MAT_WhiteMetal": ((0.82, 0.83, 0.83, 1), 0.5, 0.3),        # array skirt / ends, rooftop units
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


def prism_u(name, u0, u1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: polygon prof [(v, h), ...] (counter-clockwise in v-h) extruded along u from u0 to u1."""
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


def box(name, u0, u1, v0, v1, h0, h1, mats, top_mat=0, side_mat=0):
    return prism_u(name, u0, u1, [(v0, h0), (v1, h0), (v1, h1), (v0, h1)], mats,
                   cap_mat=side_mat, mat_of_edge=lambda i: top_mat if i == 2 else side_mat)


# ---- main block: walls to the parapet coping, 0.30 m parapet, sloped membrane roof (one closed loft) ----
rings = [(hb, [0.0] * 4), (PARA_TOP, [0.0] * 4), (PARA_TOP, [PARA_W] * 4), (roof, [PARA_W] * 4)]
loft("M_Main", POLY, rings, ["MAT_PaintedMasonry", "MAT_RoofMembraneLight"], lambda r, k: 0, 1)

# ---- solar array (closed wedge: panel plane S, flat cap, white skirt N and on the ends; bottom buried 0.15 m) ----
hr = roof(ARR_U0, ARR_V_LO) - 0.15
prism_u("M_SolarArray", ARR_U0, ARR_U1,
        [(ARR_V_LO, hr), (ARR_V_N, hr), (ARR_V_N, ARR_H_HI), (ARR_V_HI, ARR_H_HI), (ARR_V_LO, ARR_H_LO)],
        ["MAT_WhiteMetal", "MAT_SolarPanel"], cap_mat=0, mat_of_edge=lambda i: 1 if i == 3 else 0)       # edge 3 = the panel plane

# ---- rooftop units (bottoms buried 0.15 m in the roof) ----
for nm, u0, u1, v0, v1, top in UNITS:
    box(nm, u0, u1, v0, v1, roof(u0, v0) - 0.15, top, ["MAT_WhiteMetal"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
