# 1094 Devon Road (CMU-owned house, 1912, two storeys, brick; OSM way/27643505) massing for CMU Sim.
# Re-runnable; rebuilds DEVON_1094 > DEVON_1094_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devon_1094.blend \
#       --python blender/reference/devon_1094/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/devon_1094/ref.json with
# src/fit.py (roof planes and edge percentiles), src/walls.py (wall returns) and src/grid.py (z maps); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = house grid, rotated -23.55 deg (CW) about O = (380, 22.7):
#       u = (x-380) cos + (y-22.7) sin + 380,  v = -(x-380) sin + (y-22.7) cos + 22.7.
#       +u = ESE (toward Devon Rd: the front faces +u), +v = NNE (toward the detached garage side).
#       All four fitted hip planes ascend within 0.9 deg of the grid axes (fit.py).
#   GG = garage grid, same origin, rotated -27.45 deg (the garage roof planes ascend at 86.1 / -93.9 deg in G).
# Building (Street View Jun 2019 from Devon Rd, Google Maps 3D / top-down): a 1912 two-storey red-brick house,
#   American Foursquare / Prairie type, under a broad hipped roof (red, ~30 deg) with deep bracketed eaves
#   (0.9 m) and a flat-ish low-hipped white membrane deck on top. Semicircular white columned entrance portico on
#   the front, left of centre. Small hipped dormers on the S, W and N slopes; five chimney stacks (an exterior
#   breast on the S wall and two on the N wall, two interior stacks at the S wall line). A one-storey flat-roofed
#   rear projection on the W side. A detached brick gable-roofed garage stands just N of the NW corner.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "devon_1094", "DEVON_1094", "DEVON_1094_MASSING"

OX, OY = 380.0, 22.7
TH = -23.55
TH_GAR = -27.45


def make_G(th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))

    def G(u, v):
        du, dv = u - OX, v - OY
        return (OX + du * c - dv * s, OY + du * s + dv * c)
    return G


G = make_G(TH)
GG = make_G(TH_GAR)

# ---------------- measured lines (grid G) ----------------
# Hip planes (fit.py, robust LSQ, tol 0.10; inliers / median |res|):
#   E (front)  z = 258.733 - 0.5756u + 0.0093v  (414, 0.028)  29.9 deg
#   W (rear)   z = -184.696 + 0.5917u - 0.0030v (156, 0.017)  30.6 deg
#   S          z = 23.830 + 0.0094u + 0.5968v   (349, 0.020)  30.8 deg
#   N          z = 51.431 + 0.0041u - 0.5690v   (213, 0.026)  29.6 deg
# Low deck facets (tol 0.06): E 0.145, W 0.121, S 0.137, N 0.124 (7-8 deg), median |res| 0.013-0.015.
# Eave edges (last returns of the fascia, z 36.36-36.46): W u 373.72, E u 386.52, S v 15.10, N v 29.05.
# The hip planes cross the deck level 38.44 at u 377.24 / 383.06 and v 18.51 / 25.55 (the "curb" of the deck);
# the deck facets meet in a short ridge along v at u 380.15, v 21.40..22.65, z 38.80 (deck apex fits 38.78 / 38.85).
EAVE = dict(u0=373.72, u1=386.52, v0=15.10, v1=29.05)
Z_EAVE = 36.42                  # top of the fascia at the eave edge (all four sides 36.36..36.46 on the planes)
Z_SOFF = 36.17                  # soffit, 0.25 m fascia
CURB = dict(u0=377.24, u1=383.06, v0=18.51, v1=25.55)
Z_CURB = 38.44
RIDGE = dict(u=380.15, v0=21.40, v1=22.65)
Z_RIDGE = 38.80
# Walls (walls.py: returns 1.2-5 m below the eave). E front u 385.65 (returns 385.42-385.69 N and S of the
# portico), W rear u 374.72 (374.72-374.97 S of the rear projection), S v 16.00 (15.92-16.35 cluster, min 16.0 away
# from the chimney breast). The N wall returns (v 28.26-28.46) only occur at u 374.8-377.1 and 381.4-383.5, exactly
# under the two N chimney stacks: they are the faces of two exterior chimney breasts, so the N wall itself is set at
# v 28.12 (0.93 m overhang, like the other three sides: 0.98 W, 0.87 E, 0.90 S).
MAIN = dict(u0=374.72, u1=385.65, v0=16.00, v1=28.12)


