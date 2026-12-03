# Kappa Alpha Theta house (Greek Quad, Morewood Ave at Morewood Pl / OSM way/27630033) massing for CMU Sim.
# Re-runnable; rebuilds GREEK_HOUSE_27630033 > GREEK_HOUSE_27630033_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630033.blend \
#       --python blender/reference/greek_house_27630033/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/greek_house_27630033/ref.json
# (src/_uv.npy = the points in grid G; see NOTES.md for the per-band edge tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -23.6 deg (clockwise) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the long S face (larger u = ESE, toward the Greek Quad
#       lawn / Delta Delta Delta), v away from the parking lot (larger v = NNE, toward Morewood Pl's upper lawn).
#       All eight OSM edges are within 0.1 deg of this grid.
# Building: a 3-storey (+ exposed basement on the low S / W side) red-brick block with a flat membrane roof and a thin
# coping, a north wing on the E half whose outer 4 m is 0.65 m wider on both sides, a 0.4 m projection at the SE
# corner, a full-height brick chimney on the S face, a raised parapet on the wing's N edge, a sloped bulkhead /
# skylight box at the W end of the roof and two vent stacks near the main block's N edge.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "greek_house_27630033", "GREEK_HOUSE_27630033", "GREEK_HOUSE_27630033_MASSING"

TH = -23.6
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Walls, from roof-level returns (z 25.0-26.3) in 2 m / 0.5 m bands; lidar returns stop ~0.1 m inside the face.
#   main W face u 227.40 (min u 227.49-227.66 on every 2 m band v 119-133)
#   main E face u 258.80 (max u 258.57-258.86)
#   main S face v 119.35 (min v 119.15-119.63 for u 226-254)
#   SE projection: S face v 118.95 for u 254.8-258.8 (min v 118.86-119.08 from u 255.0; 119.38-119.56 up to u 254.5)
#   main N face v 132.05 (max v 131.84-132.24 on u 228-234; 131.67-131.77 on u 252-253)
#   N wing, inner part v 132.05-137.30: W u 236.25 (236.21-236.47), E u 250.25 (249.96-250.28)
#   N wing, outer part v 137.30-141.30: W u 235.65 (235.66-235.91), E u 250.90 (250.61-250.86); N face v 141.30
#   (max v 140.82-141.35 on u 236-251; the step at v 137.3 is sharp in both edges: 236.33 -> 235.88, 250.13 -> 250.84)
#   wing N face recess (export pass, review defect 1): roof returns reach v 141.1-141.3 at every u from 236 to 250.5
#   except u 242.3-244.1, where they stop at v 139.3-139.5 (0.2 m bands); 0 returns at any height inside it: an open
#   full-height recess 1.8 m wide, 1.8 m deep (Google 3D top-down: coping notch; N oblique: dark glazed strip down it).
NOTCH_N = (242.30, 244.10, 139.50)
FOOT = [(227.40, 119.35), (254.80, 119.35), (254.80, 118.95), (258.80, 118.95), (258.80, 132.05),
        (250.25, 132.05), (250.25, 137.30), (250.90, 137.30), (250.90, 141.30),
        (NOTCH_N[1], 141.30), (NOTCH_N[1], NOTCH_N[2]), (NOTCH_N[0], NOTCH_N[2]), (NOTCH_N[0], 141.30),
        (235.65, 141.30), (235.65, 137.30), (236.25, 137.30), (236.25, 132.05), (227.40, 132.05)]

# Roof: one flat membrane at z 25.45 over the whole plan (p10/p50/p90 25.40/25.44/25.48 more than 3 m from the
# edges, 10k points; the wing reads 25.42 at v 132 rising to 25.52 at v 139: drainage fall, < 0.1 m, kept flat).
Z_ROOF = 25.45
# Coping: returns within 0.4 m of the main block's edge read p50/p90 25.44/25.61: a thin metal / stone coping,
# modelled as a 0.30 m wide ring 0.15 m proud of the membrane.
COPING_W, Z_COPING = 0.30, 25.60
# Wing N parapet: a 0.5 m strip along the N face reads 25.81-25.86 (p90 25.98-26.05) over the whole wing width.
PARAPET_N = dict(u0=235.65, u1=250.90, v0=140.80, v1=141.30, z1=25.95)

