"""Carnegie Music Hall (Carnegie Institute, 4400 Forbes Ave), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/carnegie_music_hall.blend \
        --python blender/reference/carnegie_music_hall/src/massing.py

Rebuilds CARNEGIE_MUSIC_HALL > CARNEGIE_MUSIC_HALL_MASSING and saves the .blend.  Not a CMU building.
Only OSM way/154257484: the Music Hall end of the Carnegie Institute on Forbes Ave at Schenley Drive Extension.
The Library (way/31899524) abuts on the south and the Museum of Natural History (way/154257481) on the east;
both are other lanes.

Plan frame TH = 18.5 deg (CCW from east), the Carnegie Institute grid (same as carnegie_museum_of_art and
carnegie_natural_history): u runs ENE along Forbes Ave, v runs NNW (+v = the Forbes front).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
The OSM outline is drawn about 1.3 deg off this grid (it fits TH 17.2), so it is up to 1.6 m out at the corners.
Every number below is a robust fit on the 2024 USGS 3DEP points (src/fit_planes.py, median |r| 0.02-0.05 m).

  M_Pavilion       the Forbes entrance pavilion, u -512.6..-488.1 x v -4.7..8.5, flat top 20.31 (cornice/attic);
                   corner piers project to v 9.5 under the two sculpture groups.
  M_StatueBase_W/E pedestals of the two bronze sculpture groups on the pavilion corners (top 22.6; figures to ~27).
  M_PavRear        the wider block behind it, u -514.3..-486.4 x v -4.7..2.9, top 20.2.
  M_PavAttic + M_PavHip   attic (20.2 -> 24.4) and hipped skylit roof over the foyer: ridge 26.53 at v -2.42,
                   u -508.4..-491.8; slopes N 0.567, S 0.590, W 0.558, E 0.560.
  M_Foyer          the Forbes-range block behind (foyer / staircases), u -523.9..cut x v -26.0..-4.7, cornice 20.2.
  M_FoyerAttic + M_FoyerHip   attic (to 24.4) and the big hipped skylit roof: ridge 29.63 at v -15.47,
                   u -511.0..-490.8; slopes N 0.5765, S 0.584, W/E 0.5832.  The east hip face dies into the
                   Natural History Forbes range roof (M_RangeRoof, ridge 28.3, slopes ~0.44), which runs on to the
                   party line u = -483.5 (PARTY_W of carnegie_natural_history).
  M_Auditorium     the Music Hall itself, u -518.9..-483.2 x v -62.9..-26.0: walls to the eaves 16.97 (W) and
                   18.12 (E gutter against the Natural History wall), gable ridge along v at u -499.83, 25.94
                   (slopes 0.470 both sides).
  M_Monitor        the raised ridge monitor (clerestory) along the whole auditorium, u -504.2..-495.5,
                   eave 25.12, ridge 27.15 at u -499.88 (slopes 0.473 / 0.465).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/carnegie_music_hall"
REF = HERE / "ref.json"
SLUG_COLL = "CARNEGIE_MUSIC_HALL"

TH = math.radians(18.5)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
CUT_E = -483.5                   # east party line with Natural History: PARTY_W in carnegie_natural_history massing.py
# pavilion (Forbes front)
PAV = dict(u0=-512.6, u1=-488.1, v0=-4.7, v1=8.5, top=20.31)
PIERS = [(-512.6, -506.6), (-494.1, -488.1)]   # corner piers to v 9.5
PIER_V = 9.5
LOGGIA_V, LOG_Z0, LOG_Z1 = 5.5, 8.8, 17.3   # loggia back wall, balcony floor, soffit of the entablature
STATUES = [(-511.2, -507.0), (-494.2, -490.0)]  # pedestals, v 2.5..8.0, top 22.6
STATUE_V, STATUE_TOP = (2.5, 8.0), 22.6
PAV2 = dict(u0=-514.3, u1=-486.4, v0=-4.7, v1=2.9, top=20.2)
# export pass (review defect 3): attic top 24.6 (lidar flat 24.5-24.7; NH M_Front_W tops at 24.60)
PAV_ATTIC = dict(u0=-513.0, u1=-488.0, v0=-6.5, v1=2.0, z1=24.6)
PAV_HIP = [("v", 25.161, -0.5668), ("v", 27.956, 0.5899), ("u", 310.192, 0.5579), ("u", -248.646, -0.5595)]
# foyer block
FOY = dict(u0=-523.9, u1=CUT_E, v0=-26.0, v1=-4.7, top=20.2)
# export pass (review defect 3): the attic north face is at v -5.3 (lidar row v -6..-5 reads 24.7 across u -522..-481,
# row -5..-4 the 20.2 cornice ledge), not -6.5
FOY_ATTIC = dict(u0=-521.0, u1=CUT_E, v0=-25.0, v1=-5.3, z1=24.6)
# export pass (review defect 2): the foyer roof keeps its N and S slopes east of the old hip and ends in a ~1 m vertical
# step down onto the lower range roof.  The step is not square to the ridge: from the ridge end (u -487.6, v -15.5; lidar
# row v -16..-15: 29.6 to u -489, 29.0 at -488, 28.4 from -487) it runs out diagonally to the eaves, reaching about
# u -483.0 at v -9.5 on the north slope and u -483.3 at v -21.0 on the south slope (lidar rows v -14..-8 and -18..-21:
# the foyer slope values hold to u -486.5 / -484.5 / -483.3 / -482.5 and -486.3 / -485.5 / -484.7 / -483.5).  No hip face.
FOY_RIDGE_E = -487.6
FOY_STEP = [((-487.6, -15.5), (-483.0, -9.5)), ((-487.6, -15.5), (-483.3, -21.0))]   # N, S step lines in plan


def keep_west(a, b, off=0.0):
    """half-plane (nu, nv, d), nu*u + nv*v + d >= 0 on the west side of the line a-b, moved off metres further west"""
    nu, nv = -(b[1] - a[1]), b[0] - a[0]
    L = math.hypot(nu, nv)
    nu, nv = nu / L, nv / L
    if nu > 0:
        nu, nv = -nu, -nv
    return (nu, nv, -(nu * a[0] + nv * a[1]) - off)
FOY_HIP = [("v", 20.715, -0.5765), ("v", 38.666, 0.5840), ("u", 327.642, 0.5832)]
# Natural History Forbes range roof inside this outline (east of the foyer hip; lidar rows east of u -489: ridge 28.3
# at v -15.6).  The section is copied from carnegie_natural_history's M_Front_W so the roof runs on across the party
# line without a step: (v, z) = (-24.5, 24.24), (-15.12, 28.42), (-8.3, 24.4); the attic top (24.4) carries it to -6.5.
RANGE = dict(u0=FOY_RIDGE_E, u1=CUT_E, v0=-24.5, v1=-6.5, prof=[(-24.5, 24.24), (-15.12, 28.42), (-8.3, 24.4)])
# auditorium
# export pass (review defect 1): the auditorium runs on to the Library's north face at v -64.6 (carnegie_library_oakland
# M_Body_N_E / M_RangeN_E); lidar rows v -65..-63 carry the auditorium roof there, with a raised south gable parapet whose
# top stands ~1.4 m over the roof planes (u -510: planes 21.1, points 22.7; u -494: 23.2 / 24.5) and, over the monitor,
# flat shoulders at 27.0 (u -505..-503, -497..-495) rising to 28.5 at the ridge (monitor planes + 1.35).
AUD_BAYS = (-62.9, -26.0)        # the 8 west bays (the facade pass fitted them to the lawn pano on this length)
AUD = dict(u0=-518.9, u1=-483.2, v0=-64.6, v1=-26.0)
GABLE_V = (-64.6, -63.4)         # south gable parapet (end wall), its rise over the roof planes
GABLE_RISE, MON_RISE, SHOULDER = 1.4, 1.35, dict(u0=-505.0, u1=-495.0, z1=27.0)
AUD_W = (260.807, 0.4699)        # z = a + b u
AUD_E = (-208.985, -0.4700)
MON = dict(u0=-504.2, u1=-495.5, v0=-64.6, v1=-25.0)
MON_W = (263.661, 0.4731)
MON_E = (-205.148, -0.4647)

MATS = {
    "MAT_Sandstone": (0.62, 0.58, 0.50, 1),     # grey-buff ashlar of the Institute: same value as carnegie_natural_history
    "MAT_MetalRoof": (0.42, 0.42, 0.40, 1),     # shared name; same value as carnegie_natural_history (hips: metal + glazing)
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(u0, u1, v0, v1, buf=1.5):
    best = 1e9
    for u in np.linspace(u0 - buf, u1 + buf, 24):
        for v in np.linspace(v0 - buf, v1 + buf, 24):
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
        bsdf.inputs["Roughness"].default_value = 0.8

PLAN = {}


def finish(name, bm, wall_mat, roof_mat):
    """bm in (u, v, z): to world, recalc normals, materials by normal, link."""
    for vt in bm.verts:
        u, v, z = vt.co
        x, y = W(u, v)
        vt.co = Vector((x, y, z))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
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


def convex(name, u0, u1, v0, v1, z0, z1, planes=(), wall_mat="MAT_Sandstone", roof_mat="MAT_MetalRoof", cuts=()):
    """Box u0..u1 x v0..v1 x z0..z1 cut by roof half-spaces z <= a + b*(u|v) and vertical plan half-spaces
    nu*u + nv*v + d >= 0 (cuts) (closed, convex)."""
    PLAN[name] = [W(u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for vt in bm.verts:
        x, y, z = vt.co
        vt.co = Vector((u0 if x < 0 else u1, v0 if y < 0 else v1, z0 if z < 0 else z1))
    for var, a, b in planes:
        # plane z = a + b*s  ->  normal (-b, 0, 1) (or (0, -b, 1)), point on it at s = 0
        no = Vector((-b, 0.0, 1.0)) if var == "u" else Vector((0.0, -b, 1.0))
        co = Vector((0.0, 0.0, a))
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co, plane_no=no, clear_outer=True)
        cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if cut:
            bmesh.ops.contextual_create(bm, geom=cut)
    for nu, nv, d in cuts:
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        co = Vector((-nu * d, -nv * d, 0.0))
        res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co, plane_no=Vector((-nu, -nv, 0.0)),
                                     clear_outer=True)
        cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if cut:
            bmesh.ops.contextual_create(bm, geom=cut)
    if cuts:      # PLAN: the footprint polygon after the cuts
        poly = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for nu, nv, d in cuts:
            out = []
            for i in range(len(poly)):
                p, q = poly[i], poly[(i + 1) % len(poly)]
                fp, fq = nu * p[0] + nv * p[1] + d, nu * q[0] + nv * q[1] + d
                if fp >= 0:
                    out.append(p)
                if (fp >= 0) != (fq >= 0):
                    t = fp / (fp - fq)
                    out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
            poly = out
        PLAN[name] = [W(u, v) for u, v in poly]
    return finish(name, bm, wall_mat, roof_mat)


def gable_u(name, u0, u1, v0, v1, z0, eave0, eave1, rv, ridge, wall_mat="MAT_Sandstone", roof_mat="MAT_MetalRoof"):
    """ridge along u at v = rv; eave0 at v0, eave1 at v1"""
    s0 = (ridge - eave0) / (rv - v0)
    s1 = (ridge - eave1) / (v1 - rv)
    planes = [("v", eave0 - s0 * v0, s0), ("v", eave1 + s1 * v1, -s1)]
    return convex(name, u0, u1, v0, v1, z0, ridge + 1.0, planes, wall_mat, roof_mat)


# ------------------------------------------------------------------------------------------------ pavilion
g = ground_min(PAV["u0"], PAV["u1"], PAV["v0"], PIER_V)
# facades pass: the centre bay between the corner piers is an open loggia (Street View Sep 2026): four free Corinthian
# columns on the column line v 8.5 in front of a back wall at LOGGIA_V, between the rusticated ground storey (M_PavBase,
# to the balcony floor LOG_Z0) and the entablature (M_PavEntab, LOG_Z1 to the 20.31 top).  The roof surface the lidar
# sees is unchanged (the entablature still reaches v 8.5).
convex("M_Pavilion", PAV["u0"], PAV["u1"], PAV["v0"], LOGGIA_V, g, PAV["top"])
for k, (a, b) in enumerate(PIERS):
    convex(f"M_PavPier_{'WE'[k]}", a, b, LOGGIA_V - 0.5, PIER_V, g, PAV["top"])
convex("M_PavBase", PIERS[0][1], PIERS[1][0], LOGGIA_V - 0.5, PAV["v1"], g, LOG_Z0)
convex("M_PavEntab", PIERS[0][1], PIERS[1][0], LOGGIA_V - 0.5, PAV["v1"], LOG_Z1, PAV["top"])
for k, (a, b) in enumerate(STATUES):
    convex(f"M_StatueBase_{'WE'[k]}", a, b, STATUE_V[0], STATUE_V[1], PAV["top"] - 0.5, STATUE_TOP)
convex("M_PavRear", PAV2["u0"], PAV2["u1"], PAV2["v0"], PAV2["v1"], ground_min(PAV2["u0"], PAV2["u1"], PAV2["v0"], PAV2["v1"]), PAV2["top"])
convex("M_PavAttic", PAV_ATTIC["u0"], PAV_ATTIC["u1"], PAV_ATTIC["v0"], PAV_ATTIC["v1"], PAV2["top"] - 0.5, PAV_ATTIC["z1"])
# hips start at the attic top (review defect 11: no coplanar hip/attic side faces)
convex("M_PavHip", PAV_ATTIC["u0"], PAV_ATTIC["u1"], PAV_ATTIC["v0"], PAV_ATTIC["v1"], PAV_ATTIC["z1"], 40.0, PAV_HIP)

# ------------------------------------------------------------------------------------------------ foyer block
convex("M_Foyer", FOY["u0"], FOY["u1"], FOY["v0"], FOY["v1"], ground_min(FOY["u0"], FOY["u1"], FOY["v0"], FOY["v1"]), FOY["top"])
convex("M_FoyerAttic", FOY_ATTIC["u0"], FOY_ATTIC["u1"], FOY_ATTIC["v0"], FOY_ATTIC["v1"], FOY["top"] - 0.5, FOY_ATTIC["z1"])
convex("M_FoyerHip", FOY_ATTIC["u0"] + 0.9, FOY_ATTIC["u1"], -24.43, -6.39, FOY_ATTIC["z1"], 40.0, FOY_HIP,
       cuts=[keep_west(*ln) for ln in FOY_STEP])
(va, za), (vr, zr), (vb, zb) = RANGE["prof"]
sS, sN = (zr - za) / (vr - va), (zb - zr) / (vb - vr)
convex("M_RangeRoof", RANGE["u0"], RANGE["u1"], RANGE["v0"], RANGE["v1"], FOY_ATTIC["z1"] - 0.5, zr + 1.0,
       [("v", za - sS * va, sS), ("v", zr - sN * vr, sN)])

# ------------------------------------------------------------------------------------------------ auditorium
ga = ground_min(AUD["u0"], AUD["u1"], AUD["v0"], AUD["v1"])
convex("M_Auditorium", AUD["u0"], AUD["u1"], AUD["v0"], AUD["v1"], ga, 40.0,
       [("u", AUD_W[0], AUD_W[1]), ("u", AUD_E[0], AUD_E[1])])
mon_base = AUD_W[0] + AUD_W[1] * MON["u0"] - 0.6
convex("M_Monitor", MON["u0"], MON["u1"], MON["v0"], MON["v1"], mon_base, 40.0,
       [("u", MON_W[0], MON_W[1]), ("u", MON_E[0], MON_E[1])])
# south gable parapet (sandstone end wall standing above the roof planes; the facade pass adds the coping)
gv0, gv1 = GABLE_V
convex("M_GableS", AUD["u0"], AUD["u1"], gv0, gv1, ga, 40.0,
       [("u", AUD_W[0] + GABLE_RISE, AUD_W[1]), ("u", AUD_E[0] + GABLE_RISE, AUD_E[1])], roof_mat="MAT_Sandstone")
convex("M_GableS_Mon", SHOULDER["u0"], SHOULDER["u1"], gv0, gv1, mon_base, 40.0,
       [("u", MON_W[0] + MON_RISE, MON_W[1]), ("u", MON_E[0] + MON_RISE, MON_E[1])], roof_mat="MAT_Sandstone")
convex("M_GableS_Shoulder", SHOULDER["u0"], SHOULDER["u1"], gv0, gv1, mon_base, SHOULDER["z1"], roof_mat="MAT_Sandstone")

for o in coll.objects:
    o["cm_part"] = "massing"
(HERE / "src" / "_plan.json").write_text(json.dumps(PLAN))
tris = sum(len(p.vertices) - 2 for o in coll.objects for p in o.data.polygons)
print(f"MASSING {len(coll.objects)} objects, {tris} tris")
bpy.ops.wm.save_mainfile()
