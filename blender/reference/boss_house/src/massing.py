# Boss House (5126 Margaret Morrison St / OSM way/27591450) massing for CMU Sim.
# Re-runnable; rebuilds BOSS_HOUSE > BOSS_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/boss_house.blend \
#       --python blender/reference/boss_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/boss_house/ref.json with
# src/fit.py, src/zgrid.py, src/demgrid.py and src/roofplanes.py (TH = 29.4); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +29.4 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs ACROSS the bar (ENE), v ALONG it (NNW, larger v = north,
#       toward Margaret Morrison St). The OSM outline's short edges are at 29.40 deg; at 29.4 the eave scanlines
#       are flat to < 0.15 m over 33 m and the ridge holds z within 0.07 m end to end.
# Building: one of CMU's oldest residence halls (a "Boss Hall" already in the 1926 Thistle), the twin of McGill
# House 15 m east across a shared courtyard. A plain red-brick bar under one broad gable roof (25.6 deg), gable
# ends to the street (N) and to Hamerschlag House (S); a brick chimney breast with two stacks on the west wall at
# mid-length. Grade falls 4.6 m from the S gable (25.2) to the N gable (20.6), so the N end shows a full extra
# storey (grey stone base in Google 3D).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "boss_house", "BOSS_HOUSE", "BOSS_HOUSE_MASSING"

TH = 29.4
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Gable roof (src/roofplanes.py): least-squares planes on raw points, chimney and tree cells excluded:
#   W slope +0.4841 (25.8 deg) rms 0.056 over 3197 pts, E slope -0.4761 (25.5 deg) rms 0.040 over 2976 pts;
#   they meet at u 271.89, z 36.59. Raw ridge points (|u - 271.89| < 0.4) p50 36.47 / p95 36.56 / p99 36.61:
#   a rounded ridge cap; ridge p95 per 4 m along v 36.51..36.58 (level).
# Eave edges (fit.py edge, z 33-37): W extreme u 265.02-265.37, median 265.28 (3rd-extreme 265.38);
#   E 278.36-278.63 where no tree crown hangs over (v -591..-585 and -576..-570), taken 278.55.
#   Planes at the eave edges: W 33.39, E 33.42. Raw points within 0.5 m of the edges p50 33.51 / 33.55.
# Rakes (gable ends): N extreme v -568.74..-569.05, median -568.95; S -604.78..-605.07, median -604.95.
ROOF = dict(u0=265.28, u1=278.55, v0=-604.95, v1=-568.95, ur=271.89, eave=33.41, ridge=36.55, t=0.30)
SW, SE = 0.4841, 0.4761          # slope rise per metre (W, E)

# Walls (wall-face returns under the eaves, z 22-33): W u 266.0-266.5 (peak 266.25-266.5; window reveals push it
# in) -> face 266.15; E 277.25-277.75 -> 277.65 (centre 271.90 = ridge u); N gable v -569.81 (p50 of 412 returns,
# z 22.7-32.9); S gable v -604.03 (p50, 189 returns). Overhang: 0.87 m (W), 0.90 m (E), 0.86 m (N), 0.92 m (S).
WALL = dict(u0=266.15, u1=277.65, v0=-604.03, v1=-569.81)

# West chimney breast (src/zgrid.py 0.5 m): wall-face returns z 25.4-33.2 at u 265.77-265.98 for v -589.0..-585.1
# (0.3 m proud of the brick wall); the eave is missing in front of it (W eave extreme moves to 265.8 for
# v -589..-585). Above the roof two stacks, tops 36.4-36.6 (u 265.85..267.0, v -586.5..-584.6 and -588.95..-587.5),
# joined by a lower 35.2-35.3 saddle (v -587.5..-586.5).
CHIM = dict(u0=265.85, u1=267.0, uw=WALL["u0"] + 0.05, v0=-588.95, v1=-584.6, saddle=35.30, top=36.55,
            stacks=[(-586.5, -584.6), (-588.95, -587.5)])

