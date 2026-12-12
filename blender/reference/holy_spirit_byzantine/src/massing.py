"""Holy Spirit Byzantine Catholic Church (4815 Fifth Ave at Clyde St, Oakland; Williams, Trebilcock, Whitehead and
Associates, begun 1960, dedicated 1962; modernist Byzantine) massing (PASS 1).  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/holy_spirit_byzantine.blend \
        --python blender/reference/holy_spirit_byzantine/src/massing.py

Rebuilds HOLY_SPIRIT_BYZANTINE > HOLY_SPIRIT_BYZANTINE_MASSING and saves the .blend.  Not a CMU building (cmu:false).

Plan frame TH = 35.2 deg CCW from east (the nave and transept roof edges are straight in it to +-0.15 m):
  u runs along the nave, from the mosaic (west) front at Clyde St / Fifth Ave (u 185.8) to the east end (u 228.9);
  v runs along the transept, from the Fifth Ave (south) entrance (v 186.65) to the north entrance on the parking lot.
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
The OSM outline sits ~1 m too far +v (north-west); every number below is from the 2024 USGS 3DEP lidar
(src/grid.py, src/sec.py, src/edges.py; see NOTES.md).

  M_Nave / M_NaveRoof           u 185.8..228.9, v 192.65..206.55, eaves 14.44, ridge 17.01 on v 199.6 (pitch 0.37 = 20 deg)
  M_Transept / M_TransRoof      u 209.05..222.85, v 186.65..212.6, eaves 14.46, ridge 17.01 on u 215.95
  M_SouthPorch / M_NorthPorch   entrance blocks on the transept ends (flat tops 9.4, the "tray"), each carrying three
                                small onion domes M_Dome_S1..3 / M_Dome_N1..3 (tops 10.67 / 11.5 / 10.67)
  M_WestLanding / M_WestCanopy  raised landing (5.9) and the flat canopy (9.4) over the doors under the mosaic triptych
  M_SacristyS / M_SacristyN     one-storey blocks in the east re-entrant corners, low hips falling away from the
                                transept / nave corner (10.75 -> eaves 9.3 / 9.65)
  M_Chimney                     brick stack on the east gable, top 17.7
  M_Rectory / M_RectorySkirt_*  2-storey parish house east of the church (not in OSM). Export pass: rebuilt from the
                                lidar at 0.25 m. It is square to the world axes (x / y), NOT 27.5 deg: an L plan whose
                                east bay (x 87.8..92.2) is set back 4.4 m from the Fifth Ave front, flat roof 10.6 inside
                                a sloped pale-metal mansard skirt (11.75 -> 10.55, 0.45 m overhang), brick chimney.
  M_RectoryLink                 the low flat link (9.3) between the south sacristy and the rectory's west wall
"""
import itertools
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/holy_spirit_byzantine/ref.json"
SLUG_COLL = "HOLY_SPIRIT_BYZANTINE"

TH = math.radians(35.2)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
RIDGE = 17.01        # lidar point medians give 16.95; +0.06 = top of the shingle texture (p90 of the points)
NAVE = dict(u0=185.8, u1=228.9, v0=192.65, v1=206.55, vc=199.6)
TRANS = dict(u0=209.05, u1=222.85, v0=186.65, v1=212.6, uc=215.95)
SLOPE = 0.37
NAVE_EAVE = RIDGE - SLOPE * (NAVE["v1"] - NAVE["v0"]) / 2        # 14.38
TRANS_EAVE = RIDGE - SLOPE * (TRANS["u1"] - TRANS["u0"]) / 2     # 14.40

