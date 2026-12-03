# Resnik House (5125 Margaret Morrison St, OSM way/27591352) massing for CMU Sim.
# Re-runnable; rebuilds RESNIK_HOUSE > RESNIK_HOUSE_MASSING, runs the lidar check and saves the .blend:
#   blender -b blender/resnik_house.blend --python blender/reference/resnik_house/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/resnik_house/ref.json with
# src/zgrid.py, src/prof.py and src/lidar_probe.py (TH=-15.9); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -15.9 deg (CW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs along the long bar (ESE), v across it (NNE, toward the
#       stadium). At -15.9 deg the bar's roof-edge scanlines are flat to < 0.2 m over 44 m.
# Motif (lidar sections + Google 3D): the pavilions, the north wing and the octagon have outer brick walls that stop
# at a cornice ledge at z 30.45, a top storey set back ~1-2 m to eaves at 33.35-34.45, then low hip/gable roofs
# (pitch ~15 deg). The long bar has a plain flat roof at 33.15 with no ledge on its long faces.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "resnik_house", "RESNIK_HOUSE", "RESNIK_HOUSE_MASSING"

TH = -15.9
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


def octG(cu, cv, apothem):
    """regular octagon with flats facing +-u / +-v (as the lidar and OSM outline show)"""
    R = apothem / math.cos(math.radians(22.5))
    return [G(cu + R * math.cos(math.radians(22.5 + 45 * k)), cv + R * math.sin(math.radians(22.5 + 45 * k)))
            for k in range(8)]


# ---------------- measured lines (grid G) ----------------
Z_LEDGE = 30.45       # cornice ledge on every pavilion / wing / octagon wall (30.39-30.53 all round)

# Long bar (5 storeys of rooms; Edge Cafe at ground level). Flat roof p50 33.15-33.18 over v -146.7..-132.75 at every
# u (scanlines every 3 m); wall returns: S face p50 v -146.8 (z 23-29), N face p50 v -132.55.
# West end: outer wall u 489.2 to the ledge (30.5 over u 489.2-489.9), roof from u 489.9.
# East end: roof stops at u 533.25 south of v -142.6 (round tower recess), joins the wing / connector north of it.
B_W, B_WL, B_E, B_S, B_N, Z_BAR = 489.9, 489.2, 533.25, -146.95, -132.6, 33.15

# West pavilion (hip roof, protrudes north of the bar): upper storey u 487.6-495.2 v -139.2..-127.5, eaves 34.45,
# ridge 35.45 along v at u 491.4 from v -135.5 to -131.2 (rows: p50 35.40 at u 491.5, 34.45 at u 487.6 / 495.1;
# 34.4 at v -139.1 / -127.6). Outer walls: ledge to u 486.6 (W) and v -126.6 (N), east ledge to u 496.0.
PW = dict(u0=487.6, u1=495.2, v0=-139.2, v1=-127.5, eave=34.45, ridge=35.45, ru=491.4, rv0=-135.5, rv1=-131.2)
PW_OUT = (486.6, 496.0, -139.2, -126.6)

# North wing (gable roof, ridge along v): outer walls u 532.3-541.6 (ledge 30.45, 0.8-1.0 m wide), N end v -117.8.
# Upper storey u 533.3-540.4, eaves 33.45, ridge 34.38 at u 536.85 (p50 profile symmetric, 3.55 m each side),
# gable ends at v -119.1 (N, ridge last return -119.0) and v -136.8 (S, meets the connector roof at 33.15).
WG = dict(u0=533.3, u1=540.4, v0=-136.8, v1=-119.1, eave=33.45, ridge=34.38, ru=536.85)
WG_OUT = (532.3, 541.6, -136.8, -117.8)
# Connector between bar, wing and octagon: flat 33.11-33.16 over u 533.3-540.2, v -142.6..-136.8.
CN = (533.25, 540.4, -142.8, -136.8)

