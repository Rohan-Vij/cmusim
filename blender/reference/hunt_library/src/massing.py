"""Hunt Library massing (PASS 1). Re-runnable; run headless:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hunt_library.blend \
        --python blender/reference/hunt_library/src/massing.py

Rebuilds HUNT_LIBRARY > HUNT_LIBRARY_MASSING from the numbers below and saves the .blend.

Plan numbers are in a grid frame G: u along TH = -15.5 deg (ESE, the long axis along Frew St, parallel to the
OSM edges of way/27574204), v = 90 deg further (NNE, toward the CFA lawn / the Mall):
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH        (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)

Every number is from the 2024 USGS lidar (REF points; src/lidar_probe.py prof/edges/box/hist with TH=-15.5 and the
wall-return histograms in ../NOTES.md). The OSM outline (u 229.65..288.94, v -393.05..-359.45) sits ~0.6 m west and
~0.9 m north of the lidar cornice (u 230.2..289.85, v -394.0..-359.9).

Building (Hunt Library, 1960-61, Laurie & Green; aluminium-and-glass box given by Roy A. Hunt of Alcoa):
  * M_Core         - the four-storey library block, glass line (inner face of the aluminium fins), flat roof deck 38.0.
  * M_Cornice*     - the ~2 m wide aluminium cornice ring that caps the fins: outer edge = fin faces, top 40.0,
                     standing 2 m above the deck as the parapet (inner edge 1.0-1.5 m inside the glass line).
  * M_Penthouse    - the set-back fifth floor (Hunt Institute for Botanical Documentation), walls 37.8 -> 42.45.
                     Export pass (review defect 2): walls moved in to the lidar wall line; the old outline
                     (u 233.95/286.1, v -388.9/-365.0) is the outer edge of a slatted sunshade ring at 41.95-42.10
                     (facades.py ROOF_Penthouse_Sunshade).
  * M_PenthouseRoof- its low equal-pitch hip roof (standing-seam metal), eave 42.45, ridge 44.17 along v -377.05.
  * M_RidgeVent    - small ridge ventilator / hatch on the ridge (lidar 44.8-44.9).
  * M_Canopy       - flat entrance canopy on the north (CFA lawn) side, top 26.0.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/hunt_library/ref.json"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL, MCOLL = "HUNT_LIBRARY", "HUNT_LIBRARY_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


# --- outer cornice edge (= outer faces of the fins): roof returns z>39.5 start at u 230.2 / end 289.85,
#     v -394.0 (S, first 39.9 row at -393.9) / -359.9 (N, last 40.1 row)
OU0, OU1, OV0, OV1 = 230.2, 289.85, -394.0, -359.9
# --- glass line (dense wall returns z 24-37): W 230.3-231.1 -> 231.0, E 288.8-289.3 -> 288.95,
#     S -393.2..-392.7 -> -392.9, N -361.3..-360.8 -> -361.05
GU0, GU1, GV0, GV1 = 231.0, 288.95, -392.9, -361.05
# --- parapet inner edge (40.0 -> 38.0 step): W 232.0, E 288.0, S -392.0, N -361.5
PU0, PU1, PV0, PV1 = 232.0, 288.0, -392.0, -361.5
Z_DECK = 38.0          # roof deck: 37.97-38.01 medians in all four trough strips
Z_PARAPET = 40.0       # cornice top 39.98-40.05
Z_CORNICE_BOT = 37.8   # underside of the cornice band, 0.2 below the deck so ring and core overlap (facade pass: confirm
                       # the band depth from street view; the fins run up to it)

# --- penthouse (Hunt Institute): walls at the lidar wall line u 235.3 / 284.3, v -387.2 / -366.9 (review defect 2:
#     the hip plane, slope 0.168, starts there at ~42.45; outside it a flat 42.0-42.1 band whose p10 is the deck =
#     a partly open slatted sunshade out to the old outline u 233.95 / 286.1, v -388.9 / -365.0)
HU0, HU1, HV0, HV1 = 235.3, 284.3, -387.2, -366.9
Z_EAVE = 42.45         # hip planes at the wall line
Z_RIDGE = 44.17        # plane intersection 44.19, ridge plateau medians 44.0-44.17
V_RIDGE = -377.05      # mid-depth of the new rectangle
# equal-pitch hip: ridge ends half the depth (10.15 m) in from each end -> u 245.45 / 274.15
VENT = (258.3, 261.3, -377.3, -376.55, 44.85)   # ridge returns 44.7-44.94

# --- north entrance canopy: returns z 25.6-26.4 at u 248.3..254.55, v -360.3..-349.0, top 26.0 (25.95-26.0)
CANOPY = (248.3, 254.55, GV1, -349.0, 25.5, 26.0)

MATS = {
    "MAT_AluminiumPanel": (0.86, 0.87, 0.88, 1),  # natural aluminium, near-white in Street View (same as facades.py)
    "MAT_RoofMetal": (0.72, 0.66, 0.57, 1),       # penthouse hip roof: pale beige-grey standing seam (aerials)
    "MAT_RoofMembrane": (0.62, 0.61, 0.58, 1),    # flat roof deck
    "MAT_Concrete": (0.70, 0.69, 0.66, 1),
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
        bsdf.inputs["Roughness"].default_value = 0.85 if "Alumin" not in n else 0.35
        bsdf.inputs["Metallic"].default_value = 0.2 if "Alumin" in n else 0.0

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


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_AluminiumPanel", roof="MAT_RoofMembrane"):
    return hull(name, [(u, v, z) for u in (u0, u1) for v in (v0, v1) for z in (z0, z1)], wall, roof)


Z0 = ground_min_uv(OU0, OU1, OV0, OV1) - 1.0     # footing below the lowest grade (west end, 21.6)

# ---- library block to the roof deck (glass line) ----
box("M_Core", GU0, GU1, GV0, GV1, Z0, Z_DECK)

# ---- cornice / parapet ring (four closed boxes; N and S run full length, W and E between them) ----
box("M_CorniceS", OU0, OU1, OV0, PV0, Z_CORNICE_BOT, Z_PARAPET, roof="MAT_AluminiumPanel")
box("M_CorniceN", OU0, OU1, PV1, OV1, Z_CORNICE_BOT, Z_PARAPET, roof="MAT_AluminiumPanel")
box("M_CorniceW", OU0, PU0, PV0, PV1, Z_CORNICE_BOT, Z_PARAPET, roof="MAT_AluminiumPanel")
box("M_CorniceE", PU1, OU1, PV0, PV1, Z_CORNICE_BOT, Z_PARAPET, roof="MAT_AluminiumPanel")

# ---- penthouse + hip roof ----
box("M_Penthouse", HU0, HU1, HV0, HV1, Z_DECK - 0.2, Z_EAVE, roof="MAT_RoofMetal")
half = (HV1 - HV0) / 2
pts = [(u, v, Z_EAVE) for u in (HU0, HU1) for v in (HV0, HV1)]
pts += [(HU0 + half, V_RIDGE, Z_RIDGE), (HU1 - half, V_RIDGE, Z_RIDGE)]
pts += [(u, v, Z_EAVE - 0.3) for u in (HU0, HU1) for v in (HV0, HV1)]   # thin closed slab under the planes
hull("M_PenthouseRoof", pts, "MAT_RoofMetal", "MAT_RoofMetal")
a = VENT
box("M_RidgeVent", a[0], a[1], a[2], a[3], Z_RIDGE - 0.3, a[4], "MAT_RoofMetal", "MAT_RoofMetal")

# ---- north entrance canopy ----
a = CANOPY
box("M_Canopy", a[0], a[1], a[2], a[3], a[4], a[5], "MAT_AluminiumPanel", "MAT_RoofMembrane")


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
