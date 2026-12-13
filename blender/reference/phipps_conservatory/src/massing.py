# Phipps Conservatory (OSM relation/2785563, building=glasshouse; relation/18260908 = the Victorian wing, inside it)
# massing for CMU Sim. Not CMU's: Phipps Conservatory and Botanical Gardens, Schenley Park (Lord & Burnham, 1893;
# Welcome Center 2005; Tropical Forest Conservatory 2006; production greenhouses). Re-runnable; rebuilds
# PHIPPS_CONSERVATORY > PHIPPS_CONSERVATORY_MASSING, runs the lidar check and saves:
#   blender -b blender/phipps_conservatory.blend --python blender/reference/phipps_conservatory/src/massing.py
# Every number is measured from the USGS 3DEP lidar in ../ref.json (src/prof2.py p90 profiles, src/dsmstat.py,
# src/scratch_pg.py); see NOTES.md. The glass lets returns through, so roofs follow the p90 of the returns.
#
# Frame P = the conservatory grid, TH = 43 deg from east (OSM edges of the production range and the Victorian
# spine are 42.9-43.0 deg):
#   u = x cos + y sin  (SW -> NE: the Victorian front faces +u, toward Schenley Drive and the Welcome Center dome)
#   v = -x sin + y cos (SE -> NW)
#   x = u cos - v sin,  y = u sin + v cos
#
# Everything is a closed, opaque volume (also the shadow proxy source). Glasshouse volumes are built as lofts of
# plan contours: a ring per roof height, each ring the plan outline offset inward (a curvilinear roof is a stack of
# shrinking stadiums; a hipped tiered roof is a stack of shrinking chamfered rectangles; a dome is a stack of polygons).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "phipps_conservatory", "PHIPPS_CONSERVATORY", "PHIPPS_CONSERVATORY_MASSING"

TH = math.radians(43.0)
CT, ST = math.cos(TH), math.sin(TH)


def W(u, v):
    """frame P -> world (x, y)"""
    return (u * CT - v * ST, u * ST + v * CT)


# ---------------- grades / bases ----------------
BASE_V = 11.0     # Victorian range: DEM 12.3-14.0 under it; walls start below the lowest grade
BASE_PG = 7.5     # production range: DEM ~12.8, falling to 8.5 at the SW corner (review: 10.5 floated 2 m over the slope)
BASE_SW = 7.0     # Tropical Forest Conservatory + exhibit hall: grade drops to 7.7-9.5 on the SW (lower level exposed)

# ---------------- materials ----------------
MATS = {
    "MAT_ConservatoryVaultGlass": ((0.78, 0.84, 0.82, 1), 0.15, 0.0),   # whitewashed / milky panes (imagery)
    "MAT_GreenhouseGlass": ((0.80, 0.83, 0.82, 1), 0.2, 0.0),          # production range, Venlo glass
    "MAT_TFCGlass": ((0.62, 0.72, 0.72, 1), 0.1, 0.0),                 # Tropical Forest Conservatory, clearer
    "MAT_Limestone": ((0.74, 0.70, 0.62, 1), 0.8, 0.0),                # front vestibule
    "MAT_Concrete": ((0.70, 0.69, 0.66, 1), 0.85, 0.0),
    "MAT_RoofMembrane": ((0.86, 0.86, 0.84, 1), 0.85, 0.0),            # white flat roofs (PG service strip, links)
    "MAT_SolarPanel": ((0.10, 0.12, 0.17, 1), 0.3, 0.2),               # exhibit-hall roof is covered in PV
}

parent = bpy.data.collections[TOP]
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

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


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    return ob


def loft(name, rings, base, mat, topmat=None, wallmat=None):
    """rings: [(z, [(u, v), ...]), ...] bottom-up, equal vertex counts, CCW in plan. The first ring is also dropped
    to `base` (vertical walls); the last ring is capped flat."""
    topmat = topmat or mat
    wallmat = wallmat or mat
    mats = []
    for m in (mat, topmat, wallmat):
        if m not in mats:
            mats.append(m)
    bm = bmesh.new()
    n = len(rings[0][1])
    vb = [bm.verts.new((*W(u, v), base)) for u, v in rings[0][1]]
    levels = [[bm.verts.new((*W(u, v), z)) for u, v in ring] for z, ring in rings]
    bm.faces.new(vb[::-1])
    allr = [vb] + levels
    for k in range(len(allr) - 1):
        a, b = allr[k], allr[k + 1]
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index = mats.index(wallmat if k == 0 else mat)
    cap = bm.faces.new(levels[-1])
    cap.material_index = mats.index(topmat)
    return finish(name, bm, mats)


