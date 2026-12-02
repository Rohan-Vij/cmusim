"""Wean Hall PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    blender -b blender/wean_hall.blend --python blender/reference/wean_hall/src/facades.py

Rebuilds WEAN_HALL > WEAN_HALL_FACADE_{NORTH,SOUTH,EAST,WEST}, WEAN_HALL_ROOFS, WEAN_HALL_LOUVRE_DETAIL and
WEAN_HALL_SIGNS, then saves the .blend. Same method as Newell-Simon's facades.py: every wall is a frame in the plan
grid G (u along the face, w outward, z = world Z); w = 0 is the lidar-true massing line. The massing faces that get a
skin are pushed in by the reveal depth D once per massing build (custom property "fac_done") so the punched windows
get real reveals. See ../NOTES.md "Facades" for the sources and the numbers.
"""
import importlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/wean_hall/src")))
import fac_kit  # noqa: E402

importlib.reload(fac_kit)
from fac_kit import (G, MB, MODS, Wall, W, clear_colls, coll, emit, gmap, inset_prism, mat, place, skin,  # noqa: E402
                     PFX, COLLS)

# ------------------------------------------------------------------ materials (names shared with other heroes)
mat("MAT_Glass", (0.10, 0.13, 0.15), 0.08, 0.2, cull=False)       # dark tinted low-e glass
mat("MAT_DarkBronze", (0.12, 0.10, 0.08), 0.5, 0.4)              # dark bronze aluminium sash / mullions / doors
mat("MAT_Void", (0.05, 0.05, 0.05), 1.0)                         # deep shadow behind the louvres / plant openings
mat("MAT_MullionSilver", (0.62, 0.64, 0.66), 0.35, 0.7)        # pale mullions of the floor-5 ribbon (shared name)
for n in ("MAT_Concrete", "MAT_RoofMembrane", "MAT_MetalLouvre", "MAT_MetalPanel", "MAT_RoofMembraneRed",
          "MAT_CopperRoof"):
    assert n in bpy.data.materials, n

D = 0.40                       # reveal depth of the punched openings in the board-formed concrete
CONC = "MAT_Concrete"

# ------------------------------------------------------------------ levels (NOTES: 4.5 m floor-to-floor)
FL = [-4.2 + 4.5 * i for i in range(8)]          # floors 1..8: -4.2, 0.3, 4.8, 9.3, 13.8, 18.3, 22.8, 27.3
Z_DECK, Z_PARA = 31.80, 33.05

# Lidar (src/wall_density.py, src/wall_upattern.py): every elevation is a stack of identical storeys, 4.5 m apart.
# Per storey: a dense band of returns at F+0.0..F+0.5 (the horizontal sill of the reveal), sparse returns from
# F+0.5 to F+2.65 (the glass band) and a solid spandrel band from F+2.65 to the next sill. Along the south wall the
# window-zone returns peak every ~3.15 m (piers / mullion fins) at u = 49.75 + 3.15 k.
SILL, HEAD = 0.50, 2.45          # glass 1.95 m tall (Street View: windows ~40 % of the storey) on the sill ledge
# Street View (Hamerschlag Dr Sep 2023; mall photosphere Nov 2017): each 3.15 m bay holds a PAIR of punched
# windows, a narrow single light and a wide two-light window side by side, then a broad solid panel. The narrow one
# is on the lower-G-u side on both long faces (left seen from the mall, right seen from the street).
NARROW = (-1.025, 0.50, 1)       # (offset from the bay centre in G u, width, lights)
WIDE = (0.025, 1.30, 2)
LEDGE_P, LEDGE_H = 0.22, 0.30    # projecting sill band under every window row (the dense lidar ledge, the shadow line)
PIER0, PITCH, PIER_W = 49.75, 3.15, 0.45
OPEN_W = PITCH - PIER_W           # 2.70 m opening between piers
MULL = 2                          # lights per opening (one dark-bronze mullion)


# ------------------------------------------------------------------ shared modules
def win_module(Wd, H, cols=MULL, rows=1, tag="", frame="MAT_DarkBronze"):
    """Window unit in hole-local coords (u 0..Wd, z 0..H): glass at the back of the reveal, dark-bronze frame,
    mullions and an operable-sash transom."""
    key = f"FAC_Win_{Wd:.2f}x{H:.2f}_{cols}x{rows}{tag}" + ("" if frame == "MAT_DarkBronze" else "_" + frame)
    if key in MODS:
        return MODS[key]
    mb = MB()
    gw = -D + 0.05
    wf, wb = gw + 0.06, gw
    fw = 0.07
    mb.rect_w(0, Wd, 0, H, gw, 1, "MAT_Glass")
    mb.box(0, Wd, wb, wf, H - fw, H, frame, "FD")
    mb.box(0, Wd, wb, wf, 0, fw, frame, "FT")
    mb.box(0, fw, wb, wf, fw, H - fw, frame, "FR")
    mb.box(Wd - fw, Wd, wb, wf, fw, H - fw, frame, "FL")
    for i in range(1, cols):
        u = Wd * i / cols
        mb.box(u - 0.035, u + 0.035, wb, wf, fw, H - fw, frame, "FLR")
    for j in range(1, rows):
        z = H * j / rows
        mb.box(fw, Wd - fw, wb, wf, z - 0.03, z + 0.03, frame, "FTD")
    me = mb.mesh(key)
    MODS[key] = me
    return me


