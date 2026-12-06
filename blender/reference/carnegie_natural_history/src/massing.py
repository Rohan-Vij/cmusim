"""Carnegie Museum of Natural History (Carnegie Institute, Alden & Harlow 1903-07 on the 1895 Longfellow, Alden & Harlow
building), massing (PASS 1).  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/carnegie_natural_history.blend \
        --python blender/reference/carnegie_natural_history/src/massing.py

Rebuilds CARNEGIE_NATURAL_HISTORY > CARNEGIE_NATURAL_HISTORY_MASSING and saves the .blend.  Not a CMU building.
Only OSM way/154257481.  Neighbours in the same Carnegie Institute complex (relation 16196638), modelled by other lanes:
Music Hall way/154257484 (party line u ~ -484 on the west), Library way/31899524 (party line v ~ -63 west of
u -450.4 and u -450.4 south to v -131), Carnegie Museum of Art hero (Scaife wing, starts at u -398.6 on the east).

Plan frame TH = 18.5 deg (CCW from east), the same as carnegie_museum_of_art: u runs ENE along Forbes Ave, v runs NNW
(north = the Forbes front).  x = u cos TH - v sin TH,  y = u sin TH + v cos TH.
Every line below is from the 2024 USGS 3DEP lidar (ref.json); see NOTES.md for the profiles.  The OSM outline is ~1-2.5 m
north of the lidar walls (Forbes face OSM -5.6 / lidar -6.6; big hall south wall OSM -62.6 / lidar -65.3).

Wings (z local = NAVD88 - 272):
  M_Front_W / M_Front_E   the Forbes range (Hall of Sculpture side), gable along u, ridge 28.4 (W) / 29.6 (E, hipped at the
                          Art museum end), north cornice band to the Forbes face
  M_Pavilion, M_Portico_* the Forbes entrance pavilion (hipped, ridge 26.5) and its open portico (roof 20.2)
  M_Hall*                 the big top-lit hall (Hall of Architecture): pyramid frustum, eave 31.2, slope 0.42, lantern to 41.5
  M_WestStrip             low light-well strip between the hall and the Music Hall
  M_Shed / M_Gable_1      lean-to and gable (ridge 26.2) east of the hall
  M_Wing_B / M_Wing_B2    the long N-S east wing, gable ridge 25.3 / 24.95 at u -410.2
  M_Cross_A / M_Cross_C   the two E-W cross wings (ridge 25.3 / 25.2), hipped at the east end
  M_Dino_*                the flat-roofed dinosaur hall block between the cross wings (base roof 19.5, raised monitors)
  M_Link_1..3             three short N-S gables between cross wing C and the south wing
  M_South_E               the south wing, hipped both ends, ridge 24.95
  M_Spine                 raised N-S gable on the apse axis (ridge 25.45)
  M_Apse                  half-round apse, conical roof apex 25.15 slope 0.277, radius 14.0
  M_Turret_1 / _2         two round turrets at the apse shoulders, top 15.0
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/carnegie_natural_history/ref.json"
SLUG_COLL = "CARNEGIE_NATURAL_HISTORY"

TH = math.radians(18.5)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


MATS = {
    "MAT_Sandstone": (0.62, 0.58, 0.50, 1),     # grey-buff ashlar of the 1895/1907 Institute (Google 3D, reference only)
    "MAT_MetalRoof": (0.42, 0.42, 0.40, 1),     # shared name: hipped skylit roofs read grey (glazing + metal)
    "MAT_RoofMembrane": (0.30, 0.30, 0.30, 1),  # shared name: flat roofs of the dinosaur hall block
}
WALL, ROOFM, FLAT = "MAT_Sandstone", "MAT_MetalRoof", "MAT_RoofMembrane"

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(pts_uv, buf=1.5):
    us, vs = [p[0] for p in pts_uv], [p[1] for p in pts_uv]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 20):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 20):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best) - 0.6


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

PLAN = {}
LIFT = 0.2       # sloped roofs: the 1 m max-surface DSM sits ~0.2 m above the point-fitted planes (ridges, cornices, frames)


def mesh(name, verts_uvz, faces, wall_mat=WALL, roof_mat=ROOFM):
    """Closed solid from (u, v, z) verts and index faces; faces with normal z > 0.3 get roof_mat."""
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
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


def ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def prism(name, ring, ztop, z0=None, wall_mat=WALL, roof_mat=FLAT):
    """Vertical prism over a (u, v) ring; ztop(u, v) is the top at each ring vertex (flat or planar)."""
    ring = ccw(ring)
    PLAN[name] = [W(u, v) for u, v in ring]
    z0 = ground_min(ring) if z0 is None else z0
    n = len(ring)
    vs = [(u, v, z0) for u, v in ring] + [(u, v, ztop(u, v)) for u, v in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def box(name, u0, u1, v0, v1, z1, z0=None, wall_mat=WALL, roof_mat=FLAT):
    return prism(name, rect(u0, u1, v0, v1), lambda u, v: z1, z0, wall_mat, roof_mat)


def section(name, axis, a0, a1, prof, z0=None, wall_mat=WALL, roof_mat=ROOFM):
    """Extrude a roof cross-section.  axis 'v': prof = [(u, z), ...] west->east, extruded over v a0..a1.
    axis 'u': prof = [(v, z), ...] south->north, extruded over u a0..a1."""
    def P(a, b):            # a along the extrusion, b across
        return (b, a) if axis == "v" else (a, b)
    b0, b1 = prof[0][0], prof[-1][0]
    PLAN[name] = [W(*P(a, b)) for a, b in ((a0, b0), (a0, b1), (a1, b1), (a1, b0))]
    z0 = ground_min([P(a, b) for a in (a0, a1) for b in (b0, b1)]) if z0 is None else z0
    sec = [(b0, z0), (b1, z0)] + [(b, z + LIFT) for b, z in prof[::-1]]   # closed polygon in (b, z)
    n = len(sec)
    vs = [(*P(a0, b), z) for b, z in sec] + [(*P(a1, b), z) for b, z in sec]
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def hip(name, axis, a0, a1, b0, b1, rb, e0, e1, ridge, se, hip0=True, hip1=True, z0=None, wall_mat=WALL, roof_mat=ROOFM):
    """Hipped (or half-hipped) block.  axis 'u': ridge along u at v = rb over u a0..a1, sides v b0 (eave e0) .. b1 (eave e1);
    axis 'v': ridge along v at u = rb.  End hips slope se (a gable end where hip0/hip1 is False)."""
    def P(a, b):
        return (a, b) if axis == "u" else (b, a)
    inset = (ridge - 0.5 * (e0 + e1)) / se
    e0, e1, ridge = e0 + LIFT, e1 + LIFT, ridge + LIFT
    ra0 = a0 + inset if hip0 else a0
    ra1 = a1 - inset if hip1 else a1
    PLAN[name] = [W(*P(a, b)) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
    z0 = ground_min([P(a, b) for a in (a0, a1) for b in (b0, b1)]) if z0 is None else z0
    V = [(a0, b0, z0), (a1, b0, z0), (a1, b1, z0), (a0, b1, z0),        # 0-3 bottom
         (a0, b0, e0), (a1, b0, e0), (a1, b1, e1), (a0, b1, e1),        # 4-7 eaves
         (ra0, rb, ridge), (ra1, rb, ridge)]                            # 8-9 ridge
    F = [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
         (4, 5, 9, 8), (6, 7, 8, 9), (7, 4, 8), (5, 6, 9)]
    return mesh(name, [(*P(a, b), z) for a, b, z in V], F, wall_mat, roof_mat)


# ------------------------------------------------------------------------------------------------ Forbes range
FACE_W, FACE_E = -6.6, -3.8           # Forbes face west / east of u -443 (lidar wall returns, cornice at -6.3)
PARTY_W = -483.5                      # party line with the Music Hall (OSM; the ridge runs on into the Music Hall)
ART_E = -398.6                        # the Carnegie Museum of Art hero starts here (its wing's west end)
section("M_Front_W", "u", PARTY_W, -432.5, [(-24.5, 24.24), (-15.12, 28.42), (-8.3, 24.4), (FACE_W, 24.35)])
hip("M_Front_E", "u", -432.5, ART_E, -24.5, -6.5, -14.86, 24.0, 24.76, 29.65, 0.6, hip0=False, hip1=True)
box("M_Front_Band", -443.0, ART_E, -6.6, FACE_E, 24.6)                 # north cornice band east of the step

# entrance pavilion and its open portico (lidar returns at 3-17 m under the roof: columns, not a solid block)
hip("M_Pavilion", "u", -435.0, -407.3, -5.0, 3.5, -1.77, 24.55, 23.3, 26.57, 0.5)
PU0, PU1, PV0, PV1 = -433.0, -409.0, 3.5, 10.3
box("M_Portico_Roof", PU0, PU1, PV0, PV1, 20.2, z0=17.8)
box("M_Portico_Attic", PU0 + 4.5, PU1 - 4.5, 7.8, 9.8, 22.3, z0=20.1)
box("M_Portico_PierW", PU0, PU0 + 4.5, PV0, 9.8, 22.6)
box("M_Portico_PierE", PU1 - 4.5, PU1, PV0, 9.8, 22.6)
box("M_Statue_W", -431.3, -429.7, 7.2, 8.8, 26.5, z0=22.5, roof_mat=WALL)
box("M_Statue_E", -412.3, -410.7, 7.2, 8.8, 26.5, z0=22.5, roof_mat=WALL)

# ------------------------------------------------------------------------------------------------ big hall
HU0, HU1, HV0, HV1 = -481.3, -439.6, -65.3, -24.3
# four roof planes fitted to the lidar (med |r| 0.05): eave at the wall per side, slope 0.416-0.424; they meet the lantern
# base ring at 37.6.  The lantern is off-centre (0.75 m E, 0.8 m N of the hall's centre).
EAVE = {k: z + LIFT for k, z in {"W": 30.34, "E": 30.93, "S": 30.47, "N": 31.10}.items()}
LU0, LU1, LV0, LV1, LZ = -464.0, -455.3, -48.3, -39.7, 37.6 + LIFT      # lantern base ring (frustum top)
LT, LA = 39.9, 41.6                                               # lantern wall top, lantern roof apex
z0 = ground_min(rect(HU0, HU1, HV0, HV1))
uc, vc = 0.5 * (LU0 + LU1), 0.5 * (LV0 + LV1)
cz = {"SW": min(EAVE["S"], EAVE["W"]), "SE": min(EAVE["S"], EAVE["E"]), "NE": min(EAVE["N"], EAVE["E"]), "NW": min(EAVE["N"], EAVE["W"])}
V = [(HU0, HV0, z0), (HU1, HV0, z0), (HU1, HV1, z0), (HU0, HV1, z0),
     (HU0, HV0, cz["SW"]), (HU1, HV0, cz["SE"]), (HU1, HV1, cz["NE"]), (HU0, HV1, cz["NW"]),
     (LU0, LV0, LZ), (LU1, LV0, LZ), (LU1, LV1, LZ), (LU0, LV1, LZ),
     (LU0, LV0, LT), (LU1, LV0, LT), (LU1, LV1, LT), (LU0, LV1, LT), (uc, vc, LA),
     (0.5 * (HU0 + HU1), HV0, EAVE["S"]), (HU1, 0.5 * (HV0 + HV1), EAVE["E"]),      # 17-20 mid-wall eave points
     (0.5 * (HU0 + HU1), HV1, EAVE["N"]), (HU0, 0.5 * (HV0 + HV1), EAVE["W"]),
     (0.5 * (HU0 + HU1), HV0, z0), (HU1, 0.5 * (HV0 + HV1), z0), (0.5 * (HU0 + HU1), HV1, z0), (HU0, 0.5 * (HV0 + HV1), z0)]
F = [(3, 24, 2, 23, 1, 22, 0, 21),                                   # bottom (octagon through the mid-wall points)
     (0, 21, 17, 4), (21, 1, 5, 17), (1, 22, 18, 5), (22, 2, 6, 18), (2, 23, 19, 6), (23, 3, 7, 19), (3, 24, 20, 7), (24, 0, 4, 20),
     (4, 17, 8), (17, 5, 9, 8), (5, 18, 9), (18, 6, 10, 9), (6, 19, 10), (19, 7, 11, 10), (7, 20, 11), (20, 4, 8, 11),
     (8, 9, 13, 12), (9, 10, 14, 13), (10, 11, 15, 14), (11, 8, 12, 15),
     (12, 13, 16), (13, 14, 16), (14, 15, 16), (15, 12, 16)]
PLAN["M_Hall"] = [W(u, v) for u, v in rect(HU0, HU1, HV0, HV1)]
mesh("M_Hall", V, F, WALL, ROOFM)
box("M_Hall_Finial", -461.3, -458.5, -45.3, -42.7, 44.3, z0=LA - 1.0, roof_mat=ROOFM)
box("M_WestStrip", PARTY_W - 0.3, HU0, HV0, HV1, 18.8)          # light-well / gutter strip against the Music Hall

# ------------------------------------------------------------------------------------------------ east strip and wing B
section("M_Shed", "v", -65.0, -24.5, [(HU1, 27.3), (-435.3, 25.0)])
section("M_Gable_1", "v", -65.0, -24.5, [(-435.3, 21.19), (-426.75, 26.23), (-418.0, 21.07)])
section("M_Wing_B", "v", -79.5, -24.5, [(-418.0, 20.54), (-409.94, 25.38), (-401.5, 20.18)])
section("M_Wing_B2", "v", -115.5, -79.5, [(-418.0, 20.6), (-409.5, 25.2), (-401.5, 20.6)])

# ------------------------------------------------------------------------------------------------ cross wings
LIB_U = -450.4                        # party line with the Library (OSM u -450.3..-450.6)
hip("M_Cross_A", "u", LIB_U, -393.0, -80.0, -62.5, -70.88, 19.9, 20.35, 25.38, 0.57, hip0=False, hip1=True)
hip("M_Cross_C", "u", LIB_U, -393.0, -132.3, -115.2, -122.9, 19.85, 20.8, 25.25, 0.57, hip0=False, hip1=True)

# ------------------------------------------------------------------------------------------------ dinosaur hall block
DV0, DV1 = -115.5, -79.8
box("M_Dino_Base", LIB_U, -428.5, DV0, DV1, 19.5)
DMON_Z0 = 19.4          # the monitors stand on the base roof (export pass: no coplanar party walls with M_Dino_Base)
box("M_Dino_Mon_1", LIB_U, -429.5, -89.5, -82.5, 22.45, z0=DMON_Z0)
box("M_Dino_Mon_2", LIB_U, -429.5, -100.5, -92.5, 22.45, z0=DMON_Z0)
box("M_Dino_Mon_3", LIB_U, -434.5, -108.5, -103.5, 24.15, z0=DMON_Z0)
box("M_Dino_Mon_4", -434.5, -427.5, -115.5, -101.5, 24.8, z0=DMON_Z0)
box("M_Dino_Mon_4b", -431.5, -427.5, -115.5, -111.5, 25.9, z0=24.0)
section("M_Dino_Slope", "v", DV0, -77.5, [(-429.5, 20.4 - LIFT), (-423.3, 24.0 - LIFT), (-411.0, 24.45 - LIFT)])
box("M_Dino_Flat", -427.5, -423.3, DV0, -101.5, 23.55)

# ------------------------------------------------------------------------------------------------ south block
section("M_Link_1", "v", -150.0, -130.4, [(-462.5, 19.5), (-452.81, 25.32), (-446.5, 21.47)])
section("M_Link_2", "v", -142.0, -124.0, [(-446.5, 20.33), (-440.4, 23.79), (-436.0, 21.25)])
section("M_Link_3", "v", -150.0, -124.0, [(-436.0, 20.42), (-428.13, 25.17), (-420.5, 20.75)])
hip("M_South_E", "u", -474.6, -406.7, -158.6, -141.4, -149.8, 20.3, 20.3, 25.15, 0.57)
box("M_Spine", -443.2, -437.8, -161.5, -148.5, 25.35 + LIFT, roof_mat=ROOFM)
box("M_Spine_N", -446.0, -431.5, -148.5, -139.5, 24.2 + LIFT, roof_mat=ROOFM)     # plateau north of the south ridge
box("M_Spine_NBump", -443.0, -439.0, -144.0, -141.0, 25.6, roof_mat=ROOFM)

# apse: half-round south of the south wing, conical roof fitted to the lidar (median |r| 0.05)
AC_U, AC_V, AZ, AK, AR = -440.2, -158.25, 25.15 + LIFT, 0.277, 14.0
NSEG = 14
ring = [(AC_U + AR, -151.0)] + [(AC_U + AR * math.cos(t), AC_V + AR * math.sin(t))
                                 for t in np.linspace(0.0, -math.pi, NSEG + 1)] + [(AC_U - AR, -151.0)] + \
       [(AC_U + du, -151.0) for du in (-9.0, -4.5, 0.0, 4.5, 9.0)]
z0 = ground_min(ring)
n = len(ring)
V = [(u, v, z0) for u, v in ring] + [(u, v, AZ - AK * min(math.hypot(u - AC_U, v - AC_V), AR)) for u, v in ring]
V.append((AC_U, AC_V, AZ))
apex = 2 * n
F = [list(range(n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
F += [(n + i, n + (i + 1) % n, apex) for i in range(n)]
PLAN["M_Apse"] = [W(u, v) for u, v in ring]
mesh("M_Apse", V, F, WALL, ROOFM)

for k, (tu, tv) in enumerate(((-428.2, -165.8), (-452.4, -165.8)), 1):
    # 16 sides: the turrets are plain round drums (Google 3D south oblique; export pass)
    tr = [(tu + 2.4 * math.cos(a), tv + 2.4 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)[:-1]]
    prism(f"M_Turret_{k}", tr, lambda u, v: 15.0, roof_mat=ROOFM)

RTUS = [  # (name, u0, u1, v0, v1, top)
    ("M_RTU_1", -465.4, -455.8, -149.3, -144.7, 25.45),    # raised monitor on the south wing's north slope
    ("M_RTU_2", -449.0, -446.0, -133.0, -127.8, 23.7),     # vent between Link 1 and Link 2
    ("M_RTU_3", -433.0, -428.6, -135.4, -129.4, 26.05),    # chimney on Link 3
    ("M_RTU_4", -420.3, -415.0, -108.2, -101.8, 27.3),     # rooftop unit on the dinosaur hall plateau
    ("M_RTU_5", -415.2, -410.2, -95.2, -86.6, 26.45),
    ("M_RTU_6", -418.0, -413.8, -75.6, -72.4, 25.3),       # skylight hoods / units along the B-wing valley
    ("M_RTU_7", -418.0, -413.8, -61.7, -57.2, 23.65),
    ("M_RTU_8", -421.8, -417.0, -45.9, -40.7, 24.7),
    ("M_RTU_9", -418.3, -414.4, -38.0, -33.2, 23.3),
    ("M_RTU_10", -422.1, -413.1, -29.1, -24.3, 24.05),
    ("M_RTU_11", -429.0, -424.5, -24.7, -23.0, 25.7),      # chimney in the front-range valley
    ("M_Chimney_1", -440.5, -437.5, -21.5, -16.5, 29.3),   # chimney stacks on the Forbes range
    ("M_Chimney_2", -478.7, -476.1, -18.9, -16.3, 28.5),
]
for nm, u0, u1, v0, v1, top in RTUS:
    box(nm, u0, u1, v0, v1, top, z0=top - 4.0, wall_mat=WALL if "Chimney" in nm else ROOFM, roof_mat=ROOFM)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} tris")
(Path(__file__).resolve().parent / "_plan.json").write_text(json.dumps(PLAN))
if __name__ != "__v__":
    bpy.ops.wm.save_mainfile()
