"""Heinz Memorial Chapel (University of Pittsburgh, Charles Z. Klauder, 1933-38) massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/heinz_memorial_chapel.blend \
        --python blender/reference/heinz_memorial_chapel/src/massing.py

Rebuilds HEINZ_MEMORIAL_CHAPEL > HEINZ_MEMORIAL_CHAPEL_MASSING and saves the .blend.  Not a CMU building (cmu:false).

Plan frame, TH = 43.26 deg (CCW from east): u runs NE along the nave (west front -> chancel), v runs NW.
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
Every number below is from the 2024 USGS 3DEP lidar (src/grid.py, src/sec.py, src/probe.py).  NB the 2024 lidar
(and Google 3D) caught the spire inside its 2023-25 restoration scaffold: a 5.2 x 9.6 m box from the crossing roof
(deck at 48.0) to 81.0, plus an access tower on the north transept face (u -378.5..-369.5, v 399.4..401.8, decks
48/50).  Both are left out; the spire is modelled from the published height (tip 256 ft above grade).

  M_Nave          nave walls: elongated octagon (3-sided west front and 3-sided chancel apse, chamfers ~31 deg),
                  u -394.0..-352.8, v 385.2..396.9, flat wall/parapet top 30.0.
  M_NaveRoof      slate roof: one convex solid, z = 30 + s_i * (inward distance to eave edge i) -> ridge 37.52 at
                  v 391.02 (sides s 1.725, eaves at v 386.68 / 395.39, 1.5 m behind the parapets), hipped ends at
                  both apses (west s 1.895 eave at u -392.26, east s 1.94 eave at u -354.53).
  M_Transept      crossing / transept: walls u -380.0..-367.6 x v 382.6..399.4 to the 37.7 parapet walk,
  M_TransRoof     steep slate gable along v, eaves 37.7 at u -377.9 / -369.1, ridge 46.9 at u -373.5 (s ~2.1); the gable ends
                  are the two great transept windows (73 ft).
  M_TransLat_*    four lower transept side blocks (u -383.9..-380.0 and -367.6..-362.8, in the aisle bands): ledge
                  28.4 behind an outer screen wall to 30.0 (the west-south one is open between screen and ledge).
  M_Aisles        one-storey aisles + chancel ambulatory: convex outline u -394.1..-351.3, v 382.65..399.25 with the
                  east end chamfered; lean-to top from 14.15 at the outer edge rising at 1.25 to a 16.55 flat.
  M_Butt_*        four big buttresses (u -388.55, -358.3) through the aisles: weathered top 18.5 -> 26.2;
                  M_Butt_ApseS/N diagonal buttresses at the chancel-apse corners, 27.2 -> 21.0.
  M_Pin_*         22 square pinnacles: 34.2 on the nave buttresses/front/apse/transept sides, 42.0 at the transept
                  gable corners, 26.2 on the west portal.
  M_Portal_S/N/Top / M_PortalGable   west entrance porch u -395.5..-394.0: piers and the block over the open
                  pointed arch (|v - 390.95| < 3.5, to 16.9), top 18.5, steep gable apex 23.2.
  M_Sacristy / M_SacristyRoof  low annex north of the chancel crossing, u -370.0..-362.4 x v 399.3..406.4: flat 14.4
                  link, then a low hip (eave 14.85, v 401.9..406.4) peaking ~17.0 at v 404.7.
  M_FlecheBase / M_FlecheStage2 / M_Fleche   octagonal flèche at the crossing (u -373.3, v 390.85): stage r 2.3 to 54.5,
                  stage r 1.6 to 58.5, needle r 1.15 to 84.5 (finial + cross in facades.py to 85.3) (256 ft above the 7.3 grade; spire alone 124 ft -> base ~47.5 = the crossing ridge).
"""
import itertools
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/heinz_memorial_chapel/ref.json"
SLUG_COLL = "HEINZ_MEMORIAL_CHAPEL"

TH = math.radians(43.26)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


def Wd(du, dv):
    """rotate a direction"""
    return (du * C - dv * S, du * S + dv * C)


# ------------------------------------------------------------------------------------------------ numbers
WALL_TOP = 30.0
NAVE_WP = [(-389.5, 385.2), (-357.4, 385.2), (-352.8, 388.05), (-352.8, 394.25),
           (-357.3, 396.9), (-389.4, 396.9), (-394.0, 394.15), (-394.0, 387.85)]
# per WP edge: (eave inset from the wall line, roof slope)
NAVE_ROOF = [(1.48, 1.725), (1.60, 1.90), (1.73, 1.94), (1.60, 1.90),      # robust plane fits to the raw points
             (1.51, 1.725), (1.60, 1.87), (1.74, 1.895), (1.60, 1.87)]   # (src/fit_planes in NOTES.md)

