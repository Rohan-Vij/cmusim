# Forbes Beeler Apartments (5087 Forbes Ave / OSM way/1203786280) massing for CMU Sim.
# Re-runnable; rebuilds FORBES_BEELER_APARTMENTS > FORBES_BEELER_APARTMENTS_MASSING, runs the lidar check, saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_beeler_apartments.blend \
#       --python blender/reference/forbes_beeler_apartments/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json (Apr-May 2024; the building opened in
# 2023, so the lidar shows it complete - checked against Google 3D obliques, Dec 2026) with src/fit.py (per-slice
# edge extremes), src/zstat.py (z percentiles in a box), src/prof.py (z profiles) and src/grid.py (coded grids).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -5.49 deg (CW) from world (the Forbes Ave grid; the OSM long edge is -5.49 deg):
#       u = x cos + y sin, v = -x sin + y cos;  x = u cos - v sin, y = u sin + v cos   (TH = -5.49)
#       u runs east along Forbes Ave, v north (Forbes Ave side = low v).
#   The east block (along Beeler St) is skewed: its east face and its wing's west face run at du/dv = +0.119
#   (6.8 deg off the grid, parallel to Beeler St).
# Building: Goody Clancy (design architect / AoR) with IKM (local architect), Mosites CM, Arup, Langan; opened 2023;
#   4 storeys, ~113,500 GSF, 266 beds in 37 apartments, Scotty's Market (8,000 SF grocery) at the Forbes / Beeler
#   corner, green roof over the 1st-floor lobby, LEED Gold, ENR 2024 Best Project (Higher Ed). Floor 1 exists only
#   under the core and the east block (the bar's floor 1 is in the hill: CMU housing plans); the site falls ~7 m
#   from the north (Penton Rd woods, ground ~27.7) to Forbes Ave (~20).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "forbes_beeler_apartments", "FORBES_BEELER_APARTMENTS", "FORBES_BEELER_APARTMENTS_MASSING"

TH = -5.49
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# All roofs are low-slope standing-seam planes falling 0.066 m/m from a parapet on the inside / Forbes side to a
# gutter edge with no parapet (prof.py medians per 1 m slice: bar 35.33 at v -13.75 .. 36.39 at v -29.75; north band
# 35.33 at v -0.5 .. 36.39 at v -16.5; east wing 36.37 at 1.8 m from its W face .. 35.32 at 17.7 m).
SLOPE = 0.06625

# BAR (Forbes Ave block, 4 storeys on Forbes): S face v -31.15 [-31.26..-31.07] (p10/p90 per 1 m slice), N face
#   v -12.67 [-12.77..-12.58]; W end a shallow bow (OSM has the same V): u min per slice 433.4 at v -30, 431.6 at
#   v -23.5, 433.0 at v -14 (fit.py edge u min, z 33-40). The bar runs E under the core (core W face u 517.15).
#   Roof: zB(v) = 36.48 - SLOPE (v + 31.15) -> 36.48 at the S parapet, 35.26 at the N gutter (z constant along u:
#   p50 35.83 over u 440-445 and u 500-505).
#   Parapet along the S face and the W end: 36.75 (S edge cells 'b'), 36.5-37.0 on the W end, ~0.4 m.
BAR_S, BAR_N = -31.15, -12.67
BAR_RING = [(433.45, BAR_S), (519.30, BAR_S), (519.30, BAR_N), (433.30, BAR_N), (432.95, -14.5), (432.65, -16.5),
            (432.30, -19.0), (432.05, -21.5), (431.65, -23.5), (432.10, -25.5), (432.75, -27.5), (433.40, -29.5)]


def zB(u, v):
    return 36.48 - SLOPE * (v - BAR_S)


Z_BAR_PARAPET, BAR_PARAPET_W = 36.80, 0.40
# Study bays (glazed vertical stacks on the Forbes face, floor plan "STUDY" bumps): v min -32.27/-32.10/-32.0 at
#   u 456-460, 484-488, 511-515 (fit.py v min per slice; grid.py 0.5 m); tops p50 36.54/36.51/36.49 (zstat.py).
BAYS = [(456.0, 460.5), (484.2, 488.7), (510.8, 515.3)]
BAY_S, Z_BAY = -32.45, 36.60

