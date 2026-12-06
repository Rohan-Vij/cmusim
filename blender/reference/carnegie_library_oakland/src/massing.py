"""Carnegie Library of Pittsburgh - Main (Oakland), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/carnegie_library_oakland.blend \
        --python blender/reference/carnegie_library_oakland/src/massing.py

Rebuilds CARNEGIE_LIBRARY_OAKLAND > CARNEGIE_LIBRARY_OAKLAND_MASSING and saves the .blend.  Not a CMU building.
Only OSM way/31899524 (the library block at the west/south-west end of the Carnegie Institute, 4400 Forbes Ave;
Longfellow, Alden & Harlow 1895, extended by Alden & Harlow 1907).  The Music Hall (north) and the Museum of Natural
History (east) are separate lanes; the party lines are at v -63.3 / -64.6 (north) and u -450.3 (east, OSM).

Plan frame TH = 18.5 deg (CCW from east), the same frame as carnegie_museum_of_art:
  u runs ENE (parallel to Forbes Ave), v runs NNW.   x = u cos TH - v sin TH,  y = u sin TH + v cos TH
Every number below is from the 2024 USGS 3DEP lidar points (ref.json), see NOTES.md for the fits.

  An E-shaped sandstone block around two light wells:
  M_RangeN_W / M_RangeN_E   north range, hipped at the west pavilion, ridge 25.4 along u at v -71.35
  M_RangeS                  south range (Schenley Dr front), hipped at the west pavilion, ridge 25.4 at v -123.4
  M_RangeC                  central N-S range (the court front on Schenley Drive Extension): gable with a flat
                            crest 24.3 (u -501.65..-498.2), eaves 18.0 (court) / 17.5 (wells)
  M_Wing_Mid                E-W wing between the light wells, ridge 21.5 at v -97.2, hipped into the stack
  M_Loggia                  the colonnaded entrance pavilion in the west court, flat top 16.75
  M_Turret                  round bay on the south front, wall r 5.4, conical roof 17.2 -> 18.9
  M_Stack                   flat-roofed book-stack block in the courtyard (u -466.7..-452.0), roof 27.9
  M_Stack_Pent              small penthouse on the stack, 30.1
  M_Strip_E                 low roof strip between the stack and the Natural History party line, 19.5
  M_WellN_*, M_WellS_*      light-well infill: deck 3.55 + low roof 8.0->6.9 (north); sawtooth skylights (south)
  Wall bodies M_Body_*      walls up to the cornice band; the roof solids carry the 0.6 m cornice overhang
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/carnegie_library_oakland/ref.json"
SLUG_COLL = "CARNEGIE_LIBRARY_OAKLAND"

TH = math.radians(18.5)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers (lidar)
OH = 0.6                       # cornice overhang beyond the wall line (lidar roof edge vs wall returns)
BAND = 1.0                     # cornice band depth below the eave
SL = 0.61                      # pitch of the main ranges (plane fits 0.596-0.623, median |r| 0.04)
RIDGE = 25.40                  # N and S range ridges (point max 25.38-25.45 west of u -483; 25.25-25.3 east of it)
U_RIDGE_STEP = -483.5
# Export pass (review defects 5 and 6): east of U_RIDGE_STEP the two ranges no longer step down 0.12 m (that made the
# cornice jog).  The eaves keep the west section's heights, and the ridge line runs straight from the west section at
# u -483.5 to the Natural History cross wings' sections at the party line (ray-cast from carnegie_natural_history.blend,
# 2026-12-06 04:05: M_Cross_A ridge v -70.88 at 25.58, slopes 0.60; M_Cross_C ridge v -122.90 at 25.45, slopes 0.58),
# so the roofs run on into the NH roofs without a step.  Lidar ridge fits: v -71.2..-71.4 west, -70.96 at u -450.
NH_N_RV, NH_N_RIDGE, NH_N_SL = -70.88, 25.58, 0.60
NH_S_RV, NH_S_RIDGE, NH_S_SL = -122.90, 25.45, 0.58

U_W = -522.5                   # west pavilions' wall (returns -522.2..-522.9), cornice -523.1
U_E = -450.3                   # OSM party line with the Museum of Natural History (lidar gutter at -450.1)
U_SPLIT = -514.7               # north party line steps here: east of it the Music Hall / Natural History walls stand at v -64.5

# north range
NR_N_W = -63.3                 # north wall west of U_SPLIT (roof edge -62.7)
NR_N_E = -64.6                 # party wall with the Natural History hall east of U_SPLIT (its wall -64.5..-63.5, 31.8)
NR_S = -79.5                   # wall to the court / north light well (cornice -80.1)
NR_RV = -71.35                 # ridge line
# south range
SR_N = -115.4                  # wall to the court / south light well (cornice -114.7)
SR_S = -131.45                 # south front wall (returns -131.2..-131.6), cornice -132.1
SR_RV = -123.4
# central range (between the ranges, the court front)
CR_W, CR_E = -512.2, -487.6    # walls (cornices -512.6, -487.0)
CR_CREST = 24.35               # flat crest (point max 24.40, median 24.34)
CR_CW, CR_CE = -500.9, -497.45  # where the slope planes reach the crest (plane fits incl. their small v terms, at v -97)
CR_SW, CR_SE = 0.577, 0.609    # west / east slopes (fits, median |r| 0.024 / 0.052)
# middle wing between the light wells
MW_N, MW_S = -91.5, -103.6     # walls (cornices -91.0 / -104.1)
MW_RIDGE, MW_SL = 21.50, 0.576
MW_HIP_U = -472.6               # the wing ridge runs to u -472.5, then the hip falls to 18.7 at the stack
MW_RV = -97.2                  # ridge (plane intersection -97.18; point max 21.5 at v -97.0)
# the Natural History south wing abuts the south range at u -464.85..-450.3; its N-S gable roof runs north over the
# library's south range into the range ridge (a cross gable inside this outline): ridge u -453.1 at 25.2
# Export pass: the ridge and slopes follow the NH lane's M_Link_1 section (ridge u -452.81, slopes 0.60 / 0.61), which
# this gable continues north; the ridge height stays on the lidar (DSM 25.41 at u -453, v -131), under the range ridge.
XG_U0, XG_RU, XG_RIDGE, XG_SW, XG_SE = -462.0, -452.81, 25.40, 0.60, 0.61
# stack block
ST_U0, ST_U1, ST_V0, ST_V1, ST_TOP = -466.7, -452.0, -117.4, -76.9, 27.90
PENT = (-462.3, -459.6, -99.8, -97.3, 30.10)
STRIP_TOP = 19.50
# north party strip (review defect 2): u -514.7..-483.5 x v -64.6..-63.0 was modelled by neither this lane nor the
# Music Hall.  The lidar there is the raised south gable end wall between the two roofs (v -64.4..-63.4, coping 1.2 m
# over the Music Hall planes, the ridge monitor's end at 28.3).  Coping profile (u, z): 80th percentile of the points in
# v -64.3..-63.5, 1 m bins (2024 lidar).  Kept at least 0.1 m over this lane's north eave (21.28).
PARTY_V0, PARTY_V1 = NR_N_E - 0.05, -63.0
PARTY_PROFILE = [(-514.75, 21.40), (-512.0, 21.55), (-505.2, 24.45), (-505.0, 26.95), (-502.5, 27.05),
                 (-499.7, 28.30), (-497.0, 27.25), (-495.2, 27.05), (-495.0, 24.65), (-488.0, 21.60), (-483.5, 21.40)]
# west entrance loggia (colonnade) in front of the central range
LOG_U0, LOG_V0, LOG_V1, LOG_TOP = -515.0, -103.4, -91.8, 16.75
# south-front turret
TUR_C, TUR_R, TUR_EAVE, TUR_APEX = (-499.25, -131.6), 5.50, 17.20, 18.90   # wall r 5.4 about v -131.8; apex moved onto the main wall
# light wells
WN_DECK = 3.55                 # north well floor (main-floor level; DSM 3.57)
WN_ROOF_U0, WN_ROOF_W, WN_ROOF_E = -479.0, 8.30, 6.60   # low roof over the east half of the north well
WN_UNIT = (-487.6, -484.5, -88.2, -80.5, 6.50)
WN_TOWER = (-486.6, -484.5, -90.9, -88.2, 15.15)          # stair / lift head against the middle wing
WS_BLOCK = (-487.6, -482.6, SR_N, -110.6, 21.15)          # flat-roofed block in the south well's SW corner
WS_TOWER = (-486.2, -484.2, -106.3, MW_S, 15.10)
WS_BASE = 9.35                 # south well: roof under two north-light sawtooth skylights
WS_TEETH = [(-114.4, -110.2), (-109.4, -104.9)]
WS_TEETH_U0 = -483.0   # (low edge v, glazed vertical face v)
WS_TOOTH_TOP = 12.0

MATS = {
    "MAT_Sandstone": (0.62, 0.58, 0.50, 1),       # grey-buff sandstone of the 1895/1907 Institute: same value as the Music Hall / NH lanes
    "MAT_MetalRoof": (0.42, 0.42, 0.40, 1),       # shared name + value with carnegie_music_hall / carnegie_natural_history
    "MAT_RoofMembrane": (0.30, 0.30, 0.30, 1),
    "MAT_SkylightGlass": (0.20, 0.26, 0.30, 1),
    "MAT_MetalGrey": (0.42, 0.44, 0.45, 1),
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min_uv(pts_uv, buf=1.5):
    us, vs = [p[0] for p in pts_uv], [p[1] for p in pts_uv]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 24):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 24):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


def gz(ring):
    return ground_min_uv(ring) - 0.6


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
        bsdf.inputs["Roughness"].default_value = 0.3 if "Glass" in n else 0.8

PLAN = {}


def mesh(name, verts_uvz, faces, wall_mat, roof_mat, roof_min_nz=0.3):
    """Closed solid from (u, v, z) verts and index faces; faces with normal z > roof_min_nz get roof_mat."""
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    return finish(name, bm, wall_mat, roof_mat, roof_min_nz)


def finish(name, bm, wall_mat, roof_mat, roof_min_nz=0.3, tri_all=False):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > (3 if tri_all else 4)]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > roof_min_nz else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def prism(name, ring, z0, ztop, wall_mat="MAT_Sandstone", roof_mat="MAT_RoofMembrane"):
    ring = ccw(ring)
    PLAN[name] = [W(u, v) for u, v in ring]
    n = len(ring)
    vs = [(u, v, z0) for u, v in ring] + [(u, v, ztop(u, v)) for u, v in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_Sandstone", roof_mat="MAT_RoofMembrane"):
    return prism(name, rect(u0, u1, v0, v1), z0, lambda u, v: z1, wall_mat, roof_mat)


def roof_u(name, u0, u1, v0, v1, rv, ridge, slope, hip0=False, hip1=False, crest=None, band=BAND, apex1=None,
           wall_mat="MAT_Sandstone", roof_mat="MAT_MetalRoof"):
    """Roof solid over the cornice rectangle u0..u1 x v0..v1, ridge along u at v = rv (height `ridge`), planes of
    `slope` falling to both long sides (eave heights follow, so an off-centre ridge gives unequal eaves).  hip0 / hip1
    hip the u0 / u1 ends (hip planes of the same slope), otherwise the end is a vertical gable cut.  A cornice band of
    depth `band` hangs below the lower eave.  crest = None (sharp ridge)."""
    e0 = ridge - slope * (rv - v0)              # eave at v0
    e1 = ridge - slope * (v1 - rv)              # eave at v1
    zb = min(e0, e1) - band
    r0 = u0 + (rv - v0) if hip0 else u0         # hip apex (uses the v0-side run; ranges hipped here are symmetric)
    r1 = u1 - (rv - v0) if hip1 else u1
    if apex1 is not None:
        r1 = apex1                              # measured hip apex (steeper hip plane)
    vs = [(u0, v0, zb), (u1, v0, zb), (u1, v1, zb), (u0, v1, zb),      # 0-3 bottom
          (u0, v0, e0), (u1, v0, e0), (u1, v1, e1), (u0, v1, e1),      # 4-7 eave ring
          (r0, rv, ridge), (r1, rv, ridge)]                            # 8-9 ridge
    faces = [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
             (4, 5, 9, 8), (6, 7, 8, 9), (5, 6, 9), (7, 4, 8)]
    PLAN[name] = [W(u, v) for u, v in rect(u0, u1, v0, v1)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def roof_v_crest(name, u0, u1, v0, v1, cw, ce, crest, sw, se, band=BAND, wall_mat="MAT_Sandstone",
                 roof_mat="MAT_MetalRoof"):
    """Gable along v (both ends vertical cuts) with a flat crest between u = cw and u = ce."""
    ew = crest - sw * (cw - u0)
    ee = crest - se * (u1 - ce)
    zb = min(ew, ee) - band
    sec = [(u0, zb), (u1, zb), (u1, ee), (ce, crest), (cw, crest), (u0, ew)]
    n = len(sec)
    vs = [(u, v0, z) for u, z in sec] + [(u, v1, z) for u, z in sec]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    PLAN[name] = [W(u, v) for u, v in rect(u0, u1, v0, v1)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def roof_env(name, ring, planes, zb, wall_mat="MAT_Sandstone", roof_mat="MAT_MetalRoof", ztop=60.0):
    """One closed roof solid over a (possibly non-convex) plan ring: the prism zb..ztop cut by every plane
    z <= c + a*u + b*v in `planes` [(a, b, c)].  The ridges and hips come out of the plane intersections, and the solid
    has no internal faces or T-junctions (export pass, review defect 7)."""
    ring = ccw(ring)
    PLAN[name] = [W(u, v) for u, v in ring]
    bm = bmesh.new()
    n = len(ring)
    lo = [bm.verts.new((*W(u, v), zb)) for u, v in ring]
    hi = [bm.verts.new((*W(u, v), ztop)) for u, v in ring]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    for a, b, c in planes:
        nrm = (-(a * C - b * S), -(a * S + b * C), 1.0)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0.0, 0.0, c), plane_no=nrm, clear_outer=True)
        bnd = [e for e in bm.edges if e.is_boundary]
        if bnd:
            bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
    return finish(name, bm, wall_mat, roof_mat)


def roof_skew(name, u0, u1, v0, v1, r0, r1, zb, wall_mat="MAT_Sandstone", roof_mat="MAT_MetalRoof"):
    """Gable-ended roof solid along u whose ridge runs straight from r0 = (rv, z, slope_v0_side, slope_v1_side) at u0
    to r1 at u1 (the slopes may differ end to end; the faces are triangulated)."""
    def sec(r):
        rv, z, s0, s1 = r
        return z - s0 * (rv - v0), z - s1 * (v1 - rv), rv, z
    e00, e01, rv0, z0 = sec(r0)
    e10, e11, rv1, z1 = sec(r1)
    vs = [(u0, v0, zb), (u1, v0, zb), (u1, v1, zb), (u0, v1, zb),
          (u0, v0, e00), (u1, v0, e10), (u1, v1, e11), (u0, v1, e01),
          (u0, rv0, z0), (u1, rv1, z1)]
    faces = [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
             (4, 5, 9, 8), (6, 7, 8, 9), (5, 6, 9), (7, 4, 8)]
    PLAN[name] = [W(u, v) for u, v in rect(u0, u1, v0, v1)]
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in vs]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    return finish(name, bm, wall_mat, roof_mat, tri_all=True)


# ------------------------------------------------------------------------------------------------ wall bodies
# Walls stop inside the cornice band of their roof (eave - 0.5), so wall and roof solids overlap.
def eave_at(rv, ridge, slope, v_c):
    return ridge - slope * abs(rv - v_c)


nr_w = rect(U_W, U_SPLIT, NR_S, NR_N_W)
e_nr = eave_at(NR_RV, RIDGE, SL, NR_S - OH)
box("M_Body_N_W", U_W, U_SPLIT, NR_S, NR_N_W, gz(nr_w), e_nr - 0.5)
nr_e = rect(U_SPLIT, U_E, NR_S, NR_N_E)
# north face 2 cm inside the roof solids' north end (review defect 9: same-facing coplanar faces at v -64.6)
box("M_Body_N_E", U_SPLIT, U_E, NR_S, NR_N_E - 0.02, gz(nr_e), e_nr - 0.5)
sr = rect(U_W, U_E, SR_S, SR_N)
e_sr = eave_at(SR_RV, RIDGE, SL, SR_S - OH)
box("M_Body_S", U_W, U_E, SR_S, SR_N, gz(sr), e_sr - 0.5)
cr = rect(CR_W, CR_E, SR_N - 0.5, NR_S + 0.5)
e_cr = CR_CREST - CR_SE * ((CR_E + OH) - CR_CE)
box("M_Body_C", CR_W, CR_E, SR_N - 0.5, NR_S + 0.5, gz(cr), e_cr - 0.5)
mw = rect(CR_E - 0.5, ST_U0 + 0.3, MW_S, MW_N)
e_mw = MW_RIDGE - MW_SL * (MW_N + OH - (MW_S - OH)) / 2
box("M_Body_Mid", CR_E - 0.5, ST_U0 + 0.3, MW_S, MW_N, gz(mw), e_mw - 0.5)

# ------------------------------------------------------------------------------------------------ roofs
# north range: west part hipped at the pavilion end, gable cut at U_SPLIT; east part runs to the party line
# Export pass: the NW pavilion and the north range west of U_RIDGE_STEP are one solid (L-shaped plan: the pavilion's
# cornice reaches v -62.7, the range's party wall v -64.6), hipped at the west end.  No seam at u -514.7 (defect 7).
ZB_NR = RIDGE - SL * (NR_RV - (NR_S - OH)) - BAND
NR_HIP_U = (U_W - OH) + (NR_RV - (NR_S - OH))
roof_env("M_RangeN_W",
         [(U_W - OH, NR_S - OH), (U_RIDGE_STEP, NR_S - OH), (U_RIDGE_STEP, NR_N_E), (U_SPLIT, NR_N_E),
          (U_SPLIT, NR_N_W + OH), (U_W - OH, NR_N_W + OH)],
         [(0.0, SL, RIDGE - SL * NR_RV), (0.0, -SL, RIDGE + SL * NR_RV), (SL, 0.0, RIDGE - SL * NR_HIP_U)], ZB_NR)
# east of U_RIDGE_STEP: same eaves, the ridge runs on to the NH cross wing A section at the party line (defects 5, 6)
roof_skew("M_RangeN_E2", U_RIDGE_STEP, U_E, NR_S - OH, NR_N_E,
          (NR_RV, RIDGE, SL, SL), (NH_N_RV, NH_N_RIDGE, NH_N_SL, NH_N_SL), ZB_NR)
roof_u("M_RangeS", U_W - OH, U_RIDGE_STEP, SR_S - OH, SR_N + OH, SR_RV, RIDGE, SL, hip0=True)
ZB_SR = RIDGE - SL * (SR_RV - (SR_S - OH)) - BAND
# ...and to the NH cross wing C section; its east end stops 2 cm short of the gable's end face (coplanar, defect 5)
roof_skew("M_RangeS_E", U_RIDGE_STEP, U_E - 0.02, SR_S - OH, SR_N + OH,
          (SR_RV, RIDGE, SL, SL), (NH_S_RV, NH_S_RIDGE, NH_S_SL, NH_S_SL), ZB_SR)
# Natural History cross gable over the east end of the south range (dies into the range's south slope)
_t = (XG_RU - U_RIDGE_STEP) / (U_E - U_RIDGE_STEP)
_rv = SR_RV + (NH_S_RV - SR_RV) * _t
_rz = RIDGE + (NH_S_RIDGE - RIDGE) * _t
_sl = SL + (NH_S_SL - SL) * _t
v_xg = _rv - (_rz - XG_RIDGE) / _sl
roof_v_crest("M_XGable_NH", XG_U0, U_E, SR_S - OH, v_xg, XG_RU, XG_RU, XG_RIDGE, XG_SW, XG_SE)
# central range: its crest dies into the N / S range slopes where they reach the crest height
v_s_meet = SR_RV + (RIDGE - CR_CREST) / SL        # -121.6
v_n_meet = NR_RV - (RIDGE - CR_CREST) / SL        # -73.15
roof_v_crest("M_RangeC", CR_W - 0.3, CR_E + OH, v_s_meet, v_n_meet, CR_CW, CR_CE, CR_CREST, CR_SW, CR_SE)
# ...and north of the north range ridge the same crest runs on across the range's north slope to the party wall
# (points 24.4 flat at u -501.5..-498.3 for v -69.5..-65, slopes down to 23.1 at u -503.5 / -496)
v_n_meet2 = NR_RV + (RIDGE - CR_CREST) / SL       # -69.6
roof_v_crest("M_RangeC_N", CR_W - 0.3, CR_E + OH, v_n_meet2, NR_N_E, CR_CW, CR_CE, CR_CREST, CR_SW, CR_SE)
# middle wing: from the central range's east slope (where it reaches the wing ridge) to a hip against the stack
u_mw0 = CR_CE + (CR_CREST - MW_RIDGE) / CR_SE     # -493.6
mw_rv = MW_RV
# the hip runs on under the (later) stack: its eave corner would be at u -465, the stack face cuts it at 18.7
u_mw1 = MW_HIP_U + (mw_rv - (MW_S - OH))         # -465.6: where a full hip would meet the eaves (inside the stack)
roof_u("M_Wing_Mid", u_mw0, u_mw1, MW_S - OH, MW_N + OH, mw_rv, MW_RIDGE, MW_SL, hip1=True, apex1=MW_HIP_U)

# ------------------------------------------------------------------------------------------------ roof features
# chimneys / vents / roof houses: lidar blobs above the fitted roof planes (point max), u0, u1, v0, v1, top
ROOF_BITS = [
    ("M_Chimney_C1", -499.8, -497.8, -121.2, -119.8, 25.40),   # on the central crest
    ("M_Chimney_C2", -500.8, -497.8, -113.2, -109.8, 26.00),
    ("M_Chimney_C3", -499.8, -498.2, -85.2, -83.8, 25.45),
    ("M_Chimney_C4", -499.8, -498.2, -75.2, -73.8, 25.35),
    ("M_Vent_CE", -495.2, -493.8, -82.8, -81.2, 23.85),        # central range east slope
    ("M_RoofHouse_SW", -492.2, -488.8, -115.2, -110.6, 22.40),  # on the central range east slope, south well corner
    ("M_Chimney_NE", -463.8, -461.2, -75.0, -72.2, 25.65),     # north range, by the stack
    ("M_RoofHouse_NE", -464.8, -462.2, -69.0, NR_N_E - 0.02, 25.05),  # against the NH wall (2 cm in: defect 9)
]
for nm, a, b, c, d, top in ROOF_BITS:
    box(nm, a, b, c, d, 17.0, top, "MAT_Sandstone", "MAT_RoofMembrane")

# ------------------------------------------------------------------------------------------------ stack + east strip
st = rect(ST_U0, ST_U1, ST_V0, ST_V1)
box("M_Stack", ST_U0, ST_U1, ST_V0, ST_V1, gz(st), ST_TOP)
box("M_Stack_Pent", *PENT[:4], ST_TOP - 0.1, PENT[4], "MAT_Sandstone", "MAT_RoofMembrane")
es = rect(ST_U1 - 0.2, U_E, SR_N, NR_S)
box("M_Strip_E", ST_U1 - 0.2, U_E, SR_N, NR_S, gz(es), STRIP_TOP)

# north party strip / the raised gable end wall between this roof and the Music Hall's (review defect 2)
_pp = PARTY_PROFILE
_g = gz(rect(_pp[0][0], _pp[-1][0], PARTY_V0, PARTY_V1))
_sec = [(_pp[-1][0], _g), (_pp[0][0], _g)] + list(_pp)          # (u, z) polygon: bottom east->west, then the coping
_n = len(_sec)
_vs = [(u, PARTY_V0, z) for u, z in _sec] + [(u, PARTY_V1, z) for u, z in _sec]
_fc = [list(range(_n)), list(range(_n, 2 * _n))[::-1]] + [(i, (i + 1) % _n, _n + (i + 1) % _n, _n + i) for i in range(_n)]
mesh("M_PartyN", _vs, _fc, "MAT_Sandstone", "MAT_Sandstone")
PLAN["M_PartyN"] = [W(u, v) for u, v in rect(_pp[0][0], _pp[-1][0], PARTY_V0, PARTY_V1)]

# ------------------------------------------------------------------------------------------------ loggia + turret
lg = rect(LOG_U0, CR_W + 0.3, LOG_V0, LOG_V1)
box("M_Loggia", LOG_U0, CR_W + 0.3, LOG_V0, LOG_V1, gz(lg), LOG_TOP)

cu, cv = TUR_C
NSEG = 12
arc = [(cu + TUR_R * math.cos(math.pi + math.pi * k / NSEG), cv + TUR_R * math.sin(math.pi + math.pi * k / NSEG))
       for k in range(NSEG + 1)]
ring = [(cu - TUR_R, SR_S + 0.6)] + arc + [(cu + TUR_R, SR_S + 0.6)]
tz0 = gz(ring)
k_cone = (TUR_APEX - TUR_EAVE) / TUR_R


def tur_top(u, v):
    return TUR_APEX - k_cone * min(math.hypot(u - cu, v - cv), TUR_R)


# walls (prism to the eave) + a cone roof (fan of triangles to the apex on the main wall)
prism("M_Turret", ring, tz0, lambda u, v: TUR_EAVE - 0.3, "MAT_Sandstone", "MAT_MetalRoof")   # ends at the cone's rim (defect 10)
cone_v = [(u, v, TUR_EAVE - 0.3) for u, v in arc] + [(u, v, TUR_EAVE) for u, v in arc] + [(cu, cv, TUR_APEX), (cu, cv, TUR_EAVE - 0.3)]
n = len(arc)
apex, base_c = 2 * n, 2 * n + 1
faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
faces += [(n + i, n + i + 1, apex) for i in range(n - 1)]
faces += [(i + 1, i, base_c) for i in range(n - 1)]
faces += [(0, n, apex, base_c), (n - 1, base_c, apex, 2 * n - 1)]
mesh("M_Turret_Roof", cone_v, faces, "MAT_Sandstone", "MAT_MetalRoof")

# ------------------------------------------------------------------------------------------------ light wells
wn = rect(CR_E, ST_U0, NR_S - 12.0, NR_S)
box("M_WellN_Deck", CR_E, ST_U0, MW_N, NR_S, gz(wn), WN_DECK)
prism("M_WellN_Roof", rect(WN_ROOF_U0, ST_U0, MW_N, NR_S), WN_DECK - 0.1,
      lambda u, v: WN_ROOF_W + (WN_ROOF_E - WN_ROOF_W) * (u - WN_ROOF_U0) / (ST_U0 - WN_ROOF_U0))
box("M_WellN_Unit", *WN_UNIT[:4], WN_DECK - 0.1, WN_UNIT[4])
box("M_WellN_Tower", *WN_TOWER[:4], WN_DECK - 0.1, WN_TOWER[4])
box("M_WellS_Block", *WS_BLOCK[:4], WS_BASE - 0.1, WS_BLOCK[4])
box("M_WellS_Tower", *WS_TOWER[:4], WS_BASE - 0.1, WS_TOWER[4])
ws = rect(CR_E, ST_U0, SR_N, MW_S)
box("M_WellS_Base", CR_E, ST_U0, SR_N, MW_S, gz(ws), WS_BASE)
for k, (vlo, vhi) in enumerate(WS_TEETH, 1):
    # a wedge: ring in (v, z) extruded along u
    sec = [(vlo, WS_BASE - 0.1), (vhi, WS_BASE - 0.1), (vhi, WS_TOOTH_TOP), (vlo, WS_BASE)]
    u0, u1 = WS_TEETH_U0, ST_U0 - 0.3
    vs = [(u0, v, z) for v, z in sec] + [(u1, v, z) for v, z in sec]
    m4 = 4
    fc = [list(range(m4))[::-1], list(range(m4, 2 * m4))] + [(i, (i + 1) % m4, m4 + (i + 1) % m4, m4 + i) for i in range(m4)]
    mesh(f"M_WellS_Tooth_{k}", vs, fc, "MAT_SkylightGlass", "MAT_MetalRoof")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} tris")
(Path(__file__).resolve().parent / "_plan.json").write_text(json.dumps(PLAN))
if __name__ != "__v__":
    bpy.ops.wm.save_mainfile()
