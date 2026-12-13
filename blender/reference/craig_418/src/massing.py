# 418 South Craig Street (Subway; OSM way/272917029, NOT CMU) massing for CMU Sim. Re-runnable; rebuilds
# CRAIG_418 > CRAIG_418_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_418.blend \
#       --python blender/reference/craig_418/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_418/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 5.43 and prints a height map; NOTES.md has the
# tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local grid: origin O = (-294.912, -36.072) (the OSM SE-of-rear / SW corner, at the Chase building's N wall),
#       rotated TH = 1.1 deg (the OSM N and S party lines run along it). u = dx cos + dy sin (+u = E, toward S Craig St),
#       v = -dx sin + dy cos (+v = N, toward Rose Tea Cafe / way/324870282; -v = S, toward the Chase building
#       way/853372508 at the Forbes Ave corner).
#   Heights h = z - 5.43 (the median bare-earth level of ref.json); Z = 5.43 + h.
# Building: a one-storey, flat-roofed, two-bay storefront on the west side of S Craig St between the three-storey
#   mansard Chase building (S) and the Rose Tea Cafe storefront (N), with which it shares a continuous roof. The
#   street front is skewed against the party walls (S Craig St runs ~4.9 deg east of north here) and the rear wall is
#   the slanted OSM line toward the rear yard / car park. Dark membrane roof draining west, a grey-siding fascia
#   parapet along the street, and a cluster of rooftop units.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_418", "CRAIG_418", "CRAIG_418_MASSING"

OX, OY, TH = -294.912, -36.072, 1.1
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 5.43


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 5.43) ----------------
# Front (S Craig St) = the outer face of the fascia parapet. Max u of roof-level returns (h 4.6-5.0) per 2 m strip:
#   v -1..1 14.1, 1..3 13.95, 3..5 13.9, 5..7 13.7, 7..9 13.55, 9..10.4 13.35: one straight line
#   u = 14.05 - 0.067 v (OSM puts it at u 12.92 -> 12.66, 1.1 m / 0.7 m too far west and less skewed).
FRONT_S, FRONT_N = 14.05, 13.35          # u of the front at v = 0 and v = 10.4
#   S party line v = 0 (OSM; the Chase building's N wall, whose cornice and chimney overhang our roof to v ~1.5).
#   N party line v = 10.4 (OSM; the roof runs on without a step into way/324870282, so the lidar cannot split it;
#     Street View Sep 2026 shows the brick pier between the Subway and Rose Tea Cafe bays there).
#   Rear: the slanted OSM line (0, 0) -> (-4.02, 10.43). Min u of roof returns: v 5.0 -2.0 (OSM -1.93), 5.5 -2.06
#     (-2.12), 6.5 -2.3 (-2.5), 7.5 -2.36..-2.8 (-2.9), 8.5 -3.0..-3.3 (-3.3); a tree hides it at v 0..5.
S_, N_ = 0.0, 10.4
REAR_S, REAR_N = (0.0, 0.0), (-4.02, 10.43)


def front_u(v):
    return FRONT_S + (FRONT_N - FRONT_S) * v / 10.4


def rear_u(v):
    return REAR_S[0] + (REAR_N[0] - REAR_S[0]) * v / REAR_N[1]


# Roof membrane plane (lstsq over 1,519 interior returns, outliers > 0.15 m dropped, median |res| 0.026 m):
#   h = 3.824 + 0.0388 u + 0.0047 v, i.e. 3.71 at the rear corner, 4.36 behind the parapet: drains west.
def roof(u, v):
    return 3.824 + 0.0388 * u + 0.0047 * v


# Front fascia parapet: the h 4.7-5.0 band 0.6 m deep behind the front line (0.25 m profiles: the step from the roof
#   to the band is at u 13.25 (v 0..3), 13.0 (v 5..9), 12.75 (v 9..10.4)). Tops p50/p90: south bay (v 0..5.2) 4.70 /
#   4.77, north bay (v 5.2..10.4) 4.88 / 4.96. Street View Sep 2026: grey horizontal siding fascias over each bay;
#   the south bay's slopes forward over a recessed storefront (no sign), the north bay's carries the SUBWAY letters.
PARA_D = 0.60
PARA = [(0.0, 5.2, 4.76), (5.2, N_, 4.93)]