# Octagon (east pavilion, De Fer Coffee at ground): centre (548.5, -139.8) from the eight flat distances
# (ledge p95: E 10.22, N 9.90, S 10.26, NE 9.96, SE 10.34 about (548.4,-139.6)). Outer wall apothem 10.0 to the
# 30.45 ledge; upper drum apothem 8.3 (eave line p95 7.7-8.4) with eaves 33.35; hip roof z = 33.35 + 0.27 (8.3 - r)
# (radial profiles in three directions agree within 0.05 m); octagonal lantern r < 2.0, cap p50 35.9, max 36.2.
OC_U, OC_V, OC_A, OC_UP, OC_EAVE, OC_SLOPE = 548.5, -139.8, 10.0, 8.3, 33.35, 0.27
OC_LAN_A, OC_LAN_TOP, OC_LAN_APEX = 2.0, 35.60, 36.15

# NE pavilion (low, one/two storeys, north of the octagon): cross-gable, both ridges 24.9 crossing at (548.5, -124.0),
# slopes 0.38 (row v -118: 23.2 at u 544 -> 24.9 at 548.5 -> 23.6 at 552; column u 543: 24.9 at v -124, 23.3 at
# -128, 23.6 at -120). Walls u 542.2 (gap to the wing's ledge wall at 541.6) .. 554.8 (OSM 554.6; the east part is
# under tree crowns 27-30 m), v -117.6 .. octagon.
NE = dict(u0=542.2, u1=554.8, v0=-130.5, v1=-117.6, ridge=24.9, ru=548.5, rv=-124.0, slope=0.38)

# Round stair tower on the south face, between the bar and the octagon: D plan (rect + south half-disc), parapet ring
# 27.9-28.0 at u 533.3 / 540.0 and v -151.2 (south apex) -> centre (536.65, -147.85), r 3.35; deck 27.3.
RT = dict(u0=533.3, u1=540.0, v_n=-142.8, cv=-147.85, r=3.35, top=27.6)
# Steel frame on the tower roof: beam z 30.6-30.8 over u 534.5-540.0, v -147.6..-146.4; two posts/flues
# p50 34.9-35.0 over u 535.0-536.0 and 538.0-539.0, v -146.2..-145.3 (Google 3D: square frame over the drum).

V = []


def add_prism(name, ring, top, base="ground", mat="MAT_BuffBrick", roofmat="MAT_RoofMembrane", **kw):
    """top: a number (flat roof) or a list of per-vertex z with kw topfaces = index lists (sloped roofs)"""
    V.append(dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
                  roofmat=roofmat, **kw))


def add_mesh(name, verts, faces, mats, base="ground", footprint=None):
    """explicit closed mesh in G coords: verts [(u, v, z|None)] (None = base z), faces [(idx..., matindex)]"""
    V.append(dict(kind="mesh", name=name, verts=verts, faces=faces, mats=mats, base=base, footprint=footprint))


def hip(name, d, base_z="ground", mat="MAT_BuffBrick", roofmat="MAT_MetalRoof"):
    """box u0..u1 x v0..v1 with walls to eave and a hip roof whose ridge runs along v at u=ru from rv0 to rv1"""
    u0, u1, v0, v1 = d["u0"], d["u1"], d["v0"], d["v1"]
    e, r = d["eave"], d["ridge"]
    vs = [(u0, v0, None), (u1, v0, None), (u1, v1, None), (u0, v1, None),
          (u0, v0, e), (u1, v0, e), (u1, v1, e), (u0, v1, e),
          (d["ru"], d["rv0"], r), (d["ru"], d["rv1"], r)]
    fs = [(3, 2, 1, 0, 0), (0, 1, 5, 4, 0), (1, 2, 6, 5, 0), (2, 3, 7, 6, 0), (3, 0, 4, 7, 0),
          (4, 5, 8, 1), (5, 6, 9, 8, 1), (6, 7, 9, 1), (7, 4, 8, 9, 1)]
    add_mesh(name, vs, fs, [mat, roofmat], base=base_z, footprint=rectG(u0, u1, v0, v1))


def gable_v(name, u0, u1, v0, v1, eave, ridge, ru, base="ground", mat="MAT_BuffBrick", roofmat="MAT_MetalRoof"):
    """ridge along v at u=ru"""
    ring = [G(u0, v0), G(ru, v0), G(u1, v0), G(u1, v1), G(ru, v1), G(u0, v1)]
    add_prism(name, ring, [eave, ridge, eave, eave, ridge, eave], base=base, mat=mat, roofmat=roofmat,
              topfaces=[(0, 1, 4, 5), (1, 2, 3, 4)])


