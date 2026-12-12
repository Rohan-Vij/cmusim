"""St. Nicholas Greek Orthodox Cathedral (419 S Dithridge St at Forbes Ave; built 1904 by Thomas Hannah as the First
Congregational Church, Greek Orthodox since 1923) massing (PASS 1).  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/st_nicholas_cathedral.blend \
        --python blender/reference/st_nicholas_cathedral/src/massing.py

Rebuilds ST_NICHOLAS_CATHEDRAL > ST_NICHOLAS_CATHEDRAL_MASSING and saves the .blend.  Not a CMU building (cmu:false).

Plan frame TH = 5.0 deg CCW from east (fitted to the lidar: the portico front, the sanctuary north cornice and the hall's
west edge are straight in it to +-0.1 m):
  u runs ~east along the Forbes Ave (south) side, v runs ~north along the Dithridge St (west) front.
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
Grade falls from ~6.5 at the north (hall / parking) to ~3.8 at the Forbes / east corner; the Dithridge sidewalk in front of
the portico is ~5.2.  Every number below is from the 2024 USGS 3DEP lidar (src/sec.py, src/uvgrid.py, src/edges.py,
src/blobs.py; see NOTES.md).  Sanctuary symmetry axis v = -22.65 (portico ridge, monitor ridge, cornice mid-line).

  M_Sanctuary / M_SanctRoof   main block u -394.6..-369.0, v -34.45..-10.85 (cornice line), cornice top 19.0; truncated
                              hip (35 deg, eave 18.85 ~1.1 m inside the cornice) up to a flat deck 22.15.
  M_Monitor                   gabled roof monitor / skylight on the deck, u -386.2..-378.2, v -27.0..-18.5, eave 22.3,
                              ridge 23.95 along u (its gable ends face Dithridge and the back).
  M_FrontBayRoof              low gable (ridge 22.1 on the axis, eaves 19.3) over the front bay behind the attic.
  M_FrontAttic, M_Balustrade_N/S   wall top over the portico back (22.05) and the balustrades on the front bay's
                              north / south cornices (22.0), u -394.6..-389.0.
  M_PorticoRoof               hexastyle Ionic temple front: pediment roof u -398.3..-394.6, v -33.0..-12.3, entablature
                              soffit ~16.9 (estimate), eave 19.05, ridge 22.8; M_Acroterion (cross / acroterion) to 24.5.
  M_Column_1..6               the six Ionic columns (estimated from Street View, facade pass refines), porch floor 6.9.
  M_Porch                     portico floor platform (top 6.9, estimated: lidar sees nothing under 1.5 m).
  M_Chimney, M_RoofUnit_W     brick chimney at the SE of the deck (24.1) and the rooftop AC box at the west (23.7).
  M_EastWing / M_EastWingRoof / M_EastGable   2-storey east wing u -369.0..-357.7, v -34.3..-9.8: eave 14.1-14.45, a low
                              deck 17.2 -> 16.6 (falls east) with hip slopes N / S / E, plus a N-S gable (ridge 16.0 at
                              u -361.2) over its east bay whose pedimented end faces Forbes.
  M_BackBlock                 flat rear block north of sanctuary + wing (13.45), u -380.5..-358.9, v -10.85..1.2, with a
                              14.9 wall top along its north side (M_BackParapet) and rooftop units M_Unit_*.
  M_ConnA                     2-storey beige-brick connector on Dithridge, u -392.85..-377.3, v -10.85..-4.0, roof 17.27;
                              M_EntryCanopyN low canopy (9.0) over its west door.
  M_ConnB / M_ConnB_Screen    lower connector u -394.25..-380.5, v -4.0..3.75, roof 14.3, behind a 17.0 screen wall on
                              its Dithridge face (u -394.5..-393.6); M_ConnB_Bulkhead at its NE corner (14.8).
  M_Hall                      one-storey "Cathedral Room & Crystal Hall" (social hall), u -382.3..-358.8,
                              v 1.2..34.0 (slightly skewed: east edge -358.6 -> -358.95), roof 10.6 (south) -> 11.55
                              (north) drainage fall, rooftop units M_HallUnit_*. (The 2024 lidar's "canopy" off its north wall was
                              a parked van / box truck: Street View Nov 2020 + Nov 2024 show a plain wall, so no canopy.)
"""
import itertools
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/st_nicholas_cathedral/ref.json"
SLUG_COLL = "ST_NICHOLAS_CATHEDRAL"

