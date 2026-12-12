# Pittsburgh Athletic Association clubhouse (4215 Fifth Ave, Benno Janssen / Janssen & Abbott, 1909-1911) massing for
# CMU Sim. Re-runnable; rebuilds PITTSBURGH_ATHLETIC_ASSOCIATION > PITTSBURGH_ATHLETIC_ASSOCIATION_MASSING and saves:
#   blender -b blender/pittsburgh_athletic_association.blend --python blender/reference/pittsburgh_athletic_association/src/massing.py
# Every number below is measured from the USGS 3DEP 2024 lidar points in ref.json (src/fit_edges.py, src/grid.py; see
# NOTES.md). Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +43.45 deg (CCW) from world: x = u cos - v sin, y = u sin + v cos.
#       u runs along Fifth Avenue (toward NE / Lytton Ave), v across the block (toward NW / the Oaklander Hotel).
#       At 43.45 deg the eave lines are flat to < 0.1 m over 50 m (the OSM outline, way/220387395, sits at ~43.8 deg).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "pittsburgh_athletic_association", "PITTSBURGH_ATHLETIC_ASSOCIATION"
COLL = TOP + "_MASSING"

TH = 43.45
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ---------------- measured lines (grid G) ----------------
# Eave = outer edge of the main cornice (roof points z 29.6-30.2, p1 per 6 m slice): SE (Fifth Ave) v 509.45,
# SW (Bigelow Blvd) u -594.1, NE (Lytton Ave) u -533.4, NW (back) v 541.0 at the corners.
E_SW, E_NE, E_SE, E_NW = -594.10, -533.40, 509.45, 541.00
# Wall face (outermost wall returns, z 11-29, p1/p99): SE 510.55, SW -593.0, NE -534.55, NW 539.9 (corners).
# The cornice therefore projects 1.05-1.15 m on every side.
W_SW, W_NE, W_SE, W_NW = -593.00, -534.55, 510.55, 539.90
Z_CORNICE_TOP = 30.00   # crown at the eave 29.8-29.9, gutter line 30.0-30.1 (points v 509.5-510.3)
Z_CORNICE_BOT = 28.40   # facade pass: modillion cornice + attic frieze; lidar has no soffit returns (estimate)
# Hip roof (red clay tile): least-squares planes through the roof points (z > 30.2, rms 0.03-0.04 m) give slope 0.658
# (33.3 deg) on SE, SW and NE alike, z 30.1 at 0.73-0.77 m inside the eave and 34.9 at 8.01-8.04 m; the back (NW)
# slope, sliced at 0.5 m, matches (34.4 at v 533.75, 31.4 at 538.25, 30.0 at 540.2). Ridge / curb flat at 34.92-35.02.
CORNICE_IN = 0.58       # the tile slope leaves the cornice top (30.0) 0.58 m inside the eave
Z_RIDGE = 34.95
HIP_IN = 8.10
# Sunken flat deck behind the front ridge (points p50 33.91 / p90 34.06 over v 519-526, u -586..-542); the curb
# behind the front ridge is ~1 m wide (p90 34.3-34.5 to v 518.5).
DECK = (-585.60, -542.10, 518.50, 526.70)
Z_DECK = 33.90
# Rear light slots: between the hipped main block and the rear service wing the upper floors stop at v 538.7 and the
# lidar drops to a low roof at 18.8-19.3 (u -582.0..-580.2 and -548.6..-545.7, v 538.7..541.9).
SLOT_W = (-582.00, -580.20)
SLOT_E = (-548.60, -545.70)
SLOT_V0, SLOT_V1, Z_SLOT = 538.70, 541.90, 19.00
# Rear service wing (centre of the back, flat roof 36.1-36.2): u -580.2..-548.6; its back wall (wall returns z 13-37 at
# v 542.0) with coping out to v 542.9-543.2; 1 m clear of the Oaklander Hotel podium (OSM v 543.9, roof 18-20).
WING = (-580.20, -548.60, 531.70, 542.90)
Z_WING = 36.10
# Penthouse (cream, windows; Google 3D): u -576.9..-551.3, v 526.4..540.8 (0.5 m p90 grid), low gable roof along u,
# eaves 40.5 (DSM 40.6 at v 527, 40.4-40.6 at v 540), ridge 41.9 at v 533.5 (DSM 41.8-41.9).
PH = (-576.90, -551.30, 526.40, 540.80)
Z_PH_EAVE, Z_PH_RIDGE, V_PH_RIDGE = 40.50, 41.90, 533.50

V = []


