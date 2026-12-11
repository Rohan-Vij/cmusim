# Winthrop St. outbuilding (OSM way/543159701, Google label "4626-4628", behind 4626-4630 Winthrop St on Spring Way)
# massing for CMU Sim. Re-runnable; rebuilds WINTHROP_AUX > WINTHROP_AUX_MASSING, runs the lidar check, saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/winthrop_aux.blend \
#       --python blender/reference/winthrop_aux/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json with src/ugrid.py (max-z grid) and
# src/edges.py (outermost roof-level returns per strip). TH = 4.5.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +4.5 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs east (larger u = away from Spring Way), v runs north
#       (larger v = toward Winthrop St). The W, N and E walls are axis-aligned in G; the S wall is a diagonal.
# Building: a single flat-roofed red-brick block (two storeys' height, ~7.4 m), parapet with metal coping all round,
# blank ivy-covered W wall on Spring Way. Plan is a quadrilateral: W wall, N wall, E wall and a long
# diagonal SSE wall running from the SW corner up to the E wall (the lot line along the Filmore St backyards).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "winthrop_aux", "WINTHROP_AUX", "WINTHROP_AUX_MASSING"

TH = 4.5
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls = outermost parapet returns (edges.py, 1 m strips):
#   W (Spring Way) u -165.40 (strip minima -165.38..-165.51 for v 77-83, -165.02..-165.39 for v 84-89)
#   N v 90.00 (strip maxima 89.80..90.10)
#   E u -153.65 (strip maxima -153.59..-154.00 for v 83-89; strips v 80-82 reach -152.5 through tree returns)
#   S diagonal through the outermost returns (u -159.75, 77.37) .. (u -153.75, 80.87): slope 0.59,
#     v = 80.90 + 0.59 (u + 153.65). Trees (crowns 10-13 m) hide the west part of the diagonal; the SW corner
#     returns at v 74.1-74.6 on u -166..-165 (ugrid 7.4-7.6) sit on the same line (73.98 at the W wall).
#   OSM (u -164.66..-154.28, v 75.17..89.69, diagonal 75.17 -> 81.65) is 0.75 m short on the W, 0.6 m short on
#   the E, 0.3 m short on the N and ~0.9 m north of the lidar diagonal.
# Export pass (review): the N wall moved in to v 89.85: its 113 wall-face returns have median v 89.84 / p95 89.99, so the
#   brick skin (WN + 0.10) lands on them at 89.95; the roof-edge returns (89.80-90.10) allow it.
WW, WN, WE = -165.40, 89.85, -153.65
DIAG_V0, DIAG_K = 80.90, 0.59


def v_diag(u):
    return DIAG_V0 + DIAG_K * (u - WE)


# Roof: flat membrane at 7.06 (inner returns p5..p95 6.91..7.20, 392 pts; slight fall to the S-centre, 6.8-6.9 at
# u -160, v 79-80). Parapet top (coping) 7.48 (W p50 7.48, E 7.43, N 7.44; 90th 7.51-7.54), one 0.5 m cell wide.
ROOF_Z, PARAPET_Z, PARAPET_W = 7.06, 7.48, 0.35

# Not modelled here (for the facade pass): a TV antenna on a mast near the W/N part of the roof (returns at 10.25-10.38
# over u -159.5..-158.15, v 85.55..87.0, and 8.1 below; Street View Nov 2020 from Spring Way shows the aerial);
# three low skylights and an orange roof hatch (Google top-down 2026), trees over the S diagonal.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def ground_min(pts_g, buf=1.0):
    us = [p[0] for p in pts_g]
    vs = [p[1] for p in pts_g]
    best = None
    u = min(us) - buf
    while u <= max(us) + buf:
        v = min(vs) - buf
        while v <= max(vs) + buf:
            x, y = G(u, v)
            i, j = int(round((x - X0) / C - 0.5)), int(round((y - Y0) / C - 0.5))
            if 0 <= i < NX and 0 <= j < NY:
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
            v += 0.5
        u += 0.5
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
    "MAT_Brick": ((0.42, 0.17, 0.12, 1), 0.85, 0.0),            # red brick, all four walls (Street View 2020)
    "MAT_RoofMembraneDark": ((0.20, 0.20, 0.21, 1), 0.9, 0.0),  # flat roof: dark membrane (Google top-down)
    "MAT_MetalCoping": ((0.78, 0.78, 0.76, 1), 0.5, 0.5),       # parapet coping: light/white metal (top-down)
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


def add_block(name, poly, z0, z1, mats, top_mat=0, side_mat=0, bottom_mat=0):
    n = len(poly)
    verts = [(*G(u, v), z0) for u, v in poly] + [(*G(u, v), z1) for u, v in poly]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [bottom_mat, top_mat]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(side_mat)
    return add_mesh(name, verts, faces, mats, fm)


def add_ring(name, outer, inner, z0, z1, mats):
    """Closed wall ring between two polygons of the same vertex count (CCW), from z0 to z1."""
    n = len(outer)
    verts = ([(*G(u, v), z0) for u, v in outer] + [(*G(u, v), z1) for u, v in outer]
             + [(*G(u, v), z0) for u, v in inner] + [(*G(u, v), z1) for u, v in inner])
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])                       # outer face
        faces.append([2 * n + j, 2 * n + i, 3 * n + i, 3 * n + j])  # inner face
        faces.append([n + i, n + j, 3 * n + j, 3 * n + i])       # top
        faces.append([i, 2 * n + i, 2 * n + j, j])               # bottom
    return add_mesh(name, verts, faces, mats)


# plan, CCW: SW corner (on the diagonal), SE corner (diagonal meets E wall), NE, NW
PLAN = [(WW, v_diag(WW)), (WE, v_diag(WE)), (WE, WN), (WW, WN)]


def inset(poly, d):
    """Inset a convex CCW polygon by d (offset every edge inward and intersect neighbours)."""
    n = len(poly)
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L                 # left normal = inward for CCW
        lines.append(((x0 + nx * d, y0 + ny * d), (x1 - x0, y1 - y0)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


z_ground = ground_min(PLAN) - 0.4

add_block("M_Main", PLAN, z_ground, ROOF_Z, ["MAT_Brick", "MAT_RoofMembraneDark"], top_mat=1)
add_ring("M_Parapet", PLAN, inset(PLAN, PARAPET_W), ROOF_Z - 0.05, PARAPET_Z, ["MAT_Brick"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("PLAN", [(round(u, 2), round(v, 2)) for u, v in PLAN])
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