def window_grid(w, key, tag, cols_u, floors, holes, sill=SILL, head=HEAD, wd=OPEN_W, cols=MULL, rows=1,
                min_clear=0.3, zmax=None, frame="MAT_DarkBronze"):
    """Punched openings centred on cols_u for each floor in floors. Openings whose sill is not min_clear above the
    local grade (or whose head is above zmax) are dropped. Instances: one Array object per run of equal pitch,
    stacked over consecutive floors with a second Array along z."""
    me = win_module(wd, head - sill, cols, rows, tag, frame)
    n = 0
    # group consecutive floors whose kept columns are identical
    per_floor = []
    for F in floors:
        keep = tuple(u for u in sorted(cols_u)
                     if F + sill > max(w.grade_at(u - wd / 2), w.grade_at(u + wd / 2)) + min_clear
                     and (zmax is None or F + head <= zmax))
        per_floor.append((F, keep))
    i = 0
    while i < len(per_floor):
        F0, keep = per_floor[i]
        j = i + 1
        while j < len(per_floor) and per_floor[j][1] == keep and abs((per_floor[j][0] - per_floor[j - 1][0]) - 4.5) < 1e-6:
            j += 1
        nz = j - i
        if keep:
            for F, _ in per_floor[i:j]:
                for u in keep:
                    holes.append((u - wd / 2, u + wd / 2, F + sill, F + head))
            for k, run in enumerate(runs_of(list(keep))):
                pitch = run[1] - run[0] if len(run) > 1 else 0
                place(f"FAC_{w.name}_{tag}_{i}_{k}", me, w.M, run[0] - wd / 2, 0.0, F0 + sill, key,
                      len(run), pitch, count2=nz, pitch2=4.5)
            n += len(keep) * nz
        i = j
    return n


def pair_grid(w, key, tag, cols_u, floors, holes, s=None, **kw):
    """the narrow + wide window pair of each bay centred at wall-u cols_u. s: +1 when wall u grows with G u
    (south faces), -1 when it falls (north faces)."""
    if s is None:
        s = {"N": -1, "S": 1, "E": 1, "W": -1}[w.side]
    n = 0
    for (off, wd, lights), t in ((NARROW, "n"), (WIDE, "w")):
        n += window_grid(w, key, tag + t, [c + s * off for c in cols_u], floors, holes, wd=wd, cols=lights, **kw)
    return n


def sill_bands(w, ua, ub, floors, zmin=None):
    """projecting sill band at every window row along ua..ub (only where it clears the grade)"""
    for F in floors:
        z1 = F + SILL
        if z1 - LEDGE_H < max(w.grade_at(ua), w.grade_at(ub)) + 0.2 or (zmin is not None and z1 < zmin):
            continue
        w.trim.box(ua, ub, 0, LEDGE_P, z1 - LEDGE_H, z1, CONC, "FTDLR")


def runs_of(us):
    if not us:
        return []
    runs, cur = [], [us[0]]
    for u in us[1:]:
        if len(cur) == 1 or abs((u - cur[-1]) - (cur[1] - cur[0])) < 1e-3:
            cur.append(u)
        else:
            runs.append(cur)
            cur = [u]
    runs.append(cur)
    return runs


def bays(ua, ub, pitch=PITCH, margin=None):
    """window centres at a regular pitch, centred in ua..ub with at least `margin` of solid wall at each end."""
    margin = pitch / 2 if margin is None else margin
    n = int((ub - ua - 2 * margin) / pitch + 1e-6) + 1
    if n < 1:
        return []
    span = (n - 1) * pitch
    c0 = (ua + ub) / 2 - span / 2
    return [c0 + i * pitch for i in range(n)]


def finish(w, key):
    emit(f"FAC_{w.name}_Skin", w.mb, w.M, key)
    emit(f"FAC_{w.name}_Trim", w.trim, w.M, key, nocollide=True)