# ---- long bar ----
add_prism("M_Bar", rectG(B_W, B_E, B_S, B_N), Z_BAR)
add_prism("M_BarWestLedge", rectG(B_WL, B_W + 0.05, B_S, PW_OUT[2] + 0.05), Z_LEDGE)

# ---- west pavilion ----
add_prism("M_PavW_Base", rectG(*PW_OUT), Z_LEDGE)
hip("M_PavW_Upper", PW)

# ---- north wing + connector ----
add_prism("M_Wing_Base", rectG(*WG_OUT), Z_LEDGE)
gable_v("M_Wing_Upper", WG["u0"], WG["u1"], WG["v0"], WG["v1"], WG["eave"], WG["ridge"], WG["ru"])
add_prism("M_Connector", rectG(*CN), Z_BAR)

# ---- octagon: outer walls to the ledge, then drum + hip roof + lantern in one closed mesh ----
add_prism("M_Oct_Base", octG(OC_U, OC_V, OC_A), Z_LEDGE)
k8 = range(8)


def oct_pts(a):
    R = a / math.cos(math.radians(22.5))
    return [(OC_U + R * math.cos(math.radians(22.5 + 45 * k)), OC_V + R * math.sin(math.radians(22.5 + 45 * k)))
            for k in k8]


z_roof_top = OC_EAVE + OC_SLOPE * (OC_UP - OC_LAN_A)
rings = [(oct_pts(OC_UP), None), (oct_pts(OC_UP), OC_EAVE), (oct_pts(OC_LAN_A), z_roof_top),
         (oct_pts(OC_LAN_A), OC_LAN_TOP)]
verts = [(u, v, z) for pts, z in rings for (u, v) in pts] + [(OC_U, OC_V, OC_LAN_APEX)]
faces = [tuple(range(7, -1, -1)) + (0,)]
ring_mat = [0, 1, 2]                      # drum wall brick, hip roof metal, lantern panel
for r in range(3):
    for k in k8:
        a, b = r * 8 + k, r * 8 + (k + 1) % 8
        faces.append((a, b, b + 8, a + 8, ring_mat[r]))
apex = len(verts) - 1
for k in k8:
    faces.append((24 + k, 24 + (k + 1) % 8, apex, 1))
add_mesh("M_Oct_Upper", verts, faces, ["MAT_BuffBrick", "MAT_MetalRoof", "MAT_MetalPanel"],
         footprint=[G(u, v) for u, v in oct_pts(OC_UP)])

# ---- NE pavilion: cross gable as overlapping closed gable prisms (roof = max of the two gables) ----
# NE corner notch: no returns > 1.5 m over u 552.5-554.8, v -120.1..-117.6 (OSM outline notches there too).


def slab(name, u0, u1, v0, v1, axis, f, breaks=(), base="ground", mat="MAT_BuffBrick", roofmat="MAT_MetalRoof"):
    """box whose roof height z = f(t) depends only on t = u (axis 'u') or v (axis 'v'), piecewise linear with
    kinks at `breaks`; ring vertices sit at the kinks so every roof facet is planar"""
    if axis == "u":
        ts = [u0] + [b for b in breaks if u0 < b < u1] + [u1]
        lo = [(t, v0) for t in ts]
        hi = [(t, v1) for t in ts[::-1]]
    else:
        ts = [v0] + [b for b in breaks if v0 < b < v1] + [v1]
        lo = [(u1, t) for t in ts]
        hi = [(u0, t) for t in ts[::-1]]
    ring_g = lo + hi
    n, m = len(ring_g), len(ts)
    tops = [f(p[0] if axis == "u" else p[1]) for p in ring_g]
    faces = [(i, i + 1, n - 2 - i, n - 1 - i) for i in range(m - 1)]
    add_prism(name, [G(*p) for p in ring_g], tops, base=base, mat=mat, roofmat=roofmat, topfaces=faces)


def g_ns(u):
    return NE["ridge"] - NE["slope"] * abs(u - NE["ru"])


def g_ew(v):
    return NE["ridge"] - NE["slope"] * abs(v - NE["rv"])