# Not modelled (lidar-checked): two crowns 1 m off the N gable (u 261-268 and 273-283, v -568..-559, z 22-28.6,
# per-cell p90-p10 spread 1.1-1.2 m, nothing below 21-23: trees/shrubs; Google 3D shows a yellow-leaved tree at
# the NE corner); tree crowns west (u 258-263, v -582..-572, spread 5.4) and in the east courtyard (spread 5-6.5,
# to 43.6); a thin line of returns at z 26.3-26.9 along v -594..-597 west of the wall (handrail / wire);
# Hamerschlag House's 29.4-30.7 terrace south of v -606.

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),       # walls + chimney: red brick (Google 3D, all sides)
    "MAT_RoofShingle": ((0.30, 0.29, 0.28, 1), 0.85, 0.0),   # gable roof: dark grey (asphalt shingle or slate: facade pass)
    "MAT_Soffit": ((0.80, 0.78, 0.74, 1), 0.85, 0.0),        # eave / rake underside and fascia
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


def roof_z(u):
    """top surface of the gable roof at u (planes through the ridge line)."""
    R = ROOF
    return R["ridge"] - (SW * (R["ur"] - u) if u <= R["ur"] else SE * (u - R["ur"]))


def add_prism_v(name, sec, v0, v1, mats, side_mats=None, cap_mat=0):
    """Extrude a convex-or-not (u, z) section (CCW seen from +v, i.e. looking south) along v0..v1.
    Ends are fanned into triangles from vertex 0 only when the section is convex; pass a convex section."""
    n = len(sec)
    verts = [(*G(u, v0), z) for u, z in sec] + [(*G(u, v1), z) for u, z in sec]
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
under = lambda u: roof_z(u) - R["t"] + 0.05
sec = [(Wl["u0"], z_ground), (Wl["u1"], z_ground), (Wl["u1"], under(Wl["u1"])), (R["ur"], under(R["ur"])),
       (Wl["u0"], under(Wl["u0"]))]
add_prism_v("M_Walls", sec, Wl["v0"], Wl["v1"], ["MAT_BrickRed"])

# ---- gable roof slab: two sloped slabs (thickness t measured vertically), closed, rakes + eaves overhanging ----
# Built as two convex quads-in-section (W half, E half) sharing the ridge line so each end cap is convex.
t = R["t"]
zr = R["ridge"]
secW = [(R["u0"], roof_z(R["u0"]) - t), (R["ur"], zr - t), (R["ur"], zr), (R["u0"], roof_z(R["u0"]))]
secE = [(R["ur"], zr - t), (R["u1"], roof_z(R["u1"]) - t), (R["u1"], roof_z(R["u1"])), (R["ur"], zr)]
# section order is CCW looking from +v; face material: 0 = shingle (top), 1 = soffit (underside, fascia, ends)
add_prism_v("M_Roof_W", secW, R["v0"], R["v1"], ["MAT_RoofShingle", "MAT_Soffit"], side_mats=[1, 1, 0, 1], cap_mat=1)
add_prism_v("M_Roof_E", secE, R["v0"], R["v1"], ["MAT_RoofShingle", "MAT_Soffit"], side_mats=[1, 1, 0, 1], cap_mat=1)

# ---- west chimney breast + two stacks ----
CH = CHIM
add_box("M_Chimney_Breast", rect(CH["u0"], CH["uw"], CH["v0"], CH["v1"]), "ground", roof_z(CH["u0"]) - t + 0.05,
        "MAT_BrickRed")
add_box("M_Chimney_Saddle", rect(CH["u0"], CH["u1"], CH["v0"], CH["v1"]), roof_z(CH["u0"]) - t - 0.05,
        CH["saddle"], "MAT_BrickRed")
for k, (v0, v1) in enumerate(CH["stacks"]):
    add_box(f"M_Chimney_Stack_{'NS'[k]}", rect(CH["u0"], CH["u1"], v0, v1), CH["saddle"] - 0.05, CH["top"],
            "MAT_BrickRed")


# ---- eave notch at the chimney: cut M_Roof_W in front of / around the breast (lidar: no eave returns there) ----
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


# cutter back face 0.1 m inside the saddle (u1) so no cut face is coplanar with a chimney face
cut(bpy.data.objects["M_Roof_W"], [(R["u0"] - 0.3, CH["u1"] - 0.1, CH["v0"] + 0.02, CH["v1"] - 0.02, 32.0,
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