def concrete_face(w, key, ua, ub, top, cols_u, floors, end_caps=(False, False), extra_holes=(), zbot=None,
                  top_cap=True, **kw):
    holes = list(extra_holes)
    n = window_grid(w, key, "W", cols_u, floors, holes, **kw)
    zb = w.zbot(ua, ub) if zbot is None else zbot
    skin(w.mb, ua, ub, zb, top, holes, D, CONC, top_cap=CONC if top_cap else None, end_caps=end_caps)
    return n


COUNT = {}



def centres(g0, g1, margin=0.5):
    """G-u centres of the bays whose openings fit inside g0..g1 with `margin` of solid wall at each end."""
    a, b = min(g0, g1), max(g0, g1)
    k0 = math.ceil((a + margin + OPEN_W / 2 - (PIER0 + PITCH / 2)) / PITCH)
    out = []
    k = k0
    while PIER0 + PITCH / 2 + k * PITCH + OPEN_W / 2 <= b - margin + 1e-6:
        out.append(PIER0 + PITCH / 2 + k * PITCH)
        k += 1
    return out


def wcols(w, g0, g1, margin=0.5):
    return [w.u(c) for c in centres(g0, g1, margin)]


def even_cols(w, a, b, n, wd=OPEN_W):
    """n openings spread evenly over wall-u a..b (for the short end faces that are off the long-wall grid)."""
    p = (b - a) / n
    return [a + p * (i + 0.5) for i in range(n)]


SLAB = (1.5, 96.0, -267.9, -242.4)
NWW = (-5.1, 1.8, -251.6, -242.4)
WW = (-17.2, 1.8, -268.2, -255.2)
ANNEX = (44.3, 93.7, -243.0, -234.0)
BUMP = (86.6, 94.2, -234.3, -228.2)
NET = (93.7, 100.2, -243.0, -233.3)   # east face at u 100.2 (review defect 9)
EB = (95.5, 104.9, -267.7, -232.9)
SA = (32.9, 47.2, -285.0, -271.7)
SOFFIT = 17.90                   # underside of the cantilevered south-annex box
LOBBY = (35.4, 44.7, -282.5, -271.7)   # recessed glazed lobby under it (2.5 m in from the S, W and E faces)
TOP_P = Z_DECK - 0.3             # skin top under a 0.5 m parapet (the parapet's face is the w = 0 line)
SLAB_SEGS = ("M_SlabWest", "M_SlabJoint", "M_SlabJointA", "M_SlabTower", "M_SlabAnnexE", "M_SlabEast")  # massing.py
V_PANEL, Z_PANEL, Z_ADECK = -264.0, 37.20, 31.85   # crown panel over the annex (massing.py SOUTH["annex"])
PANEL_U = (34.5, 46.5)


# ------------------------------------------------------------------ massing edits (once per massing build)
def massing_edits():
    for n in SLAB_SEGS:
        inset_prism(n, (1.5, 96.0, -267.9, -242.4), "NS", D, zmax=Z_PARA)
    # the solid crown panel over the annex (face v -264.0, 31.85..37.2) gets the same reveal depth for its windows
    for n in ("M_SlabJointA", "M_SlabTower", "M_SlabAnnexE"):
        o = bpy.data.objects.get(n)
        if o is None or o.get("fac_panel"):
            continue
        for v in o.data.vertices:
            gu, gv = G(v.co.x, v.co.y)
            if abs(gv - V_PANEL) < 0.05 and v.co.z < Z_PANEL + 1e-3:
                v.co.x, v.co.y = W(gu, gv + D)
        o.data.update()
        o["fac_panel"] = 1
    inset_prism("M_NWWing", NWW, "NW", D)
    inset_prism("M_WestWing", WW, "SN", D)
    inset_prism("M_NorthAnnex", ANNEX, "N", D)
    inset_prism("M_NorthBump", BUMP, "NWE", D)
    inset_prism("M_NETower", NET, "N", D)
    inset_prism("M_EastBlock", EB, "NES", D)
    inset_prism("M_SouthAnnex", SA, "WSE", D)
    # The annex is a blank box cantilevered over a recessed glazed lobby at mall level (photosphere Nov 2017; no lidar
    # returns below 18 on any side). Lift the box's underside to the soffit and add the recessed lobby volume.
    o = bpy.data.objects.get("M_SouthAnnex")
    if o is not None and not o.get("fac_lobby"):
        for v in o.data.vertices:
            if v.co.z < SOFFIT - 1.0:
                v.co.z = SOFFIT
        o.data.update()
        o["fac_lobby"] = 1
    if bpy.data.objects.get("M_SouthAnnexLobby") is None:
        import bmesh
        u0, u1, v0, v1 = LOBBY
        bm = bmesh.new()
        ring = [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]
        bot = [bm.verts.new((x, y, 12.8)) for x, y in ring]
        top = [bm.verts.new((x, y, SOFFIT + 0.05)) for x, y in ring]
        bm.faces.new(bot[::-1])
        bm.faces.new(top)
        for i in range(4):
            bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
        me = bpy.data.meshes.new("M_SouthAnnexLobby")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(bpy.data.materials["MAT_Concrete"])
        ob = bpy.data.objects.new("M_SouthAnnexLobby", me)
        bpy.data.collections[PFX + "MASSING"].objects.link(ob)
    inset_prism("M_SouthAnnexLobby", LOBBY, "WSE", D)
    # the sloped faces of the louvre crown become the dark void behind the louvre blades (LOUVRE_DETAIL)
    for n in SLAB_SEGS + ("M_NEScreen",):
        o = bpy.data.objects.get(n)
        if o is None or o.get("fac_mat_done"):
            continue
        me = o.data
        if "MAT_Void" not in me.materials:
            me.materials.append(bpy.data.materials["MAT_Void"])
        vi = list(me.materials).index(bpy.data.materials["MAT_Void"])
        for p in me.polygons:
            if 0.2 < p.normal.z < 0.95:
                p.material_index = vi
        o["fac_mat_done"] = 1


