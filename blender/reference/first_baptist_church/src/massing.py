"""First Baptist Church (Pittsburgh, Bertram Goodhue / Cram, Goodhue & Ferguson, 1909-12) massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/first_baptist_church.blend \
        --python blender/reference/first_baptist_church/src/massing.py

Rebuilds FIRST_BAPTIST_CHURCH > FIRST_BAPTIST_CHURCH_MASSING and saves the .blend.  Not a CMU building (cmu:false).

Plan frame TH = 43.5 deg CCW from east (fitted to the lidar: the two nave slate planes have no u gradient at 43.5;
the OSM outline runs at ~43 deg):
  u runs ~NE along the nave (SW chancel end u -280.45 -> NE gable on the Bellefield side u -232.75),
  v runs ~NW across it (south transept gable v 638.7 -> Bayard St wing front v 675.5).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
Grade 14.2 (south, Schenley Place side) .. 16.5 (north-west, Bayard St); every number is from the 2024 USGS 3DEP
lidar (src/grid.py, src/planes.py, src/probe.py; see NOTES.md).

  M_Nave / M_NaveRoof         nave walls u -276.3..-232.75, v 643.3..657.3, eave/gutter 33.7; slate planes at 53.8 deg
                              (1.364) meeting in the ridge 41.46 at v 650.4; NE end is a gable wall (M_GableNE).
  M_Chancel / M_ChancelRoof   narrower chancel u -280.45..-276.3, v 645.1..655.7, same slate planes, hipped SW end
                              (eave 35.1 on the end wall).
  M_Transept / M_TransRoof    transept u -267.5..-256.3, v 638.7..661.9, eave 33.7, ridge 39.5 along v at u -261.88;
                              gable walls at both ends (M_TransGable_S / _N).
  M_Lantern / M_Spire         slender copper fleche over the crossing (u -261.75, v 650.4): octagonal lantern stage
                              (apothem 1.6) from the ridges to 52.0, octagonal needle spire to 69.6 (lidar tip 69.5).
  M_Stack                     tall square stone chimney in the SW angle of nave and south transept, top 39.5.
  M_AisleS / M_AisleN         low lean-to aisles under the nave windows (21.4 / 21.6).
  M_VestibuleSE               flat-roofed vestibule east of the south transept (21.7).
  M_LeanToSW                  low strip on the south side between chancel and transept (21.5).
  M_Wing*                     parish-house wing on the Bayard St (north-west) side, u -274.0..-250.3, v 657.3..675.5:
                              flat 23.0 core, gabled west range (ridge 26.07 along v at u -270.62), north range
                              (ridge 25.17 along u at v 672.5), east range (ridge 25.0 along v at u -253.5), a raised
                              centre block (24.6) and two chimneys.
  M_PorchNE                   flat-roofed entrance porch across the NE gable (22.3).
  M_AnnexSW                   low annex between the chancel end and Schenley Place (eave 22.0, ridge 24.2).
"""
import itertools
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/first_baptist_church/ref.json"
SLUG_COLL = "FIRST_BAPTIST_CHURCH"

