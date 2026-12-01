# Facade pass 2: quad (east) + north elevations of the Tepper Building.
# Run inside Blender (after south_west.py has run at least once):
#   exec(open(r".../blender/reference/tepper/facade_src/north_east.py").read(), {"__name__": "__fne__"})
# Idempotent: massing edits are guarded by the custom property "fne_done" on each edited massing object;
# the collection TEPPER_FACADE_NORTH_EAST is cleared and rebuilt on every run.
#
# Same frame and conventions as south_west.py (whose helper section is executed below, not copied):
# every wall is a Wall(p0, p1) on the lidar-true massing line, u along p0->p1, w outward, z world.
# Brick walls get a D-thick skin whose outer face is the old massing line; the massing face is inset by D.
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

_HERE = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/tepper/facade_src"
_src = open(os.path.join(_HERE, "south_west.py")).read()
exec(_src[:_src.index("# Wall definitions")], globals())      # mat, MB, Wall, skin, cw, fascia, rail, inset_prism, ...

COLL = "TEPPER_FACADE_NORTH_EAST"
M = bpy.data.objects
PAR = 27.9                     # wing parapet (lidar 27.95-28.05 incl. the 0.07 coping)

mat("MAT_DarkBronze", (0.11, 0.095, 0.08), 0.4, 0.6)        # arcade columns on the quad (dark painted steel)

OBJS = []


def emit(wall, mb, suffix, coll):
    if not mb.f:
        return None
    name = f"FNE_{wall.name}_{suffix}"
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll.objects.link(ob)
    ob.matrix_world = wall.M
    OBJS.append(ob)
    return ob


# ------------------------------------------------------------------ window modules (shared mesh data + Array)
def ewin_module(W, H):
    """Quad-side Forbes wing window unit: vision light + white solid panel, silver frame, projecting head ledge."""
    key = f"FM_EWin_{W:.2f}x{H:.2f}"
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    mb = MB()
    g, mw, md, P = -0.18, 0.04, 0.07, 0.42
    G = W - P                                                     # glass width, panel on the right
    mb.rect_w(0, G, 0, H, g, 1, "MAT_Glass")
    mb.box(G, W, -0.12, -0.10, 0, H, "MAT_WhiteSteel", "F")        # solid white panel, nearly flush
    mb.face([(G, -0.12, 0), (G, -0.10, 0), (G, -0.10, H), (G, -0.12, H)], (-1, 0, 0), "MAT_WhiteSteel")
    mb.face([(G, g, 0), (G, -0.12, 0), (G, -0.12, H), (G, g, H)], (-1, 0, 0), "MAT_MullionSilver")
    mb.box(0, mw, g, g + md, 0, H, "MAT_MullionSilver", "FR")
    mb.box(0, W, g, g + md, H - 0.06, H, "MAT_MullionSilver", "FD")
    mb.box(0, W, -0.30, 0.12, H, H + 0.07, "MAT_MullionSilver", "FTD")            # projecting head ledge
    mb.box(0, W, -0.20, 0.05, -0.05, 0.03, "MAT_CastStone", "FT")                 # sill
    mb.face([(0, 0, -0.05), (W, 0, -0.05), (W, 0.05, -0.05), (0, 0.05, -0.05)], (0, 0, -1), "MAT_CastStone")
    return mb.mesh(key)


def nwin_module(W, H, top=0.5):
    """North-wing window unit: tall light with a transom (top light), silver frame, cast-stone sill."""
    key = f"FM_NWin_{W:.2f}x{H:.2f}"
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    mb = MB()
    g, mw, md = -0.18, 0.035, 0.07
    mb.rect_w(0, W, 0, H, g, 1, "MAT_Glass")
    mb.box(0, mw, g, g + md, 0, H, "MAT_MullionSilver", "FR")
    mb.box(W - mw, W, g, g + md, 0, H, "MAT_MullionSilver", "FL")
    mb.box(0, W, g, g + md, H - 0.06, H, "MAT_MullionSilver", "FD")
    mb.box(0, W, g, g + md, H - top - 0.035, H - top + 0.035, "MAT_MullionSilver", "FTD")   # transom
    mb.box(0, W, g, g + md, 0.03, 0.09, "MAT_MullionSilver", "FT")
    mb.box(0, W, -0.20, 0.05, -0.05, 0.03, "MAT_CastStone", "FT")
    mb.face([(0, 0, -0.05), (W, 0, -0.05), (W, 0.05, -0.05), (0, 0.05, -0.05)], (0, 0, -1), "MAT_CastStone")
    return mb.mesh(key)


def wins(wall, coll, holes, u0, n, z_sill, W, H, kind="N"):
    me = nwin_module(W, H) if kind == "N" else ewin_module(W, H)
    ob = bpy.data.objects.new(f"FNE_{wall.name}_win_{u0:.1f}_{z_sill:.1f}", me)
    coll.objects.link(ob)
    ob.matrix_world = wall.M @ Matrix.Translation(V(u0, 0, z_sill))
    if n > 1:
        a = ob.modifiers.new("Array", "ARRAY")
        a.count = n
        a.use_relative_offset = False
        a.use_constant_offset = True
        a.constant_offset_displace = (W, 0, 0)
    OBJS.append(ob)
    holes.append((u0, u0 + n * W, z_sill, z_sill + H))


