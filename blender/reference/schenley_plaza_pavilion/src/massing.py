# Schenley Plaza Pavilion ("the Tent", OSM way/839133827) massing for CMU Sim.
# Re-runnable; rebuilds SCHENLEY_PLAZA_PAVILION > SCHENLEY_PLAZA_PAVILION_MASSING, runs the lidar check and saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/schenley_plaza_pavilion.blend \
#       --python blender/reference/schenley_plaza_pavilion/src/massing.py
# The structure is an open-sided tensile fabric tent (single peaked membrane on a central mast, perimeter aluminium
# poles with tie-back curtains, scalloped valance), not an enclosed building: Google 3D obliques (8 headings + top-down)
# and Street View inside the tent (Dec 2018). Every number below comes from the USGS 3DEP 2024 lidar in ref.json:
#   src/hgrid.py / src/grid.py (max / min z rasters), src/eave*.py + src/ray.py (edge per bearing),
#   src/outline.py (final eave outline + membrane profile, writes src/_outline.json); see NOTES.md.
# Frame: world X east, Y north, Z = NAVD88 - 272 m. Ground (DEM) 0.03-0.19, median 0.14.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "schenley_plaza_pavilion", "SCHENLEY_PLAZA_PAVILION", "SCHENLEY_PLAZA_PAVILION_MASSING"

# ---------------- measured (lidar) ----------------
# Apex A: centre of the crown ring (returns r < 1.2 m reach 13.35-13.66; the 3x3 cells round it are the only > 13 m
# returns). The peak sits ~1.8 m E and ~1.1 m S of the eave outline's middle (Google top-down agrees: peak right of
# and below the centre), so the membrane is lofted from A to the eave, not from a circle centre.
A = (-591.60, -279.70)
Z_GROUND = 0.14
Z_CROWN_TOP = 13.65          # crown cap top (p95 13.58, max 13.66)
R_CROWN = 0.75               # crown ring radius (returns fall below 13 m beyond r ~1.0)

# Eave outline: radius from A per bearing (deg clockwise from north), 7.5 deg steps (src/outline.py, median-5
# filtered). Tree-free bearings: p97 radius of canopy returns z 3.0-4.4. Bearings 125-255 (under tree crowns S/SW/SE):
# ray-marched on the min-z raster. The plan is an irregular oval ~23.6 m (NW-SE) x ~20 m, longest toward the NW.
BEARINGS = [i * 7.5 for i in range(48)]
R_EAVE = [11.93, 11.32, 10.92, 10.81, 10.26, 10.04, 9.94, 9.41, 9.20, 9.09, 8.91, 8.91, 8.91, 9.03, 9.12, 9.22,
          9.24, 10.35, 10.35, 10.35, 9.95, 9.75, 9.75, 9.45, 9.45, 9.45, 10.65, 10.65, 10.65, 10.65, 10.85, 10.85,
          10.85, 10.85, 11.05, 11.31, 11.85, 12.67, 12.86, 13.15, 13.64, 13.70, 13.70, 13.70, 13.50, 13.50, 12.97, 12.46]

# Membrane profile z(s), s = |p - A| / R_EAVE(bearing): median z of tree-free returns per s bin (src/outline.py).
# Concave tent curve: steep near the mast, flattening into the eave at ~3.77 (eave returns p50 3.76-3.94 on all sides).
PROFILE = [(0.06, 13.05), (0.075, 12.78), (0.125, 11.59), (0.175, 10.64), (0.225, 9.93), (0.275, 9.26),
           (0.325, 8.62), (0.375, 8.11), (0.425, 7.58), (0.475, 7.12), (0.525, 6.69), (0.575, 6.29), (0.625, 5.92),
           (0.675, 5.58), (0.725, 5.24), (0.775, 4.88), (0.825, 4.56), (0.875, 4.24), (0.925, 3.98), (0.975, 3.77),
           (1.0, 3.72)]
RINGS_S = [0.06, 0.1, 0.15, 0.2, 0.275, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.925, 1.0]
MEMBRANE_T = 0.25            # membrane solid thickness (vertical); the real fabric is a single skin
Z_VALANCE_BOT = 3.05         # valance hem (Street View: ~0.7 m deep band at the eave; lidar sees no returns below)
VALANCE_T = 0.10