def stadium(axis, a0, a1, cc, r, hw, round0, round1, seg=6):
    """plan ring of a wing along `axis` ('u' or 'v'), across-centre cc, outer extent a0..a1 at half-width hw,
    shrunk to half-width r. Round ends are semicircles about (a0 + hw) / (a1 - hw); flat ends stay at a0 / a1.
    Returns 2 * (seg + 1) points, CCW in (u, v)."""
    pts = []
    # end 1 (at a1), going from -r to +r across
    if round1:
        ac = a1 - hw
        for k in range(seg + 1):
            t = -math.pi / 2 + math.pi * k / seg
            pts.append((ac + r * math.cos(t), cc + r * math.sin(t)))
    else:
        for k in range(seg + 1):
            pts.append((a1, cc - r + 2 * r * k / seg))
    if round0:
        ac = a0 + hw
        for k in range(seg + 1):
            t = math.pi / 2 + math.pi * k / seg
            pts.append((ac + r * math.cos(t), cc + r * math.sin(t)))
    else:
        for k in range(seg + 1):
            pts.append((a0, cc + r - 2 * r * k / seg))
    if axis == "v":  # swap: along = v, across = u; mirror keeps CCW
        pts = [(c, a) for a, c in pts][::-1]
    return pts


def wing(name, axis, a0, a1, cc, profile, round0, round1, base, mat, seg=6):
    """curvilinear glass wing. profile: [(d, z), ...] from the eave (d = hw) up to the ridge (d ~ 0)."""
    hw = profile[0][0]
    rings = [(z, stadium(axis, a0, a1, cc, max(d, 0.05), hw, round0, round1, seg)) for d, z in profile]
    return loft(name, rings, base, mat)


def chamfer_rect(cu, cv, du, dv, ch):
    ch = max(0.05, min(ch, 0.9 * du, 0.9 * dv))
    return [(cu + du, cv - dv + ch), (cu + du, cv + dv - ch), (cu + du - ch, cv + dv), (cu - du + ch, cv + dv),
            (cu - du, cv + dv - ch), (cu - du, cv - dv + ch), (cu - du + ch, cv - dv), (cu + du - ch, cv - dv)]


def tiered(name, cu, cv, rings, base, mat, ch=3.0):
    """hipped / tiered roof: rings [(z, du, dv), ...]"""
    return loft(name, [(z, chamfer_rect(cu, cv, du, dv, ch * min(1.0, du / rings[0][1]))) for z, du, dv in rings],
                base, mat)


def dome(name, cu, cv, rings, base, mat, n=8, rot=math.pi / 8):
    """rings [(r, z), ...] outer -> top"""
    def poly(r):
        return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n))
                for k in range(n)]
    return loft(name, [(z, poly(max(r, 0.05))) for r, z in rings], base, mat)


def box(name, u0, u1, v0, v1, top, base, mat, topmat=None):
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return loft(name, [(top, ring)], base, mat, topmat)


def prism_v(name, u0, u1, section, base, mat, topmat=None):
    """block u0..u1 whose roof section in v is the polyline `section` [(v, z), ...] (v ascending) — ridges along u"""
    topmat = topmat or mat
    mats = [mat] + ([topmat] if topmat != mat else [])
    bm = bmesh.new()
    poly = [(section[0][0], base)] + section + [(section[-1][0], base)]   # closed section, v ascending on top
    A = [bm.verts.new((*W(u0, v), z)) for v, z in poly]
    B = [bm.verts.new((*W(u1, v), z)) for v, z in poly]
    bm.faces.new(A)
    bm.faces.new(B[::-1])
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((A[i], A[j], B[j], B[i]))
        f.material_index = mats.index(topmat) if 0 < i < n - 2 else 0
    return finish(name, bm, mats)