TH = math.radians(43.5)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
SLOPE = 1.364                     # 53.8 deg slate pitch (nave plane fits; transept 1.34..1.40)
NAVE = dict(u0=-276.3, u1=-232.75, v0=643.3, v1=657.3, eave=33.7, ridge=41.46, vr=650.4)
CHANCEL = dict(u0=-279.6, u1=-276.3, v0=645.4, v1=654.9, end_eave=35.1)
TRANS = dict(u0=-267.5, u1=-256.3, v0=638.7, v1=661.9, eave=33.7, ridge=39.5, ur=-261.88)
GABLE_T = 0.9                     # gable wall thickness
COPING = 0.45                     # gable coping over the roof planes
SPIRE = dict(u=-261.75, v=650.4, lant_a=1.6, lant_top=52.0, a=1.3, apex=69.6)
STACK = dict(u0=-268.9, u1=-266.4, v0=639.8, v1=643.4, top=39.5)
AISLE_S = dict(u0=-250.3, u1=-233.9, v0=641.4, v1=NAVE["v0"], lo=20.6, hi=21.7)
AISLE_N = dict(u0=-256.3, u1=-233.9, v0=NAVE["v1"], v1=658.6, lo=21.0, hi=22.2)
VEST_SE = dict(u0=TRANS["u1"], u1=-250.3, v0=638.7, v1=NAVE["v0"], top=21.35)
LEANTO_SW = dict(u0=-274.5, u1=TRANS["u0"], v0=641.9, v1=NAVE["v0"], lo=21.0, hi=22.0)
WING = dict(u0=-274.0, u1=-250.3, v0=NAVE["v1"], v1=675.5, flat=23.17)
WING_W = dict(u0=-274.0, u1=-267.6, ur=-270.62, ridge=26.07, eave_o=22.2, eave_i=23.17)
WING_N = dict(u0=-267.6, u1=-250.3, v0=670.4, v1=675.5, vr=672.5, ridge=25.17, eave_o=21.9, eave_i=23.17)
WING_E = dict(u0=-256.3, u1=-250.3, v0=658.6, v1=WING_N["vr"], ur=-253.3, ridge=25.0, eave_o=22.75, eave_i=23.17)
WING_CORE_V0 = 658.6              # wing core starts at the north aisle / transept
WING_CENTRE = dict(u0=-264.3, u1=-260.3, v0=663.5, v1=667.8, top=24.6)
CHIMNEYS = {"W": (-269.1, -267.4, 669.0, 671.3, 27.1), "E": (-257.4, -255.6, 668.9, 670.8, 26.3)}
PORCH_NE = dict(u0=NAVE["u1"], u1=-230.9, v0=645.3, v1=655.5, top=22.3)
PORCH_N = dict(u0=-239.5, u1=-234.6, v0=AISLE_N["v1"], v1=665.8, eave=19.3, ridge=21.55, ur=-237.05)
PORCH_S = dict(u0=-255.0, u1=-251.0, v0=635.4, v1=638.7, top=18.0)
LOW_SW = dict(u0=-283.6, u1=-279.3, v0=639.2, v1=CHANCEL["v0"], top=18.0)
BAY_W = dict(u0=-275.9, u1=WING_W["u0"], v0=663.8, v1=667.3, top=20.6)
ANNEX_SW = dict(u0=-288.0, u1=CHANCEL["u0"], v0=645.1, v1=655.4, eave=21.9, ridge=23.4, vr=649.5)

