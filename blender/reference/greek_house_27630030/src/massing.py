# Pi Kappa Alpha house (Greek Quad, 1063 Morewood Ave / OSM way/27630030) massing for CMU Sim.
# Re-runnable; rebuilds GREEK_HOUSE_27630030 > GREEK_HOUSE_27630030_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/greek_house_27630030.blend \
#       --python blender/reference/greek_house_27630030/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/greek_house_27630030/ref.json
# (src/_uv.npy = the points in grid G; NOTES.md has the per-band edge tables and the fits).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -23.6 deg (clockwise) from world, the same grid as the other Greek Quad houses
#       (edge-gradient fit of the roof outline: 66.4 deg = -23.6 mod 90): u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. +u = ESE (toward Morewood Pl), +v = NNE (up the Quad).
# Building: a 1970 red-brick house in two flat-roofed blocks: a S block (roof 28.57) with a NE wing, and a N block one
# storey-step higher on the rising ground (roof 29.52) with a NW wing. Four full-height bays carry 19.5 deg
# (0.355 rise / run) shed roofs that stand above the flat roofs: S bay (high S), centre bay on the W side of the NE
# wing (high W), NW bay (high S) and NE bay (high E, 1.35 m proud of the E face). Six brick stacks (chimneys / stair
# shafts) rise 0.9 m above the flat roofs, four of them straddling a wall.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "greek_house_27630030", "GREEK_HOUSE_27630030", "GREEK_HOUSE_27630030_MASSING"

TH = -23.6
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Faces are placed ~0.1-0.15 m outside the last roof return (lidar returns stop just inside the face).
# S block (roof 28.57):
#   W face u 282.65 for v 163.35-168.6 (min u 282.75-282.92 on every 1 m band), u 284.8 for v 168.6-172.55 (284.86-285.04)
#   S face v 162.65 for u 285.0-300.1 (min v 162.37-162.86 outside the stacks), SW corner cut back to v 163.35 for
#     u < 285 (min v 163.27-163.52 on u 282-284); E part S face v 162.85 (roof runs start 163.01-163.19 on u 300-304)
#   E face u 304.95 for v 162.85-172.6 (max u 304.74-305.01), then u 304.1 for v 172.6-183.4 (303.87-304.18; the
#     0.9 m deeper bay at v 176.8-180.9 is stack BOX_E2)
#   N face of the W part v 172.55 (max v 172.41-172.57 outside stack BOX_N)
#   NE wing: W face u 294.35 for v 172.55-175.5 (min u 294.49-294.52), N face v 183.4 (meets the N block)
SB = [(282.65, 163.35), (285.00, 163.35), (285.00, 162.65), (300.10, 162.65), (300.10, 162.85), (304.95, 162.85),
      (304.95, 172.60), (304.10, 172.60), (304.10, 183.40), (294.35, 183.40), (294.35, 172.55), (284.80, 172.55),
      (284.80, 168.60), (282.65, 168.60)]
Z_ROOF_S = 28.57      # plane fit over 1516 points: 28.55-28.60 at the corners, median |res| 0.019

# N block (roof 29.52), incl. the NW wing:
#   W face u 291.25 for v 185.1-194.8 (min u 291.35-291.87), u 288.35 for v 194.8-198.9 (288.46-288.53)
#   S face v 185.1 for u 291.25-295.3 (min v 185.14-185.55), v 183.4 for u 295.3-301.25 (183.42-183.90)
#   E face u 301.25 (max u 300.68-301.20 on v 185-204)
#   N face v 205.15 for u 291.25-301.25 (max v 204.94-205.03); NW wing N face v 204.25 (203.9-204.27), a sharp
#     0.9 m step at u ~291.5
#   NW wing: W face u 278.3 (min u 278.09-278.81), S face v 198.9 (min v 198.87-199.08)
NB = [(291.25, 185.10), (295.30, 185.10), (295.30, 183.40), (301.25, 183.40), (301.25, 205.15), (291.25, 205.15),
      (291.25, 204.25), (278.30, 204.25), (278.30, 198.90), (288.35, 198.90), (288.35, 194.80), (291.25, 194.80)]
Z_ROOF_N = 29.52      # plane fit over 754 points: 29.49-29.52, median |res| 0.018

