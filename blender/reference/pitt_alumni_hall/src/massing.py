# Alumni Hall, University of Pittsburgh (former Pittsburgh Masonic Temple, 4227 Fifth Ave; Benno Janssen /
# Janssen & Abbott, 1914-1915) massing for CMU Sim. Not CMU (cmu:false). NOT the CMU hero `alumni_hall`.
# Re-runnable; rebuilds PITT_ALUMNI_HALL > PITT_ALUMNI_HALL_MASSING, runs the lidar check and saves:
#   blender -b blender/pitt_alumni_hall.blend --python blender/reference/pitt_alumni_hall/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json (src/fit_edges.py, src/grid.py and the
# probes quoted in NOTES.md). Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +43.5 deg (CCW) from world: x = u cos - v sin, y = u sin + v cos.
#       u runs along Fifth Avenue (toward NE / Tennyson Ave), v across the block (toward NW / the rear lot).
#       At 43.5 deg all four eave lines are flat to < 0.1 m over their length (slopes -0.05 .. -0.16 deg).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "pitt_alumni_hall", "PITT_ALUMNI_HALL"
COLL = TOP + "_MASSING"

TH = 43.5
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ---------------- measured lines (grid G) ----------------
# Eave = outer edge of the main cornice / raking cornices (roof points z 38-60, p1/p99 per 4 m slice):
# SW (Lytton Ave gable end) u -503.04, NE (Tennyson Ave gable end) u -441.13, SE (Fifth Ave) v 518.10, NW (rear) 555.70.
E_SW, E_NE, E_SE, E_NW = -503.04, -441.13, 518.10, 555.70
# Rusticated base (z 11-19 wall returns, p50 per 1 m of z): SW -502.25, NE -441.85, SE 518.85, NW 554.85.
# Its top (water table / base cornice, points z 20-21 spread out to the eave line) at ~20.6.
B_SW, B_NE, B_SE, B_NW = -502.25, -441.85, 518.85, 554.85
Z_BASE_TOP = 20.60
# Upper order (giant engaged columns + wall, z 21-35, p50): SW -501.05, NE -442.90, SE 519.95, NW (plain) 553.75.
# The lidar sees the wall between the columns more than the round column fronts; facade pass decides the split.
U_SW, U_NE, U_SE, U_NW = -501.05, -442.90, 519.95, 553.75
# Entablature + cornice: no wall returns between z 35 and 41; points at z 41-42 already sit 0.2-0.4 m inside the eave
# (NE -441.38, SE 518.48), so the projecting crown starts at ~40.6. Cornice top / gutter flat at 42.65 (p50 42.62-42.67
# over v 518.0-518.75 and 555.0-555.7).
Z_CORNICE_BOT, Z_CORNICE_TOP = 40.60, 42.65
# Gable roof, ridge along u. Least-squares planes through the roof points (u -497..-447): SE z = 0.3885 v - 158.786
# (rms 0.03), NW z = -0.3937 v + 261.211 -> ridge v 536.94, z 49.81 (21.5 deg pitch). Slope starts 0.65 m inside the eave.
V_RIDGE, Z_RIDGE = 536.94, 49.81
V_SLOPE_SE, V_SLOPE_NW = 518.75, 555.05
Z_SLOPE_SE = 0.3885 * V_SLOPE_SE - 158.786     # 42.75
Z_SLOPE_NW = -0.3937 * V_SLOPE_NW + 261.211    # 42.69
# Rear annex (flat roofs, behind the base on the NW side): W block u -495.8..-485.2 (roof 21.0, back 560.4),
# middle u -485.2..-460.3 (roof 18.45, back 559.8), E block u -460.3..-448.6 (roof 21.0, back 560.3).
ANX_W = (-495.80, -485.20, B_NW, 560.40, 21.00)
ANX_M = (-485.20, -460.30, B_NW, 559.80, 18.45)
ANX_E = (-460.30, -448.60, B_NW, 560.30, 21.00)

V = []


def add(name, ring, top, base="ground", mat="MAT_Limestone", roofmat="MAT_Limestone", **kw):
    d = dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
             roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- temple block ----
add("M_Base", rectG(B_SW, B_NE, B_SE, B_NW), Z_BASE_TOP)
add("M_Order", rectG(U_SW, U_NE, U_SE, U_NW), Z_CORNICE_BOT, base=Z_BASE_TOP - 0.3)
V.append(dict(kind="gable", name="M_CorniceRoof", base=Z_CORNICE_BOT))

# ---- acroteria (points >0.35 m above the roof planes) ----
# corner acroteria ~1.5 x 1.1 m, top 44.9-45.0, inset 0.5-1.5 m from the eave corners
ACRO = dict(base=Z_CORNICE_TOP - 0.2, mat="MAT_Limestone", roofmat="MAT_Limestone")
add("M_Acro_S", rectG(-502.60, -501.10, 518.55, 519.65), 44.90, **ACRO)
add("M_Acro_W", rectG(-502.55, -501.05, 554.00, 555.40), 44.95, **ACRO)
add("M_Acro_E", rectG(-443.30, -441.65, 518.40, 519.75), 45.00, **ACRO)
add("M_Acro_N", rectG(-442.85, -441.60, 554.05, 555.35), 44.90, **ACRO)
# apex acroteria (palmette blocks) at both ridge ends: u width 1.5-2.5 m, v 535.3-538.5, top 52.0-52.1
add("M_Acro_ApexSW", rectG(-502.65, -501.10, 535.35, 538.45), 52.05, base=Z_RIDGE - 2.5, mat="MAT_Limestone")
add("M_Acro_ApexNE", rectG(-443.00, -441.40, 535.30, 538.40), 52.00, base=Z_RIDGE - 2.5, mat="MAT_Limestone")

