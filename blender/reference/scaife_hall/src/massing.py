# Scaife Hall (new, KieranTimberlake 2023) massing for CMU Sim. Re-runnable; rebuilds SCAIFE_HALL > SCAIFE_HALL_MASSING
# and saves the .blend:
#   blender -b blender/scaife_hall.blend --python blender/reference/scaife_hall/src/massing.py
# The OSM outline (way/27550292) is the demolished 1962 building; every number below is measured from the USGS 3DEP
# 2024 lidar points in blender/reference/scaife_hall/ref.json (see NOTES.md and src/fit_edges.py, lidar_probe.py).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated -15.8 deg (clockwise) from world: x = u cos - v sin, y = u sin + v cos, with th = -15.8.
#       u runs along the bar (ESE), v across it (NNE). Tower, bar, plinth and the service yard all sit on G.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "scaife_hall", "SCAIFE_HALL", "SCAIFE_HALL_MASSING"

TH = -15.8
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


def rectG(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


# ---------------- measured lines (grid G) ----------------
# Tower ("south mass", 4 storeys over the 2-storey plinth): roof-edge fits on the 25.5-28.7 points
T_W, T_E, T_S, T_N = -80.85, -54.40, -420.25, -392.05
# Bar ("north mass", 2 storeys lifted over a ground storey + the emergency portal): 21.6-23.2 points
B_W, B_E, B_S = -65.00, -21.35, -397.65
B_N_W, B_N_E = -381.05, -380.55   # north edge drifts 0.5 m over its 44 m length (fit -381.03 at u -63.5, -380.55 at -24.5)
# Plinth (black brick, 2 storeys into the Junction Hollow slope): roof = plaza at grade north of the tower
P_W, P_N = -78.30, -363.00        # west wall (guard-wall returns at u -78.1, DSM 9.0 at u -78, -2.5 at u -80); north edge (railing at v -362.5)
P_RAIL_E = -63.0                  # the north railing runs from the west wall to u -63; east of it the edge ramps to grade
# Service yard roof between the bar's east end and Porter Hall's west face (u -13.5): flat 11.7 north part,
# a narrower 11.45 strip running south along u -18..-15 (1 m p90 grid, see NOTES)
Y_E, Y_N, Y_MID = -13.60, -379.50, -384.50   # east end abuts Porter Hall's west wall (DSM jumps to 24.7 at u -13)
Y_S_W, Y_S_E, Y_S = -18.20, -15.00, -392.00
# Emergency-vehicle portal under the bar (Frew St -> plaza -> Hamerschlag Dr), from Street View 2024-11
PORT_W, PORT_E = -42.5, -36.5
GF_RECESS = 1.0                   # ground storey under the bar is set back from the upper facade
GF_W_E = -50.0                    # east end of the enclosed lobby W of the undercroft (review fix 2: u -50..-36.5 is open)
CAFE = (-47.0, -42.0, -390.0, -385.0)   # small white café volume set back in the undercroft (Street View 2024-11)
# Export-pass fix (review defect 3): the volumes that carry facade skins / glazing are cores INS behind the measured
# lines. The facade skins, roof slabs, parapets and copings keep the measured outline; this keeps every glass plane
# >= 0.3 m in front of an opaque face (no depth fighting at range). Contact faces between volumes move with them.
INS = 0.30

Z_PLAZA = 8.10        # plinth roof = paved plaza (DSM 8.0-8.2, DEM agrees: the lidar ground class includes it)
Z_PLINTH_RAIL = 9.20  # guard wall on the plinth's west and north edges
Z_SOFFIT = 12.40      # underside of the lifted bar (slab-edge returns at 12.3-12.5 on both long faces)
Z_BAR = 22.30         # bar roof (green roof trays, DSM 22.3 flat)
Z_TOWER = 26.45       # tower roof deck
Z_TPAR = 27.70        # tower parapet
PAR_W = 0.8           # tower parapet thickness (27.6 returns span 0.75-0.95 m in from each roof edge)
Z_YARD, Z_YARD_S = 11.70, 11.45   # service yard roofs

V = []


def add(name, ring, top, base="ground", mat="MAT_AluminiumChampagne", roofmat="MAT_RoofMembrane", **kw):
    d = dict(name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat, roofmat=roofmat)
    d.update(kw)
    V.append(d)


# ---- plinth north of the tower (roof = plaza at grade; exposed on the hollow (west) side and the north end) ----
add("M_Plinth_North", rectG(P_W + INS, T_E, T_N - INS, P_N - INS), Z_PLAZA, mat="MAT_DarkBrick", roofmat="MAT_Concrete")
add("M_PlinthRail_W", rectG(P_W, P_W + 0.3, T_N - INS, P_N), Z_PLINTH_RAIL, base=Z_PLAZA, mat="MAT_DarkBrick", roofmat="MAT_DarkBrick")
add("M_PlinthRail_N", rectG(P_W + 0.3, P_RAIL_E, P_N - 0.3, P_N), Z_PLINTH_RAIL, base=Z_PLAZA, mat="MAT_DarkBrick",
    roofmat="MAT_DarkBrick")

# ---- tower: plinth storeys (below the plaza, black brick on W/S) + 4 storeys of champagne fins, one volume ----
add("M_Tower", rectG(T_W + INS, T_E - INS, T_S + INS, T_N - INS), Z_TOWER)
add("M_TowerParapet_S", rectG(T_W, T_E, T_S, T_S + PAR_W), Z_TPAR, base=Z_TOWER, roofmat="MAT_AluminiumChampagne")
add("M_TowerParapet_N", rectG(T_W, T_E, T_N - PAR_W, T_N), Z_TPAR, base=Z_TOWER, roofmat="MAT_AluminiumChampagne")
add("M_TowerParapet_W", rectG(T_W, T_W + PAR_W, T_S + PAR_W, T_N - PAR_W), Z_TPAR, base=Z_TOWER,
    roofmat="MAT_AluminiumChampagne")
add("M_TowerParapet_E", rectG(T_E - PAR_W, T_E, T_S + PAR_W, T_N - PAR_W), Z_TPAR, base=Z_TOWER,
    roofmat="MAT_AluminiumChampagne")

# ---- bar: lifted two storeys (12.4 -> 22.3), notched around the tower's NE corner ----
bar = [G(B_W + INS, T_N - INS), G(T_E - INS, T_N - INS), G(T_E - INS, B_S + INS), G(B_E - INS, B_S + INS),
       G(B_E - INS, B_N_E - INS), G(B_W + INS, B_N_W - INS)]
add("M_Bar_Upper", bar, Z_BAR, base=Z_SOFFIT, roofmat="MAT_GreenRoof")

# ---- ground storey under the bar, split by the emergency portal ----
r = GF_RECESS
bn = B_N_W + (B_N_E - B_N_W) * 0.5 - r   # recessed north line (the 0.5 m drift is irrelevant at this depth)
# west lobby only (review fix 2): u -50..-36.5 is an open undercroft joined to the portal, with the café volume in it
add("M_Bar_Ground_W", [G(B_W + r, T_N - INS), G(T_E - INS, T_N - INS), G(T_E - INS, B_S + r), G(GF_W_E, B_S + r),
                       G(GF_W_E, bn), G(B_W + r, bn)], Z_SOFFIT, mat="MAT_DarkBrick", roofmat="MAT_DarkBrick")
add("M_Cafe", rectG(*CAFE), Z_SOFFIT, mat="MAT_MetalPanel", roofmat="MAT_MetalPanel")
add("M_Bar_Ground_E", rectG(PORT_E, B_E - r, B_S + r, bn), Z_SOFFIT, mat="MAT_DarkBrick", roofmat="MAT_DarkBrick")

# ---- service yard east of the bar (covered dumpster / loading area against Porter Hall) ----
add("M_ServiceYard_N", rectG(B_E, Y_E, Y_MID, Y_N), Z_YARD, mat="MAT_DarkBrick", roofmat="MAT_MetalPanel")
add("M_ServiceYard_S", rectG(Y_S_W, Y_S_E, Y_S, Y_MID), Z_YARD_S, mat="MAT_DarkBrick", roofmat="MAT_MetalPanel")

# ---- tower rooftop (grid G boxes measured from the 1 m p90 grid; see NOTES) ----
MECH = [("M_RoofPenthouse", (-71.0, -63.0, -416.0, -402.0), 30.50),     # main mech penthouse
        ("M_RoofMech_PH_N", (-70.0, -66.0, -402.0, -399.0), 29.55),     # step on the penthouse's north end
        ("M_RoofMech_N", (-71.0, -63.0, -399.0, -393.0), 28.85),        # AHU block north of the penthouse
        ("M_RoofMech_E1", (-63.0, -60.0, -405.0, -398.0), 28.45),
        ("M_RoofMech_E2", (-63.0, -58.0, -398.0, -395.0), 28.05),
        ("M_RoofMech_W_Fans", (-76.0, -74.0, -405.0, -398.0), 30.50),   # exhaust fans / stacks (30.2-31.3)
        ("M_RoofMech_W", (-74.0, -71.0, -405.0, -398.0), 28.60),
        ("M_RoofMech_SE", (-64.0, -59.5, -418.0, -414.5), 29.25),
        ("M_RoofMech_SE2", (-62.0, -57.0, -414.2, -410.8), 27.85),     # review fix 7 (lidar v -414..-411)
        ("M_RoofMech_C", (-66.0, -63.0, -402.0, -398.5), 28.30),        # review fix 6 (raw points 28.2-28.4)
        ("M_TowerLedge_E", (-56.2, -55.2, T_S + PAR_W, T_N - PAR_W), 27.50)]   # review fix 8 (27.1-27.6 at u -56..-55)
for n, (u0, u1, v0, v1), top in MECH:
    add(n, rectG(u0, u1, v0, v1), top, base=Z_TOWER, mat="MAT_MetalPanel")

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
    "MAT_DarkBrick": ((0.07, 0.07, 0.075, 1), 0.85, 0.0),          # black brick of the plinth / ground storey
    "MAT_AluminiumChampagne": ((0.80, 0.76, 0.67, 1), 0.5, 0.2),   # champagne aluminium panels + fins (warm, near-white, matte)
    "MAT_Glass": ((0.10, 0.14, 0.18, 1), 0.08, 0.25),
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),           # rooftop mech / screens
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),
    "MAT_GreenRoof": ((0.22, 0.24, 0.17, 1), 0.95, 0.0),           # sedum trays on the bar roof (reads dark in imagery)
    "MAT_Concrete": ((0.66, 0.65, 0.62, 1), 0.9, 0.0),             # plaza paving on the plinth roof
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