# CORE (entrance / lift core, light panel, 1 storey higher): W face u 517.15 [517.0..517.3] for v -31..-17, then
#   u 519.0 (v -16..-13) tapering to 519.86 at v -8; N face v -7.17 [-7.27..-7.11]; E face u 533.6 for v -21..-8;
#   SE corner cut from (530.4, -30.4) to (533.6, -21.0) (u max 531.37 @-30, 532.12 @-28, 532.98 @-25, 533.47 @-22);
#   S face v -30.48 [-30.52..-30.43]. Parapet 'k' 39.0, roof 38.75 ('j'), z steps of 0.25 (grid.py base 34 step .25).
#   Mechanical well (Google 3D: open screened well with units on the white core): floor 35.5 ('6') at
#   u 518.6..531.2, v -28.9..-22.2; W units 37.75 ('f') at u 519.0..521.2 (v -28.9..-18.4) widening to u 523.2 for
#   v -22.2..-18.4; E unit 38.25 ('h') at u 529.8..531.2, v -28.9..-22.2.
# Review fix (REVIEW.md defect 3): the SE corner is a convex full-height white drum (Street View pano GgDY2R6l heading
#   330), not a straight chamfer: the ring now runs through the lidar edge fit (u max 531.37 @-30, 532.12 @-28,
#   532.98 @-25, 533.47 @-22).
CORE_DRUM = [(530.40, -30.48), (531.37, -30.00), (532.12, -28.00), (532.98, -25.00), (533.47, -22.00),
             (533.60, -21.00)]
CORE_RING = [(517.15, -30.48)] + CORE_DRUM + [(533.60, -7.17), (519.86, -7.17), (519.05, -16.50), (517.15, -16.50)]
Z_CORE_ROOF, Z_CORE_PARAPET, CORE_PARAPET_W = 38.75, 39.00, 0.40
WELL = (518.60, 531.20, -28.90, -22.20)
Z_WELL = 35.50
CORE_UNITS = [  # (name, ring, top)
    ("M_CoreUnitW", [(519.0, -28.9), (521.2, -28.9), (521.2, -22.2), (523.2, -22.2), (523.2, -18.4), (519.0, -18.4)],
     38.00),                                                    # review: lidar ~38.0 over the W unit
    ("M_CoreUnitE", [(529.8, -28.9), (531.2, -28.9), (531.2, -22.2), (529.8, -22.2)], 38.25),
]
# Glazed bay stack on the core's S face (Google 3D: curved glass stack at the porch): u 523.6..530.1
#   (u min 523.58-523.85, u max 529.18-530.40), S face v -33.45 [-33.50..-33.40]; top 35.25-35.5 -> 35.40.
CORE_BAY = (523.60, 530.10, -33.45, -30.48, 35.40)

# EAST BLOCK = north band (behind the lobby court, on the hill) + east wing along Beeler St, one hipped low-slope
#   roof. North band: N face v 0.49 [0.38..0.60] for u 524-570, then falls to -0.76 at u 579 (NE corner);
#   W end u 524.0 north of the core (u min 524.18..524.41, v -7..0), parapet 36.9 1 m wide (prof.py u 524-525);
#   S face (lobby court) v -18.00 [-18.09..-17.95], parapet 36.8-36.9.
#   East face: u 579.23 at v -1 .. 574.64 at v -40 (fit.py u max, z 34.5-36.5): uE(v) = 579.23 + 0.1177 (v + 1).
#   Wing W face: u 558.45 at v -20 .. 556.42 at v -37: uW(v) = 558.45 + 0.119 (v + 20); parapet 36.8-36.9.
#   Roof planes: zN(v) = 36.49 - SLOPE (v + 18) (north band), zE = 36.48 - SLOPE * d, d = distance from the W face
#   line (east wing); the two planes meet on a hip from the inner corner (uW(-18), -18) to the NE corner
#   (Google 3D shows the diagonal hip on the grey roof).
NB_N, NB_S, NB_W = 0.49, -18.00, 524.00
COS_SK = math.cos(math.atan(0.119))


def uE(v):
    return 579.23 + 0.1177 * (v + 1.0)


def uW(v):
    return 558.45 + 0.119 * (v + 20.0)


def zN(u, v):
    return 36.49 - SLOPE * (v - NB_S)


def zE(u, v):
    return 36.48 - SLOPE * (u - uW(v)) * COS_SK


NE = (uE(-0.80), -0.80)
INNER = (uW(NB_S), NB_S)
WING_S = -44.0      # the wing's ring stops under the market tower (which covers v < -38.3)
NB_RING = [(NB_W, NB_N), (NB_W, -7.17), (533.60, -7.17), (533.60, NB_S), INNER, NE, (570.50, 0.45)]
EW_RING = [INNER, (uW(WING_S), WING_S), (uE(WING_S), WING_S), NE]
Z_EB_PARAPET, EB_PARAPET_W = 36.90, 0.50

