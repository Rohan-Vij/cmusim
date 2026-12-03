"""Purnell PASS 4: fixes after the independent review (REVIEW.md "Fixes after review"). This is now the ENTRY POINT
for the whole model (re-runnable, background Blender):

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/purnell.blend \
        --python blender/reference/purnell/src/fixes.py

It execs facades.py up to its UV section (facades.py itself execs massing.py first), so the in-place review fixes in
massing.py / facades.py are applied, then adds the elements below into the child collection PURNELL_FIXES, then
runs facades.py's UV / cm_part / triangle-count / save tail over everything.

In-place fixes (see the [review N] tags):  massing.py  fly-tower parapet band per side (10a)
    facades.py  west wall one row of 7 windows + vents + dock doors (1, 2), SW-pavilion south face blank (3),
                curtain-wall bay + bridge door on the lidar deck axis (4, 5), loggia doors / windows at 17.15 (7),
                roof-shell fascia pushed off the wall planes (8), stage-house materials (9), lidar-fitted RTUs,
                vents and 4 smoke hatches (10b, 10c), south-bar skylight glass (10d), sills +12 mm (12)
Added here:  [2] west loading-dock hood + raised dock platform with rails
             [5] Pausch Bridge landing + deck stub (lidar deck), glass parapets, one support column (inferred)
             [6] Cut arcade floor slab at 17.45 with a nosing and a lower step at the south end
             [7] loggia floor slab at 17.15
             [11] SIGN_2, the red Drama banner at the Forbes / Cut corner
             [undercroft] covered walk under the rotunda (massing cavity, back-wall glazing, railing) and the Cut
             arcade's passage through the SE pavilion (cavity + floor ramp); see facades.py [undercroft]
"""
from pathlib import Path

import bpy

_SRC = Path(bpy.data.filepath).resolve().parents[1] / "blender/reference/purnell/src"
_fac = open(_SRC / "facades.py", encoding="utf-8").read()
_MARK = "# ------------------------------------------------------------------ UVs"
_head, _tail = _fac.split(_MARK)
exec(_head, globals())

CF = fresh("PURNELL_FIXES")


def wface(mb, pts, nrm, m):
    """Face in world coordinates on an MB emitted with the identity matrix (MB maps (u, w, z) -> (u, -w, z))."""
    mb.face([(x, -y, z) for x, y, z in pts], (nrm[0], -nrm[1], nrm[2]), m)


def wprism(mb, ring, ztop, zbot, mside, mtop, mbot=None, skip=()):
    """Vertical prism over a world xy ring; ztop may be a per-vertex list (planar top assumed)."""
    n = len(ring)
    zt = ztop if isinstance(ztop, (list, tuple)) else [ztop] * n
    area = sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(n))
    if area < 0:
        ring, zt = ring[::-1], zt[::-1]
        skip = tuple(n - 2 - k if k < n - 1 else n - 1 for k in skip)  # edge k (k -> k+1) after reversal
    for i in range(n):
        if i in skip:
            continue
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
        wface(mb, [(x0, y0, zbot), (x1, y1, zbot), (x1, y1, zt[(i + 1) % n]), (x0, y0, zt[i])], (y1 - y0, -(x1 - x0), 0),
              mside)
    wface(mb, [(x, y, z) for (x, y), z in zip(ring, zt)], (0, 0, 1), mtop)
    if mbot:
        wface(mb, [(x, y, zbot) for x, y in ring], (0, 0, -1), mbot)


def emit_world(name, mb, coll, collide=1):
    if not mb.f:
        return None
    ob = bpy.data.objects.new("PF_" + name, mb.mesh("PF_" + name))
    coll.objects.link(ob)
    ob["cm_collide"] = collide
    OBJS.append(ob)
    return ob


