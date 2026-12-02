"""Wean Hall massing (PASS 1). Re-runnable; run in background Blender:

    blender -b blender/wean_hall.blend --python blender/reference/wean_hall/src/massing.py

Rebuilds collection WEAN_HALL > WEAN_HALL_MASSING from the numbers below and saves the .blend.
Plan numbers are in the building grid frame G: u along TH = -16.0 deg (the long axis, 16 deg clockwise from
east, i.e. ESE), v = 90 deg further (NNE):  x = u cos TH - v sin TH,  y = u sin TH + v cos TH.
Every number comes from the 2024 USGS lidar (src/lidar_probe.py: vprof/uprof/fine/blobs/dsmprof):
wall lines from the clusters of wall-height returns, roof levels from roof-point medians, the sloped
louvre crown of the slab from 0.5 m profiles (45 deg both sides). See ../NOTES.md.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/wean_hall/ref.json"
TH = -16.0
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL = "WEAN_HALL"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


# ---------------------------------------------------------------------------------------------
# Key levels (lidar, NAVD88 - 272)
Z_DECK = 31.80        # flat roofs of the 8-storey body (wings, north annex, east block) = mechanical deck
Z_PARA = 33.05        # parapet / wall top of the 8-storey body, also the eave of the slab's louvre crown
Z_SLAB_ROOF = 38.45   # roof of the louvred mechanical crown (38.38 S .. 38.50 N)
Z_CAP_N = 39.40       # cap beam at the top of the north louvre slope
Z_CAP_S = 39.35       # cap band at the top of the south louvre slope (DSM reads one 3 m band)
Z_JOINT = 36.58       # lower roof of the central core / movement joint (u 32.8..37.3) and north stair tower

# Slab (the long E-W bar): wall faces v -242.6 (N) / -267.9 (S). The crown section (v, z), north -> south, is
# assembled per u segment from a north part, a roof level and a south part (export pass, after the review):
#   north "std"   west half: 45 deg louvre slope 33.05 @ -242.9 -> 36.95 @ -246.7, cap beam 39.40 to -247.9
#   north "east"  east of the north tower: the same, 0.6 m further north (raw cap peak at v -246.5, slope 35.9 @ -245.5)
#   north "tower" behind the north stair tower (u 37.3..43.6): no cap beam; the tower's 36.58 roof runs to v -248
#   north "joint" central core: slope up to the 36.58 joint roof
#   south "std"   west half: cap band 39.35 over v -260.6..-263.8, slope 37.05 @ -263.8 -> 32.95 @ -267.7
#   south "east"  east of the annex: the band is only v -262.3..-263.1 (DSM 38.48 @ -261, 37.5 @ -263.5), slope from 37.4
#   south "annex" over the south annex (u 34.5..46.5): no louvres. The lidar sees the 31.85 deck from v -264.0 to the
#                 parapet, a solid panel (face v -264.0, top 37.2; two small windows, facades.py) and the 39.35 band.
#   south "joint" central core: slope down from the 36.58 joint roof
V_SN, V_SS = -242.4, -267.9
NORTH = {
    "std": [(V_SN, Z_PARA), (-242.9, Z_PARA), (-246.7, 36.95), (-246.7, Z_CAP_N), (-247.9, Z_CAP_N)],
    "east": [(V_SN, Z_PARA), (-242.6, Z_PARA), (-246.1, 36.55), (-246.1, Z_CAP_N), (-247.3, Z_CAP_N)],
    # tower / joint slopes end at the tower's south face (v -246.7) so their 36.58 roofs abut it instead of overlapping
    "tower": [(V_SN, Z_PARA), (-242.9, Z_PARA), (-246.7, Z_JOINT), (-248.0, Z_JOINT)],
    "joint": [(V_SN, Z_PARA), (-242.9, Z_PARA), (-246.7, Z_JOINT)],
}
V_BAND_E = (-262.3, -263.1)       # east/annex cap band (v north, v south)
V_PANEL, Z_PANEL, Z_ADECK = -264.0, 37.20, 31.85
SOUTH = {
    "std": [(-260.6, Z_CAP_S), (-263.8, Z_CAP_S), (-263.8, 37.05), (-267.7, Z_PARA - 0.1), (V_SS, Z_PARA - 0.1)],
    "east": [(V_BAND_E[0], Z_CAP_S), (V_BAND_E[1], Z_CAP_S), (V_BAND_E[1], 37.40), (-267.7, Z_PARA - 0.1),
             (V_SS, Z_PARA - 0.1)],
    "annex": [(V_BAND_E[0], Z_CAP_S), (V_BAND_E[1], Z_CAP_S), (V_BAND_E[1], Z_PANEL), (V_PANEL, Z_PANEL),
              (V_PANEL, Z_ADECK), (-267.3, Z_ADECK), (-267.3, Z_PARA), (V_SS, Z_PARA)],
    "joint": [(-267.7 + (Z_JOINT - Z_PARA + 0.1), Z_JOINT), (-267.7, Z_PARA - 0.1), (V_SS, Z_PARA - 0.1)],
}


def crown(north, south, roof):
    """section polygon (v, z) of the slab crown from the north wall top to the south wall top"""
    n, s_ = NORTH[north], SOUTH[south]
    out = list(n)
    if abs(out[-1][1] - roof) > 1e-6:
        out.append((out[-1][0], roof))
    if abs(s_[0][1] - roof) > 1e-6:
        out.append((s_[0][0], roof))
    return out + list(s_)


# u segments of the slab: (name, u0, u1, north, south, roof)
SLAB_SEGS = [
    ("M_SlabWest", 1.5, 32.8, "std", "std", Z_SLAB_ROOF),
    ("M_SlabJoint", 32.8, 34.5, "joint", "joint", Z_JOINT),
    ("M_SlabJointA", 34.5, 37.3, "joint", "annex", Z_JOINT),
    ("M_SlabTower", 37.3, 43.6, "tower", "annex", Z_SLAB_ROOF),
    ("M_SlabAnnexE", 43.6, 46.5, "east", "annex", Z_SLAB_ROOF),
    ("M_SlabEast", 46.5, 96.0, "east", "east", Z_SLAB_ROOF),
]
SLAB_U = dict(w=1.5, joint0=32.8, joint1=37.3, e=96.0)

MATS = {
    "MAT_Concrete": (0.70, 0.64, 0.54, 1),       # tan board-formed / precast concrete (all elevations)
    "MAT_RoofMembrane": (0.55, 0.55, 0.53, 1),   # grey flat roofs
    "MAT_MetalLouvre": (0.62, 0.58, 0.50, 1),    # sloped louvre screen of the mechanical crown (concrete-coloured)
    "MAT_MetalPanel": (0.78, 0.78, 0.76, 1),     # rooftop plant, cooling towers, ducts
    "MAT_RoofMembraneRed": (0.50, 0.30, 0.22, 1),  # south annex roof (reddish-brown in imagery)
    "MAT_Glass": (0.10, 0.13, 0.15, 1),          # bridge stub glazing (same as NSH M_BridgeWean)
    "MAT_CopperRoof": (0.30, 0.55, 0.47, 1),     # green barrel roof of the NSH bridge (NSH colour)
}

# ---------------------------------------------------------------------------------------------
ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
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
    for j in range(int((min(ys) - buf - Y0) / CELL), int((max(ys) + buf - Y0) / CELL) + 2):
        for i in range(int((min(xs) - buf - X0) / CELL), int((max(xs) + buf - X0) / CELL) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * CELL, Y0 + j * CELL
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


def base_of(u0, u1, v0, v1):
    return round(ground_min(rect(u0, u1, v0, v1)) - 1.0, 2)


parent = bpy.data.collections.get(COLL)
if parent is None:
    parent = bpy.data.collections.new(COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.45 if "Metal" in n or "Glass" in n else 0.85
        bsdf.inputs["Metallic"].default_value = 0.5 if "Metal" in n else 0.0
        if n == "MAT_CopperRoof":                       # NSH: roughness 0.45, metallic 0.5
            bsdf.inputs["Roughness"].default_value = 0.45
            bsdf.inputs["Metallic"].default_value = 0.5

built = []


def finish(name, bm, wall, roof, slope=None):
    """normals out; material by face normal: up -> roof, sloped -> slope, else wall."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mats = [wall]
    for m in (roof, slope):
        if m and m not in mats:
            mats.append(m)
    for f in bm.faces:
        nz = f.normal.z
        if nz > 0.95 and roof:
            f.material_index = mats.index(roof)
        elif 0.2 < nz <= 0.95 and slope:
            f.material_index = mats.index(slope)
        elif nz > 0.2 and roof:
            f.material_index = mats.index(roof)
        else:
            f.material_index = 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    zs = [v.co.z for v in me.vertices]
    built.append((name, round(min(zs), 2), round(max(zs), 2), len(me.polygons)))
    return ob


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_Concrete", roof="MAT_RoofMembrane"):
    """closed prism over a G rectangle (v0 < v1 or not, any order)."""
    u0, u1 = sorted((u0, u1))
    v0, v1 = sorted((v0, v1))
    if z0 is None:
        z0 = base_of(u0, u1, v0, v1)
    ring = rect(u0, u1, v0, v1)   # CCW
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    for i in range(4):
        bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    return finish(name, bm, wall, roof)