# MARKET TOWER (Scotty's Market corner, grey panel volume, curved Forbes/Beeler corner with ribbon glazing): flat roof
#   38.94 [38.88..39.01] (zstat.py), parapet 39.0-39.2 ~0.8 m (grid.py base 38 step .1). N face skewed with the wing:
#   v -38.34 at u 556 .. -40.0 at u 572-573; W face u 556.45 (v -39..-42) .. 555.83 (v -47); E face u 573.66 (v -41)
#   .. 572.98 (v -48) (the wing's wall below runs ~1 m further E, roof 35.2 strip); curved S/SW edge (v min per slice
#   at u 555..572: -46.38 -47.05 -47.78 -48.18 -48.63 -48.93 -49.13 -49.29 -49.37 -49.30 -49.18).
TOWER_RING = [(556.25, -38.30), (555.80, -45.80), (556.60, -46.90), (558.00, -47.55), (560.00, -48.05),
              (562.00, -48.50), (564.00, -48.85), (566.00, -49.10), (568.00, -49.25), (570.00, -49.35),
              (572.00, -49.25), (573.00, -48.90), (573.55, -45.00), (574.10, -40.10)]
Z_TOWER_ROOF, Z_TOWER_PARAPET, TOWER_PARAPET_W = 38.94, 39.10, 0.80

# LOBBY + PORCH (one storey, between core and east wing, Forbes side): roof plane 24.6 at v -20 rising to 25.8 at
#   v -34.5 (grid.py base 23 step .2: 24.6-24.8 at v -21..-23, 25.0-25.2 at -24..-27.5, 25.4-25.8 at -28..-34.5),
#   u 533.6..550.5, S edge v -34.8. Google 3D: green roof over the lobby (N part) and a dark metal porch canopy (S part,
#   the "front porch" in front of the core; open below). Split at v -27.5.
LOBBY = (533.60, 549.80, -18.40, -27.50)      # E edge 549.8: DSM 24.3 at u 548 vs the 24.0 walk level at u 550
PORCH = (533.60, 550.50, -27.50, -34.80)


def zL(u, v):
    return 24.60 + 0.0828 * (-20.0 - v)


# Low canopy strip along the wing's W face (market / lobby walkway): flat 24.02 [23.94..24.07] (raw points per 2 m
#   v-slice). Raw points and DSM agree it is ~2 m wide (u 553.3 .. W face) for v -46.5..-27.5 (ground 19.4-20.3:
#   3.7-4.6 m clear, a canopy, open below) and widens to the lobby (u 549.8) for v -27.5..-22.5. North of
#   v -22.5 the same 24.0 level runs on to the NB wall but the ground rises to 22.2-22.9 there (< 2 m: a landing /
#   terrace for the landscape pass, not modelled).
WALK = [(549.80, -22.50), (549.80, -27.50), (553.30, -27.50), (553.30, -46.50)]
Z_WALK = 24.02
CANOPY_T = 0.45

# Not modelled (NOTES.md): trees on the hill N of the building (z to 39.5 at v > 1), small round blobs N of the core
#   (u 512-523, v -9..1: shrubs / lamp heads), Forbes Ave street trees (v < -33).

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


def ground_min(ring_uv, buf=1.5):
    ring = [G(u, v) for u, v in ring_uv]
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
    "MAT_BuffBrick": ((0.62, 0.52, 0.38, 1), 0.85, 0.0),      # tan / "Hornbostel yellow" brick (ENR, Google 3D)
    "MAT_WhitePanel": ((0.86, 0.85, 0.81, 1), 0.7, 0.0),      # core: off-white panel (Google 3D)
    "MAT_AluminiumPanel": ((0.66, 0.66, 0.64, 1), 0.5, 0.3),  # market tower: light grey panel (Google 3D)
    "MAT_MetalRoof": ((0.62, 0.64, 0.65, 1), 0.45, 0.5),      # grey standing-seam low-slope roofs (Google 3D ribs)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),    # core / tower flat roofs: white membrane (top-down)
    "MAT_GreenRoof": ((0.24, 0.34, 0.15, 1), 0.95, 0.0),      # lobby green roof (CMU CDFD, top-down)
    "MAT_DarkBronze": ((0.12, 0.10, 0.08, 1), 0.45, 0.6),     # porch / walkway canopies: dark grey metal
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),      # rooftop units, screens
    "MAT_Glass": ((0.20, 0.27, 0.30, 1), 0.1, 0.2),           # glazed bay stacks (massing stand-in)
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