# ================================================================== build
clear_colls()
massing_edits()

ALL = FL                                   # floors 1..8 (dropped automatically where the sill is below grade)

# ---------------- NORTH (Hamerschlag Dr): west half of the slab + NW wing, one plane at v -242.4
w = Wall("NorthW", (-5.1, 34.7, -251.6, -242.4), "N")
holes = []
COUNT["NorthW"] = pair_grid(w, "NORTH", "W", wcols(w, -5.1, 34.7, 0.6), ALL, holes)
sill_bands(w, 0, w.L, ALL)
uj = w.u(1.8)                               # NW wing (parapet above 31.5) | slab (wall to 33.05)
skin(w.mb, uj, w.L, w.zbot(0, w.L), TOP_P, holes, D, CONC, end_caps=(False, False))
skin(w.mb, 0, uj, w.zbot(0, w.L), TOP_P, holes, D, CONC, end_caps=(False, False))
skin(w.mb, uj, w.L, TOP_P, Z_PARA, [], D, CONC, top_cap=CONC, end_caps=(False, True))
finish(w, "NORTH")

# north annex (u 44.3..86.6, v -234.0); the Newell-Simon bridge lands at G u 42.4..47.7, z 8.95..13.45
w = Wall("AnnexN", (44.3, 86.6, -243.0, -234.0), "N")
holes = []
cols = wcols(w, 44.3, 86.6, 0.6)
bridge = [u for u in cols if w.u(47.7) - 0.3 < u + OPEN_W / 2 and u - OPEN_W / 2 < w.u(42.4) + 0.3]
n = pair_grid(w, "NORTH", "W", [u for u in cols if u not in bridge], ALL, holes)
sill_bands(w, 0, w.L, ALL)
n += pair_grid(w, "NORTH", "WB", bridge, [F for F in ALL if not (F + SILL < 13.45 and F + HEAD > 8.95)], holes)
COUNT["AnnexN"] = n
skin(w.mb, 0, w.L, w.zbot(0, w.L), TOP_P, holes, D, CONC, end_caps=(True, False))
finish(w, "NORTH")

# north bump (u 86.6..94.2, v -228.2) + its two return faces
w = Wall("BumpN", BUMP, "N")
holes = []
COUNT["BumpN"] = pair_grid(w, "NORTH", "W", even_cols(w, 0, w.L, 2), ALL, holes)
sill_bands(w, 0, w.L, ALL)
skin(w.mb, 0, w.L, w.zbot(0, w.L), TOP_P, holes, D, CONC, end_caps=(False, False))
finish(w, "NORTH")
for nm, side, rng in (("BumpW", "W", (-234.0, -228.2)), ("BumpE", "E", (-233.3, -228.2))):
    w = Wall(nm, BUMP, side)
    ua, ub = w.urange(*rng)
    holes = []
    COUNT[nm] = window_grid(w, "NORTH", "W", [(ua + ub) / 2], ALL, holes, wd=1.3, cols=2)
    skin(w.mb, ua, ub, w.zbot(ua, ub), TOP_P, holes, D, CONC, end_caps=(side == "W", side == "E"))
    finish(w, "NORTH")

# NE tower (u 94.2..99.4 exposed north of the bump, v -233.3): a blank shaft with three vertical slit windows
w = Wall("NETowerN", NET, "N")
ua, ub = w.urange(94.2, 100.2)
holes = []
slits = [ua + (ub - ua) * f for f in (0.25, 0.5, 0.75)]
COUNT["NETowerN"] = window_grid(w, "NORTH", "S", slits, ALL, holes, sill=0.2, head=4.1, wd=0.32, cols=1)
skin(w.mb, ua, ub, w.zbot(ua, ub), 40.85, holes, D, CONC, top_cap=CONC, end_caps=(False, False))
finish(w, "NORTH")

