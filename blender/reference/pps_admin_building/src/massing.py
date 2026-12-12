# Pittsburgh Public Schools Administration Building (341 S Bellefield Ave, 1927, Italian Renaissance) massing for
# CMU Sim. Re-runnable; rebuilds PPS_ADMIN_BUILDING > PPS_ADMIN_BUILDING_MASSING and saves the .blend:
#   blender -b blender/pps_admin_building.blend --python blender/reference/pps_admin_building/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in ref.json (src/wing_fit.py,
# src/fit_edges.py, src/walls.py, src/gridmap.py; see NOTES.md).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid: origin O = (-445, -35) world, rotated +5.5 deg (CCW): x = OX + u cos - v sin, y = OY + u sin + v cos.
#       u runs east along Filmore St (north wing), v north along S Dithridge St (east wing). North and east eaves are
#       straight to < 0.1 m over 53 / 88 m at 5.5 deg. The west wing follows S Bellefield Ave (13.5 deg off v), the
#       south wing is ~1.2 deg off u (it is parallel to world X).
# Plan: a trapezoidal ring of four hipped wings round a courtyard. Every wing: eave 22.35, ridge 24.58, pitch ~0.5
# (S wing 0.43, it is 1.4 m wider). Two raised hipped pavilions sit on the courtyard half of the E and W wings.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "pps_admin_building", "PPS_ADMIN_BUILDING", "PPS_ADMIN_BUILDING_MASSING"