def add(name, ring, top, base="ground", mat="MAT_Limestone", roofmat="MAT_RoofMembrane", **kw):
    d = dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
             roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- main block: walls, cornice slab, hip roof ----
body = [(W_SW, W_SE), (W_NE, W_SE), (W_NE, W_NW), (SLOT_E[1], W_NW), (SLOT_E[1], SLOT_V0), (SLOT_W[0], SLOT_V0),
        (SLOT_W[0], W_NW), (W_SW, W_NW)]
add("M_Body", body, Z_CORNICE_BOT)
cornice = [(E_SW, E_SE), (E_NE, E_SE), (E_NE, E_NW), (SLOT_E[1], E_NW), (SLOT_E[1], SLOT_V0), (SLOT_E[0], SLOT_V0),
           (SLOT_E[0], E_NW), (SLOT_W[1], E_NW), (SLOT_W[1], SLOT_V0), (SLOT_W[0], SLOT_V0), (SLOT_W[0], E_NW),
           (E_SW, E_NW)]
add("M_Cornice", cornice, Z_CORNICE_TOP, base=Z_CORNICE_BOT, roofmat="MAT_Limestone")
V.append(dict(kind="hip", name="M_HipRoof", base=Z_CORNICE_TOP))
# low roofs in the two rear slots (built from the ground so the volume stays closed)
add("M_SlotW", rectG(SLOT_W[0], SLOT_W[1], SLOT_V0, SLOT_V1), Z_SLOT)
add("M_SlotE", rectG(SLOT_E[0], SLOT_E[1], SLOT_V0, SLOT_V1), Z_SLOT)

# ---- rear service wing + rooftop tiers ----
add("M_RearWing", rectG(*WING), Z_WING, mat="MAT_PaintedMasonry")
# side tiers flanking the penthouse (DSM 38.6-38.9 over v 527.5-531.5), their lower back steps (36.7-37.5) and the
# shelves behind them (35.2-35.5 over v 534-538, where a plain hip would be at 32)
add("M_TierW", rectG(-582.80, -576.60, 527.30, 531.70), 38.80, base=Z_DECK, mat="MAT_PaintedMasonry")
add("M_TierW_Step", rectG(-582.80, -576.60, 531.70, 533.70), 37.10, base=Z_DECK, mat="MAT_PaintedMasonry")
add("M_TierW_Shelf", rectG(-582.20, -580.00, 533.70, 538.40), 35.30, base=Z_CORNICE_TOP, mat="MAT_PaintedMasonry")
add("M_TierE", rectG(-551.30, -544.80, 527.00, 531.70), 38.80, base=Z_DECK, mat="MAT_PaintedMasonry")
add("M_TierE_Step", rectG(-551.30, -544.80, 531.70, 533.70), 37.10, base=Z_DECK, mat="MAT_PaintedMasonry")
add("M_TierE_Shelf", rectG(-548.80, -545.00, 533.70, 538.30), 35.30, base=Z_CORNICE_TOP, mat="MAT_PaintedMasonry")
V.append(dict(kind="gable", name="M_Penthouse", base=Z_DECK, mat="MAT_PaintedMasonry", roofmat="MAT_RoofMembrane"))
# front projections of the penthouse (stair / elevator heads; 0.5 m p90 grid): 40.9, 40.7 and a 37.0 base
add("M_PH_FrontE", rectG(-562.10, -555.90, 520.80, 526.60), 40.90, base=Z_DECK, mat="MAT_PaintedMasonry")
add("M_PH_FrontW", rectG(-566.60, -563.60, 523.30, 526.60), 40.70, base=Z_DECK, mat="MAT_PaintedMasonry")
add("M_PH_FrontW2", rectG(-563.60, -562.10, 526.00, 526.60), 40.70, base=Z_DECK, mat="MAT_PaintedMasonry")
add("M_PH_FrontLow", rectG(-567.20, -562.10, 521.30, 526.00), 37.00, base=Z_DECK, mat="MAT_PaintedMasonry")
# mechanical units / duct runs on the deck (0.5 m p90 grid)
MU = dict(base=Z_DECK, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_RoofUnit_A", rectG(-555.20, -546.80, 519.40, 522.00), 36.50, **MU)
add("M_RoofUnit_B", rectG(-555.20, -546.80, 523.00, 525.40), 36.50, **MU)
add("M_RoofUnit_C", rectG(-575.60, -570.40, 519.40, 524.30), 35.90, **MU)        # unit + duct run (p90 35-35.9)
add("M_RoofUnit_C2", rectG(-571.60, -570.40, 519.60, 525.90), 35.80, **MU)
add("M_RoofUnit_D", rectG(-570.20, -567.40, 522.70, 526.20), 35.80, **MU)
add("M_RoofUnit_E", rectG(-561.60, -557.40, 519.30, 520.80), 35.60, **MU)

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
    "MAT_Limestone": ((0.80, 0.77, 0.70, 1), 0.8, 0.0),       # shared name: pale limestone / terracotta walls, cornice
    "MAT_RoofTileRed": ((0.50, 0.24, 0.17, 1), 0.85, 0.0),    # shared name: red clay tile hip roof (Google 3D)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),    # shared name: pale flat decks (Google 3D)
    "MAT_PaintedMasonry": ((0.84, 0.81, 0.74, 1), 0.9, 0.0),  # shared name: cream penthouse / rear wing walls
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),      # shared name: rooftop units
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
    """verts in world xyz, faces as index tuples (CCW seen from outside), face_mats material names"""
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