# east block north face (u 100.2..104.9, v -232.9)
w = Wall("EastN", EB, "N")
ua, ub = w.urange(100.2, 104.9)
holes = []
COUNT["EastN"] = pair_grid(w, "NORTH", "W", [(ua + ub) / 2], ALL, holes)
sill_bands(w, ua, ub, ALL)
skin(w.mb, ua, ub, w.zbot(ua, ub), TOP_P, holes, D, CONC, end_caps=(True, False))
finish(w, "NORTH")

# ---------------- EAST (yard toward Doherty, mostly hidden): east block east face above the sheds and the nub
w = Wall("EastE", EB, "E")
holes = []
n = 0
for (g0, g1, zmin) in ((-267.7, -261.5, None), (-254.7, -246.3, None), (-246.0, -236.0, 4.9), (-235.8, -232.9, 2.2)):
    ua, ub = w.urange(g0, g1)
    nb = max(1, int((ub - ua) / PITCH))
    fl = [F for F in ALL if zmin is None or F + SILL > zmin + 0.4]
    n += pair_grid(w, "EAST", f"W{len(holes)}", even_cols(w, ua, ub, nb), fl, holes)
COUNT["EastE"] = n
skin(w.mb, 0, w.L, w.zbot(0, w.L), TOP_P, holes, D, CONC, end_caps=(False, False))
finish(w, "EAST")

# ---------------- WEST: NW wing west face (u -5.1) and the notch faces; Scott Hall covers the west wing's west face
w = Wall("NWWingW", NWW, "W")
holes = []
COUNT["NWWingW"] = pair_grid(w, "WEST", "W", even_cols(w, 0, w.L, 3), ALL, holes)
sill_bands(w, 0, w.L, ALL)
skin(w.mb, 0, w.L, w.zbot(0, w.L), TOP_P, holes, D, CONC, end_caps=(False, False))
finish(w, "WEST")
w = Wall("WestWingN", WW, "N")               # faces the notch and the gap to Scott Hall
holes = []
COUNT["WestWingN"] = pair_grid(w, "WEST", "W", wcols(w, -17.2, 1.8, 0.6), ALL, holes)
sill_bands(w, 0, w.L, ALL)
skin(w.mb, 0, w.L, w.zbot(0, w.L), TOP_P, holes, D, CONC, end_caps=(False, False))
finish(w, "WEST")

# ---------------- SOUTH (campus side). Floors 5..8 show above the mall (floor 5 = campus level 13.8).
# West of the south annex (u -17.2..32.9) the mall is about 1 m higher (14.8): floor 5 is a recessed glazed storey
# under a continuous concrete ledge whose top the lidar sees at 17.3 just outside the wall (v -268..-269). East of
# the annex the mall is at 13.9 and floor 5 has the standard window band. The campus entrance is the corner west of
# the annex (doors in the corner bay next to the annex's west wall).
STORE_TOP = 17.10                # head of the floor-5 storefront / underside of the ledge
LEDGE = (17.10, 17.45, 0.9)      # ledge z0, z1, projection
ENT = (28.9, 32.9)               # entrance bay (G u) in the slab south wall, west of the annex


def store_module(Wd, H, tag=""):
    """floor-5 storefront: full-height glass at the back of the reveal, bronze frame, mullion and a transom."""
    key = f"FAC_Store_{Wd:.2f}x{H:.2f}{tag}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    gw = -D + 0.05
    wf, wb = gw + 0.07, gw
    mb.rect_w(0, Wd, 0, H, gw, 1, "MAT_Glass")
    for a, b in ((0, 0.08), (Wd - 0.08, Wd), (Wd / 2 - 0.04, Wd / 2 + 0.04)):
        mb.box(a, b, wb, wf, 0, H, "MAT_DarkBronze", "FLR")
    for a, b in ((H - 0.08, H), (2.4, 2.48), (0, 0.10)):
        if b <= H:
            mb.box(0.08, Wd - 0.08, wb, wf, a, b, "MAT_DarkBronze", "FTD")
    MODS[key] = mb.mesh(key)
    return MODS[key]