def zS(v):   # S hip plane at the house centre line
    return 23.830 + 0.0094 * 380.0 + 0.5968 * v


def zN(v):
    return 51.431 + 0.0041 * 380.0 - 0.5690 * v


def zE(u):
    return 258.733 - 0.5756 * u + 0.0093 * 22.0


def zW(u):
    return -184.696 + 0.5917 * u - 0.0030 * 22.0


# Chimney stacks: returns standing 2.5-3.1 m above the hip planes (p2..p98 of the points, padded ~0.1 m; top = p90..max)
#   NW  u 374.85-376.23 v 27.60-28.42 top 39.70 | NE  u 381.41-382.93 v 27.54-28.41 top 39.92
#   S-A u 377.81-378.52 v 16.13-16.77 top 39.62 | S-B u 380.53-381.47 v 15.66-16.43 top 39.80
#   S-C u 382.86-383.74 v 15.99-16.56 top 39.55
# Breasts (wall returns outside the wall line): N wall v 28.26-28.46 at u 374.82-377.10 and 381.46-383.51;
# S wall v 15.56-15.90 at u 380.87-382.55.
CHIMNEYS = [
    # name, stack (u0, u1, v0, v1, top), breast (u0, u1, v0, v1) or None
    ("M_Chimney_NW", (374.75, 376.33, 27.50, 28.45, 39.70), (374.75, 377.12, 28.00, 28.42)),
    ("M_Chimney_NE", (381.31, 383.03, 27.45, 28.45, 39.92), (381.40, 383.55, 28.00, 28.42)),
    ("M_Chimney_SA", (377.72, 378.58, 16.05, 16.85, 39.62), None),
    ("M_Chimney_SB", (380.45, 381.57, 15.58, 16.50, 39.80), (380.50, 382.60, 15.58, 16.10)),
    ("M_Chimney_SC", (382.78, 383.84, 15.95, 16.65, 39.55), None),
]
# Dormers: returns 0.9-1.3 m above the hip planes; small hipped dormers with the front face on the wall line.
#   S u 378.59-380.37 v 16.01-17.20 p90 38.03 | N u 378.53-380.50 v 26.92-28.23 p90 38.04 (max 38.24)
#   W u 374.58-375.88 v 21.22-23.21 p90 38.03
DORMERS = [
    # name, side, t0, t1 (across the slope), top
    ("M_Dormer_S", "S", 378.62, 380.45, 38.05),
    ("M_Dormer_N", "N", 378.45, 380.60, 38.08),
    ("M_Dormer_W", "W", 21.12, 23.30, 38.05),
]
# Front portico: flat-roofed semicircle on columns. Roof returns (u > 386.5, outside the main eave) u to 388.26,
# v 20.55..24.28 (p0.5 / p99.5), z 34.06..34.45 (fit 34.2-34.3, ~3 deg): centre v 22.42, radius 1.87, centre u
# 386.39 (0.74 m in front of the wall). Street View: white entablature ~0.55 m, two front columns, door with
# fanlight behind, raised a few steps above the front walk.
# Facade pass (Street View Jun 2019 head-on, camera solved on the wall corners, eave end and two chimney tops): the
# front is symmetric about v 22.0 (2nd-floor windows 18.54-19.82 / 24.23-25.48, arched trio centre 22.0, door
# surround 21.08-22.57) and the portico columns project ~0.5 m S of the lidar-centred semicircle. The roof returns'
# N edge (v 24.28) runs under the big street tree's crown, so the centre moves to v 22.00 (S edge 20.20 vs lidar
# p0.5 20.55) with r 1.80 and the front kept on the lidar front edge (u 388.26).
PORT = dict(uc=386.46, vc=22.00, r=1.80, top=34.32, soffit=33.77, floor=31.05)
# One-storey rear projection: flat roof returns z 33.70-34.00 (median 33.85) at u 373.21..374.73, v 20.55..27.0.
REAR = dict(u0=373.15, u1=MAIN["u0"] + 0.05, v0=20.60, v1=27.00, top=33.88)
# Detached garage (grid GG): gable roof planes S z = 4.885 + 0.0021u + 0.9617v (177, 0.038),
# N z = 67.796 - 0.0014u - 0.9838v (186, 0.027), both 44 deg, ridge along u at v 31.66 z 36.12. Rakes (p0.5/p99.5)
# u 371.55..377.67; N eave v 34.34 (z 33.49). The S eave is hidden under the house's N eave: mirrored to v 28.98.
GAR = dict(u0=371.55, u1=377.65, v0=28.98, v1=34.34, ridge_v=31.66, z_ridge=36.12, z_eave=33.50,
           wu0=371.80, wu1=377.40, wv0=29.28, wv1=34.04)