def prism(name, ring_uv, z0, ztop, wall, top, bottom=None):
    """closed vertical prism over a (possibly concave) CCW ring in grid G; ztop is a number or f(u, v) (a plane);
    material slots: 0 walls, 1 top, 2 bottom."""
    n = len(ring_uv)
    f = ztop if callable(ztop) else (lambda u, v: ztop)
    z0f = z0 if callable(z0) else (lambda u, v: z0)
    verts = [(*G(u, v), z0f(u, v)) for u, v in ring_uv] + [(*G(u, v), f(u, v)) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)


def rect(u0, u1, v0, v1):
    return [(min(u0, u1), min(v0, v1)), (max(u0, u1), min(v0, v1)), (max(u0, u1), max(v0, v1)),
            (min(u0, u1), max(v0, v1))]


def inset(ring, d):
    """offset a CCW ring inward by d (edge lines shifted left of travel, re-intersected)."""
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
        if abs(den) < 1e-9:
            out.append(q)
            continue
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


def ring_wall(name, outer, d, z0, z1, mat):
    """closed parapet ring: outer ring, inward offset by d, from z0 to z1 (numbers or f(u, v))."""
    inner = inset(outer, d)
    n = len(outer)
    f0 = z0 if callable(z0) else (lambda u, v: z0)
    f1 = z1 if callable(z1) else (lambda u, v: z1)
    V = ([(*G(u, v), f0(u, v)) for u, v in outer] + [(*G(u, v), f1(u, v)) for u, v in outer] +
         [(*G(u, v), f0(u, v)) for u, v in inner] + [(*G(u, v), f1(u, v)) for u, v in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])
    return add_mesh(name, V, F, [mat])


def edge_wall(name, pts, d, zbot, ztop, mat):
    """open parapet along a polyline pts (G), offset inward = to the LEFT of travel by d, mitred; closed solid."""
    n = len(pts)
    lines = []
    for i in range(n - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        L = math.hypot(x2 - x1, y2 - y1)
        lines.append((-(y2 - y1) / L, (x2 - x1) / L))
    inner = []
    for i in range(n):
        if i == 0 or i == n - 1:
            nx, ny = lines[0] if i == 0 else lines[-1]
            inner.append((pts[i][0] + nx * d, pts[i][1] + ny * d))
        else:
            (ax, ay), (bx, by) = lines[i - 1], lines[i]
            mx, my = ax + bx, ay + by
            k = d / max(mx * ax + my * ay, 1e-6)
            inner.append((pts[i][0] + mx * k, pts[i][1] + my * k))
    fb = zbot if callable(zbot) else (lambda u, v: zbot)
    ft = ztop if callable(ztop) else (lambda u, v: ztop)
    V = ([(*G(u, v), fb(u, v)) for u, v in pts] + [(*G(u, v), ft(u, v)) for u, v in pts] +
         [(*G(u, v), fb(u, v)) for u, v in inner] + [(*G(u, v), ft(u, v)) for u, v in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n - 1):
        j = i + 1
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])
    F.append([o0, o1, i1, i0])
    F.append([o0 + n - 1, i0 + n - 1, i1 + n - 1, o1 + n - 1])
    return add_mesh(name, V, F, [mat])


# ---- bar ----
zg_bar = ground_min(BAR_RING) - 1.0
prism("M_Bar", BAR_RING, zg_bar, zB, "MAT_BuffBrick", "MAT_MetalRoof")
# parapet: from the N gutter corner down the W end, then E along the S face (inside on the left of travel)
_bar_par = [(433.30, BAR_N)] + BAR_RING[4:] + [(433.45, BAR_S), (517.15, BAR_S)]
edge_wall("M_BarParapet", _bar_par, BAR_PARAPET_W, lambda u, v: zB(u, v) - 0.10, Z_BAR_PARAPET, "MAT_BuffBrick")
for k, (u0, u1) in enumerate(BAYS):
    prism(f"M_Bay{k + 1}", rect(u0, u1, BAY_S, BAR_S + 0.30), zg_bar, Z_BAY, "MAT_Glass", "MAT_RoofMembrane")

# ---- core ----
zg_core = ground_min(CORE_RING) - 1.0
prism("M_CoreBase", CORE_RING, zg_core, Z_WELL, "MAT_WhitePanel", "MAT_RoofMembrane")
wu0, wu1, wv0, wv1 = WELL
def _drum_u(v):
    """u of the SE drum polyline at v"""
    for (ua, va), (ub, vb) in zip(CORE_DRUM, CORE_DRUM[1:]):
        if va <= v <= vb:
            return ua + (ub - ua) * (v - va) / (vb - va)
    raise ValueError(v)