def extrude_vz(name, u0, u1, prof, wall="MAT_Concrete", roof="MAT_RoofMembrane", slope="MAT_MetalLouvre"):
    """closed solid: polygon prof [(v, z), ...] in the v-z plane, extruded along u from u0 to u1."""
    bm = bmesh.new()
    a = [bm.verts.new((*W(u0, v), z)) for v, z in prof]
    b = [bm.verts.new((*W(u1, v), z)) for v, z in prof]
    n = len(prof)
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return finish(name, bm, wall, roof, slope)


def parapets(prefix, u0, u1, v0, v1, z0, z1, sides, t=0.6):
    """thin parapet walls on the named sides (N = v1, S = v0, W = u0, E = u1) of a G rectangle."""
    v0, v1 = sorted((v0, v1))
    if "N" in sides:
        box(prefix + "_N", u0, u1, v1 - t, v1, z0, z1, roof="MAT_Concrete")
    if "S" in sides:
        box(prefix + "_S", u0, u1, v0, v0 + t, z0, z1, roof="MAT_Concrete")
    if "W" in sides:
        box(prefix + "_W", u0, u0 + t, v0, v1, z0, z1, roof="MAT_Concrete")
    if "E" in sides:
        box(prefix + "_E", u1 - t, u1, v0, v1, z0, z1, roof="MAT_Concrete")