TRAY_TOP = 9.4
S_PORCH = dict(u0=213.5, u1=218.6, v0=184.75, v1=TRANS["v0"] + 0.3)
N_PORCH = dict(u0=213.1, u1=218.5, v0=TRANS["v1"] - 0.3, v1=214.55)
# onion domes: (u, v, r_max, top)  (lidar bumps on the trays)
DOMES_S = [(214.25, 185.7, 0.42, 10.67), (216.0, 185.7, 0.65, 11.5), (217.8, 185.7, 0.42, 10.67)]
DOMES_N = [(214.3, 213.45, 0.42, 10.67), (215.95, 213.5, 0.7, 11.47), (217.4, 213.5, 0.42, 10.69)]

W_LANDING = dict(u0=183.0, u1=NAVE["u0"] + 0.3, v0=193.2, v1=204.0, top=5.9)
W_CANOPY = dict(u0=184.0, u1=NAVE["u0"] + 0.2, v0=196.8, v1=202.4, z0=9.0, top=9.4)

SAC_S = dict(u0=TRANS["u1"] - 0.2, u1=228.6, v0=187.75, v1=NAVE["v0"] + 0.2, eave=9.3, peak=10.75,
             su=0.32, sv=0.36, uref=223.2, vref=191.5)
SAC_N = dict(u0=TRANS["u1"] - 0.2, u1=226.9, v0=NAVE["v1"] - 0.2, v1=210.6, eave=9.65, peak=10.75,
             su=0.32, sv=0.33, uref=223.2, vref=207.0)

CHIMNEY = dict(u0=226.9, u1=228.3, v0=198.0, v1=200.7, top=17.7)

# parish house / rectory east of the church: NOT in OSM (no outline anywhere in the sim), joined to the south sacristy
# by a low link (9.3).  Export pass: the lidar edges (sections at 0.25-0.5 m, src/grid.py + xy sections) are straight in
# the WORLD frame (x / y), not in the 27.5 deg min-area frame of pass 1: skirt outer edges W x 77.9, front y 281.0
# (x 77.9..88.3), set-back east bay front y 285.4 (x 88.3..92.7), E x 92.7, N y 295.7; flat roof 10.6, skirt top 11.75.
# The wall lines below sit 0.45 m inside those edges (the skirt overhang).  TH_R = 0 keeps the (p, q) helpers: p = x,
# q = y.  A sloped canopy (8.5..9.05) fills the re-entrant corner over the front door (lidar x 88.3..90, y 282.5..285.4).
TH_R = 0.0
RECT_RING_XY = [(78.4, 281.5), (87.8, 281.5), (87.8, 285.9), (92.2, 285.9), (92.2, 295.2), (78.4, 295.2)]   # CCW walls
RECTORY = dict(roof=10.6, rim=11.75, skirt_lo=10.55, over=0.45, top_in=0.1, depth_in=0.35)
RECT_CHIMNEY_XY = dict(x0=90.2, x1=91.0, y0=292.6, y1=294.2, top=13.4)      # lidar spike 12.3..13.6 on the east bay
LINK_XY = [(78.6, 285.2), (78.6, 288.8), (76.03, 288.8)]   # sacristy SE corner, its E wall at y 288.8, rectory wall

MATS = {
    "MAT_BuffBrick": (0.80, 0.69, 0.50, 1),       # light yellow-buff brick walls (Fifth Ave Street View; shared name)
    "MAT_Limestone": (0.80, 0.77, 0.69, 1),       # light stone of the gable fronts, landing, canopies (shared name)
    "MAT_RoofShingleGrey": (0.40, 0.40, 0.40, 1), # grey asphalt-shingle gable roofs (Google 3D)
    "MAT_RoofMembraneDark": (0.22, 0.22, 0.23, 1),
    "MAT_DomeSilver": (0.78, 0.79, 0.80, 1),      # aluminium onion domes
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min_uv(pts_uv, buf=1.5):
    us, vs = [p[0] for p in pts_uv], [p[1] for p in pts_uv]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 14):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 14):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


def gz(ring_uv):
    return ground_min_uv(ring_uv) - 1.0