MATS = {
    "MAT_Limestone": (0.78, 0.74, 0.66, 1),       # Indiana limestone walls (shared name)
    "MAT_SlateBrown": (0.29, 0.25, 0.22, 1),      # grey-brown slate roofs (shared name with st_paul_cathedral)
    "MAT_CopperRoof": (0.36, 0.56, 0.50, 1),      # green-patina copper fleche, ridges, wing roof edges (shared name)
    "MAT_RoofMembraneDark": (0.25, 0.25, 0.25, 1),  # flat wing / porch roofs
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min_uv(u0, u1, v0, v1, buf=1.5):
    best = 1e9
    for u in np.linspace(u0 - buf, u1 + buf, 16):
        for v in np.linspace(v0 - buf, v1 + buf, 16):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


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


def ridge_v_roof(name, u0, u1, v0, v1, z_floor, ridge, vr, slope, extra=(), roof_mat="MAT_SlateBrown"):
    """two slate planes z <= ridge - slope*|v - vr| over the box u0..u1 x v0..v1 (ridge along u)"""
    hs = [((0, 0, -1), -z_floor), ((-1, 0, 0), -u0), ((1, 0, 0), u1), ((0, -1, 0), -v0), ((0, 1, 0), v1),
          ((0, slope, 1), ridge + slope * vr), ((0, -slope, 1), ridge - slope * vr)]
    return convex(name, hs + list(extra), roof_mat=roof_mat)


def ridge_u_roof(name, u0, u1, v0, v1, z_floor, ridge, ur, slope_lo, slope_hi=None, roof_mat="MAT_SlateBrown"):
    """two planes z <= ridge - slope*|u - ur| (ridge along v); slope_lo on the u < ur side"""
    slope_hi = slope_lo if slope_hi is None else slope_hi
    hs = [((0, 0, -1), -z_floor), ((-1, 0, 0), -u0), ((1, 0, 0), u1), ((0, -1, 0), -v0), ((0, 1, 0), v1),
          ((-slope_lo, 0, 1), ridge - slope_lo * ur), ((slope_hi, 0, 1), ridge + slope_hi * ur)]
    return convex(name, hs, roof_mat=roof_mat)


def gable_wall_u(name, u0, u1, v0, v1, z0, eave, apex, vc):
    """gable end wall across v (ridge along u), section in v: eave at v0/v1, apex at vc"""
    sec = [(v0, z0), (v1, z0), (v1, eave), (vc, apex), (v0, eave)]
    vs = [(u0, a, z) for a, z in sec] + [(u1, a, z) for a, z in sec]
    n = 5
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, roof_mat="MAT_Limestone")


def gable_wall_v(name, u0, u1, v0, v1, z0, eave, apex, uc):
    """gable end wall across u (ridge along v), section in u: eave at u0/u1, apex at uc"""
    sec = [(u0, z0), (u1, z0), (u1, eave), (uc, apex), (u0, eave)]
    vs = [(a, v0, z) for a, z in sec] + [(a, v1, z) for a, z in sec]
    n = 5
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, roof_mat="MAT_Limestone")


def lean_to(name, u0, u1, v0, v1, z0, lo, hi, high_side):
    """mono-pitch block: z = lo at the outer edge rising to hi at the wall side ('v+' / 'v-')"""
    if high_side == "v+":
        f = lambda u, v: lo + (hi - lo) * (v - v0) / (v1 - v0)      # noqa: E731
    else:
        f = lambda u, v: hi + (lo - hi) * (v - v0) / (v1 - v0)      # noqa: E731
    return prism(name, rect(u0, u1, v0, v1), z0, f, roof_mat="MAT_CopperRoof")


def ngon(cu, cv, r, n, rot=0.0):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def frustum(name, cu, cv, r0, r1, n, z0, z1, mat, rot=0.0):
    b = ngon(cu, cv, r0, n, rot)
    if r1 <= 1e-6:
        vs = [(u, v, z0) for u, v in b] + [(cu, cv, z1)]
        faces = [list(range(n))[::-1]] + [(i, (i + 1) % n, n) for i in range(n)]
    else:
        t = ngon(cu, cv, r1, n, rot)
        vs = [(u, v, z0) for u, v in b] + [(u, v, z1) for u, v in t]
        faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, mat, mat)


OCT = 1.0 / math.cos(math.pi / 8)     # apothem -> circumradius, octagon faces on the u / v axes


def octagon(name, cu, cv, a0, a1, z0, z1, mat):
    return frustum(name, cu, cv, a0 * OCT, a1 * OCT, 8, z0, z1, mat, rot=math.pi / 8)


# ------------------------------------------------------------------------------------------------ build
G = ground_min_uv(-288.0, -230.9, 638.7, 675.5) - 1.0     # one sunk base for every volume (grade 14.2 .. 16.5)

# nave walls, the slate roof and the NE gable wall
n = NAVE
box("M_Nave", n["u0"], n["u1"] - GABLE_T, n["v0"], n["v1"], G, n["eave"])     # the NE wall is all M_GableNE (facades)
ridge_v_roof("M_NaveRoof", n["u0"], n["u1"] - GABLE_T, n["v0"], n["v1"], n["eave"] - 0.3, n["ridge"], n["vr"], SLOPE)
gable_wall_u("M_GableNE", n["u1"] - GABLE_T, n["u1"], n["v0"], n["v1"], G, n["eave"],
             n["ridge"] + COPING, n["vr"])