def build_hip(vol):
    """hip frustum from the cornice (slope start CORNICE_IN inside the eave) to the ridge curb, with the sunken deck"""
    z0 = vol["base"]
    b = (E_SW + CORNICE_IN, E_NE - CORNICE_IN, E_SE + CORNICE_IN, E_NW - CORNICE_IN)
    r = (E_SW + HIP_IN, E_NE - HIP_IN, E_SE + HIP_IN, E_NW - HIP_IN)
    verts = [(*G(u, v), z0) for u, v in rectG(*b)] + [(*G(u, v), Z_RIDGE) for u, v in rectG(*r)] \
        + [(*G(u, v), Z_RIDGE) for u, v in rectG(*DECK)] + [(*G(u, v), Z_DECK) for u, v in rectG(*DECK)]
    faces, mats = [(3, 2, 1, 0)], ["MAT_Limestone"]
    for i in range(4):
        j = (i + 1) % 4
        faces.append((i, j, 4 + j, 4 + i)); mats.append("MAT_RoofTileRed")            # tile slopes
        faces.append((4 + i, 4 + j, 8 + j, 8 + i)); mats.append("MAT_RoofTileRed")    # ridge curb / back flat
        faces.append((8 + i, 8 + j, 12 + j, 12 + i)); mats.append("MAT_RoofMembrane")  # deck well walls
    faces.append((12, 13, 14, 15)); mats.append("MAT_RoofMembrane")                   # deck
    ob = make_object(vol["name"], verts, faces, mats, z0, Z_RIDGE)
    # cut the two rear slots out of the back slope
    bm = bmesh.new()
    for u0, u1 in (SLOT_W, SLOT_E):
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]:
            u = u0 if v.co.x < 0 else u1
            w = SLOT_V0 if v.co.y < 0 else SLOT_V1 + 5
            v.co = (*G(u, w), z0 - 1 if v.co.z < 0 else Z_RIDGE + 1)
    cme = bpy.data.meshes.new("_slot_cutter")
    bm.to_mesh(cme)
    bm.free()
    cut = bpy.data.objects.new("_slot_cutter", cme)
    bpy.context.scene.collection.objects.link(cut)
    mod = ob.modifiers.new("slots", "BOOLEAN")
    mod.operation, mod.object, mod.solver = "DIFFERENCE", cut, "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    old = ob.data
    ob.data = new
    new.name = vol["name"]
    bpy.data.meshes.remove(old)
    bpy.data.objects.remove(cut, do_unlink=True)
    bpy.data.meshes.remove(cme)
    return ob


def build_gable(vol):
    """penthouse: box to Z_PH_EAVE with a low gable along u (ridge at V_PH_RIDGE)"""
    u0, u1, v0, v1 = PH
    z0 = vol["base"]
    prof = [(v0, z0), (v1, z0), (v1, Z_PH_EAVE), (V_PH_RIDGE, Z_PH_RIDGE), (v0, Z_PH_EAVE)]   # (v, z), CCW
    verts = [(*G(u0, v), z) for v, z in prof] + [(*G(u1, v), z) for v, z in prof]
    faces = [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)]
    mats = [vol["mat"], vol["mat"]]
    for i in range(5):
        j = (i + 1) % 5
        faces.append((i, j, 5 + j, 5 + i))
        mats.append(vol["roofmat"] if i in (2, 3) else vol["mat"])
    return make_object(vol["name"], verts, faces, mats, z0, Z_PH_RIDGE)


built = []
for vol in V:
    ob = {"prism": build_prism, "hip": build_hip, "gable": build_gable}[vol["kind"]](vol)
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