TRANS = dict(u0=-380.0, u1=-367.6, v0=382.6, v1=399.4, top=37.7)
TROOF = dict(u0=-377.9, u1=-369.1, eave=37.7, ridge=46.9, uc=-373.5)
TLAT_U = [(-383.9, -380.0), (-367.6, -362.8)]
TLAT_V = [(382.65, 385.2), (396.9, 399.3)]
TLAT_TOP = 28.4          # inner ledge; outer screen wall (0.85-1.2 m) to 30.0
TLAT_SCREEN = 30.0
APSE_BUTT = [((-352.8, 388.05), (0.86, -0.51)), ((-352.8, 394.25), (0.86, 0.51))]   # corner, outward bisector (u, v)

AISLE_LP = [(-394.1, 382.65), (-357.2, 382.65), (-351.3, 386.3), (-351.3, 395.6), (-358.0, 399.25), (-394.1, 399.25)]
AISLE_EAVE, AISLE_SLOPE, AISLE_CAP = 14.15, 1.25, 16.55   # raw-point profile across the aisles

BUTT_U = [-388.55, -358.3]

PINNACLES = [  # (u, v, top, half-size)
    (-388.55, 385.4, 34.3, 0.45), (-388.45, 396.65, 34.2, 0.45), (-358.25, 385.45, 34.2, 0.45), (-358.45, 396.65, 34.1, 0.45),
    (-393.4, 388.1, 34.2, 0.45), (-393.45, 393.8, 34.3, 0.45), (-353.4, 388.3, 34.1, 0.45), (-353.4, 393.9, 34.1, 0.45),
    (-383.45, 383.2, 34.3, 0.45), (-383.4, 385.4, 34.2, 0.45), (-383.5, 396.5, 34.1, 0.45), (-383.45, 398.7, 34.3, 0.45),
    (-363.3, 383.4, 34.2, 0.45), (-363.3, 385.5, 34.3, 0.45), (-363.35, 396.7, 34.1, 0.45), (-363.35, 398.8, 34.1, 0.45),
    (-378.35, 383.35, 42.0, 0.55), (-368.35, 383.45, 42.1, 0.55), (-378.4, 398.65, 41.9, 0.55), (-368.35, 398.7, 42.0, 0.55),
    (-395.0, 387.6, 26.0, 0.5), (-395.0, 394.2, 26.3, 0.5),
]

PORTAL = dict(u0=-395.5, u1=-394.0, v0=386.4, v1=395.5, top=18.5, gv0=389.2, gv1=392.6, ridge=23.2)
SACRISTY = dict(u0=-370.0, u1=-362.4, v0=399.3, v1=406.4, top=14.4, hv0=401.9, heave=14.85)

# flèche profile (facade pass, from the head-on 2015 west-front photo, pre-scaffold; tip 256 ft above grade):
# open lantern stage r 2.3 from 42.2 (it must meet the 2.1-slope transept roof on its u faces) to 54.5, a second open stage r 1.6 to 58.5, then the needle r 1.15 to 84.5; the
# finial and cross (facades.py) reach 85.3.
FLECHE = dict(u=-373.3, v=390.85, r0=2.3, z0=42.2, z1=54.5, r2=1.6, z2=58.5, r1=1.15, needle=84.5, tip=85.3)
PORTAL_OPEN = dict(a=3.5, top=16.9)    # pointed portal opening |v - 390.95| < 3.5 up to 16.9 (archivolts in facades.py)

