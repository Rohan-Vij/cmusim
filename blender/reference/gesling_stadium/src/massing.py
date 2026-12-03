# Gesling Stadium (OSM way/220799870 building=stadium, inside leisure=stadium way/220799873) massing for CMU Sim.
# Re-runnable; rebuilds GESLING_STADIUM > GESLING_STADIUM_MASSING, runs the lidar check and saves the .blend:
#   blender -b blender/gesling_stadium.blend --python blender/reference/gesling_stadium/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar in blender/reference/gesling_stadium/ref.json (grandstand,
# 25 m pad) and ref_site.json (the whole stadium outline way/220799873, 15 m pad) with src/lidar_probe.py; see NOTES.md.
#
# Frame G (grandstand grid): origin O = (411.95, -131.83) = the NW corner of the OSM outline, where it meets the
# East Campus Garage (way/27574237). u runs along the stands (ESE, toward Beeler St), v across them, v = 0 is the
# shared edge with the garage, v < 0 toward the field. Rotated -16.216 deg from world (the shared edge's bearing):
#   x = Ox + u cos - v sin,  y = Oy + u sin + v cos   (cos 0.96021, sin -0.27929)
#
# What is here (closed, opaque volumes; this collection is also the shadow-proxy source):
#   M_Stand_*       home grandstand, u 0-99.9, split at the 4 vomitories (M_Stand_Vom1..4; stepped terraces,
#                   16 rows): front cross-aisle 17.6 (v -13.33..-11.9), seating rake
#                   z = 24.25 + 0.498 v (bench-top envelope; centre fit 24.15 + 0.498 v, rms 0.09 m over 5 sections),
#                   top cross-aisle 23.03 to the back wall face at v -1.3, back wall (garage parapet) 28.05 to v -0.6.
#   M_DeckStrip_*   garage deck strip v -0.6..0 (27.6 for u < 55, then a ramp 24.5 -> 27.55), meets the garage hero at v 0.
#   M_PressBox_*    press box over the centre section: body u 44.5-56.0, glass front at v -5.3; gable roof (ridge along
#                   u at v -3.35, 32.22; eaves 30.9 at v -6.75 / -0.25); solid tan pylons u 42.3-44.5 / 56.0-58.2
#                   with flared caps u 41.0-44.5 / 56.0-59.0 (top 31.1, front v -5.0), review defect 1.
#   M_MastN1..4     4 light masts on the back wall (heads 35.7-37.65 at u 3.9 / 34.7 / 65.6 / 96.8, v -0.8)
#   M_MastS1..4     4 light masts on the south (visitor) side by West Wing / Resnik (heads 35.7-37.9)
#   M_Scoreboard    east-end scoreboard beyond the track D, facing west (panel 7.6 x 6.1 m, top 26.85)
# Not here (later passes / other systems): goal posts, rails, fences, benches, aisle stairs, the concourse under the
# stands, field + track surfaces and markings (ground system / landscape), the East Campus Garage (its own hero).
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "gesling_stadium", "GESLING_STADIUM", "GESLING_STADIUM_MASSING"

OX, OY = 411.95, -131.83
TH = math.atan2(-27.90, 95.93)          # -16.216 deg, bearing of the garage / stadium shared edge
CG, SG = math.cos(TH), math.sin(TH)


def G(u, v):
    return (OX + u * CG - v * SG, OY + u * SG + v * CG)


def G_of(x, y):
    dx, dy = x - OX, y - OY
    return (dx * CG + dy * SG, -dx * SG + dy * CG)


def rect(F, u0, u1, v0, v1):
    return [F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)]


# ---------------- measured lines (G frame) ----------------
U0, U1 = 0.0, 99.9          # OSM outline ends (stand ends meet the garage stair towers, which belong to the garage)
V_FRONT = -13.33            # OSM outline front edge; no returns above 18.5 between here and the first row
V_ROW1 = -11.9              # first seating row (points start at v -11.75, z 18.5)
Z_AISLE_F = 17.6            # front cross-aisle (DSM 17.4-18.0 at v -13; below the 1.5 m point filter)
RAKE_K, RAKE_C = 0.498, 24.25   # rake z = C + K v: fit over u 1-99 (press box excluded) is 24.15 + 0.498 v, rms 0.09 m;
                                # +0.10 puts the massing on the bench-top envelope (p85 of the residual), which the DSM sees