# Shed-roofed bays: full-height boxes whose top is the fitted roof plane z = a*u + b*v + c (least squares on the
# smooth roof returns, inliers within 0.3 m; every fit has median |res| <= 0.02 m and slope 0.353-0.355).
SHEDS = [
    # name,          u0,     u1,     v0,     v1,     (a, b, c)
    ("M_Shed_S",   292.30, 300.10, 161.35, 166.80, (-0.0052, -0.3528, 89.91)),    # high S edge 31.4, low N 29.5;
    #                 projects 1.3 m S of the S face (min v 161.25-161.53 on u 292-298, z 31.1-31.4)
    ("M_Shed_C",   292.85, 298.70, 175.50, 183.40, (-0.3549, 0.0048, 134.53)),    # high W edge 31.4, low E 29.4
    #                 (min u 292.94-293.46 on v 175.5-180.5; S edge where the shed returns start, v 175.5)
    ("M_Shed_NW",  280.25, 288.35, 193.90, 198.90, (-0.0068, -0.3548, 102.87)),   # high S 32.2, low N 30.4
    #                 (min v 194.01-194.13, min u 280.32-281.2; N edge = the NW wing's S face)
    ("M_Shed_NE",  297.00, 302.60, 192.50, 200.10, (0.3541, -0.0027, -74.24)),    # high E 32.3, low W 30.6
    #                 (u 297.03-302.61, v 192.54-200.00; 1.35 m proud of the N block's E face)
]

# Brick stacks (chimneys / stair shafts), 0.9 m above the roof they sit on; clusters of smooth returns:
STACKS = [
    ("M_Stack_S",  286.70, 290.70, 161.95, 163.00, 29.45),   # S face of the S block: min v 161.91-162.01 on u 287-290,
    #                                                          z 29.43-29.48 (p75 29.42 in the strip)
    ("M_Stack_N",  286.70, 290.70, 172.20, 173.45, 29.45),   # N face of the S block's W part: max v 173.21-173.41
    ("M_Stack_N2", 293.30, 294.35, 172.00, 174.20, 29.45),   # NE wing W face corner: u 293.38-294.5, z 29.42-29.44
    ("M_Stack_E2", 303.60, 305.00, 176.80, 180.90, 29.50),   # NE wing E face: u 303.6-305.05, z 29.45-29.53
    ("M_Stack_W",  290.15, 291.60, 187.40, 190.50, 30.40),   # N block W face: u 290.31-291.42, v 187.52-190.38
    ("M_Stack_E",  300.60, 302.10, 187.40, 191.00, 30.40),   # N block E face: u 300.86-301.98, v 187.54-190.97
    ("M_Stack_SW", 289.50, 291.60, 192.70, 194.85, 30.40),   # beside the NW bay: u 289.58-291.57, v 192.82-194.79
    ("M_Pier_E",   304.90, 305.35, 169.20, 170.50, Z_ROOF_S + 0.10),   # review fix 1: full-height brick pier between
    #                                                          the S block's two E doors ("1065", Street View heading
    #                                                          225), 0.4 m proud, grade to coping; below the 1 m DSM
    #                                                          resolution, so sized from the pano, not the lidar
]

# One-storey annexes on the Morewood Pl (E) side (Street View Nov 2020: a brick annex with a steel door at the N end of
# the E face, and a low lean-to with a sloped metal roof at the S end); flat smooth returns, fitted:
ANNEXES = [
    # name,              u0,     u1,     v0,     v1,     (a, b, c) roof plane,          roof material
    ("M_Annex_E",      302.60, 304.95, 192.60, 200.00, (0.0, 0.0, 24.11), "MAT_RoofMembrane"),   # 164 pts, |res| 0.04;
    #                    u 302.44-304.83, v 192.51-199.96 (abuts the NE bay's E face)
    ("M_Annex_NE",     301.25, 303.65, 200.00, 205.30, (0.0, 0.0, 24.47), "MAT_RoofMembrane"),   # 248 pts, |res| 0.03;
    #                    u 301.31-303.49, v 200.01-205.19 (to u 304.4 only in the v 200-201 band, inside M_Annex_E's line)
    ("M_Annex_SE",     304.95, 307.00, 163.40, 167.90, (-0.3941, 0.0173, 140.2168), "MAT_MetalRoof"),  # lean-to falling
    #                    E, 22.85 at the wall to 22.05 at u 307; 114 pts, |res| 0.03; u 304.93-306.87, v 163.99-167.89
    ("M_Annex_S",      300.40, 305.00, 159.95, 162.85, (0.0, 0.0, 23.34), "MAT_RoofMembrane"),   # facade pass: the
    #                    "S2 canopy" is the flat roof of a one-storey brick plant room (Street View Nov 2020, pano
    #                    40.4452364,-79.9413898 heading 245: brick E face with two louvres, coping at ~3.8 m); 83 pts,
    #                    |res| 0.03, u 300.51-304.89, v 160.02-162.59
]
# Flat surfaces ~3.7 m above grade along the S face (trees hide them in Google 3D; the facade pass must confirm what
# they are). Modelled as 0.3 m canopy slabs, not full volumes, so the walk along the S face stays open:
CANOPIES = [
    ("M_Canopy_S1",    292.30, 298.60, 159.30, 161.35, 23.18),   # in front of the S bay; 68 pts, |res| 0.06,
    #                                                              u 292.28-298.23, v 159.34-161.16
]
# (M_Canopy_S2 became the plant room M_Annex_S in the facade pass.)
CANOPY_T = 0.30

