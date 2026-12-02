"""Roberts Engineering Hall massing (PASS 1). Re-runnable; run headless:

    blender -b blender/roberts_hall.blend --python blender/reference/roberts_hall/src/massing.py

Rebuilds collection ROBERTS_HALL > ROBERTS_HALL_MASSING from the numbers below and saves the .blend.
Plan numbers are in the building grid frame G: u along TH = -15.5 deg (ESE, across the building), v = 90 deg
further (NNE, along the long axis):  x = u cos TH - v sin TH,  y = u sin TH + v cos TH. This is the same frame as
hamerschlag_hall/src/massing.py (TH -15.5, same origin), so u/v numbers can be compared directly.
Every number comes from the 2024 USGS lidar (src/lidar_probe.py: fine / vprof / uprof, src/map05.py 0.5 m maps):
wall lines from the outermost roof returns, roof levels from point medians. The OSM outline is ~2 m east of the lidar
walls and skewed by ~0.5 deg (it suggests TH -16; the lidar wall lines are straight in -15.5). See ../NOTES.md.

Building (George A. Roberts Engineering Hall, Payette Associates, 1993-97): a long buff-brick block hung on the
Junction Hollow escarpment west of Hamerschlag Hall, ~20 m tall on the hollow side and ~9 m above the light well
on the Hamerschlag side.
  * M_WestBand     - the full-height west (hollow) front, flat roof terrace 7.81 (u -79.6..-74.6)
  * M_Body         - the main body behind it: top storey set back to u -74.6 (eave 10.75), shallow two-sided
                     metal roof up to a raised flat ridge band 12.85 (u -65.9..-62.9), down to 10.88 at u -57.2,
                     and a 7.86 ledge along the light-well face (u -57.2..-56.0); M_LedgeS = same ledge on the south
  * M_CrossBlock / M_CrossEast - the cross wing at mid-length (v -304.8..-316.3), flat roof 12.85, running east
                     over the light well into the Hamerschlag tower (u -50.6)
  * M_Rotunda      - semicircular drum on the west front (centre u -68.5 v -310.0, r 8.4), roof 12.85
  * M_AtriumRoof / M_AtriumProw - glazed gable over the cross wing (eaves 12.85 at v -306.4 / -314.6, ridge 14.3
                     at -310.5), pointed (V-plan) west end with its tip at u -73.2 over the rotunda: flat glass 14.15
                     inside a raised V frame (M_ProwFrameN/S, 15.5)
  * M_PavilionN / M_PavilionS - prow-shaped stair/service pavilions at both ends (centre u -61.0), roof 15.28
  * M_LinkN        - low link (roof 7.86, parapet 8.9) across the light well to Hamerschlag's north wing
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/roberts_hall/ref.json"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL = "ROBERTS_HALL"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


# ---------------------------------------------------------------------------------------------
# Plan lines (G) and levels (NAVD88 - 272), all lidar
U_W = -79.6            # west (hollow) face of the full-height front
U_SET = -74.6          # set-back top storey face (step 7.81 -> 10.75)
U_E = -56.0            # east (light-well) face
U_EAVE_E = -57.2       # east eave of the metal roof (inside the 7.86 ledge)
U_HAM = -50.6          # Hamerschlag tower west face (TU0 in hamerschlag_hall massing; cross wing ends here)
U_HAM_WING = -49.0     # Hamerschlag north wing west face (U_WW there; the north link ends here)
V_N_BAND, V_S_BAND = -274.6, -346.9     # west band north / south faces
V_N, V_S = -275.4, -345.3               # body north face / south face of the set-back roof
V_S_LEDGE = -346.3                      # 7.86 ledge south of the body roof
Z_TERRACE = 7.81       # west roof terrace
Z_EAVE_W = 10.75
Z_RIDGE = 12.85        # flat ridge band, cross-wing roof, rotunda roof
Z_LEDGE = 7.86         # east / south ledge, north link roof
# body section (u, z) west -> east, top surface only
BODY_TOP = [(U_SET, Z_EAVE_W), (-72.0, Z_EAVE_W), (-65.9, 12.27), (-65.9, Z_RIDGE), (-62.9, Z_RIDGE),
            (-62.9, 12.32), (U_EAVE_E, 10.88), (U_EAVE_E, Z_LEDGE), (U_E, Z_LEDGE)]

# cross wing and atrium
V_X_N, V_X_S = -304.8, -316.3           # cross block over the body
V_XE_N, V_XE_S = -304.6, -316.4         # east part over the light well
V_AT_N, V_AT_S = -306.4, -314.6         # atrium glass eaves
V_AT_R = (V_AT_N + V_AT_S) / 2          # ridge -310.5
Z_AT_RIDGE = 14.30
Z_AT_EAVE = 13.30                       # atrium eaves (lidar 13.3-13.5 at v -306.4 / -314.6; review fix, was 12.85)
Z_CROSS = 12.83                         # cross-block top (lidar 12.79-12.84); 2 cm under the 12.85 ridge band and
                                        # rotunda roof so the coplanar overlaps don't z-fight (review fix)
Z_BLADE_TIP, Z_BLADE_END = 16.0, 14.5   # V-prow blades: top slopes from the tip down to the eave ends (lidar)
BLADE_W = 0.35
Z_PROW, Z_FRAME = 14.15, 15.50          # flat glazing inside the V prow, raised V frame beams
U_AT_W, U_TIP = -66.8, -73.2            # where the V prow meets the eaves, tip of the V prow
ROT_C, ROT_R, Z_ROT = (-68.5, -310.0), 8.4, 12.85

# pavilions (prow plans), centred on u -61.0
PAV_N = [(-66.2, -276.0), (-55.9, -276.0), (-55.9, -275.0), (-60.5, -266.9), (-61.6, -266.9), (-66.2, -274.8)]
PAV_S = [(-66.2, -344.6), (-55.6, -344.6), (-55.6, -345.3), (-60.2, -353.9), (-61.4, -353.9), (-66.2, -345.3)]
Z_PAV = 15.28

MATS = {
    "MAT_BuffBrick": (0.80, 0.72, 0.56, 1),       # buff brick matching Hamerschlag (imagery)
    "MAT_MetalRoof": (0.60, 0.61, 0.58, 1),       # light grey metal roof of the body (top-down imagery)
    "MAT_RoofMembrane": (0.62, 0.60, 0.56, 1),    # flat roofs: west terrace, cross wing, pavilions, link
    "MAT_AtriumGlass": (0.32, 0.42, 0.47, 1),     # glazed gable over the cross wing
    "MAT_MetalPanel": (0.78, 0.78, 0.76, 1),      # rooftop units on the pavilions
    "MAT_WhiteMetal": (0.88, 0.88, 0.86, 1),      # V-prow blades, atrium upstands (white edges in imagery)
    "MAT_Louvre": (0.30, 0.31, 0.31, 1),          # fan grilles on the pavilion units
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


def base_ring(ring_g):
    return round(ground_min([W(u, v) for u, v in ring_g]) - 1.0, 2)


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
        bsdf.inputs["Roughness"].default_value = 0.1 if "Glass" in n else (0.45 if "Metal" in n else 0.85)
        bsdf.inputs["Metallic"].default_value = 0.5 if "Metal" in n else 0.0

built = []


def finish(name, bm, wall, roof, slope=None):
    """normals out; material by face normal: up -> roof, sloped -> slope, else wall."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mats = [wall]
    for m in (roof, slope):
        if m and m not in mats:
            mats.append(m)
    for f in bm.faces:
        nz = f.normal.z
        if nz > 0.9 and roof:
            f.material_index = mats.index(roof)
        elif 0.2 < nz <= 0.9 and slope:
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