V_RAKE_TOP = -2.25          # last row; top cross-aisle 23.0 behind it
Z_AISLE_T = 23.03          # top cross-aisle (p50 22.96-23.03 at v -2.25..-1.75)
V_WALL = -1.3               # back wall face (returns spread 23-28 at v -1.5..-1.25)
Z_WALL = 28.05              # back wall / garage parapet coping (p50 28.00-28.09 at v -1.25..-0.75)
V_DECK = -0.6               # garage deck edge (27.55-27.62 from v -0.5)
Z_DECK = 27.6


def rake(v):
    return RAKE_C + RAKE_K * v


V = []


def add_prism(name, ring, top, base="ground", mat="MAT_Concrete", roofmat=None, **kw):
    """vertical prism over a world ring. top: a number or per-vertex z list (+ topfaces index lists)"""
    V.append(dict(kind="prism", name=name, poly=[tuple(map(float, p)) for p in ring], top=top, base=base, mat=mat,
                  roofmat=roofmat or mat, **kw))


def add_profile(name, u0, u1, prof, mat="MAT_Concrete"):
    """extrude a (v, z) cross-section polygon along u in frame G (closed: two end caps + side strips)"""
    V.append(dict(kind="profile", name=name, u0=u0, u1=u1, prof=[tuple(map(float, p)) for p in prof], mat=mat))


def gable_u(name, u0, u1, v0, v1, eave, ridge, rv, base, mat, roofmat):
    """ridge along u at v = rv; gable ends at u0 / u1"""
    ring = [G(u0, v0), G(u1, v0), G(u1, rv), G(u1, v1), G(u0, v1), G(u0, rv)]
    add_prism(name, ring, [eave, eave, ridge, eave, eave, ridge], base=base, mat=mat, roofmat=roofmat,
              topfaces=[(0, 1, 2, 5), (5, 2, 3, 4)])


def octagon(cx, cy, r, rot=0.0):
    return [(cx + r * math.cos(rot + k * math.pi / 4), cy + r * math.sin(rot + k * math.pi / 4)) for k in range(8)]


def oriented_box(cx, cy, along_deg, length, depth):
    a = math.radians(along_deg)
    ax, ay = math.cos(a), math.sin(a)
    nx, ny = -ay, ax
    hl, hd = length / 2, depth / 2
    return [(cx - ax * hl - nx * hd, cy - ay * hl - ny * hd), (cx + ax * hl - nx * hd, cy + ay * hl - ny * hd),
            (cx + ax * hl + nx * hd, cy + ay * hl + ny * hd), (cx - ax * hl + nx * hd, cy - ay * hl + ny * hd)]


# ---- home grandstand (north side) ----
STAND_BASE = 16.0           # DEM 16.8-17.2 under the outline; sunk ~1 m like every hero base