# Not modelled (NOTES.md): the big W tree (u 268-282, v 176-205, crown to z 34+), the SE trees (u 299-308, v 154-161)
# and the N/NE trees (u 292-308, v 199-208), a rough cluster at z 28.4-29.9 in the W courtyard (u 287.7-291,
# v 181-183.5: tree, no smooth returns), the Quad pergola W of the S block (u 270-278, v 167-174), small roof vents.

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


def ring_ground(ring, off=1.5):
    out = []
    for k in range(len(ring)):
        (u0, v0), (u1, v1) = ring[k], ring[(k + 1) % len(ring)]
        du, dv = (u1 - u0), (v1 - v0)
        L = math.hypot(du, dv)
        n = max(2, int(L / 0.5))
        nu, nv = dv / L, -du / L          # outward normal for a counter-clockwise ring
        for t in range(n + 1):
            out.append(dem_at(*G(u0 + du * t / n + off * nu, v0 + dv * t / n + off * nv)))
    return out


# Base: 0.3 m below the lowest bare-earth cell within 1.5 m outside the walls (W side of the NW wing on the Quad lawn).
_g = ring_ground(SB) + ring_ground(NB)
Z_GROUND_MIN = min(_g)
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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),        # walls, bays, stacks: red-brown brick (Google 3D, all
                                                              # sides; Street View Nov 2020 from Morewood Pl)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),    # flat roofs: light grey membrane (top-down)
    "MAT_MetalRoof": ((0.60, 0.61, 0.58, 1), 0.55, 0.3),      # shed roofs: pale grey, smooth (top-down, obliques)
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


def finish(name, bm, mats, z0, z1):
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


def add_box(name, u0, u1, v0, v1, z0, z1, mats, top_mat=0, side_mat=0):
    return add_sloped(name, u0, u1, v0, v1, z0, (0.0, 0.0, z1), mats, top_mat, side_mat)


def add_sloped(name, u0, u1, v0, v1, z0, plane, mats, top_mat=0, side_mat=0):
    """Closed box over a grid-G rectangle from z0 up to the plane z = a*u + b*v + c."""
    a, b, c = plane
    bm = bmesh.new()
    corners = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    lo = [bm.verts.new((*G(u, v), z0)) for u, v in corners]
    hi = [bm.verts.new((*G(u, v), a * u + b * v + c)) for u, v in corners]
    ft = bm.faces.new(hi)
    ft.material_index = top_mat
    fb = bm.faces.new(lo[::-1])
    fb.material_index = side_mat
    for i in range(4):
        j = (i + 1) % 4
        f = bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
        f.material_index = side_mat
    ztop = max(a * u + b * v + c for u, v in corners)
    return finish(name, bm, mats, z0, ztop)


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
    """Closed prism over a simple (possibly concave) CCW ring in grid G; caps ear-clipped in G."""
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
    return finish(name, bm, mats, z0, z1)


# ---- the two flat-roofed blocks, grade to membrane ----
add_extrusion("M_Body_S", SB, Z_BASE, Z_ROOF_S, ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)
add_extrusion("M_Body_N", NB, Z_BASE, Z_ROOF_N, ["MAT_BrickRed", "MAT_RoofMembrane"], top_mat=1)

# ---- shed-roofed bays (grade to the fitted plane) ----
for name, u0, u1, v0, v1, plane in SHEDS:
    add_sloped(name, u0, u1, v0, v1, Z_BASE, plane, ["MAT_BrickRed", "MAT_MetalRoof"], top_mat=1)

# ---- brick stacks ----
for name, u0, u1, v0, v1, z1 in STACKS:
    add_box(name, u0, u1, v0, v1, Z_BASE, z1, ["MAT_BrickRed"])

# ---- one-storey annexes (grade to their roof plane) ----
for name, u0, u1, v0, v1, plane, rmat in ANNEXES:
    add_sloped(name, u0, u1, v0, v1, Z_BASE, plane, ["MAT_BrickRed", rmat], top_mat=1)

# ---- S canopies (thin slabs) ----
for name, u0, u1, v0, v1, z1 in CANOPIES:
    add_box(name, u0, u1, v0, v1, z1 - CANOPY_T, z1, ["MAT_RoofMembrane"])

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
