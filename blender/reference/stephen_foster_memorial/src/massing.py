"""Stephen Foster Memorial (University of Pittsburgh, 4301 Forbes Ave), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/stephen_foster_memorial.blend \
        --python blender/reference/stephen_foster_memorial/src/massing.py

Rebuilds STEPHEN_FOSTER_MEMORIAL > STEPHEN_FOSTER_MEMORIAL_MASSING and saves the .blend.  Not a CMU building (cmu:false).
OSM way/121051329. Charles Z. Klauder, 1935-37, steel frame faced in Indiana limestone, copper (patina) roofs.

Plan frame TH = 14 deg (CCW from east): u runs ENE along Forbes Ave, v runs NNW (+v = towards the Cathedral of Learning).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
Every number is a robust fit on the 2024 USGS 3DEP points (src/fit_planes.py, src/lidar_grid.py; see NOTES.md).

  M_Auditorium   Charity Randall Theatre: octagon u -635.9..-615.05 x v 9.4..30.5 (5.2 m 45-deg chamfers), cross-gable
                 copper roof: ridges 23.92 along u (at v 19.90) and along v (at u -625.48), slopes ~0.26 (valleys on the
                 diagonals, the "radiating" lines in the top-down imagery).
  M_NorthBlock   stage house / back block towards the Cathedral: u -635.75..-617.49, v (26)..41.75, polygonal north end,
                 gable ridge 20.77 along v at u -626.62 (slopes 0.267 W / 0.277 E, eaves 18.3), hipped (0.466) at the north.
  M_Shrine       the 12-sided Foster Shrine pavilion: centre (-646.47, 18.24), apothem 6.18, eaves 13.80, low
                 12-sided pyramid roof to 15.59.
  M_Link         the corridor from the shrine to the theatre: u -641.4..-635.5 x v 12.4..26.0, flat 7.05.
  M_Lobby*       the Forbes front (Fred Kelly lobby): body u -632.5..-616.2 x v 2.3..9.4 at 8.85, entrance bay
                 u -629.6..-619.3 to v 0.3 at 9.2, lower corner pieces 7.6 (SW) and 7.45 (SE).
  M_EastAnnex    small flat-roofed block on the theatre's east side (outside the OSM outline): u -614.9..-610.4 x
                 v 12.7..18.5, roof 8.0 (parapet 8.8 left to the facade pass).
  M_NorthPorch   low block at the north end (towards the Cathedral terrace): u -630.1..-624.7 x v 41.75..44.2, 8.2.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/stephen_foster_memorial"
REF = HERE / "ref.json"
SLUG_COLL = "STEPHEN_FOSTER_MEMORIAL"

TH = math.radians(14.0)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
# auditorium octagon + cross gable
AUD = dict(u0=-635.9, u1=-615.05, v0=9.4, v1=30.5, chS=3.6, chN=5.2)   # chamfer legs: south corners 3.6, north 5.2
# The 1 m DSM (max surface) reads ~0.16 m above the robust point fits on every roof, flat ones included (lobby +0.18,
# shrine +0.17, auditorium +0.18): point noise taken at its max. The model splits the difference: every roof is
# lifted LIFT over the point fit, so it stays within 0.1 m of both.
LIFT = 0.08
AUD_H, AUD_UC, AUD_VC = 23.915 + LIFT, -625.476, 19.902
AUD_K = dict(w=0.263, e=0.259, s=0.254, n=0.250)
# north block
NB_UC, NB_H, NB_KW, NB_KE = -626.617, 20.765 + LIFT, 0.267, 0.277
NB_EAVE, NB_HIP = 18.3 + LIFT, 0.466
NB_POLY = [(-635.75, 26.0), (-617.49, 26.0), (-617.49, 36.5), (-619.6, 39.5), (-623.8, 41.75),
           (-629.45, 41.75), (-633.65, 39.5), (-635.75, 36.5)]
# shrine
SH_C, SH_AP, SH_EAVE, SH_TOP = (-646.468, 18.235), 6.18, 13.80 + LIFT, 15.59 + LIFT
# lower parts
LINK = dict(u0=-641.4, u1=-635.5, v0=12.4, v1=26.0, top=7.05 + LIFT)
LOBBY = [  # name, u0, u1, v0, v1, top
    ("M_Lobby", -632.5, -619.3, 2.3, 9.4, 8.85 + LIFT),
    ("M_Lobby_E", -619.3, -616.2, 3.8, 9.4, 8.85 + LIFT),
    ("M_Lobby_SE", -619.3, -616.2, 1.4, 3.8, 7.45 + LIFT),
    ("M_LobbyEntrance", -629.6, -619.3, 0.3, 2.3, 9.2 + LIFT),
    ("M_Lobby_SW", -632.5, -629.6, 0.4, 2.3, 7.6 + LIFT),
]
# the annex roof is a 1 m-wide ring at 8.8 round a recessed 2 x 2.5 m centre at 8.0 (u -614.5..-612.5, v 14..16.5):
# the massing takes the ring; the facade pass may sink the centre
ANNEX = dict(u0=-615.3, u1=-610.4, v0=12.7, v1=18.5, top=8.8)
# small flat-topped element at the theatre's east door (22 points, flat 4.7-5.1, ground 1.2): stair head / canopy
EPORCH = dict(u0=-615.3, u1=-611.8, v0=24.0, v1=27.2, top=5.0)
PORCH = dict(u0=-630.1, u1=-624.7, v0=41.2, v1=44.2, top=8.2 + LIFT)

MATS = {
    "MAT_Limestone": (0.76, 0.72, 0.63, 1),     # shared name: Indiana limestone (same value as cathedral_of_learning)
    "MAT_CopperRoof": (0.36, 0.56, 0.50, 1),    # shared name: green patina copper
    "MAT_RoofMembrane": (0.30, 0.30, 0.30, 1),  # shared name: flat roofs
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(poly, buf=1.0):
    us = [p[0] for p in poly]
    vs = [p[1] for p in poly]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 24):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 24):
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


def prism(name, poly, z0, z1, planes=(), wall_mat="MAT_Limestone", roof_mat="MAT_CopperRoof"):
    """Convex polygon poly [(u, v), ...] (CCW) extruded z0..z1, cut by roof half-spaces z <= a + b*u + c*v."""
    PLAN[name] = [W(u, v) for u, v in poly]
    bm = bmesh.new()
    lo = [bm.verts.new((u, v, z0)) for u, v in poly]
    hi = [bm.verts.new((u, v, z1)) for u, v in poly]
    n = len(poly)
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    for a, b, c in planes:
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=Vector((0.0, 0.0, a)),
                                     plane_no=Vector((-b, -c, 1.0)), clear_outer=True)
        cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if cut:
            bmesh.ops.contextual_create(bm, geom=cut)
    return finish(name, bm, wall_mat, roof_mat)


def box(name, u0, u1, v0, v1, z0, z1, planes=(), **kw):
    return prism(name, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, planes, **kw)


def hip_plane(p, q, eave, slope, inside):
    """plane rising at `slope` from the eave line p-q (height eave) towards the point `inside`"""
    du, dv = q[0] - p[0], q[1] - p[1]
    L = math.hypot(du, dv)
    nu, nv = -dv / L, du / L
    if nu * (inside[0] - p[0]) + nv * (inside[1] - p[1]) < 0:
        nu, nv = -nu, -nv
    return (eave - slope * (nu * p[0] + nv * p[1]), slope * nu, slope * nv)


def union(a, b):
    """boolean-union object b into a (exact solver), delete b"""
    mod = a.modifiers.new("U", "BOOLEAN")
    mod.operation = "UNION"
    mod.solver = "EXACT"
    mod.object = b
    with bpy.context.temp_override(object=a, active_object=a, selected_objects=[a]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    me = b.data
    bpy.data.objects.remove(b, do_unlink=True)
    bpy.data.meshes.remove(me)
    # clean coplanar leftovers and re-assign roof/wall materials by normal
    bm = bmesh.new()
    bm.from_mesh(a.data)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    bm.to_mesh(a.data)
    bm.free()


# ------------------------------------------------------------------------------------------------ auditorium
A = AUD
cs, cn = A["chS"], A["chN"]
oct_poly = [(A["u0"] + cs, A["v0"]), (A["u1"] - cs, A["v0"]), (A["u1"], A["v0"] + cs), (A["u1"], A["v1"] - cn),
            (A["u1"] - cn, A["v1"]), (A["u0"] + cn, A["v1"]), (A["u0"], A["v1"] - cn), (A["u0"], A["v0"] + cs)]
g_aud = ground_min(oct_poly)
k = AUD_K
gable_v = [(AUD_H - k["w"] * AUD_UC, k["w"], 0.0), (AUD_H + k["e"] * AUD_UC, -k["e"], 0.0)]   # ridge along v
gable_u = [(AUD_H - k["s"] * AUD_VC, 0.0, k["s"]), (AUD_H + k["n"] * AUD_VC, 0.0, -k["n"])]   # ridge along u
aud = prism("M_Auditorium", oct_poly, g_aud, AUD_H + 1.0, gable_v)
aud_b = prism("M_Auditorium_B", oct_poly, g_aud + 0.3, AUD_H + 1.0, gable_u)
union(aud, aud_b)
del PLAN["M_Auditorium_B"]

# ------------------------------------------------------------------------------------------------ north block
inside = (NB_UC, 30.0)
nb_planes = [(NB_H - NB_KW * NB_UC, NB_KW, 0.0), (NB_H + NB_KE * NB_UC, -NB_KE, 0.0)]
for i in range(2, len(NB_POLY) - 1):          # the polygonal north end: hips over every north-facing edge
    nb_planes.append(hip_plane(NB_POLY[i], NB_POLY[i + 1], NB_EAVE, NB_HIP, inside))
prism("M_NorthBlock", NB_POLY, ground_min(NB_POLY), NB_H + 1.0, nb_planes)

# ------------------------------------------------------------------------------------------------ shrine
R = SH_AP / math.cos(math.radians(15))
sh_poly = [(SH_C[0] + R * math.cos(math.radians(15 + 30 * i)), SH_C[1] + R * math.sin(math.radians(15 + 30 * i)))
           for i in range(12)]
# built directly (12 bisects meeting in one apex leave the cap open): walls to the eaves, 12-sided pyramid to the apex
PLAN["M_Shrine"] = [W(u, v) for u, v in sh_poly]
g_sh = ground_min(sh_poly)
bm = bmesh.new()
lo = [bm.verts.new((u, v, g_sh)) for u, v in sh_poly]
ea = [bm.verts.new((u, v, SH_EAVE)) for u, v in sh_poly]
apex = bm.verts.new((SH_C[0], SH_C[1], SH_TOP))
bm.faces.new(list(reversed(lo)))
for i in range(12):
    j = (i + 1) % 12
    bm.faces.new((lo[i], lo[j], ea[j], ea[i]))
    bm.faces.new((ea[i], ea[j], apex))
finish("M_Shrine", bm, "MAT_Limestone", "MAT_CopperRoof")

# ------------------------------------------------------------------------------------------------ lower parts
L = LINK
box("M_Link", L["u0"], L["u1"], L["v0"], L["v1"], ground_min([(L["u0"], L["v0"]), (L["u1"], L["v1"])]), L["top"],
    roof_mat="MAT_RoofMembrane")
for name, u0, u1, v0, v1, top in LOBBY:
    box(name, u0, u1, v0, v1, ground_min([(u0, v0), (u1, v1)]), top)
X = ANNEX
box("M_EastAnnex", X["u0"], X["u1"], X["v0"], X["v1"], ground_min([(X["u0"], X["v0"]), (X["u1"], X["v1"])]), X["top"],
    roof_mat="MAT_RoofMembrane")
X = EPORCH
box("M_EastDoor", X["u0"], X["u1"], X["v0"], X["v1"], ground_min([(X["u0"], X["v0"]), (X["u1"], X["v1"])]), X["top"],
    roof_mat="MAT_RoofMembrane")
X = PORCH
box("M_NorthPorch", X["u0"], X["u1"], X["v0"], X["v1"], ground_min([(X["u0"], X["v0"]), (X["u1"], X["v1"])]), X["top"],
    roof_mat="MAT_RoofMembrane")

for o in coll.objects:
    o["cm_part"] = "massing"
(HERE / "src" / "_plan.json").write_text(json.dumps(PLAN))
tris = sum(len(p.vertices) - 2 for o in coll.objects for p in o.data.polygons)
print(f"MASSING {len(coll.objects)} objects, {tris} tris")
bpy.ops.wm.save_mainfile()