# Facade pass: the rake is now the stepped concrete terrace itself (nosings 0.07 m over the lidar centre fit
# 24.15 + 0.498 v). Export pass (review defect 2): 16 rows of 0.603 m treads / 0.30 m risers. The rake residual has a
# strong 0.61 m period in all 4 sections (0.80 m absent; no 0.6 m pattern on the garage-deck control), and the published
# 3,500-3,900 capacity needs ~16 rows. The aluminium benches (facades.py, 0.43 m seats) give the bench line the 1 m
# max-DSM sees (the old smooth rake sat 0.05-0.25 under the DSM). Verify rays that land on a tread read low against
# that max-DSM, which costs a little on the residual median.
N_ROWS = 16
ROW_D = (V_RAKE_TOP - V_ROW1) / N_ROWS                  # 0.603 m tread (0.30 m riser)
ROW_V = [V_ROW1 + k * ROW_D for k in range(N_ROWS)]       # nosing (front edge) of row k
ROW_Z = [rake(vk) - 0.03 for vk in ROW_V]                # tread top of row k (= centre fit + 0.07)
# vomitories: a 1.5 m gap in the returns at every aisle from the front cross-aisle back to row 4's nosing (v -9.49):
# the floor there is under the 1.5 m point filter (lidar_probe counts n = 0 for u 20.5-22.0, 40.0-41.5, 59.25-60.75,
# 78.85-80.35 over v -13.5..-9.5, against 10-25 returns per 0.5 m elsewhere). Portal 1.5 m wide, floor ramping from
# the cross-aisle 17.6 down to 17.1 at the portal (toward the concourse at 17.0).
VOM_C = [21.25, 40.75, 60.0, 79.6]
VOM_W = 1.5
VOM_ROW = 4                                               # portal face at row 4's nosing (v -9.49, as before)
Z_VOM = 17.1


def stand_profile(vom=False):
    p = [(V_FRONT, STAND_BASE), (V_DECK, STAND_BASE), (V_DECK, Z_WALL), (V_WALL, Z_WALL),
         (V_WALL, Z_AISLE_T), (V_RAKE_TOP, Z_AISLE_T), (V_RAKE_TOP, ROW_Z[-1])]
    last = VOM_ROW if vom else 0
    for k in range(N_ROWS - 1, last - 1, -1):
        p.append((ROW_V[k], ROW_Z[k]))
        if k > last:
            p.append((ROW_V[k], ROW_Z[k - 1]))
    if vom:
        p += [(ROW_V[VOM_ROW], Z_VOM), (V_ROW1, Z_AISLE_F), (V_FRONT, Z_AISLE_F)]
    else:
        p += [(V_ROW1, Z_AISLE_F), (V_FRONT, Z_AISLE_F)]
    return p


_cuts = [U0]
for c in VOM_C:
    _cuts += [c - VOM_W / 2, c + VOM_W / 2]
_cuts.append(U1)
for i in range(len(_cuts) - 1):
    add_profile(f"M_Stand_{i:02d}" if i % 2 == 0 else f"M_Stand_Vom{i // 2 + 1}", _cuts[i], _cuts[i + 1],
                stand_profile(vom=bool(i % 2)))

# garage deck strip between the parapet and the shared edge (v -0.6..0). The garage's top deck is 27.6 west of
# u 55.0, then drops to 24.5 and ramps up to 27.55 at the east end (deck p50 per 0.5 m: 24.51 at u 55.0, 25.62 at 70,
# 26.88 at 90, 27.27 at 95.5). Kept so the garage hero can butt onto it at v = 0 at the same heights.
add_prism("M_DeckStrip_W", rect(G, U0, 55.0, V_DECK, 0.0), Z_DECK, base=STAND_BASE)
RAMP = lambda u: 24.51 + (u - 55.0) * (27.27 - 24.51) / (95.5 - 55.0)
add_prism("M_DeckStrip_E", rect(G, 55.0, U1, V_DECK, 0.0), [RAMP(55.0), RAMP(U1), RAMP(U1), RAMP(55.0)],
          base=STAND_BASE, topfaces=[(0, 1, 2, 3)])

# ---- press box over the centre section (u 40.3-60.2 between the 2nd and 3rd aisles) ----
PB_U0, PB_U1 = 44.5, 56.0           # gable part (u profile: 32.0-32.15 maxima over u 44.5-56.0)
PB_FRONT, PB_BACK = -5.3, -0.6      # glass front (dense vertical returns at v -5.5..-5.0), back on the parapet
PB_EAVE_F, PB_EAVE_B = -6.75, -0.25  # roof overhang edges (30.9-31.0 at v -6.5; 31.1 at v -0.5)
PB_RIDGE_V, PB_RIDGE_Z, PB_EAVE_Z = -3.35, 32.22, 30.9   # two-plane fit: slopes +0.409 / -0.404, eaves 30.83 / 30.97
add_prism("M_PressBox_Body", rect(G, PB_U0, PB_U1, PB_FRONT, PB_BACK), 30.6, base=21.0,
          mat="MAT_PressBoxGlass", roofmat="MAT_Concrete")