# levels
FL = dict(G=-1.5, L1=3.6, L2=9.35, L3=13.84, L4=18.33, L5=22.81, R=27.3)
E_SILL, E_W, E_H = 0.75, 1.50, 2.00          # Forbes wing quad face: sill above floor, unit, opening height
N_SILL, N_W, N_H = 0.10, 1.40, 2.75          # north wing: tall lights (Street View 2017: sill ~FL, head ~FL+2.8)
SOFFIT = 13.4                                # brick soffit over the quad arcade (L3 slab underside)
ARC_D = 2.0                                  # arcade depth behind the brick face
ARC_Z = 9.0                                  # arcade floor (quad grade 9.0-9.3)
BOX_S = 22.50                                # NE glass box soffit (east face; Street View 22.6)
BOX_T = 30.32                                # NE glass box roof (massing M_NorthWing_NEUpper)


def es(f):
    return FL[f] + E_SILL


def ns(f):
    return FL[f] + N_SILL


# ------------------------------------------------------------------ wall lines (lidar-true, outside on the right)
W_FD = Wall("E_ForbesDiag", (38.35, -29.64), (55.56, 3.43))          # Forbes wing quad face, 118 deg
W_FE = Wall("E_ForbesEnd", (55.56, 3.43), (40.93, 11.05))            # Forbes wing NE end wall over the cafe, 27 deg
W_PO = Wall("E_Porch", (44.30, 9.30), (58.16, 35.93))               # east entrance porch (glass massing)
W_NS = Wall("N_SouthE", (53.77, 35.73), (67.34, 36.34))             # north wing, south face east of the atrium
W_NE = Wall("N_East", (67.34, 36.34), (82.39, 65.25))               # north wing quad face
W_NN = Wall("N_NorthE", (82.39, 65.25), (45.16, 63.56))             # north face, east part (stair side)
W_CN = Wall("N_Court", (45.16, 63.56), (31.73, 62.95))              # M_NorthWing_Court north face (to 18.65)
W_CE = Wall("N_CourtE", (45.16, 63.56), (45.52, 55.77))             # court notch east side wall (faces W)
W_CW = Wall("N_CourtW", (32.08, 55.16), (31.73, 62.95))             # court notch west side wall (faces E)
W_CS = Wall("N_CourtStep", (45.36, 59.32), (31.92, 58.71))          # M_NorthWing_CourtStep north face (glass)
W_CB = Wall("N_CourtBack", (45.52, 55.77), (32.08, 55.16))          # notch back wall above the step (glass)
W_NW = Wall("N_NorthW", (31.73, 62.95), (20.42, 62.44))             # north face, west part (field side)
W_WF = Wall("N_WestFace", (20.42, 62.44), (10.25, 42.91))           # north wing NW face toward the field
NEU = [Wall("NEU_W", (68.14, 64.61), (68.64, 53.67)), Wall("NEU_S", (68.64, 53.67), (76.55, 54.03)),
       Wall("NEU_E", (76.55, 54.03), (82.39, 65.25)), Wall("NEU_N", (82.39, 65.25), (68.14, 64.61))]
PORCH_U0 = 12.70        # porch abuts the Forbes end wall from u 12.70 to the end (16.5)
PORCH_NS = 4.39         # porch abuts the north wing south face from u 0 to 4.39
BOX_NE_U = 20.0         # NE glass box on N_East from u 20.0 to the corner (massing NEUpper east face)
BOX_NN_U = 14.30        # ... and on N_NorthE from the corner to u 14.30 (x 68.1)
RECESS_E = 29.0         # open L4 terrace under the box: N_East u 29 -> corner, N_NorthE corner -> u 6
RECESS_N = 6.0
RECESS_D = 1.6


def snapshot_restore(names):
    """Keep a pristine copy of each massing mesh this pass edits (fake-user mesh FNE_orig_<obj>), and restore it
    before re-applying the edits, so the script can be re-run with changed parameters."""
    for n in names:
        o = M[n]
        key = "FNE_orig_" + n
        snap = bpy.data.meshes.get(key)
        if o.get("fne_done"):
            if snap is None:
                continue                                   # edited by an older run without a snapshot: keep
            old = o.data
            oname = old.name
            new = snap.copy()
            o.data = new
            bpy.data.meshes.remove(old)
            new.name = oname
            del o["fne_done"]
        else:                                              # fresh (or regenerated) massing: take a new snapshot
            if snap is not None:
                bpy.data.meshes.remove(snap)
            snap = o.data.copy()
            snap.name = key
            snap.use_fake_user = True


EDITED = ("M_ForbesWing", "M_NorthWing", "M_NorthWing_Court", "M_NorthWing_CourtStep", "M_NorthWing_NEUpper")