_d0, _d1 = (_drum_u(wv0), wv0), (_drum_u(wv1), wv1)   # the drum where the well's S and N edges meet it
_core_up = [  # the upper storey round the mechanical well (well floor Z_WELL); pieces share edges on the drum
    ("M_CoreUpN", [(517.15, wv1), _d1] + [p for p in CORE_DRUM if p[1] > wv1] +
     [(533.60, -7.17), (519.86, -7.17), (519.05, -16.50), (517.15, -16.50)]),
    ("M_CoreUpW", rect(517.15, wu0, -30.48, wv1)),
    ("M_CoreUpS", [(wu0, -30.48)] + [p for p in CORE_DRUM if p[1] < wv0] + [_d0, (wu0, wv0)]),
    ("M_CoreUpE", [(wu1, wv0), _d0] + [p for p in CORE_DRUM if wv0 < p[1] < wv1] + [_d1, (wu1, wv1)]),
]
for nm, ring in _core_up:
    prism(nm, ring, Z_WELL - 0.10, Z_CORE_ROOF, "MAT_WhitePanel", "MAT_RoofMembrane")
ring_wall("M_CoreParapet", CORE_RING, CORE_PARAPET_W, Z_CORE_ROOF - 0.10, Z_CORE_PARAPET, "MAT_WhitePanel")
for nm, ring, zt in CORE_UNITS:
    prism(nm, ring, Z_WELL - 0.10, zt, "MAT_MetalPanel", "MAT_MetalPanel")
bu0, bu1, bv0, bv1, bz = CORE_BAY
prism("M_CoreBay", rect(bu0, bu1, bv0, bv1 + 0.30), ground_min(rect(bu0, bu1, bv0, bv1)) - 1.0, bz, "MAT_Glass",
      "MAT_RoofMembrane")

# ---- east block (north band + east wing, hipped low-slope roof) ----
zg_east = ground_min(NB_RING + EW_RING) - 1.0
prism("M_NorthBand", NB_RING, zg_east, zN, "MAT_BuffBrick", "MAT_MetalRoof")
prism("M_EastWing", EW_RING, zg_east, zE, "MAT_BuffBrick", "MAT_MetalRoof")
# parapets on the high edges: NB W end (N -> S), NB S face (W -> E), wing W face (N -> S): inside on the left
edge_wall("M_NBParapetW", [(NB_W, NB_N), (NB_W, -7.17)], 1.00, lambda u, v: zN(u, v) - 0.10, Z_EB_PARAPET,
          "MAT_BuffBrick")
edge_wall("M_EBParapet", [(533.60, NB_S), INNER, (uW(-38.3), -38.3)], EB_PARAPET_W,
          lambda u, v: min(zN(u, v), zE(u, v)) - 0.10, Z_EB_PARAPET, "MAT_BuffBrick")

# ---- market tower ----
zg_tower = ground_min(TOWER_RING) - 1.0
prism("M_MarketTower", TOWER_RING, zg_tower, Z_TOWER_ROOF, "MAT_AluminiumPanel", "MAT_RoofMembrane")
ring_wall("M_TowerParapet", TOWER_RING, TOWER_PARAPET_W, Z_TOWER_ROOF - 0.10, Z_TOWER_PARAPET, "MAT_AluminiumPanel")

# ---- lobby (green roof), porch canopy, walkway canopy ----
lu0, lu1, lv0, lv1 = LOBBY
zg_lobby = ground_min(rect(lu0, lu1, lv0, lv1)) - 1.0
prism("M_Lobby", rect(lu0, lu1, lv1, lv0), zg_lobby, zL, "MAT_Glass", "MAT_GreenRoof")
pu0, pu1, pv0, pv1 = PORCH
prism("M_PorchCanopy", rect(pu0, pu1, pv1, pv0), lambda u, v: zL(u, v) - CANOPY_T, zL, "MAT_DarkBronze",
      "MAT_DarkBronze")
_walk = WALK + [(uW(-46.50), -46.50), (uW(-22.50), -22.50)]
prism("M_WalkCanopy", _walk, Z_WALK - CANOPY_T, Z_WALK, "MAT_DarkBronze", "MAT_DarkBronze")

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_GROUND bar", round(zg_bar, 2), "core", round(zg_core, 2), "east", round(zg_east, 2), "tower",
      round(zg_tower, 2), "lobby", round(zg_lobby, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