# ---------------------------------------------------------------------------------------------
# 1. The slab: 8-storey body + louvred mechanical crown, in u segments (SLAB_SEGS)
z_slab = base_of(SLAB_U["w"], SLAB_U["e"], V_SS, V_SN)
for nm, a, b, kn, ks, roof in SLAB_SEGS:
    extrude_vz(nm, a, b, [(V_SN, z_slab)] + crown(kn, ks, roof) + [(V_SS, z_slab)])
# crown end walls (parapet 39.4 at both ends of the slab roof)
box("M_SlabCapEndW", SLAB_U["w"], SLAB_U["w"] + 0.7, -260.6, -247.9, Z_SLAB_ROOF - 0.3, Z_CAP_N, roof="MAT_Concrete")
box("M_SlabCapEndE", SLAB_U["e"] - 0.7, SLAB_U["e"], -260.6, -247.9, Z_SLAB_ROOF - 0.3, Z_CAP_N, roof="MAT_Concrete")

# 2. North stair tower at the middle of the north face (u 34.7..44.3): roof 36.58 inside a 39.4 parapet ring
box("M_NorthTower", 34.7, 44.3, -246.7, -236.8, None, Z_JOINT)
parapets("M_NorthTowerPar", 34.7, 44.3, -246.7, -236.8, Z_JOINT - 0.3, Z_CAP_N, "NWE", t=0.8)

# 3. North annex (east half of the north side, u 44.3..93.7), deck roof, three cooling towers on it
box("M_NorthAnnex", 44.3, 93.7, -243.0, -234.0, None, Z_DECK)
parapets("M_NorthAnnexPar", 44.3, 93.7, -243.0, -234.0, Z_DECK - 0.3, Z_PARA, "N", t=0.5)
for k, (a, b) in enumerate([(53.6, 59.0), (65.5, 71.0), (77.8, 83.4)], 1):
    box(f"M_CoolingTower{k}", a, b, -243.0, -236.8, Z_DECK - 0.3, 39.75, wall="MAT_MetalPanel", roof="MAT_MetalPanel")

