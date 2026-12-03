# Welch House (5110 Skibo Drive / OSM way/27591484) massing for CMU Sim.
# Re-runnable; rebuilds WELCH_HOUSE > WELCH_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/welch_house.blend \
#       --python blender/reference/welch_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/welch_house/ref.json with
# src/measure.py, src/bumps.py, src/profile.py, src/zgrid.py and src/demgrid.py (TH = 29.0); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +29.0 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs ALONG the bar (ENE, larger u = east), v ACROSS it
#       (NNW, larger v = north, toward Skibo Drive and Scobell House). At 29.0 the per-2 m wall-face medians drift
#       0.01 deg (N) and -0.06 deg (S); at the OSM edge angle (28.8) they drifted 0.2 deg.
# Building: a three-storey (+ ground floor) residence hall on "the Hill", one of the WHeSco houses (Welch, Henderson,
# Scobell). A plain bar under one broad 26.5 deg gable roof, ridge along the bar, gable ends W and E; a brick chimney
# with two stacks rising through the south eave at mid-length, and three small vent stacks on the south slope.
# Grade is nearly flat: 25.6-26.4 on the N and the ends, 26.7-27.0 along the S wall.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "welch_house", "WELCH_HOUSE", "WELCH_HOUSE_MASSING"

TH = 29.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Gable roof (src/measure.py): least-squares planes on raw points (chimney and vent cells excluded, 3 passes
#   dropping > 0.3 m outliers; none dropped): N slope 0.5012 (26.6 deg) rms 0.030 over 3485 pts,
#   S slope 0.4974 (26.4 deg) rms 0.043 over 2857 pts; they meet at v -621.73, z 39.74. Raw ridge points
#   (|v - ridge| < 0.35) p50 39.63 / p95 39.70 / p99 39.72: a rounded ridge cap, level end to end
#   (p95 per 4 m along u 39.68..39.71). Ridge line taken at the plane intersection, 39.74, so both slopes lie on
#   their fitted planes (src/dsmcheck.py: raw points sit +0.00 above the model on the slopes); the real ridge cap is
#   rounded 0.04 m lower, below what the model needs.
# Eaves (3rd-extreme per 1 m strip of roof returns z > 36.3): N v -615.92 (36 strips, -616.04..-615.82);
#   S v -627.54 (12 strips clear of the tree crowns, -627.64..-627.07) -> -627.60, the overhang mirrored from the N
#   side (0.86 m) within the strip spread. Rakes: W u 220.58 (11 strips, 220.48..220.83), E u 257.44 (257.18..257.47).
#   Plane z at the eave edges: N 36.83, S 36.82; raw returns within 0.4 m of the edges p50 36.87 / 36.90.
ROOF = dict(u0=220.58, u1=257.44, v0=-627.60, v1=-615.92, vr=-621.73, ridge=39.74, t=0.30)
SN, SS = 0.5012, 0.4974          # slope rise per metre (N, S)

# Walls (0.1 m histograms of wall-face returns under the eaves, z 28.8-35.8): N densest -616.9..-616.7 -> face
#   -616.78; S densest -626.8..-626.6 (chimney excluded) -> -626.75 (centre -621.77 = ridge v); W gable 221.1..221.4
#   (peak 221.2..221.3) -> 221.20; E gable 256.6..256.8 -> 256.72. Overhang: N 0.86, S 0.85, W 0.62, E 0.72.
WALL = dict(u0=221.20, u1=256.72, v0=-626.75, v1=-616.78)

# South chimney (src/profile.py, src/bumps.py): returns run vertically from 28.6 to 40.2 on a face at v -626.85
#   (0.10 m proud of the S wall) for u 236.55..241.15; its top reaches back to v -625.65 (behind that the roof plane,
#   38.4). Two stacks, tops 40.1-40.2: W u 236.55..238.35, E u 239.55..241.15, joined by a 39.0-39.2 saddle. The S eave
#   is MISSING in front of it: no returns at all in v -627.4..-627.0 for u 237..241 (the eave elsewhere runs to
#   -627.6 at 36.8), so M_Roof_S is notched there (boolean below), as on Boss House.
CHIM = dict(u0=236.55, u1=241.15, v0=-626.85, v1=-625.65, saddle=39.10, top=40.15,
            stacks=[(236.55, 238.35), (239.55, 241.15)])

# Vent stacks on the S slope (src/bumps.py, returns > 0.5 m above the fitted planes): extents of the returns,
#   rounded out 0.05 m. Tops p90 39.93 / 39.97 / 40.04 (0.9-1.3 m above the slope). Kind unknown (small brick stacks
#   or vent hoods; Google top-down shows small dark/white roof fixtures along the S slope): facade pass to check.
VENTS = [("M_Vent_W", 230.35, 230.90, -623.80, -623.25, 39.93),
         ("M_Vent_C", 236.30, 236.75, -623.40, -623.00, 39.97),
         ("M_Vent_E", 242.55, 243.60, -624.20, -622.85, 40.04)]

# Not modelled (lidar-checked; see NOTES.md):
#   - a flat 27.9-28.2 surface W of the W gable (u 216..222, v -626..-609), 2.3 m over grade: a low flat-roofed
#     mechanical / service enclosure (Google top-down: square flat roof with round fan units at the NW corner);
#     not in the OSM outline and not part of the house volume.
#   - sparse returns 0.3-1.4 m off the W gable at z 29-34 (u 219.8..221.0, v -623.5..-620.5): open structure
#     (fire escape or stair?), too sparse for a solid.
#   - a 29.0-29.7 dome 0.5-2.5 m off the E gable (u 257.2..259.4, v -620..-616): shrub or an entrance canopy.
#   - tree crowns S of the S eave (36-39, rough) and one hugging the chimney (v -627.5..-629), crowns and shrubs N
#     (27-30.6) and Scobell House north of v -602.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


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
    "MAT_BuffBrick": ((0.80, 0.72, 0.56, 1), 0.85, 0.0),     # walls + chimney: pale buff brick (Street View, facade pass)
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),   # gable roof: grey (Google top-down)
    "MAT_DarkBronze": ((0.12, 0.10, 0.08, 1), 0.45, 0.6),   # eave underside / fascia, vent stacks: dark bronze-brown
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