gable_u("M_PressBox_Roof", PB_U0 - 0.2, PB_U1 + 0.2, PB_EAVE_F, PB_EAVE_B, PB_EAVE_Z, PB_RIDGE_Z, PB_RIDGE_V,
        base=30.4, mat="MAT_MetalRoof", roofmat="MAT_MetalRoof")
# side wings: flat roofs 31.0-31.1 over u 41.0-44.5 and 56.0-59.0, v -5.0..-0.6. Open underneath: about half the
# returns in every 0.5 m strip are the seat rows (21.9-23.0) below the roof, so these are canopies over the top rows
# (camera / spectator decks?), not enclosed rooms. Modelled as 0.3 m roof slabs; posts are for the facade pass.
# Export pass (review defect 1): the flanks are SOLID tan pylons rising from the top rows to flared caps (Google 3D
# close oblique from the field; the lidar has only roof returns and zero seat returns over u 42.5-44.5 / 56.0-58.0,
# v -4.5..-1.5, and mixed returns at u 41-42 / 58-59 where the caps overhang open seats). Pylons u 42.3-44.5 /
# 56.0-58.2 from 21.0 (inside the terraces) to the caps; caps keep the lidar roof extents, tan, 0.4 m fascia.
add_prism("M_PressBox_PylonW", rect(G, 42.3, PB_U0, -5.0, PB_BACK), 30.7, base=21.0, mat="MAT_PrecastTan")
add_prism("M_PressBox_PylonE", rect(G, PB_U1, 58.2, -5.0, PB_BACK), 30.7, base=21.0, mat="MAT_PrecastTan")
add_prism("M_PressBox_WingW", rect(G, 41.0, PB_U0, -5.0, PB_BACK), 31.1, base=30.7, mat="MAT_PrecastTan")
add_prism("M_PressBox_WingE", rect(G, PB_U1, 59.0, -5.0, PB_BACK), 31.1, base=30.7, mat="MAT_PrecastTan")

# ---- light masts ----
# heads: clusters of returns above z 34 (src/lidar_probe.py masts); each head is ~3.7 x 1.2 m, long axis along the
# sideline, returns 35.7-37.9. Poles 0.6 m (sparse pole returns under each head).
HEAD_L, HEAD_D, HEAD_H = 3.6, 1.2, 1.9
MASTS_N = [((415.5, -133.7), 37.63), ((445.2, -142.4), 37.70), ((474.8, -151.0), 37.52), ((505.0, -159.5), 37.65)]
MASTS_S = [((385.9, -231.0), 37.82), ((416.2, -239.7), 37.92), ((447.0, -248.6), 38.00), ((477.6, -257.8), 37.87)]
AXIS = math.degrees(TH)
for i, ((hx, hy), zt) in enumerate(MASTS_N, 1):
    # pole stands in the back wall (v -0.8), from the parapet coping up
    # base 27.2 (review defect 9): under the lowest deck-ramp top it crosses (27.38 at MastN4), embedded in the wall
    add_prism(f"M_MastN{i}_Pole", octagon(hx, hy, 0.3), zt - HEAD_H, base=27.2, mat="MAT_SteelGalv")
    add_prism(f"M_MastN{i}_Head", oriented_box(hx, hy, AXIS, HEAD_L, HEAD_D), zt, base=zt - HEAD_H,
              mat="MAT_SteelGalv")
for i, ((hx, hy), zt) in enumerate(MASTS_S, 1):
    # pole 0.6 m behind the head (away from the field: (446.78, -249.35) under (447.0, -248.6))
    px, py = hx + 0.6 * SG, hy - 0.6 * CG
    add_prism(f"M_MastS{i}_Pole", octagon(px, py, 0.3), zt - HEAD_H, base="ground", mat="MAT_SteelGalv")
    add_prism(f"M_MastS{i}_Head", oriented_box(hx, hy, AXIS, HEAD_L, HEAD_D), zt, base=zt - HEAD_H,
              mat="MAT_SteelGalv")