TH = math.radians(5.0)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
AXV = -22.65                                   # sanctuary / portico symmetry axis
SANCT = dict(u0=-394.6, u1=-369.0, v0=-34.45, v1=-10.85, cornice=19.0)
SANCT_ROOF = dict(eave=18.85, deck=22.15, slope=0.74, inset=(1.1, 1.1, 1.1, 0.6))  # inset per edge S, E, N, W
MONITOR = dict(u0=-386.2, u1=-378.2, v0=-27.0, v1=-18.5, eave=22.3, ridge=23.95)
ATTIC_TOP = 22.05                              # wall top over the portico back
# front bay (behind the attic, u -394.6..-389.5): low gable, ridge along u on the axis, not the 35 deg hip
FRONT_BAY = dict(u0=-394.4,   # 0.2 behind the attic face (review defect 2: coplanar gable)
                  u1=-389.5, v0=2 * AXV + 11.95, v1=-11.95, eave=19.3, ridge=22.1)
BAL_TOP = 22.0
PORTICO = dict(u0=-398.3, u1=-394.6, v0=-33.0, v1=-12.3, soffit=16.9, eave=19.05, ridge=22.8)
PORCH_TOP = 6.9
COL_U, COL_R = -397.45, 0.52
COL_V = [AXV + d for d in (-8.75, -5.25, -1.75, 1.75, 5.25, 8.75)]
ACRO = dict(u0=-398.4, u1=-397.2, v0=AXV - 0.55, v1=AXV + 0.55, top=24.5)
CHIMNEY = dict(u0=-373.8, u1=-371.6, v0=-30.15, v1=-27.8, top=24.1)
ROOF_UNIT_W = dict(u0=-393.95, u1=-389.3, v0=-24.65, v1=-20.85, top=23.7)

WING = dict(u0=-369.0, u1=-357.7, v0=-34.3, v1=-9.8)
WING_ROOF = dict(eave_s=14.2, eave_n=14.45, eave_e=14.1, s_slope=0.53, n_slope=0.6, e_slope=0.57,
                 deck_w=17.2, deck_fall=0.09)      # deck z = 17.2 - 0.09 (u - u0)
WING_GABLE = dict(u0=-364.6, uc=-361.2, eave=14.1, ridge=16.0)

BACK_RING = [(-377.3, -10.85), (-358.9, -10.85), (-358.9, 1.2), (-380.5, 1.2), (-380.5, -4.0), (-377.3, -4.0)]
BACK_TOP = 13.45
BACK_PARAPET = dict(u0=-380.5, u1=-358.9, v0=0.1, v1=1.2, top=14.9)
UNITS = [  # (name, u0, u1, v0, v1, top): rooftop mechanical units (lidar blobs)
    ("M_Unit_1", -377.3, -375.0, -10.0, -5.3, 15.0),
    ("M_Unit_2", -377.7, -374.85, -2.4, -0.2, 14.95),
    ("M_Unit_3", -372.45, -369.65, -9.8, -5.3, 15.2),
    ("M_Unit_4", -370.3, -365.45, -2.5, -0.5, 14.5),
    ("M_Unit_5", -364.0, -359.2, -9.8, -6.9, 15.0),
    ("M_HallUnit_1", -370.75, -369.55, 17.4, 18.25, 12.7),
    ("M_HallUnit_2", -366.0, -363.4, 22.1, 25.9, 13.1),
    ("M_HallUnit_3", -365.85, -363.4, 8.5, 11.5, 12.6),
]

