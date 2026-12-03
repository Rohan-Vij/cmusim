# Mudge House (CMU residence, Fifth Ave x Morewood Ave; OSM A way/27591703, B way/27591706, C way/27591702)
# massing for CMU Sim. Re-runnable: rebuilds MUDGE_HOUSE > MUDGE_HOUSE_MASSING, runs the lidar check, saves:
#   blender -b blender/mudge_house.blend --python blender/reference/mudge_house/src/massing.py
# Every number comes from the USGS 3DEP 2024 lidar points in blender/reference/mudge_house/ref.json (merged
# A+B+C footprint, src/export_ref.py), measured with src/lidar_probe.py, src/cellmap.py and src/roofunits.py.
# See NOTES.md.
#
# Frames (X east, Y north, Z = NAVD88 - 272):
#   G  = grid rotated +2.1 deg (CCW): u = x cos + y sin, v = -x sin + y cos. A (the 1920s mansion) and C (south
#        wing) are square to it: C's N/S roof edges hold v 184.65 / 171.08 within 0.1 m over 36 m.
#   GB = grid rotated +1.1 deg for B (north wing, along Fifth Ave): its N/S edges hold v 240.52 / 226.88 within
#        0.1 m over 36 m (OSM: 1.15 deg). In G they drift 0.65 m.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "mudge_house", "MUDGE_HOUSE", "MUDGE_HOUSE_MASSING"


def frame(th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return lambda u, v: (u * c - v * s, u * s + v * c)


G = frame(2.1)
GB = frame(1.1)


def rect(F, u0, u1, v0, v1):
    return [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]


# ---------------- measured levels ----------------
# A: masonry walls + cornice to a flat cornice band at 22.30 (returns 22.24-22.34 all round, 0.45 m wide), then a
#    low hip roof: planes fitted on the slopes give pitch 0.233 (13.1 deg) and the ridge holds 23.88-23.94 along
#    u 247.0 (the centre line). Ground under A 10.75-10.95.
A_U0, A_U1, A_V0, A_V1 = 239.65, 254.52, 183.15, 224.20   # cornice outline (1st/99th pct of returns z > 22)
A_EAVE, A_BAND, A_K = 22.30, 0.45, 0.233
# facade pass: the lidar outline is the cornice's outer edge. The ashlar walls stand A_IN behind it and the cornice
# block (soffit A_CB .. band 22.30) oversails them, so the plan / roof seen by the lidar is unchanged.
A_IN, A_CB = 0.35, 21.55
# B: flat membrane roof 19.48 (p50 of 2,200 returns; 0.1-0.15 m coping at the edges). Ground 8.5-10.0 (falls NW).
B_TOP = 19.48
B_W, B_E, B_S, B_N = 192.50, 236.95, 226.88, 240.52       # GB
B_NU, B_NV = 233.00, 231.20                               # SE notch corner (link to A comes in below it)
# C: flat membrane roof 21.30 (p50 of 3,200 returns). Ground 9.5-11.0.
C_TOP = 21.30
C_W, C_E, C_S, C_N = 196.55, 240.45, 171.08, 184.65       # G
C_NU, C_NV = 237.40, 180.60                               # NE notch corner (C's E end is 3 m narrower)

V = []


def add(name, ring, top, base="ground", mat="MAT_Stone", roofmat="MAT_RoofMembrane"):
    V.append(dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=float(top), base=base, mat=mat, roofmat=roofmat))


# ---- B (north wing) and C (south wing): flat-roofed suite towers, 4 storeys (floors 0-3) ----
# walls: pale limestone ashlar like A (Street View, Fifth Ave and Morewood Ave, review pass), so MAT_Stone
add("M_B", [GB(B_W, B_S), GB(B_NU, B_S), GB(B_NU, B_NV), GB(B_E, B_NV), GB(B_E, B_N), GB(B_W, B_N)], B_TOP)
add("M_C", [G(C_W, C_S), G(C_E, C_S), G(C_E, C_NV), G(C_NU, C_NV), G(C_NU, C_N), G(C_W, C_N)], C_TOP)

# ---- west annex of A (courtyard side; not in OSM) ----
# S part: flat roof 19.6-19.7 inside a 20.0 parapet, u 231.9-239.65, v 191.25-197.3
add("M_AnnexSouth", rect(G, 231.90, A_U0 + A_IN + 0.30, 191.25, 197.30), 19.80, mat="MAT_Stone")
# narrow strip along A's W wall: 20.00 (p50), u 236.85-239.65, v 197.3-210.8
add("M_AnnexStrip", rect(G, 236.85, A_U0 + A_IN + 0.30, 197.30 - 0.05, 210.80), 20.00, mat="MAT_Stone")
# block: 22.05 (p50, 22.2-22.3 coping on the S edge), u 232.75-239.65, v 210.8-216.1
add("M_AnnexBlock", rect(G, 232.75, A_U0 + A_IN + 0.30, 210.80 - 0.05, 216.10), 22.05, mat="MAT_Stone")
# one-storey link along A's W wall up to B's SE notch: 13.73 (p50 of 600 returns, 13.68-13.84)
add("M_LinkAB", rect(G, 236.60, A_U0 + A_IN + 0.30, 216.10 - 0.05, 227.75), 13.73, mat="MAT_Stone")
# small vestibule between C and the annex (returns 15.3-16.5 over u 233.8-236.4, v 185.3-188.4)
add("M_Vestibule", rect(G, 233.80, 236.40, 185.30, 188.40), 16.10, mat="MAT_Stone")