MATS = {
    "MAT_Limestone": (0.78, 0.74, 0.66, 1),     # Indiana limestone walls (shared name)
    "MAT_Slate": (0.30, 0.32, 0.35, 1),         # dark slate roofs (shared name)
    "MAT_LeadCopper": (0.36, 0.40, 0.40, 1),    # lead-coated copper flèche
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


def mesh(name, verts_uvz, faces, wall_mat="MAT_Limestone", roof_mat="MAT_Slate"):
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    return finish(name, bm, wall_mat, roof_mat)


def prism(name, ring, z0, ztop, wall_mat="MAT_Limestone", roof_mat="MAT_Limestone"):
    n = len(ring)
    vs = [(u, v, z0) for u, v in ring] + [(u, v, ztop(u, v)) for u, v in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_Limestone", roof_mat="MAT_Limestone"):
    return prism(name, rect(u0, u1, v0, v1), z0, lambda u, v: z1, wall_mat, roof_mat)


def convex(name, halfspaces, wall_mat="MAT_Limestone", roof_mat="MAT_Slate"):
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


def hip_halfspaces(ring, insets_slopes, eave, z_floor, cap=None):
    """convex hip roof over a CCW ring: inside every (inset) edge, z <= eave + s * inward distance from the eave line"""
    hs = [((0, 0, -1), -z_floor)]
    for (p, nin), (ins, s) in zip(edge_lines(ring), insets_slopes):
        q = p + nin * ins                         # eave line point
        # z - eave - s * nin.(x - q) <= 0
        hs.append(((-s * nin[0], -s * nin[1], 1.0), eave - s * (nin @ q)))
        # stay inside the wall line: -nin.(x - p) <= 0
        hs.append(((-nin[0], -nin[1], 0.0), -(nin @ p)))
    if cap is not None:
        hs.append(((0, 0, 1), cap))
    return hs


def gable_v(name, u0, u1, v0, v1, z0, eave, ridge, uc, wall_mat="MAT_Limestone", roof_mat="MAT_Slate"):
    """gabled block, ridge along v at u = uc"""
    sec = [(u0, z0), (u1, z0), (u1, eave), (uc, ridge), (u0, eave)]
    vs = [(a, v0, z) for a, z in sec] + [(a, v1, z) for a, z in sec]
    n = 5
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def gable_u(name, u0, u1, v0, v1, z0, eave, ridge, vc, wall_mat="MAT_Limestone", roof_mat="MAT_Limestone"):
    """gabled block, ridge along u at v = vc"""
    sec = [(v0, z0), (v1, z0), (v1, eave), (vc, ridge), (v0, eave)]
    vs = [(u0, a, z) for a, z in sec] + [(u1, a, z) for a, z in sec]
    n = 5
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def ngon(cu, cv, r, n, rot=0.0):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def frustum(name, cu, cv, r0, r1, n, z0, z1, mat, rot=0.0):
    """n-sided frustum r0 at z0 -> r1 at z1 (r1 = 0 gives a pyramid)"""
    b = ngon(cu, cv, r0, n, rot)
    if r1 <= 1e-6:
        vs = [(u, v, z0) for u, v in b] + [(cu, cv, z1)]
        faces = [list(range(n))[::-1]] + [(i, (i + 1) % n, n) for i in range(n)]
    else:
        t = ngon(cu, cv, r1, n, rot)
        vs = [(u, v, z0) for u, v in b] + [(u, v, z1) for u, v in t]
        faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, mat, mat)


def pinnacle(name, cu, cv, top, h):
    """square shaft to top - 2.2 with a pyramid cap (rotated 45 deg in the plan frame like the buttresses)"""
    r = h * math.sqrt(2)
    frustum(name, cu, cv, r, r, 4, WALL_TOP - 3.0 if top > 28 else top - 8.0, top - 2.2, "MAT_Limestone", rot=math.pi / 4)
    frustum(name + "_Cap", cu, cv, r * 1.05, 0.0, 4, top - 2.2, top, "MAT_Limestone", rot=math.pi / 4)


# ------------------------------------------------------------------------------------------------ build
# nave walls + hipped slate roof
g_nave = gz(NAVE_WP)
prism("M_Nave", NAVE_WP, g_nave, lambda u, v: WALL_TOP)
convex("M_NaveRoof", hip_halfspaces(NAVE_WP, NAVE_ROOF, WALL_TOP, WALL_TOP - 0.3))

# crossing / transept
t = TRANS
box("M_Transept", t["u0"], t["u1"], t["v0"], t["v1"], gz(rect(t["u0"], t["u1"], t["v0"], t["v1"])), t["top"])
r = TROOF
gable_v("M_TransRoof", r["u0"], r["u1"], t["v0"], t["v1"], r["eave"] - 0.3, r["eave"], r["ridge"], r["uc"])
for i, (u0, u1) in enumerate(TLAT_U):
    for j, (v0, v1) in enumerate(TLAT_V):
        nm = f"M_TransLat_{'WE'[i]}{'SN'[j]}"
        g = gz(rect(u0, u1, v0, v1))
        if j == 0:   # south: outer screen on v0
            vs0, vs1 = v0, v0 + 0.85
        else:        # north: outer screen on v1
            vs0, vs1 = v1 - 1.2, v1
        box(nm + "_Screen", u0, u1, vs0, vs1, g, TLAT_SCREEN)
        if i == 0 and j == 0:
            # west-south block: open between the screen and a 0.9 m inner ledge (aisle roof shows through, lidar 16)
            box(nm, u0, u1, 384.3, v1, g, TLAT_TOP)
        else:
            box(nm, u0, u1, min(v0, vs0) if j else vs1, max(v1, vs1) if not j else vs0, g, TLAT_TOP)

# diagonal buttresses at the two chancel-apse corners: 0.9 m wide, 1.4 m out, weathered 27.2 -> 21.0
for k, ((cu, cv), (du, dv)) in enumerate(APSE_BUTT):
    pu, pv = -dv, du
    a = [(cu - 0.6 * du + 0.45 * pu, cv - 0.6 * dv + 0.45 * pv), (cu - 0.6 * du - 0.45 * pu, cv - 0.6 * dv - 0.45 * pv)]
    b = [(cu + 1.4 * du + 0.45 * pu, cv + 1.4 * dv + 0.45 * pv), (cu + 1.4 * du - 0.45 * pu, cv + 1.4 * dv - 0.45 * pv)]
    g = gz(a + b)
    vs = [(*a[0], g), (*a[1], g), (*b[1], g), (*b[0], g), (*a[0], 27.2), (*a[1], 27.2), (*b[1], 21.0), (*b[0], 21.0)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh(f"M_Butt_Apse{'SN'[k]}", vs, faces, "MAT_Limestone", "MAT_Limestone")

# aisles + ambulatory (one convex lean-to solid)
convex("M_Aisles", hip_halfspaces(AISLE_LP, [(0.0, AISLE_SLOPE)] * len(AISLE_LP), AISLE_EAVE, gz(AISLE_LP), cap=AISLE_CAP),
       wall_mat="MAT_Limestone", roof_mat="MAT_Slate")     # the lean-to roofs read dark slate (west-front photo)

# buttresses through the aisles (weathered tops)
for bu in BUTT_U:
    for side, (vo, vw) in (("S", (382.65, 385.2)), ("N", (399.25, 396.9))):
        sgn = 1 if side == "S" else -1
        v_mid = vo + sgn * 1.65
        sec = [(vo, 0.0), (vw, 0.0), (vw, 26.2), (v_mid, 26.2), (vo, 18.5)]
        g = gz(rect(bu - 0.5, bu + 0.5, min(vo, vw), max(vo, vw)))
        vs = [(bu - 0.5, a, (z if z else g)) for a, z in sec] + [(bu + 0.5, a, (z if z else g)) for a, z in sec]
        n = 5
        faces = [list(range(n)), list(range(n, 2 * n))[::-1]] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        mesh(f"M_Butt_{'W' if bu < -370 else 'E'}{side}", vs, faces, "MAT_Limestone", "MAT_Limestone")

for k, (pu, pv, top, h) in enumerate(PINNACLES):
    pinnacle(f"M_Pin_{k:02d}", pu, pv, top, h)

# west entrance porch
p = PORTAL
g_p = gz(rect(p["u0"], p["u1"], p["v0"], p["v1"]))
# the porch is open: two piers and the block over the arch; facades.py fills the pointed archivolts
pc, pa = 0.5 * (p["v0"] + p["v1"]), PORTAL_OPEN["a"]
box("M_Portal_S", p["u0"], p["u1"], p["v0"], pc - pa, g_p, p["top"])
box("M_Portal_N", p["u0"], p["u1"], pc + pa, p["v1"], g_p, p["top"])
box("M_Portal_Top", p["u0"], p["u1"], pc - pa, pc + pa, PORTAL_OPEN["top"], p["top"])
gable_u("M_PortalGable", p["u0"], p["u1"], p["gv0"], p["gv1"], p["top"] - 0.3, p["top"], p["ridge"],
        0.5 * (p["gv0"] + p["gv1"]))

# sacristy annex (north of the chancel crossing)
s = SACRISTY
box("M_Sacristy", s["u0"], s["u1"], s["v0"], s["v1"], gz(rect(s["u0"], s["u1"], s["v0"], s["v1"])), s["top"])
sr = rect(s["u0"], s["u1"], s["hv0"], s["v1"])
convex("M_SacristyRoof", hip_halfspaces(sr, [(0.0, 1.05), (0.0, 0.6), (0.0, 1.3), (0.0, 0.6)], s["heave"], s["top"] - 0.3))

# flèche
f = FLECHE
frustum("M_FlecheBase", f["u"], f["v"], f["r0"], f["r0"], 8, f["z0"], f["z1"], "MAT_LeadCopper", rot=math.pi / 8)
frustum("M_FlecheStage2", f["u"], f["v"], f["r2"], f["r2"], 8, f["z1"], f["z2"], "MAT_LeadCopper", rot=math.pi / 8)
frustum("M_Fleche", f["u"], f["v"], f["r1"], 0.0, 8, f["z2"], f["needle"], "MAT_LeadCopper", rot=math.pi / 8)

tris = sum(sum(len(pl.vertices) - 2 for pl in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} triangles")
bpy.ops.wm.save_mainfile()