# Not modelled here (NOTES.md): windows, doors, brackets, the portico columns / steps, the front stone retaining walls
# and steps to Devon Rd, the trees (big crowns S and W of the house, a red Japanese maple left of the portico).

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


def rect(u0, u1, v0, v1, g=G):
    return [g(u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),          # deep red brick (Street View Jun 2019); shared
                                                                 # name + colour with the other brick heroes
    "MAT_RoofTileRed": ((0.50, 0.24, 0.17, 1), 0.8, 0.0),       # red hip roof (Google top-down / 3D: salmon red)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.85, 0.0),     # white low-hip deck on top (Google top-down)
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),         # white soffits / fascia, portico entablature
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),      # garage roof: dark grey shingle (Google 3D)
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


BOX_FACES = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def box_verts(u0, u1, v0, v1, z0, z1, g=G):
    return [(*g(u, v), z) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0, g=G):
    return add_mesh(name, box_verts(u0, u1, v0, v1, z0, z1, g), BOX_FACES, mats,
                    [side_mat, top_mat, side_mat, side_mat, side_mat, side_mat])


def add_boxes(name, boxes, mats, g=G):
    """several closed boxes (u0, u1, v0, v1, z0, z1, top_mat, side_mat) in one object"""
    verts, faces, fm = [], [], []
    for (u0, u1, v0, v1, z0, z1, tm, sm) in boxes:
        k = len(verts)
        verts += box_verts(u0, u1, v0, v1, z0, z1, g)
        faces += [[k + i for i in f] for f in BOX_FACES]
        fm += [sm, tm, sm, sm, sm, sm]
    return add_mesh(name, verts, faces, mats, fm)


def add_extrude(name, poly, a0, a1, axis, mats, cap_mat=0, side_mats=None, g=G):
    """prism: closed polygon `poly` of (s, z) in the plane across `axis`, extruded along it from a0 to a1.
    axis 'u': s = v, extruded along u.  axis 'v': s = u, extruded along v."""
    n = len(poly)

    def P(a, s, z):
        return (*g(a, s), z) if axis == "u" else (*g(s, a), z)

    verts = [P(a0, s, z) for s, z in poly] + [P(a1, s, z) for s, z in poly]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    fm = [cap_mat, cap_mat]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, n + k2, n + k])
        fm.append(side_mats[k] if side_mats else 0)
    return add_mesh(name, verts, faces, mats, fm)


M = MAIN
z_ground = ground_min(rect(M["u0"], M["u1"], M["v0"], M["v1"]))
z_base = z_ground - 0.5        # the ground falls from 30.7 (N) to 28.5 (SW corner): base under the lowest corner

# --- main walls: one brick box from the base to the soffit
add_box("M_Main_Walls", M["u0"], M["u1"], M["v0"], M["v1"], z_base, Z_SOFF - 0.01, ["MAT_BrickRed"])