# ---- roof furniture ----
CU = dict(mat="MAT_CopperRoof", roofmat="MAT_CopperRoof")
# green copper ventilator just inside the NE apex (u -445.8..-443.6, v 535.7..538.4, top 51.55)
add("M_Vent_NE", rectG(-445.85, -443.55, 535.70, 538.40), 51.50, base=Z_RIDGE - 2.0, **CU)
# two copper-clad boxes on the rear slope near the ends (top 47.85 / 47.90)
add("M_RoofBox_W", rectG(-499.20, -496.25, 545.65, 548.95), 47.80, base=44.0, **CU)
add("M_RoofBox_E", rectG(-447.90, -445.05, 545.70, 548.85), 47.85, base=44.0, **CU)
# small white vents just behind the ridge (tops 49.7-50.2)
WM = dict(base=47.5, mat="MAT_WhiteMetal", roofmat="MAT_WhiteMetal")
add("M_RidgeVent_1", rectG(-488.35, -486.90, 539.45, 540.30), 49.70, **WM)
add("M_RidgeVent_2", rectG(-482.00, -480.10, 538.90, 540.80), 50.20, **WM)
add("M_RidgeVent_3", rectG(-477.85, -476.50, 539.30, 540.60), 49.80, **WM)
add("M_RidgeVent_4", rectG(-474.35, -472.40, 538.85, 540.80), 50.15, **WM)
add("M_RidgeVent_5", rectG(-464.05, -462.20, 539.30, 540.30), 49.70, **WM)

# ---- rear annex ----
for nm, (u0, u1, v0, v1, zt) in (("M_Annex_W", ANX_W), ("M_Annex_Mid", ANX_M), ("M_Annex_E", ANX_E)):
    add(nm, rectG(u0, u1, v0 - 0.3, v1), zt, mat="MAT_CreamBrick", roofmat="MAT_RoofMembraneDark")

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
    "MAT_Limestone": ((0.80, 0.77, 0.70, 1), 0.8, 0.0),         # shared name: grey-cream limestone temple walls
    "MAT_RoofTileRed": ((0.43, 0.22, 0.17, 1), 0.8, 0.0),       # shared name: dull red-brown gable roof (Google 3D)
    "MAT_CopperRoof": ((0.36, 0.55, 0.47, 1), 0.6, 0.3),        # shared name: verdigris ventilators / roof boxes
    "MAT_WhiteMetal": ((0.88, 0.88, 0.86, 1), 0.5, 0.3),        # shared name: small white ridge vents
    "MAT_CreamBrick": ((0.80, 0.76, 0.66, 1), 0.8, 0.0),        # shared name (Hamerschlag, Porter): pale grey-cream rear annex brick (SV Nov 2020; review defect 3)
    "MAT_RoofMembraneDark": ((0.18, 0.18, 0.19, 1), 0.9, 0.0),  # shared name: annex flat roofs (dark in Google 3D)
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


def make_object(name, verts, faces, face_mats, z_base, z_top):
    """verts in world xyz, faces as index tuples, face_mats material names; normals recalculated outward"""
    mats = []
    for fm in face_mats:
        if fm not in mats:
            mats.append(fm)
    bm = bmesh.new()
    bv = [bm.verts.new(v) for v in verts]
    for f, fm in zip(faces, face_mats):
        bf = bm.faces.new([bv[i] for i in f])
        bf.material_index = mats.index(fm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z_base, 2), round(z_top, 2)
    coll.objects.link(ob)
    return ob


def build_prism(vol):
    ringG = list(vol["poly"])
    if signed_area(ringG) < 0:
        ringG = ringG[::-1]
    ring = [G(u, v) for u, v in ringG]
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    z1 = vol["top"]
    n = len(ring)
    verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    mats = [vol["mat"], vol["roofmat"]]
    for i in range(n):
        faces.append((i, (i + 1) % n, n + (i + 1) % n, n + i))
        mats.append(vol["mat"])
    return make_object(vol["name"], verts, faces, mats, z0, z1)


def build_gable(vol):
    """cornice band + gable roof as one closed prism along u: profile in (v, z), extruded from E_SW to E_NE"""
    z0 = vol["base"]
    prof = [(E_SE, z0), (E_NW, z0), (E_NW, Z_CORNICE_TOP), (V_SLOPE_NW, Z_SLOPE_NW), (V_RIDGE, Z_RIDGE),
            (V_SLOPE_SE, Z_SLOPE_SE), (E_SE, Z_CORNICE_TOP)]
    n = len(prof)
    verts = [(*G(E_SW, v), z) for v, z in prof] + [(*G(E_NE, v), z) for v, z in prof]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    mats = ["MAT_Limestone", "MAT_Limestone"]          # the two gable ends: pediment faces
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        mats.append("MAT_RoofTileRed" if i in (3, 4) else "MAT_Limestone")
    return make_object(vol["name"], verts, faces, mats, z0, Z_RIDGE)


built = []
for vol in V:
    ob = {"prism": build_prism, "gable": build_gable}[vol["kind"]](vol)
    built.append((vol["name"], ob["z_base"], ob["z_top"]))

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
