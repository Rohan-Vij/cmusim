"""Warner Hall facades + roofs (PASS 2). Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/warner_hall.blend \
        --python blender/reference/warner_hall/src/facades.py

It first re-runs src/massing.py (pristine massing), then edits a few massing objects in place (names kept) and
rebuilds the child collections WARNER_HALL_FACADE_E/W/N/S and WARNER_HALL_ROOFS from the numbers below. Saves.

Sources: Street View E face (Jun 2013, pano at local (214.0,-89.5)), W face (Nov 2017, (162.3,-89.3)), S end
(Jul 2007, (165.0,-122.2)), lidar (ref.json), massing NOTES. Levels were read off the W-face pano by
photogrammetry (camera 7.9 m from the wall, vertical fov 90 in a 695 px window):
  grade 16.6 | soffit / underside of the white L2 band 20.35 | band top 21.35 | five curtain-wall storeys of 3.82 m
  (floor lines 21.35, 25.17, 28.99, 32.81, 36.63) | coping band 40.45 - 41.30 (roof 40.75 behind it).
Curtain wall: dark bronze glass in a grid of thin dark-bronze mullions. Main mullions every 3.0 m bay, one
sub-mullion per bay (2 lights per bay, ~1.5 m), 4 equal rows of lights per storey with a heavier transom at
each floor line. Long faces: 1 bay outside each pier, 7 bays between the piers; end faces: 6 bays.
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

SRC = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/warner_hall/src"
G = {"__name__": "__massing__"}
exec(open(os.path.join(SRC, "massing.py"), encoding="utf-8").read(), G)   # pristine massing (saves the file too)
W, rect, prism = G["W"], G["rect"], G["prism"]
U0, U1, V0, V1 = G["U0"], G["U1"], G["V0"], G["V1"]
RECESS, PIERS_V, PIER_D, Z_PIER, ZB = G["RECESS"], G["PIERS_V"], G["PIER_D"], G["Z_PIER"], G["ZB"]
DZ, NX, NY, X0, Y0, CELL = G["DZ"], G["NX"], G["NY"], G["X0"], G["Y0"], G["CELL"]
TOP = "WARNER_HALL"
OB = bpy.data.objects

# ------------------------------------------------------------------ levels
GR = 16.60                      # grade (DEM 16.3-16.8 all round)
Z_SOF = 20.35                   # soffit = underside of the white L2 band
Z_BT = 21.35                    # band top = L2 curtain-wall sill line
Z_CW1 = 40.45                   # top of the curtain wall = underside of the coping band (= pier tops)
NST = 5
FTF = (Z_CW1 - Z_BT) / NST      # 3.82 floor to floor
ROWS = 4                        # rows of lights per storey
RH = FTF / ROWS
Z_TR = 19.00                    # ground-floor transom (door head line)
CURB = 0.25                     # ground-floor curb height above grade

# ------------------------------------------------------------------ materials
MATS = {
    # name: (rgb, roughness, metallic, alpha)
    "MAT_GlassBronze": ((0.075, 0.068, 0.060), 0.06, 0.35, 1.0),          # upper vision glass, dark bronze
    "MAT_SpandrelGlass_Bronze": ((0.050, 0.046, 0.042), 0.25, 0.30, 1.0),  # opaque spandrel light (bottom row)
    "MAT_GlassStorefront": ((0.10, 0.11, 0.115), 0.05, 0.25, 1.0),         # ground-floor storefront / doors
    "MAT_DarkBronze": ((0.11, 0.095, 0.08), 0.4, 0.6, 1.0),                # mullions, door frames (shared name)
    "MAT_MeshScreen": ((0.15, 0.15, 0.145), 0.6, 0.5, 1.0),                # expanded-metal screens: PASS 4 solid panels
                                                                            # (mean tone of the open mesh over the dark recess)
    "MAT_Concrete": ((0.62, 0.61, 0.58), 0.85, 0.0, 1.0),                  # curbs
    "MAT_Joint": ((0.30, 0.30, 0.29), 0.8, 0.0, 1.0),                      # precast joints / pier reveal back
    "MAT_FanGrille": ((0.08, 0.08, 0.085), 0.6, 0.5, 1.0),
    "MAT_SignLetters": ((0.12, 0.12, 0.12), 0.5, 0.3, 1.0),
}
for n, (col, rough, met, alpha) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = (*col, alpha)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = met
    m.use_backface_culling = False
for n in ("MAT_WhitePanel", "MAT_RoofMembrane", "MAT_MetalPanel", "MAT_MetalDark"):
    bpy.data.materials[n].use_backface_culling = False


def MAT(n):
    return bpy.data.materials[n]


# ------------------------------------------------------------------ collections
top = bpy.data.collections[TOP]
COLLS = {}
for side in ("FACADE_E", "FACADE_W", "FACADE_N", "FACADE_S", "ROOFS"):
    name = f"{TOP}_{side}"
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        top.children.link(c)
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    COLLS[side] = c
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ mesh builder (local coords)
class MB:
    def __init__(self):
        self.v, self.f, self.mi, self.mats = [], [], [], []

    def m(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def quad(self, pts, mat):
        i = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(i, i + len(pts))))
        self.mi.append(self.m(mat))

    def box(self, x0, x1, y0, y1, z0, z1, mat, back=False):
        """axis-aligned box; back=False drops the -y face (against a wall)."""
        p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]
        if back:
            faces.append((0, 1, 5, 4))
        for fc in faces:
            self.quad([p[k] for k in fc], mat)

    def beam(self, a, b, t, mat):
        """square prism of side t along segment a->b (world or local coords), no end caps."""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        s1 = d.cross(up).normalized() * (t / 2)
        s2 = d.cross(s1).normalized() * (t / 2)
        ring = [s1 + s2, -s1 + s2, -s1 - s2, s1 - s2]
        for k in range(4):
            p, q = ring[k], ring[(k + 1) % 4]
            self.quad([a + p, a + q, b + q, b + p], mat)

    def cyl(self, cx, cy, z0, z1, r, n, mat):
        pts = [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        for k in range(n):
            (xa, ya), (xb, yb) = pts[k], pts[(k + 1) % n]
            self.quad([(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)], mat)
        self.quad([(x, y, z1) for x, y in pts], mat)

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for n in self.mats:
            me.materials.append(MAT(n))
        for p, k in zip(me.polygons, self.mi):
            p.material_index = k
        me.validate()
        box_uv(me)
        return me


def box_uv(me):
    """box-projected UVs, 1 unit = 1 m (object-local coords)."""
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x, co.y) if ax == 2 else (co.x, co.z) if ax == 1 else (co.y, co.z)


def put(name, me, side, mtx=Matrix(), nocollide=False):
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = mtx
    COLLS[side].objects.link(ob)
    if nocollide:
        ob["cm_collide"] = 0
    return ob


def frame(p0uv, duv, ouv, z=0.0):
    """wall frame: local x along duv, local y outward ouv, z world; origin at p0 (grid coords)."""
    p0 = W(*p0uv)
    ex = W(*duv)
    ey = W(*ouv)
    return Matrix(((ex[0], ey[0], 0, p0[0]), (ex[1], ey[1], 0, p0[1]), (0, 0, 1, z), (0, 0, 0, 1)))


def ground_at(u, v):
    x, y = W(u, v)
    i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
    zs = [DZ[jj * NX + ii] for jj in range(j - 1, j + 2) for ii in range(i - 1, i + 2) if 0 <= ii < NX and 0 <= jj < NY]
    zs.sort()
    return zs[len(zs) // 2]


# ------------------------------------------------------------------ walls (outer slab line) and ground-floor walls
# Each wall: p0 (u,v), along direction, outward direction, length.  x = distance from p0 along the wall.
WALLS = {
    "E": ((U1, V0), (0, 1), (1, 0), V1 - V0),
    "W": ((U0, V1), (0, -1), (-1, 0), V1 - V0),
    "N": ((U1, V1), (-1, 0), (0, 1), U1 - U0),
    "S": ((U0, V0), (1, 0), (0, -1), U1 - U0),
}
GU0, GU1 = U0 + RECESS["w"], U1 - RECESS["e"]
GV0, GV1 = V0 + RECESS["s"], V1 - RECESS["n"]
GWALLS = {
    "E": ((GU1, GV0), (0, 1), (1, 0), GV1 - GV0),
    "W": ((GU0, GV1), (0, -1), (-1, 0), GV1 - GV0),
    "N": ((GU1, GV1), (-1, 0), (0, 1), GU1 - GU0),
    "S": ((GU0, GV0), (1, 0), (0, -1), GU1 - GU0),
}


def wx_to_uv(side, x, walls=WALLS):
    (pu, pv), (du, dv), _, _ = walls[side]
    return pu + du * x, pv + dv * x


def uv_to_wx(side, u, v, walls=WALLS):
    (pu, pv), (du, dv), _, _ = walls[side]
    return (u - pu) * du + (v - pv) * dv


# curtain-wall segments per wall: (x0, x1, bays) between corners / piers
def cw_segments(side):
    L = WALLS[side][3]
    if side in ("N", "S"):
        return [(0.0, L, 6)]
    xs = sorted(x for pv0, pv1 in PIERS_V for x in (uv_to_wx(side, WALLS[side][0][0], pv0),
                                                     uv_to_wx(side, WALLS[side][0][0], pv1)))
    # xs = [pierA0, pierA1, pierB0, pierB1]
    return [(0.0, xs[0], 1), (xs[1], xs[2], 7), (xs[3], L, 1)]


# ================================================================== 1. massing edits (names kept)
# 1a. M_Upper: cut into the white L2 band, five storeys x four rows of lights, and the coping band.
up = OB["M_Upper"]
me = up.data
me.materials.clear()
for n in ("MAT_WhitePanel", "MAT_RoofMembrane", "MAT_GlassBronze", "MAT_SpandrelGlass_Bronze"):
    me.materials.append(MAT(n))
bm = bmesh.new()
bm.from_mesh(me)
cuts = [Z_BT] + [Z_BT + k * RH for k in range(1, NST * ROWS)] + [Z_CW1]
for z in cuts:
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1))
for f in bm.faces:
    n = f.normal
    zc = f.calc_center_median().z
    if n.z > 0.9:
        f.material_index = 1
    elif n.z < -0.9 or zc < Z_BT or zc > Z_CW1:
        f.material_index = 0
    else:
        row = int((zc - Z_BT) / RH) % ROWS
        f.material_index = 3 if row == 0 else 2
bm.to_mesh(me)
bm.free()
box_uv(me)

# 1b. M_GroundFloor: the recessed storefront body behind the frames / screens
gf = OB["M_GroundFloor"]
gf.data.materials.clear()
gf.data.materials.append(MAT("MAT_GlassStorefront"))
gf.data.materials.append(MAT("MAT_WhitePanel"))
box_uv(gf.data)

# 1c. piers: two leaves with a central vertical reveal 0.30 wide x 0.25 deep (E-face pano 2013)
REV_W, REV_D = 0.30, 0.25
for i, (pv0, pv1) in enumerate(PIERS_V):
    tag = "S" if i == 0 else "N"
    vm = 0.5 * (pv0 + pv1)
    for side, (ui, uo) in (("W", (U0 + 0.05, U0 - PIER_D)), ("E", (U1 - 0.05, U1 + PIER_D))):
        name = f"M_Pier_{side}{tag}"
        ob = OB[name]
        old = ob.data
        ur = uo - (REV_D if uo > ui else -REV_D)
        ring = [W(ui, pv0), W(uo, pv0), W(uo, vm - REV_W / 2), W(ur, vm - REV_W / 2),
                W(ur, vm + REV_W / 2), W(uo, vm + REV_W / 2), W(uo, pv1), W(ui, pv1)]
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(old)
        nob = prism(name, ring, ZB, Z_PIER, "MAT_WhitePanel")
        box_uv(nob.data)

# 1d. the solid antenna-mast stand-in is replaced by the lattice in WARNER_HALL_ROOFS
OB["M_AntennaMast"].hide_render = True
OB["M_AntennaMast"].hide_viewport = True

# 1e. UVs on the rest of the massing
for o in G["coll"].objects:
    if o.type == "MESH" and not o.data.uv_layers:
        box_uv(o.data)

# ================================================================== 2. curtain wall: mullions, transoms, corner posts
MUL_MAIN = (0.10, 0.16)          # width, projection
MUL_SUB = (0.06, 0.11)
TR_FLOOR = (0.12, 0.16)          # height, projection
TR_ROW = (0.05, 0.09)
cw_meshes = {}


def cw_mesh(b, n, close_end):
    key = (round(b, 3), n, close_end)
    if key in cw_meshes:
        return cw_meshes[key]
    mb = MB()
    L = b * n
    for k in range(n + (1 if close_end else 0)):
        x = k * b
        w, d = MUL_MAIN
        mb.box(x - w / 2, x + w / 2, 0, d, Z_BT, Z_CW1, "MAT_DarkBronze")
        if k < n:
            w, d = MUL_SUB
            xs = x + b / 2
            mb.box(xs - w / 2, xs + w / 2, 0, d, Z_BT, Z_CW1, "MAT_DarkBronze")
    for s in range(NST):
        for r in range(ROWS):
            z = Z_BT + s * FTF + r * RH
            h, d = TR_FLOOR if r == 0 else TR_ROW
            mb.box(0, L, 0, d, z - (0 if s == 0 and r == 0 else h / 2), z + h / 2, "MAT_DarkBronze")
    h, d = TR_FLOOR
    mb.box(0, L, 0, d, Z_CW1 - h / 2, Z_CW1, "MAT_DarkBronze")
    me_ = mb.mesh(f"FM_CW_{b:.3f}x{n}{'c' if close_end else ''}")
    cw_meshes[key] = me_
    return me_


for side, (p0, d, o, L) in WALLS.items():
    for si, (x0, x1, n) in enumerate(cw_segments(side)):
        b = (x1 - x0) / n
        # segment ends against a pier are hidden behind it; corners get a corner post instead
        me_ = cw_mesh(b, n, close_end=False)
        mtx = frame(p0, d, o) @ Matrix.Translation((x0, 0, 0))
        put(f"F{side}_CW_{si}", me_, "FACADE_" + side, mtx, nocollide=True)

# corner posts (square, carry the wrap of the curtain wall)
mb = MB()
mb.box(-0.09, 0.09, -0.09, 0.09, Z_BT, Z_CW1, "MAT_DarkBronze", back=True)
post = mb.mesh("FM_CornerPost")
for side, (pu, pv) in (("E", (U1, V0)), ("N", (U1, V1)), ("W", (U0, V1)), ("S", (U0, V0))):
    x, y = W(pu, pv)
    put(f"F{side}_CornerPost", post, "FACADE_" + side, Matrix.Translation((x, y, 0)), nocollide=True)

# precast joints on the white L2 band (one panel per bay, E/W 3.0 m, N/S 3.14 m) and on the coping band
for side, (p0, d, o, L) in WALLS.items():
    mb = MB()
    xs = []
    for x0, x1, n in cw_segments(side):
        xs += [x0 + (x1 - x0) * k / n for k in range(n + 1)]
    for x in sorted(set(round(v, 3) for v in xs)):
        if 0.05 < x < L - 0.05:
            for z0, z1 in ((Z_SOF, Z_BT), (Z_CW1, 41.30)):
                mb.quad([(x - 0.012, 0.006, z1), (x + 0.012, 0.006, z1), (x + 0.012, 0.006, z0), (x - 0.012, 0.006, z0)],
                        "MAT_Joint")
    # drip line under the coping and the band's bottom arris
    for z in (Z_CW1 + 0.01, Z_SOF + 0.02):
        mb.quad([(0, 0.006, z + 0.012), (L, 0.006, z + 0.012), (L, 0.006, z - 0.012), (0, 0.006, z - 0.012)], "MAT_Joint")
    put(f"F{side}_BandJoints", mb.mesh(f"FM_BandJoints_{side}"), "FACADE_" + side, frame(p0, d, o), nocollide=True)

# ================================================================== 3. ground floor: frames, mesh screens, doors, curbs
LIGHT = 1.5                       # E/W ground-floor module, aligned with the upper lights (grid v = -53 + 1.5 k)
GF_H0 = GR + CURB                 # 16.85 bottom of glass / screens
GF_LAYOUT = {
    # zones in grid v (E/W) : kind.  Everything not listed is diamond-mesh screen.
    "E": [((-45.5, -39.5), "glass"), ((-43.45, -41.55), "door2")],                    # main entrance under the canopy
    "W": [((-45.5, -38.0), "glass"), ((-43.4, -41.6), "door2"),                      # W-face pano 2017
          ((-51.5, -48.5), "glass"), ((-51.0, -49.0), "door1x2")],
}


def gf_lines(side):
    """vertical frame lines (x along the ground-floor wall) and zone kinds per light."""
    L = GWALLS[side][3]
    if side in ("N", "S"):
        n = 10                                                   # ~10 screen panels on each end (pano 2007 / NOTES)
        return [L * k / n for k in range(n + 1)]
    xs = {0.0, L}
    for k in range(-8, 30):
        v = -53.0 + LIGHT * k
        x = uv_to_wx(side, GWALLS[side][0][0], v, GWALLS)
        if 0.3 < x < L - 0.3:
            xs.add(round(x, 4))
    return sorted(xs)


def zone_kind(side, xa, xb):
    xm = 0.5 * (xa + xb)
    u, v = wx_to_uv(side, xm, GWALLS)
    kind = "mesh"
    for (va, vb), k in GF_LAYOUT.get(side, []):
        if k == "glass" and va - 1e-6 <= v <= vb + 1e-6:
            kind = "glass"
    return kind


screen_meshes = {}


def screen_mesh(w):
    """expanded-metal screen panel of width w, z GF_H0..Z_SOF, as one quad per tier (two tiers split by the transom).
    PASS 4 (review defect 5): the earlier real 0.30 m-pitch diamond strands (~3.9k tris, 37 % of the model) alias and
    shimmer in three.js beyond ~20 m. A flat panel in the mesh's mean tone reads the same from the walks and the
    Cut; an alpha-tested diamond texture would bring the lattice back up close but needs a textured hero material
    (a new shader program), which no hero uses yet. UVs (1 unit = 1 m) are in place for that."""
    key = round(w, 3)
    if key in screen_meshes:
        return screen_meshes[key]
    mb = MB()
    for z0, z1 in ((GF_H0, Z_TR - 0.06), (Z_TR + 0.06, Z_SOF - 0.10)):
        mb.quad([(0.0, 0.0, z1), (w, 0.0, z1), (w, 0.0, z0), (0.0, 0.0, z0)], "MAT_MeshScreen")   # normal +y (out)
    me_ = mb.mesh(f"FM_Screen_{w:.3f}")
    screen_meshes[key] = me_
    return me_


mb = MB()                                                         # glass door leaf 0.92 x 2.35, origin bottom-left
DW, DH = 0.92, 2.35
mb.box(0, 0.10, 0, 0.06, 0, DH, "MAT_DarkBronze")
mb.box(DW - 0.10, DW, 0, 0.06, 0, DH, "MAT_DarkBronze")
mb.box(0.10, DW - 0.10, 0, 0.06, DH - 0.10, DH, "MAT_DarkBronze")
mb.box(0.10, DW - 0.10, 0, 0.06, 0, 0.25, "MAT_DarkBronze")
mb.quad([(0.10, 0.03, DH - 0.10), (DW - 0.10, 0.03, DH - 0.10), (DW - 0.10, 0.03, 0.25), (0.10, 0.03, 0.25)],
        "MAT_GlassStorefront")
mb.box(0.15, DW - 0.15, 0.06, 0.12, 0.98, 1.04, "MAT_MetalPanel")   # push bar
DOOR = mb.mesh("FM_DoorLeaf")

for side, (p0, d, o, L) in GWALLS.items():
    side_c = "FACADE_" + side
    fr = frame(p0, d, o)
    xs = gf_lines(side)
    frames, curb = MB(), MB()
    doors = []
    for (va, vb), k in GF_LAYOUT.get(side, []):
        if k in ("door2", "door1x2"):
            xa, xb = sorted((uv_to_wx(side, GWALLS[side][0][0], va, GWALLS), uv_to_wx(side, GWALLS[side][0][0], vb, GWALLS)))
            doors.append((xa, xb, k))
    # vertical frame members at every module line, full height (curb/sill to soffit)
    for x in xs:
        if any(xa + 0.06 < x < xb - 0.06 for xa, xb, k in doors if k == "door2"):
            continue
        frames.box(x - 0.05, x + 0.05, 0, 0.14, GR - 0.05, Z_SOF, "MAT_DarkBronze")
    # transom at the door-head line, head rail under the soffit, sill rail on the curb
    for z0, z1 in ((Z_TR - 0.06, Z_TR + 0.06), (Z_SOF - 0.10, Z_SOF)):
        frames.box(0, L, 0, 0.12, z0, z1, "MAT_DarkBronze")
    # curb (low concrete base) with gaps at the doors
    gaps = sorted((xa, xb) for xa, xb, _ in doors)
    cx = 0.0
    for xa, xb in gaps + [(L, L)]:
        if xa > cx + 0.01:
            curb.box(cx, xa, 0, 0.20, ZB, GF_H0, "MAT_Concrete")
            frames.box(cx, xa, 0, 0.12, GF_H0, GF_H0 + 0.08, "MAT_DarkBronze")      # sill rail
        cx = xb
    put(f"F{side}_GF_Frames", frames.mesh(f"FM_GF_Frames_{side}"), side_c, fr, nocollide=True)
    put(f"F{side}_GF_Curb", curb.mesh(f"FM_GF_Curb_{side}"), side_c, fr)
    # screens (linked panel meshes per width) in every mesh zone
    for k in range(len(xs) - 1):
        xa, xb = xs[k], xs[k + 1]
        if zone_kind(side, xa, xb) != "mesh":
            continue
        w = xb - xa - 0.10
        put(f"F{side}_Screen_{k:02d}", screen_mesh(w), side_c, fr @ Matrix.Translation((xa + 0.05, 0.06, 0)),
            nocollide=True)
    # doors at the real sill grade (DEM median in front of each door)
    for di, (xa, xb, k) in enumerate(doors):
        u, v = wx_to_uv(side, 0.5 * (xa + xb), GWALLS)
        uo, vo = u + o[0] * 1.5, v + o[1] * 1.5
        sill = round(min(ground_at(uo, vo), GF_H0), 2)
        leaves = [xa + 0.03, xb - 0.03 - DW] if k == "door2" else [xa + 0.03, xb - 0.03 - DW]
        for li, lx in enumerate(leaves):
            ob = put(f"F{side}_Door_{di}{'ab'[li]}", DOOR, side_c, fr @ Matrix.Translation((lx, 0.02, sill)),
                     nocollide=True)
            ob["sill_z"] = sill
        # threshold / landing slab at the door
        th = MB()
        th.box(xa - 0.3, xb + 0.3, 0, 1.2, ZB + 0.5, sill + 0.02, "MAT_Concrete")
        put(f"F{side}_DoorLanding_{di}", th.mesh(f"FM_DoorLanding_{side}{di}"), side_c, fr)

# north-end corner columns carrying the 2 m overhang (seen at the NW corner; mirrored at NE)
mb = MB()
mb.box(-0.30, 0.30, -0.30, 0.30, ZB, Z_SOF, "MAT_WhitePanel", back=True)
col = mb.mesh("FM_NCornerColumn")
for tag, (cu, cv) in (("NW", (U0 + 0.45, V1 - 0.45)), ("NE", (U1 - 0.45, V1 - 0.45))):
    x, y = W(cu, cv)
    put(f"FN_Column_{tag}", col, "FACADE_N", Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(-15), 4, "Z"))

# soffit downlights under the N and S overhangs (recessed light squares, NOTES 5.3)
mb = MB()
for side, (vA, vB) in (("N", (GV1, V1)), ("S", (V0, GV0))):
    vm = 0.5 * (vA + vB)
    for k in range(6):
        u = U0 + (U1 - U0) * (k + 0.5) / 6
        pts = [W(u - 0.2, vm - 0.2), W(u + 0.2, vm - 0.2), W(u + 0.2, vm + 0.2), W(u - 0.2, vm + 0.2)]
        mb.quad([(x, y, Z_SOF - 0.005) for x, y in pts[::-1]], "MAT_MetalPanel")
put("FN_SoffitLights", mb.mesh("FM_SoffitLights"), "FACADE_N", nocollide=True)

# east entrance canopy: fascia sign + dark soffit with downlights
c = G["CANOPY"]
cu0, cu1, cv0, cv1 = c["r"]
sx, sy = W(cu1 + 0.012, 0.5 * (cv0 + cv1))
# PASS 4 (review defect 3): no SIGN_1. The fascia lettering was never legible in any pano or in Google 3D, and the
# sim renders a sign's `text`, so inventing "WARNER HALL" would be a visible error. Add SIGN_1 back here once a photo
# confirms the wording (flat panel on the canopy fascia at (sx, sy), custom property `text`).
mb = MB()
for k in range(3):
    v = cv0 + (cv1 - cv0) * (k + 0.5) / 3
    u = 0.5 * (cu0 + cu1) + 0.3
    pts = [W(u - 0.15, v - 0.15), W(u + 0.15, v - 0.15), W(u + 0.15, v + 0.15), W(u - 0.15, v + 0.15)]
    mb.quad([(x, y, c["z0"] - 0.005) for x, y in pts[::-1]], "MAT_MetalPanel")
put("FE_CanopyLights", mb.mesh("FM_CanopyLights"), "FACADE_E", nocollide=True)

# ================================================================== 4. roofs
ZR = G["Z_ROOF"]
# 4a. penthouse: standing-seam ribs (one rib mesh, arrayed per wall) + dark coping
pu0, pu1, pv0, pv1 = G["PH_SOLID"]["r"]
PH_TOP = G["PH_SOLID"]["top"]
NOTCH = G["PH_NOTCH"]
ring = G["PH_RING"]                                       # CCW L-shaped plan (PASS 4: SW-corner stair landing notch)
rib_meshes = {}


def rib_mesh(z0):
    if z0 not in rib_meshes:
        mb = MB()
        mb.box(-0.025, 0.025, 0, 0.04, z0, PH_TOP - 0.15, "MAT_MetalPanel")
        rib_meshes[z0] = mb.mesh(f"FM_PH_Rib_{z0:.2f}")
    return rib_meshes[z0]


def on_notch(a, b):
    """edge bounds the landing notch (its wall starts on the landing, not on the membrane)"""
    mu, mv = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
    return (abs(mu - NOTCH["u1"]) < 1e-6 and mv < NOTCH["v1"]) or (abs(mv - NOTCH["v1"]) < 1e-6 and mu < NOTCH["u1"])


PH_WALLS = {}
for i in range(len(ring)):
    a, b = ring[i], ring[(i + 1) % len(ring)]
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    PH_WALLS[i] = (a, d, (d[1], -d[0]), L, NOTCH["top"] if on_notch(a, b) else ZR)
for i, (p0, d, o, L, zb_) in PH_WALLS.items():
    n = int(L / 0.6)
    if n >= 1:
        ob = put(f"R_PH_Ribs_{i}", rib_mesh(zb_ - 0.05), "ROOFS",
                 frame(p0, d, o) @ Matrix.Translation(((L - (n - 1) * 0.6) / 2, 0, 0)), nocollide=True)
        if n > 1:
            a_ = ob.modifiers.new("Array", "ARRAY")
            a_.count, a_.use_relative_offset, a_.use_constant_offset = n, False, True
            a_.constant_offset_displace = (0.6, 0, 0)
    cp = MB()
    cp.box(-0.05, L + 0.05, 0, 0.06, PH_TOP - 0.15, PH_TOP + 0.03, "MAT_MetalDark")
    put(f"R_PH_Coping_{i}", cp.mesh(f"FM_PH_Coping_{i}"), "ROOFS", frame(p0, d, o), nocollide=True)
# penthouse stair door: opens south onto the landing (PASS 4: moved from the old full-height south face)
dx, dy = W(pu0 + 0.9, NOTCH["v1"] - 0.02)
mb = MB()
mb.box(0, 1.0, -0.05, 0.0, NOTCH["top"], NOTCH["top"] + 2.2, "MAT_MetalDark", back=True)
put("R_PH_Door", mb.mesh("FM_PH_Door"), "ROOFS",
    Matrix.Translation((dx, dy, 0)) @ Matrix.Rotation(math.radians(-15), 4, "Z"), nocollide=True)
# landing guard rail on its open south and west edges (1.07 m, top rail + mid rail + posts); the penthouse walls
# close its north and east sides
mb = MB()
for (ua, va), (ub, vb) in (((NOTCH["u1"], pv0 + 0.03), (pu0 + 0.03, pv0 + 0.03)),
                           ((pu0 + 0.03, pv0 + 0.03), (pu0 + 0.03, NOTCH["v1"]))):
    a3, b3 = W(ua, va), W(ub, vb)
    for zr in (NOTCH["top"] + 0.55, NOTCH["top"] + 1.07):
        mb.beam((a3[0], a3[1], zr), (b3[0], b3[1], zr), 0.04, "MAT_MetalDark")
    for t in (0.0, 0.5, 1.0):
        x = a3[0] + (b3[0] - a3[0]) * t
        y = a3[1] + (b3[1] - a3[1]) * t
        mb.beam((x, y, NOTCH["top"]), (x, y, NOTCH["top"] + 1.09), 0.045, "MAT_MetalDark")
put("R_PH_LandingRail", mb.mesh("FM_PH_LandingRail"), "ROOFS", nocollide=True)

# 4b. screened mech enclosure: horizontal louver blades on the outer faces (arrayed)
eu0, eu1, ev0, ev1 = G["ENCL"]["r"]
ETOP = G["ENCL"]["top"]
EWALLS = {"W": ((eu0, ev1), (0, -1), (-1, 0), ev1 - ev0), "E": ((eu1, ev0), (0, 1), (1, 0), ev1 - ev0),
          "S": ((eu0, ev0), (1, 0), (0, -1), eu1 - eu0)}
for side, (p0, d, o, L) in EWALLS.items():
    mb = MB()
    mb.box(0.0, L, 0.0, 0.10, -0.03, 0.03, "MAT_MetalPanel")
    n = int((ETOP - 0.2 - (ZR + 0.3)) / 0.30) + 1
    ob = put(f"R_Encl_Louvers_{side}", mb.mesh(f"FM_EnclBlade_{side}"), "ROOFS",
             frame(p0, d, o, ZR + 0.3), nocollide=True)
    a = ob.modifiers.new("Array", "ARRAY")
    a.count, a.use_relative_offset, a.use_constant_offset = n, False, True
    a.constant_offset_displace = (0, 0, 0.30)
    posts = MB()
    k = max(2, int(L / 2.4) + 1)
    for i in range(k):
        x = L * i / (k - 1)
        posts.box(x - 0.08, x + 0.08, 0.0, 0.14, ZR - 0.05, ETOP, "MAT_MetalDark")
    put(f"R_Encl_Posts_{side}", posts.mesh(f"FM_EnclPosts_{side}"), "ROOFS", frame(p0, d, o), nocollide=True)

# 4c. fan housings on the cooling units
mb = MB()
for (cu, cv, z) in ((199.95, -47.8, 47.0), (199.95, -45.8, 47.0), (193.7, -49.2, 46.8), (195.4, -49.2, 46.8)):
    x, y = W(cu, cv)
    mb.cyl(x, y, z - 0.02, z + 0.25, 0.48, 12, "MAT_MetalPanel")
    mb.cyl(x, y, z + 0.25, z + 0.27, 0.42, 12, "MAT_FanGrille")
put("R_Fans", mb.mesh("FM_Fans"), "ROOFS", nocollide=True)

# 4d. lattice antenna mast (replaces the solid M_AntennaMast): 4 legs, X-bracing, 3 platforms, panel antennas
mu0, mu1, mv0, mv1 = G["MAST"]["r"]
MTOP = G["MAST"]["top"]
mcu, mcv = 0.5 * (mu0 + mu1), 0.5 * (mv0 + mv1)
HL = 0.55                                                     # half leg spacing
legs = [(mcu - HL, mcv - HL), (mcu + HL, mcv - HL), (mcu + HL, mcv + HL), (mcu - HL, mcv + HL)]
PLAT = [50.10, 52.90, MTOP - 0.05]
mb = MB()
zb, zt = ZR - 0.05, MTOP - 0.10
for lu, lv in legs:
    x, y = W(lu, lv)
    mb.beam((x, y, zb), (x, y, zt), 0.09, "MAT_MetalDark")
levels = [zb + 0.3]
while levels[-1] + 1.6 < zt:
    levels.append(levels[-1] + 1.6)
for k in range(4):
    a, b = W(*legs[k]), W(*legs[(k + 1) % 4])
    for i in range(len(levels) - 1):
        z0, z1 = levels[i], levels[i + 1]
        mb.beam((a[0], a[1], z0), (b[0], b[1], z1), 0.04, "MAT_MetalDark")
        mb.beam((b[0], b[1], z0), (a[0], a[1], z1), 0.04, "MAT_MetalDark")
        mb.beam((a[0], a[1], z1), (b[0], b[1], z1), 0.04, "MAT_MetalDark")
for zp in PLAT:
    ring = [W(mu0, mv0), W(mu1, mv0), W(mu1, mv1), W(mu0, mv1)]
    mb.quad([(x, y, zp + 0.05) for x, y in ring], "MAT_MetalDark")
    mb.quad([(x, y, zp - 0.03) for x, y in ring[::-1]], "MAT_MetalDark")
    for k in range(4):                                       # toe rail / grating edge
        (xa, ya), (xb, yb) = ring[k], ring[(k + 1) % 4]
        mb.quad([(xa, ya, zp - 0.03), (xb, yb, zp - 0.03), (xb, yb, zp + 0.05), (xa, ya, zp + 0.05)], "MAT_MetalDark")
    # panel antennas hung under each platform, one per side
    for (au, av, ou, ov) in ((mcu, mv0, 0, -1), (mcu, mv1, 0, 1), (mu0, mcv, -1, 0), (mu1, mcv, 1, 0)):
        x, y = W(au + 0.12 * ou, av + 0.12 * ov)
        mb.beam((x, y, zp - 1.35), (x, y, zp - 0.05), 0.22, "MAT_MetalPanel")
put("R_AntennaMast", mb.mesh("FM_AntennaMast"), "ROOFS", nocollide=True)

# 4e. (PASS 4) no roof hatch: the 12 raw lidar points where the earlier R_RoofHatch stood are plain membrane (40.76-40.79).

# ================================================================== 5. report + save
for c in list(COLLS.values()):
    for o in c.objects:
        if o.type == "MESH" and o.data.uv_layers:
            pass
dg = bpy.context.evaluated_depsgraph_get()


def tris(objs):
    t = 0
    for o in objs:
        if o.type != "MESH" or o.hide_render:
            continue
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        t += sum(len(p.vertices) - 2 for p in m.polygons)
        e.to_mesh_clear()
    return t


def all_objs(c):
    r = list(c.objects)
    for ch in c.children:
        r += all_objs(ch)
    return r


for name, c in [("MASSING", G["coll"])] + list(COLLS.items()):
    print(f"FACADES {name}: {len(c.objects)} objects, {tris(c.objects)} tris")
print("FACADES total tris", tris(all_objs(top)))
bpy.ops.wm.save_mainfile()