def rail(mb, a, b, z0, h=1.07, glass=False, post=1.5):
    """Railing from world a=(x, y, z) to b along the deck edge: posts + top rail (+ glass infill)."""
    ax, ay, az = a
    bx, by, bz = b
    L = math.hypot(bx - ax, by - ay)
    tx, ty = (bx - ax) / L, (by - ay) / L
    nx_, ny_ = ty, -tx
    n = max(1, round(L / post))
    for k in range(n + 1):
        t = k / n
        x, y, z = ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t
        q = [(x - tx * 0.03 - nx_ * 0.03, y - ty * 0.03 - ny_ * 0.03), (x + tx * 0.03 - nx_ * 0.03, y + ty * 0.03 - ny_ * 0.03),
             (x + tx * 0.03 + nx_ * 0.03, y + ty * 0.03 + ny_ * 0.03), (x - tx * 0.03 + nx_ * 0.03, y - ty * 0.03 + ny_ * 0.03)]
        wprism(mb, q, z + h, z, "MAT_MetalPanel", "MAT_MetalPanel")
    for zz, th in ((h - 0.05, 0.05), (0.08, 0.04)):           # top rail, bottom rail
        o = 0.03
        wface(mb, [(ax - nx_ * o, ay - ny_ * o, az + zz), (bx - nx_ * o, by - ny_ * o, bz + zz),
                   (bx - nx_ * o, by - ny_ * o, bz + zz + th), (ax - nx_ * o, ay - ny_ * o, az + zz + th)],
              (-nx_, -ny_, 0), "MAT_MetalPanel")
        wface(mb, [(ax + nx_ * o, ay + ny_ * o, az + zz), (bx + nx_ * o, by + ny_ * o, bz + zz),
                   (bx + nx_ * o, by + ny_ * o, bz + zz + th), (ax + nx_ * o, ay + ny_ * o, az + zz + th)],
              (nx_, ny_, 0), "MAT_MetalPanel")
        wface(mb, [(ax - nx_ * o, ay - ny_ * o, az + zz + th), (bx - nx_ * o, by - ny_ * o, bz + zz + th),
                   (bx + nx_ * o, by + ny_ * o, bz + zz + th), (ax + nx_ * o, ay + ny_ * o, az + zz + th)],
              (0, 0, 1), "MAT_MetalPanel")
    if glass:                                                  # glass infill panel (teal parapets, landscape notes)
        wface(mb, [(ax, ay, az + 0.12), (bx, by, bz + 0.12), (bx, by, bz + h - 0.05), (ax, ay, az + h - 0.05)],
              (nx_, ny_, 0), "MAT_GlassLight")


# ======================================================================= [2] west loading dock
# Hood: lidar flat at 21.3-21.4 in the G u 177 cells over v -90.5...-103.5 and nothing at that height in u 176, so it
# projects ~1.5 m from the brick face (the review guessed 9 x 2.5 m at ~20; the lidar wins).
mbh = MB()
ha, hb = sorted((vW(-103.5), vW(-90.5)))
mbh.box(ha, hb, 0.0, 1.5, 21.1, 21.4, "MAT_Soffit", "FTDLR")
for vc in (-92.0, -99.0):                                      # dock bumpers under each door
    a = min(vW(vc - 1.5), vW(vc + 1.5))
    for du in (0.2, 2.55):
        mbh.box(a + du, a + du + 0.25, 0.0, 0.12, DOCK_Z - 0.55, DOCK_Z - 0.05, "MAT_Soffit", "FTDLR")
emit(wW, mbh, "DockHood", CF)
# Raised dock platform at 17.55 (lidar 17.5-17.6 over G u 172.5-177.5, v -95...-103; DEM falls 16 -> 12.6 below it),
# railings on the outer and south edges (lidar 18.3-18.6 rail tops). The north end meets the truck bay (open).
mbp = MB()
pa, pb = sorted((vW(-103.4), vW(-94.8)))
PD = 177.5 + CP - 172.5                                        # platform depth from the brick face
gmin = min(groundG(u, v) for u in (172.5, 175.0, 177.5) for v in (-103.4, -99.0, -94.8))
mbp.box(pa, pb, 0.0, PD, gmin - 0.3, DOCK_Z, "MAT_Concrete", "FTLR")
ob = emit(wW, mbp, "DockPlatform", CF)
ob["cm_collide"] = 1
mbr = MB()
uS, uN = vW(-103.4), vW(-94.8)
p_sw, p_nw, p_se = wW.xy(uS, PD), wW.xy(uN, PD), wW.xy(uS, 0.0)
rail(mbr, (*p_nw, DOCK_Z), (*p_sw, DOCK_Z), DOCK_Z)
rail(mbr, (*p_sw, DOCK_Z), (*p_se, DOCK_Z), DOCK_Z)
emit_world("DockRail", mbr, CF, collide=0)

