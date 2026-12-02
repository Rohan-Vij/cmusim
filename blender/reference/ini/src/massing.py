# Information Networking Institute (4616 Henry St / Winthrop St front, OSM way/44156184) massing for CMU Sim.
# Re-runnable; rebuilds INI > INI_MASSING, runs the lidar check and saves the .blend:
#   blender -b blender/ini.blend --python blender/reference/ini/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/ini/ref.json with
# src/lidar_probe.py (TH=5.5), src/zgrid.py and src/blobs.py; see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +5.5 deg (CCW) from world: x = u cos - v sin, y = u sin + v cos.
#       u runs along Winthrop St (east), v across the block (north, toward Henry St). At 5.5 deg the roof-edge
#       scanlines are flat to < 0.1 m over 33 m (OSM outline edges sit at 5.2 / 5.9 deg).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "ini", "INI", "INI_MASSING"

TH = 5.5
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


def roundrectG(u0, u1, v0, v1, r, corners, seg=4):
    """rectangle with rounded corners; corners is a subset of 'SW SE NE NW'"""
    out = []
    for name, (cu, cv), a0 in (("SW", (u0, v0), 180), ("SE", (u1, v0), 270), ("NE", (u1, v1), 0), ("NW", (u0, v1), 90)):
        if name in corners:
            ou = cu + (r if name in ("SW", "NW") else -r)
            ov = cv + (r if name in ("SW", "SE") else -r)
            for k in range(seg + 1):
                a = math.radians(a0 + 90 * k / seg)
                out.append(G(ou + r * math.cos(a), ov + r * math.sin(a)))
        else:
            out.append(G(cu, cv))
    return out


# ---------------- measured lines (grid G) ----------------
# Main block wall faces. Roof/parapet edge points: W u -219.0 (first returns at every v, parapet p50 14.23 over
# u -219.0..-218.5), S v 126.5 (parapet 14.27-14.33 over v 126.5..127.0), N v 148.45 (scanline last 148.40-148.49),
# E u -185.55 (parapet 14.23 over -186.0..-185.75; a 1.5 m gap at z 12.2 then the neighbour's roof, way/543159700).
M_W, M_E, M_S, M_N = -219.05, -185.55, 126.45, 148.45
PAR_W = 0.45          # parapet width (edge points span 0.45-0.5 m incl. edge smear)
Z_PAR = 14.27         # parapet / coping top (W 14.23-14.28, S 14.28-14.33, E 14.23, N 14.1-14.2)
# Roof deck: two planes, least-squares on 5,800 roof returns (|r| median 0.015 m), ridge along v:
#   W plane z = 19.52134 + 0.02867 u + 0.00078 v ; E plane z = 7.79019 - 0.03029 u - 0.0005 v -> ridge u -201.94.
# (v terms < 0.02 m over the roof: evaluated at v 137.)
U_RIDGE = -201.94


def z_roof(u, v=137.0):
    return (19.52134 + 0.02867 * u + 0.00078 * v) if u <= U_RIDGE else (7.79019 - 0.03029 * u - 0.0005 * v)


# Facade pass: the main core stands back from the measured wall lines so the stucco skin of src/facades.py
# (spandrel bands, ribbon-window reveals, ground-floor openings) sits on the measured line. The skin closes the gap.
CORE = 0.30

# South stair tower on Winthrop St (rounded front, stucco, Street View Nov 2024). Roof returns z 16.40-16.59
# (p50 16.46) over u -199.32..-193.71 (p1/p99), v 124.23..127.41; front corners r 1.5 (row v 124.0-124.5 spans
# only u -199.0..-194.5).
# Facade pass: Street View (Winthrop St, Nov 2024) shows a broad, nearly half-round front; r 1.9 still matches the
# v 124.0-124.5 lidar row (4.25 m of the 5.85 m width) within the 0.5 m edge smear.
ST_W, ST_E, ST_S, ST_N, ST_R, Z_ST = -199.45, -193.60, 124.10, 127.90, 1.9, 16.46
# North tower toward the Henry St parking (rounded north end in the 3D imagery). Roof z 16.41-16.52 (p50 16.44)
# over u -208.61..-204.69, v 147.79..153.71; north corners r 1.6 (row v 153.5-154.0 spans u -208.0..-205.5).
# Facade pass: from the Henry St lot (Street View Nov 2024) the north end is a full half-cylinder -> r = half width
# (2.09 so the two arcs do not share a vertex); the v 153.5-154.0 row width 2.5 m fits a semicircle (2.3 m) + smear.
NT_W, NT_E, NT_S, NT_N, NT_R, Z_NT = -208.75, -204.55, 147.60, 153.85, 2.09, 16.44
# NW annex: one-storey stucco wing behind the main block, flush with the W wall (Street View Nov 2020, Zebina Way),
# mono-pitch roof falling north with a dark metal coping: plane fit z = 58.392 - 0.3276 v - 0.0023 u
# (|r| median 0.008 m), edge returns v <= 151.79, u -218.47..-209.89 (abuts the north tower).
AX_W, AX_E, AX_N = M_W, NT_W, 151.90


def z_annex(v, u=-214.0):
    return 58.3924 - 0.3276 * v - 0.0023 * u


# NE rear block beside the north tower: dead-flat roof returns at 14.2 (0.5 m cells all 14.1-14.3) over
# u -204.5..-200.0, v 148.5..152.3; outside every OSM outline (neighbour way/543159705 starts at v 151.1 further
# east, u -199.2..-192.6, and its roof is at 10.0-10.3), so it is taken as part of the INI.
RB_W, RB_E, RB_N, Z_RB = NT_E, -200.00, 152.30, 14.20