def sawtooth(v0, v1, period, phase_ridge, z_ridge, z_gutter, z_edge=None):
    """ridged (Venlo) roof section across v: ridges at v = phase_ridge + k * period, gutters half way between"""
    pts = []
    z_edge = z_gutter if z_edge is None else z_edge
    pts.append((v0, z_edge))
    k0 = math.floor((v0 - phase_ridge) / period) - 1
    k = k0
    while True:
        vr = phase_ridge + k * period
        vg = vr + period / 2
        for vv, zz in ((vr, z_ridge), (vg, z_gutter)):
            if v0 + 0.05 < vv < v1 - 0.05:
                pts.append((vv, zz))
        if vr > v1:
            break
        k += 1
    pts.append((v1, z_edge))
    return pts


def plane_top(name, pts, zf, base, mat, wallmat=None):
    """extrude a plan polygon (CCW) to a sloping planar roof z = zf(u, v)"""
    wallmat = wallmat or mat
    mats = [mat] + ([wallmat] if wallmat != mat else [])
    bm = bmesh.new()
    b = [bm.verts.new((*W(u, v), base)) for u, v in pts]
    t = [bm.verts.new((*W(u, v), zf(u, v))) for u, v in pts]
    bm.faces.new(b[::-1])
    bm.faces.new(t)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((b[i], b[j], t[j], t[i]))
        f.material_index = mats.index(wallmat)
    return finish(name, bm, mats)


GL = "MAT_ConservatoryVaultGlass"
built = []

# ================= Victorian glasshouse (Lord & Burnham 1893) =================
# Front spine along v (u -599.8..-590.5, ridge 18.65 on u -595.15), between the two cross wings.
SPINE_PROFILE = [(4.65, 15.0), (4.2, 16.0), (3.7, 16.6), (2.7, 17.35), (1.7, 17.95), (0.8, 18.55), (0.05, 18.65)]
built.append(wing("M_FrontSpine", "v", -423.3, -303.5, -595.15, SPINE_PROFILE, False, False, BASE_V, GL))
# NW / SE cross wings along u with semicircular (apsidal) ends, ridge 18.6, eave ~14.8 (lidar walls 0.7 m S of OSM)
X_PROFILE = [(5.5, 14.8), (5.1, 15.6), (4.6, 16.2), (3.8, 16.9), (2.8, 17.4), (1.8, 17.9), (0.8, 18.5), (0.05, 18.62)]
built.append(wing("M_CrossNW", "u", -628.3, -561.1, -303.5, X_PROFILE, True, True, BASE_V, GL))
X2_PROFILE = [(5.7, 14.8), (5.3, 15.7), (4.7, 16.3), (3.9, 16.9), (2.9, 17.5), (1.9, 18.0), (0.9, 18.45), (0.05, 18.62)]
built.append(wing("M_CrossSE", "u", -628.3, -560.9, -423.3, X2_PROFILE, True, True, BASE_V, GL))
# octagonal glass domes over the two crossings (lidar top 23.5-23.6, r 5 at the wing ridge)
DOME_X = [(5.0, 18.7), (4.0, 19.6), (3.0, 21.0), (2.0, 22.2), (1.0, 23.0), (0.3, 23.55)]
built.append(dome("M_DomeNW", -595.4, -303.5, DOME_X, 15.0, GL))
built.append(dome("M_DomeSE", -595.4, -423.4, DOME_X, 15.0, GL))
# entrance stubs at the far ends of the spine (OSM bumps beyond the cross wings)
# (OSM: u -602.7..-586.7 with chamfered corners, a 3.8 m stub on the axis; lidar HAG 3-4.3 NW, 4.6-4.8 SE)
built.append(tiered("M_PorchNW", -594.7, -296.9, [(16.8, 8.0, 2.4)], BASE_V, GL, ch=2.1))
built.append(box("M_PorchNWStub", -596.6, -592.8, -295.0, -293.1, 16.8, BASE_V, GL))
built.append(tiered("M_PorchSE", -594.65, -429.1, [(17.4, 8.05, 1.6)], BASE_V, GL, ch=1.5))
built.append(box("M_PorchSEStub", -596.5, -592.9, -431.0, -432.1, 17.4, BASE_V, GL))