def add_mesh(name, verts, faces, mats, face_mats=None):
    """verts in world xyz; faces = vertex index loops; face_mats = material slot per face (default 0)."""
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for k, f in enumerate(faces):
        face = bm.faces.new([bv[i] for i in f])
        face.material_index = face_mats[k] if face_mats else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [p[2] for p in verts]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def add_box(name, ring_g, z0, z1, mat, roofmat=None):
    """ring_g: CCW list of (u, v); z0 'ground' -> DEM min - 1 m."""
    ring = [G(u, v) for u, v in ring_g]
    if z0 == "ground":
        z0 = ground_min(ring) - 1.0
    n = len(ring)
    verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    fm = [0, 1 if roofmat else 0]
    for i in range(n):
        faces.append([i, (i + 1) % n, n + (i + 1) % n, n + i])
        fm.append(0)
    mats = [mat] + ([roofmat] if roofmat else [])
    return add_mesh(name, verts, faces, mats, fm)


def roof_z(v):
    """top surface of the gable roof at v (planes through the ridge line, which runs along u)."""
    R = ROOF
    return R["ridge"] - (SS * (R["vr"] - v) if v <= R["vr"] else SN * (v - R["vr"]))


def add_prism_u(name, sec, u0, u1, mats, side_mats=None, cap_mat=0):
    """Extrude a convex (v, z) section along u0..u1 (the bar axis). Normals are recalculated, so the section's
    winding only has to be consistent."""
    n = len(sec)
    verts = [(*G(u0, v), z) for v, z in sec] + [(*G(u1, v), z) for v, z in sec]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    fm = [cap_mat, cap_mat]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, n + i, n + j, j])
        fm.append(side_mats[i] if side_mats else 0)
    return add_mesh(name, verts, faces, mats, fm)