NOTCH_U, NOTCH_V = 552.5, -120.1
slab("M_PavNE_NS_W", NE["u0"], NOTCH_U, NE["v0"], NE["v1"], "u", g_ns, (NE["ru"],))
slab("M_PavNE_NS_E", NOTCH_U, NE["u1"], NE["v0"], NOTCH_V, "u", g_ns)
slab("M_PavNE_EW_W", NE["u0"], NOTCH_U, NE["v0"], NE["v1"], "v", g_ew, (NE["rv"],))
slab("M_PavNE_EW_E", NOTCH_U, NE["u1"], NE["v0"], NOTCH_V, "v", g_ew, (NE["rv"],))

# ---- round stair tower (D plan) ----
ring = [G(RT["u1"], RT["v_n"]), G(RT["u0"], RT["v_n"])]
cu = (RT["u0"] + RT["u1"]) / 2
for k in range(13):                       # half disc from the west side (180 deg) round the south to the east (360)
    a = math.radians(180 + 15 * k)
    ring.append(G(cu + RT["r"] * math.cos(a), RT["cv"] + RT["r"] * math.sin(a)))
add_prism("M_RoundTower", ring, RT["top"], mat="MAT_BuffBrick", roofmat="MAT_RoofMembrane")
add_prism("M_RT_Beam", rectG(534.5, 540.0, -147.6, -146.4), 30.8, base=30.3, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
# review defect 4: the two "posts" are round metal flues (Street View Nov 2017), 12-sided r 0.40 with a top collar
def circG(cu_, cv_, r_, n=12):
    return [G(cu_ + r_ * math.cos(2 * math.pi * k / n), cv_ + r_ * math.sin(2 * math.pi * k / n)) for k in range(n)]


for _nm, _u in (("W", 535.5), ("E", 538.5)):
    add_prism(f"M_RT_Post{_nm}", circG(_u, -145.8, 0.40), 34.75, base=RT["top"] - 0.1, mat="MAT_MetalPanel",
              roofmat="MAT_MetalPanel")
    add_prism(f"M_RT_Collar{_nm}", circG(_u, -145.8, 0.46), 34.95, base=34.75, mat="MAT_MetalPanel",
              roofmat="MAT_MetalPanel")

# ---- rooftop unit on the bar (blob u 492.5-495.0, v -143.5..-142.0, p50 34.45) ----
add_prism("M_RTU_1", rectG(492.5, 495.0, -143.5, -142.0), 34.45, base=Z_BAR - 0.1, mat="MAT_MetalPanel",
          roofmat="MAT_MetalPanel")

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
    "MAT_BuffBrick": ((0.78, 0.68, 0.53, 1), 0.85, 0.0),     # buff / tan brick, all elevations (Google 3D)
    "MAT_RoofMembrane": ((0.72, 0.72, 0.70, 1), 0.85, 0.0),  # light grey flat roof membrane on the bar (Google 3D)
    "MAT_MetalRoof": ((0.62, 0.64, 0.65, 1), 0.45, 0.5),     # light grey standing-seam pitched roofs (Google 3D)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # rooftop unit, tower frame, lantern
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


def finish(name, bm, mats, z0, ztop):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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
    if vol["kind"] == "prism":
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
        mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
        for f in topfaces:
            bm.faces.new([top[i] for i in f]).material_index = mats.index(vol["roofmat"])
        for i in range(n):
            bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
        finish(vol["name"], bm, mats, z0, max(tops))
        built.append((vol["name"], round(z0, 2), round(max(tops), 2)))
    else:
        z0 = (ground_min(vol["footprint"]) - 1.0) if vol["base"] == "ground" else float(vol["base"])
        bm = bmesh.new()
        bv = []
        for u, v, z in vol["verts"]:
            x, y = G(u, v)
            bv.append(bm.verts.new((x, y, z0 if z is None else z)))
        for f in vol["faces"]:
            bm.faces.new([bv[i] for i in f[:-1]]).material_index = f[-1]
        ztop = max(z for _, _, z in vol["verts"] if z is not None)
        finish(vol["name"], bm, vol["mats"], z0, ztop)
        built.append((vol["name"], round(z0, 2), round(ztop, 2)))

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