# --- main roof: soffit + fascia ring at the eave edge, ~30 deg hips up to the deck curb, ~7 deg deck hips to a
#     short ridge along v. One closed mesh. Slots: 0 = red roof, 1 = white deck, 2 = white soffit / fascia.
E_, K_ = EAVE, CURB
_rv = [
    # 0-3 soffit ring
    (E_["u0"], E_["v0"], Z_SOFF), (E_["u1"], E_["v0"], Z_SOFF), (E_["u1"], E_["v1"], Z_SOFF), (E_["u0"], E_["v1"], Z_SOFF),
    # 4-7 eave ring (fascia top)
    (E_["u0"], E_["v0"], Z_EAVE), (E_["u1"], E_["v0"], Z_EAVE), (E_["u1"], E_["v1"], Z_EAVE), (E_["u0"], E_["v1"], Z_EAVE),
    # 8-11 deck curb
    (K_["u0"], K_["v0"], Z_CURB), (K_["u1"], K_["v0"], Z_CURB), (K_["u1"], K_["v1"], Z_CURB), (K_["u0"], K_["v1"], Z_CURB),
    # 12-13 deck ridge (S end, N end)
    (RIDGE["u"], RIDGE["v0"], Z_RIDGE), (RIDGE["u"], RIDGE["v1"], Z_RIDGE),
]
add_mesh("M_Main_Roof", [(*G(u, v), z) for u, v, z in _rv],
         [[0, 3, 2, 1],                                       # soffit
          [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],      # fascia S, E, N, W
          [4, 5, 9, 8], [5, 6, 10, 9], [6, 7, 11, 10], [7, 4, 8, 11],  # hips S, E, N, W
          [8, 9, 12], [9, 10, 13, 12], [10, 11, 13], [11, 8, 12, 13]],  # deck S, E, N, W
         ["MAT_RoofTileRed", "MAT_RoofMembrane", "MAT_TrimWhite"],
         [2, 2, 2, 2, 2, 0, 0, 0, 0, 1, 1, 1, 1])


# --- dormers: small hipped dormers, front face on the wall line, body back into the roof until the main plane
#     reaches the dormer top; eave 0.35 m under the top, 0.15 m overhang. Local frame: a = outward distance from
#     the front face (a < 0 = into the roof), t = across. Slots: 0 = brick cheeks / front, 1 = red roof.
def dormer(name, side, t0, t1, top):
    if side == "S":
        front, plane = M["v0"], zS
        P = lambda a, t, z: (*G(t, front - a), z)
        zat = lambda a: plane(front - a)
    elif side == "N":
        front, plane = M["v1"], zN
        P = lambda a, t, z: (*G(t, front + a), z)
        zat = lambda a: plane(front + a)
    else:   # W
        front, plane = M["u0"], zW
        P = lambda a, t, z: (*G(front - a, t), z)
        zat = lambda a: plane(front - a)
    z_eave = top - 0.35
    # depth: the main plane reaches the dormer top at a = -back (the plane rises inward ~0.58 / m)
    back = (top + 0.05 - zat(0.0)) / max(zat(-1.0) - zat(0.0), 1e-6)
    z_low = zat(0.0) - 0.30
    o = 0.15
    tm = 0.5 * (t0 + t1)
    hw = 0.5 * (t1 - t0) + o
    verts = [
        # body box 0-7
        P(0, t0, z_low), P(0, t1, z_low), P(-back, t1, z_low), P(-back, t0, z_low),
        P(0, t0, z_eave - 0.01), P(0, t1, z_eave - 0.01), P(-back, t1, z_eave - 0.01), P(-back, t0, z_eave - 0.01),
        # roof 8-13: eave rectangle, ridge back + front hip point
        P(o, t0 - o, z_eave - 0.12), P(o, t1 + o, z_eave - 0.12), P(-back, t1 + o, z_eave - 0.12), P(-back, t0 - o, z_eave - 0.12),
        P(-back, tm, top), P(o - hw * 0.9, tm, top),
    ]
    # roof: underside at eave - 0.12, fascia up to eave, hips to the ridge (rect 14-17 = eave level copy)
    verts += [P(o, t0 - o, z_eave), P(o, t1 + o, z_eave), P(-back, t1 + o, z_eave), P(-back, t0 - o, z_eave)]
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],
             [8, 11, 10, 9],                                   # roof underside
             [8, 9, 15, 14], [9, 10, 16, 15], [10, 11, 17, 16], [11, 8, 14, 17],   # roof edge band
             [14, 15, 13],                                     # front hip
             [15, 16, 12, 13], [17, 14, 13, 12],               # side hips
             [16, 17, 12]]                                     # back (inside the main roof)
    fm = [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1]
    return add_mesh(name, verts, faces, ["MAT_BrickRed", "MAT_RoofTileRed"], fm)


for nm, sd, t0, t1, tp in DORMERS:
    dormer(nm, sd, t0, t1, tp)