# Rooftop units (h - roof > 0.6 in a 0.5 m map, then box queries; tops = p50 of the unit returns):
UNITS = [
    # (name, u0, u1, v0, v1, top above the roof plane). Connected components of the 0.25 m max(h - roof) raster
    # (> 0.5 m, Chase overhang masked), split by eye on the 0.25 m letter map; tops = p50 of the unit cells.
    ("M_RTU_1", -0.25, 0.95, 7.25, 10.30, 1.24),   # long unit along the N party line at the rear
    ("M_RTU_1b", 0.95, 2.20, 10.00, 10.35, 1.18),  # its return along the party line (continues north of 10.4)
    ("M_RTU_2", 3.15, 3.90, 6.85, 8.95, 1.17),    # raw points: roof level at u 2.95-3.08 and 3.91-4.21
    ("M_RTU_3", 4.85, 6.75, 8.30, 10.35, 0.90),    # continues as the neighbour's own unit north of 10.4
    ("M_RTU_4", 9.05, 10.00, 9.50, 10.35, 0.94),
    ("M_RTU_5", 8.20, 9.90, 3.00, 6.45, 1.20),     # the big unit in the white-curbed rectangle (Google top-down)
    ("M_RTU_6", 10.40, 11.10, 3.20, 4.10, 1.10),
    ("M_RTU_7", 3.20, 4.90, 2.40, 4.50, 0.88),
    ("M_RTU_8", 5.60, 7.40, 3.70, 4.95, 0.82),    # raw points: +0.87 at v 4.89, roof at v 5.01
    ("M_RTU_9", 7.40, 8.15, 3.05, 3.70, 0.85),
]
# Not modelled (NOTES.md): the Chase cornice / chimney over v 0..1.5 (theirs), the rear tree, the white roof curbs.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


POLY = [REAR_S, (FRONT_S, S_), (FRONT_N, N_), REAR_N]   # CCW: edge 0 S, 1 E (front), 2 N, 3 W (rear)


def ring_ground(poly, off=1.0):
    out = []
    n = len(poly)
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / L, -(u1 - u0) / L
        for t in range(21):
            f = t / 20
            out.append(dem_at(*G(u0 + (u1 - u0) * f + nu * off, v0 + (v1 - v0) * f + nv * off)))
    return out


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
    "MAT_PaintedMasonry": ((0.62, 0.61, 0.58, 1), 0.85, 0.0),   # walls (brick piers / grey siding; facade pass splits)
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),  # flat roof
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


def prism(name, poly, h0, h1, mats, top_mat=0, side_mat=0):
    """Closed prism over a CCW (u, v) polygon; h0 / h1 are numbers or f(u, v) (bottom / top)."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), Z(h0(u, v) if callable(h0) else h0))) for u, v in poly]
    b = [bm.verts.new((*G(u, v), Z(h1(u, v) if callable(h1) else h1))) for u, v in poly]
    n = len(poly)
    f = bm.faces.new(a[::-1])
    f.material_index = side_mat
    f = bm.faces.new(b)
    f.material_index = top_mat
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = side_mat
    return finish(name, bm, mats)


# ---- main block: walls to the roof plane, membrane roof sloping west ----
prism("M_Main", POLY, hb, roof, ["MAT_PaintedMasonry", "MAT_RoofMembraneDark"], top_mat=1)

# ---- front fascia parapet, one piece per bay (outer face 0.02 m behind the main front; bottom buried 0.15 m) ----
for k, (v0, v1, top) in enumerate(PARA):
    fu0, fu1 = front_u(v0) - 0.02, front_u(v1) - 0.02
    poly = [(fu0 - PARA_D, v0), (fu0, v0), (fu1, v1), (fu1 - PARA_D, v1)]
    prism(f"M_Parapet_{'SN'[k]}", poly, lambda u, v: roof(u, v) - 0.15, top, ["MAT_PaintedMasonry"])

# ---- rooftop units (bottoms buried 0.15 m in the roof; tops relative to the roof plane at the unit centre) ----
for nm, a0, a1, b0, b1, dh in UNITS:
    top = roof((a0 + a1) / 2, (b0 + b1) / 2) + dh
    prism(nm, [(a0, b0), (a1, b0), (a1, b1), (a0, b1)], lambda u, v: roof(u, v) - 0.15, top, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("corners W:", [tuple(round(c, 2) for c in G(*p)) for p in POLY])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()