def south_wall(nm, rect, g0, g1, top, store=False, caps=(False, False), ent=None):
    w = Wall(nm, rect, "S")
    ua, ub = w.urange(g0, g1)
    holes = []
    cols = wcols(w, g0, g1, 0.6)
    n = pair_grid(w, "SOUTH", "W", cols, FL[5:], holes)                # floors 6..8
    sill_bands(w, ua, ub, FL[5:])
    if store:
        for k, c in enumerate(cols):
            if ent and w.urange(*ent)[0] - 1.0 < c < w.urange(*ent)[1] + 1.0:
                continue
            g = round(max(w.grade_at(c - OPEN_W / 2), w.grade_at(c + OPEN_W / 2)), 2)
            holes.append((c - OPEN_W / 2, c + OPEN_W / 2, g, STORE_TOP))
            place(f"FAC_{nm}_Store_{k}", store_module(OPEN_W, STORE_TOP - g), w.M, c - OPEN_W / 2, 0, g, "SOUTH")
            n += 1
        # continuous ledge over the storefronts
        w.trim.box(ua, ub, 0, LEDGE[2], LEDGE[0], LEDGE[1], CONC, "FTDLR")
    else:
        # floor 5 east of the annex: wide 3-light openings with pale mullions between concrete piers (Google 3D from the
        # mall, review defect 3). Lidar wall returns in the glass band (z 14.4..16.2) cluster at the piers, u = 47.45 +
        # 6.04 k (k = 0..7): 7 openings, the last ending at u 89.5; the wall east of it is solid.
        c5 = [w.u(47.45 + 6.04 * (k + 0.5)) for k in range(7)]
        n += window_grid(w, "SOUTH", "W5", c5, [FL[4]], holes, min_clear=0.0, wd=6.04 - 0.62, cols=3,
                         frame="MAT_MullionSilver")
    if ent:
        e0, e1 = w.urange(*ent)
        g = round(w.grade_at((e0 + e1) / 2), 2)
        holes.append((e0, e1, g, STORE_TOP))
        place(f"FAC_{nm}_Entrance", store_module(e1 - e0, STORE_TOP - g, "_ent"), w.M, e0, 0, g, "SOUTH")
        # double doors (bronze stiles and push bars) in the middle of the entrance bay
        mb = MB()
        dm = (e0 + e1) / 2
        for uu in (dm - 1.8, dm - 0.9, dm - 0.03, dm + 0.03, dm + 0.9, dm + 1.8):
            mb.box(uu - 0.05, uu + 0.05, -D + 0.12, -D + 0.18, g, g + 2.3, "MAT_DarkBronze", "FLR")
        mb.box(dm - 1.8, dm + 1.8, -D + 0.12, -D + 0.18, g + 2.25, g + 2.4, "MAT_DarkBronze", "FTD")
        mb.box(dm - 1.75, dm + 1.75, -D + 0.18, -D + 0.22, g + 1.0, g + 1.06, "MAT_DarkBronze", "FTD")
        emit(f"FAC_{nm}_Doors", mb, w.M, "SOUTH", nocollide=True)
    skin(w.mb, ua, ub, w.zbot(ua, ub), top, holes, D, CONC, top_cap=CONC if top > TOP_P + 0.1 else None,
         end_caps=caps)
    finish(w, "SOUTH")
    COUNT[nm] = n
    return w


south_wall("WestWingS", WW, -17.2, 1.8, TOP_P, store=True)
south_wall("SlabSW", SLAB, 1.8, 32.9, Z_PARA - 0.1, store=True)
south_wall("SlabSE", SLAB, 47.2, 95.5, Z_PARA - 0.1)
south_wall("EastS", EB, 95.5, 104.9, TOP_P, caps=(False, True))

# No entrance canopy: the returns at 16.5-16.8 west of the annex (u 29..31, v -269..-271) are only ~1.9 m above the
# mall and the DSM there is 15.2-15.9, so they are low objects (rail, planter, people), not a canopy over the doors.

# south annex: a blank board-formed concrete box (lecture halls) over a glazed campus-level storey. Lidar: the south
# face returns are uniform from 18.0 to the parapet (no window rows) and there are none below 18 (glass).
for nm, side in (("AnnexS", "S"), ("AnnexW", "W"), ("AnnexE", "E")):
    w = Wall(nm, SA, side)
    # board-form joints: thin horizontal ribs every 1.2 m on the blank box (trim, 2 cm proud)
    z = SOFFIT + 1.2
    while z < 28.5:
        w.trim.box(0, w.L, 0, 0.02, z - 0.04, z + 0.04, CONC, "FTD")
        z += 1.2
    w.trim.box(0, w.L, 0, 0.12, SOFFIT, SOFFIT + 0.35, CONC, "FTD")
    skin(w.mb, 0, w.L, SOFFIT, 28.7, [], D, CONC, end_caps=(False, False))
    w.mb.rect_z(0, w.L, 0, -D, SOFFIT, -1, CONC)
    finish(w, "SOUTH")