def massing_edits():
    log = []
    snapshot_restore(EDITED)
    fw = M["M_ForbesWing"]
    if not fw.get("fne_done"):
        inset_prism(fw, [((38.51, -29.33), D), ((55.56, 3.43), D)])
        bpy.context.view_layer.update()
        # quad arcade under the brick: along the diagonal and round the end wall up to the porch
        mats = {"B": "MAT_Glass", "T": "MAT_CastStone", "D": "MAT_Concrete", "L": "MAT_Brick", "R": "MAT_Brick"}
        bool_apply(fw, cutter_box(W_FD, 4.1, W_FD.L + 0.8, -ARC_D, 0.6, ARC_Z, SOFFIT, mats))
        bool_apply(fw, cutter_box(W_FE, -0.8, PORCH_U0, -ARC_D, 0.6, ARC_Z, SOFFIT, mats))
        fw["fne_done"] = True
        log.append("M_ForbesWing: quad diagonal + end wall inset 0.3; arcade cut z 9.0-13.4, 2.0 deep")
    nw = M["M_NorthWing"]
    if not nw.get("fne_done"):
        set_face_mat(nw, (45.52, 55.77), (32.08, 55.16), "MAT_Glass")
        inset_prism(nw, [((53.77, 35.73), D), ((67.34, 36.34), D), ((82.39, 65.25), D), ((45.16, 63.56), D),
                         ((32.08, 55.16), D), ((31.73, 62.95), D), ((20.42, 62.44), D)])
        bpy.context.view_layer.update()
        mats = {"B": "MAT_Glass", "T": "MAT_MetalPanel", "D": "MAT_Concrete", "L": "MAT_Brick", "R": "MAT_Brick"}
        bool_apply(nw, cutter_box(W_NE, RECESS_E, W_NE.L + RECESS_D + 0.8, -RECESS_D, 0.6, FL["L4"], BOX_S, mats))
        bool_apply(nw, cutter_box(W_NN, -0.8, RECESS_N, -RECESS_D, 0.6, FL["L4"], BOX_S, mats))
        nw["fne_done"] = True
        log.append("M_NorthWing: back wall of court notch -> glass; 7 faces inset 0.3; NE L4 terrace cut")
    o = M["M_NorthWing_Court"]
    if not o.get("fne_done"):
        inset_prism(o, [((45.16, 63.56), D)])
        o["fne_done"] = True
        log.append("M_NorthWing_Court: north face inset 0.3")
    o = M["M_NorthWing_CourtStep"]
    if not o.get("fne_done"):
        set_face_mat(o, (45.36, 59.32), (31.92, 58.71), "MAT_Glass")
        o["fne_done"] = True
        log.append("M_NorthWing_CourtStep: north face -> glass")
    o = M["M_NorthWing_NEUpper"]
    if not o.get("fne_done"):
        for w in NEU:
            set_face_mat(o, (w.p0.x, w.p0.y), (w.p1.x, w.p1.y), "MAT_Glass")
        o["fne_done"] = True
        log.append("M_NorthWing_NEUpper: 4 side faces -> glass (top storey of the NE glass box)")
    return log


def column(mb, u, w, z0, z1, r=0.28, m="MAT_DarkBronze"):
    mb.cyl(u, w, r, z0, z1, m, seg=12)


def door_pair(mb, u0, w, z0, n=2, dw=0.95, dh=2.45, m="MAT_MullionSilver"):
    """n door leaves with frames standing at w (glass behind = the wall glass)."""
    for i in range(n + 1):
        a = u0 + i * dw
        mb.box(a - 0.04, a + 0.04, w, w + 0.12, z0, z0 + dh, m, "FLR")
    mb.box(u0 - 0.04, u0 + n * dw + 0.04, w, w + 0.12, z0 + dh - 0.08, z0 + dh, m, "FTD")
    for i in range(n):
        a = u0 + i * dw
        mb.box(a + 0.15, a + 0.18, w + 0.12, w + 0.18, z0 + 0.9, z0 + 1.1, m, "FLR")      # pull bars