# ---- scoreboard, east end beyond the track D, facing west ----
# top edge 25.5-26.9 (p50 26.74) along 73.9 deg, centre (536.93, -229.07); vertical side edges at (538.2, -225.4) and
# (536.15, -232.73) with returns 20.9-24.85 -> panel 7.6 m wide, z 20.75-26.85; centre post returns 18.7-19.8.
SB_C, SB_AX = (536.93, -229.07), 73.9
add_prism("M_Scoreboard", oriented_box(SB_C[0], SB_C[1], SB_AX, 7.6, 0.8), 26.85, base=20.75, mat="MAT_DarkPanel")
add_prism("M_Scoreboard_Post", oriented_box(SB_C[0], SB_C[1], SB_AX, 0.6, 0.6), 20.8, base="ground",
          mat="MAT_SteelGalv")

# =====================================================================================================
# Build
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref_site.json"))   # DEM covers the masts + scoreboard too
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
    if best is None:   # small footprints (poles): min of the 3x3 cells around the centroid
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        i0, j0 = int(round((cx - X0) / C)), int(round((cy - Y0) / C))
        best = min(DZ[j * NX + i] for j in range(j0 - 1, j0 + 2) for i in range(i0 - 1, i0 + 2))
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
    "MAT_Concrete": ((0.62, 0.60, 0.56, 1), 0.9, 0.0),        # cast-in-place stand structure, end walls
    "MAT_PressBoxGlass": ((0.20, 0.24, 0.27, 1), 0.15, 0.3),  # press box glazing (2 glass bands, Google 3D h16)
    "MAT_MetalRoof": ((0.55, 0.57, 0.58, 1), 0.45, 0.6),      # grey standing-seam press box roof
    "MAT_SteelGalv": ((0.66, 0.67, 0.68, 1), 0.45, 0.8),      # galvanised light masts / scoreboard post
    "MAT_DarkPanel": ((0.10, 0.11, 0.12, 1), 0.35, 0.5),      # scoreboard cabinet
    "MAT_PrecastTan": ((0.74, 0.66, 0.50, 1), 0.85, 0.0),     # tan precast: press-box pylons + caps (same as facades.py)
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
    if vol["kind"] == "profile":
        prof = vol["prof"]
        bm = bmesh.new()
        a = [bm.verts.new((*G(vol["u0"], v), z)) for v, z in prof]
        b = [bm.verts.new((*G(vol["u1"], v), z)) for v, z in prof]
        bm.faces.new(a)
        bm.faces.new(b[::-1])
        n = len(prof)
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        zs = [z for _, z in prof]
        finish(vol["name"], bm, [vol["mat"]], min(zs), max(zs))
        built.append((vol["name"], round(min(zs), 2), round(max(zs), 2)))
        continue
    ring = list(vol["poly"])
    n = len(ring)
    tops = vol["top"] if isinstance(vol["top"], list) else [float(vol["top"])] * n
    topfaces = vol.get("topfaces") or [tuple(range(n))]
    if signed_area(ring) < 0:                     # make CCW; remap per-vertex tops and top faces
        ring = ring[::-1]
        tops = tops[::-1]
        topfaces = [tuple(n - 1 - i for i in f)[::-1] for f in topfaces]
    z0 = (ground_min(ring) - 0.5) if vol["base"] == "ground" else float(vol["base"])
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

# press box back face (v -0.6, toward the garage deck) is tan precast, not glass (review defect 4): glass only on the
# field face. The steel door onto the deck is in facades.py.
_pb = coll.objects["M_PressBox_Body"]
_pb.data.materials.append(bpy.data.materials["MAT_PrecastTan"])
_vh = (-SG, CG)
for _p in _pb.data.polygons:
    if _p.normal.x * _vh[0] + _p.normal.y * _vh[1] > 0.9:
        _p.material_index = len(_pb.data.materials) - 1

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for bl in built:
    print("built", bl)
print("TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