# Perimeter poles: 16 (Street View count, approx.), on every 3rd outline vertex, from the ground to the valance hem.
N_POLES, POLE_R = 16, 0.06
MAST_R = 0.14                # central mast (aluminium), ground to crown

# Not modelled (NOTES.md): tree crowns S/SW/SE overhanging the eave (to z ~18), tie-back curtains, café furniture,
# lamp posts; the brick-paver floor and the concrete ring path belong to the Schenley Plaza landscape spec.

# =====================================================================================================
parent = bpy.data.collections.get(TOP)
if parent is None:
    parent = bpy.data.collections.new(TOP)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_TentFabric": ((0.80, 0.72, 0.55, 1), 0.85, 0.0),    # tan / khaki PVC membrane (Google 3D, Street View)
    "MAT_MetalAluminium": ((0.72, 0.73, 0.74, 1), 0.4, 0.8),  # mast, poles
}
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

built = []


def link(name, bm, mats):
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
    built.append((name, ob["z_base"], ob["z_top"]))
    return ob


def prof(s):
    for (s0, z0), (s1, z1) in zip(PROFILE, PROFILE[1:]):
        if s <= s1:
            return z0 + (z1 - z0) * (max(s, s0) - s0) / (s1 - s0)
    return PROFILE[-1][1]


def eave_xy(k, scale=1.0, inset=0.0):
    b = math.radians(BEARINGS[k])
    r = R_EAVE[k] * scale - inset
    return (A[0] + r * math.sin(b), A[1] + r * math.cos(b))


# ---- membrane: one closed lofted solid ----
# loops, outside first: top rings (crown -> eave), valance outer hem, valance inner hem, valance inner top,
# underside rings (eave -> crown). Consecutive loops are bridged with quads; the two crown loops are capped.
N = len(BEARINGS)
loops = []
for s in RINGS_S:
    loops.append([(*eave_xy(k, s), prof(s)) for k in range(N)])
z_eave = prof(1.0)
loops.append([(*eave_xy(k), Z_VALANCE_BOT) for k in range(N)])
loops.append([(*eave_xy(k, 1.0, VALANCE_T), Z_VALANCE_BOT) for k in range(N)])
loops.append([(*eave_xy(k, 1.0, VALANCE_T), z_eave - MEMBRANE_T) for k in range(N)])
for s in reversed(RINGS_S[:-1]):
    loops.append([(*eave_xy(k, s), prof(s) - MEMBRANE_T) for k in range(N)])
bm = bmesh.new()
V = [[bm.verts.new(p) for p in lp] for lp in loops]
for a, b in zip(V, V[1:]):
    for k in range(N):
        bm.faces.new([a[k], a[(k + 1) % N], b[(k + 1) % N], b[k]])
bm.faces.new(V[0])
bm.faces.new(list(reversed(V[-1])))
link("M_Membrane", bm, ["MAT_TentFabric"])


def cylinder(name, cx, cy, r, z0, z1, seg, mat):
    bm = bmesh.new()
    lo = [bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z0))
          for i in range(seg)]
    hi = [bm.verts.new((v.co.x, v.co.y, z1)) for v in lo]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new([lo[i], lo[j], hi[j], hi[i]])
    bm.faces.new(hi)
    bm.faces.new(list(reversed(lo)))
    return link(name, bm, [mat])


# ---- crown cap (ring + cap at the mast head) ----
cylinder("M_Crown", A[0], A[1], R_CROWN, prof(RINGS_S[0]) - MEMBRANE_T, Z_CROWN_TOP, 16, "MAT_TentFabric")
# ---- central mast ----
cylinder("M_Mast", A[0], A[1], MAST_R, Z_GROUND - 0.3, prof(RINGS_S[0]) - MEMBRANE_T + 0.05, 8, "MAT_MetalAluminium")
# ---- perimeter poles (just inside the valance) ----
step = N // N_POLES
for i in range(N_POLES):
    x, y = eave_xy(i * step, 1.0, VALANCE_T + POLE_R + 0.02)
    cylinder(f"M_Pole_{i:02d}", x, y, POLE_R, Z_GROUND - 0.3, Z_VALANCE_BOT + 0.4, 6, "MAT_MetalAluminium")

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_EAVE", round(z_eave, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps({k: v for k, v in r.items() if k != "worst_cells"}))
    print("WORST", json.dumps(r.get("worst_cells", [])[:25]))
    bpy.ops.wm.save_mainfile()