CONN_A = dict(u0=-392.85, u1=-377.3, v0=-10.85, v1=-4.0, top=17.27)
CANOPY_N = dict(u0=-393.7, u1=-392.85, v0=-10.6, v1=-5.0, z0=8.6, top=9.0)
CONN_B = dict(u0=-394.25, u1=-380.5, v0=-4.0, v1=3.75, top=14.3)
CONN_B_SCREEN = dict(u0=-394.5, u1=-393.6, v0=-4.0, v1=3.75, top=17.0)
CONN_B_BULK = dict(u0=-382.45, u1=-380.45, v0=1.2, v1=3.85, top=14.8)

HALL_RING = [(-382.25, 1.2), (-358.6, 1.2), (-358.95, 34.0), (-382.4, 34.0)]
HALL_Z = (10.58, 11.55, 1.5, 33.0)             # roof z 10.58 at v 1.5 -> 11.55 at v 33.0
HALL_CANOPY_N = dict(u0=-376.4, u1=-370.7, v0=34.0, v1=36.9, z0=8.95, top=9.45)   # lidar-only: a parked van (not built)

MATS = {
    "MAT_BuffBrick": (0.66, 0.56, 0.42, 1),       # tan / buff brick walls of the sanctuary and wings (shared name)
    "MAT_Limestone": (0.74, 0.71, 0.64, 1),       # portico, columns, cornices, base (shared name)
    "MAT_MetalRoof": (0.47, 0.49, 0.50, 1),       # grey sheet-metal hip roofs (Google 3D), copper gutters in facades
    "MAT_RoofMembraneDark": (0.20, 0.20, 0.21, 1),  # dark flat roofs of the connectors
    "MAT_RoofMembrane": (0.55, 0.54, 0.51, 1),    # light-grey flat roofs (hall, rear block)
    "MAT_CastStone": (0.80, 0.77, 0.69, 1),       # light tan block walls of the hall / rear block
    "MAT_MetalGrey": (0.62, 0.63, 0.63, 1),       # rooftop units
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


def mesh(name, verts_uvz, faces, wall_mat="MAT_BuffBrick", roof_mat="MAT_MetalRoof"):
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    return finish(name, bm, wall_mat, roof_mat)


def prism(name, ring, z0, ztop, wall_mat="MAT_BuffBrick", roof_mat="MAT_RoofMembraneDark"):
    """vertical prism over a CCW (u, v) ring, bottom z0, top ztop(u, v) (planar per ring)"""
    n = len(ring)
    vs = [(u, v, z0) for u, v in ring] + [(u, v, ztop(u, v)) for u, v in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_BuffBrick", roof_mat="MAT_RoofMembraneDark"):
    return prism(name, rect(u0, u1, v0, v1), z0, lambda u, v: z1, wall_mat, roof_mat)


def convex(name, halfspaces, wall_mat="MAT_BuffBrick", roof_mat="MAT_MetalRoof"):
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


def hip_halfspaces(ring, slopes, eaves, insets, z_floor, extra=()):
    """convex hip roof over a CCW ring: inside edge k, z <= eaves[k] + slopes[k] * (inward distance - insets[k]);
    a slope of None leaves that edge vertical (the roof meets a wall there)."""
    hs = [((0, 0, -1), -z_floor)]
    for (p, nin), s, e, ins in zip(edge_lines(ring), slopes, eaves, insets):
        if s is not None:
            q = p + nin * ins
            hs.append(((-s * nin[0], -s * nin[1], 1.0), e - s * (nin @ q)))
        hs.append(((-nin[0], -nin[1], 0.0), -(nin @ p)))
    hs.extend(extra)
    return hs


def gable_v(name, u0, u1, v0, v1, z0, eave, ridge, uc, wall_mat="MAT_BuffBrick", roof_mat="MAT_MetalRoof"):
    """gabled block, ridge along v at u = uc"""
    sec = [(u0, z0), (u1, z0), (u1, eave), (uc, ridge), (u0, eave)]
    vs = [(a, v0, z) for a, z in sec] + [(a, v1, z) for a, z in sec]
    n = 5
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def gable_u(name, u0, u1, v0, v1, z0, eave, ridge, vc, wall_mat="MAT_BuffBrick", roof_mat="MAT_MetalRoof"):
    """gabled block, ridge along u at v = vc"""
    sec = [(v0, z0), (v1, z0), (v1, eave), (vc, ridge), (v0, eave)]
    vs = [(u0, a, z) for a, z in sec] + [(u1, a, z) for a, z in sec]
    n = 5
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def column(name, cu, cv, r, z0, z1, n=8, mat="MAT_Limestone"):
    ring = [(cu + r * math.cos(2 * math.pi * k / n + math.pi / n), cv + r * math.sin(2 * math.pi * k / n + math.pi / n))
            for k in range(n)]
    return prism(name, ring, z0, lambda u, v: z1, mat, mat)


# ------------------------------------------------------------------------------------------------ build
s = SANCT
sanct_ring = rect(s["u0"], s["u1"], s["v0"], s["v1"])
g_sanct = gz(sanct_ring)

# sanctuary walls up to the cornice top and the truncated hip roof (deck) above it
box("M_Sanctuary", s["u0"], s["u1"], s["v0"], s["v1"], g_sanct, s["cornice"], "MAT_BuffBrick", "MAT_MetalRoof")
r = SANCT_ROOF
convex("M_SanctRoof", hip_halfspaces(sanct_ring, [r["slope"]] * 4, [r["eave"]] * 4, list(r["inset"]), r["eave"] - 0.3,
                                     extra=[((0, 0, 1), r["deck"])]))
m = MONITOR
gable_u("M_Monitor", m["u0"], m["u1"], m["v0"], m["v1"], r["deck"] - 0.4, m["eave"], m["ridge"], AXV - 0.1)

fb = FRONT_BAY
gable_u("M_FrontBayRoof", fb["u0"], fb["u1"], fb["v0"], fb["v1"], fb["eave"] - 0.4, fb["eave"], fb["ridge"], AXV)

# front bay: wall top over the portico back and the balustrades on the N / S cornices of the front bay
box("M_FrontAttic", s["u0"], -393.5, s["v0"], s["v1"], s["cornice"] - 0.2, ATTIC_TOP, "MAT_Limestone", "MAT_Limestone")
box("M_Balustrade_N", -393.5, -389.0, -12.4, -11.9, s["cornice"] - 0.2, BAL_TOP, "MAT_Limestone", "MAT_Limestone")
box("M_Balustrade_S", -393.5, -389.0, 2 * AXV + 11.9, 2 * AXV + 12.4, s["cornice"] - 0.2, BAL_TOP,
    "MAT_Limestone", "MAT_Limestone")

# Dithridge temple front: pediment roof on six Ionic columns over a raised porch
p = PORTICO
gable_u("M_PorticoRoof", p["u0"], p["u1"], p["v0"], p["v1"], p["soffit"], p["eave"], p["ridge"], AXV,
        "MAT_Limestone", "MAT_MetalRoof")
box("M_Acroterion", ACRO["u0"], ACRO["u1"], ACRO["v0"], ACRO["v1"], p["ridge"] - 0.6, ACRO["top"],
    "MAT_Limestone", "MAT_Limestone")
porch_ring = rect(p["u0"], p["u1"], p["v0"], p["v1"])
box("M_Porch", p["u0"], p["u1"], p["v0"], p["v1"], gz(porch_ring), PORCH_TOP, "MAT_Limestone", "MAT_Limestone")
for k, cv in enumerate(COL_V, 1):
    column(f"M_Column_{k}", COL_U, cv, COL_R, PORCH_TOP, p["soffit"])

# roof furniture on the sanctuary
c = CHIMNEY
box("M_Chimney", c["u0"], c["u1"], c["v0"], c["v1"], 20.5, c["top"], "MAT_BuffBrick", "MAT_BuffBrick")
c = ROOF_UNIT_W
box("M_RoofUnit_W", c["u0"], c["u1"], c["v0"], c["v1"], 20.5, c["top"], "MAT_MetalGrey", "MAT_MetalGrey")

# east wing: walls to the eave, low deck roof with hips N / S / E, and the N-S gable over its east bay
w, wr = WING, WING_ROOF
wing_ring = rect(w["u0"], w["u1"], w["v0"], w["v1"])
g_wing = gz(wing_ring)
box("M_EastWing", w["u0"], w["u1"], w["v0"], w["v1"], g_wing, wr["eave_e"], "MAT_BuffBrick", "MAT_MetalRoof")
deck_cap = ((wr["deck_fall"], 0, 1), wr["deck_w"] + wr["deck_fall"] * w["u0"])   # z <= deck_w - fall (u - u0)
convex("M_EastWingRoof", hip_halfspaces(wing_ring, [wr["s_slope"], wr["e_slope"], wr["n_slope"], None],
                                        [wr["eave_s"], wr["eave_e"], wr["eave_n"], 0.0], [0.0, 0.2, 0.5, 0.0],
                                        wr["eave_e"] - 0.3, extra=[deck_cap]))
gw = WING_GABLE
gable_v("M_EastGable", gw["u0"], w["u1"], w["v0"], w["v1"], wr["eave_e"] - 0.3, gw["eave"], gw["ridge"], gw["uc"])

# flat rear block between the sanctuary / wing and the hall, with its north wall top and the rooftop units
g_back = gz(BACK_RING)
prism("M_BackBlock", BACK_RING, g_back, lambda u, v: BACK_TOP, "MAT_CastStone", "MAT_RoofMembrane")
b = BACK_PARAPET
box("M_BackParapet", b["u0"], b["u1"], b["v0"], b["v1"], BACK_TOP - 0.5, b["top"], "MAT_CastStone", "MAT_CastStone")

# Dithridge connectors (beige brick): two storeys (A) and the lower link (B) behind its screen wall
a = CONN_A
box("M_ConnA", a["u0"], a["u1"], a["v0"], a["v1"], gz(rect(a["u0"], a["u1"], a["v0"], a["v1"])), a["top"])
c = CANOPY_N
box("M_EntryCanopyN", c["u0"], c["u1"], c["v0"], c["v1"], c["z0"], c["top"], "MAT_Limestone", "MAT_RoofMembraneDark")
b = CONN_B
g_b = gz(rect(b["u0"], b["u1"], b["v0"], b["v1"]))
box("M_ConnB", b["u0"], b["u1"], b["v0"], b["v1"], g_b, b["top"])
b = CONN_B_SCREEN
box("M_ConnB_Screen", b["u0"], b["u1"], b["v0"], b["v1"], g_b, b["top"])
b = CONN_B_BULK
box("M_ConnB_Bulkhead", b["u0"], b["u1"], b["v0"], b["v1"], CONN_B["top"] - 0.5, b["top"])

# social hall (one storey, roof falls to the south)
z_s, z_n, v_s, v_n = HALL_Z
prism("M_Hall", HALL_RING, gz(HALL_RING), lambda u, v: z_s + (z_n - z_s) * (v - v_s) / (v_n - v_s),
      "MAT_CastStone", "MAT_RoofMembrane")

# (no M_HallCanopyN: the lidar "canopy" was a parked vehicle against the north wall; review defect 1)

for nm, u0, u1, v0, v1, top in UNITS:
    base = BACK_TOP - 0.3 if not nm.startswith("M_Hall") else 10.4
    box(nm, u0, u1, v0, v1, base, top, "MAT_MetalGrey", "MAT_MetalGrey")

for o in coll.objects:
    o["cm_massing"] = 1

print("massing objects:", len(coll.objects), "tris:",
      sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects))
bpy.ops.wm.save_mainfile()