# Chimney on the S face, full height (Google 3D from the S shows a brick stack from grade through the coping):
# u 241.4-244.2 (min-v returns 118.31-118.67 between u 241.5 and 244.0), S face v 118.30, the cap runs back over the
# roof to v 120.2; top z 27.05 (40 cap points p50 26.88, max 27.08; S-face returns to 27.08).
CHIMNEY = ("M_Chimney_S", 241.40, 244.20, 118.30, 120.20, 27.05)

# Roof boxes (clusters of returns > 0.4 m above the membrane):
#   W bulkhead / skylight box: u 230.4-232.0, v 119.9-125.9; p50 26.4-26.7, max 26.84 (158 pts). Google top-down shows
#   a white box with a sloped glazed top and a red end; kept as a box at its median top.
#   two vent stacks: u 240.4-242.0 / v 129.7-131.5 (p50 26.95, one 27.9 pipe) and u 244.4-246.0 / v 129.4-131.6
#   (p50 26.91, max 27.12): the two dark hooded boxes in the top-down view.
ROOF_BOXES = [
    ("M_Roof_Bulkhead_W", 230.40, 232.00, 119.90, 125.90, 26.65, "MAT_MetalPanel"),
    ("M_Roof_Vent_A", 240.40, 242.00, 129.70, 131.50, 26.95, "MAT_BrickRed"),
    ("M_Roof_Vent_B", 244.40, 246.00, 129.40, 131.60, 26.95, "MAT_BrickRed"),
]

# Not modelled (NOTES.md): the raised patio / terrace in the NW notch (u 222-236, v 128-145, ~1.7 m over the DEM,
# Google 3D shows grey paving, a low wall and steps), shrubs along the W and E ends, the NE tree (u 250-258,
# v 135-143, to z 26.5), the low neighbouring structure E at u 262-264 (z 18.4), single-vent pipes on the roof
# (u 241.1 / 244.9, v 126.6, z 26.2) and a small box at the SE corner (u 255.6, v 119.6, z 26.0).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = int((x - X0) / C)
    j = int((y - Y0) / C)
    i = min(max(i, 0), NX - 1)
    j = min(max(j, 0), NY - 1)
    return DZ[j * NX + i]


# Base: 0.3 m below the lowest bare-earth cell within 1.5 m outside the walls (SW corner at the parking lot, 13.77).
_ring = []
for k in range(len(FOOT)):
    (u0, v0), (u1, v1) = FOOT[k], FOOT[(k + 1) % len(FOOT)]
    n = max(2, int(math.hypot(u1 - u0, v1 - v0) / 0.5))
    du, dv = (u1 - u0), (v1 - v0)
    L = math.hypot(du, dv)
    nu, nv = dv / L, -du / L          # outward normal for a counter-clockwise ring
    for t in range(n + 1):
        uu, vv = u0 + du * t / n + 1.5 * nu, v0 + dv * t / n + 1.5 * nv
        _ring.append(dem_at(*G(uu, vv)))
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

