# Donner House (5115 Margaret Morrison St, OSM way/27591346) massing for CMU Sim.
# Re-runnable; rebuilds DONNER_HOUSE > DONNER_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/donner_house.blend \
#       --python blender/reference/donner_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/donner_house/ref.json with
# src/fit.py, src/zgrid.py, src/lidar_probe.py (TH=28.9) and src/demgrid.py; see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +28.9 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the two bars (ENE), v across them (NNW).
#       At 28.9 deg the long roof-edge scanlines are flat to < 0.15 m over 40 m.
# Building (Mitchell & Ritchey, 1952-54): two flat-roofed slab bars offset at the bend of Margaret Morrison St,
# one roof level 29.41 over both. Street (south, v < -525) side is 3 storeys above grade (~19.5); the rear (north,
# grade ~13.3) has one more storey (4 storeys over a colonnade). A one-storey entrance pavilion (roof 23.9) projects
# south toward the street at the bend.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "donner_house", "DONNER_HOUSE", "DONNER_HOUSE_MASSING"

TH = 28.9
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


# ---------------- measured lines (grid G) ----------------
Z_ROOF = 29.42        # flat roof of both bars: p50 29.41 (p5 29.37, p95 29.46) over 9,600 points, both bars alike.
                      # The perimeter reads 29.6-29.7 (a low coping / parapet ~0.25 m), left to the facade pass.

# West bar (the long north-west slab, rooms on 4 levels): north face v -505.15 (3rd-extreme median of 1 m strips,
# z 27-31, u 184..232), south face v -517.85 (u 186..219, every strip -517.75..-518.07), west end u 182.7 (v -512..-506,
# every strip 182.6-182.9), east end u 233.4 (v -511..-506) where it steps into the east bar.
# SW notch: no roof returns west of u 185.25 south of v -513.2 (both OSM and lidar notch there; only 19.6 m returns
# in it, a low porch / stair landing about 2 m above grade).
# Step: from u 222.3 east the west bar's south face is 1.9 m further south, at v -519.75 (strips u 222..229:
# -519.4..-519.75; the step face u 222.45 at v -520), where it meets the pavilion and the east bar.
WB = dict(u0=182.7, u1=233.4, v0=-517.85, v1=-505.15, notch_u=185.25, notch_v=-513.2, step_u=222.3, step_v=-519.75)

# East bar (the south-east slab, pushed 7 m toward the street): north face v -512.2 (strips 236..269 all -512.1..-512.3),
# south face v -524.95 (strips -524.8..-525.1), west end u 231.0 (v -525..-522), east end u 273.6 (roof p99 273.8;
# trees beyond u 274 make the last 0.3 m uncertain).
EB = dict(u0=231.0, u1=273.6, v0=-524.95, v1=-512.2)

# Entrance pavilion (one storey on the street side, at the bend): roof 23.90 flat (edges 23.6-23.7 = smear),
# west face u 221.1 (p1 221.24), east face u 234.6 (p99 234.5), south face v -535.0 (rows to -534.5 solid at
# 23.4-23.7; beyond only tree crowns), north: it abuts the west bar's south face (v -517.85) and the east bar's
# west end (u 231.0).
PV = dict(u0=221.1, u1=234.6, v0=-535.0, top=23.90)

# Rooftop units (only roof bumps > 0.5 m): RTU1 on the west bar u 217.6-221.7, v -513.9..-512.15, top p50 30.93;
# RTU2 on the east bar u 232.8-236.8, v -521.2..-519.4, top p50 30.94 (stair/elevator head-house or AHU: check).
RTU = [("M_RTU_1", 217.6, 221.7, -513.9, -512.15, 30.95), ("M_RTU_2", 232.8, 236.8, -521.2, -519.4, 30.95)]

V = []


def add_prism(name, ring, top, base="ground", mat="MAT_Stucco", roofmat="MAT_RoofMembrane"):
    V.append(dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=float(top), base=base, mat=mat,
                  roofmat=roofmat))


# ---- main block: both bars in one closed prism (same roof) ----
main_g = [(WB["u0"], WB["v1"]), (WB["u1"], WB["v1"]), (WB["u1"], EB["v1"]), (EB["u1"], EB["v1"]),
          (EB["u1"], EB["v0"]), (EB["u0"], EB["v0"]), (EB["u0"], WB["step_v"]), (WB["step_u"], WB["step_v"]),
          (WB["step_u"], WB["v0"]), (WB["notch_u"], WB["v0"]),
          (WB["notch_u"], WB["notch_v"]), (WB["u0"], WB["notch_v"])]
add_prism("M_Main", [G(*p) for p in main_g], Z_ROOF)

# ---- entrance pavilion (wraps the east bar's west end and the west bar's south step) ----
pv_g = [(PV["u0"], WB["v0"]), (WB["step_u"], WB["v0"]), (WB["step_u"], WB["step_v"]), (EB["u0"], WB["step_v"]),
        (EB["u0"], EB["v0"]), (PV["u1"], EB["v0"]),
        (PV["u1"], PV["v0"]), (PV["u0"], PV["v0"])]
add_prism("M_Pavilion", [G(*p) for p in pv_g], PV["top"])

# ---- SW entry landing (review defect 6): a raised landing / low teal-brick enclosure in the SW notch in front of the
# west glass stair. Raw points (src/_pts.npy, 0.5 m max grid): a flat top 19.5-19.8 (rising north) over u 182.4-185.25,
# v -519.6..-513.2, 1.3-2.3 m over the DEM (17.4-18.4); Street View Nov 2024 (5119): teal glazed brick, pipe railing.
SWE = dict(u0=182.45, u1=WB["notch_u"], v0=-519.6, v1=WB["notch_v"], top=19.70)
add_prism("M_SW_Entry", rectG(SWE["u0"], SWE["u1"], SWE["v0"], SWE["v1"]), SWE["top"])

# ---- rooftop units ----
for nm, u0, u1, v0, v1, top in RTU:
    add_prism(nm, rectG(u0, u1, v0, v1), top, base=Z_ROOF - 0.1, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

# =====================================================================================================
# Build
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
    "MAT_Stucco": ((0.80, 0.78, 0.72, 1), 0.9, 0.0),         # long facades: stucco panels between aluminium windows
    "MAT_RoofMembrane": ((0.74, 0.72, 0.68, 1), 0.85, 0.0),  # flat roofs: off-white / light grey (satellite, review)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # rooftop units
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


def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


built = []
for vol in V:
    ring = list(vol["poly"])
    if signed_area(ring) < 0:
        ring = ring[::-1]
    n = len(ring)
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, vol["top"])) for x, y in ring]
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    bm.faces.new(bot[::-1])
    bm.faces.new(top).material_index = mats.index(vol["roofmat"])
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4 and abs(f.normal.z) > 0.5])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(vol["name"])
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(vol["name"], me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(vol["top"], 2)
    coll.objects.link(ob)
    built.append((vol["name"], round(z0, 2), round(vol["top"], 2)))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
