# West Wing (CMU residence hall, 5125 Margaret Morrison St, OSM way/27591351) massing for CMU Sim.
# Re-runnable; rebuilds WEST_WING > WEST_WING_MASSING, runs the lidar check and saves the .blend:
#   blender -b blender/west_wing.blend --python blender/reference/west_wing/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/west_wing/ref.json with
# src/lidar_probe.py and src/edges2.py (TH=-16.1); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -16.1 deg (CW) from world: x = u cos - v sin, y = u sin + v cos.
#       u runs along the long bar (ESE, toward Resnik House), v across it (NNE, toward Gesling Stadium).
#       At -16.1 deg the S and N roof-edge scanlines of the main bar are flat to < 0.1 m over 30 m
#       (the OSM outline sits at -15.6 deg and is ~1-3 m off: the W wing runs 3.3 m further north).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "west_wing", "WEST_WING", "WEST_WING_MASSING"

TH = -16.1
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


# Facade cores: facades.py execs this file with INSET = 0.30 so the masonry cores sit behind its brick skins
# (which go on the measured lines below). Run on its own, the massing stays on the measured lines.
INSET = float(globals().get("INSET", 0.0))


def insetG(ring, d):
    """offset a simple polygon given in grid G (u, v) inward by d (each edge moved d along its inward normal)"""
    if d == 0:
        return list(ring)
    n = len(ring)
    a2 = sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(n))
    sgn = 1.0 if a2 > 0 else -1.0                 # CCW: inward = left of each edge
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / L * sgn, (x1 - x0) / L * sgn
        lines.append(((x0 + nx * d, y0 + ny * d), ((x1 - x0) / L, (y1 - y0) / L)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t_ = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + r[0] * t_, p[1] + r[1] * t_))
    return out


# ---------------- measured levels ----------------
# Grade is flat all round: DEM 16.73-16.99 (median 16.85) on every side.
# Body: masonry walls up to a continuous cornice / ledge at z 30.50 (returns 30.42-30.61 in a 0.35-1.0 m band
# outside every roof edge), then a 2.7 m attic storey set back to the roof-edge line (vertical rise within
# 0.3-0.5 m in the 0.1 m profiles), flat membrane roof at 33.21 (p5-p95 33.14-33.24 over 7,250 returns).
Z_LEDGE = 30.50
Z_FLAT = 33.21

# ---------------- measured lines (grid G) ----------------
# Roof (attic) edges = 1st/99th percentile of returns z > 32.6 per 1-4 m scanline (src/edges2.py):
#   W wing  W 424.00 (423.84-424.12), E 431.43 (431.36-431.53), S -145.74 (u 424.2-431.1), N -116.55 (-116.48..-116.70)
#   main    S -144.67 (-144.61..-144.73, u 436-464), N -131.09 (-131.05..-131.13, u 436-464)
#   E end   S -145.78 (u 467.3-474.3), E 474.40 (474.36-474.51, v -145..-139)
# Ledge (outer edge of the 30.5 band) = body wall line incl. cornice:
#   W wing  W 423.35, E 432.15, S -146.14, N -116.20 ; main S -145.08, N -130.72 ; E end W corner 466.90,
#   S -146.15, E 475.37.
WW_W, WW_E, WW_S, WW_N = 424.00, 431.43, -145.74, -116.55
MN_S, MN_N = -144.67, -131.09
EE_W, EE_E, EE_S = 467.32, 474.40, -145.78
L_WW_W, L_WW_E, L_WW_S, L_WW_N = 423.35, 432.15, -146.14, -116.20
L_MN_S, L_MN_N = -145.08, -130.72
L_EE_W, L_EE_S, L_EE_E = 466.90, -146.15, 475.37

# W wing gable roof over the attic, ridge along v (gable ends N and S, the ridge holds 34.30-34.36 to both ends):
#   least squares on the returns z 33.3-34.6, |r| median 0.015 / 0.020 m:
#   W plane z = 0.26916 u + 0.00010 v - 80.69323 ; E plane z = -0.25299 u + 0.00061 v + 142.70709
#   -> ridge u 427.72, z 34.42 ; eaves 33.42 (W) / 33.48 (E).


def z_ww_w(u, v):
    return 0.26916 * u + 0.00010 * v - 80.69323


