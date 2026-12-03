# Margaret Morrison Apartments (OSM way/27591681) massing for CMU Sim.
# Re-runnable; rebuilds MARGARET_MORRISON_APTS > MARGARET_MORRISON_APTS_MASSING, runs the lidar check and saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/margaret_morrison_apts.blend \
#       --python blender/reference/margaret_morrison_apts/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/margaret_morrison_apts/ref.json
# with src/zgrid.py, src/edges.py, src/wallhist.py, src/bumps.py and src/demgrid.py (TH = 28.5); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +28.5 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs ACROSS the row (ENE, larger u = east),
#       v runs ALONG it (NNW, larger v = north, toward the Disability Resources building).
# Building: a row of five two-storey (+ lower level) red-brick townhouse units with flat white membrane roofs,
# stepping up 0.4 m per unit from N (A) to S (E) with the hillside, and staggered alternately ~0.95 m in u
# (A, C, E sit east; B, D sit west). Each roof has a low coping rim and a low duct / vent run along its centre.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "margaret_morrison_apts", "MARGARET_MORRISON_APTS", "MARGARET_MORRISON_APTS_MASSING"

TH = 28.5
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Units (N -> S). u0/u1: W/E wall faces, 0.1 m histograms of wall-face returns z 24-29.3 (src/wallhist.py):
#   A W 342.3-342.4 / E 357.9-358.1; B W 341.3-341.6 / E 357.0-357.1; C W 342.4-342.6 / E 358.0-358.2;
#   D W 341.5-341.6 / E 357.1-357.3; E (under tree crowns, sparse) roof-edge extremes W 342.7-343.3, E 358.2-358.4,
#   taken as W 342.6 (the A/C pattern) / E 358.25 (wall histogram peak 358.3).
# v: N wall -582.45 (histogram -582.5/-582.4, 200 returns); S roof edge -619.2 (3rd-extreme per 1 m strip
#   -618.5..-619.4 under the crowns). Steps (0.1 m roof profiles, mid-rise of each 0.4 m step):
#   A/B -589.8, B/C -597.15, C/D -604.45, D/E -611.75 (unit lengths 7.35 / 7.35 / 7.3 / 7.3 / 7.45).
# zr: roof membrane, median of roof returns per unit (p10..p90 within 0.05): 29.67 / 30.08 / 30.49 / 30.88 / 31.30.
UNITS = [
    # name, u0, u1, v0 (S), v1 (N), zr
    ("A", 342.35, 358.05, -589.80, -582.45, 29.67),
    ("B", 341.45, 357.10, -597.15, -589.80, 30.08),
    ("C", 342.50, 358.15, -604.45, -597.15, 30.49),
    ("D", 341.55, 357.20, -611.75, -604.45, 30.88),
    ("E", 342.60, 358.25, -619.20, -611.75, 31.30),
]
# Coping rim: returns within 0.4 m of each roof edge sit +0.20..+0.30 above the membrane (p90; +0.45 on A's N edge),
#   i.e. a low parapet / coping. Modelled as a 0.30 wide ring, top zr + 0.30.
RIM_W, RIM_H = 0.30, 0.30
# Rooftop runs (src/bumps.py, returns +0.3..+0.8 over the membrane, 0.6 m in from the walls): a narrow run along v at
#   u 349-350 on every roof (Google top-down: a light duct / pipe run with short cross arms and small dark boxes), and a
#   bigger block at the N end of E. Extents rounded out 0.1 m; tops = cluster max.
VENTS = [
    ("A", 349.00, 350.10, -589.40, -586.00, 30.30),
    ("B", 349.10, 349.90, -595.80, -590.50, 30.65),
    ("C", 348.90, 350.80, -601.80, -598.40, 31.10),
    ("D", 349.10, 349.90, -611.40, -608.40, 31.55),
    ("E", 348.00, 351.20, -614.00, -612.60, 32.05),
    ("E2", 350.30, 351.00, -615.80, -614.00, 31.95),
]

# Not modelled (lidar-checked; see NOTES.md):
#   - W side, u 337.5..341.3: a 25.2-26.3 surface (v -599.5..-594.3, cell spread 0.6) and rough 26.5-28.4 returns
#     (v -608.5..-601.3, cell spread 1.1): shrubs / small trees, possibly a landing; facade pass to check.
#   - E side: sparse returns 0.3-1.2 m outside the E walls at roof height rising 0.2-0.4 m outward; light, not a solid
#     (gutters / downpipe heads / wires / crowns); and low 24.0-24.5 returns at u 363-365 (fence or wall line).
#   - tree crowns over unit E and S of it (36-50 m) and the neighbours: Disability Resources N of v -576.5,
#     way/27591674 W of u 336, the Roselawn row E of u 365.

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),        # walls: red-brown brick (Google 3D, E and W sides)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.9, 0.0),    # flat roofs: white membrane (Google top-down)
    "MAT_CastStone": ((0.80, 0.77, 0.69, 1), 0.85, 0.0),      # coping rim (light in imagery; metal or stone: facade pass)
    "MAT_MetalGrey": ((0.55, 0.56, 0.57, 1), 0.5, 0.6),       # rooftop duct / vent runs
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
    """ring_g: CCW list of (u, v); z0 'ground' -> DEM min - 1 m. Face 1 (top) gets roofmat when given."""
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


def add_rim(name, u0, u1, v0, v1, w, z0, z1, mat):
    """closed rectangular ring (coping), outer edge on the wall faces, w wide."""
    outer = [G(u, v) for u, v in rect(u0, u1, v0, v1)]
    inner = [G(u, v) for u, v in rect(u0 + w, u1 - w, v0 + w, v1 - w)]
    verts = ([(x, y, z0) for x, y in outer] + [(x, y, z1) for x, y in outer] +
             [(x, y, z0) for x, y in inner] + [(x, y, z1) for x, y in inner])
    faces = []
    for i in range(4):
        j = (i + 1) % 4
        faces.append([i, j, 4 + j, 4 + i])                 # outer side
        faces.append([8 + j, 8 + i, 12 + i, 12 + j])       # inner side
        faces.append([4 + i, 4 + j, 12 + j, 12 + i])       # top
        faces.append([j, i, 8 + i, 8 + j])                 # bottom
    return add_mesh(name, verts, faces, [mat])


z_bases = {}
for name, u0, u1, v0, v1, zr in UNITS:
    ob = add_box(f"M_Unit_{name}", rect(u0, u1, v0, v1), "ground", zr, "MAT_BrickRed", "MAT_RoofMembrane")
    z_bases[name] = ob["z_base"]
    add_rim(f"M_Coping_{name}", u0, u1, v0, v1, RIM_W, zr - 0.05, zr + RIM_H, "MAT_CastStone")

zr_of = {n: zr for n, *_, zr in UNITS}
for name, u0, u1, v0, v1, top in VENTS:
    add_box(f"M_RoofRun_{name}", rect(u0, u1, v0, v1), zr_of[name[0]] - 0.05, top, "MAT_MetalGrey")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_BASES", z_bases, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