# Palm Court: tiered hipped glass hall, walls u -604.4..-585.6 / v -383.3..-343.3, ridge 31.6 on v -374.5..-352
PC_RINGS = [(19.2, 9.4, 20.0), (22.6, 8.4, 19.0), (23.6, 6.6, 17.0), (24.6, 5.0, 16.0), (26.6, 3.8, 14.3),
            (27.6, 2.5, 13.0), (28.8, 1.2, 12.0), (31.6, 0.7, 11.3)]
built.append(tiered("M_PalmCourt", -595.0, -363.3, PC_RINGS, BASE_V, GL, ch=3.0))
# masonry entrance vestibule in front of the Palm Court (flat, DSM 18.06) and the link into the Welcome Center
built.append(box("M_Vestibule", -585.7, -578.5, -370.5, -354.5, 17.9, BASE_V, "MAT_Limestone", "MAT_RoofMembrane"))
# Welcome Center (2005). 2024 lidar (re-checked for the entrance fix): the glass dome stands directly on the lawn /
# terrace at 12.6-12.7. Its vertical glazed drum rises to the eave ring at 15.3 (returns at 15.3-15.4 only at
# r 6.4-7.2, bare ground 12.6-12.7 from r 7.6 out all round), then the dome. The 15.3 "deck" of the first fix was this
# eave ring, not a terrace. The lobby lies UNDER the terrace at the level of the sunken entry court NE of the dome
# (court floor 8.40-8.50, class-1 returns), and its curved entrance facade faces that court (Street View Jun 2013:
# cream walls, six segmental-arched glazed openings, a glazed entrance under a finned glass canopy on the axis).
WC_C = (-570.9, -363.3)
WC_RINGS = [(7.0, 15.3), (6.5, 16.6), (6.0, 17.7), (5.0, 18.5), (4.0, 19.1), (3.2, 19.5), (3.0, 20.4),
            (2.0, 21.5), (1.2, 22.0), (0.4, 22.4)]
WC_DRUM_BASE = 12.4   # drum glazing starts just under the terrace grade (12.6-12.7)
built.append(dome("M_WelcomeDome", WC_C[0], WC_C[1], WC_RINGS, WC_DRUM_BASE, GL, n=16, rot=0.0))

# Lobby block under the terrace, behind the court facade: an annular sector about the court centre (world
# (-155.35, -641.55), fitted to the lidar wall line: floor 8.45 inside r 9.5, terrace 12.6-12.9 outside), spanning
# bearings 133 -> 323 deg through the dome axis (228 deg); the twin stairs take the rest of the rim. Inner face at the
# glazing plane r 9.85 (piers, arches and the entrance stand in front of it in FACADE_WELCOME), outer face r 12.6, top
# 12.72 (terrace grade). It hides the 1 m terrain step of the court patch (data/terrain_patches.json, edge r 11.0)
# and is the shadow / collider wall of the court.
CRT_C = (-155.35, -641.55)       # world x, y
CRT_FLOOR, CRT_TOP = 8.45, 12.72
CRT_B0, CRT_B1 = 133.0, 323.0    # compass bearings about CRT_C
CRT_RIN, CRT_ROUT = 9.85, 12.6


def court_uv(bearing, r):
    """frame-P (u, v) of the point at compass bearing (deg) and radius r from the court centre"""
    a = math.radians(bearing)
    x, y = CRT_C[0] + r * math.sin(a), CRT_C[1] + r * math.cos(a)
    return (x * CT + y * ST, -x * ST + y * CT)


_nb = 24                          # 7.9 deg facets (chord sag 2 cm at r 9.85)
_bs = [CRT_B0 + (CRT_B1 - CRT_B0) * k / _nb for k in range(_nb + 1)]
_ring = [court_uv(b, CRT_ROUT) for b in reversed(_bs)] + [court_uv(b, CRT_RIN) for b in _bs]
if sum(_ring[i][0] * _ring[(i + 1) % len(_ring)][1] - _ring[(i + 1) % len(_ring)][0] * _ring[i][1]
       for i in range(len(_ring))) < 0:
    _ring = _ring[::-1]
def _drop_bottom(ob):
    """remove the buried bottom cap of a loft (never seen; saves shadow / collider triangles)"""
    zb = min(v.co.z for v in ob.data.vertices)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.z - zb) < 1e-4 for v in f.verts)], context="FACES_ONLY")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