for nm, side in (("LobbyS", "S"), ("LobbyW", "W"), ("LobbyE", "E")):
    w = Wall(nm, LOBBY, side)
    holes = []
    k = 0
    nb = max(2, round(w.L / 3.0))
    p = w.L / nb
    for i in range(nb):
        a, b = p * i + 0.15, p * (i + 1) - 0.15
        g = round(max(w.grade_at(a, 0.5), w.grade_at(b, 0.5)), 2)
        if SOFFIT - g < 2.2:
            continue
        holes.append((a, b, g, SOFFIT - 0.15))
        place(f"FAC_{nm}_Store_{i}", store_module(b - a, SOFFIT - 0.15 - g), w.M, a, 0, g, "SOUTH")
        k += 1
    if side == "E":                     # main campus doors face the mall east of the annex
        dm = w.L / 2
        g = w.grade_at(dm, 0.5)
        mb = MB()
        for uu in (dm - 1.8, dm - 0.9, dm - 0.03, dm + 0.03, dm + 0.9, dm + 1.8):
            mb.box(uu - 0.05, uu + 0.05, -D + 0.12, -D + 0.18, g, g + 2.3, "MAT_DarkBronze", "FLR")
        mb.box(dm - 1.8, dm + 1.8, -D + 0.12, -D + 0.18, g + 2.25, g + 2.4, "MAT_DarkBronze", "FTD")
        emit(f"FAC_{nm}_Doors", mb, w.M, "SOUTH", nocollide=True)
    skin(w.mb, 0, w.L, w.zbot(0, w.L), SOFFIT, holes, D, CONC, end_caps=(False, False))
    finish(w, "SOUTH")
    COUNT[nm] = k

# ---------------- ROOFS
# 1. louvre crown (rebuilt after the review, defect 2): deep bays between solid concrete piers on the 6.3 m module
#    (u = 49.75 + 6.3 k, plus one at each end of a run), each bay with 3-4 heavy concrete-coloured slats about 1 m apart,
#    over the dark void (massing slope faces -> MAT_Void). Over the south annex the crown is a solid panel (below).
PIER_U0, PIER_P, PIER_HW, PIER_D = 49.75, 6.3, 0.30, 0.50
SLAT_T, SLAT_D, SLAT_IN = 0.15, 0.60, 0.10


def louvre(name, u0, u1, ve, ze, vt, zt):
    """slope plane from the eave (ve, ze) up to the top (vt, zt), extruded u0..u1 (G frame)."""
    o = 1.0 if ve > vt else -1.0                       # outward direction in v (+1 north-facing slope)

    def vs(z):
        return ve + (vt - ve) * (z - ze) / (zt - ze)

    mb = MB(lambda u, v, z: gmap(u, v, z))
    piers = [u0 + PIER_HW, u1 - PIER_HW]
    k = math.ceil((u0 - PIER_U0) / PIER_P)
    while PIER_U0 + k * PIER_P < u1:
        c = PIER_U0 + k * PIER_P
        if all(abs(c - q) > 1.5 for q in piers):
            piers.append(c)
        k += 1
    piers.sort()
    for c in piers:
        a, b = c - PIER_HW, c + PIER_HW
        sec = [(ve, ze), (ve + o * PIER_D, ze), (vt + o * PIER_D, zt), (vt, zt)]
        mb.face([(a, v, z) for v, z in sec], (-1, 0, 0), CONC)
        mb.face([(b, v, z) for v, z in sec], (1, 0, 0), CONC)
        mb.face([(a, sec[1][0], ze), (b, sec[1][0], ze), (b, sec[2][0], zt), (a, sec[2][0], zt)], (0, o, 0.7), CONC)
        mb.rect_z(a, b, vt, vt + o * PIER_D, zt, 1, CONC)
    H = zt - ze
    ns = max(3, round(H / 1.05))
    for i in range(ns):
        z = ze + H * (i + 0.5) / ns - SLAT_T / 2
        v_ = vs(z + SLAT_T)
        va, vb = sorted((v_ - o * SLAT_IN, v_ + o * (SLAT_D - SLAT_IN)))
        for p, q in zip(piers, piers[1:]):
            mb.box(p + PIER_HW, q - PIER_HW, va, vb, z, z + SLAT_T, "MAT_MetalLouvre", "FBTD")
    emit(name, mb, Matrix.Identity(4), "LOUVRE_DETAIL", nocollide=True)


Z_J = 36.58
louvre("FAC_Louvre_N_W", 1.5, 32.8, -242.9, Z_PARA, -246.7, 36.95)
louvre("FAC_Louvre_N_J", 32.8, 34.7, -242.9, Z_PARA, -246.7, Z_J)
louvre("FAC_Louvre_N_E", 44.3, 89.2, -242.6, Z_PARA, -246.1, 36.55)
louvre("FAC_Louvre_N_E2", 93.7, 96.0, -243.0, Z_PARA + 0.4, -246.1, 36.55)
louvre("FAC_Louvre_S_W", 1.5, 32.8, -267.7, Z_PARA - 0.1, -263.8, 37.05)
louvre("FAC_Louvre_S_J", 32.8, 34.5, -267.7, Z_PARA - 0.1, -267.7 + (Z_J - Z_PARA + 0.1), Z_J)
louvre("FAC_Louvre_S_E", 46.5, 96.0, -267.7, Z_PARA - 0.1, -263.1, 37.40)
# NE screen: north-facing louvre slope 33.05 @ v -234 -> 39.30 @ v -240.6, u 89.2..93.7
louvre("FAC_Louvre_NEScreen", 89.2, 93.7, -234.0, Z_PARA, -240.6, 39.20)