TH = 5.5
OX, OY = -445.0, -35.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Each wing: reference line pa -> pb (CCW round the ring, so inward = left) and offsets d(t) = d0 + k t (t = metres
# from pa) of its outer eave and inner (courtyard) eave, fitted per 2 m slice (src/wing_fit.py: outer eave = p0.5 of
# roof points on the outer slope plane, inner eave = p99.5 on the inner plane; |res| median 0.03-0.06 m).
WINGS = [
    # name, pa, pb, outer (d0, k), inner (d0, k)
    ("S", (-3.0, -47.1), (28.4, -44.0), (0.00, 0.0210), (11.10, 0.0080)),    # Forbes Ave side, 10.9-11.1 m wide
    ("E", (28.4, -44.5), (28.4, 43.3), (0.087, -0.00053), (9.547, 0.0)),     # S Dithridge St, 9.46 m
    ("N", (28.4, 43.3), (-24.6, 43.3), (-0.032, 0.00255), (9.521, 0.0002)),  # Filmore St, 9.55 m
    ("W", (-24.6, 43.3), (-3.6, -47.5), (-0.038, 0.00976), (9.389, 0.01142)),  # S Bellefield Ave (main front), 9.4-9.5 m
]
Z_EAVE = 22.40      # eave edge, outer p50 22.34-22.38 / inner 22.30-22.35 over all wings, +0.05 (see Z_RIDGE)
Z_RIDGE = 24.63     # ridge, slope-plane intercepts 24.57-24.61 on every wing; both levels +0.05 because the raw
                    # returns sat a median 0.067 m above the first build (src/raw_residual.py)
Z_SOFFIT = 22.00    # underside of the eave / top of the wall (cornice: not resolvable, ~0.35 m fascia)
OVERHANG = 0.55     # eave beyond the wall face: N wall returns p50 42.65 vs eave 43.27, E 27.85 vs 28.34, W 0.5-0.6

# Raised pavilions on the courtyard half of the E and W wings (cross-hipped blocks one storey above the main roof).
# Lidar (src: pavilion probe in NOTES.md): d 4.85..9.55 from the outer eave (main ridge -> inner eave), eave 25.75
# (edge bins p50 25.81-25.93, slope 0.48), ridge 26.88 (max 26.79-26.92); E t 41.0..53.6, W t 40.1..52.7.
PAV = [("E", 41.00, 53.60), ("W", 40.10, 52.70)]
PAV_D0, PAV_D1 = 4.85, 9.60
Z_PAV_EAVE, Z_PAV_RIDGE = 25.75, 26.88

# Courtyard annex (1-storey-above-plinth service block filling the S end of the courtyard): flat roof 18.47
# (p10/p50/p90 18.39/18.47/18.75, 1379 points) from the S wing to v -26.6, wall to wall.
Z_ANNEX = 18.47
V_ANNEX_N = -26.6
# Plant room on it: z 19.0-20.6 points u 3.0..11.5, v -33.6..-27.6 (histogram mode 19.0-19.5). Two cooling units on
# that: z 22-23.5 points (mode 23.0, p90 23.30) u 6.0..10.5, v -32.0..-28.4 in two columns.
Z_PLANT = 19.30
Z_UNIT = 23.25

# Chimneys / vent stacks standing > 0.7 m above the roof (src/raw_residual.py clusters, extents p5..p95 of the returns,
# top ~ p90): (name, u0, u1, v0, v1, top). The big N-wing stack (boiler flue) is 2 x 2 m and 4.6 m above the ridge.
CHIMNEYS = [
    ("N_Stack", 7.40, 9.50, 38.40, 40.45, 29.25),
    ("N_1", -2.90, -1.60, 35.60, 36.90, 24.66),
    ("N_2", 17.45, 18.40, 35.60, 36.80, 25.25),
    ("E_1", 20.55, 21.75, -28.10, -27.35, 25.20),
    ("E_2", 21.20, 22.95, 9.05, 9.90, 25.70),
    ("S_1", 10.30, 12.80, -38.90, -38.00, 25.45),
    ("S_2", 7.55, 8.45, -39.40, -38.00, 25.45),
    ("S_3", 16.45, 17.25, -38.40, -37.40, 25.35),
    ("W_1", -0.85, 0.55, -28.90, -27.60, 24.68),
    ("W_2", -14.20, -13.10, 27.40, 28.10, 25.20),
]


def wing_frame(pa, pb):
    (ax, ay), (bx, by) = pa, pb
    L = math.hypot(bx - ax, by - ay)
    e = ((bx - ax) / L, (by - ay) / L)
    n = (-e[1], e[0])
    return L, e, n


def offset_line(pa, pb, d0, k):
    """the line d(t) = d0 + k t as two points (u, v)"""
    L, e, n = wing_frame(pa, pb)
    p0 = (pa[0] + n[0] * d0, pa[1] + n[1] * d0)
    d1 = d0 + k * L
    p1 = (pb[0] + n[0] * d1, pb[1] + n[1] * d1)
    return p0, p1


def isect(l1, l2):
    (x1, y1), (x2, y2) = l1
    (x3, y3), (x4, y4) = l2
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    a = x1 * y2 - y1 * x2
    b = x3 * y4 - y3 * x4
    return ((a * (x3 - x4) - (x1 - x2) * b) / den, (a * (y3 - y4) - (y1 - y2) * b) / den)


def shift(line, d):
    """move a line d to its left (inward)"""
    (x1, y1), (x2, y2) = line
    L = math.hypot(x2 - x1, y2 - y1)
    nx, ny = -(y2 - y1) / L, (x2 - x1) / L
    return ((x1 + nx * d, y1 + ny * d), (x2 + nx * d, y2 + ny * d))


def ring(lines):
    """corner i = intersection of line i-1 and line i (corner at the START of wing i)"""
    return [isect(lines[i - 1], lines[i]) for i in range(len(lines))]


OUT = [offset_line(pa, pb, *o) for _, pa, pb, o, _i in WINGS]
INN = [offset_line(pa, pb, *i) for _, pa, pb, _o, i in WINGS]
MID = []
for lo, li in zip(OUT, INN):
    MID.append((((lo[0][0] + li[0][0]) / 2, (lo[0][1] + li[0][1]) / 2), ((lo[1][0] + li[1][0]) / 2, (lo[1][1] + li[1][1]) / 2)))
WALL_O = [shift(l, OVERHANG) for l in OUT]
WALL_I = [shift(l, -OVERHANG) for l in INN]
C_OUT, C_INN, C_MID = ring(OUT), ring(INN), ring(MID)
C_WO, C_WI = ring(WALL_O), ring(WALL_I)

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, rg):
    ins = False
    n = len(rg)
    for i in range(n):
        x1, y1 = rg[i]
        x2, y2 = rg[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(rg, buf=1.5):
    xs = [p[0] for p in rg]
    ys = [p[1] for p in rg]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, rg) or any(pip(x + dx, y + dy, rg) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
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
    "MAT_Limestone": ((0.80, 0.77, 0.70, 1), 0.85, 0.0),       # ashlar limestone walls (Street View: warm light grey)
    "MAT_RoofTileRed": ((0.52, 0.27, 0.20, 1), 0.8, 0.0),      # red clay tile hips (aerial)
    "MAT_RoofMembraneDark": ((0.35, 0.35, 0.36, 1), 0.85, 0.0),  # courtyard annex flat roof
    "MAT_Concrete": ((0.70, 0.69, 0.66, 1), 0.85, 0.0),        # annex walls, plant room
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),       # cooling units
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