built.append(_drop_bottom(loft("M_WelcomeLobby", [(CRT_TOP, _ring)], CRT_FLOOR - 0.6, "MAT_Limestone")))
# parapet along the court edge (top 12.97: lidar 12.8-12.97 over the facade line), r 9.45-10.10
_ringp = [court_uv(b, 10.10) for b in reversed(_bs)] + [court_uv(b, 9.45) for b in _bs]
if sum(_ringp[i][0] * _ringp[(i + 1) % len(_ringp)][1] - _ringp[(i + 1) % len(_ringp)][0] * _ringp[i][1]
       for i in range(len(_ringp))) < 0:
    _ringp = _ringp[::-1]
built.append(_drop_bottom(loft("M_WelcomeParapet", [(12.97, _ringp)], 12.40, "MAT_Limestone")))

# rear range (behind the Palm Court): rear spine pieces along v (centre u -619.05, ridge 18.7), the central
# cross house (RC, hipped, ridge 23.8 along u) and the SE rear cross wing R2 (along u, centre v -409.3)
R1_PROFILE = [(4.8, 16.0), (4.2, 16.6), (3.0, 17.25), (1.5, 18.1), (0.6, 18.65), (0.05, 18.7)]
built.append(wing("M_RearNW", "v", -353.7, -326.8, -619.05, R1_PROFILE, False, True, BASE_V, GL))
built.append(wing("M_RearSE", "v", -398.4, -371.3, -619.05, R1_PROFILE, True, False, BASE_V, GL))
RC_RINGS = [(18.6, 12.85, 8.8), (19.6, 11.6, 7.6), (20.4, 10.8, 6.6), (21.2, 9.8, 5.4), (22.0, 8.8, 4.2),
            (22.8, 7.8, 2.6), (23.7, 6.8, 0.8), (23.8, 6.5, 0.3)]
built.append(tiered("M_RearCentre", -618.95, -362.5, RC_RINGS, BASE_V, GL, ch=2.6))
R2_PROFILE = [(5.6, 15.0), (5.0, 15.9), (4.0, 16.8), (3.0, 17.35), (2.0, 17.9), (1.0, 18.35), (0.05, 18.7)]
built.append(wing("M_RearCrossSE", "u", -626.2, -599.8, -409.3, R2_PROFILE, True, False, BASE_V, GL))
# low flat links: RC -> TFC side (16.1) and RC -> Palm Court (17.3)
built.append(box("M_LinkW", -637.6, -631.8, -368.7, -356.5, 16.1, BASE_V, GL, "MAT_RoofMembrane"))
built.append(box("M_LinkPC", -606.3, -604.2, -365.5, -359.9, 17.3, BASE_V, GL))

# ================= Tropical Forest Conservatory (2006) + exhibit hall =================
# plan: a circular arc (centre u -647.8, v -367.4, R 21.6; apex u -669.4) closed by v -388.4 / -348.6 and u -637.6;
# planar roof falling NE: z = 27.1 - 0.262 (u + 669.5)  (27.1 at the arc apex, 18.7 at u -637.6)
TFC_C, TFC_R = (-647.8, -367.4), 21.6
V_S, V_N, U_E = -388.4, -348.6, -637.6
a_s = math.asin((V_S - TFC_C[1]) / TFC_R)
a_n = math.asin((V_N - TFC_C[1]) / TFC_R)
arc = []
NARC = 14
for k in range(NARC + 1):
    a = a_n + (a_s - a_n) * k / NARC      # north -> south along the west side
    arc.append((TFC_C[0] - TFC_R * math.cos(a), TFC_C[1] + TFC_R * math.sin(a)))
tfc_pts = [(U_E, V_S), (U_E, V_N)] + arc        # CCW: SE, NE, then arc N -> S
tfc_pts = [(U_E, V_N)] + arc + [(U_E, V_S)]
# orientation check (shoelace): make CCW
area = sum(tfc_pts[i][0] * tfc_pts[(i + 1) % len(tfc_pts)][1] - tfc_pts[(i + 1) % len(tfc_pts)][0] * tfc_pts[i][1]
           for i in range(len(tfc_pts)))
if area < 0:
    tfc_pts = tfc_pts[::-1]