# chancel: narrower walls under the same slate planes, hipped SW end (end eave 35.1)
c = CHANCEL
c_eave = n["ridge"] - SLOPE * (c["v1"] - c["v0"]) / 2
box("M_Chancel", c["u0"], c["u1"], c["v0"], c["v1"], G, c_eave)
ridge_v_roof("M_ChancelRoof", c["u0"], c["u1"] + 0.3, c["v0"], c["v1"], c_eave - 0.3, n["ridge"], n["vr"], SLOPE,
             extra=[((-SLOPE, 0, 1), c["end_eave"] - SLOPE * c["u0"])])

# transept: walls, slate roof (ridge along v) and the two end gable walls
t = TRANS
box("M_Transept", t["u0"], t["u1"], t["v0"] + GABLE_T, t["v1"] - GABLE_T, G, t["eave"])
ridge_u_roof("M_TransRoof", t["u0"], t["u1"], t["v0"] + GABLE_T, t["v1"] - GABLE_T, t["eave"] - 0.3, t["ridge"], t["ur"],
             SLOPE)
for side, (v0, v1) in {"S": (t["v0"], t["v0"] + GABLE_T), "N": (t["v1"] - GABLE_T, t["v1"])}.items():
    gable_wall_v(f"M_TransGable_{side}", t["u0"], t["u1"], v0, v1, G, t["eave"], t["ridge"] + COPING, t["ur"])

# copper fleche over the crossing: octagonal lantern stage, then the needle spire
s = SPIRE
octagon("M_Lantern", s["u"], s["v"], s["lant_a"], s["lant_a"], t["ridge"] - 1.5, s["lant_top"], "MAT_CopperRoof")
octagon("M_Spire", s["u"], s["v"], s["a"], 0.0, s["lant_top"] - 0.05, s["apex"], "MAT_CopperRoof")

# tall stone chimney stack in the SW angle of nave and south transept
k = STACK
box("M_Stack", k["u0"], k["u1"], k["v0"], k["v1"], G, k["top"])

# low aisles, the SE vestibule and the SW lean-to strip
a = AISLE_S
lean_to("M_AisleS", a["u0"], a["u1"], a["v0"], a["v1"], G, a["lo"], a["hi"], "v+")
a = AISLE_N
lean_to("M_AisleN", a["u0"], a["u1"], a["v0"], a["v1"], G, a["lo"], a["hi"], "v-")
e = VEST_SE
box("M_VestibuleSE", e["u0"], e["u1"], e["v0"], e["v1"], G, e["top"], roof_mat="MAT_RoofMembraneDark")
e = LEANTO_SW
lean_to("M_LeanToSW", e["u0"], e["u1"], e["v0"], e["v1"], G, e["lo"], e["hi"], "v+")

# parish-house wing on the Bayard St side: flat core ringed by gabled ranges
w = WING
core = rect(WING_W["u1"], WING_E["u0"], t["v1"], WING_N["v0"])
prism("M_WingCore", core, G, lambda u, v: w["flat"], roof_mat="MAT_RoofMembraneDark")
ww = WING_W
box("M_WingW", ww["u0"], ww["u1"], w["v0"], w["v1"], G, ww["eave_o"])
ridge_u_roof("M_WingW_Roof", ww["u0"], ww["u1"], w["v0"], w["v1"], ww["eave_o"] - 0.3, ww["ridge"], ww["ur"],
             (ww["ridge"] - ww["eave_o"]) / (ww["ur"] - ww["u0"]), (ww["ridge"] - ww["eave_i"]) / (ww["u1"] - ww["ur"]))