# ======================================================================= [6] Cut arcade floor slab
mbs = MB()
mbs.box(-0.05, LE, -ARC_D, 0.06, G_CUT - 0.6, G_CUT, "MAT_Concrete", "FTR")
run = []                                                       # lower step where the Cut grade is below 17.05
for i in range(NB):
    a, b = pier_c[i], pier_c[i + 1]
    if wE.grade((a + b) / 2, 1.0) < 17.05:
        if run and abs(run[-1][1] - a) < 1e-6:
            run[-1][1] = b
        else:
            run.append([a, b])
for a, b in run:
    a = max(a - PW / 2, -0.05) if a == pier_c[0] else a
    mbs.box(a, b, 0.06, 0.40, G_CUT - 0.75, G_CUT - 0.30, "MAT_Concrete", "FTLR")
ob = emit(wE, mbs, "ArcadeFloor", CF)
ob["cm_collide"] = 1

# ======================================================================= [7] loggia floor slab
mbl = MB()
g0n = wN.grade_min(0, wN.L)
mbl.box(lg0, lg1, -3.0, 0.06, g0n - 0.6, LG_FL, "MAT_Concrete", "FT")
ob = emit(wN, mbl, "LoggiaFloor", CF)
ob["cm_collide"] = 1

# ======================================================================= [5] Pausch Bridge landing + deck stub
# Lidar (PASS 4): deck centreline y = -202.55 - 0.17 (x - 140), ~4 m rail to rail, deck 17.27 at x 137 -> 17.5 at
# x 142; a flat landing at 17.55-17.6 from x 142.5 to the drum between the rails at y -201 and -206. The rest of the
# bridge (x 97 -> 137, to the Gates landing) is NOT modelled; it is flagged for the integrate step.
def yc(x):
    return -202.55 - 0.17 * (x - 140.0)


XS, XL = 137.0, 142.5
ZS, ZL = 17.27, 17.55
DTH = 0.75                                                     # deck depth (fascia)
mbd = MB()
stub = [(XS, yc(XS) + 2.0), (XL, yc(XL) + 2.0), (XL, yc(XL) - 2.0), (XS, yc(XS) - 2.0)]
land = [(XL, -201.0), (146.2, -201.0), (148.8, -206.0), (XL, -206.0)]
# stub: sloped top, fascia on the long sides and the open west end (it continues as the unmodelled bridge)
zt = [ZS, ZL, ZL, ZS]
wprism(mbd, stub, zt, ZS - DTH, "MAT_MetalPanel", "MAT_Concrete", "MAT_MetalPanel", skip=(1,))
wprism(mbd, land, ZL, ZL - DTH, "MAT_MetalPanel", "MAT_Concrete", "MAT_MetalPanel", skip=(1,))
ob = emit_world("BridgeLanding", mbd, CF, collide=1)
ob["cm_note"] = "Pausch Bridge (OSM way/158105937) Purnell landing + 5.5 m deck stub; rest of bridge not modelled"
# support column under the landing's west edge (inferred, not seen: hidden by trees in every view)
mbc = MB()
cx_, cy_ = XL + 0.6, -203.5
gcol = ground(cx_, cy_)
wprism(mbc, [(cx_ - 0.4, cy_ - 0.4), (cx_ + 0.4, cy_ - 0.4), (cx_ + 0.4, cy_ + 0.4), (cx_ - 0.4, cy_ + 0.4)],
       ZL - DTH, gcol - 0.5, "MAT_Concrete", "MAT_Concrete")
emit_world("BridgeColumn", mbc, CF, collide=1)
# glass parapets with a metal top rail (teal glass per data/landscape/gates_purnell.json notes)
mbg = MB()
rail(mbg, (XS, yc(XS) + 2.0, ZS), (XL, yc(XL) + 2.0, ZL), ZS, glass=True)
rail(mbg, (XL, -201.0, ZL), (145.4, -201.0, ZL), ZL, glass=True)
rail(mbg, (XS, yc(XS) - 2.0, ZS), (XL, yc(XL) - 2.0, ZL), ZS, glass=True)
rail(mbg, (XL, yc(XL) - 2.0, ZL), (XL, -206.0, ZL), ZL, glass=True)
rail(mbg, (XL, -206.0, ZL), (148.0, -206.0, ZL), ZL, glass=True)
emit_world("BridgeParapets", mbg, CF, collide=1)

