# Alumni Hall (Central Catholic High School gymnasium, opened 1978) massing for CMU Sim. Re-runnable; rebuilds
# ALUMNI_HALL > ALUMNI_HALL_MASSING and saves the .blend:
#   blender -b blender/alumni_hall.blend --python blender/reference/alumni_hall/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in blender/reference/alumni_hall/ref.json
# (src/fit_edges.py, src/lidar_probe.py, src/ground_probe.py; see NOTES.md).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +18.45 deg (CCW) from world: x = u cos - v sin, y = u sin + v cos.
#       u runs across the gym (ENE), v along it (NNW). At 18.45 deg the lidar wall lines are flat to < 0.1 m over
#       their 41 m length (the OSM outline, way/544174664, sits at 17.8 deg and its south edge is 1.4 m short).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "alumni_hall", "ALUMNI_HALL", "ALUMNI_HALL_MASSING"

TH = 18.45
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


def octG(uc, vc, r, n=8):
    return [G(uc + r * math.cos(2 * math.pi * (k + 0.5) / n), vc + r * math.sin(2 * math.pi * (k + 0.5) / n))
            for k in range(n)]


# ---------------- measured lines (grid G) ----------------
# Gym box: wall faces. Wall-return points (z -2.5..4.8) sit at v 86.06 (S, p25-p75 85.99-86.12, same at every
# height), u -26.82 (E piers, p25-p75 -26.92..-26.73) and v 127.26 (N, above the annex); the roof/parapet points
# agree at their 1st/99th percentile (u -53.73 / -26.78, v 86.05 / 127.24 in 5 m slices). The raw min/max extents
# run 0.2-0.3 m further out (edge mixing), so they are not used. W face: no wall returns (conifers on the bank),
# roof p1 -53.73 -> -53.75.
M_W, M_E, M_S, M_N = -53.75, -26.80, 86.05, 127.28
# Lobby / locker annex on the north end (one storey, stepped plan): roof points 0.7-1.5, p1/p99 per tier,
# checked against wall returns (annex N face 138.28, E face -28.42)
A_W, A_E, A_N = -52.20, -28.45, 133.35        # tier A (full width)
B_W, B_E, B_N = -49.70, -31.00, 136.80        # tier B
C_W, C_E, C_N = -45.25, -35.30, 138.28        # tier C (north-most, centre)

Z_ROOF = 5.30         # gym roof deck (DSM median 5.30 over the interior, p25 5.23 / p75 5.37; raw points 5.2-5.35)
Z_PAR = 5.55          # gym parapet / coping (edge points p50 5.46-5.52, p95 5.53-5.61)
PAR_W = 0.35
Z_ANNEX = 1.08        # annex roof (DSM median 1.07, raw points 0.9-1.1, parapet returns 1.17-1.23 -> facade pass)
# Facade pass: the gym core stands back from the measured wall lines so the brick skin of src/facades.py (piers,
# recessed panels, clerestory reveals, slit windows) can sit on the measured line. The skin closes the gap.
CORE_WE = 0.40        # W and E faces (panels recessed 0.2 m behind the piers, glass 0.3 m)
CORE_S = 0.25         # S face (slit window reveals)

V = []


def add(name, ring, top, base="ground", mat="MAT_BrickRed", roofmat="MAT_RoofMembraneDark", **kw):
    d = dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat, roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- gym box + parapet ring ----
add("M_Gym", rectG(M_W + CORE_WE, M_E - CORE_WE, M_S + CORE_S, M_N), Z_ROOF)
add("M_GymParapet_S", rectG(M_W, M_E, M_S, M_S + PAR_W), Z_PAR, base=Z_ROOF, roofmat="MAT_MetalPanel")
add("M_GymParapet_N", rectG(M_W, M_E, M_N - PAR_W, M_N), Z_PAR, base=Z_ROOF, roofmat="MAT_MetalPanel")
add("M_GymParapet_W", rectG(M_W, M_W + PAR_W, M_S + PAR_W, M_N - PAR_W), Z_PAR, base=Z_ROOF, roofmat="MAT_MetalPanel")
add("M_GymParapet_E", rectG(M_E - PAR_W, M_E, M_S + PAR_W, M_N - PAR_W), Z_PAR, base=Z_ROOF, roofmat="MAT_MetalPanel")

# ---- north annex: one stepped polygon (tiers A/B), butting the gym's north wall ----
# Tier C (v B_N..C_N, the north-most 1.48 m) is the open entrance porch: 5 deep brick fins under a brick fascia
# (Street View Mar 2025, S Neville St at the lot entrance). facades.py builds it (fins, fascia/roof slab, doors).
annex = [(A_W, M_N), (A_E, M_N), (A_E, A_N), (B_E, A_N), (B_E, B_N), (B_W, B_N), (B_W, A_N), (A_W, A_N)]
add("M_Annex", [G(u, v) for u, v in annex], Z_ANNEX)

# ---- gym rooftop (raw points > 5.75; see NOTES) ----
ROOF = [("M_RoofUnit_W", (-51.30, -44.40, 92.50, 96.10), 7.20),       # L-shaped AHU / intake hood, west (p90 7.21)
        ("M_RoofUnit_W_Leg", (-50.95, -49.10, 96.10, 98.00), 6.90),   # its turned-down duct leg (p90 6.92)
        ("M_RoofUnit_E", (-35.90, -29.40, 92.50, 96.10), 7.20),       # same unit, east (p90 7.21)
        ("M_RoofUnit_E_Leg", (-31.50, -29.45, 96.10, 98.00), 6.90)]
for n, (u0, u1, v0, v1), top in ROOF:
    add(n, rectG(u0, u1, v0, v1), top, base=Z_ROOF, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
# mushroom exhaust fans: raw points span 1.76 m in u and v around each centre
add("M_RoofVent_S", octG(-40.25, 104.65, 0.85), 6.25, base=Z_ROOF, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_RoofVent_N", octG(-40.25, 118.85, 0.85), 6.15, base=Z_ROOF, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
# ---- annex rooftop ----
add("M_AnnexUnit", rectG(-40.35, -38.90, 128.45, 131.15), 2.30, base=Z_ANNEX, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_AnnexCurb_W", rectG(-47.30, -46.30, 131.95, 133.05), 1.65, base=Z_ANNEX, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_AnnexCurb_E", rectG(-34.35, -33.20, 132.25, 133.05), 1.65, base=Z_ANNEX, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.85, 0.0),          # red-brown face brick (shared name with Morewood E-Tower)
    "MAT_RoofMembraneDark": ((0.17, 0.17, 0.18, 1), 0.85, 0.0),  # black EPDM membrane, light seam lines (imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),         # rooftop units, vents, parapet coping
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True                              # single-sided (review: FrontSide class)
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
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    z1 = vol["top"]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    ft.material_index = mats.index(vol["roofmat"])
    me = bpy.data.meshes.new(vol["name"])
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(vol["name"], me)
    ob["z_base"], ob["z_top"] = round(z0, 2), z1
    coll.objects.link(ob)
    built.append((vol["name"], round(z0, 2), z1, [(round(p[0], 2), round(p[1], 2)) for p in vol["poly"]]))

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