built.append(plane_top("M_TropicalForest", tfc_pts, lambda u, v: 27.1 - 0.262 * (u + 669.5), BASE_SW, "MAT_TFCGlass"))
# exhibit hall south of it: flat PV roof 14.75, convex west wall (OSM)
eh_pts = [(-643.1, -388.4), (-658.9, -388.4), (-657.8, -390.3), (-656.5, -394.7), (-656.3, -399.8), (-656.4, -402.8),
          (-657.3, -406.9), (-658.8, -410.6), (-660.5, -410.8), (-660.4, -413.5), (-643.1, -413.4)]
area = sum(eh_pts[i][0] * eh_pts[(i + 1) % len(eh_pts)][1] - eh_pts[(i + 1) % len(eh_pts)][0] * eh_pts[i][1]
           for i in range(len(eh_pts)))
if area < 0:
    eh_pts = eh_pts[::-1]
built.append(plane_top("M_ExhibitHall", eh_pts, lambda u, v: 14.75, BASE_SW, "MAT_SolarPanel", "MAT_TFCGlass"))
# link between the TFC and the rear range (OSM u -643.1..-637.6 strip south of the TFC), flat 15.2
built.append(box("M_LinkTFC", -643.1, -637.6, -388.4, -383.6, 15.2, BASE_SW, GL, "MAT_RoofMembrane"))

# ================= production greenhouses (Venlo ridges along u, period 3.06 m) =================
# fitted: ridges at v = -297.26 + k * 3.06 (z 19.0), gutters half way (z 18.15); DSM over the range is a smooth 18.6
PER, PH = 3.06, -297.26   # review phase fit: -296.25 was 1.01 m out (median residual 0.51 -> 0.09)
ZR, ZG = 19.0, 18.15
PG_E = -640.5          # ridged glass ends here; a flat white service strip (PV) runs to the east wall
PG_EAST = -633.2
# west wall steps (lidar edges; OSM is ~2 m further west)
PG_BANDS = [(-348.6, -323.2, -686.4), (-323.2, -314.2, -689.4), (-314.2, -304.8, -693.0), (-304.8, -294.0, -696.3)]
for i, (v0, v1, uw) in enumerate(PG_BANDS):
    built.append(prism_v(f"M_Production{i + 1}", uw, PG_E, sawtooth(v0, v1, PER, PH, ZR, ZG, 18.6), BASE_PG,
                         "MAT_GreenhouseGlass"))
# opaque white building (NE oblique: solid white wall along the front of the range, PV on the flat roof)
built.append(box("M_ProductionService", PG_E - 0.05, PG_EAST, -348.6, -286.5, 18.4, BASE_PG, "MAT_RoofMembrane",
                 "MAT_RoofMembrane"))
# taller header house across the range (v -294.0..-285.3, DSM flat 21.4)
built.append(box("M_ProductionHeader", -689.0, PG_E, -294.0, -285.3, 21.45, BASE_PG, "MAT_GreenhouseGlass"))
# north range: ridged at 18.8; its north wall is at v -272.7 west of u -656 and at -275.0 east of it (an open
# frame / pergola stands in the OSM corner, u -656..-641, v -275..-272.7: no roof returns). OSM's NW corner
# (u -690.8..-677.4, v -286.5..-282) has no structure in the lidar (HAG < 1.5): left out.
built.append(prism_v("M_ProductionNorthW", -677.4, -656.0, sawtooth(-285.3, -272.7, PER, PH, 18.95, 18.2, 18.6),
                     BASE_PG, "MAT_GreenhouseGlass"))
built.append(prism_v("M_ProductionNorthE", -656.05, -641.5, sawtooth(-285.3, -275.0, PER, PH, 18.95, 18.2, 18.6),
                     BASE_PG, "MAT_GreenhouseGlass"))
# its SE corner runs on to the east wall line only for v -285.3..-280.8 (HAG 6 there, bare at v -279)
built.append(box("M_ProductionNorthCorner", -641.55, -639.4, -285.3, -280.8, 18.6, BASE_PG, "MAT_GreenhouseGlass",
                 "MAT_RoofMembrane"))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for ob in built:
    print("built", ob.name, ob["z_base"], ob["z_top"], len(ob.data.polygons))
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst)[:2500] if worst else None)
    bpy.ops.wm.save_mainfile()