# ======================================================================= [11] SIGN_2: red Drama banner, Forbes corner
# On the brick pier between the open corner arcade bay and the loggia, above the loggia band (Google 3D Dec 2026).
sw2 = Wall("SIGN2", wN.xy(ARC_D + 0.15, 0.12), wN.xy(ARC_D + 1.4, 0.12))
mbs2 = MB()
mbs2.box(0, sw2.L, -0.04, 0.0, 21.6, 28.6, "MAT_SignBanner", "FBTDLR")
sg2 = bpy.data.objects.new("SIGN_2", mbs2.mesh("SIGN_2"))
CF.objects.link(sg2)
sg2.matrix_world = sw2.M
sg2["text"] = "Drama"
sg2["cm_collide"] = 0
OBJS.append(sg2)

# ======================================================================= [undercroft] covered walk under the rotunda
# See the [undercroft] notes in facades.py (UC_* constants). The massing gets the cavity (it is the shadow caster and
# part of the collider): an annular walk between the pier ring (UC_R_OUT) and the curved back wall (UC_R_BACK) from
# UC_ARC[0] to UC_ARC[1], plus one cut per open bay through the pier ring. Cavity faces take the cutter's materials:
# light soffit, brick back wall / pier faces, concrete floor.
def bool_world(target, verts, faces, mats):
    """Boolean DIFFERENCE of target with a closed cutter given in world coordinates (faces may be wound either way;
    mats[k] is the material of face k, i.e. of the cavity face it leaves)."""
    me = bpy.data.meshes.new("PF_tmp_cutter")
    me.from_pydata(verts, [], faces)
    names = sorted(set(mats))
    for n in names:
        me.materials.append(bpy.data.materials[n])
    for poly, m in zip(me.polygons, mats):
        poly.material_index = names.index(m)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    cut = bpy.data.objects.new("PF_tmp_cutter", me)
    bpy.context.scene.collection.objects.link(cut)
    mod = target.modifiers.new("pf_cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cut
    mod.material_mode = "TRANSFER"
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(target.evaluated_get(deps), depsgraph=deps)
    old = target.data
    target.modifiers.remove(mod)
    nm = old.name
    target.data = new
    bpy.data.meshes.remove(old)
    new.name = nm
    bpy.data.objects.remove(cut)
    bpy.data.meshes.remove(me)


def box_cutter(corners_xy, z0, z1, side_mats, top, bot):
    """Prism over a quad (world xy, CCW or CW): verts, faces, mats for bool_world."""
    v = [(x, y, z0) for x, y in corners_xy] + [(x, y, z1) for x, y in corners_xy]
    f = [(0, 1, 2, 3), (4, 5, 6, 7)] + [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)]
    return v, f, [bot, top] + list(side_mats)


def GA(r, deg):
    """World xy of the drum point at radius r and G-frame angle deg (CCW from +u)."""
    a = math.radians(deg)
    return W(ROT_C[0] + r * math.cos(a), ROT_C[1] + r * math.sin(a))