# ---- A: E front details ----
# entrance portico between the bows on the Morewood front: returns 15.15 (p50) over u 254.4-256.3, v 201.3-205.7.
# Export pass (independent review, Google Maps place photo Oct 2021): an OPEN half-round portico on two columns, so the
# massing is only its roof slab / entablature (z PORCH_Z0-15.15), a half disc of radius PORCH_R about the ashlar wall line
# at v PORCH_V; the columns are facade parts and the space under the slab stays walkable.
PORCH_V, PORCH_R, PORCH_Z0, PORCH_N = 203.50, 2.00, 14.65, 12
_pu = A_U1 - A_IN
add("M_PorchEast", [G(_pu - 0.20, PORCH_V - PORCH_R)] +
    [G(_pu + PORCH_R * math.cos(t), PORCH_V + PORCH_R * math.sin(t))
     for t in (-math.pi / 2 + math.pi * i / PORCH_N for i in range(PORCH_N + 1))] +
    [G(_pu - 0.20, PORCH_V + PORCH_R)], 15.15, base=PORCH_Z0, mat="MAT_Stone", roofmat="MAT_Stone")


def bow(v0, v1, sag, n=8, inset=0.0):
    """segmental bay on A's E wall, chord v0..v1 on u = A_U1 (the cornice line), bulging +u by sag (sampled arc).
    inset > 0: the same circle shrunk by inset, cut by the wall line u = A_U1 - inset (the bay's ashlar wall)"""
    c = (v1 - v0) / 2
    R = (c * c + sag * sag) / (2 * sag)
    vm = (v0 + v1) / 2
    uc = A_U1 + sag - R
    Ri = R - inset
    a = math.acos(max(-1.0, min(1.0, (A_U1 - inset - uc) / Ri)))
    w0, w1 = vm - Ri * math.sin(a), vm + Ri * math.sin(a)
    pts = [G(A_U1 - inset - 0.30, w0)]
    for i in range(n + 1):
        t = -a + 2 * a * i / n
        pts.append(G(uc + Ri * math.cos(t), vm + Ri * math.sin(t)))
    pts.append(G(A_U1 - inset - 0.30, w1))
    return pts


BOWS = (("South", 192.90, 198.70, 1.40), ("North", 208.00, 213.80, 1.20))
# Two bowed bays (full height): the 22.3 cornice runs out to u 255.5-256.0 over v 192.9-198.7 and v 208.0-213.8 (OSM
# draws them ~1 m further north). The bay walls stand A_IN inside that line up to the cornice soffit; the cornice block
# follows the lidar line.
# export pass (review): the bows are smooth curves, so 10 facets on the bay wall (was 5) and 16 on the cornice (was 8)
BOW_N, BOW_NC = 10, 16
for tag, v0, v1, sag in BOWS:
    add(f"M_Bow{tag}", bow(v0, v1, sag, n=BOW_N, inset=A_IN), A_CB + 0.02, mat="MAT_Stone", roofmat="MAT_Stone")
    add(f"M_Bow{tag}Cornice", bow(v0, v1, sag, n=BOW_NC), A_EAVE, base=A_CB, mat="MAT_Stone", roofmat="MAT_Stone")

# ---- A: chimneys at both ends of the hip (three stacks on a breast each) ----
# S: stacks 25.95-26.29 at u 243.0-245.0 / 246.3-247.5 / 249.3-250.5, between them 23.4; v 182.7-184.15
# N: stacks 26.46-26.60 at u 243.5-245.0 / 246.3-247.5 / 249.0-250.3, between them 23.4; v 222.9-224.3
for tag, (v0, v1), stacks, ztop in (
        ("S", (182.70, 184.15), ((243.0, 245.0), (246.3, 247.5), (249.3, 250.5)), 26.10),
        ("N", (222.90, 224.30), ((243.5, 245.0), (246.3, 247.5), (249.0, 250.3)), 26.55)):
    add(f"M_ChimneyBreast{tag}", rect(G, stacks[0][0], stacks[-1][1], v0, v1), 23.40, base=A_EAVE - 0.10,
        mat="MAT_Stone", roofmat="MAT_Stone")
    for i, (u0, u1) in enumerate(stacks):
        add(f"M_Chimney{tag}{i + 1}", rect(G, u0, u1, v0, v1), ztop, base=23.30, mat="MAT_Stone", roofmat="MAT_Stone")