# 4. North bump at the NE (u 86.6..94.2) to v -228.2
box("M_NorthBump", 86.6, 94.2, -234.3, -228.2, None, Z_DECK)
parapets("M_NorthBumpPar", 86.6, 94.2, -234.3, -228.2, Z_DECK - 0.3, Z_PARA, "NWE", t=0.5)

# 5. NE screen wedge (u 89.2..93.7): louvre slope rising south from the north annex parapet to 39.3
box_prof = [(-234.0, Z_DECK - 0.3), (-234.0, Z_PARA), (-240.6, 39.30), (-242.4, 39.30), (-242.4, 37.25),
            (-246.6, 37.25), (-246.6, Z_DECK - 0.3)]
extrude_vz("M_NEScreen", 89.2, 93.7, box_prof)

# 6. NE tower (u 93.7..99.4), roof 40.85
# lidar: the 41 m roof reaches u 100.2 (export pass, review defect 9)
box("M_NETower", 93.7, 100.2, -243.0, -233.3, None, 40.85)

# 7. East block (u 96.0..104.9) deck roof with a raised core (35.0), and the low nub toward Doherty
box("M_EastBlock", 95.5, 104.9, -267.7, -232.9, None, Z_DECK)
parapets("M_EastBlockPar", 95.5, 104.9, -267.7, -232.9, Z_DECK - 0.3, Z_PARA, "NES", t=0.5)
box("M_EastCore", 100.2, 104.6, -258.6, -239.6, Z_DECK - 0.3, 35.00)
box("M_EastNub", 104.6, 110.5, -261.5, -254.7, None, 30.80)
parapets("M_EastNubPar", 104.6, 110.5, -261.5, -254.7, 30.5, 31.90, "NES", t=0.5)
# the south half of the nub roof reads 32.1-32.9 (plant / a raised box), the north half 30.8 (review defect 10)
box("M_EastNubPlant", 105.2, 109.9, -261.0, -258.0, 30.5, 32.30, wall="MAT_MetalPanel", roof="MAT_MetalPanel")

# 7b. Service sheds filling the yard between the east block (u 104.9) and Doherty's west wall (u 110.0):
#     flat roofs at 4.90 (v -236.0..-246.0, one storey at floor-2 level) and 2.20 (v -230.8..-235.8, ~5 m above
#     the yard at -3). A ramp/stair (7.5 -> 10.5, v -249..-254) and a tree over the 4.9 roof are not modelled.
box("M_EastShedS", 104.6, 110.0, -246.0, -236.0, None, 4.90)
box("M_EastShedN", 104.6, 110.0, -235.8, -230.8, None, 2.20)

# 8. West wing (u -17.2..1.5, v -255.2..-268.2) and NW wing (u -5.1..1.5, v -242.6..-251.6); an open notch
#    (lidar sees the ground) separates them at u -5..1.5, v -251.6..-255.2
box("M_WestWing", -17.2, SLAB_U["w"] + 0.3, -268.2, -255.2, None, Z_DECK)
parapets("M_WestWingPar", -17.2, SLAB_U["w"] + 0.3, -268.2, -255.2, Z_DECK - 0.3, Z_PARA, "NWS", t=0.5)
# stair head steps: 33.2 over u -16.5..-13, 35.3 over u -13..-8.8 (DSM 33.0 @ u -16..-14, 35.3 @ u -11..-10)
box("M_WestStairLow", -16.5, -13.0, -268.15, -262.0, Z_DECK - 0.3, 33.20)
box("M_WestStair", -13.0, -8.8, -268.15, -262.0, Z_DECK - 0.3, 35.30)
box("M_NWWing", -5.1, SLAB_U["w"] + 0.3, -251.6, -242.4, None, Z_DECK)
parapets("M_NWWingPar", -5.1, SLAB_U["w"] + 0.3, -251.6, -242.4, Z_DECK - 0.3, Z_PARA, "NWS", t=0.5)

