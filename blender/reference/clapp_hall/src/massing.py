# Clapp Hall (University of Pittsburgh, 1956, Trautwein & Howard) massing for CMU Sim. Re-runnable; rebuilds
# CLAPP_HALL > CLAPP_HALL_MASSING and saves the .blend:
#   blender -b blender/clapp_hall.blend --python blender/reference/clapp_hall/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in blender/reference/clapp_hall/ref.json
# (src/lidar_probe.py, src/charmap.py, src/lowmap.py; see NOTES.md).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +43.2 deg (CCW) from world: x = u cos - v sin, y = u sin + v cos.
#       u runs NE (toward Ruskin Ave), v runs NW (toward Langley Hall). The wings, tower and plinth walls follow G
#       (the OSM NE face holds u -359.4..-359.8 over 47 m at this angle). The entrance pavilion alone is
#       world-aligned: its front faces due south across Fifth Ave, on the axis of the Cathedral of Learning.
# Plan: a setback "wedding cake". Tower in the N quadrant (6 storeys, roof 32.57), two stepped wings (W: 23.5 ->
# 28.24, E: 19.85 terrace around a glazed greenhouse roof 23-25.1), a 2-storey entrance pavilion (16.57) with the
# stone portal block (17.54) in the S quadrant, and one-storey plinths (12.6 / 13.2) filling the rest of the outline.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "clapp_hall", "CLAPP_HALL", "CLAPP_HALL_MASSING"

TH = 43.2
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


def polyG(pts):
    return [G(u, v) for u, v in pts]


