"""Music Building (University of Pittsburgh, 4337 Fifth Ave at N. Bellefield Ave), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/pitt_music_building.blend \
        --python blender/reference/pitt_music_building/src/massing.py

Rebuilds PITT_MUSIC_BUILDING > PITT_MUSIC_BUILDING_MASSING and saves the .blend. Not a CMU building (cmu:false).
OSM way/154464647. 1884 Richardsonian Romanesque sandstone house (Longfellow, Alden & Harlow, built for the Holland
family) with steep slate roofs, plus a tall one-storey flat-roofed addition (1920s, stone-faced to match) on its SW
side that runs the full depth of the lot.

Plan frame TH = 43.8 deg (CCW from east): u runs NE along the Fifth Ave front towards Bellefield Ave, v runs NW
(+v = away from Fifth Ave, towards the parking lot / Ruskin Hall).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
Every number is a robust fit on the 2024 USGS 3DEP points (src/fit_planes.py, src/lidar_grid.py; see NOTES.md).

  M_Addition    flat roof 17.38 (parapet edge 17.6-17.7 left to the facade pass), L-shaped round the house:
                u -304.75..-287.3 at the Fifth front (v 514.4..518.2), u ..-289.4 along the house, u ..-288.2 behind
                it, NW wall v 545.45; the stair/elevator box u -299.9..-295.0 runs on to v 548.5 at the same height.
  M_House       u -289.5..-275.7 x v 518.2..538.1. Main slate roof: ridge 26.99 along v at u -282.34 (v 524.9..531.4),
                slopes 1.18 W / 1.12 E, hipped 1.248 to the SE (Fifth) and 1.105 to the NW.
  M_FrontGable  the Fifth Ave gable: ridge 24.22 along v at u -279.99, slopes 1.075 W / 1.054 E, u -284.4..-275.7.
  M_SWGable     cross gable towards the addition: ridge 24.16 along u at v 526.03, slopes 1.0 / 1.04.
  M_NEDormer    wall gable on the Bellefield side between two chimneys: ridge 25.0 along u at v 527.35, v 524.6..530.3.
  M_NWBlock     flat-topped back block (23.25, u -289.5..-285.0, v 534.1..) with a steep mansard drop to the NW eave
                (19.3 at v 538.1).
  M_FrontDormer two-window dormer left of the Fifth gable: ridge 22.37 along v at u -285.80.
  M_NEDormerS/N the small dormers at the two ends of the Bellefield slope (ridge 22.26 at v 520.9; sloped top ~22).
  M_Wing*       the low back wing (kitchen ell): shed 15.58 -> 14.12 (W), 16.55 bump, 15.6 (E), low corner shed
                15.9 -> 13.0.
  M_Chimney*    seven stone stacks (tops 23.3 .. 27.3).
  M_FrontWall   the low stone wall / stoop cheek on the Fifth front, top 11.78 (u -287.6..-280.1, v 514.4..515.5).
  (BACK_PORCH)  plan of the fire-stair landing on the parking-lot side, u -291.2..-288.2 x v 545.45..546.9, top 14.0
                (built as open steelwork in facades.py, not a massing volume).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/pitt_music_building"
REF = HERE / "ref.json"
SLUG_COLL = "PITT_MUSIC_BUILDING"

TH = math.radians(43.8)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
# The DSM (1 m max surface) reads the addition roof at 17.3-17.4 where the robust point median is 17.33.
FLAT_LIFT = 0.05
ADD_TOP = 17.33 + FLAT_LIFT
ADD_POLY = [(-304.75, 514.4), (-287.3, 514.4), (-287.3, 518.2), (-289.4, 518.2), (-289.4, 538.1), (-287.95, 538.1),
            (-287.95, 545.45), (-295.0, 545.45), (-295.0, 548.5), (-299.9, 548.5), (-299.9, 545.45), (-304.75, 545.45)]

HOUSE = dict(u0=-289.5, u1=-275.7, v0=518.2, v1=538.1)
MAIN = dict(h=26.99, uc=-282.34, kw=1.18, ke=1.12)
HIP_SE = (-628.226, 0.0, 1.248)     # z <= a + b u + c v
HIP_NW = (614.238, 0.0, -1.105)
# pieces unioned into the house stand OUT proud of the walls they share (coplanar faces break the exact boolean)
OUT = 0.02
FRONT = dict(u0=-284.4, u1=-275.7 + OUT, v0=518.2 - OUT, v1=524.0, h=24.22, uc=-279.99, kw=1.075, ke=1.054)
SWG = dict(u0=-289.5 - OUT, u1=-282.4, v0=520.8, v1=531.2, h=24.16, vc=526.03, ks=0.997, kn=1.041)
NED = dict(u0=-280.5, u1=-275.7 + OUT, v0=524.6, v1=530.3, h=25.0, vc=527.35, ks=1.25, kn=1.2)
# east of u -285 the back is the plain NW hip (points 21.6-22.8 there match it)
NWB = dict(u0=-289.5 - OUT, u1=-285.0, v0=534.1, v1=538.1 + OUT, top=23.25, mansard_v=537.3, mansard_k=5.0)
WING_W = dict(u0=-287.95, u1=-283.2, v0=538.1, v1=545.6, plane=(121.615 + 0.05, 0.0, -0.197))
WING_BUMP = dict(u0=-283.2, u1=-282.0, v0=538.1, v1=541.7, top=16.55)
WING_E = dict(u0=-282.0, u1=-275.7, v0=538.1, v1=541.7, top=15.6)
# low back corner: shed falling from 15.9 (v 542) to 13.0 (v 545.6)
WING_LOW = dict(u0=-283.2, u1=-280.2, v0=541.7, v1=545.6, plane=(15.9 + 0.8 * 542.0, 0.0, -0.8))
CHIMNEYS = [  # name, u0, u1, v0, v1, top (90th percentile of the stack's points)
    ("M_Chimney_SW", -286.9, -285.1, 527.9, 528.9, 27.27),
    ("M_Chimney_SE", -288.9, -287.85, 520.4, 522.1, 25.08),
    ("M_Chimney_NE_S", -276.8, -275.7, 522.9, 524.6, 25.06),
    ("M_Chimney_NE_N", -276.9, -275.7, 530.2, 531.9, 24.99),
    ("M_Chimney_NW_W", -286.1, -284.9, 537.7, 538.7, 26.58),
    ("M_Chimney_NW_Mid", -282.5, -281.6, 536.9, 537.9, 24.98),
    ("M_Chimney_Wing", -279.5, -278.4, 540.0, 541.5, 23.31),
]
# stack bases: 18.0 is buried in the house roof; the two stacks over the low back wing start just under its roof
# (review fix: M_Chimney_Wing stands wholly over M_Wing_E at 15.6, the rear of M_Chimney_NW_W over M_Wing_W at 15.56)
CHIMNEY_Z0 = {"M_Chimney_Wing": 15.4, "M_Chimney_NW_W": 15.35}
# points: median 11.83, p10 11.66 over DEM ~9.8-9.9; 11.78 keeps it under the 2 m model-cover line like the lidar
FRONT_WALL = dict(u0=-287.6, u1=-280.1, v0=514.4, v1=515.5, top=11.78)
# back (parking-lot) entrance canopy NW of the addition/wing corner: 16 points 13.7-14.1 (one 14.7)
# small dormers (Street View: two-window dormer left of the Fifth gable; one dormer at each end of the Bellefield slope)
FDORM = dict(u0=-287.35, u1=-284.4, v0=518.2 - OUT, v1=521.8, h=22.37, uc=-285.80, kw=1.236, ke=1.205)
NEDS = dict(u0=-279.0, u1=-275.7 + OUT, v0=519.4, v1=522.4, h=22.26, vc=520.9, ks=0.63, kn=0.64)
NEDN = dict(u0=-279.5, u1=-275.7 + OUT, v0=531.9, v1=537.6, plane=(-35.115, -0.639, -0.226))
BACK_PORCH = dict(u0=-291.2, u1=-288.2, v0=545.45, v1=546.9, top=14.0)

MATS = {
    "MAT_Sandstone": (0.62, 0.58, 0.50, 1),         # shared name/value (Mellon Institute, Music Hall lanes)
    "MAT_Slate": (0.33, 0.35, 0.37, 1),             # shared name/value: grey slate pitched roofs
    "MAT_RoofMembraneDark": (0.17, 0.17, 0.18, 1),  # shared name/value: the addition's black flat roof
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
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="EAR_CLIP")
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob["cm_part"] = "massing"
    return ob


def prism(name, poly, z0, z1, planes=(), wall_mat="MAT_Sandstone", roof_mat="MAT_Slate"):
    """Polygon poly [(u, v), ...] (CCW) extruded z0..z1, cut by roof half-spaces z <= a + b*u + c*v
    (planes only on convex polygons)."""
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


def box(name, d, z0=None, top=None, planes=(), **kw):
    poly = [(d["u0"], d["v0"]), (d["u1"], d["v0"]), (d["u1"], d["v1"]), (d["u0"], d["v1"])]
    if z0 is None:
        z0 = ground_min(poly)
    if top is None:
        top = d.get("top", 40.0)
    return prism(name, poly, z0, top, planes, **kw)


def gable_u(h, uc, kw, ke):
    """ridge along v at u = uc"""
    return [(h - kw * uc, kw, 0.0), (h + ke * uc, -ke, 0.0)]


def gable_v(h, vc, ks, kn):
    """ridge along u at v = vc"""
    return [(h - ks * vc, 0.0, ks), (h + kn * vc, 0.0, -kn)]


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
    PLAN.pop(b_name_cache.pop(), None)
    bm = bmesh.new()
    bm.from_mesh(a.data)
    # no dissolve_limit here: on the coplanar wall faces it leaves T-junctions (non-manifold edges)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    bm.to_mesh(a.data)
    bm.free()


b_name_cache = []


def merge(a, b):
    b_name_cache.append(b.name)
    union(a, b)


# ------------------------------------------------------------------------------------------------ addition
prism("M_Addition", ADD_POLY, ground_min(ADD_POLY), ADD_TOP, roof_mat="MAT_RoofMembraneDark")

# ------------------------------------------------------------------------------------------------ house
g_house = ground_min([(HOUSE["u0"], HOUSE["v0"]), (HOUSE["u1"], HOUSE["v1"])])
house = box("M_House", HOUSE, g_house, MAIN["h"] + 1.0,
            gable_u(MAIN["h"], MAIN["uc"], MAIN["kw"], MAIN["ke"]) + [HIP_SE, HIP_NW])
F = FRONT
merge(house, box("M_FrontGable", F, g_house + 0.3, F["h"] + 1.0, gable_u(F["h"], F["uc"], F["kw"], F["ke"])))
G = SWG
merge(house, box("M_SWGable", G, g_house + 0.3, G["h"] + 1.0, gable_v(G["h"], G["vc"], G["ks"], G["kn"])))
D = NED
merge(house, box("M_NEDormer", D, g_house + 0.3, D["h"] + 1.0, gable_v(D["h"], D["vc"], D["ks"], D["kn"])))
F = FDORM
merge(house, box("M_FrontDormer", F, g_house + 0.3, F["h"] + 1.0, gable_u(F["h"], F["uc"], F["kw"], F["ke"])))
D = NEDS
merge(house, box("M_NEDormerS", D, g_house + 0.3, D["h"] + 1.0, gable_v(D["h"], D["vc"], D["ks"], D["kn"])))
D = NEDN
merge(house, box("M_NEDormerN", D, g_house + 0.3, 24.0, [D["plane"]]))
B = NWB
merge(house, box("M_NWBlock", B, g_house + 0.3, B["top"],
                 [(B["top"] + B["mansard_k"] * B["mansard_v"], 0.0, -B["mansard_k"])]))

# ------------------------------------------------------------------------------------------------ back wing
box("M_Wing_W", WING_W, planes=[WING_W["plane"]], top=17.0, roof_mat="MAT_RoofMembraneDark")
box("M_Wing_Bump", WING_BUMP, roof_mat="MAT_RoofMembraneDark")
box("M_Wing_E", WING_E, roof_mat="MAT_RoofMembraneDark")
box("M_Wing_Low", WING_LOW, planes=[WING_LOW["plane"]], top=16.5, roof_mat="MAT_RoofMembraneDark")

# ------------------------------------------------------------------------------------------------ chimneys, front wall
for name, u0, u1, v0, v1, top in CHIMNEYS:
    box(name, dict(u0=u0, u1=u1, v0=v0, v1=v1), z0=CHIMNEY_Z0.get(name, 18.0), top=top, roof_mat="MAT_Sandstone")
box("M_FrontWall", FRONT_WALL, roof_mat="MAT_Sandstone")
# M_BackPorch is not a solid volume: the 13.7-14.1 lidar block is the upper landing of an exterior steel fire stair
# (review, rear Street View). facades.py builds it as an open deck on posts (BACK_PORCH gives its plan and top).

(HERE / "src" / "_plan.json").write_text(json.dumps(PLAN))
tris = sum(len(p.vertices) - 2 for o in coll.objects for p in o.data.polygons)
print(f"MASSING {len(coll.objects)} objects, {tris} tris")
bpy.ops.wm.save_mainfile()
