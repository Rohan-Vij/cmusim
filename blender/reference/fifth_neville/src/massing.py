# Fifth Neville Apartments (4705 Fifth Ave at N Neville St / OSM way/545283450) massing for CMU Sim.
# Re-runnable; rebuilds FIFTH_NEVILLE > FIFTH_NEVILLE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_neville.blend \
#       --python blender/reference/fifth_neville/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/fifth_neville/ref.json with
# src/fit.py (grid / edge / hist modes in the building grid) and src/zgrid.py (DSM - DEM); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.70 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs east (along Fifth Ave), v north (up N Neville St).
#       Every OSM edge is axis-aligned in G to < 0.05 deg.
# Building: red-brick L-shaped apartment block (c. 1950; CMU Housing bought it in Dec 2018), a lower level plus
# six storeys, flat roof with a low brick parapet. S bar along Fifth Ave, E wing running north on the E side;
# a stack of open balconies with a flat roof slab at the E end of the Fifth Ave face, over the main entrance.
# Behind it (not in OSM) a one-level parking deck fills the inside of the L.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "fifth_neville", "FIFTH_NEVILLE", "FIFTH_NEVILLE_MASSING"

TH = 5.70
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Roof outline (fit.py edge, roof points z 20-30, per-1 m slice extremes, p50 [p10..p90]); the wall-face returns
# (z 8-21) sit on the same lines to < 0.1 m, so the brick plane is flush with the roof edge / parapet:
#   S face (Fifth Ave)       v 261.37 [261.29..261.55]   (OSM 263.16: the OSM outline sits 1.8 m north)
#   W face (N Neville St)    u -97.49 [-97.62..-97.38]   (OSM -96.55)
#   E face                   u -59.30 [-59.49..-59.19]   (OSM -60.60)
#   S bar N face (rear)      v 275.00 [274.92..275.04]   (OSM 276.03)
#   E wing W face            u -72.85 [-72.96..-72.64]   (OSM -73.57)
#   E wing N face            v 299.62 [299.57..299.75]   (OSM 300.53)
U_W, U_E, V_S, V_SN, U_EW, V_N = -97.50, -59.30, 261.40, 275.00, -72.85, 299.65
L_RING = [(U_W, V_S), (U_E, V_S), (U_E, V_N), (U_EW, V_N), (U_EW, V_SN), (U_W, V_SN)]   # CCW
# Roof (hist over the S bar and the E wing): membrane p50 22.80 on both; the edge strip reads 23.0-23.5
#   (p50 23.42): a ~0.6 m brick parapet with a coping.
Z_ROOF, Z_PARAPET, PARAPET_W = 22.80, 23.40, 0.35

# Balcony stack at the E end of the S face (Street View: open balconies on six floors with a flat roof slab, the
#   main entrance stair + ramp under it): roof slab top 22.66 (p50 of 147 returns, p5 22.62), u -69.38..-61.89,
#   v 259.05 (S edge, p50 of the 8 to 23 m returns) .. the S face. The slabs and railings below are the facade pass.
BALC = (-69.38, -61.88, 259.05, V_S + 0.10, 22.30, 22.66)

# Rooftop (z > 24.5 returns, p1/p99 extents):
#   A  S bar W bulkhead / brick chimney     u -85.5..-82.5,  v 269.0..272.9, top p95 26.0 (hollow top in imagery)
#   C  central penthouse at the wing junction: u -71.0..-65.6, v 269.0..273.6, top p50 28.32
#        its W third is higher (u -71.0..-69.3, z 29.1-29.5) and carries a tall brick chimney
#        (u -70.0..-68.5, v 272.3..273.6, max 30.53); a low step on its E side (u -65.6..-64.6, v 269.8..272.6, z 25.1)
#   E  E wing bulkhead / chimney           u -70.0..-67.0,  v 287.0..290.2, top p95 26.05
ROOFTOP = [
    ("M_RoofBulkheadW", -85.50, -82.45, 269.05, 272.90, 25.95),
    ("M_Penthouse", -71.00, -65.60, 269.05, 273.60, 28.30),
    ("M_PenthouseHigh", -71.00, -69.30, 269.05, 273.60, 29.35),
    ("M_Chimney", -70.00, -68.50, 272.30, 273.60, 30.45),
    ("M_PenthouseStep", -65.60, -64.60, 269.80, 272.60, 25.10),
    ("M_RoofBulkheadE", -70.00, -67.00, 287.00, 290.20, 25.95),
]

