"""Bellefield Hall (University of Pittsburgh, 315 S Bellefield Ave), massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bellefield_hall.blend \
        --python blender/reference/bellefield_hall/src/massing.py

Rebuilds BELLEFIELD_HALL > BELLEFIELD_HALL_MASSING and saves the .blend.  Not a CMU building (cmu:false).
OSM way/154108395.  Benno Janssen, 1924-26, built as the YM&WHA: Flemish-bond brick palazzo, high basement,
1.2 m eaves, red clay-tile hipped roof ring ("high attic") round a flat inner roof.

Plan frame TH = 5.7 deg (CCW from east): u runs E along Filmore St (south front), v runs N
(+v = towards Winthrop St / Mellon Institute).  S Bellefield Ave (west front) is skewed: the west wall runs
u = -0.2318 v + const (13 deg off the v axis).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH
Every number is a robust fit on the 2024 USGS 3DEP points (src/fit_edges.py, src/fit_planes.py, src/grid2.py).

  M_Base      brick body to the eave soffit (21.4): wall line S v 66.35, N v 109.95, E u -418.4,
              W u = -0.2318 v - 458.18; the inner court (gym/auditorium roof, 19.95) is cut out of its top.
  M_Roof      hipped tile ring on the eave line (1.2 m overhang all round: S v 65.15, N v 111.15, E u -417.2,
              W u = -0.2318 v - 459.42): outer slopes 0.514 (27 deg) from 21.84, inner slopes 0.52 down to the
              inner flats, ridge cap 25.28 (5.4 m wide flat top on the east wing), gutter band 22.10;
              + east inner flat 23.89 (u -443.6..-434.6 x v 76.7..99.2) + west inner strip 22.66.
  M_Penthouse stair/elevator head on the south wing, top 28.42.  M_Chimney* stacks.  M_CourtUnit* units.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/bellefield_hall"
REF = HERE / "ref.json"
SLUG_COLL = "BELLEFIELD_HALL"

TH = math.radians(5.7)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
LIFT = 0.04                       # DSM (max surface) reads ~0.05 above the point medians on every flat roof
WK = 0.2318                       # west wall slope du/dv
WN = math.hypot(1.0, WK)


def west(c):
    """u on the west line u = -WK v + c, as a function of v"""
    return lambda v: -WK * v + c


W_WALL, W_EAVE, W_FIT = west(-458.18), west(-459.42), west(-458.80)
S_WALL, N_WALL, E_WALL = 66.35, 109.95, -418.4
S_EAVE, N_EAVE, E_EAVE = 65.15, 111.15, -417.2
SOFFIT = 21.4                     # underside of the 1.2 m eave (cornice left to the facade pass)
GUTTER = 22.10 + LIFT             # flat band along the eave edge (points 22.05-22.12)
CAP = 25.28 + LIFT                # ridge level (points 25.18-25.32, DSM 25.30)
COURT = dict(u0=-465.7, u1=-443.6, v0=77.9, v1=97.9, top=19.95 + LIFT)
EFLAT = dict(u0=-443.6, u1=-434.6, v0=76.7, v1=99.3, top=23.85 + LIFT)
WSTRIP = dict(u0=-472.5, u1=-465.7, v0=77.9, v1=99.2, top=22.62 + LIFT)


def lin(z0, k, nu, nv, off):
    """plane z = z0 + k * (nu u + nv v + off) -> (a, b, c) of z = a + b u + c v"""
    return (z0 + k * off + LIFT, k * nu, k * nv)


# outer slopes rise inward from the eave lines, inner slopes rise outward from the inner flats
OUTER = [
    lin(21.831, 0.5140, 0.0, 1.0, -S_EAVE),                       # S: d = v - 65.15
    lin(21.845, 0.5152, 0.0, -1.0, N_EAVE),                       # N: d = 111.15 - v
    lin(21.874, 0.5114, -1.0, 0.0, E_EAVE),                       # E: d = -417.2 - u
    lin(21.777, 0.5178, 1.0 / WN, WK / WN, 459.42 / WN),          # W: d = perp. distance in from the west eave
]
INNER = [
    lin(22.152, 0.5192, 0.0, -1.0, 77.9),                         # S wing, from the court edge v 77.9
    lin(21.878, 0.5185, 0.0, 1.0, -97.9),                         # N wing, from v 97.9
    lin(22.518, 0.5197, 1.0, 0.0, 434.6),                         # E wing, from the east flat's edge u -434.6
    lin(28.535, -0.5253, 1.0 / WN, WK / WN, 458.80 / WN),         # W wing, parallel to its (skewed) ridge
]

# roof objects: name, u0, u1, v0, v1, top (from 2D clusters of points above the roof, src/grid2.py)
TOPS = [
    ("M_Penthouse", -442.2, -438.8, 69.6, 73.9, 28.42),
    ("M_Chimney_SE", -447.4, -446.2, 73.0, 75.0, 28.5),     # one lone return at 29.80 above it: pipe/antenna, left out
    ("M_Chimney_SE2", -445.4, -443.3, 74.6, 75.6, 27.7),
    ("M_Chimney_E1", -429.0, -426.5, 72.0, 74.0, 26.8),
    ("M_Chimney_E2", -425.5, -424.0, 72.0, 73.5, 26.4),
    ("M_Chimney_NE", -427.5, -425.5, 98.5, 100.5, 26.5),
    # NW: two stacks (review fix; the old single 4.3 x 3.6 box stood 1 m over the tile slope at u -470, v 104.2)
    ("M_Chimney_NW", -473.6, -471.6, 102.4, 104.4, 26.2),
    ("M_Chimney_NW2", -471.5, -469.7, 100.8, 102.5, 26.0),
    ("M_Stack_W1", -466.3, -464.6, 82.0, 84.0, 24.2),
    ("M_Stack_W2", -466.3, -464.6, 92.0, 94.0, 24.25),
    ("M_Vent_E", -428.0, -426.5, 92.5, 93.5, 26.42),
    ("M_Unit_EFlat_S", -436.1, -435.0, 77.2, 79.1, 24.6),
    ("M_Unit_EFlat_N", -436.1, -434.7, 95.3, 97.1, 24.62),
    # review fixes (0.25 m point grids, src/grid2.py): units on the W inner strip near the NW inner corner
    ("M_Unit_WStrip_N", -469.4, -467.75, 97.9, 99.0, 23.88),
    ("M_Unit_WStrip_S", -468.4, -467.3, 91.2, 92.6, 23.4),
]
# the E valley's flat gutter: points 22.8-23.1 over u -434.5..-433.9 (the E inner plane alone gives 22.6-22.8)
GUTTERS = [("M_Gutter_EValley", -434.6, -433.95, 78.5, 98.5, 22.95)]
COURT_UNITS = [
    ("M_CourtUnit_SW", -465.7, -461.3, 77.9, 80.6, 21.4),
    ("M_CourtUnit_E1", -446.2, -443.6, 78.9, 81.8, 21.15),
    ("M_CourtUnit_E2", -446.4, -443.6, 83.0, 86.0, 21.2),
    ("M_CourtUnit_E3", -447.0, -443.6, 93.6, 95.9, 21.25),
]

MATS = {
    "MAT_BrickRed": (0.36, 0.14, 0.10, 1),          # shared name: dark red-brown Flemish-bond brick
    "MAT_RoofTileRed": (0.50, 0.24, 0.17, 1),       # shared name: red clay tile
    "MAT_RoofMembraneDark": (0.35, 0.35, 0.36, 1),  # shared name: flat inner roofs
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


def assign(bm):
    """0 brick walls, 1 tile slopes, 2 flat roofs (and undersides stay brick)"""
    for f in bm.faces:
        nz = f.normal.z
        f.material_index = 2 if nz > 0.98 else (1 if nz > 0.3 else 0)


def finish(name, bm):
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
    assign(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for n in MATS:
        me.materials.append(bpy.data.materials[n])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def prism(name, poly, z0, z1, below=(), above=()):
    """Convex polygon poly [(u, v), ...] (CCW) extruded z0..z1, kept below the planes `below` and above the planes
    `above` (each plane z = a + b*u + c*v)."""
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
    for planes, keep_below in ((below, True), (above, False)):
        for a, b, c in planes:
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=Vector((0.0, 0.0, a)),
                                         plane_no=Vector((-b, -c, 1.0)), clear_outer=keep_below,
                                         clear_inner=not keep_below)
            cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if cut:
                bmesh.ops.contextual_create(bm, geom=cut)
    return finish(name, bm)


def box(name, u0, u1, v0, v1, z0, z1):
    return prism(name, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1)


def boolean(a, b, op):
    """apply boolean `op` ('UNION' / 'DIFFERENCE') of object b on a (exact solver), delete b, tidy a"""
    mod = a.modifiers.new("B", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = b
    with bpy.context.temp_override(object=a, active_object=a, selected_objects=[a]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    me = b.data
    bpy.data.objects.remove(b, do_unlink=True)
    bpy.data.meshes.remove(me)
    bm = bmesh.new()
    bm.from_mesh(a.data)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    assign(bm)
    bm.to_mesh(a.data)
    bm.free()


def quad(west_fn, s, n, e):
    """CCW polygon between the west line, v = s, v = n and u = e"""
    return [(west_fn(s), s), (e, s), (e, n), (west_fn(n), n)]


def court_cutter(name, z1=40.0):
    c = COURT
    return box(name, c["u0"], c["u1"], c["v0"], c["v1"], c["top"], z1)


# ------------------------------------------------------------------------------------------------ body
wall_poly = quad(W_WALL, S_WALL, N_WALL, E_WALL)
g = ground_min(wall_poly)
base = prism("M_Base", wall_poly, g, SOFFIT)
boolean(base, court_cutter("_court_a"), "DIFFERENCE")

# ------------------------------------------------------------------------------------------------ roof ring
eave_poly = quad(W_EAVE, S_EAVE, N_EAVE, E_EAVE)
roof = prism("M_Roof", eave_poly, SOFFIT, CAP, below=OUTER)
boolean(roof, prism("_gutter", eave_poly, SOFFIT, GUTTER), "UNION")
# inner slopes: everything above all four inner planes (a convex region over the middle) goes
big = [(E_EAVE - 70, S_EAVE - 5), (E_EAVE + 5, S_EAVE - 5), (E_EAVE + 5, N_EAVE + 5), (E_EAVE - 70, N_EAVE + 5)]
boolean(roof, prism("_inner", big, SOFFIT - 5.0, 40.0, above=INNER), "DIFFERENCE")
boolean(roof, court_cutter("_court_b"), "DIFFERENCE")
f = EFLAT
boolean(roof, box("_eflat", f["u0"], f["u1"], f["v0"], f["v1"], SOFFIT, f["top"]), "UNION")
f = WSTRIP
boolean(roof, box("_wstrip", f["u0"], f["u1"], f["v0"], f["v1"], SOFFIT, f["top"]), "UNION")
for k in [k for k in PLAN if k.startswith("_")]:
    del PLAN[k]

# ------------------------------------------------------------------------------------------------ roof objects
for name, u0, u1, v0, v1, top in TOPS:
    box(name, u0, u1, v0, v1, 22.0, top + LIFT)
for name, u0, u1, v0, v1, top in COURT_UNITS:
    box(name, u0, u1, v0, v1, COURT["top"] - 0.3, top + LIFT)
for name, u0, u1, v0, v1, top in GUTTERS:
    box(name, u0, u1, v0, v1, 22.0, top + LIFT)

# court roof: rust-brown coating in the Google top-down and obliques (review): the court top on the tile red
bm = bmesh.new()
bm.from_mesh(base.data)
for f in bm.faces:
    if f.normal.z > 0.98 and f.calc_center_median().z < SOFFIT - 0.5:
        f.material_index = 1
bm.to_mesh(base.data)
bm.free()

# box-projected UVs (1 unit = 1 m) on every massing mesh
for o in coll.objects:
    me = o.data
    uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)

for o in coll.objects:
    o["cm_part"] = "massing"
(HERE / "src" / "_plan.json").write_text(json.dumps(PLAN))
tris = sum(len(p.vertices) - 2 for o in coll.objects for p in o.data.polygons)
print(f"MASSING {len(coll.objects)} objects, {tris} tris")
bpy.ops.wm.save_mainfile()
