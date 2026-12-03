# Henderson House (5000 Forbes Ave campus / OSM way/27591488) massing for CMU Sim.
# Re-runnable; rebuilds HENDERSON_HOUSE > HENDERSON_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/henderson_house.blend \
#       --python blender/reference/henderson_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/henderson_house/ref.json with
# src/fit.py, src/zgrid.py and src/demgrid.py (TH=29.2); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +29.2 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the long axis (ENE), v across it (NNW).
#       At 29.2 deg both long eave scanlines are flat to < 0.15 m over 40 m.
# Building (Henry Hornbostel, one of the original Carnegie Tech dormitories; gutted and rebuilt inside the kept
# two-storey fieldstone walls by RSH Architects 2003-04): a long hipped-roof bar. Fieldstone walls rise to a ledge
# at 34.5; the added upper storeys stand 0.45 m back from the stone face; a broad hipped roof (22.6 deg) overhangs
# them by ~1.3 m (long sides) / ~1.0 m (ends). Google 3D: grey rubble fieldstone below, red brick above, grey roof. Two small gabled wall dormers on the north slope near each hip, a
# flat-topped box (elevator/stair overrun) at the SE corner, a one-storey flat-roofed annex on the west end and a
# flat entrance canopy on the north side under the NE dormer.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "henderson_house", "HENDERSON_HOUSE", "HENDERSON_HOUSE_MASSING"

TH = 29.2
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


# ---------------- measured lines (grid G) ----------------
# Hipped roof. Long slopes: least-squares planes over u 236..255 give 0.419 (N) / 0.415 (S) = 22.6 deg, rms 0.03 /
# 0.07 m; they meet at v -647.00, z 42.22 (raw ridge points p50 42.12, p95 42.18: a rounded ridge cap).
# Eave edges (3rd-extreme of 1 m strips, z > 39): N -641.2..-641.4, S -652.6..-652.8; W u 225.6-225.8 (hip-plane
# fit reaches 39.8 at u 225.4); E u 265.9-266.0 (then a 0.9 m gap to Hamerschlag House's flat roof at 38.7).
# Eave z: raw points within 0.5 m of the long edges p50 39.81. Hip ends: plane fits 21.3 deg (W) / 20.0 deg (E),
# reaching ridge height at u 231.6 / 259.9; at the long slopes' 22.6 deg the ends would be 231.16 / 260.29, and the
# 0.5 m max grid along the ridge (v -647) shows 42.0 up to u 231.0 (W) and 261.0 (E): ridge ends 231.35 / 260.3.
# The 1 m DSM is the max of the raw points in each centred cell (src/dsmcheck.py: DSM - raw max median -0.01), so on
# these slopes it sits +0.19 m above the fitted planes (raw max - plane +0.205): the roof is kept on the points.
ROOF = dict(u0=225.45, u1=266.0, v0=-652.75, v1=-641.25, eave=39.80, soffit=39.55, ridge=42.18,
            ru0=231.35, ru1=260.3, rv=-647.0)

# Fieldstone base (the two kept storeys). Wall-face points (z 30.5-34.5) cluster at v -642.25..-642.0 (N) and
# -652.25..-652.0 (S); a horizontal ledge at z 34.4-34.8 shows under both eaves; E stone face u 265.3-265.5.
# W stone face hidden by the annex: taken 0.4 m outside the upper wall like the other three sides.
STONE = dict(u0=226.2, u1=265.45, v0=-652.1, v1=-642.1, top=34.5)
# Upper storeys (added 2004): wall-face points z 34.5-38.5 at v -642.75..-642.4 (N), -651.75..-651.5 (S),
# u 226.25-226.75 (W, z 33.5-35.5 above the annex), u 265.0-265.25 (E).
UPPER = dict(u0=226.6, u1=265.1, v0=-651.65, v1=-642.55)

# Gabled wall dormers on the north slope (one over each north entrance bay): the main eave is missing in front of
# them (ground returns at v -641.7), their gable ridge runs N-S at z 41.3 (peak u 231.1 / 260.8) with eaves ~40.65
# at the cheeks; roof edge v -642.2; the ridge dies into the main slope at v -644.85.
DORMERS = [("M_Dormer_NW", 229.5, 232.7), ("M_Dormer_NE", 259.25, 262.45)]
DORM = dict(v_front=-642.2, v_back=-645.3, eave=40.65, ridge=41.30, base=39.0)

# SE box (elevator / stair overrun; the elevator was added in 2004): flat top, rim 42.0 (interior 41.6-41.7),
# flush with the upper walls on S (v -651.65) and E (u 265.1); W face u 261.6, N face v -648.95. The main eave is
# cut in front of it (only z 34.4 ledge returns at v -652.0..-652.3 there).
SEBOX = dict(u0=261.6, u1=265.1, v0=-651.65, v1=-648.95, base=34.4, top=42.0)