ROT = MO["M_RotundaLower"]
a0, a1 = UC_ARC
angs = [a0] + [7.5 * k for k in range(int(a0 // 7.5) + 1, int(a1 // 7.5) + 1) if a0 < 7.5 * k < a1] + [a1]
n = len(angs)
ring_o = [GA(UC_R_OUT, a) for a in angs]
ring_i = [GA(UC_R_BACK, a) for a in angs]
verts = ([(x, y, UC_FL) for x, y in ring_o] + [(x, y, UC_TOP) for x, y in ring_o]
         + [(x, y, UC_FL) for x, y in ring_i] + [(x, y, UC_TOP) for x, y in ring_i])
O0, O1, I0, I1 = 0, n, 2 * n, 3 * n
faces, mats = [], []
for k in range(n - 1):
    faces += [(O0 + k, O0 + k + 1, O1 + k + 1, O1 + k), (I0 + k, I1 + k, I1 + k + 1, I0 + k + 1),
              (O1 + k, O1 + k + 1, I1 + k + 1, I1 + k), (O0 + k, I0 + k, I0 + k + 1, O0 + k + 1)]
    mats += ["MAT_BuffBrick", "MAT_BuffBrick", "MAT_SoffitLight", "MAT_Concrete"]
for k in (0, n - 1):
    faces.append((O0 + k, O1 + k, I1 + k, I0 + k))
    mats.append("MAT_BuffBrick")
bool_world(ROT, verts, faces, mats)
# one cut per open bay through the pier ring, in the drum segment's skin frame (as facades.py drum() builds it)
r_face = R_LO - CP
for i in UC_OPEN:
    pa = GA(r_face, 7.5 * i)
    pb = GA(r_face, 7.5 * (i + 1))
    sw = Wall(f"UC{i}", pa, pb)
    q = [sw.xy(-UC_JAMB, -1.4), sw.xy(sw.L + UC_JAMB, -1.4), sw.xy(sw.L + UC_JAMB, 0.8), sw.xy(-UC_JAMB, 0.8)]
    bool_world(ROT, *box_cutter(q, UC_FL, UC_TOP, ["MAT_BuffBrick"] * 4, "MAT_SoffitLight", "MAT_Concrete"))

# back wall: curved storefront glazing with doors opposite the bridge mouth (29) and the two Cut-side bays (41, 43);
# the rest of the back wall is brick. Door positions are inferred (the 2013 / 2017 panos show glazing at the back of
# 41 and 43; the back opposite the bridge mouth is in shadow in the 2022 photosphere).
UC_GLASS = {28: False, 29: True, 30: False, 40: False, 41: True, 42: False, 43: True, 44: False}
for k, is_door in UC_GLASS.items():
    bw = Wall(f"S_UCBack{k:02d}", GA(UC_R_BACK, 7.5 * k), GA(UC_R_BACK, 7.5 * (k + 1)))
    H = UC_TOP - UC_FL - 0.05
    if is_door:
        place(bw, door_mod(bw.L - 0.1, H, 1, H - 2.4, surface=True), 0.05, UC_FL, CD, tag="door")
    else:
        place(bw, win_mod(bw.L - 0.1, H, 1, 3, surface=True, sill=False), 0.05, UC_FL, CD, tag="glz")
# pier-ring railing across bay 39, where the hillside falls away outside (Street View 2013: dark metal railing)
mbr = MB()
s39 = Wall("UC39r", GA(r_face, 7.5 * 39), GA(r_face, 7.5 * 40))
ra, rb = s39.xy(-UC_JAMB + 0.05, -0.15), s39.xy(s39.L + UC_JAMB - 0.05, -0.15)
rail(mbr, (*ra, UC_FL), (*rb, UC_FL), UC_FL, post=0.6)
ob = emit_world("UC_Railing39", mbr, CF, collide=1)

# ======================================================================= [undercroft] Cut arcade through the SE pavilion
# Cavity under the pavilion between the arcade back-wall line and the pier face (facades.py PAV_*), and its floor:
# a ramp from the arcade slab (17.45) up to PAV_FL over 2 m (the DEM under the pavilion rises to 17.60), then flat to
# the south mouth.
PAV_VN, PAV_VS = -140.3, -148.75 + DG          # pavilion north face (on the arcade) / inset south massing face
q = [W(PAV_U0, PAV_VS - 0.9), W(PAV_U1, PAV_VS - 0.9), W(PAV_U1, PAV_VN + 0.1), W(PAV_U0, PAV_VN + 0.1)]
bool_world(MO["M_SEPavilion"], *box_cutter(q, 17.30, PAV_TOP, ["MAT_BuffBrick"] * 4, "MAT_SoffitLight", "MAT_Concrete"))
mbf = MB()
v_r = PAV_VN - 2.0
ramp = [W(PAV_U0, PAV_VN - 0.05), W(PAV_U1, PAV_VN - 0.05), W(PAV_U1, v_r), W(PAV_U0, v_r)]
wprism(mbf, ramp, [G_CUT, G_CUT, PAV_FL, PAV_FL], 17.30, "MAT_Concrete", "MAT_Concrete")
flat = [W(PAV_U0, v_r), W(PAV_U1, v_r), W(PAV_U1, PAV_VS), W(PAV_U0, PAV_VS)]   # to the skin's inner face
wprism(mbf, flat, PAV_FL, 17.30, "MAT_Concrete", "MAT_Concrete")
emit_world("SEPavPassageFloor", mbf, CF, collide=1)

print("PURNELL fixes added:", len(CF.objects), "objects")
exec(_MARK + _tail, globals())