def rectW(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def octG(uc, vc, r, n=8):
    return [G(uc + r * math.cos(2 * math.pi * (k + 0.5) / n), vc + r * math.sin(2 * math.pi * (k + 0.5) / n))
            for k in range(n)]


# ---------------- measured lines (grid G unless noted) ----------------
# Outer walls of the whole block (plinth roof edges, edge scans z 11.8-13.5 and roof p1/p99):
U_W = -407.35      # SW face of the west plinth strip (scan -407.32..-407.45)
U_NE = -359.05     # NE face (E wing terrace last u -359.0..-359.2; tower -359.2..-359.3)
V_SE = 513.55      # SE face of the east plinth strip (first v 513.49..513.68; OSM 514.4 sits 0.9 m inside)
V_NW = 561.80      # NW face, shared line with the Langley Hall / Life Science Annex connectors (561.64-561.89)
# Tower (N quadrant): SW face -377.0 (first u -376.85..-377.05), NE -359.2, SE 543.9 (543.86..544.06)
T_U0, T_U1, T_V0 = -377.00, -359.20, 543.90
T_V1 = 560.10      # main roof ends; the NW 1.7 m is a ledge at 30.41 (p5-p95 30.36-30.48) except at the N corner
Z_TOWER, Z_LEDGE = 32.57, 30.41
# West wing (W quadrant): SW face -401.0, SE face 543.7, butts the tower at -377.0
W_U0, W_V0 = -401.00, 543.70
# East wing (E quadrant): 19.85 terrace u -376.9..-359.05, v 516.9.., glazed core u -375.0..-361.8, v 522.6..543.2
E_U0, E_V0 = -376.90, 516.90
EC_U0, EC_U1, EC_V0, EC_V1 = -375.00, -361.80, 522.60, 543.20
# Entrance pavilion (world-aligned): x -655.0..-640.0, front y 111.5 (OSM 111.7); portal block x -653.0..-642.5,
# y 111.5..116.8
P_X0, P_X1, P_Y0 = -655.00, -640.00, 111.50

V = []


def add(name, ring, top, base="ground", mat="MAT_Limestone", roofmat="MAT_RoofMembrane", **kw):
    d = dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat, roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- one-storey plinths (fill the OSM outline around the wings) ----
# west strip along the W wing: roof 12.58 (p5-p95 12.53-12.63; parapet 12.9 on its outer edges)
add("M_PlinthW", rectG(U_W, W_U0 + 0.1, 540.60, V_NW), 12.60)
# SW courtyard roof between the W wing and the pavilion: 13.20 (p5-p95 13.14-13.24); behind a wall at u -400.7
add("M_PlinthSW", polyG([(-400.85, 530.10), (-390.0, 530.10), (-390.0, W_V0 + 0.1), (-400.75, W_V0 + 0.1)]), 13.20)
# E courtyard roof between the pavilion and the E wing: 13.19 (p5-p95 13.15-13.23); OSM notch at u -380.8
add("M_PlinthE", rectG(-390.30, E_U0 + 0.1, 520.40, 531.50), 13.20)
# SE strip in front of the E wing, wrapping its east corner: 12.58 (p5-p95 12.51-12.70)
add("M_PlinthSE", polyG([(-380.80, V_SE), (U_NE + 0.15, V_SE), (U_NE + 0.15, 520.30), (-364.0, 520.30),
                         (-364.0, E_V0 + 0.1), (E_U0, E_V0 + 0.1), (E_U0, 520.40), (-380.80, 520.40)]), 12.60)
# rooftop box on the west strip (13.75, u -408..-405.6 x v 549.6..555.4, L-shaped in the points)
add("M_PlinthW_Unit", rectG(-407.20, -405.60, 549.60, 555.40), 13.75, base=12.60, mat="MAT_MetalPanel",
    roofmat="MAT_MetalPanel")

# ---- entrance pavilion (world-aligned) and stone portal block ----
add("M_Pavilion", rectW(P_X0, P_X1, P_Y0, 138.50), 16.57)                     # p5-p95 16.52-16.62
add("M_Portal", rectW(-653.00, -642.50, P_Y0, 116.80), 17.54, base=16.57)      # p5-p95 17.48-17.69 (front 18.2)

# ---- west wing: stepped tiers ----
add("M_WWing_Step", rectG(-404.00, W_U0 + 0.1, W_V0, 555.30), 19.89)          # 19.85-19.89 (parapet 20.9)
add("M_WWing", rectG(W_U0, T_U0 + 0.1, W_V0, V_NW), 23.52)                     # NW strip / W corner 23.48-23.56
add("M_WWing_End", rectG(W_U0, -396.30, W_V0, 555.50), 24.85, base=23.52)      # 24.84-24.87
add("M_WWing_EndTop", rectG(W_U0 + 0.4, -396.30, 549.50, 555.50), 25.42, base=24.85)  # 25.38-25.47
add("M_WWing_Core", rectG(-396.30, T_U0 + 0.1, W_V0, 560.10), 24.85, base=23.52)
add("M_WWing_Upper", rectG(-396.10, T_U0 + 0.1, 545.60, 551.60), 26.79, base=24.85)  # 26.72-26.80 (p5-p50)
# export pass (review fix): the NW half of the W wing's upper roof, W of u -384.5, is one big NW-facing glass slope.
# 0.5 m v-slices of the points (u -394.5..-385.5, p75-p95 of the upper surface; the 23.3-23.5 returns under it are
# the floor seen through the glass): 27.15 at v 552-553 (a gutter deck at the 27.2 tier), a ridge 28.0-28.2 at
# v 553.5-554, then 27.45 (555), 26.7 (556), 26.4 (557), 25.65 (558), 25.4 (559). Fit: 27.2 at v 552.9 -> ridge 28.1
# at v 553.8 -> 25.3 at v 559.4 (a north-light sawtooth). E of u -384.5 the tier stays flat: 27.17 (p50) to v 555.4,
# then 26.8 to v 559.5 (u -384..-377.5 slices).
add("M_WWing_UpperN2", polyG([(-396.10, 551.60), (T_U0 + 0.1, 551.60), (T_U0 + 0.1, 555.40), (-384.50, 555.40),
                              (-384.50, 552.90), (-396.10, 552.90)]), 27.20, base=24.85)   # 27.14-27.22
add("M_WWing_UpperN", rectG(-384.50, T_U0 + 0.1, 555.40, 559.50), 26.78, base=24.85)  # 26.74-26.82
add("M_WWing_Glass", rectG(-396.10, -384.50, 552.90, 559.40), 28.10, base=24.85, mat="MAT_Limestone",
    roofmat="MAT_SkylightVaultGlass", urange=(-396.10, -384.50), prof=[(552.90, 27.20), (553.80, 28.10), (559.40, 25.30)])
# ridge: the 28.24 band starts at v 547.5 (v 547.0-547.5 slice: p95 27.1, max 28.3; v 546.5-547.0: 26.78 p50 / 26.83 p95)
add("M_WWing_Ridge", rectG(-396.10, T_U0 + 0.1, 547.50, 551.60), 28.24, base=26.79)   # 28.23-28.26 (p75 from v 547.5)

# ---- east wing: terrace + glazed greenhouse core ----
add("M_EWing", polyG([(E_U0, E_V0), (-364.0, E_V0), (-364.0, 520.30), (U_NE, 520.30), (U_NE, T_V0 + 0.1),
                      (E_U0, T_V0 + 0.1)]), 19.85)                                     # 19.80-19.93
# export pass (review fix): only the N bay is a greenhouse (Google top-down, S/SE obliques). The S bay is a limestone
# block with a membrane roof and a grey rooftop unit at the old "RidgeS" spot (DSM bump 25.2-25.4).
add("M_EWing_CoreS", rectG(EC_U0, EC_U1, EC_V0, 531.20), 23.05, base=19.85)            # 22.99-23.09
add("M_EWing_CoreN_W", rectG(EC_U0, -372.00, 531.20, EC_V1), 22.35, base=19.85)        # 22.02-22.38 slope foot
add("M_EWing_CoreN", rectG(-372.00, EC_U1, 531.20, EC_V1), 23.45, base=19.85)          # 23.04-23.69
add("M_EWing_RidgeS", rectG(-367.20, -364.60, 526.50, 531.20), 25.00, base=23.05, mat="MAT_MetalPanel",
    roofmat="MAT_MetalPanel")                                                            # rooftop unit 24.9-25.2
add("M_EWing_RidgeN", rectG(-366.00, -363.60, 531.20, EC_V1), 25.10, base=23.45)       # 25.0-25.2

# ---- tower ----
add("M_Tower", rectG(T_U0, T_U1, T_V0, V_NW), Z_LEDGE)
add("M_TowerTop", rectG(T_U0, T_U1, T_V0, T_V1), Z_TOWER, base=Z_LEDGE)               # 32.52-32.63
add("M_TowerTopN", rectG(-363.30, T_U1, T_V1 - 0.1, V_NW), Z_TOWER, base=Z_LEDGE)
# exhaust stack cluster on the NE edge of the tower roof: housing 34.5 and a row of stacks to ~37.5
add("M_StackHousing", rectG(-364.00, -360.50, 549.80, 558.40), 34.50, base=Z_TOWER, mat="MAT_Limestone",
    roofmat="MAT_MetalPanel")
for k, vc in enumerate((551.3, 553.5, 555.6, 557.6)):
    add(f"M_Stack_{k}", octG(-361.50, vc, 0.75), 37.40, base=34.50, mat="MAT_MetalDark", roofmat="MAT_MetalDark")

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
    "MAT_Limestone": ((0.72, 0.64, 0.50, 1), 0.85, 0.0),     # textured Indiana limestone (tan, matched to the CoL)
    "MAT_RoofMembrane": ((0.62, 0.61, 0.58, 1), 0.85, 0.0),  # light grey/white membrane roofs (3D imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # rooftop units, coping
    "MAT_MetalDark": ((0.30, 0.30, 0.31, 1), 0.5, 0.6),      # exhaust stacks
    "MAT_SkylightVaultGlass": ((0.55, 0.64, 0.66, 1), 0.1, 0.1),  # W wing north-light glass slope (facades.py colour)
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
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    z1 = vol["top"]
    bm = bmesh.new()
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    if "prof" in vol:
        # G-rect u0..u1 with a top that follows a v profile [(v, z), ...] (convex peak: the gable ends stay convex)
        u0, u1 = vol["urange"]
        pr = vol["prof"]
        At = [bm.verts.new((*G(u0, v), z)) for v, z in pr]
        Bt = [bm.verts.new((*G(u1, v), z)) for v, z in pr]
        a0, aN = bm.verts.new((*G(u0, pr[0][0]), z0)), bm.verts.new((*G(u0, pr[-1][0]), z0))
        b0, bN = bm.verts.new((*G(u1, pr[0][0]), z0)), bm.verts.new((*G(u1, pr[-1][0]), z0))
        tops = [bm.faces.new((At[i], Bt[i], Bt[i + 1], At[i + 1])) for i in range(len(pr) - 1)]
        bm.faces.new((a0, b0, bN, aN))
        bm.faces.new([a0, aN] + At[::-1])
        bm.faces.new([b0, bN] + Bt[::-1])
        bm.faces.new((a0, b0, Bt[0], At[0]))
        bm.faces.new((aN, bN, Bt[-1], At[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for ft in tops:
            ft.material_index = mats.index(vol["roofmat"])
    else:
        bot = [bm.verts.new((x, y, z0)) for x, y in ring]
        top = [bm.verts.new((x, y, z1)) for x, y in ring]
        bm.faces.new(bot[::-1])
        ft = bm.faces.new(top)
        n = len(ring)
        for i in range(n):
            bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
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
