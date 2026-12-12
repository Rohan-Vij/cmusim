"""Saint Paul Cathedral (Pittsburgh, Egan & Prindeville, 1903-06) massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/st_paul_cathedral.blend \
        --python blender/reference/st_paul_cathedral/src/massing.py

Rebuilds ST_PAUL_CATHEDRAL > ST_PAUL_CATHEDRAL_MASSING and saves the .blend.  Not a CMU building (cmu:false).

Plan frame TH = 5.4 deg CCW from east (fitted to the lidar: nave eaves, tower back faces and the two spire tips;
the OSM outline runs at ~4.2 deg and is ~1 m off at the chancel):
  u runs ~east along the Fifth Ave front, v runs ~north along the nave (front v 262.4 -> apse v 329.7).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
Grade ~10.0 all round (DEM 9.9-10.4).  Every number is from the 2024 USGS 3DEP lidar (src/grid.py, src/sec.py,
src/probe.py; see NOTES.md).  Symmetry axis u = -338.9 (nave ridge and the mid-point of the two spire tips).

  M_Nave / M_NaveRoof     nave + chancel walls u -346.4..-331.4 from the front (v 262.4) to a 3-sided apse
                          (end face v 329.7, u -342.2..-335.6); parapet 34.7, slate planes at 52 deg from
                          1.13 m inside it to the ridge 42.85, hipped apse.
  M_FrontGable            west-front (Fifth Ave) gable wall between the towers, coping apex 43.6; M_FrontFinial 46.2.
  M_FrontUpper            (facade pass) the wall over the 1.4 m porch recess, 22.9 -> 34.7; M_Nave starts at v 263.8.
  M_Transept / M_TransRoof   transept u -360.7..-317.0, v 300.6..315.8, parapet 34.7, ridge 42.85 along u at v 308.2;
                          M_TransGable_W/E end gable walls (coping 43.6), M_TransFinial_W/E 46.2.
  M_Tower_W/E_*           twin towers 9.0 m square, axes (-353.35 / -324.37, 266.92): shaft to 43.5, belfry
                          (half 4.0) to 53.4, octagonal stage (apothem 3.6) to 62.5, octagonal spire (apothem 2.65)
                          to 84.6, finial + cross to the tips at 85.2 (247 ft above grade).
  M_StairTurret_E         round stair turret on the east tower's east face, apothem 3.7, wall 22.3, cone to 29.6.
  M_LeanTo_*              inner-aisle lean-to roofs against the clerestory walls (25.5 outer -> 27.7 inner).
  M_Aisle_W / M_Aisle_E   flat aisle roofs 21.2 (west: two rows, out to u -361.7; east: to u -322.6);
                          M_Ledge_W (17.7) / M_Ledge_E (13.3) are the plinth ledges outside the aisle walls.
  M_Turret_*              four 4.6 m square turrets at the transept corners: body 41.0, octagon 43.8, spirelet 51.5.
  M_Annex_W/E, M_Ambulatory   flat 17.7 rear annexes (sacristies) and the low ring round the apse (17.9).
  M_Chimney               stack / stair tower at the chancel's NW corner, 45.2.
  M_Porch_NW/NE           low rear entrance canopies (12.7).
"""
import itertools
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/st_paul_cathedral/ref.json"
SLUG_COLL = "ST_PAUL_CATHEDRAL"

TH = math.radians(5.4)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
AX = -338.9                       # symmetry axis (nave ridge)
FRONT = 262.4                     # Fifth Ave front (tower and gable faces)
EAVE, RIDGE = 34.7, 42.85         # nave / chancel / transept parapet (gutter) top and ridge
ROOF_SLOPE, ROOF_INSET = 1.28, 1.13   # slate planes (52 deg) start 1.13 m inside the parapet line at 34.7 (lidar plane fit)
NAVE_W, NAVE_E = -346.4, -331.4
APSE_V0, APSE_END, APSE_U = 324.4, 329.7, (-342.2, -335.6)
NAVE_RING = [(NAVE_W, FRONT), (NAVE_E, FRONT), (NAVE_E, APSE_V0), (APSE_U[1], APSE_END),
             (APSE_U[0], APSE_END), (NAVE_W, APSE_V0)]

# Fifth Ave porch (facade pass, Street View + lidar): the lidar sees nothing over 1.5 m in front of v 262.4, so the
# three gabled portals stand in a 1.4 m recess of the wall between the towers, up to the gallery (22.9); their gables
# and piers come forward to the tower face line.
PORCH_D, PORCH_TOP = 1.4, 22.9
NAVE_RING_WALL = [(NAVE_W, FRONT + PORCH_D), (NAVE_E, FRONT + PORCH_D)] + NAVE_RING[2:]