MATS = {
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),        # walls + chimney + vent stacks: red-brown brick (Google 3D,
                                                              # N, S and W sides)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),    # flat roof: light grey / white membrane (top-down)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),      # coping, W bulkhead box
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


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0):
    verts = [(*G(u, v), z) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return add_mesh(name, verts, faces, mats, [side_mat, top_mat, side_mat, side_mat, side_mat, side_mat])


def ear_clip(ring):
    """Triangulate a simple counter-clockwise ring (grid G coords) -> index triangles (CCW)."""
    idx = list(range(len(ring)))
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside_tri(p, a, b, c):
        return cross(a, b, p) >= -1e-9 and cross(b, c, p) >= -1e-9 and cross(c, a, p) >= -1e-9

    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            ia, ib, ic = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = ring[ia], ring[ib], ring[ic]
            if cross(a, b, c) <= 1e-9:          # reflex or collinear corner: not an ear
                continue
            if any(inside_tri(ring[j], a, b, c) for j in idx if j not in (ia, ib, ic)):
                continue
            tris.append((ia, ib, ic))
            idx.pop(k)
            break
        else:
            raise RuntimeError("ear clipping failed: ring not simple / not CCW")
    tris.append(tuple(idx))
    return tris


def add_extrusion(name, ring, z0, z1, mats, top_mat=0, side_mat=0, bottom_mat=0):
    """Closed prism over a simple (possibly concave) CCW ring in grid G; caps ear-clipped in G (bmesh's own n-gon
    triangulation bridged the notches beside the N wing)."""
    bm = bmesh.new()
    lo = [bm.verts.new((*G(u, v), z0)) for u, v in ring]
    hi = [bm.verts.new((*G(u, v), z1)) for u, v in ring]
    n = len(ring)
    for a, b, c in ear_clip(ring):
        ft = bm.faces.new([hi[a], hi[b], hi[c]])
        ft.material_index = top_mat
        fb = bm.faces.new([lo[c], lo[b], lo[a]])
        fb.material_index = bottom_mat
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        f.material_index = side_mat
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    coll.objects.link(ob)
    built.append((name, round(z0, 2), round(z1, 2)))
    return ob


# ---- body: one closed prism over the whole plan, grade to the membrane ----
add_extrusion("M_Body", FOOT, Z_BASE, Z_ROOF, ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)

# ---- coping ring: thin boxes along every edge of the plan (inside the walls) ----
# Dropped in the export pass (review defect 7): facades.py's F_Coping cap covers every wall top, so this ring was
# hidden duplicate geometry. Set BUILD_COPING_RING = True to get it back for a massing-only check.
BUILD_COPING_RING = False
for k in range(len(FOOT) if BUILD_COPING_RING else 0):
    (u0, v0), (u1, v1) = FOOT[k], FOOT[(k + 1) % len(FOOT)]
    if abs(v1 - v0) < 1e-6:            # edge along u
        a, b = sorted((u0, u1))
        inward = 1 if u1 > u0 else -1  # CCW ring: walking +u means the interior is at +v
        va, vb = sorted((v0, v0 + inward * COPING_W))
        add_box(f"M_Coping_{k:02d}", a, b, va, vb, Z_ROOF - 0.05, Z_COPING, ["MAT_MetalPanel"])
    else:                              # edge along v
        a, b = sorted((v0, v1))
        inward = -1 if v1 > v0 else 1  # walking +v means the interior is at -u
        ua, ub = sorted((u0, u0 + inward * COPING_W))
        add_box(f"M_Coping_{k:02d}", ua, ub, a, b, Z_ROOF - 0.05, Z_COPING, ["MAT_MetalPanel"])

# ---- wing N parapet (split around the N recess) ----
P = PARAPET_N
for nm, pu0, pu1 in (("M_Parapet_WingN_W", P["u0"], NOTCH_N[0]), ("M_Parapet_WingN_E", NOTCH_N[1], P["u1"])):
    add_box(nm, pu0, pu1, P["v0"], P["v1"], Z_ROOF - 0.05, P["z1"], ["MAT_BrickRed", "MAT_MetalPanel"], top_mat=1)

# ---- S chimney (grade to cap) ----
add_box(CHIMNEY[0], CHIMNEY[1], CHIMNEY[2], CHIMNEY[3], CHIMNEY[4], Z_BASE, CHIMNEY[5], ["MAT_BrickRed"])

# ---- roof boxes ----
for name, u0, u1, v0, v1, z1, mat in ROOF_BOXES:
    add_box(name, u0, u1, v0, v1, Z_ROOF - 0.05, z1, [mat])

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