def z_ww_e(u, v):
    return -0.25299 * u + 0.00061 * v + 142.70709


def ridge_u(v):
    return (142.70709 + 80.69323 + (0.00061 - 0.00010) * v) / (0.26916 + 0.25299)


# E pavilion (taller block at the E end, toward Resnik House): walls flush to a 34.50 eave on all sides, hip roof.
# Fit of z = eave + k * (distance to the nearest edge) on 1,600 returns z > 34: eave 34.505, k 0.2656 (14.9 deg),
# |r| median 0.017 m, rectangle u 469.5..476.9, v -136.9..-125.8 (roof-edge scanlines: W 469.22-469.41,
# E 476.88-477.17, N -125.64..-125.85, S above the main roof at -137.06).
EP_W, EP_E, EP_S, EP_N = 469.35, 477.00, -136.95, -125.75
EP_EAVE, EP_K = 34.505, 0.2656

V = []


def add(name, ring, top, base="ground", mat="MAT_BuffBrick", roofmat="MAT_RoofMembrane", **kw):
    """top: a number (flat roof) or a list of per-vertex z with kw topfaces = index lists (sloped roofs)"""
    d = dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat, roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- masonry body up to the cornice ledge (one L/U-shaped prism; the E pavilion overlaps its NE corner) ----
body = [
    (L_WW_W, L_WW_S), (L_WW_E - 0.65, L_WW_S), (L_WW_E - 0.65, L_MN_S),   # W wing S end bulges 1.06 m past main S
    (L_EE_W, L_MN_S), (L_EE_W, L_EE_S), (L_EE_E, L_EE_S),                 # E end bulges 1.07 m past main S
    (L_EE_E, EP_S + 0.6), (EP_W + 0.3, EP_S + 0.6),                       # into the pavilion (hidden overlap)
    (EP_W + 0.3, L_MN_N), (L_WW_E, L_MN_N), (L_WW_E, L_WW_N), (L_WW_W, L_WW_N),
]
add("M_Body", [G(u, v) for u, v in insetG(body, INSET)], Z_LEDGE, roofmat="MAT_CastStone")

# ---- attic storey + roofs (base just below the ledge so the volumes close) ----
ZB = Z_LEDGE - 0.05
# The attic storey is buff brick with a cast-stone coping (Street View Nov 2017, S walk), not metal.
# main bar attic: flat roof. It runs into the E pavilion: the membrane holds 33.21-33.24 right up to the
# pavilion wall (0.5 m scanlines u 465-469.5, v -135..-132; facade-pass fix of a 1.7 m gap at u 467.6-469.35).
I = INSET
add("M_AtticMain", rectG(WW_E - 0.30, EP_W + 0.30, MN_S + I, MN_N - I), Z_FLAT, base=ZB, mat="MAT_BuffBrick")
# E end attic south of the pavilion: flat roof, same level
add("M_AtticEast", rectG(EE_W + I, EE_E - I, EE_S + I, EP_S + 0.6), Z_FLAT, base=ZB, mat="MAT_BuffBrick")
# W wing attic with the gable roof (pentagon section along v); facades.py lays the metal roof over it
ww_w, ww_e, ww_s, ww_n = WW_W + I, WW_E - I, WW_S + I, WW_N - I
ru_s, ru_n = ridge_u(ww_s), ridge_u(ww_n)
ring = [G(ww_w, ww_s), G(ru_s, ww_s), G(ww_e, ww_s), G(ww_e, ww_n), G(ru_n, ww_n), G(ww_w, ww_n)]
tops = [z_ww_w(ww_w, ww_s), z_ww_w(ru_s, ww_s), z_ww_e(ww_e, ww_s),
        z_ww_e(ww_e, ww_n), z_ww_w(ru_n, ww_n), z_ww_w(ww_w, ww_n)]
add("M_AtticWestWing", ring, tops, base=ZB, mat="MAT_BuffBrick", roofmat="MAT_MetalRoof", topfaces=[(0, 1, 4, 5), (1, 2, 3, 4)])