# Two small stacks (chimneys / vent stacks) on the south slope: raw points 0.6-1.0 m above the plane, tops 41.8-42.05.
STACKS = [("M_Stack_W", 234.95, 235.6, -650.15, -649.35, 42.02), ("M_Stack_E", 249.5, 250.15, -650.2, -649.5, 42.02)]

# West annex: one storey, flat roof 32.2 (p50 32.18 over 95 points, p5-p95 32.08-32.23), u 222.2 .. the stone wall,
# v -651.9..-648.0. (North of it, v -648..-646, u 220.3-225.3: sparse returns at 31.1-31.9 (4.6 pts/m2 vs 12-18 on
# roofs): an open trellis or vegetation, not modelled.)
ANNEX = dict(u0=222.2, u1=STONE["u0"] + 0.1, v0=-651.9, v1=-648.0, top=32.2)

# North entrance under the NE dormer: flat, z p50 31.41 (p25-p75 31.31-31.53, 401 points, 17.8 pts/m2),
# u 258.4..263.9 from the stone wall out to v -635.8; beyond it a rough 29.9-32.2 surface (shrubs / trees) runs on
# north to v -627 (not modelled). Export pass (review defect 1): this is a RAISED ENTRANCE LANDING at the first floor
# (31.4), not an overhead canopy over a ground-level door: Google top-down (Dec 2026, viewed only) shows an uncovered
# flight of treads at the wall foot under the NE dormer, which a 6.4 m-deep canopy would hide; the top is exactly the
# first-floor level. The treads sit in the 1.5 m gap between the landing and Hamerschlag House's west wall (the
# top-down shows them against that wall), and the lidar agrees: returns at 30.2-30.6 at u 264-265, v -640.5 and a DSM
# 1.2-1.3 m over the DEM at u 265, v -638..-639 (rising toward the wall), nothing 1.5 m over grade further north.
# Modelled as a solid landing from grade to 31.45 (stone sides, cast-stone paving) with a straight stair along its
# east side (u 263.9-265.3) rising south from the walk (v -635.8) to a top strip at v -641.0..the wall; the door moves
# up to the first floor in the dormer bay (facades.py). The landing footprint and top are unchanged.
CANOPY = dict(u0=258.4, u1=263.9, v0=STONE["v1"] - 0.1, v1=-635.8, base=31.05, top=31.45)
LANDING = dict(u0=258.4, u1=263.9, v0=STONE["v1"] - 0.1, v1=-635.8, top=31.45,
               su0=263.9, su1=265.3, sv_top=-641.0, n_riser=19)   # stair: u su0..su1, treads v1 -> sv_top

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
    "MAT_Fieldstone": ((0.47, 0.45, 0.42, 1), 0.95, 0.0),    # kept two-storey fieldstone walls (grey rubble, Google 3D)
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.9, 0.0),       # added upper storey + wall dormers + SE box: red brick
    "MAT_RoofShingle": ((0.36, 0.35, 0.34, 1), 0.85, 0.0),   # hipped roof: grey (asphalt shingle or slate: facade pass)
    "MAT_WhiteMetal": ((0.85, 0.85, 0.83, 1), 0.5, 0.3),     # the two roof stacks read white in Google 3D
    "MAT_Soffit": ((0.80, 0.78, 0.74, 1), 0.85, 0.0),        # eave underside
    "MAT_RoofMembrane": ((0.62, 0.62, 0.60, 1), 0.85, 0.0),  # flat roofs (annex, canopy, SE box)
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


def add_mesh(name, verts, faces, mats, face_mats=None, zinfo=None):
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


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ---- fieldstone base + upper storeys ----
add_box("M_Stone", rect(STONE["u0"], STONE["u1"], STONE["v0"], STONE["v1"]), "ground", STONE["top"],
        "MAT_Fieldstone")
add_box("M_Upper", rect(UPPER["u0"], UPPER["u1"], UPPER["v0"], UPPER["v1"]), STONE["top"] - 0.1,
        ROOF["soffit"] + 0.05, "MAT_BrickRed")

# ---- hipped roof (closed: soffit, fascia, 2 trapezoid slopes, 2 hip triangles) ----
R = ROOF
eg = [(R["u0"], R["v0"]), (R["u1"], R["v0"]), (R["u1"], R["v1"]), (R["u0"], R["v1"])]   # SW SE NE NW
verts = [(*G(u, v), R["soffit"]) for u, v in eg] + [(*G(u, v), R["eave"]) for u, v in eg] + \
        [(*G(R["ru0"], R["rv"]), R["ridge"]), (*G(R["ru1"], R["rv"]), R["ridge"])]