def prism(name, ring_g, z0, z1, wall="MAT_BuffBrick", roof="MAT_RoofMembrane"):
    """closed vertical prism over a G polygon (CCW in G); z0 None = ground under it - 1 m."""
    if z0 is None:
        z0 = base_ring(ring_g)
    ring = [W(u, v) for u, v in ring_g]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    n = len(ring)
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    return finish(name, bm, wall, roof)


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_BuffBrick", roof="MAT_RoofMembrane"):
    u0, u1 = sorted((u0, u1))
    v0, v1 = sorted((v0, v1))
    return prism(name, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, wall, roof)


def extrude_uz(name, v0, v1, prof, wall="MAT_BuffBrick", roof="MAT_MetalRoof", slope=None):
    """closed solid: polygon prof [(u, z), ...] in the u-z plane, extruded along v from v0 to v1."""
    bm = bmesh.new()
    a = [bm.verts.new((*W(u, v0), z)) for u, z in prof]
    b = [bm.verts.new((*W(u, v1), z)) for u, z in prof]
    n = len(prof)
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return finish(name, bm, wall, roof, slope)


def extrude_vz(name, u0, u1, prof, wall="MAT_BuffBrick", roof="MAT_RoofMembrane", slope=None):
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


def cylinder(name, cu, cv, r, z0, z1, seg=32, wall="MAT_BuffBrick", roof="MAT_RoofMembrane"):
    ring = [(cu + r * math.cos(2 * math.pi * k / seg), cv + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    return prism(name, ring, z0, z1, wall, roof)


# ---------------------------------------------------------------------------------------------
# 1. Full-height west front with the 7.81 roof terrace
box("M_WestBand", U_W, U_SET + 0.3, V_S_BAND, V_N_BAND, None, Z_TERRACE)

# 2. Main body: set-back top storey + shallow metal roof with a flat ridge band, east ledge
z_body = base_ring([(U_SET, V_S), (U_E, V_S), (U_E, V_N), (U_SET, V_N)])
extrude_uz("M_Body", V_S, V_N, [(U_SET, z_body)] + BODY_TOP + [(U_E, z_body)])
box("M_LedgeS", U_SET, U_E, V_S_LEDGE, V_S + 0.3, None, Z_LEDGE)

# 3. Cross wing at mid-length: flat 12.85 over the body, continuing east over the light well to Hamerschlag
box("M_CrossBlock", U_SET, U_E, V_X_S, V_X_N, 10.0, Z_CROSS)
box("M_CrossEast", U_E - 0.3, U_HAM, V_XE_S, V_XE_N, None, Z_RIDGE)

# 4. Rotunda (semicircular drum) on the west front; its east half is buried in the body
cylinder("M_Rotunda", ROT_C[0], ROT_C[1], ROT_R, None, Z_ROT)

# 5. Glazed atrium gable over the cross wing, with the V-plan prow over the rotunda
Z_AT0 = Z_RIDGE - 0.25
at_ob = extrude_vz("M_AtriumRoof", U_AT_W, U_HAM,
                   [(V_AT_N, Z_AT0), (V_AT_N, Z_AT_EAVE), (V_AT_R, Z_AT_RIDGE), (V_AT_S, Z_AT_EAVE), (V_AT_S, Z_AT0)],
                   wall="MAT_AtriumGlass", roof="MAT_AtriumGlass", slope="MAT_AtriumGlass")
# opaque white upstands along both eaves (12.6 -> 13.30); the gable ends stay glass
_am = at_ob.data
_am.materials.append(bpy.data.materials["MAT_WhiteMetal"])
for _p in _am.polygons:
    if abs(_p.normal.z) < 0.2:
        _vs = [(-_am.vertices[i].co.x * S_ + _am.vertices[i].co.y * C_) for i in _p.vertices]
        if all(abs(v - V_AT_N) < 0.02 for v in _vs) or all(abs(v - V_AT_S) < 0.02 for v in _vs):
            _p.material_index = len(_am.materials) - 1
# prow: the lidar reads ~14.15 inside the V (flat glazing), framed by a raised V beam (15-16) on both arms
prism("M_AtriumProw", [(U_AT_W, V_AT_S), (U_AT_W, V_AT_N), (U_TIP, V_AT_R)], Z_AT0, Z_PROW,
      wall="MAT_AtriumGlass", roof="MAT_AtriumGlass")
# V-prow blades (review fix): thin white blades standing on the prow glass, top sloping from 16.0 at the tip down to
# 14.5 at the eave ends (lidar uprof/vprof), instead of 0.9 m solid flat-topped boxes
for nm, (ua, va) in (("M_ProwFrameN", (U_AT_W, V_AT_N)), ("M_ProwFrameS", (U_AT_W, V_AT_S))):
    du, dv = ua - U_TIP, va - V_AT_R
    L = math.hypot(du, dv)
    pu, pv = -dv / L * BLADE_W / 2, du / L * BLADE_W / 2
    zb = Z_PROW - 0.12
    ring = [(U_TIP + pu, V_AT_R + pv), (ua + pu, va + pv), (ua - pu, va - pv), (U_TIP - pu, V_AT_R - pv)]
    ztop = [Z_BLADE_TIP, Z_BLADE_END, Z_BLADE_END, Z_BLADE_TIP]
    bm = bmesh.new()
    bot = [bm.verts.new((*W(u, v), zb)) for u, v in ring]
    top = [bm.verts.new((*W(u, v), z)) for (u, v), z in zip(ring, ztop)]
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    for i in range(4):
        bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    finish(nm, bm, "MAT_WhiteMetal", "MAT_WhiteMetal")

# 6. Corner pavilions (prow plans) with their rooftop units
prism("M_PavilionN", PAV_N, None, Z_PAV)
prism("M_PavilionS", PAV_S, None, Z_PAV)
# two round fan units side by side on each pavilion (Google top-down; review fix), same footprint and lidar heights
for tag, (u0, u1, v0, v1, zt) in (("N", (-63.1, -59.4, -273.8, -271.8, 16.90)), ("S", (-64.2, -59.6, -348.2, -345.3, 17.20))):
    r = min((u1 - u0) / 4, (v1 - v0) / 2) - 0.05
    vc = (v0 + v1) / 2
    for k, uc in enumerate((u0 + (u1 - u0) * 0.25, u0 + (u1 - u0) * 0.75)):
        cylinder(f"M_PavFan{tag}{k + 1}", uc, vc, r, Z_PAV - 0.2, zt, seg=12, wall="MAT_MetalPanel", roof="MAT_Louvre")

# 7. North link across the light well to Hamerschlag (roof 7.85, parapet 8.9 on the north edge)
box("M_LinkN", U_E - 0.4, U_HAM_WING, -275.2, -270.9, None, Z_LEDGE)
box("M_LinkNPar", U_E - 0.4, U_HAM_WING, -271.8, -270.9, Z_LEDGE - 0.3, 8.90, roof="MAT_BuffBrick")

if __name__ == "__main__":                # facades.py re-execs this file without saving
    bpy.ops.wm.save_mainfile()
tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print("ROBERTS MASSING built", len(built), "objects, ~tris", tris)
for b in built:
    print("  ", b)