TRANS = dict(u0=-360.7, u1=-317.0, v0=300.6, v1=315.8, vc=308.2)
GABLE_TOP = 43.6                  # stone coping apex of the front / transept gables (0.8 over the ridge)
FINIAL_TOP = 46.2                 # cross / statue on the gable apex

TOWERS = {"W": (-353.35, 266.92), "E": (-324.37, 266.92)}
TOWER = dict(half=4.5, shaft=43.5, bhalf=4.0, belfry=53.4, oct_a=3.6, oct_top=62.5, spire_a=2.65, apex=84.6, tip=85.2)
STAIR_E = dict(u=-320.3, v=266.9, r=3.7, wall=22.3, apex=29.6)

# lean-to roofs: (name, u0, u1, v0, v1, z at the low edge, z at the high edge, axis/side of the high edge)
LEANTOS = [
    ("M_LeanTo_NaveW", -351.0, NAVE_W, FRONT, 295.1, 25.3, 27.5, "u+"),
    ("M_LeanTo_NaveE", NAVE_E, -326.9, FRONT, 295.1, 25.5, 27.6, "u-"),
    ("M_LeanTo_TransSW", -356.5, NAVE_W, 295.1, TRANS["v0"], 25.5, 27.3, "v+"),
    ("M_LeanTo_TransSE", NAVE_E, -321.3,   # meets the SE turret face (was a 0.1 m slit)
     295.1, TRANS["v0"], 25.5, 27.3, "v+"),
    ("M_LeanTo_TransNW", -356.5, NAVE_W, TRANS["v1"], 321.6, 25.5, 27.8, "v-"),
    ("M_LeanTo_TransNE", NAVE_E, -321.3, TRANS["v1"], 321.6, 25.5, 27.8, "v-"),
]
AISLE_TOP = 21.2
AISLE_W = [(-356.0, 271.4), (-351.0, 271.4), (-351.0, 295.1), (-356.5, 295.1), (-356.5, 292.6),
           (-361.7, 292.6), (-361.7, 275.6), (-356.0, 275.6)]
AISLE_E = [(-326.9, 271.4), (-322.6, 271.4), (-322.6, 295.1), (-326.9, 295.1)]
LEDGE_W = dict(u0=-362.4, u1=-361.7, v0=275.6, v1=292.6, top=17.7)
LEDGE_E = dict(u0=-322.6, u1=-321.7, v0=271.4, v1=295.1, top=13.3)

TURRETS = {"SW": (-358.8, 297.7), "NW": (-358.8, 319.0), "SE": (-319.0, 297.8), "NE": (-319.1, 319.1)}
TURRET = dict(half=2.3, body=41.0, oct_a=2.1, oct_top=43.8, spire_a=1.6, tip=51.5)
# review defect 3: the turret bodies are engaged with the transept gable corners (Google 3D / Street View), so each body
# runs on in v to the transept wall (S turrets to v 300.6, N turrets from 315.8); octagon + spirelet stay on the centres
TURRET_V = {nm: ((cv - TURRET["half"], TRANS["v0"]) if nm[0] == "S" else (TRANS["v1"], cv + TURRET["half"]))
            for nm, (cu, cv) in TURRETS.items()}

ANNEX_W = dict(u0=-360.2, u1=NAVE_W, v0=TRANS["v1"], v1=329.0, top=17.7)
ANNEX_E = dict(u0=NAVE_E, u1=-317.0, v0=TRANS["v1"], v1=329.0, top=17.6)
AMBULATORY = [(NAVE_W, 324.0), (NAVE_E, 324.0), (NAVE_E, 329.0), (-333.3, 331.0), (-335.5, 332.0),
              (-342.5, 332.0), (-344.5, 331.0), (NAVE_W, 329.0)]
AMB_TOP = 17.9
CHIMNEY = dict(u0=-348.3, u1=-345.2, v0=322.0, v1=325.1, top=45.2)
CHIMNEY_C, CHIMNEY_R = (-346.75, 323.55), 1.42
PORCHES = {"NW": (-358.3, -355.0, 329.0, 330.6, 12.7), "NE": (-325.2, -321.0, 329.0, 331.0, 12.7)}