# Parking deck inside the L (not in OSM): a one-level deck with striped parking on top (Maps 3D), slab top p50 6.98
#   (979 of 1593 returns at 6.75-7.0), ~2.4 m above the surrounding ground; brick/concrete parapet ~1.0 m (returns
#   7.75-8.5 along the S, W and E edges). Edges: S v 280.38 [280.33..280.51], N v 303.10 [302.99..303.16],
#   W u -95.60 [-95.80..-95.46], E u -76.50 [-76.67..-76.40]. A 5.4 m driveway separates it from the S bar
#   (lidar empty v 275.0-280.4) and a 3.6 m walk from the E wing (empty u -76.5..-72.85). Its lower level opens to
#   the N Neville St ramp (Street View, Mar 2025).
DECK = (-95.60, -76.50, 280.40, 303.10)
Z_DECK, Z_DECK_PARAPET, DECK_PW = 6.98, 8.00, 0.30

# Not modelled (NOTES.md): Fifth Ave street trees in front of the S face (returns 5-15 m at v 255-260), the tree
#   crown at the SE corner (u -58.5..-56, z 20-21), the entrance stair / ramp walls under the balconies, cars on
#   the deck, the neighbour row-house rear N of the deck (v > 303.5, z 10).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.85, 0.0),        # walls, parapet, chimneys: red-brown brick
    "MAT_RoofMembrane": ((0.36, 0.34, 0.31, 1), 0.9, 0.0),     # dark weathered membrane (imagery), shared name
    "MAT_Concrete": ((0.62, 0.61, 0.58, 1), 0.85, 0.0),        # balcony roof slab, parking deck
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


def add_mesh(name, verts, faces, mats, face_mats=None):
    """verts in world xyz; faces = vertex index loops; face_mats = material slot per face (default 0)."""
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for k, f in enumerate(faces):
        face = bm.faces.new([bv[i] for i in f])
        face.material_index = face_mats[k] if face_mats else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [p[2] for p in verts]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def prism(name, ring_uv, z0, z1, wall, top, bottom=None):
    """closed vertical prism over a (possibly concave) CCW ring in grid G; slot 0 walls, 1 top, 2 bottom."""
    n = len(ring_uv)
    verts = [(*G(u, v), z0) for u, v in ring_uv] + [(*G(u, v), z1) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_BrickRed", top="MAT_BrickRed"):
    return prism(name, rect(u0, u1, v0, v1), z0, z1, wall, top)


def inset(ring, d):
    """offset a CCW orthogonal ring inward by d (edge lines shifted left of travel, re-intersected)."""
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L          # left normal = inward for CCW
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


def ring_wall(name, outer, d, z0, z1, mat):
    """closed parapet ring: outer ring, inward offset by d, from z0 to z1."""
    inner = inset(outer, d)
    n = len(outer)
    V = ([(*G(u, v), z0) for u, v in outer] + [(*G(u, v), z1) for u, v in outer] +
         [(*G(u, v), z0) for u, v in inner] + [(*G(u, v), z1) for u, v in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])      # outer face
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])      # inner face
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])      # top
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])      # bottom
    return add_mesh(name, V, F, [mat])


# ---- main block: one L prism (ground -> roof membrane), parapet ring on the roof edge ----
z_ground = ground_min([G(u, v) for u, v in L_RING]) - 1.0
prism("M_Block", L_RING, z_ground, Z_ROOF, "MAT_BrickRed", "MAT_RoofMembrane")
ring_wall("M_Parapet", L_RING, PARAPET_W, Z_ROOF - 0.10, Z_PARAPET, "MAT_BrickRed")

# ---- balcony stack roof slab ----
bu0, bu1, bv0, bv1, bz0, bz1 = BALC
box("M_BalconyRoof", bu0, bu1, bv0, bv1, bz0, bz1, "MAT_Concrete", "MAT_Concrete")

# ---- rooftop bulkheads, penthouse, chimney ----
for nm, u0, u1, v0, v1, zt in ROOFTOP:
    box(nm, u0, u1, v0, v1, Z_ROOF - 0.10, zt)

# ---- parking deck ----
du0, du1, dv0, dv1 = DECK
z_deck_ground = ground_min([G(u, v) for u, v in rect(*DECK)]) - 1.0
box("M_ParkingDeck", du0, du1, dv0, dv1, z_deck_ground, Z_DECK, "MAT_Concrete", "MAT_Concrete")
ring_wall("M_DeckParapet", rect(*DECK), DECK_PW, Z_DECK - 0.10, Z_DECK_PARAPET, "MAT_Concrete")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "Z_DECK_GROUND", round(z_deck_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