V = []


def add(name, ring, top, base="ground", mat="MAT_StuccoWhite", roofmat="MAT_RoofMembrane", **kw):
    """top: a number (flat roof) or a list of per-vertex z with kw topfaces = index lists (sloped roofs)"""
    d = dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat, roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- main block: pentagon section (two roof planes meeting at the ridge), core set back by CORE ----
cw, ce, cs, cn = M_W + CORE, M_E - CORE, M_S + CORE, M_N - CORE
ring = [G(cw, cs), G(U_RIDGE, cs), G(ce, cs), G(ce, cn), G(U_RIDGE, cn), G(cw, cn)]
tops = [z_roof(cw), z_roof(U_RIDGE), z_roof(ce), z_roof(ce), z_roof(U_RIDGE), z_roof(cw)]
add("M_Main", ring, tops, topfaces=[(0, 1, 4, 5), (1, 2, 3, 4)])

# ---- parapet ring on the measured lines (base below the lowest deck edge, hidden inside the core) ----
zpb = min(z_roof(M_W + PAR_W), z_roof(M_E - PAR_W)) - 0.05
add("M_Parapet_S", rectG(M_W, M_E, M_S, M_S + PAR_W), Z_PAR, base=zpb, roofmat="MAT_MetalPanel")
add("M_Parapet_N", rectG(M_W, M_E, M_N - PAR_W, M_N), Z_PAR, base=zpb, roofmat="MAT_MetalPanel")
add("M_Parapet_W", rectG(M_W, M_W + PAR_W, M_S + PAR_W, M_N - PAR_W), Z_PAR, base=zpb, roofmat="MAT_MetalPanel")
add("M_Parapet_E", rectG(M_E - PAR_W, M_E, M_S + PAR_W, M_N - PAR_W), Z_PAR, base=zpb, roofmat="MAT_MetalPanel")

# ---- towers ----
add("M_TowerS", roundrectG(ST_W, ST_E, ST_S, ST_N, ST_R, ("SW", "SE"), seg=7), Z_ST)
add("M_TowerN", roundrectG(NT_W, NT_E, NT_S, NT_N, NT_R, ("NW", "NE"), seg=7), Z_NT)

# ---- NW annex (mono-pitch, high side against the main block's N wall) ----
ring = [G(AX_W, M_N), G(AX_E, M_N), G(AX_E, AX_N), G(AX_W, AX_N)]
tops = [z_annex(M_N, AX_W), z_annex(M_N, AX_E), z_annex(AX_N, AX_E), z_annex(AX_N, AX_W)]
add("M_AnnexNW", ring, tops, topfaces=[(0, 1, 2, 3)])
add("M_RearBlockNE", rectG(RB_W, RB_E, M_N - 0.05, RB_N), Z_RB)

# ---- rooftop units and fans (points > 0.45 m above the roof planes, src/blobs.py + src/zgrid.py; tops = p50) ----
ROOF = [
    # big AHU group west of the ridge (L-shaped in the imagery, round fan housing on its NE leg)
    ("M_RTU_A", (-208.50, -204.00, 133.50, 136.20), 15.38),
    ("M_RTU_B", (-204.00, -202.00, 132.50, 134.00), 15.38),   # starts at RTU_A east edge (no coplanar overlap; review)
    ("M_RTU_C", (-205.50, -201.00, 129.50, 131.50), 15.00),
    ("M_RTU_C2", (-204.00, -202.50, 131.50, 132.50), 15.00),
    ("M_RTU_D", (-206.50, -205.00, 130.00, 133.50), 14.80),
    ("M_RTU_N", (-209.50, -206.50, 138.00, 141.00), 14.91),
    # east units / ducts (partly under the NE tree crown; z filtered < 16.2)
    ("M_RTU_E1", (-191.00, -188.50, 129.50, 135.00), 14.99),
    ("M_RTU_E2", (-190.00, -187.00, 135.00, 139.00), 14.46),
    ("M_RTU_E3", (-191.00, -189.00, 140.00, 142.50), 14.82),
    # small exhaust fans / curbs
    ("M_Fan_1", (-216.40, -214.90, 132.00, 133.50), 15.40),
    ("M_Fan_2", (-213.40, -212.00, 134.60, 136.00), 15.45),
    ("M_Fan_3", (-213.40, -212.40, 143.10, 144.10), 14.92),
    ("M_Fan_4", (-214.40, -213.40, 144.60, 146.00), 15.28),
    ("M_Fan_5", (-195.40, -194.40, 130.60, 132.00), 15.40),
]
for n, (u0, u1, v0, v1), top in ROOF:
    base = min(z_roof(u0), z_roof(u1)) - 0.10
    add(n, rectG(u0, u1, v0, v1), top, base=base, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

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
    "MAT_StuccoWhite": ((0.80, 0.79, 0.75, 1), 0.9, 0.0),     # painted stucco / parged concrete, off-white (Street View)
    "MAT_RoofMembrane": ((0.52, 0.51, 0.49, 1), 0.85, 0.0),   # light grey membrane with rust patches (imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),      # rooftop units, fans, parapet coping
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
    me = bpy.data.meshes.new(vol["name"])
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(vol["name"], me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(max(tops), 2)
    coll.objects.link(ob)
    built.append((vol["name"], round(z0, 2), round(max(tops), 2), [(round(p[0], 2), round(p[1], 2)) for p in vol["poly"]][:6]))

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