# ---- walls: pentagonal prism (gable walls rise to the roof underside; tops 0.05 into the roof slab) ----
R, Wl = ROOF, WALL
z_ground = ground_min([G(u, v) for u, v in rect(Wl["u0"], Wl["u1"], Wl["v0"], Wl["v1"])]) - 1.0
under = lambda v: roof_z(v) - R["t"] + 0.05
sec = [(Wl["v0"], z_ground), (Wl["v1"], z_ground), (Wl["v1"], under(Wl["v1"])), (R["vr"], under(R["vr"])),
       (Wl["v0"], under(Wl["v0"]))]
add_prism_u("M_Walls", sec, Wl["u0"], Wl["u1"], ["MAT_BuffBrick"])

# ---- gable roof slab: two sloped slabs (thickness t measured vertically), closed, rakes + eaves overhanging ----
# Each half is a convex quad in section sharing the ridge line. Face material: 0 = shingle (top), 1 = soffit
# (underside, fascia, rake ends).
t = R["t"]
zr = R["ridge"]
secS = [(R["v0"], roof_z(R["v0"]) - t), (R["vr"], zr - t), (R["vr"], zr), (R["v0"], roof_z(R["v0"]))]
secN = [(R["vr"], zr - t), (R["v1"], roof_z(R["v1"]) - t), (R["v1"], roof_z(R["v1"])), (R["vr"], zr)]
add_prism_u("M_Roof_S", secS, R["u0"], R["u1"], ["MAT_RoofShingle", "MAT_DarkBronze"], side_mats=[1, 1, 0, 1], cap_mat=1)
add_prism_u("M_Roof_N", secN, R["u0"], R["u1"], ["MAT_RoofShingle", "MAT_DarkBronze"], side_mats=[1, 1, 0, 1], cap_mat=1)

# ---- south chimney (breast through the eave) + two stacks ----
CH = CHIM
add_box("M_Chimney", rect(CH["u0"], CH["u1"], CH["v0"], CH["v1"]), "ground", CH["saddle"], "MAT_BuffBrick")
for k, (u0, u1) in enumerate(CH["stacks"]):
    add_box(f"M_Chimney_Stack_{'WE'[k]}", rect(u0, u1, CH["v0"], CH["v1"]), CH["saddle"] - 0.05, CH["top"],
            "MAT_BuffBrick")

# ---- vent stacks on the S slope (bottom 0.1 m below the slab underside at their low edge) ----
for name, u0, u1, v0, v1, top in VENTS:
    add_box(name, rect(u0, u1, v0, v1), roof_z(v0) - t - 0.1, top, "MAT_DarkBronze")


# ---- eave notch at the chimney: cut M_Roof_S in front of / around it (lidar: no eave returns there) ----
def cut(ob, boxes):
    cutters = []
    for k, (u0, u1, v0, v1, z0, z1) in enumerate(boxes):
        ring = [G(u, v) for u, v in rect(u0, u1, v0, v1)]
        verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
        faces = [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        me = bpy.data.meshes.new(f"_cut{k}")
        me.from_pydata(verts, [], faces)
        me.update()
        c = bpy.data.objects.new(f"_cut{k}", me)
        coll.objects.link(c)
        cutters.append(c)
        md = ob.modifiers.new(f"cut{k}", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", c
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = new
    new.name = ob.name
    bpy.data.meshes.remove(old)
    used = {p.material_index for p in new.polygons}
    while len(new.materials) and new.materials[-1] is None and len(new.materials) - 1 not in used:
        new.materials.pop()                     # the EXACT boolean appends the cutter's empty slot
    for c in cutters:
        me = c.data
        bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.meshes.remove(me)


# cutter back face 0.1 m inside the chimney (v1) and 0.02 m inside its sides, so no cut face is coplanar with a
# chimney face
cut(bpy.data.objects["M_Roof_S"], [(CH["u0"] + 0.02, CH["u1"] - 0.02, R["v0"] - 0.3, CH["v1"] - 0.1, 35.0,
                                    CH["saddle"] - 0.1)])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