def solid(name, verts, faces, mats, fmat, **props):
    """verts: world xyz; faces: index lists, CCW seen from outside; fmat: material index per face"""
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for f, mi in zip(faces, fmat):
        bf = bm.faces.new([bv[i] for i in f])
        bf.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    for k, v in props.items():
        ob[k] = v
    coll.objects.link(ob)
    built.append((name, len(me.polygons)))
    return ob


def prism(name, ring_uv, z0, z1, mat="MAT_Limestone", roofmat=None):
    rg = [G(*p) for p in ring_uv]
    a = sum(rg[i - 1][0] * rg[i][1] - rg[i][0] * rg[i - 1][1] for i in range(len(rg)))
    if a < 0:
        rg = rg[::-1]
    n = len(rg)
    verts = [(x, y, z0) for x, y in rg] + [(x, y, z1) for x, y in rg]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    mats = [mat] + ([roofmat] if roofmat and roofmat != mat else [])
    fmat = [0, len(mats) - 1] + [0] * n
    return solid(name, verts, faces, mats, fmat, z_base=round(z0, 2), z_top=z1)


# ---- walls: one mitred prism per wing between the outer and courtyard wall lines ----
Z_BASE = ground_min([G(*p) for p in C_WO]) - 1.0
NW = len(WINGS)
for i, (wn, *_r) in enumerate(WINGS):
    j = (i + 1) % NW
    prism(f"M_Wing_{wn}", [C_WO[i], C_WO[j], C_WI[j], C_WI[i]], Z_BASE, Z_SOFFIT)

# ---- hipped ring roof: per wing a closed solid (soffit 22.00 -> eave 22.35 -> ridge 24.58), hips and valleys
# where the ridge lines meet; the end faces are mitres shared with the neighbouring wing ----
for i, (wn, *_r) in enumerate(WINGS):
    j = (i + 1) % NW
    o0, o1, m0, m1, i0, i1 = C_OUT[i], C_OUT[j], C_MID[i], C_MID[j], C_INN[i], C_INN[j]
    P = [G(*o0), G(*o1), G(*i1), G(*i0), G(*m0), G(*m1)]
    verts = [(P[0][0], P[0][1], Z_SOFFIT), (P[1][0], P[1][1], Z_SOFFIT), (P[2][0], P[2][1], Z_SOFFIT), (P[3][0], P[3][1], Z_SOFFIT),
             (P[0][0], P[0][1], Z_EAVE), (P[1][0], P[1][1], Z_EAVE), (P[2][0], P[2][1], Z_EAVE), (P[3][0], P[3][1], Z_EAVE),
             (P[4][0], P[4][1], Z_RIDGE), (P[5][0], P[5][1], Z_RIDGE)]
    faces = [[3, 2, 1, 0],            # soffit
             [0, 1, 5, 4],            # outer fascia
             [2, 3, 7, 6],            # courtyard fascia
             [4, 5, 9, 8],            # outer slope
             [6, 7, 8, 9],            # courtyard slope
             [3, 0, 4, 8, 7],         # mitre at the start corner
             [1, 2, 6, 9, 5]]         # mitre at the end corner
    solid(f"M_Roof_{wn}", verts, faces, ["MAT_RoofTileRed", "MAT_Limestone"], [1, 1, 1, 0, 0, 1, 1],
          z_base=Z_SOFFIT, z_top=Z_RIDGE)