wn = WING_N
box("M_WingN", wn["u0"], wn["u1"], wn["v0"], wn["v1"], G, wn["eave_o"])
lo_s = (wn["ridge"] - wn["eave_i"]) / (wn["vr"] - wn["v0"])
hi_s = (wn["ridge"] - wn["eave_o"]) / (wn["v1"] - wn["vr"])
convex("M_WingN_Roof", [((0, 0, -1), -(wn["eave_o"] - 0.3)), ((-1, 0, 0), -wn["u0"]), ((1, 0, 0), wn["u1"]),
                        ((0, -1, 0), -wn["v0"]), ((0, 1, 0), wn["v1"]),
                        ((0, -lo_s, 1), wn["ridge"] - lo_s * wn["vr"]), ((0, hi_s, 1), wn["ridge"] + hi_s * wn["vr"])])
we = WING_E
box("M_WingE", we["u0"], we["u1"], we["v0"], we["v1"], G, we["eave_o"])
ridge_u_roof("M_WingE_Roof", we["u0"], we["u1"], we["v0"], we["v1"], we["eave_o"] - 0.3, we["ridge"], we["ur"],
             (we["ridge"] - we["eave_i"]) / (we["ur"] - we["u0"]), (we["ridge"] - we["eave_o"]) / (we["u1"] - we["ur"]))
wc = WING_CENTRE
box("M_WingCentre", wc["u0"], wc["u1"], wc["v0"], wc["v1"], w["flat"] - 0.3, wc["top"], roof_mat="MAT_RoofMembraneDark")
for nm, (u0, u1, v0, v1, top) in CHIMNEYS.items():
    box(f"M_Chimney_{nm}", u0, u1, v0, v1, w["flat"] - 0.3, top)

# NE entrance porch across the gable front, and the low annex at the chancel end
p = PORCH_NE
box("M_PorchNE", p["u0"] - 0.2, p["u1"], p["v0"], p["v1"], G, p["top"], roof_mat="MAT_RoofMembraneDark")
an = ANNEX_SW
box("M_AnnexSW", an["u0"], an["u1"] + 0.2, an["v0"], an["v1"], G, an["eave"])
ridge_v_roof("M_AnnexSW_Roof", an["u0"], an["u1"] + 0.2, an["v0"], an["v1"], an["eave"] - 0.3, an["ridge"], an["vr"],
             (an["ridge"] - an["eave"]) / max(an["vr"] - an["v0"], an["v1"] - an["vr"]))

# gabled north entrance porch off the north aisle, the low south and south-west porches, the wing's west bay
pn = PORCH_N
box("M_PorchN", pn["u0"], pn["u1"], pn["v0"], pn["v1"], G, pn["eave"])
ridge_u_roof("M_PorchN_Roof", pn["u0"], pn["u1"], pn["v0"], pn["v1"], pn["eave"] - 0.3, pn["ridge"], pn["ur"],
             (pn["ridge"] - pn["eave"]) / (pn["ur"] - pn["u0"]), (pn["ridge"] - pn["eave"]) / (pn["u1"] - pn["ur"]))
# M_PorchS is a small white gabled shed in front of the SE vestibule (Street View Nov 2024; lidar eaves 17.6, ridge 18.2
# along v at u -253.5)
q = PORCH_S
box("M_PorchS", q["u0"], q["u1"], q["v0"], q["v1"], G, 17.55)
ridge_u_roof("M_PorchS_Roof", q["u0"] - 0.15, q["u1"] + 0.15, q["v0"] - 0.15, q["v1"], 17.4, 18.25, -253.0, 0.7 / 2.15)
for nm, q in (("M_LowSW", LOW_SW), ("M_BayW", BAY_W)):
    box(nm, q["u0"], q["u1"], q["v0"], q["v1"], G, q["top"], roof_mat="MAT_RoofMembraneDark")

tris = sum(sum(len(pl.vertices) - 2 for pl in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} triangles, ground {G:.2f}")
bpy.ops.wm.save_mainfile()