# ------------------------------------------------------------------------------------------------ collections
parent = bpy.data.collections.get(SLUG_COLL)
if parent is None:
    parent = bpy.data.collections.new(SLUG_COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUG_COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUG_COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85
        if n == "MAT_DomeSilver":
            bsdf.inputs["Metallic"].default_value = 0.9
            bsdf.inputs["Roughness"].default_value = 0.35


def finish(name, bm, wall_mat, roof_mat):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def mesh(name, verts_uvz, faces, wall_mat="MAT_BuffBrick", roof_mat="MAT_RoofShingleGrey"):
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    return finish(name, bm, wall_mat, roof_mat)


def prism(name, ring, z0, ztop, wall_mat="MAT_BuffBrick", roof_mat="MAT_RoofMembraneDark"):
    """vertical prism over a CCW (u, v) ring, bottom z0, top ztop(u, v) (planar per ring)"""
    n = len(ring)
    vs = [(u, v, z0) for u, v in ring] + [(u, v, ztop(u, v)) for u, v in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_BuffBrick", roof_mat="MAT_RoofMembraneDark"):
    return prism(name, rect(u0, u1, v0, v1), z0, lambda u, v: z1, wall_mat, roof_mat)


def convex(name, halfspaces, wall_mat="MAT_BuffBrick", roof_mat="MAT_RoofShingleGrey"):
    """Closed convex solid = intersection of half-spaces a.(u, v, z) <= b, given in the plan frame."""
    H = [(np.array(a, float), float(b)) for a, b in halfspaces]
    pts = []
    for (a1, b1), (a2, b2), (a3, b3) in itertools.combinations(H, 3):
        M = np.array([a1, a2, a3])
        if abs(np.linalg.det(M)) < 1e-9:
            continue
        p = np.linalg.solve(M, [b1, b2, b3])
        if all(a @ p <= b + 1e-6 for a, b in H):
            if not any(np.linalg.norm(p - q) < 1e-5 for q in pts):
                pts.append(p)
    faces = []
    for a, b in H:
        on = [i for i, p in enumerate(pts) if abs(a @ p - b) < 1e-5]
        if len(on) < 3:
            continue
        cen = np.mean([pts[i] for i in on], axis=0)
        nrm = a / np.linalg.norm(a)
        e1 = np.cross(nrm, [0, 0, 1.0]) if abs(nrm[2]) < 0.9 else np.cross(nrm, [1.0, 0, 0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(nrm, e1)
        on.sort(key=lambda i: math.atan2((pts[i] - cen) @ e2, (pts[i] - cen) @ e1))
        faces.append(on)
    bm = bmesh.new()
    bv = [bm.verts.new((*W(p[0], p[1]), p[2])) for p in pts]
    for f in faces:
        try:
            bm.faces.new([bv[i] for i in f])
        except ValueError:
            pass
    return finish(name, bm, wall_mat, roof_mat)


def gable_v(name, u0, u1, v0, v1, z0, eave, ridge, uc, wall_mat="MAT_BuffBrick", roof_mat="MAT_RoofShingleGrey"):
    """gabled block, ridge along v at u = uc"""
    sec = [(u0, z0), (u1, z0), (u1, eave), (uc, ridge), (u0, eave)]
    vs = [(a, v0, z) for a, z in sec] + [(a, v1, z) for a, z in sec]
    n = 5
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def gable_u(name, u0, u1, v0, v1, z0, eave, ridge, vc, wall_mat="MAT_BuffBrick", roof_mat="MAT_RoofShingleGrey"):
    """gabled block, ridge along u at v = vc"""
    sec = [(v0, z0), (v1, z0), (v1, eave), (vc, ridge), (v0, eave)]
    vs = [(u0, a, z) for a, z in sec] + [(u1, a, z) for a, z in sec]
    n = 5
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def pq_to_uv(p, q):
    x, y = p * math.cos(TH_R) - q * math.sin(TH_R), p * math.sin(TH_R) + q * math.cos(TH_R)
    return (x * C + y * S, -x * S + y * C)


def onion(name, cu, cv, rmax, z0, top, n=8):
    """low-poly onion dome on a short drum: lathe profile (radius, z) closed at the base, pointed tip."""
    h = top - z0
    # short drum (0.55 r_max), a pinched neck (0.45 r_max), the bulb (r_max at 0.45 h) and a drawn-out point
    prof = [(0.55, 0.00), (0.55, 0.15), (0.45, 0.19), (0.78, 0.27), (0.97, 0.38), (1.00, 0.45), (0.90, 0.56),
            (0.62, 0.68), (0.32, 0.79), (0.14, 0.88), (0.06, 0.94)]
    rings = [[(cu + rmax * r * math.cos(2 * math.pi * k / n), cv + rmax * r * math.sin(2 * math.pi * k / n), z0 + h * t)
              for k in range(n)] for r, t in prof]
    vs = [p for ring in rings for p in ring] + [(cu, cv, top)]
    tip = len(vs) - 1
    faces = [list(range(n))[::-1]]
    for a in range(len(prof) - 1):
        for k in range(n):
            faces.append((a * n + k, a * n + (k + 1) % n, (a + 1) * n + (k + 1) % n, (a + 1) * n + k))
    last = (len(prof) - 1) * n
    for k in range(n):
        faces.append((last + k, last + (k + 1) % n, tip))
    return mesh(name, vs, faces, "MAT_DomeSilver", "MAT_DomeSilver")


# ------------------------------------------------------------------------------------------------ build
nv = NAVE
nave_ring = rect(nv["u0"], nv["u1"], nv["v0"], nv["v1"])
g_nave = gz(nave_ring)
# walls up to the eave line and the gable roof over them (the gable triangles at the west / east ends are walls)
box("M_Nave", nv["u0"], nv["u1"], nv["v0"], nv["v1"], g_nave, NAVE_EAVE, "MAT_BuffBrick", "MAT_RoofShingleGrey")
gable_u("M_NaveRoof", nv["u0"], nv["u1"], nv["v0"], nv["v1"], NAVE_EAVE - 0.3, NAVE_EAVE, RIDGE, nv["vc"])

t = TRANS
trans_ring = rect(t["u0"], t["u1"], t["v0"], t["v1"])
g_trans = gz(trans_ring)
box("M_Transept", t["u0"], t["u1"], t["v0"], t["v1"], g_trans, TRANS_EAVE, "MAT_BuffBrick", "MAT_RoofShingleGrey")
gable_v("M_TransRoof", t["u0"], t["u1"], t["v0"], t["v1"], TRANS_EAVE - 0.3, TRANS_EAVE, RIDGE, t["uc"])

# transept-end entrance blocks ("trays") with their three onion domes
for tag, p, domes in (("S", S_PORCH, DOMES_S), ("N", N_PORCH, DOMES_N)):
    ring = rect(p["u0"], p["u1"], p["v0"], p["v1"])
    box(f"M_{'South' if tag == 'S' else 'North'}Porch", p["u0"], p["u1"], p["v0"], p["v1"], gz(ring), TRAY_TOP,
        "MAT_Limestone", "MAT_Limestone")
    for k, (cu, cv, r, top) in enumerate(domes, 1):
        onion(f"M_Dome_{tag}{k}", cu, cv, r, TRAY_TOP - 0.05, top)

# west (mosaic) front: raised landing in front of the doors and the flat canopy over them
L = W_LANDING
box("M_WestLanding", L["u0"], L["u1"], L["v0"], L["v1"], gz(rect(L["u0"], L["u1"], L["v0"], L["v1"])), L["top"],
    "MAT_Limestone", "MAT_Limestone")
c = W_CANOPY
box("M_WestCanopy", c["u0"], c["u1"], c["v0"], c["v1"], c["z0"], c["top"], "MAT_Limestone", "MAT_Limestone")

# one-storey sacristies in the east re-entrant corners: wall box to the eave + low hip cap falling away from the corner
for nm, s, sign in (("M_SacristyS", SAC_S, -1), ("M_SacristyN", SAC_N, +1)):
    ring = rect(s["u0"], s["u1"], s["v0"], s["v1"])
    box(nm, s["u0"], s["u1"], s["v0"], s["v1"], gz(ring), s["eave"], "MAT_BuffBrick", "MAT_RoofShingleGrey")
    # cap: eave-0.05 <= z <= peak - su (u - uref) and z <= peak - sv * sign * (v - vref), inside the plan rect
    hs = [((0, 0, -1), -(s["eave"] - 0.05)), ((0, 0, 1), s["peak"]),
          ((s["su"], 0, 1), s["peak"] + s["su"] * s["uref"]),
          ((0, s["sv"] * sign, 1), s["peak"] + s["sv"] * sign * s["vref"]),
          ((-1, 0, 0), -s["u0"]), ((1, 0, 0), s["u1"]), ((0, -1, 0), -s["v0"]), ((0, 1, 0), s["v1"])]
    convex(nm + "Roof", hs)

c = CHIMNEY
box("M_Chimney", c["u0"], c["u1"], c["v0"], c["v1"], 15.8, c["top"], "MAT_BuffBrick", "MAT_BuffBrick")

r = RECTORY
ring = [pq_to_uv(p, q) for p, q in RECT_RING_XY]
prism("M_Rectory", ring, gz(ring), lambda u, v: r["roof"], "MAT_BuffBrick", "MAT_RoofMembraneDark")
# sloped pale-metal mansard skirt, one closed solid per wall, mitred at every corner (outer and re-entrant). Section in
# (t outward from the wall line, z): foot 0.45 m outside at 10.55, flat soffit back into the wall, top 11.75 from 0.1 m
# inside the wall line to 0.35 m inside, inner face down into the roof (the lidar: 11.6-11.8 on the edge band, 10.6 in).
SEC = [(r["over"], r["skirt_lo"]), (-r["depth_in"], r["skirt_lo"]), (-r["depth_in"], r["rim"]), (-r["top_in"], r["rim"])]
nr = len(RECT_RING_XY)


def _nrm(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    return (dy / L, -dx / L)


for i in range(nr):
    A, B = RECT_RING_XY[i], RECT_RING_XY[(i + 1) % nr]
    n_prev, n_this = _nrm(RECT_RING_XY[i - 1], A), _nrm(A, B)
    n_next = _nrm(B, RECT_RING_XY[(i + 2) % nr])
    vs = []
    for P, n1 in ((A, n_prev), (B, n_next)):
        for t, z in SEC:          # right-angle corners: the offset corner is P + t (n_this + n_neighbour)
            x, y = P[0] + t * (n_this[0] + n1[0]), P[1] + t * (n_this[1] + n1[1])
            vs.append((*pq_to_uv(x, y), z))
    faces = [[0, 1, 2, 3], [4, 5, 6, 7]] + [[k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k] for k in range(4)]
    mesh(f"M_RectorySkirt_{i + 1}", vs, faces, "MAT_DomeSilver", "MAT_DomeSilver")
c = RECT_CHIMNEY_XY
ring = [pq_to_uv(x, y) for x, y in ((c["x0"], c["y0"]), (c["x1"], c["y0"]), (c["x1"], c["y1"]), (c["x0"], c["y1"]))]
prism("M_RectoryChimney", ring, r["roof"] - 0.3, lambda u, v: c["top"], "MAT_BuffBrick", "MAT_BuffBrick")
ring = [pq_to_uv(x, y) for x, y in LINK_XY]
prism("M_RectoryLink", ring, gz(ring), lambda u, v: SAC_S["eave"], "MAT_BuffBrick", "MAT_RoofMembraneDark")

for o in coll.objects:
    o["cm_massing"] = 1

print("massing objects:", len(coll.objects), "tris:",
      sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects))
bpy.ops.wm.save_mainfile()