# ---- rooftop units (clusters of returns > 0.35 m above the membrane; tops = p50) ----
for n, F, (u0, u1, v0, v1), top in (
        ("M_UnitB1", GB, (202.6, 203.6, 233.7, 235.2), 20.46),
        ("M_UnitB2", GB, (212.1, 213.1, 234.7, 235.7), 20.07),
        ("M_UnitB3", GB, (216.6, 217.6, 233.7, 234.7), 20.59),
        ("M_UnitC1", G, (210.9, 211.9, 176.9, 177.9), 22.06),
        ("M_UnitC2", G, (216.4, 216.9, 175.9, 176.9), 21.94)):
    base = (B_TOP if F is GB else C_TOP) - 0.10
    add(n, rect(F, u0, u1, v0, v1), top, base=base, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

# ---- four boxes on A's hip, symmetric about the ridge (returns 24.73-24.93, p50 24.85): vents / skylight
# housings (dark boxes on the pale roof in the 3D imagery). Bases sit inside the roof (lowest slope z + margin).
for n, (u0, u1, v0, v1) in (("M_RoofBoxSW", (242.0, 244.5, 196.3, 197.3)), ("M_RoofBoxNW", (242.0, 244.5, 209.8, 210.8)),
                            ("M_RoofBoxSE", (247.5, 249.0, 193.8, 196.3)), ("M_RoofBoxNE", (247.5, 249.0, 210.5, 213.2))):
    add(n, rect(G, u0, u1, v0, v1), 24.85, base=22.60, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")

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
    "MAT_Stone": ((0.82, 0.79, 0.71, 1), 0.85, 0.0),         # A: pale limestone / cream ashlar (3D imagery, E front)
    "MAT_RoofTile": ((0.72, 0.66, 0.55, 1), 0.8, 0.0),       # A: low hip roof, pale tan (imagery; tile vs metal TBD)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),   # B, C flat white membrane (top-down imagery)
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
    if signed_area(ring) < 0:
        ring = ring[::-1]
    n = len(ring)
    z0 = (ground_min(ring) - 1.0) if vol["base"] == "ground" else float(vol["base"])
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, vol["top"])) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    mats = [vol["mat"]] + ([vol["roofmat"]] if vol["roofmat"] != vol["mat"] else [])
    ft.material_index = mats.index(vol["roofmat"])
    link(vol["name"], bm, mats, z0, vol["top"])
    built.append((vol["name"], round(z0, 2), vol["top"]))

# ---- A main block: walls to the cornice band, flat band, low hip roof (ridge along v) ----
outer = rect(G, A_U0, A_U1, A_V0, A_V1)                                     # SW, SE, NE, NW (CCW)
wall = rect(G, A_U0 + A_IN, A_U1 - A_IN, A_V0 + A_IN, A_V1 - A_IN)            # ashlar wall line under the cornice
inner = rect(G, A_U0 + A_BAND, A_U1 - A_BAND, A_V0 + A_BAND, A_V1 - A_BAND)
half = (A_U1 - A_U0) / 2 - A_BAND
um = (A_U0 + A_U1) / 2
z_ridge = A_EAVE + A_K * half
r0 = G(um, A_V0 + A_BAND + half)
r1 = G(um, A_V1 - A_BAND - half)
z0 = ground_min(outer) - 1.0
bm = bmesh.new()
bot = [bm.verts.new((x, y, z0)) for x, y in wall]
wtp = [bm.verts.new((x, y, A_CB)) for x, y in wall]
osf = [bm.verts.new((x, y, A_CB)) for x, y in outer]
otp = [bm.verts.new((x, y, A_EAVE)) for x, y in outer]
inn = [bm.verts.new((x, y, A_EAVE)) for x, y in inner]
ra, rb = bm.verts.new((*r0, z_ridge)), bm.verts.new((*r1, z_ridge))
bm.faces.new(bot[::-1])
for i in range(4):
    bm.faces.new((bot[i], bot[(i + 1) % 4], wtp[(i + 1) % 4], wtp[i]))           # ashlar walls
    bm.faces.new((wtp[i], wtp[(i + 1) % 4], osf[(i + 1) % 4], osf[i]))           # cornice soffit (faces down)
    bm.faces.new((osf[i], osf[(i + 1) % 4], otp[(i + 1) % 4], otp[i]))           # cornice face
band = [bm.faces.new((otp[i], otp[(i + 1) % 4], inn[(i + 1) % 4], inn[i])) for i in range(4)]
roof = [bm.faces.new((inn[0], inn[1], ra)),             # S hip
        bm.faces.new((inn[1], inn[2], rb, ra)),         # E slope
        bm.faces.new((inn[2], inn[3], rb)),             # N hip
        bm.faces.new((inn[3], inn[0], ra, rb))]         # W slope
for f in band:
    f.material_index = 0
for f in roof:
    f.material_index = 1
link("M_A", bm, ["MAT_Stone", "MAT_RoofTile"], z0, z_ridge)
built.append(("M_A", round(z0, 2), round(z_ridge, 2)))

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