# ---- raised pavilions: box from below the main roof to 25.75 + hip roof to 26.88, ridge along the wing ----
for wn, t0, t1 in PAV:
    k = [w[0] for w in WINGS].index(wn)
    _n, pa, pb, (od0, ok), _i = WINGS[k]
    L, e, n = wing_frame(pa, pb)

    def LT(t, d):
        dd = od0 + ok * t + d
        return G(pa[0] + e[0] * t + n[0] * dd, pa[1] + e[1] * t + n[1] * dd)
    h = (PAV_D1 - PAV_D0) / 2
    dm = (PAV_D0 + PAV_D1) / 2
    zb = Z_SOFFIT - 0.05
    q = [LT(t0, PAV_D0), LT(t1, PAV_D0), LT(t1, PAV_D1), LT(t0, PAV_D1)]
    r0, r1 = LT(t0 + h, dm), LT(t1 - h, dm)
    verts = [(x, y, zb) for x, y in q] + [(x, y, Z_PAV_EAVE) for x, y in q] + [(r0[0], r0[1], Z_PAV_RIDGE), (r1[0], r1[1], Z_PAV_RIDGE)]
    faces = [[3, 2, 1, 0], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],
             [4, 5, 9, 8], [5, 6, 9], [6, 7, 8, 9], [7, 4, 8]]
    solid(f"M_Pavilion_{wn}", verts, faces, ["MAT_Limestone", "MAT_RoofTileRed"], [0, 0, 0, 0, 0, 1, 1, 1, 1],
          z_base=round(zb, 2), z_top=Z_PAV_RIDGE)

# ---- courtyard annex + plant room + cooling units ----
# annex outline: courtyard wall corners of the S wing, then the W and E courtyard wall lines cut at v = V_ANNEX_N
iS, iE, iW = 0, 1, 3


def at_v(line, v):
    (u1, v1), (u2, v2) = line
    return (u1 + (u2 - u1) * (v - v1) / (v2 - v1), v)


annex = [C_WI[iS], C_WI[iE], at_v(WALL_I[iE], V_ANNEX_N), at_v(WALL_I[iW], V_ANNEX_N)]
prism("M_Annex", annex, ground_min([G(*p) for p in annex]) - 1.0, Z_ANNEX, mat="MAT_Concrete", roofmat="MAT_RoofMembraneDark")
prism("M_PlantRoom", [(3.0, -33.6), (11.5, -33.6), (11.5, -27.6), (3.0, -27.6)], Z_ANNEX - 0.05, Z_PLANT, mat="MAT_Concrete")
prism("M_CoolingUnit_A", [(6.0, -32.0), (7.7, -32.0), (7.7, -28.4), (6.0, -28.4)], Z_PLANT - 0.05, Z_UNIT, mat="MAT_MetalPanel")
prism("M_CoolingUnit_B", [(8.7, -32.0), (10.5, -32.0), (10.5, -28.4), (8.7, -28.4)], Z_PLANT - 0.05, Z_UNIT, mat="MAT_MetalPanel")

# ---- chimneys: base inside the roof solid (soffit), brick/limestone stacks ----
for cn, u0, u1, v0, v1, top in CHIMNEYS:
    prism(f"M_Chimney_{cn}", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], Z_SOFFIT + 0.2, top, mat="MAT_Limestone")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("corners out", [tuple(round(c, 2) for c in G(*p)) for p in C_OUT])
print("corners wall", [tuple(round(c, 2) for c in G(*p)) for p in C_WO])
print("TRIS", tris, "Z_BASE", round(Z_BASE, 2))

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