# 9. South annex on the campus side (u 32.9..47.2, v -285.0..-271.7): roof 29.0, parapet 30.05, and a
#    sloped link roof down to 27.1 against the slab's south wall
box("M_SouthAnnex", 32.9, 47.2, -285.0, -271.7, None, 29.00, roof="MAT_RoofMembraneRed")
parapets("M_SouthAnnexPar", 32.9, 47.2, -285.0, -271.7, 28.7, 30.05, "WSE", t=0.5)
z_ann = base_of(32.9, 47.2, -285.0, -267.9)
extrude_vz("M_SouthAnnexLink", 32.9, 47.2,
           [(-271.7, z_ann), (-271.7, 30.05), (-268.9, 27.10), (V_SS + 0.2, 27.10), (V_SS + 0.2, z_ann)],
           roof="MAT_RoofMembraneRed", slope="MAT_RoofMembraneRed")

# 10. Rooftop plant on the slab roof (blobs > 0.6 m above 38.45)
R = Z_SLAB_ROOF - 0.2
box("M_PlantDeck", 38.0, 47.0, -258.3, -250.5, R, 40.20, wall="MAT_MetalPanel", roof="MAT_MetalPanel")
box("M_PlantStack", 40.0, 42.1, -258.0, -250.9, R, 44.30, wall="MAT_MetalPanel", roof="MAT_MetalPanel")
box("M_Duct", 47.0, 71.0, -257.0, -253.5, R, 40.60, wall="MAT_MetalPanel", roof="MAT_MetalPanel")
box("M_RoofBoxW", 15.0, 16.5, -255.3, -253.3, R, 39.30, wall="MAT_MetalPanel", roof="MAT_MetalPanel")
box("M_RoofBoxC", 47.5, 52.0, -251.6, -250.0, R, 39.20, wall="MAT_MetalPanel", roof="MAT_MetalPanel")
box("M_RoofBoxE", 87.5, 89.5, -259.3, -257.8, R, 40.30, wall="MAT_MetalPanel", roof="MAT_MetalPanel")
# export pass: two plant boxes the verify worst cells pointed at (lidar blobs 39.3-39.5 and 41.9-42.7)
box("M_RoofBoxS", 47.0, 53.5, -262.2, -259.6, R, 39.45, wall="MAT_MetalPanel", roof="MAT_MetalPanel")
box("M_NETowerPlant", 96.8, 99.9, -242.6, -238.6, 40.6, 41.90, wall="MAT_MetalPanel", roof="MAT_MetalPanel")
PV_ROWS = [(-249.8, -248.3), (-253.3, -251.3), (-256.9, -254.8), (-259.8, -258.3)]   # lidar blobs
for k, (a, b) in enumerate(PV_ROWS, 1):
    box(f"M_PVRow{k}", 73.7, 82.8, a, b, R, 39.20, wall="MAT_MetalPanel", roof="MAT_MetalPanel")

# 11. Stub of the Newell-Simon bridge: NSH's hero cuts it at v_nsh -228.6 (frame TH -15.6, u 40.8..46.0);
#     the lidar shows it continuing at 13-14 m to the north tower / annex face. Same section as M_BridgeWean.
THN = math.radians(-15.6)


def WN(u, v):
    return (u * math.cos(THN) - v * math.sin(THN), u * math.sin(THN) + v * math.cos(THN))


def bridge_stub(name, u0, u1, v_from, v_to, z0, zs, zr):
    sec = [(0.0, z0), (1.0, z0), (1.0, zs), (0.75, zs + 0.52 * (zr - zs) * 1.4), (0.5, zr),
           (0.25, zs + 0.52 * (zr - zs) * 1.4), (0.0, zs)]
    bm = bmesh.new()
    a = [bm.verts.new((*WN(u0 + t * (u1 - u0), v_from), z)) for t, z in sec]
    b = [bm.verts.new((*WN(u0 + t * (u1 - u0), v_to), z)) for t, z in sec]
    n = len(sec)
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return finish(name, bm, "MAT_Glass", "MAT_CopperRoof", "MAT_CopperRoof")


# NSH frame v -228.6 -> Wean face: extend 8.6 m south (reaches G v ~ -237.0 at the tower, into the annex east of u 45)
bridge_stub("M_BridgeStub", 40.8, 46.0, -228.6, -237.6, 8.95, 12.75, 13.45)

bpy.ops.wm.save_mainfile()
tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print("WEAN MASSING built", len(built), "objects, ~tris", tris)
for b in built:
    print("  ", b)