# 1b. the solid crown panel over the south annex: board-formed concrete face at v -264.0 (31.85..37.2) with two small
#     windows near z 35.5 at the thirds of the panel (Google 3D from the mall; lidar deck 31.85 in front of it)
w = Wall("CrownPanel", (PANEL_U[0], PANEL_U[1], V_PANEL, V_PANEL + 3.0), "S")
holes = []
for g in (PANEL_U[0] + (PANEL_U[1] - PANEL_U[0]) / 3, PANEL_U[0] + 2 * (PANEL_U[1] - PANEL_U[0]) / 3):
    c = w.u(g)
    holes.append((c - 0.6, c + 0.6, 34.9, 36.1))
    place(f"FAC_CrownPanel_Win_{len(holes)}", win_module(1.2, 1.2, 1, 1), w.M, c - 0.6, 0.0, 34.9, "SOUTH")
skin(w.mb, 0, w.L, Z_ADECK, Z_PANEL, holes, D, CONC, top_cap=CONC, end_caps=(True, True))
finish(w, "SOUTH")
COUNT["CrownPanel"] = len(holes)

# 2. cooling-tower fan shrouds (round, one per cell)
mb = MB(lambda u, v, z: gmap(u, v, z))
for (a, b) in ((53.6, 59.0), (65.5, 71.0), (77.8, 83.4)):
    uc, vc = (a + b) / 2, -239.9
    mb.cyl(uc, vc, 2.15, 39.75, 40.80, "MAT_MetalPanel", seg=16)
    mb.cyl(uc, vc, 1.95, 40.30, 40.30, "MAT_Void", seg=16, caps=True)
emit("FAC_Roof_FanShrouds", mb, Matrix.Identity(4), "ROOFS", nocollide=True)

# 3. solar panels: dark modules tilted south on the four PV rows
mat("MAT_SolarPanel", (0.06, 0.08, 0.13), 0.25, 0.3)
mb = MB(lambda u, v, z: gmap(u, v, z))
for (a, b) in ((-248.3, -249.8), (-251.3, -253.3), (-254.8, -256.9), (-258.3, -259.8)):   # massing.py PV_ROWS (lidar)
    mb.face([(73.8, a + 0.05, 39.60), (82.7, a + 0.05, 39.60), (82.7, b - 0.05, 39.25), (73.8, b - 0.05, 39.25)],
            (0, -0.3, 1), "MAT_SolarPanel")
emit("FAC_Roof_PV", mb, Matrix.Identity(4), "ROOFS", nocollide=True)

# 4. a thin projecting coping on the 33.05 parapet lines of the long faces
for nm, rect, side, g0, g1 in (("NorthW", (-5.1, 34.7, -251.6, -242.4), "N", -5.1, 1.8),
                               ("AnnexN", (44.3, 86.6, -243.0, -234.0), "N", 44.3, 86.6),
                               ("WestWingS", WW, "S", -17.2, 1.8), ("EastS", EB, "S", 95.5, 104.9)):
    w = Wall("Coping" + nm, rect, side)
    ua, ub = w.urange(g0, g1)
    w.trim.box(ua, ub, -0.05, 0.10, Z_PARA - 0.12, Z_PARA + 0.03, CONC, "FTDLR")
    emit(f"FAC_Coping_{nm}", w.trim, w.M, "ROOFS", nocollide=True)

# ------------------------------------------------------------------ box UVs (1 unit = 1 m) on every mesh without them
from fac_kit import world_box_uv  # noqa: E402
NUV = 0
for c in [bpy.data.collections[PFX + "MASSING"]] + list(COLLS.values()):
    for o in c.objects:
        if o.type == "MESH" and not o.data.uv_layers:
            world_box_uv(o)
            NUV += 1
print("UV added to", NUV, "meshes")

# ------------------------------------------------------------------ report + save
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for c in [bpy.data.collections[PFX + "MASSING"]] + list(COLLS.values()):
    n = 0
    for o in c.objects:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            n += sum(len(p.vertices) - 2 for p in e.data.polygons)
    per[c.name] = (len(c.objects), n)
    tot += n
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("WINDOWS", COUNT)
bpy.ops.wm.save_mainfile()