# --- chimneys: brick stack from inside the roof to the measured top; where the wall returns show a breast
#     outside the wall, a breast box from the base to just under the soffit
for nm, (su0, su1, sv0, sv1, stop), br in CHIMNEYS:
    boxes = [(su0, su1, sv0, sv1, Z_SOFF - 0.6, stop, 0, 0)]
    if br:
        boxes.append((br[0], br[1], br[2], br[3], z_base, Z_SOFF - 0.05, 0, 0))
    add_boxes(nm, boxes, ["MAT_BrickRed"])

# --- front portico: semicircular flat roof (white entablature) on a raised floor; a rectangle back to the wall.
#     16 segments on the half circle. Columns, steps and rails are facade-pass details.
P_ = PORT


def portico_poly(r_extra=0.0, n=16):
    r = P_["r"] + r_extra
    pts = [(M["u1"] - 0.05, P_["vc"] - r)]
    for k in range(n + 1):
        a = -math.pi / 2 + math.pi * k / n
        pts.append((P_["uc"] + r * math.cos(a), P_["vc"] + r * math.sin(a)))
    pts.append((M["u1"] - 0.05, P_["vc"] + r))
    return pts


def add_slab(name, poly_uv, z0, z1, mats, top_mat=0, side_mat=0, bot_mat=0):
    n = len(poly_uv)
    verts = [(*G(u, v), z0) for u, v in poly_uv] + [(*G(u, v), z1) for u, v in poly_uv]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    fm = [bot_mat, top_mat]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append([k, k2, n + k2, n + k])
        fm.append(side_mat)
    return add_mesh(name, verts, faces, mats, fm)


add_slab("M_Portico_Roof", portico_poly(), P_["soffit"], P_["top"], ["MAT_TrimWhite", "MAT_RoofMembrane"], top_mat=1)
z_port_ground = ground_min([G(u, v) for u, v in portico_poly()], buf=0.5) - 0.3
add_slab("M_Portico_Floor", portico_poly(), z_port_ground, P_["floor"], ["MAT_TrimWhite"])

# --- one-storey rear projection, flat roof
R_ = REAR
z_rear_ground = ground_min(rect(R_["u0"], R_["u1"], R_["v0"], R_["v1"]), buf=0.5) - 0.5
add_box("M_Rear_Wing", R_["u0"], R_["u1"], R_["v0"], R_["v1"], z_rear_ground, R_["top"],
        ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)

# --- detached garage (grid GG): brick walls to the eave, 44 deg gable roof slab along u (gables face E / W)
A_ = GAR
z_gar_ground = ground_min(rect(A_["wu0"], A_["wu1"], A_["wv0"], A_["wv1"], GG), buf=0.5) - 0.3
add_box("M_Garage_Walls", A_["wu0"], A_["wu1"], A_["wv0"], A_["wv1"], z_gar_ground, A_["z_eave"] - 0.16,
        ["MAT_BrickRed"], g=GG)
_s = (A_["z_ridge"] - A_["z_eave"]) / (A_["ridge_v"] - A_["v0"])


def zG(v):
    return A_["z_ridge"] - _s * abs(v - A_["ridge_v"])


# gable walls (brick) inside the roof slab: a triangle prism from the wall line up under the roof
add_extrude("M_Garage_Gables", [(A_["wv0"], A_["z_eave"] - 0.16), (A_["wv1"], A_["z_eave"] - 0.16),
                                (A_["wv1"], zG(A_["wv1"]) - 0.15), (A_["ridge_v"], A_["z_ridge"] - 0.15),
                                (A_["wv0"], zG(A_["wv0"]) - 0.15)],
            A_["wu0"], A_["wu1"], "u", ["MAT_BrickRed"], g=GG)
add_extrude("M_Garage_Roof", [(A_["v0"], A_["z_eave"] - 0.15), (A_["v0"], A_["z_eave"]),
                              (A_["ridge_v"], A_["z_ridge"]), (A_["v1"], A_["z_eave"]),
                              (A_["v1"], A_["z_eave"] - 0.15), (A_["ridge_v"], A_["z_ridge"] - 0.15)],
            A_["u0"], A_["u1"], "u", ["MAT_RoofShingle", "MAT_TrimWhite"], cap_mat=1,
            side_mats=[1, 0, 0, 1, 1, 1], g=GG)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "base", round(z_base, 2), "EAVE", Z_EAVE, "CURB", Z_CURB, "RIDGE", Z_RIDGE,
      "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