# ---- rooftop units on the main roof (clusters of returns > 0.25 m above the membrane; tops = p50 of the cluster) ----
ROOF = [
    ("M_Vent_1", (435.70, 436.25, -136.90, -136.35), 34.00),
    ("M_Vent_2", (437.55, 437.90, -139.75, -139.25), 33.95),
    ("M_Hatch_E", (466.00, 467.65, -140.05, -139.35), 34.25),   # roof hatch / unit by the E pavilion
    ("M_Vent_3", (467.20, 468.00, -135.95, -135.45), 33.50),
]
for n, (u0, u1, v0, v1), top in ROOF:
    add(n, rectG(u0, u1, v0, v1), top, base=Z_FLAT - 0.10, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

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
    "MAT_BuffBrick": ((0.80, 0.72, 0.56, 1), 0.85, 0.0),     # pale cream-buff brick, all sides incl. the attic (Street View; as Baker)
    "MAT_CastStone": ((0.80, 0.77, 0.69, 1), 0.85, 0.0),     # cornice / ledge top at 30.5, belts, sills, copings (shared colour)
    "MAT_MetalRoof": ((0.66, 0.67, 0.66, 1), 0.5, 0.4),      # light grey metal gable and hip roofs (imagery)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),   # white flat membrane on the main bar (imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # rooftop vents / hatch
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


def link(name, bm, mats, z0, ztop):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(ztop, 2)
    coll.objects.link(ob)
    return ob


built = []
for vol in V:
    ring = list(vol["poly"])
    n = len(ring)
    tops = vol["top"] if isinstance(vol["top"], list) else [float(vol["top"])] * n
    topfaces = vol.get("topfaces") or [tuple(range(n))]
    if signed_area(ring) < 0:                     # make CCW; remap per-vertex tops and top faces
        ring = ring[::-1]
        tops = tops[::-1]
        topfaces = [tuple(n - 1 - i for i in f)[::-1] for f in topfaces]
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z)) for (x, y), z in zip(ring, tops)]
    bm.faces.new(bot[::-1])
    tfs = [bm.faces.new([top[i] for i in f]) for f in topfaces]
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    for ft in tfs:
        ft.material_index = mats.index(vol["roofmat"])
    link(vol["name"], bm, mats, z0, max(tops))
    built.append((vol["name"], round(z0, 2), round(max(tops), 2)))

# ---- E pavilion: walls from grade to the eave + hip roof (ridge along v) ----
ring = rectG(EP_W, EP_E, EP_S, EP_N)              # CCW in G and in world (rotation keeps orientation)
wring = rectG(EP_W + INSET, EP_E - INSET, EP_S + INSET, EP_N - INSET)   # wall core (== ring when INSET = 0)
half = (EP_E - EP_W) / 2
z_ridge = EP_EAVE + EP_K * half
um = (EP_W + EP_E) / 2
r0, r1 = G(um, EP_S + half), G(um, EP_N - half)
z0 = ground_min(ring) - 1.0
bm = bmesh.new()
bot = [bm.verts.new((x, y, z0)) for x, y in wring]
eav = [bm.verts.new((x, y, EP_EAVE)) for x, y in ring]
ra, rb = bm.verts.new((*r0, z_ridge)), bm.verts.new((*r1, z_ridge))
bm.faces.new(bot[::-1])
if INSET:
    wtop = [bm.verts.new((x, y, EP_EAVE)) for x, y in wring]
    for i in range(4):
        bm.faces.new((bot[i], bot[(i + 1) % 4], wtop[(i + 1) % 4], wtop[i]))
        bm.faces.new((wtop[i], wtop[(i + 1) % 4], eav[(i + 1) % 4], eav[i]))    # flat soffit ring (under the skin top)
else:
    for i in range(4):
        bm.faces.new((bot[i], bot[(i + 1) % 4], eav[(i + 1) % 4], eav[i]))
# ring order: SW, SE, NE, NW
roof = [bm.faces.new((eav[0], eav[1], ra)),             # S hip
        bm.faces.new((eav[1], eav[2], rb, ra)),         # E slope
        bm.faces.new((eav[2], eav[3], rb)),             # N hip
        bm.faces.new((eav[3], eav[0], ra, rb))]         # W slope
for f in roof:
    f.material_index = 1
link("M_PavilionEast", bm, ["MAT_BuffBrick", "MAT_MetalRoof"], z0, z_ridge)
built.append(("M_PavilionEast", round(z0, 2), round(z_ridge, 2)))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