#  0-3 soffit SW SE NE NW, 4-7 eave SW SE NE NW, 8 ridge W, 9 ridge E
faces = [[3, 2, 1, 0],                       # soffit
         [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],   # fascia
         [4, 5, 9, 8],                       # south slope
         [6, 7, 8, 9],                       # north slope
         [5, 6, 9],                          # east hip
         [7, 4, 8]]                          # west hip
add_mesh("M_Roof", verts, faces, ["MAT_RoofShingle", "MAT_Soffit"], [1, 0, 0, 0, 0, 0, 0, 0, 0])

# ---- north wall dormers (gable ridge running N-S) ----
D = DORM
for nm, u0, u1 in DORMERS:
    uc = 0.5 * (u0 + u1)
    sec = [(u0, D["base"]), (u1, D["base"]), (u1, D["eave"]), (uc, D["ridge"]), (u0, D["eave"])]
    verts = [(*G(u, D["v_front"]), z) for u, z in sec] + [(*G(u, D["v_back"]), z) for u, z in sec]
    faces = [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5]]
    fm = [0, 0]
    for i in range(5):
        faces.append([i, 5 + i, 5 + (i + 1) % 5, (i + 1) % 5])
        fm.append(1 if i in (2, 3) else 0)   # the two gable-roof slopes
    add_mesh(nm, verts, faces, ["MAT_BrickRed", "MAT_RoofShingle"], fm)

# ---- SE overrun box ----
add_box("M_SE_Box", rect(SEBOX["u0"], SEBOX["u1"], SEBOX["v0"], SEBOX["v1"]), SEBOX["base"], SEBOX["top"],
        "MAT_BrickRed", "MAT_RoofMembrane")

# ---- stacks ----
for nm, u0, u1, v0, v1, top in STACKS:
    add_box(nm, rect(u0, u1, v0, v1), 40.4, top, "MAT_WhiteMetal")

# ---- west annex ----
add_box("M_Annex_W", rect(ANNEX["u0"], ANNEX["u1"], ANNEX["v0"], ANNEX["v1"]), "ground", ANNEX["top"],
        "MAT_Fieldstone", "MAT_RoofMembrane")

# ---- NE raised entrance landing (solid, grade -> 31.45) + its stair (review defect 1) ----
if "MAT_CastStone" not in bpy.data.materials:        # normally made by facades.py; placeholder for a bare massing run
    _m = bpy.data.materials.new("MAT_CastStone")
    _m.diffuse_color = (0.80, 0.77, 0.69, 1)
    _m.use_backface_culling = True
LD = LANDING
add_box("M_Landing_N", [(LD["u0"], LD["v0"]), (LD["su1"], LD["v0"]), (LD["su1"], LD["sv_top"]), (LD["u1"], LD["sv_top"]),
                        (LD["u1"], LD["v1"]), (LD["u0"], LD["v1"])], "ground", LD["top"],
        "MAT_Fieldstone", "MAT_CastStone")
_fx, _fy = G(0.5 * (LD["su0"] + LD["su1"]), LD["v1"] + 0.5)        # the walk at the stair foot (nearest DEM cell)
_zw = DZ[int(round((_fy - Y0) / C)) * NX + int(round((_fx - X0) / C))]
_nt = LD["n_riser"] - 1                                           # treads; the last riser lands on the landing
_run = (LD["v1"] - LD["sv_top"]) / _nt
_rise = (LD["top"] - _zw) / LD["n_riser"]
for i in range(1, _nt + 1):                                       # each tread a closed block, 1 m under the walk -> its top
    add_box(f"M_Stair_N_{i:02d}", rect(LD["su0"], LD["su1"], LD["v1"] - i * _run, LD["v1"] - (i - 1) * _run),
            _zw - 1.0, _zw + i * _rise, "MAT_Fieldstone", "MAT_CastStone")
STAIR = dict(zw=_zw, run=_run, rise=_rise, n=_nt)
print("STAIR", STAIR)

# ---- eave notches (facade pass): the main eave is missing in front of both wall dormers (ground returns at v -641.7)
# and in front of the SE box on its S and E sides (only the 34.4 ledge returns there). Cut M_Roof with boxes whose back
# faces sit just inside the dormer / box volumes, so no cut face is coplanar with a dormer or box face.
NOTCHES = [(u0, u1, -640.9, -642.3, 39.0, 41.0) for _, u0, u1 in DORMERS] + \
          [(SEBOX["u0"] + 0.05, R["u1"] + 0.3, R["v0"] - 0.3, SEBOX["v1"] - 0.05, 39.0, 42.6)]


def cut_roof(ob, boxes):
    cutters = []
    for k, (u0, u1, v0, v1, z0, z1) in enumerate(boxes):
        u0, u1, v0, v1 = min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1)
        ring = [G(u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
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
    for c in cutters:
        me = c.data
        bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.meshes.remove(me)
    built[:] = [b for b in built if not b[0].startswith("_cut")]


cut_roof(bpy.data.objects["M_Roof"], NOTCHES)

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
