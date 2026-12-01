# TCS Hall massing (CMU Sim). Re-runnable; rebuilds TCS_HALL > TCS_HALL_MASSING and saves the .blend.
#   blender -b blender/tcs_hall.blend --python blender/reference/tcs_hall/src/massing.py
# Every number below was measured from the USGS 3DEP 2024 lidar points in blender/reference/tcs_hall/ref.json
# (see NOTES.md for the derivation). Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   A = building grid, rotated +2.4 deg CCW from world: x = u cos - v sin, y = u sin + v cos.
#       The east face, the north faces, the west faces and the low block all sit on grid A.
#       The Forbes (south) face is world-horizontal (y = const), and the roof canopy has slanted edges.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "tcs_hall", "TCS_HALL", "TCS_HALL_MASSING"

TH = 2.4
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def A(u, v):
    """grid A -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def line_A(p, q):
    """line through two grid-A points, as (point, direction) in world"""
    a, b = A(*p), A(*q)
    return a, (b[0] - a[0], b[1] - a[1])


def line_W(p, q):
    return p, (q[0] - p[0], q[1] - p[1])


def u_(u):   # grid line u = const
    return A(u, 0.0), (-_s, _c)


def v_(v):   # grid line v = const
    return A(0.0, v), (_c, _s)


def isect(l1, l2):
    (px, py), (dx, dy) = l1
    (qx, qy), (ex, ey) = l2
    den = dx * ey - dy * ex
    t = ((qx - px) * ey - (qy - py) * ex) / den
    return (px + t * dx, py + t * dy)


def rectA(u0, u1, v0, v1):
    return [A(u0, v0), A(u1, v0), A(u1, v1), A(u0, v1)]


# ---------------- measured lines ----------------
U_E = -129.2          # east face (L1-L4 terracotta modules), straight on grid A from v -31 to the north face
U_SEN, V_SEN = -133.85, -31.0   # SE notch (trees / Junction Hollow side), west + north faces of the notch
V_N = 23.60           # main north face (roof frame edge 23.3)
U_NWN, V_NWN = -153.8, 19.7     # NW notch: north face west of u -153.8 is at v 19.7
U_W = -158.2          # west face of the top storey (22.35 roof) and of the low block
U_WS = -162.2         # west face of the west module strip (L1-L4, roof 18.05), v -7.3 .. 13.45
V_WSN = 13.45         # north end of the west module strip
V_WSS = -17.8         # south end of the west module strip (world y ~ -24.6)
WS_SLANT = line_A((-163.71, -16.0), (-162.32, -8.0))   # SW part of the west strip leans out ~10 deg
V_WTOP_S = -22.85     # south face of the west top-storey strip (world y ~ -29.45)
Y_FORBES = -43.85     # Forbes face of the L1-L4 body (world-horizontal)
DIAG_LOW = line_A((-148.60, -37.0), (-150.83, -25.0))  # SW diagonal face of L1-L4 (parallel to Forbes/Boundary corner)
U_CAN_W = -151.4      # west edge of the high canopy roof (23.22) = east edge of the 22.35 strip
DIAG_CAN = line_A((-149.50, -35.0), (-151.43, -25.0))  # canopy SW edge (overhangs DIAG_LOW by ~1 m)
CAN_S = line_W((-148.0, -42.08), (-134.0, -36.69))     # canopy south edge, slanted ~21 deg to Forbes
CAN_E = line_A((-133.96, -30.0), (-131.56, -10.0))     # canopy east edge, slanted ~6 deg, meets U_CAN_E
U_CAN_E = -131.50     # canopy / roof-frame east edge north of v -9
V_CAN_N = 6.3         # north edge of the high canopy over the south 2/3
U_LOW_E, V_LOW_N, V_LOW_S = -129.6, 33.10, 13.0   # low north block (garage / service), roof 6.45

Z_L5 = 18.05          # L4 roof = L5 floor: terraces + module roofs
Z_WTOP = 22.35        # west top-storey roof
Z_CAN = 23.22         # high roof canopy
Z_FRAME = 23.30       # roof frame band around the north mech roof
Z_NROOF = 22.10       # north mech roof
Z_WELL = 21.00        # chiller well floor
Z_LOW = 6.45          # low north block roof (parapet 7.12)

V = []


def add(name, ring, top, base="ground", mat="MAT_DarkBrick", roofmat="MAT_RoofMembrane", **kw):
    d = dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat, roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- L1-L4 body (ground -> 18.05) ----
p_se = isect(u_(U_SEN), line_W((0, Y_FORBES), (1, Y_FORBES)))
p_sw = isect(line_W((0, Y_FORBES), (1, Y_FORBES)), DIAG_LOW)
p_dn = isect(DIAG_LOW, v_(V_WTOP_S))
ws_s = isect(WS_SLANT, v_(V_WSS))
ws_k = isect(WS_SLANT, u_(U_WS))
body = [A(U_E, V_N), A(U_E, V_SEN), A(U_SEN, V_SEN), p_se, p_sw, p_dn, A(U_W, V_WTOP_S), A(U_W, V_WSS), ws_s, ws_k,
        A(U_WS, V_WSN), A(U_W, V_WSN), A(U_W, V_NWN), A(U_NWN, V_NWN), A(U_NWN, V_N)]
add("M_Body_L1_L4", body, Z_L5, mat="MAT_Terracotta")

# ---- top storey + roofs (from the 18.05 deck) ----
add("M_Top_West", rectA(U_W, U_CAN_W, V_WTOP_S, V_NWN), Z_WTOP, base=Z_L5, mat="MAT_Glass")
c_ne = A(U_CAN_E, V_CAN_N)
c_e = isect(CAN_E, u_(U_CAN_E))
c_se = isect(CAN_E, CAN_S)
c_sw = isect(CAN_S, DIAG_CAN)
c_nw = isect(DIAG_CAN, u_(U_CAN_W))
add("M_Top_Canopy", [A(U_CAN_W, V_CAN_N), c_ne, c_e, c_se, c_sw, c_nw], Z_CAN, base=Z_L5, mat="MAT_Glass")
WELL = dict(u0=-148.0, u1=-138.8, v0=V_CAN_N, v1=13.9)
NWO = dict(u0=U_CAN_W, u1=-146.0, v0=16.0, v1=V_NWN)
add("M_Top_North", [A(U_CAN_W, V_CAN_N), A(WELL["u0"], V_CAN_N), A(WELL["u0"], WELL["v1"]), A(WELL["u1"], WELL["v1"]),
                    A(WELL["u1"], V_CAN_N), A(U_CAN_E, V_CAN_N), A(U_CAN_E, V_N), A(U_CAN_W, V_N),
                    A(U_CAN_W, NWO["v1"]), A(NWO["u1"], NWO["v1"]), A(NWO["u1"], NWO["v0"]), A(U_CAN_W, NWO["v0"])],
    Z_NROOF, base=Z_L5, mat="MAT_Glass")
add("M_Roof_ChillerWell", rectA(WELL["u0"], WELL["u1"], WELL["v0"], WELL["v1"]), Z_WELL, base=Z_L5, mat="MAT_Glass")
add("M_Roof_NWLightwell", rectA(NWO["u0"], NWO["u1"], NWO["v0"], NWO["v1"]), 19.5, base=Z_L5, mat="MAT_Glass")
add("M_RoofFrame_N", [A(U_NWN, V_NWN), A(-146.0, V_NWN), A(-146.0, 21.1), A(U_CAN_E, 21.1), A(U_CAN_E, V_N), A(U_NWN, V_N)],
    Z_FRAME, base=Z_L5, mat="MAT_MetalPanel")
add("M_RoofFrame_E", rectA(-133.5, U_CAN_E, V_CAN_N, 21.1), Z_FRAME, base=Z_NROOF, mat="MAT_MetalPanel")
add("M_RoofFrame_Mid", rectA(U_CAN_W, -142.0, 14.3, 15.8), Z_FRAME, base=Z_NROOF, mat="MAT_MetalPanel")
add("M_Roof_EastMech", rectA(-138.8, -133.5, V_CAN_N, 14.0), 22.70, base=Z_NROOF, mat="MAT_MetalPanel")
# review pass 4 (defect 6): the DSM rises to 23.3-23.45 on a frame strip at the north end of the east mech box
# (x -138.5..-135.5, y 7..8.6) and on the north frame where it steps south to y ~14.5 (x -146.6..-143.2)
add("M_RoofFrame_EastMechN", rectA(-138.8, -135.4, 12.6, 14.0), Z_FRAME, base=22.70, mat="MAT_MetalPanel")
add("M_RoofFrame_NStrip", rectA(-146.0, -142.6, 20.5, 21.1), Z_FRAME, base=Z_NROOF, mat="MAT_MetalPanel")

# ---- low north block (garage / service level under a 6.45 roof) ----
add("M_LowBlock_North", rectA(U_W, U_LOW_E, V_LOW_S, V_LOW_N), Z_LOW, mat="MAT_DarkBrick")

# ---- SW entrance canopy over the two-storey collaboration porch (roof 10.0) ----
add("M_EntryCanopy_SW", [(-164.2, -24.4), (-157.3, -24.4), (-156.6, -29.6), (-156.6, -31.5), (-164.3, -33.0)], 10.0,
    base=9.55, mat="MAT_MetalPanel")

# ---- rooftop mech (from lidar, see NOTES) ----
MECH = [("M_RoofMech_Chiller1", (-147.0, -143.5, 0.5, 5.0), 23.85, Z_WELL),   # two air-cooled chillers in the well
        ("M_RoofMech_Chiller2", (-143.0, -139.5, 1.0, 5.5), 23.85, Z_WELL),
        ("M_RoofMech_AHU_S", (-151.5, -146.5, -16.3, -12.5), 24.40, Z_WTOP),   # unit on the canopy / west-strip seam
        ("M_RoofMech_WestBox", (-154.5, -152.5, 8.5, 9.5), 23.10, Z_WTOP)]      # small unit on the west top strip
_mf = ROOT + "/blender/reference/tcs_hall/src/mech.json"
try:
    MECH += [tuple(m) for m in json.load(open(_mf))]
except OSError:
    pass
for n, (x0, x1, y0, y1), top, base in MECH:
    add(n, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], top, base=base, mat="MAT_MetalPanel")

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
    "MAT_DarkBrick": ((0.16, 0.15, 0.15, 1), 0.85, 0.0),     # charcoal brick of the main body
    "MAT_Terracotta": ((0.78, 0.66, 0.48, 1), 0.7, 0.0),     # buff terracotta / brick modules (facade pass)
    "MAT_Glass": ((0.10, 0.14, 0.18, 1), 0.08, 0.25),
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),     # light aluminium (canopy fascia, roof screens)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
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
