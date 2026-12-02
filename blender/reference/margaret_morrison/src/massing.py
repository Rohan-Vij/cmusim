"""Margaret Morrison Carnegie Hall massing (PASS 1). Re-runnable; run headless:

    blender -b blender/margaret_morrison.blend --python blender/reference/margaret_morrison/src/massing.py

Rebuilds MARGARET_MORRISON > MARGARET_MORRISON_MASSING and saves the .blend.

Plan numbers are in the building grid frame G: u along TH = -15.5 deg (ESE), v = 90 deg further (NNE, up the
studio wing toward Forbes Ave / the Mall side):
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH.
Every wall line is a raw-point lidar roof edge (src/edges.py, 0.25 m slots); every roof is a robust least-squares
plane fit to the 2024 USGS lidar (src/planefit.py) or a p95 level from src/table.py / src/section.py. Pitched
planes are lifted ROOF_LIFT above the fit (the 1 m DSM keeps the high edge of each cell), flat roofs FLAT_LIFT.

Each block is a convex solid: plan rectangle (u0, u1, v0, v1) cut from below at local ground - 1 m (or a ZBOT
entry) and from above by the minimum of its roof planes. Blocks overlap where they meet. Curved parts (the
colonnade ring, the west drum, the east bow) are extruded plan polygons. See ../NOTES.md.

A plane is (a, b, c):  z = a + b*u + c*v  (absolute G coordinates).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/margaret_morrison/ref.json"
SLUGC = "MARGARET_MORRISON"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ROOF_LIFT = 0.05
FLAT_LIFT = 0.04


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def flat(z):
    return (z, 0.0, 0.0)


def pl_u(z0, u0, slope):
    """plane through z0 at u = u0 with dz/du = slope"""
    return (z0 - slope * u0, slope, 0.0)


def pl_v(z0, v0, slope):
    return (z0 - slope * v0, 0.0, slope)


# ---------------------------------------------------------------------------------------------
# Wall lines (G frame), all from src/edges.py at z > 28-30
U_NW_STRIP = 395.75   # west face of the studio (north) wing: 1.5 m lower strip (31.4) along the west side
U_NW_W = 397.0        # west eave of the studio wing's main roof (34.15)
U_NW_E_S = 410.35     # east face of the studio wing, south part (v < -188.6)
U_NW_E_N = 417.25     # east face of the studio wing, north part (wider)
V_NW_JOG = -188.6     # where the studio wing widens to the east
V_NW_S = -211.4       # south end of the studio wing roof (valley over the link to the west wing)
V_NW_N = -166.95      # north eave of the studio wing main roof
V_N_STRIP = -164.2    # north face of the low north strip
U_NWC_W = 393.6       # north-west corner piece (u 393.6..397, v -172.5..-166.95)

U_WW_W, U_WW_E = 394.85, 410.45   # west wing (south block, hollow side)
U_EW_W, U_EW_E = 428.9, 444.3     # east wing
V_SB_S_W, V_SB_S_E = -243.9, -243.65   # south faces of the two wings
V_SB_N_W, V_SB_N_E = -213.6, -213.7    # north faces of the two wings
V_CB_N, V_CB_S = -218.0, -233.9        # central bar (between the wings, ridge along u at v -225.6)

# Studio-wing main roof: low hip, eaves 34.15, flat top 34.75 (the troughs between the sawtooth skylights)
NW_MAIN = 34.75
NW_EAVE = 34.15
NW_SL = 0.3

# Sawtooth skylight rows across the studio wing (peak v per tooth: median of z > 36.6 points, src)
PEAKS_S = [-208.95, -204.13, -199.33, -194.52, -189.70]   # south part, plateau u 400.8..406.6
PEAKS_N = [-184.92, -180.14, -175.37, -170.52]            # north part, plateau u 400.8..411.9
T_TOP = 36.92

# Hip planes of the south block (planefit.py, med |res| 0.02-0.08 m)
WW_W = (-176.347, 0.5287, 0.0012)
WW_E = (249.22, -0.5287, 0.0)            # mirror of WW_W about the ridge u 402.73 (inner side mixes with the ring)
WW_S = (146.957, -0.0024, 0.4661)
WW_N = (-63.313, 0.0136, -0.4229)
EW_E = (260.371, -0.5153, -0.0040)
EW_W = (-188.68, 0.5153, 0.0)            # mirror of EW_E about the ridge u 436.6
EW_S = (150.472, -0.0112, 0.4647)
EW_N = (-58.079, -0.0111, -0.4461)
CB_N = (-33.377, 0.0036, -0.2946)
CB_S = (93.973, -0.0018, 0.2599)
# steep lower band of the bar's south slope behind the court front (review defect 2: raw-point probe at 0.5 m,
# between the dormers 30.1 at v -233.5 rising ~1.1 m/m to 32.4 at v -231.5, then the CB_S plane)
CB_S_STEEP = pl_v(30.1, -233.5, 1.15)
RIDGE = 36.3                              # flat ridges of both wings (v -235.3..-222.6)


def pyramid(cu, cv, apex, slope):
    return [pl_u(apex, cu, -slope), pl_u(apex, cu, slope), pl_v(apex, cv, -slope), pl_v(apex, cv, slope)]


# (name, (u0, u1, v0, v1), [planes], wall material, roof material)
BLOCKS = [
    # ---- studio (north) wing: main hip roof, west strip, north-west corner, north strip + central gable / porch
    ("M_Studio_S", (U_NW_W, U_NW_E_S, V_NW_S, V_NW_JOG),
     [flat(NW_MAIN), pl_u(NW_EAVE, U_NW_W, NW_SL), pl_u(NW_EAVE, U_NW_E_S, -NW_SL), pl_v(NW_EAVE, V_NW_S, NW_SL)],
     "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_Studio_N", (U_NW_W, U_NW_E_N, V_NW_JOG - 0.2, V_NW_N),
     [flat(NW_MAIN), pl_u(NW_EAVE, U_NW_W, NW_SL), pl_u(NW_EAVE, U_NW_E_N, -NW_SL), pl_v(NW_EAVE, V_NW_N, -NW_SL)],
     "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_Studio_WestStrip", (U_NW_STRIP, U_NW_W + 0.2, V_NW_S, -172.5), [flat(31.4)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Studio_NWCorner", (U_NWC_W, U_NW_W + 0.2, -172.7, V_NW_N + 0.2), [flat(32.2)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Studio_NorthStrip", (U_NWC_W, U_NW_E_N, V_NW_N - 0.2, V_N_STRIP), [flat(31.9)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Studio_NorthGable", (404.2, 409.6, V_NW_N - 0.2, V_N_STRIP), [flat(35.6)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Studio_NorthPorch", (404.6, 409.4, V_N_STRIP - 0.1, -162.3), [flat(32.2)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # east side of the studio wing (low ground, DEM ~5): a one-storey entry roof at the jog (12.4) and a low
    # areaway wall / canopy 1.3 m wide along the south part (9.45). Hard surfaces (point spread < 0.2 m), not trees.
    ("M_Studio_EastEntry", (U_NW_E_S - 0.2, U_NW_E_N, -190.4, V_NW_JOG + 0.2), [flat(12.4)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Studio_EastAreaway", (412.0, 413.3, -210.6, -197.0), [flat(9.45)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    # low link between the studio wing and the west wing (roof valley 31-32.5) and its chimney stack
    ("M_Link", (U_NW_STRIP, U_NW_E_S, V_SB_N_W - 0.3, V_NW_S + 0.2), [flat(32.0)], "MAT_BuffBrick", "MAT_RoofMembrane"),
    ("M_Link_Chimney", (402.6, 405.2, -214.3, -211.6), [flat(36.8)], "MAT_BuffBrick", "MAT_BuffBrick"),
    # ---- south block: two hipped wings (ridges along v at u 402.73 / 436.6) and the central bar (ridge along u)
    ("M_WestWing", (U_WW_W, U_WW_E, V_SB_S_W, V_SB_N_W), [WW_W, WW_E, WW_S, WW_N, flat(RIDGE)], "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_EastWing", (U_EW_W, U_EW_E, V_SB_S_E, V_SB_N_E), [EW_W, EW_E, EW_S, EW_N, flat(RIDGE)], "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_CentralBar", (405.8, 433.6, V_CB_S, V_CB_N), [CB_N, CB_S, CB_S_STEEP], "MAT_BuffBrick", "MAT_MetalRoof"),
    # (the bar runs on into both wings: its ridge 34.55 shows from u 406.5 to 433.5 between the wing hips)
    # two square pavilions with pyramid caps flanking the rotunda, and the west one's chimney
    ("M_TowerW", (407.5, 413.1, -234.95, -229.35), pyramid(410.3, -232.15, 36.95, 0.42), "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_TowerE", (426.6, 432.0, -234.95, -229.35), pyramid(429.3, -232.15, 36.95, 0.42), "MAT_BuffBrick", "MAT_MetalRoof"),
    ("M_TowerW_Chimney", (408.0, 410.6, -231.85, -229.9), [flat(37.7)], "MAT_BuffBrick", "MAT_BuffBrick"),
    # one-storey-lower entrance front between the pavilions: the flat north side of the rotunda court (roof 26.4)
    ("M_RotundaFront", (409.5, 430.0, -235.3, V_CB_S + 0.1), [flat(26.4)], "MAT_BuffBrick", "MAT_RoofMembrane"),
]

# Blocks that start on a roof, not at the ground
ZBOT = {"M_Link_Chimney": 31.0, "M_TowerW_Chimney": 35.0, "M_Studio_NorthGable": 30.5}

# Sawtooth skylight rows on the studio wing roof (body + plateau cap per row)
for side, peaks, u1_cap, east in (("S", PEAKS_S, 406.6, 1.3), ("N", PEAKS_N, 411.9, 0.6)):
    u_hi = u1_cap + (T_TOP - NW_MAIN + 0.3) / east
    for k, p in enumerate(peaks):
        ends = [pl_u(T_TOP, 400.8, 1.3), pl_u(T_TOP, u1_cap, -east)]
        BLOCKS.append(("M_Saw%s%d" % (side, k), (398.8, u_hi, p - 1.6, p + 3.3),
                       [pl_v(T_TOP, p - 0.35, 2.1), pl_v(36.1, p + 0.5, -0.59)] + ends, "MAT_MetalRoof", "MAT_MetalRoof"))
        BLOCKS.append(("M_Saw%s%d_Cap" % (side, k), (398.8, u_hi, p - 0.35, p + 0.35),
                       [flat(T_TOP)] + ends, "MAT_MetalRoof", "MAT_MetalRoof"))
        ZBOT["M_Saw%s%d" % (side, k)] = NW_MAIN - 0.4
        ZBOT["M_Saw%s%d_Cap" % (side, k)] = 35.6
# In the two middle gaps of the north part the trough is replaced by a thin high fin (37.4-37.6, 0.5 m) and a
# 36.8 band just north of it (fine sections at u 402-406 and 408-413 agree), not a fall to 34.5. Review defect 12:
# the band is 1.0 m wide and runs on from the fin without a gap (0.5 m probe: 36.1-37.5 / 35.3-36.9 mixed rows).
for k, (f0, f1, ft, b0, b1, bt) in enumerate(((-182.5, -182.0, 37.55, -182.0, -181.0, 36.8),
                                             (-177.75, -177.25, 37.45, -177.25, -176.25, 36.8))):
    BLOCKS.append(("M_SawFin%d" % k, (400.3, 413.6, f0, f1), [flat(ft)], "MAT_MetalRoof", "MAT_MetalRoof"))
    BLOCKS.append(("M_SawBand%d" % k, (400.3, 413.6, b0, b1), [flat(bt)], "MAT_MetalRoof", "MAT_MetalRoof"))
    BLOCKS.append(("M_SawFill%d" % k, (399.5, 414.5, f0 - 1.0, b1 + 0.3), [flat(35.25)], "MAT_MetalRoof", "MAT_MetalRoof"))
    for nm in ("M_SawFin%d" % k, "M_SawBand%d" % k, "M_SawFill%d" % k):
        ZBOT[nm] = NW_MAIN - 0.4

# ---- curved parts: (name, plan polygon [(u, v)...], top z, wall material, roof material, z_bot or None)
RC = (419.78, -236.2)     # rotunda court centre (outer-rim circle fit, src/ringfit.py / rays.py)
R_IN, R_OUT = 10.25, 13.55
COL_TOP = 25.0            # underside of the colonnade entablature


def arc(c, r, a0, a1, n):
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def circle(c, r, n):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


# east bow: circular segment east of the wing (OSM arc; lidar u 444.3..447.9, v -236.7..-221.6), centre u 438.35
_bow = [p for p in arc((438.35, -229.15), 9.55, -52.2, 52.2, 12)]
PRISMS = [
    # semicircular colonnade: entablature ring on columns (open below), roof 27.45 (lidar p95 27.4)
    ("M_Colonnade", arc(RC, R_OUT, -176, -4, 28) + arc(RC, R_IN, -4, -176, 28), 27.45, "MAT_Limestone", "MAT_RoofMembrane", COL_TOP),
    # west drum (round bay on the hollow side; raw-point rim u 387.26 at v -229, circle 5.6 m), roof 26.65
    ("M_WestDrum", circle((392.9, -229.3), 5.6, 24), 26.65, "MAT_BuffBrick", "MAT_RoofMembrane", None),
    ("M_EastBow", [(U_EW_E - 0.3, -236.7)] + [(max(u, U_EW_E - 0.3), v) for (u, v) in _bow] + [(U_EW_E - 0.3, -221.6)],
     27.4, "MAT_BuffBrick", "MAT_RoofMembrane", None),
]
# colonnade columns (simple octagonal shafts; the facade pass replaces them with the real order)
COLUMNS = [(RC[0] + 0.5 * (R_IN + R_OUT) * math.cos(math.radians(a)), RC[1] + 0.5 * (R_IN + R_OUT) * math.sin(math.radians(a)))
           for a in range(-165, -14, 15)]

MATS = {
    "MAT_BuffBrick": (0.80, 0.71, 0.55, 1),     # buff Hornbostel brick (campus palette)
    "MAT_Limestone": (0.86, 0.83, 0.76, 1),     # cast stone / terracotta trim (colonnade, cornices)
    "MAT_MetalRoof": (0.70, 0.71, 0.70, 1),     # light grey hip roofs (standing seam) and the skylight rows
    "MAT_RoofMembrane": (0.72, 0.72, 0.70, 1),  # flat roofs
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def ground_min_pts(pts):
    best = None
    for (u, v) in pts:
        x, y = W(u, v)
        i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
        if 0 <= i < NX and 0 <= j < NY:
            z = DZ[j * NX + i]
            best = z if best is None else min(best, z)
    return best


def ground_min(u0, u1, v0, v1, buf=1.5):
    return ground_min_pts([(a, b) for a in np.linspace(u0 - buf, u1 + buf, 12) for b in np.linspace(v0 - buf, v1 + buf, 12)])


parent = bpy.data.collections.get(SLUGC)
if parent is None:
    parent = bpy.data.collections.new(SLUGC)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUGC + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUGC + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    m.diffuse_color = col
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85


def finish(name, bm, wall_mat, roof_mat):
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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


def convex_block(name, rect, planes, z_bot, wall_mat, roof_mat):
    """Solid = {u0<=u<=u1, v0<=v<=v1, z>=z_bot, z <= every roof plane}. Vertices by enumerating plane triples."""
    u0, u1, v0, v1 = rect
    u0, u1 = min(u0, u1), max(u0, u1)
    v0, v1 = min(v0, v1), max(v0, v1)
    H = [((-1, 0, 0), -u0), ((1, 0, 0), u1), ((0, -1, 0), -v0), ((0, 1, 0), v1), ((0, 0, -1), -z_bot)]
    for (a, b, c) in planes:
        a += ROOF_LIFT if (abs(b) > 0.1 or abs(c) > 0.1) else FLAT_LIFT
        H.append(((-b, -c, 1.0), a))           # z <= a + b u + c v
    N = np.array([h[0] for h in H], float)
    D = np.array([h[1] for h in H], float)
    pts = []
    n = len(H)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                A = N[[i, j, k]]
                if abs(np.linalg.det(A)) < 1e-9:
                    continue
                p = np.linalg.solve(A, D[[i, j, k]])
                if np.all(N @ p <= D + 1e-6) and not any(np.linalg.norm(p - q) < 1e-4 for q in pts):
                    pts.append(p)
    bm = bmesh.new()
    vs = [bm.verts.new((*W(p[0], p[1]), p[2])) for p in pts]
    bmesh.ops.convex_hull(bm, input=vs)
    return finish(name, bm, wall_mat, roof_mat)


def prism(name, poly, z_top, z_bot, wall_mat, roof_mat):
    """Closed extrusion of a simple plan polygon (u, v) from z_bot to z_top (+FLAT_LIFT)."""
    bm = bmesh.new()
    zt = z_top + FLAT_LIFT
    bot = [bm.verts.new((*W(u, v), z_bot)) for (u, v) in poly]
    top = [bm.verts.new((*W(u, v), zt)) for (u, v) in poly]
    n = len(poly)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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


tris = 0


def count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


for name, rect, planes, wm, rm in BLOCKS:
    zb = ZBOT.get(name, ground_min(*rect) - 1.0)
    ob = convex_block(name, rect, planes, zb, wm, rm)
    t = count(ob)
    tris += t
    print("  %-24s z_bot %6.2f  top %6.2f  tris %d" % (name, zb, max(v.co.z for v in ob.data.vertices), t))
for name, poly, zt, wm, rm, zb in PRISMS:
    us, vs = [p[0] for p in poly], [p[1] for p in poly]
    zb = zb if zb is not None else ground_min(min(us), max(us), min(vs), max(vs)) - 1.0
    ob = prism(name, poly, zt, zb, wm, rm)
    t = count(ob)
    tris += t
    print("  %-24s z_bot %6.2f  top %6.2f  tris %d" % (name, zb, zt, t))
for i, (cu, cv) in enumerate(COLUMNS):
    zb = ground_min(cu - 0.6, cu + 0.6, cv - 0.6, cv + 0.6, buf=0.5) - 0.3
    ob = prism("M_Colonnade_Col%02d" % i, circle((cu, cv), 0.55, 8), COL_TOP + 0.05, zb, "MAT_Limestone", "MAT_Limestone")
    tris += count(ob)
print("massing objects", len(coll.objects), "triangles", tris)
bpy.ops.wm.save_mainfile()
