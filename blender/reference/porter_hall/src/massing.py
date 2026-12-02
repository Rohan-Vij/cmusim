"""Porter Hall massing (PASS 1). Re-runnable; run headless:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/porter_hall.blend \
        --python blender/reference/porter_hall/src/massing.py

Rebuilds PORTER_HALL > PORTER_HALL_MASSING from the numbers below and saves the .blend.

Plan numbers are in a campus grid frame G: u along TH = -15.0 deg (ESE, the long axis along Frew St / the Mall,
parallel to every OSM edge of way/27549961), v = 90 deg further (NNE, toward Hamerschlag and the Mall):
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH        (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
Baker Hall's lane uses TH = -15.04 (shared with Doherty); its Porter party wall u' 68.6 is u 68.35 here.

Every number is from the 2024 USGS lidar (REF points; src/lidar_probe.py edges/prof/grid/hist with TH=-15):
outermost roof returns per 0.5-3 m strip for walls/eaves, point medians for roof levels, 0.5 m profiles for pitches.
The OSM outline is ~5 m short at the hollow (west) end (lidar roof edge u -18.45, OSM -13.3), puts the north wing
~5 m too far east (lidar u 26.6..43.3, OSM 31.5..47.7), and its east end runs ~8 m into Baker's taller block
(lidar party wall u 68.35, OSM u 76.1). See ../NOTES.md.

Building (Porter Hall, Palmer & Hornbostel 1905-06, the first Carnegie Tech engineering building; buff brick,
continuous with Baker Hall to the east). A comb of low-pitched "curb-hip" wings on the slope down to Junction Hollow:
  * M_WingW, M_WingE  - the two south wings to Frew St (steep 3.5 m eave band, then ~0.13 to a long ridge along u).
  * M_Spine           - the tall central N-S range: gable ridge 31.45 along v, hipped to Frew St, gable to the north.
  * M_WingN           - the low north wing toward Hamerschlag (curb-hip, ridge along v), its south end in the spine.
  * M_Pavilion        - the square pyramid-roofed pavilion on the hollow side (eaves 29.9, apex 34.15).
  * M_EastFlat(+E)    - flat 26.25 range between the spine and Baker's party wall, with a gabled roof monitor
                        (M_Monitor, ridge 29.07 at v -364.3) that runs from the pavilion through the spine to Baker,
                        and a mechanical penthouse (M_Penthouse).
  * M_LinkN*          - the flat-roofed strip between the west wing and ANSYS Hall / the pavilion (rooftop steps).
  * M_TerraceN/N2     - the one-storey base under the roof terraces north of the pavilion (15.2 / 14.7).
  * gutters, connector, court roof, cross-gable, chimney - small pieces, see below.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/porter_hall/ref.json"
TH = -15.0
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL, MCOLL = "PORTER_HALL", "PORTER_HALL_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


U_PARTY = 68.35            # party wall with Baker Hall (Baker's roof jumps from ~26-29 to 33-36 at u 68.4-68.9)

# --- curb-hip wings: (u0, u1, v0, v1, z_eave, inset, z_break, ridge axis, ridge coord, ridge a, ridge b, z_ridge)
# W: eaves u -18.45 / 23.1 (row edges -18.3..-18.6 / 22.9..23.5), v -397.4 / -380.1; profile 24.4 at the eave,
#    26.1 at 3.5 m in (break), then ~0.13 to the ridge 26.8 at v -388.65; plateau 26.67 from u -11 to 15.6.
WING_W = (-18.45, 23.1, -397.4, -380.1, 24.45, 3.5, 26.1, "u", -388.65, -11.0, 15.6, 26.8)
# E: eaves u 46.0 / 67.1, v -397.5 / -380.5; break 26.1 at 3.3-3.5 m; ridge 26.73 at v -388.8, plateau u 53.2..60.0
WING_E = (46.0, 67.1, -397.5, -380.5, 24.4, 3.4, 26.1, "u", -388.8, 53.2, 60.0, 26.73)
# N: eaves u 26.6 / 43.3, north eave v -334.6; break 26.1 at 3.2 m; ridge 26.78 at u 34.9 from v -341.6 into the
#    spine (south end hidden in the spine, so it is cut square at the spine's north gable v -356.0)
WING_N = (26.6, 43.3, -356.0, -334.6, 24.45, 3.2, 26.1, "v", 34.9, -356.0, -341.6, 26.78)

# --- spine: gable along v, hipped at the south end (Frew St), gable wall at the north end
SP_U0, SP_U1 = 25.2, 43.5         # eaves (west valley 22.9-23.2 at u 23.5-25; east gutter 23.85 from u 43.8)
SP_V0, SP_V1 = -396.7, -356.0     # south eave (x-scan first -396.5..-396.7), north gable (N profile step at -355.9)
SP_RIDGE_U, SP_RIDGE_Z = 34.35, 31.45   # ridge cells 31.36-31.45 at u 34.2-34.8
SP_SLOPE = 0.425                         # both slopes (0.42-0.43 from the 0.5 m profile)

# --- pavilion: square pyramid, eave rim u 4.2..22.0, v -373.15..-355.3, eaves 29.9, apex 34.15 (cells 34.0-34.14)
PAV = (4.2, 22.0, -373.15, -355.3, 29.9, 34.15)

# --- flat east range and its monitor
EAST_FLAT = (43.0, 65.5, -375.6, -354.5, 26.25)       # 26.1-26.3 everywhere off the monitor
EAST_FLAT_E = (65.5, U_PARTY, -371.6, -358.6, 26.3)   # the strip up to Baker's wall (v -356..-358 / -372..-374 lower)
MON = (22.0, U_PARTY, -368.1, -360.6, 27.7, -364.3, 29.07)   # u0 u1 v0 v1 z_side v_ridge z_ridge
PENT = (51.15, 61.2, -373.5, -367.5, 29.95)           # mechanical penthouse (edges 51.1-51.2 / 60.7-61.4)
CONNECTOR = (22.0, 25.2, -372.4, -356.0, 28.25)       # flat 28.1-28.4 between pavilion and spine
# east shelf of the spine where the cross range meets it (v -356..-372.5): 28.55-29.2 from u 41.5 to 44.6, then an
# eave falling to 27.6 at u 46.7 over the flat range (the plain spine slope would be 27.6-28.8 there)
SHELF_E = (41.5, 44.6, 46.7, -372.5, -356.0, 28.8, 27.6)
CHIMNEY_N = (31.8, 37.6, -358.2, -357.0, 32.0)        # raised stack/parapet near the spine's north gable
# cross range over the spine (export pass, review defect 2): a regular hip roof crossing the spine E-W. Lidar
# 1 m grid: eaves 29.0-29.1 at u 25.2 / 43.5 and v -368.7 / -358.5, all four planes ~0.45, ridge 31.1-31.4 along
# v -363.6 from u ~30.3 to ~38.4 (the old narrow cross gable left both flanks 1.4-1.6 m low).
XH = (25.2, 43.5, -368.7, -358.5, 29.1, -363.6, 31.4)    # u0 u1 v0 v1 z_eave v_ridge z_ridge
# west end of the monitor between the pavilion and the spine: flat 29.1-29.2 deck over v -366..-362, its sides
# falling to 27.6-28.4 (lidar), over the 28.25 connector
MON_W = (22.0, 25.2, -368.1, -359.8, 27.7, -366.3, -362.0, 29.1)   # u0 u1 v0 v1 z_side vf0 vf1 z_flat

# --- low pieces
GUTTER_WS = (23.0, 25.4, -396.7, -380.1, 23.0)        # valley between the west wing and the spine (22.9-23.2)
GUTTER_SE = (43.3, 46.1, -397.0, -380.4, 23.85)       # gutter between the spine and the east wing (23.83-23.88)
CORRIDOR_SE = (43.3, 45.5, -380.4, -375.6, 25.5)      # link along the spine's east wall (25.1-26.0)
TERRACE_N = (5.7, 20.8, -356.0, -334.6, 15.2)        # roof terrace, points median 15.18; 16.2 rim at v -335
# north of the rim: an open areaway / stair well down to grade ~8.5 at u 7.6..16 (no returns), a 16.2 wall on
# its west side and a 14.6 step on its east side; past v -330 the grade rises to the Hamerschlag court (14.9)
TERRACE_NW = (5.7, 7.6, -334.6, -328.0, 16.2)
TERRACE_N3 = (16.0, 20.8, -334.6, -330.0, 14.6)
TERRACE_N2 = (20.8, 26.6, -356.0, -330.0, 14.7)       # lower terrace step, median 14.69
COURT_LOW = (14.0, 21.0, -380.0, -373.2, 21.45)       # low roof in the light court behind the pavilion (21.43-21.47)
COURT_E1 = (45.5, 55.5, -377.7, -375.6, 18.2)        # low roof / bridge in the east light court (17.9-18.4)
# sloped low roof in the east court corner: 23.5 at u 57.5 falling to 17.3 at u 66.5 (stair or ramp housing)
COURT_E2 = (57.5, 67.1, -380.4, -377.4, 23.5, 17.3)
LINK_N = (-17.4, 14.0, -379.9, -372.6, 25.5)          # base of the north link strip (25.5 / 24.9 bands)
LINK_STEPS = [                                         # rooftop steps on the link (cells)
    ("M_LinkN_A", -17.4, -7.6, -378.3, -371.0, 28.0),  # 27.9-28.6
    ("M_LinkN_B", -7.6, -1.2, -378.3, -371.4, 27.35),  # 27.2-27.5
    ("M_LinkN_C", -1.2, 9.4, -378.3, -375.9, 27.1),    # 27.0-27.1
    ("M_LinkN_D", 3.4, 9.4, -375.9, -373.2, 27.15),    # 27.1-27.2
    ("M_LinkN_E", 9.4, 14.0, -378.8, -373.2, 27.8),    # 27.7-27.8
]

MATS = {
    "MAT_Brick": (0.80, 0.70, 0.52, 1),         # buff Hornbostel brick, same name/colour as Baker Hall's lane
    "MAT_RoofTile": (0.55, 0.30, 0.22, 1),      # pitched roofs: placeholder clay-tile colour (as Baker), confirm
    "MAT_RoofMembrane": (0.62, 0.61, 0.58, 1),  # flat roofs / terraces
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def ground_min_uv(u0, u1, v0, v1, buf=1.5):
    best = None
    u = u0 - buf
    while u <= u1 + buf:
        v = v0 - buf
        while v <= v1 + buf:
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
            v += 1.0
        u += 1.0
    return best


parent = bpy.data.collections.get(COLL)
if parent is None:
    parent = bpy.data.collections.new(COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(MCOLL)
if coll is None:
    coll = bpy.data.collections.new(MCOLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85

built = []


def finish(name, bm, wall, roof, z0, top):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mats = [wall] + ([roof] if roof != wall else [])
    for f in bm.faces:
        f.material_index = mats.index(roof) if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob["ground"] = round(z0, 2)
    built.append((name, round(z0, 2), top))
    return ob


def hull(name, pts_uvz, wall, roof):
    """Closed convex solid from G-frame points (u, v, z); coplanar triangles merged into n-gons."""
    bm = bmesh.new()
    for u, v, z in pts_uvz:
        bm.verts.new((*W(u, v), z))
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    for g in res.get("geom_interior", []):
        if isinstance(g, bmesh.types.BMVert):
            bm.verts.remove(g)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts[:], edges=bm.edges[:])
    zs = [p[2] for p in pts_uvz]
    return finish(name, bm, wall, roof, min(zs), round(max(zs), 2))


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_Brick", roof="MAT_RoofMembrane"):
    return hull(name, [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)], wall, roof)


def zg(u0, u1, v0, v1):
    return ground_min_uv(u0, u1, v0, v1) - 1.0


def curb_hip(name, spec):
    """Low-pitched curb hip: steep eave band (eave rect -> break rect inset by `inset`), then a shallow
    top to a ridge segment. A ridge end at the plan edge makes that end a vertical gable."""
    u0, u1, v0, v1, ze, ins, zb, axis, rc, ra, rb, zr = spec
    z0 = zg(u0, u1, v0, v1)
    pts = [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, ze)]
    bu0, bu1, bv0, bv1 = u0 + ins, u1 - ins, v0 + ins, v1 - ins
    if axis == "v":                       # ridge along v: a ridge end on the plan edge keeps that end square
        if ra <= v0 + 1e-6:
            bv0 = v0
            pts += [(u0, v0, ze), (u1, v0, ze)]
        pts += [(u, v, zb) for u in (bu0, bu1) for v in (bv0, bv1)]
        pts += [(rc, ra, zr), (rc, rb, zr)]
    else:
        pts += [(u, v, zb) for u in (bu0, bu1) for v in (bv0, bv1)]
        pts += [(ra, rc, zr), (rb, rc, zr)]
    return hull(name, pts, "MAT_Brick", "MAT_RoofTile")


# ---- wings ----
curb_hip("M_WingW", WING_W)
curb_hip("M_WingE", WING_E)
curb_hip("M_WingN", WING_N)

# ---- spine: gable along v, hip at the south end, gable at the north ----
half = SP_RIDGE_U - SP_U0
z_e = SP_RIDGE_Z - SP_SLOPE * half                       # eave height (27.56)
z_e1 = SP_RIDGE_Z - SP_SLOPE * (SP_U1 - SP_RIDGE_U)     # east eave (27.56 with the 34.35 ridge)
z0 = zg(SP_U0, SP_U1, SP_V0, SP_V1)
v_hip = SP_V0 + (SP_RIDGE_Z - min(z_e, z_e1)) / SP_SLOPE  # south hip apex
pts = [(u, v, z0) for u in (SP_U0, SP_U1) for v in (SP_V0, SP_V1)]
pts += [(SP_U0, SP_V0, z_e), (SP_U0, SP_V1, z_e), (SP_U1, SP_V0, z_e1), (SP_U1, SP_V1, z_e1)]
pts += [(SP_RIDGE_U, v_hip, SP_RIDGE_Z), (SP_RIDGE_U, SP_V1, SP_RIDGE_Z)]
hull("M_Spine", pts, "MAT_Brick", "MAT_RoofTile")

# ---- pavilion: pyramid ----
pu0, pu1, pv0, pv1, pze, pzt = PAV
z0 = zg(pu0, pu1, pv0, pv1)
pts = [(u, v, z) for u in (pu0, pu1) for v in (pv0, pv1) for z in (z0, pze)]
pts += [((pu0 + pu1) / 2, (pv0 + pv1) / 2, pzt)]
hull("M_Pavilion", pts, "MAT_Brick", "MAT_RoofTile")

# ---- east flat range, monitor, penthouse, connector ----
a = EAST_FLAT
box("M_EastFlat", a[0], a[1], a[2], a[3], zg(*a[:4]), a[4])
a = EAST_FLAT_E
box("M_EastFlatE", a[0], a[1], a[2], a[3], zg(*a[:4]), a[4])
a = CONNECTOR
box("M_Connector", a[0], a[1], a[2], a[3], zg(*a[:4]), a[4])
mu0, mu1, mv0, mv1, mzs, mvr, mzr = MON
mu0 = MON_W[1]                       # the west end (u 22.0..25.2) is M_MonitorW below
pts = [(u, v, z) for u in (mu0, mu1) for v in (mv0, mv1) for z in (25.8, mzs)]
pts += [(mu0, mvr, mzr), (mu1, mvr, mzr)]
hull("M_Monitor", pts, "MAT_Brick", "MAT_RoofTile")
wu0, wu1, wv0, wv1, wzs, wf0, wf1, wzf = MON_W
pts = [(u, v, z) for u in (wu0, wu1) for v in (wv0, wv1) for z in (25.8, wzs)]
pts += [(u, v, wzf) for u in (wu0, wu1) for v in (wf0, wf1)]
hull("M_MonitorW", pts, "MAT_Brick", "MAT_RoofTile")
a = PENT
box("M_Penthouse", a[0], a[1], a[2], a[3], 25.8, a[4])
su0, su1, su2, sv0, sv1, szt, sze = SHELF_E
hull("M_SpineShelfE", [(u, v, z) for u in (su0, su1) for v in (sv0, sv1) for z in (26.0, szt)]
     + [(su2, v, z) for v in (sv0, sv1) for z in (26.0, sze)], "MAT_Brick", "MAT_RoofTile")
a = CHIMNEY_N
box("M_ChimneyN", a[0], a[1], a[2], a[3], 29.0, a[4], "MAT_Brick", "MAT_Brick")
xu0, xu1, xv0, xv1, xze, xvr, xzr = XH
hw = (xv1 - xv0) / 2                 # hip ends: same pitch as the sides, so the ridge stops hw in from each end
pts = [(u, v, z) for u in (xu0, xu1) for v in (xv0, xv1) for z in (27.0, xze)]
pts += [(xu0 + hw, xvr, xzr), (xu1 - hw, xvr, xzr)]
hull("M_SpineCross", pts, "MAT_Brick", "MAT_RoofTile")

# ---- low pieces ----
for name, a in (("M_GutterWS", GUTTER_WS), ("M_GutterSE", GUTTER_SE), ("M_CorridorSE", CORRIDOR_SE),
                ("M_TerraceN", TERRACE_N), ("M_TerraceN2", TERRACE_N2), ("M_TerraceNW", TERRACE_NW),
                ("M_TerraceN3", TERRACE_N3), ("M_CourtLow", COURT_LOW),
                ("M_LinkN", LINK_N)):
    box(name, a[0], a[1], a[2], a[3], zg(*a[:4]), a[4])
a = COURT_E1
box("M_CourtE1", a[0], a[1], a[2], a[3], zg(*a[:4]), a[4])
cu0, cu1, cv0, cv1, cz0, cz1 = COURT_E2
z0 = zg(cu0, cu1, cv0, cv1)
hull("M_CourtE2", [(u, v, z) for u in (cu0, cu1) for v in (cv0, cv1) for z in (z0, cz0 if u == cu0 else cz1)],
     "MAT_Brick", "MAT_RoofMembrane")
for name, u0, u1, v0, v1, zt in LINK_STEPS:
    box(name, u0, u1, v0, v1, 25.0, zt)


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (object space; massing objects sit at the identity transform)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


for o in coll.objects:
    o.data.update()
    box_uv(o.data)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print("MASSING built", len(coll.objects), "objects", tris, "tris")
for b in built:
    print("  ", b)
if __name__ != "__v__":          # a later pass may re-exec this file and save itself
    bpy.ops.wm.save_mainfile()