def build():
    tep = bpy.data.collections["TEPPER"]
    coll = bpy.data.collections.get(COLL)
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        tep.children.link(coll)
    for o in list(coll.objects):
        me = o.data
        bpy.data.objects.remove(o)
        if me and me.users == 0 and not me.name.startswith("FM_"):
            bpy.data.meshes.remove(me)
    OBJS.clear()
    # pass 1's SE-corner notch fillers sit on this pass's diagonal skin; that face is now inset and skinned here
    for n in ("FSW_Corner_SE_glass_Filler", "FSW_Corner_SE_brick_Filler", "FSW_Corner_SE_base_Filler"):
        o = M.get(n)
        if o is not None:
            me = o.data
            bpy.data.objects.remove(o)
            if me.users == 0:
                bpy.data.meshes.remove(me)

    # ================= Forbes wing quad face (diagonal) =================
    w = W_FD
    h = []
    CB = 4.5                                                     # SE corner glass stack (lidar lantern to u 4.5)
    for f, groups in (("L5", [(5.5, 5), (14.4, 7), (26.5, 6)]),
                      ("L4", [(5.5, 3), (11.5, 5)]),
                      ("L3", [(1.5, 6), (11.9, 5), (20.5, 3), (27.8, 5)])):
        for u0, n in groups:
            wins(w, coll, h, u0, n, es(f), E_W, E_H, kind="E")
    BAY = (23.0, 33.0, FL["L4"] + 0.2, 22.0)                       # cantilevered glass bay at L4 (lidar roof 22.0)
    h.append(BAY)
    CBAY = (0.0, CB, FL["L4"] + 0.2, 22.0)                          # SE corner: projecting glass bay at L4
    h.append(CBAY)
    h.append((0.0, CB, FL["L5"] - 0.35, PAR))                       # ... and flush glass L5 -> parapet
    skin(w.mb, 0.0, CB, 12.6, PAR, h, roof=FL["R"], bottom_cap=-0.15)
    skin(w.mb, CB, w.L, SOFFIT, PAR, h, roof=FL["R"])
    w.mb.face([(CB, 0, SOFFIT), (w.L, 0, SOFFIT), (w.L, -D, SOFFIT), (CB, -D, SOFFIT)], (0, 0, -1), "MAT_CastStone")
    w.mb.box(CB, w.L + 0.05, -0.02, 0.06, SOFFIT, SOFFIT + 0.30, "MAT_CastStone", "FD")          # soffit edge band
    cw(w.mb, 0.0, CB, FL["L5"] - 0.35, PAR, g=0.0, sp=1.5, transoms=(25.0,),
       bands=((FL["L5"] - 0.35, FL["L5"] + 0.35, "MAT_SpandrelGlass"),))
    w.mb.box(0.0, CB, -0.3, 0.12, FL["L5"] - 0.47, FL["L5"] - 0.33, "MAT_WhiteSteel", "FTD")
    cu0, cu1, cz0, cz1 = CBAY
    cw(w.mb, cu0, cu1, cz0, cz1, g=0.8, sp=1.5, transoms=(cz0 + 2.6,))
    for uu, sgn in ((cu0, -1), (cu1, 1)):
        w.mb.face([(uu, -0.2, cz0), (uu, 0.8, cz0), (uu, 0.8, cz1), (uu, -0.2, cz1)], (sgn, 0, 0), "MAT_Glass")
    w.mb.box(cu0 - 0.08, cu1 + 0.08, -0.2, 0.88, cz1, cz1 + 0.25, "MAT_WhiteSteel", "FTDLR")
    w.mb.box(cu0 - 0.08, cu1 + 0.08, -0.2, 0.88, cz0 - 0.30, cz0, "MAT_WhiteSteel", "FTDLR")
    w.mb.box(0.0, CB, -0.3, 0.04, PAR, PAR + 0.07, "MAT_MetalPanel", "FBT")
    cw(w.mb, -0.1, CB, 5.5, 12.6, g=-0.15, sp=1.5, transoms=(8.9, FL["L2"] + 0.1),
       bands=((11.9, 12.6, "MAT_SpandrelGlass"),))
    door_pair(w.mb, 1.3, -0.15, 6.6, n=2, dh=2.6)                       # SE corner entrance (No. 4765), sill at the sidewalk (DEM 6.62)
    bu0, bu1, bz0, bz1 = BAY
    BP = 1.0
    cw(w.mb, bu0, bu1, bz0, bz1, g=BP, sp=1.45, transoms=(bz0 + 2.6,))
    for uu, sgn in ((bu0, -1), (bu1, 1)):
        w.mb.face([(uu, -0.2, bz0), (uu, BP, bz0), (uu, BP, bz1), (uu, -0.2, bz1)], (sgn, 0, 0), "MAT_Glass")
    w.mb.box(bu0 - 0.08, bu1 + 0.08, -0.2, BP + 0.08, bz1, bz1 + 0.25, "MAT_WhiteSteel", "FTDLR")
    w.mb.box(bu0 - 0.08, bu1 + 0.08, -0.2, BP + 0.08, bz0 - 0.30, bz0, "MAT_WhiteSteel", "FTDLR")
    # arcade: cast-stone plinth below the arcade floor, storefront at the back, dark columns at the brick line
    skin(w.mb, CB, w.L, 5.0, ARC_Z, [], m="MAT_CastStone", roof=None, coping=False)
    cw(w.mb, CB, w.L - ARC_D, ARC_Z, SOFFIT, g=-ARC_D, glass=False, sp=1.5, transoms=(11.9,),
       bands=((12.6, SOFFIT, "MAT_MetalPanel"),), proud=0.05)
    for uu in (9.2, 15.8, 22.4, 29.0):
        door_pair(w.mb, uu, -ARC_D, ARC_Z, n=2, dh=2.6)
    for uu in (4.9, 11.3, 17.8, 24.2, 30.7):
        column(w.mb, uu, -0.45, ARC_Z, SOFFIT)
    column(w.mb, w.L - 0.45, -0.45, ARC_Z, SOFFIT)                      # NE corner column
    emit(w, w.mb, "Skin", coll)

    # ================= Forbes wing NE end wall over the cafe terrace =================
    w = W_FE
    h = []
    for f in ("L4", "L5"):                                         # Street View 2017 (pano at 115.0, 32.6)
        wins(w, coll, h, 6.8, 4, es(f), E_W, E_H, kind="E")
    for u0, n, ww in ((3.7, 2, 1.1), (6.8, 2, 1.35), (10.0, 2, 1.45)):
        wins(w, coll, h, u0, n, es("L3"), ww, E_H, kind="E")
    skin(w.mb, 0.0, w.L, SOFFIT, PAR, h, roof=FL["R"])
    w.mb.face([(0, 0, SOFFIT), (PORCH_U0, 0, SOFFIT), (PORCH_U0, -D, SOFFIT), (0, -D, SOFFIT)], (0, 0, -1),
              "MAT_CastStone")
    w.mb.box(-0.05, PORCH_U0, -0.02, 0.06, SOFFIT, SOFFIT + 0.30, "MAT_CastStone", "FD")
    cw(w.mb, ARC_D, PORCH_U0, ARC_Z, SOFFIT, g=-ARC_D, glass=False, sp=1.5, transoms=(11.9,),
       bands=((12.6, SOFFIT, "MAT_MetalPanel"),), proud=0.05)
    door_pair(w.mb, 9.3, -ARC_D, ARC_Z, n=2, dh=2.6)
    column(w.mb, 8.1, -0.45, ARC_Z, SOFFIT)
    emit(w, w.mb, "Skin", coll)

    # ================= east entrance porch (glass massing; mullions, doors, roof fascia) =================
    w = W_PO
    PF = 13.55
    cw(w.mb, 0.0, w.L, 9.2, PF, glass=False, sp=1.5, transoms=(12.1,), proud=0.05)
    fascia(w.mb, 0.0, w.L, PF, 14.50, back=-0.6, roof=14.14, m="MAT_WhiteSteel", proud=0.10)
    for uu in (10.6, 13.0, 15.4, 17.8):                                # four door pairs on the porch axis
        door_pair(w.mb, uu, 0.0, 9.25, n=2, dw=0.9, dh=2.7)
    emit(w, w.mb, "CW", coll)

    # ================= north wing south face (east of the atrium, faces the cafe plaza) =================
    w = W_NS
    h = []
    for f in ("L3", "L4", "L5"):
        wins(w, coll, h, 8.3, 2, ns(f), N_W, N_H)
    wins(w, coll, h, 8.3, 2, 9.45, N_W, 2.6)
    skin(w.mb, 0.0, PORCH_NS, 13.9, PAR, h, roof=FL["R"], bottom_cap=-D)
    skin(w.mb, PORCH_NS, w.L, 8.0, PAR, h, roof=FL["R"])
    emit(w, w.mb, "Skin", coll)

    # ================= north wing quad face (with the NE glass box) =================
    w = W_NE
    h = []
    # window positions from Street View 2017 (pano at 115.0, 32.6), rays intersected with this wall line
    for f in ("L4", "L5"):
        wins(w, coll, h, 0.2, 2, ns(f), N_W, N_H)
        wins(w, coll, h, 9.6, 4, ns(f), 1.52, N_H)
    wins(w, coll, h, 11.0, 4, ns("L3"), 1.48, N_H)
    wins(w, coll, h, 24.7, 4, ns("L3"), 1.50, N_H)
    wins(w, coll, h, 24.7, 4, 9.6, 1.50, 2.6)
    SC = (0.15, 6.4, 9.2, 17.2)                                          # double-height glazed corner (L2+L3)
    h.append(SC)
    SF = (11.0, 16.9, 9.2, 12.2)                                         # L2 storefront with a door
    h.append(SF)
    h.append((BOX_NE_U, RECESS_E, FL["L4"], BOX_S))                     # L4 under the box: glazed
    h.append((RECESS_E, w.L, FL["L4"], BOX_S))                          # L4 under the box: open terrace
    skin(w.mb, 0.0, BOX_NE_U, 8.8, PAR, h, roof=FL["R"], end_caps=(False, True))
    skin(w.mb, BOX_NE_U, w.L, 8.8, BOX_S, h, coping=False)
    cw(w.mb, SC[0], SC[1], SC[2], SC[3], g=-0.15, sp=1.55, transoms=(12.0, 16.6),
       bands=((FL["L3"] - 0.35, FL["L3"] + 0.3, "MAT_SpandrelGlass"),))
    door_pair(w.mb, 2.2, -0.15, 9.25, n=2, dh=2.6)
    cw(w.mb, SF[0], SF[1], SF[2], SF[3], g=-0.15, sp=1.48, transoms=(11.6,))
    door_pair(w.mb, 14.6, -0.15, 9.25, n=2, dw=0.9, dh=2.35)
    cw(w.mb, BOX_NE_U, RECESS_E, FL["L4"], BOX_S - 0.3, g=-0.15, sp=1.4, transoms=(FL["L4"] + 2.7,))
    # NE glass box: L5 + top storey, flush; glass below the roof, mullions on the NEUpper glass above it
    cw(w.mb, BOX_NE_U, w.L, BOX_S, FL["R"], g=0.0, sp=1.40, transoms=(25.0,))
    cw(w.mb, BOX_NE_U, w.L, FL["R"], BOX_T, g=0.0, glass=False, sp=1.40, transoms=(29.55,),
       bands=((29.55, BOX_T, "MAT_SpandrelGlass"),), proud=0.02)
    w.mb.box(BOX_NE_U, w.L + 0.06, -0.3, 0.10, BOX_S - 0.30, BOX_S, "MAT_MetalPanel", "FTD")    # box soffit band
    w.mb.box(BOX_NE_U, w.L + 0.06, -0.5, 0.06, BOX_T, BOX_T + 0.40, "MAT_MetalPanel", "FBT")    # roof coping
    # open L4 terrace under the box: recessed glass (massing cut), corner column, glass rail
    RC = RECESS_D / math.sin(math.radians(30.0)) * math.cos(math.radians(30.0))   # back walls meet at the acute corner
    cw(w.mb, RECESS_E, w.L - RC, FL["L4"], BOX_S - 0.3, g=-RECESS_D, glass=False, sp=1.5,
       transoms=(FL["L4"] + 2.7,))
    column(w.mb, RECESS_E + 0.5, -0.35, FL["L4"], BOX_S - 0.3, r=0.25, m="MAT_WhiteSteel")   # one round column

    rail(w.mb, RECESS_E + 0.9, w.L - 1.2, -0.15, FL["L4"])
    emit(w, w.mb, "Skin", coll)

    # NEUpper glass faces above the roof on the two inner sides (seen from the quad and the north)
    for nw_ in NEU[:2]:
        cw(nw_.mb, 0.0, nw_.L, FL["R"], BOX_T, g=0.0, glass=False, sp=1.4, transoms=(29.55,),
           bands=((29.55, BOX_T, "MAT_SpandrelGlass"),), proud=0.02)
        nw_.mb.box(0.0, nw_.L, -0.5, 0.06, BOX_T, BOX_T + 0.40, "MAT_MetalPanel", "FBT")
        emit(nw_, nw_.mb, "CW", coll)

    # ================= north face, east part: NE box, exit stair + landing, brick bay, stair tower slot =========
    w = W_NN
    h = []
    PH0 = (W_NN.p0 - Vector((54.05, 63.97, 0))).length                 # penthouse (flush, pass 3) starts here
    SLOT = (31.3, 36.5)                                                 # glazed stair-tower slot (x 51.1 -> 45.9)
    for f in ("L3", "L4", "L5"):
        wins(w, coll, h, 20.2, 2, ns(f), 0.8, N_H)                      # punched column at x ~ 61.4
        wins(w, coll, h, 27.2, 2, ns(f), 0.8, N_H)                      # column next to the slot, x ~ 55
    wins(w, coll, h, 20.2, 2, 9.75, 0.8, 2.3)
    wins(w, coll, h, 27.2, 2, 9.75, 0.8, 2.3)
    h.append((SLOT[0], SLOT[1], 3.2, FL["R"]))
    h.append((0.0, BOX_NN_U, FL["L4"], PAR))
    skin(w.mb, 0.0, BOX_NN_U, 8.8, FL["L4"], h, coping=False, end_caps=(False, False))
    skin(w.mb, BOX_NN_U, 22.4, 8.8, PAR, h, roof=FL["R"], end_caps=(True, False))
    skin(w.mb, 22.4, PH0, 1.0, PAR, h, roof=FL["R"])
    skin(w.mb, PH0, w.L, 1.0, FL["R"], h, coping=False)                 # penthouse face continues above (pass 3)
    # NE box on the north face: L4 glazed (open terrace in the first 6 m), L5 + top storey
    cw(w.mb, RECESS_N, BOX_NN_U, FL["L4"], BOX_S, g=0.0, sp=1.43, transoms=(20.9,))
    w.mb.box(RECESS_N, BOX_NN_U, -0.2, 0.08, BOX_S - 0.1, BOX_S + 0.1, "MAT_MetalPanel", "FTD")
    cw(w.mb, 0.0, BOX_NN_U, BOX_S, FL["R"], g=0.0, sp=1.43, transoms=(25.0,))
    cw(w.mb, 0.0, BOX_NN_U, FL["R"], BOX_T, g=0.0, glass=False, sp=1.43, transoms=(29.55,),
       bands=((29.55, BOX_T, "MAT_SpandrelGlass"),), proud=0.02)
    w.mb.box(-0.06, RECESS_N, -0.3, 0.10, BOX_S - 0.30, BOX_S, "MAT_MetalPanel", "FTD")
    w.mb.box(-0.06, BOX_NN_U, -0.5, 0.06, BOX_T, BOX_T + 0.40, "MAT_MetalPanel", "FBT")
    w.mb.box(BOX_NN_U - 0.02, BOX_NN_U + 0.3, -0.3, 0.04, PAR, PAR + 0.07, "MAT_MetalPanel", "T")
    RC = RECESS_D / math.sin(math.radians(30.0)) * math.cos(math.radians(30.0))   # back walls meet at the acute corner
    cw(w.mb, RC, RECESS_N, FL["L4"], BOX_S - 0.3, g=-RECESS_D, glass=False, sp=1.5,
       transoms=(FL["L4"] + 2.7,))
    rail(w.mb, 0.9, RECESS_N - 0.1, -0.15, FL["L4"])
    # stair-tower slot: lower glazing + door at grade, metal band with a sloped canopy, glazing up to the roof
    s0, s1 = SLOT
    SB0, SB1 = 14.0, 15.5                                   # metal band with a sloped canopy (Google 3D, north)
    cw(w.mb, s0, s1, 3.2, SB0, g=-0.15, sp=1.3, transoms=(5.9, FL["L2"], 11.7))
    w.mb.box(s0, s1, -0.15, 0.05, SB0, SB1, "MAT_MetalPanel", "FTD")
    w.mb.face([(s0, 0.0, SB1), (s1, 0.0, SB1), (s1, 0.9, SB1 - 0.4), (s0, 0.9, SB1 - 0.4)], (0, 0.4, 1),
              "MAT_MetalPanel")
    w.mb.face([(s0, 0.0, SB1 - 0.15), (s1, 0.0, SB1 - 0.15), (s1, 0.9, SB1 - 0.55), (s0, 0.9, SB1 - 0.55)],
              (0, -0.4, -1), "MAT_MetalPanel")
    w.mb.box(s0, s1, 0.88, 0.92, SB1 - 0.55, SB1 - 0.4, "MAT_MetalPanel", "FTD")
    cw(w.mb, s0, s1, SB1, FL["R"], g=-0.15, sp=1.3, transoms=(FL["L4"], FL["L5"]))
    door_pair(w.mb, 33.3, -0.15, 3.2, n=2, dh=2.5)
    # exit stair from the quad grade (x ~63) up to the L3 landing (x 73-78), solid brick base + cheek wall
    LU0, LU1, SU1 = 4.1, 9.4, 19.4                  # landing u range, stair foot
    ZL, ZG, SW0, SW1, CW1 = 14.2, 9.4, 0.0, 2.85, 3.15
    st = Wall("N_ExitStair", tuple(W_NN.p0.xy), tuple(W_NN.p1.xy))
    sm = st.mb
    sm.box(LU0, LU1, SW0, CW1, 8.8, ZL, "MAT_Brick", "FL")                       # landing base
    sm.face([(LU0, SW0, ZL), (LU1, SW0, ZL), (LU1, SW1, ZL), (LU0, SW1, ZL)], (0, 0, 1), "MAT_Concrete")
    sm.box(LU0, LU1, SW1, CW1, ZL, ZL + 1.1, "MAT_Brick", "FB")                  # parapet (outer side)
    sm.box(LU0, LU0 + 0.3, SW0, CW1, ZL, ZL + 1.1, "MAT_Brick", "LR")            # parapet (east end)
    sm.box(LU0, LU1, SW1 - 0.02, CW1 + 0.04, ZL + 1.1, ZL + 1.17, "MAT_CastStone", "FBT")
    sm.box(LU0 - 0.04, LU0 + 0.3, SW0, CW1 + 0.04, ZL + 1.1, ZL + 1.17, "MAT_CastStone", "TLR")
    for uu in (5.4, 7.6):                                                         # small windows in the base
        sm.rect_w(uu, uu + 0.9, 10.3, 11.6, CW1 + 0.01, 1, "MAT_Glass")
        sm.box(uu - 0.08, uu + 0.98, CW1, CW1 + 0.05, 10.22, 10.3, "MAT_CastStone", "FT")
    nr = 28                                                                         # risers (0.171 m)
    rh, tr = (ZL - ZG) / nr, (SU1 - LU1) / (nr - 1)
    for i in range(nr - 1):                                                        # i = 0 is the top step
        ua, ub = LU1 + i * tr, LU1 + (i + 1) * tr
        sm.box(ua, ub, SW0, SW1, ZG - 0.4, ZL - (i + 1) * rh, "MAT_Concrete", "TR")
    for side, ww in (("F", CW1), ("B", SW1)):                                    # sloped cheek wall
        sm.face([(LU1, ww, 8.8), (SU1, ww, 8.8), (SU1, ww, ZG + 1.0), (LU1, ww, ZL + 1.1)],
                (0, 1 if side == "F" else -1, 0), "MAT_Brick")
    sm.face([(LU1, SW1, ZL + 1.1), (SU1, SW1, ZG + 1.0), (SU1, CW1, ZG + 1.0), (LU1, CW1, ZL + 1.1)], (0, 0, 1),
            "MAT_CastStone")
    sm.face([(SU1, SW1, 8.8), (SU1, CW1, 8.8), (SU1, CW1, ZG + 1.0), (SU1, SW1, ZG + 1.0)], (1, 0, 0), "MAT_Brick")
    sm.face([(LU1, SW0 + 0.05, ZL + 0.95), (SU1, SW0 + 0.05, ZG + 0.95), (SU1, SW0 + 0.09, ZG + 0.95),
             (LU1, SW0 + 0.09, ZL + 0.95)], (0, 0, 1), "MAT_MullionSilver")         # wall handrail
    emit(st, sm, "Stair", coll)
    emit(w, w.mb, "Skin", coll)

    # ================= roof court (notch x 31.7-45.4): north face to 18.65, side walls, glazed back steps ======
    w = W_CN
    h = []
    for f, z in (("L1", FL["L1"] + 0.4), ("L2", ns("L2")), ("L3", ns("L3"))):
        wins(w, coll, h, 0.75, 8, z, 1.48, 2.5 if f == "L1" else N_H)
    DOORS = ((1.6, 5.2, 1.0), (7.0, 10.6, -0.25))                            # loading dock doors at grade
    DH = 2.9
    for a, b, z0 in DOORS:
        h.append((a, b, z0, z0 + DH))
    CT = 19.75                                                               # court parapet (lidar 19.7-19.8)
    skin(w.mb, 0.0, w.L, -0.9, CT, h, roof=18.65)
    for a, b, z0 in DOORS:                                                   # overhead doors, ribbed
        w.mb.rect_w(a, b, z0, z0 + DH, -0.25, 1, "MAT_MetalPanel")
        zz = z0 + 0.3
        while zz < z0 + DH - 0.1:
            w.mb.box(a, b, -0.25, -0.21, zz, zz + 0.04, "MAT_MullionSilver", "FTD")
            zz += 0.5
        for bb in (a - 0.12, b):                                                  # steel door guides
            w.mb.box(bb, bb + 0.12, -0.05, 0.12, z0, z0 + DH, "MAT_MetalPanel", "FLR")
        w.mb.box(a - 0.12, b + 0.12, -0.05, 0.12, z0 + DH - 0.05, z0 + DH + 0.08, "MAT_MetalPanel", "FTD")
    emit(w, w.mb, "Skin", coll)
    skin(W_CE.mb, 0.0, W_CE.L, 18.0, FL["R"], [], coping=False)              # penthouse face continues above
    emit(W_CE, W_CE.mb, "Skin", coll)
    skin(W_CW.mb, 0.0, W_CW.L, 18.0, PAR, [], roof=FL["R"])
    emit(W_CW, W_CW.mb, "Skin", coll)
    w = W_CS                                                                 # step: glass wall, fascia, rail
    cw(w.mb, 0.0, w.L, 18.65, 22.2, glass=False, sp=1.5, transoms=(21.2,))
    fascia(w.mb, 0.0, w.L, 22.2, 22.98, back=-0.5, roof=22.68)
    rail(w.mb, 0.1, w.L - 0.1, -0.3, 22.98)
    emit(w, w.mb, "CW", coll)
    w = W_CB                                                                 # back wall above the step: glass
    cw(w.mb, 0.0, w.L, 22.68, FL["R"] - 0.4, glass=False, sp=1.5, transoms=(25.2,))
    fascia(w.mb, 0.0, w.L, FL["R"] - 0.4, PAR, back=-0.5, roof=FL["R"])
    emit(w, w.mb, "CW", coll)

    # ================= north face, west part (field side) with the wrapped L3 glass bay =================
    BZ0, BZ1, BPN = FL["L3"] - 0.25, 17.1, 1.0                              # lidar bay roof 17.1 at the NW corner
    w = W_NW
    h = []
    for f in ("L1", "L2", "L4", "L5"):
        wins(w, coll, h, 1.0, 3, ns(f) if f != "L1" else FL["L1"] + 0.4, N_W, N_H if f != "L1" else 2.5)
    for f in ("L1", "L2", "L4", "L5"):
        wins(w, coll, h, 6.6, 3, ns(f) if f != "L1" else FL["L1"] + 0.4, N_W, N_H if f != "L1" else 2.5)
    wins(w, coll, h, 1.0, 3, ns("L3"), N_W, N_H)
    NB = (5.6, w.L, BZ0, BZ1)
    h.append(NB)
    skin(w.mb, 0.0, w.L, -0.9, PAR, h, roof=FL["R"])
    CX = BPN * math.tan(math.radians(59.9 / 2))                              # bay fronts meet past the corner
    cw(w.mb, NB[0], w.L + CX, BZ0, BZ1, g=BPN, sp=1.4, transoms=(BZ0 + 2.6,))
    w.mb.face([(NB[0], -0.2, BZ0), (NB[0], BPN, BZ0), (NB[0], BPN, BZ1), (NB[0], -0.2, BZ1)], (-1, 0, 0), "MAT_Glass")
    w.mb.box(NB[0] - 0.08, w.L + CX, -0.2, BPN + 0.08, BZ1, BZ1 + 0.25, "MAT_MetalPanel", "FTDL")
    w.mb.box(NB[0] - 0.08, w.L + CX, -0.2, BPN + 0.08, BZ0 - 0.30, BZ0, "MAT_MetalPanel", "FTDL")
    emit(w, w.mb, "Skin", coll)

    # ================= north wing NW face toward the field =================
    w = W_WF
    h = []
    for f in ("L1", "L2", "L3", "L4", "L5"):
        zs = ns(f) if f != "L1" else FL["L1"] + 0.4
        hh = N_H if f != "L1" else 2.5
        groups = [(9.6, 4), (16.6, 3)] + ([(1.4, 4)] if f != "L3" else [])
        for u0, n in groups:
            wins(w, coll, h, u0, n, zs, N_W, hh)
    WB = (0.0, 7.6, BZ0, BZ1)
    h.append(WB)
    skin(w.mb, 0.0, w.L, -0.9, PAR, h, roof=FL["R"])
    w.mb.box(0.0, w.L, -0.02, 0.05, -0.9, 0.6, "MAT_CastStone", "FT")          # base course at grade
    # the bay wraps the NW corner: its glass starts at the north-face bay front (w = BPN on the north face)
    CX = BPN * math.tan(math.radians(59.9 / 2))
    cw(w.mb, -CX, WB[1], BZ0, BZ1, g=BPN, sp=1.45, transoms=(BZ0 + 2.6,))
    w.mb.face([(WB[1], -0.2, BZ0), (WB[1], BPN, BZ0), (WB[1], BPN, BZ1), (WB[1], -0.2, BZ1)], (1, 0, 0), "MAT_Glass")
    w.mb.box(-CX, WB[1] + 0.08, -0.2, BPN + 0.08, BZ1, BZ1 + 0.25, "MAT_MetalPanel", "FTDR")
    w.mb.box(-CX, WB[1] + 0.08, -0.2, BPN + 0.08, BZ0 - 0.30, BZ0, "MAT_MetalPanel", "FTDR")
    emit(w, w.mb, "Skin", coll)

    for o in OBJS:
        if o.type == "MESH":
            for p in o.data.polygons:
                p.use_smooth = False
    return coll


LOG = massing_edits()
COLL_OBJ = build()
deps = bpy.context.evaluated_depsgraph_get()
tris = 0
for o in COLL_OBJ.objects:
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    ev.to_mesh_clear()
RESULT = {"objects": len(COLL_OBJ.objects), "triangles": tris, "massing_log": LOG}