MATS = {
    "MAT_Limestone": (0.74, 0.71, 0.64, 1),     # limestone walls, towers and stone spires (shared name)
    "MAT_SlateBrown": (0.29, 0.25, 0.22, 1),    # dark brown-grey slate roofs (Google 3D; review defect 5: not the
                                                # shared blue-grey MAT_Slate, which other heroes keep)
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min_uv(pts_uv, buf=1.5):
    us, vs = [p[0] for p in pts_uv], [p[1] for p in pts_uv]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 14):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 14):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


def gz(ring_uv):
    return ground_min_uv(ring_uv) - 1.0


# ------------------------------------------------------------------------------------------------ collections
parent = bpy.data.collections.get(SLUG_COLL)
if parent is None:
    parent = bpy.data.collections.new(SLUG_COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUG_COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUG_COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85


def finish(name, bm, wall_mat, roof_mat):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def mesh(name, verts_uvz, faces, wall_mat="MAT_Limestone", roof_mat="MAT_SlateBrown"):
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    return finish(name, bm, wall_mat, roof_mat)


def prism(name, ring, z0, ztop, wall_mat="MAT_Limestone", roof_mat="MAT_Limestone"):
    """vertical prism over a CCW (u, v) ring, bottom z0, top ztop(u, v) (planar per ring)"""
    n = len(ring)
    vs = [(u, v, z0) for u, v in ring] + [(u, v, ztop(u, v)) for u, v in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_Limestone", roof_mat="MAT_Limestone"):
    return prism(name, rect(u0, u1, v0, v1), z0, lambda u, v: z1, wall_mat, roof_mat)


def convex(name, halfspaces, wall_mat="MAT_Limestone", roof_mat="MAT_SlateBrown"):
    """Closed convex solid = intersection of half-spaces a.(u, v, z) <= b, given in the plan frame."""
    H = [(np.array(a, float), float(b)) for a, b in halfspaces]
    pts = []
    for (a1, b1), (a2, b2), (a3, b3) in itertools.combinations(H, 3):
        M = np.array([a1, a2, a3])
        if abs(np.linalg.det(M)) < 1e-9:
            continue
        p = np.linalg.solve(M, [b1, b2, b3])
        if all(a @ p <= b + 1e-6 for a, b in H):
            if not any(np.linalg.norm(p - q) < 1e-5 for q in pts):
                pts.append(p)
    faces = []
    for a, b in H:
        on = [i for i, p in enumerate(pts) if abs(a @ p - b) < 1e-5]
        if len(on) < 3:
            continue
        cen = np.mean([pts[i] for i in on], axis=0)
        nrm = a / np.linalg.norm(a)
        e1 = np.cross(nrm, [0, 0, 1.0]) if abs(nrm[2]) < 0.9 else np.cross(nrm, [1.0, 0, 0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(nrm, e1)
        on.sort(key=lambda i: math.atan2((pts[i] - cen) @ e2, (pts[i] - cen) @ e1))
        faces.append(on)
    bm = bmesh.new()
    bv = [bm.verts.new((*W(p[0], p[1]), p[2])) for p in pts]
    for f in faces:
        try:
            bm.faces.new([bv[i] for i in f])
        except ValueError:
            pass
    return finish(name, bm, wall_mat, roof_mat)


def edge_lines(ring):
    """(point, inward unit normal) per edge of a CCW (u, v) ring"""
    out = []
    n = len(ring)
    for i in range(n):
        (u0, v0), (u1, v1) = ring[i], ring[(i + 1) % n]
        du, dv = u1 - u0, v1 - v0
        L = math.hypot(du, dv)
        out.append((np.array([u0, v0]), np.array([-dv / L, du / L])))
    return out


def hip_halfspaces(ring, slopes, eave, z_floor, cap=None, inset=0.0):
    """convex hip roof over a CCW ring: inside every edge, z <= eave + s * (inward distance from that edge - inset)"""
    hs = [((0, 0, -1), -z_floor)]
    for (p, nin), s in zip(edge_lines(ring), slopes):
        q = p + nin * inset
        hs.append(((-s * nin[0], -s * nin[1], 1.0), eave - s * (nin @ q)))
        hs.append(((-nin[0], -nin[1], 0.0), -(nin @ p)))
    if cap is not None:
        hs.append(((0, 0, 1), cap))
    return hs


def gable_v(name, u0, u1, v0, v1, z0, eave, ridge, uc, wall_mat="MAT_Limestone", roof_mat="MAT_SlateBrown"):
    """gabled block, ridge along v at u = uc"""
    sec = [(u0, z0), (u1, z0), (u1, eave), (uc, ridge), (u0, eave)]
    vs = [(a, v0, z) for a, z in sec] + [(a, v1, z) for a, z in sec]
    n = 5
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def gable_u(name, u0, u1, v0, v1, z0, eave, ridge, vc, wall_mat="MAT_Limestone", roof_mat="MAT_SlateBrown"):
    """gabled block, ridge along u at v = vc"""
    sec = [(v0, z0), (v1, z0), (v1, eave), (vc, ridge), (v0, eave)]
    vs = [(u0, a, z) for a, z in sec] + [(u1, a, z) for a, z in sec]
    n = 5
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def ngon(cu, cv, r, n, rot=0.0):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def frustum(name, cu, cv, r0, r1, n, z0, z1, mat="MAT_Limestone", rot=0.0):
    """n-sided frustum r0 at z0 -> r1 at z1 (r1 = 0 gives a pyramid); r = circumradius"""
    b = ngon(cu, cv, r0, n, rot)
    if r1 <= 1e-6:
        vs = [(u, v, z0) for u, v in b] + [(cu, cv, z1)]
        faces = [list(range(n))[::-1]] + [(i, (i + 1) % n, n) for i in range(n)]
    else:
        t = ngon(cu, cv, r1, n, rot)
        vs = [(u, v, z0) for u, v in b] + [(u, v, z1) for u, v in t]
        faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, mat, mat)


OCT = 1.0 / math.cos(math.pi / 8)     # apothem -> circumradius for an octagon with faces on the u / v axes


def octagon(name, cu, cv, a0, a1, z0, z1, mat="MAT_Limestone"):
    return frustum(name, cu, cv, a0 * OCT, a1 * OCT, 8, z0, z1, mat, rot=math.pi / 8)


# ------------------------------------------------------------------------------------------------ build
g_all = gz([(-362.4, FRONT), (-316.0, FRONT), (-316.0, 332.0), (-362.4, 332.0)])

# nave + chancel walls and the hipped slate roof
prism("M_Nave", NAVE_RING_WALL, g_all, lambda u, v: EAVE)
box("M_FrontUpper", NAVE_W, NAVE_E, FRONT, FRONT + PORCH_D, PORCH_TOP, EAVE)     # wall over the porch recess
slopes = [1000.0] + [ROOF_SLOPE] * (len(NAVE_RING) - 1)    # front: gable wall (no hip); sides and apse hips 52 deg
convex("M_NaveRoof", hip_halfspaces(NAVE_RING, slopes, EAVE, EAVE - 0.3, cap=RIDGE, inset=ROOF_INSET))

# front gable wall between the towers, with the finial / statue on its apex
gable_v("M_FrontGable", NAVE_W, NAVE_E, FRONT, FRONT + 1.0, EAVE, EAVE + 0.7, GABLE_TOP, AX,
        roof_mat="MAT_Limestone")
box("M_FrontFinial", AX - 0.6, AX + 0.6, FRONT + 0.1, FRONT + 1.0, GABLE_TOP - 1.0, FINIAL_TOP)

# transept
t = TRANS
box("M_Transept", t["u0"] + 1.0, t["u1"] - 1.0, t["v0"], t["v1"], g_all, EAVE)   # the 1 m gable walls close the ends
convex("M_TransRoof", hip_halfspaces(rect(t["u0"], t["u1"], t["v0"], t["v1"]), [ROOF_SLOPE, 1000.0, ROOF_SLOPE, 1000.0],
                                     EAVE, EAVE - 0.3, cap=RIDGE, inset=ROOF_INSET))
for side, (u0, u1) in {"W": (t["u0"], t["u0"] + 1.0), "E": (t["u1"] - 1.0, t["u1"])}.items():
    gable_u(f"M_TransGable_{side}", u0, u1, t["v0"], t["v1"], g_all, EAVE + 0.7, GABLE_TOP, t["vc"],
            roof_mat="MAT_Limestone")
    box(f"M_TransFinial_{side}", u0, u1, t["vc"] - 0.6, t["vc"] + 0.6, GABLE_TOP - 1.0, FINIAL_TOP)

# twin towers and spires
T = TOWER
for side, (cu, cv) in TOWERS.items():
    h, b = T["half"], T["bhalf"]
    box(f"M_Tower_{side}", cu - h, cu + h, cv - h, cv + h, g_all, T["shaft"])
    box(f"M_Tower_{side}_Belfry", cu - b, cu + b, cv - b, cv + b, T["shaft"] - 0.2, T["belfry"])
    octagon(f"M_Tower_{side}_Octagon", cu, cv, T["oct_a"], T["oct_a"], T["belfry"] - 0.2, T["oct_top"])
    octagon(f"M_Spire_{side}", cu, cv, T["spire_a"], 0.0, T["oct_top"] - 0.1, T["apex"])
    octagon(f"M_Spire_{side}_Finial", cu, cv, 0.25, 0.25, T["apex"] - 1.0, T["tip"])     # finial + cross (facades)

s = STAIR_E
octagon("M_StairTurret_E", s["u"], s["v"], s["r"], s["r"], g_all, s["wall"])
octagon("M_StairTurret_E_Cone", s["u"], s["v"], s["r"] + 0.15, 0.0, s["wall"] - 0.1, s["apex"], "MAT_SlateBrown")

# inner-aisle lean-to roofs against the clerestory walls
for name, u0, u1, v0, v1, zlo, zhi, side in LEANTOS:
    if side == "u+":
        f = (lambda u0, u1, zlo, zhi: (lambda u, v: zlo + (zhi - zlo) * (u - u0) / (u1 - u0)))(u0, u1, zlo, zhi)
    elif side == "u-":
        f = (lambda u0, u1, zlo, zhi: (lambda u, v: zhi + (zlo - zhi) * (u - u0) / (u1 - u0)))(u0, u1, zlo, zhi)
    elif side == "v+":
        f = (lambda v0, v1, zlo, zhi: (lambda u, v: zlo + (zhi - zlo) * (v - v0) / (v1 - v0)))(v0, v1, zlo, zhi)
    else:
        f = (lambda v0, v1, zlo, zhi: (lambda u, v: zhi + (zlo - zhi) * (v - v0) / (v1 - v0)))(v0, v1, zlo, zhi)
    if name in ("M_LeanTo_NaveW", "M_LeanTo_NaveE"):
        # split at the tower back face (v 271.4) so the front strip does not overlap the tower (coplanar faces)
        tu0, tu1 = (TOWERS["W"][0] + TOWER["half"], u1) if name.endswith("W") else (u0, TOWERS["E"][0] - TOWER["half"])
        prism(name + "_Front", rect(tu0, tu1, v0, FRONT + 2 * TOWER["half"]), g_all, f, roof_mat="MAT_SlateBrown")
        v0 = FRONT + 2 * TOWER["half"]
    prism(name, rect(u0, u1, v0, v1), g_all, f, roof_mat="MAT_SlateBrown")

# flat aisle roofs and the plinth ledges outside the aisle walls
prism("M_Aisle_W", AISLE_W, g_all, lambda u, v: AISLE_TOP)
prism("M_Aisle_E", AISLE_E, g_all, lambda u, v: AISLE_TOP)
for nm, L in (("M_Ledge_W", LEDGE_W), ("M_Ledge_E", LEDGE_E)):
    box(nm, L["u0"], L["u1"], L["v0"], L["v1"], g_all, L["top"])

# four transept-corner turrets
T = TURRET
for nm, (cu, cv) in TURRETS.items():
    h = T["half"]
    vlo, vhi = TURRET_V[nm]
    box(f"M_Turret_{nm}", cu - h, cu + h, vlo, vhi, g_all, T["body"])
    octagon(f"M_Turret_{nm}_Octagon", cu, cv, T["oct_a"], T["oct_a"], T["body"] - 0.2, T["oct_top"])
    octagon(f"M_Turret_{nm}_Spire", cu, cv, T["spire_a"], 0.0, T["oct_top"] - 0.1, T["tip"])

# rear annexes, the ambulatory ring round the apse, the chimney / stair stack and the rear porches
for nm, A in (("M_Annex_W", ANNEX_W), ("M_Annex_E", ANNEX_E)):
    box(nm, A["u0"], A["u1"], A["v0"], A["v1"], g_all, A["top"])
prism("M_Ambulatory", AMBULATORY, g_all, lambda u, v: AMB_TOP)
c = CHIMNEY      # round stone stack (Google 3D; review defect 6): 16 sides, 2.84 m across, the cap band is facade trim
frustum("M_Chimney", CHIMNEY_C[0], CHIMNEY_C[1], CHIMNEY_R, CHIMNEY_R, 16, g_all, c["top"])
for nm, (u0, u1, v0, v1, top) in PORCHES.items():
    box(f"M_Porch_{nm}", u0, u1, v0, v1, g_all, top)

tris = sum(sum(len(pl.vertices) - 2 for pl in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} triangles, ground {g_all:.2f}")
bpy.ops.wm.save_mainfile()
