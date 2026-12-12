"""Alumni Hall, University of Pittsburgh (former Pittsburgh Masonic Temple, 4227 Fifth Ave; Benno Janssen /
Janssen & Abbott, 1914-1915) PASS 2: facades + roofs. Not CMU (cmu:false); NOT the CMU hero `alumni_hall`.
Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/pitt_alumni_hall.blend \
        --python blender/reference/pitt_alumni_hall/src/facades.py

1. re-runs massing.py in-process (no save, no verify) with
   - M_Base and M_Order inset WT = 0.3 m on all four sides, so the skins built here (w 0..WT) restore the measured
     wall lines exactly and every opening is a real 0.3 m reveal;
   - a 2.8 m wide, 1.6 m deep notch in M_Base for the Fifth Ave portal (the deep vestibule of the main door);
   - the gable prism shortened by REC = 0.9 m at both ends, so the pediment tympana sit back behind the raking
     cornices built here (the horizontal cornice still reaches the measured eave line under each pediment);
2. rebuilds PITT_ALUMNI_HALL_FACADE_{SE,SW,NE,NW}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _ROOF_DETAIL and SIGN_1;
3. box UVs (1 unit = 1 m), saves.

Plan frame G from massing.py (TH 43.5 deg; u along Fifth Ave toward Tennyson, v toward the rear lot). Each wall has a
local frame: s along the wall (SE / NW from the Lytton end, SW / NE from the Fifth Ave end), w outward from the inset
massing plane (w = WT is the measured wall line), z up.

Imagery (reference only, nothing saved or traced): Google Street View Oct 2024 (Fifth Ave head-on at the main stair,
Fifth x Lytton corner looking N), Sep 2022 (Lytton Ave head-on, Tennyson Ave twice), Nov 2020 (rear lot at the annex
door), the Dec 2018 user photosphere on the Fifth Ave entrance steps, and Google 3D (rear, from the NW).
Heights are scaled from those views between the lidar anchors (base top 20.6, cornice 40.6-42.65, landings 9.6-9.7).
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/pitt_alumni_hall/src"
PARENT = "PITT_ALUMNI_HALL"
WT = 0.30                         # skin depth = reveal depth
REC = 1.50                        # pediment tympanum set back to the frieze plane (u -501.54 / -442.41)
D_PORTAL = 1.60                   # Fifth Ave vestibule depth behind the measured base line (2018 photosphere)
DOOR_HW = 1.40                    # half width of the Fifth Ave portal opening

# ---------------------------------------------------------------- fresh massing (inset, notched, recessed gables)
_ms = (SRC / "massing.py").read_text(encoding="utf-8")


def _sub(old, new):
    global _ms
    assert old in _ms, f"massing.py changed, update facades.py: {old!r}"
    _ms = _ms.replace(old, new)


_sub("B_SW, B_NE, B_SE, B_NW = -502.25, -441.85, 518.85, 554.85",
     f"B_SW, B_NE, B_SE, B_NW = {-502.25 + WT:.2f}, {-441.85 - WT:.2f}, {518.85 + WT:.2f}, {554.85 - WT:.2f}")
_sub("U_SW, U_NE, U_SE, U_NW = -501.05, -442.90, 519.95, 553.75",
     f"U_SW, U_NE, U_SE, U_NW = {-501.05 + WT:.2f}, {-442.90 - WT:.2f}, {519.95 + WT:.2f}, {553.75 - WT:.2f}")
# order bay 6 of 11 on Fifth (pilaster pitch below): the portal centre, u -471.97 (the landscape stair is on -472.08)
PW = 1.90                                         # pilaster width (Street View: ~0.37 of the bay pitch)
L_OSE = -442.90 - -501.05                         # 58.15 order face length along Fifth / the rear
L_OEND = 553.75 - 519.95                          # 33.80 along the gable ends
P_SE, P_END = (L_OSE - PW) / 11, (L_OEND - PW) / 7  # 12 pilasters on Fifth and the rear, 8 on each end
DC_U = -501.05 + PW / 2 + 5.5 * P_SE
_sub('add("M_Base", rectG(B_SW, B_NE, B_SE, B_NW), Z_BASE_TOP)',
     'add("M_Base", [(B_SW, B_SE), (%.3f, B_SE), (%.3f, %.3f), (%.3f, %.3f), (%.3f, B_SE), (B_NE, B_SE), (B_NE, B_NW), '
     '(B_SW, B_NW)], Z_BASE_TOP)' % (DC_U - DOOR_HW, DC_U - DOOR_HW, 518.85 + D_PORTAL, DC_U + DOOR_HW,
                                     518.85 + D_PORTAL, DC_U + DOOR_HW))
_sub("verts = [(*G(E_SW, v), z) for v, z in prof] + [(*G(E_NE, v), z) for v, z in prof]",
     f"verts = [(*G(E_SW + {REC}, v), z) for v, z in prof] + [(*G(E_NE - {REC}, v), z) for v, z in prof]")
_sub("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = math.radians(NS["TH"])
C_, S_ = math.cos(TH), math.sin(TH)
DEM = NS["dem"]
NX, X0, Y0, CELL, DZ = DEM["nx"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
E_SW, E_NE, E_SE, E_NW = NS["E_SW"], NS["E_NE"], NS["E_SE"], NS["E_NW"]
Z_CB, Z_CT = NS["Z_CORNICE_BOT"], NS["Z_CORNICE_TOP"]          # 40.6 / 42.65
V_RIDGE, Z_RIDGE = NS["V_RIDGE"], NS["Z_RIDGE"]
V_SSE, V_SNW, Z_SSE, Z_SNW = NS["V_SLOPE_SE"], NS["V_SLOPE_NW"], NS["Z_SLOPE_SE"], NS["Z_SLOPE_NW"]


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def grade(u, v):
    """bilinear lidar ground (the REF_terrain source) at plan point (u, v)"""
    x, y = W(u, v)
    fi, fj = (x - X0) / CELL, (y - Y0) / CELL
    i0, j0 = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i0, fj - j0
    z = lambda i, j: DZ[j * NX + i]
    return float(z(i0, j0) * (1 - a) * (1 - b) + z(i0 + 1, j0) * a * (1 - b) + z(i0, j0 + 1) * (1 - a) * b
                 + z(i0 + 1, j0 + 1) * a * b)


exec((SRC / "geom.py").read_text(encoding="utf-8"))      # Fr, MB, box, ext, ring, disc, beam, skin, H, P3 ...


# ---------------------------------------------------------------- materials (8 in all: the massing six + these two)
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


STONE, TILE, CU, WHITE, BRICK = "MAT_Limestone", "MAT_RoofTileRed", "MAT_CopperRoof", "MAT_WhiteMetal", "MAT_CreamBrick"
GLASS, BRONZE = "MAT_Glass", "MAT_DarkBronze"
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)      # dark sash glass (shared values)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                  # sash frames, spandrels, doors, grilles, lamps (shared)


# ---------------------------------------------------------------- collections
def coll_of(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.data.collections[PARENT].children.link(c)
    for o in list(c.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    return c


KEYS = ("FACADE_SE", "FACADE_SW", "FACADE_NE", "FACADE_NW", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "ROOF_DETAIL")
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in KEYS}
WD, TD, RD, RF = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["ROOF_DETAIL"], B["ROOFS"]

# ================================================================ levels (z, NAVD88 - 272 frame)
# base (smooth ashlar, Street View): plinth, ground-floor windows with a continuous head band, a rosette over each
# window, the projecting base cornice at the lidar top 20.6
PLINTH = 9.15
WIN_B = (11.10, 13.45)           # ground-floor windows, 1.4 m wide: sills ~1.45 m over the door landings, scaled
                                 # between the Lytton landing (9.67, lidar) and the base cornice (20.6) in SV Sep 2022
HEAD = (13.45, 13.75)            # head band, continuous (a sill course runs under the windows too)
ROS_Z, ROS_R = 16.00, 0.70       # carved rosettes (Lytton: one over every window)
BCOR = 19.85                     # base cornice bottom; top = massing 20.6
Z_BT = NS["Z_BASE_TOP"]
# order: pedestal zone with small windows, stylobate cap, Ionic pilasters, tall windows of three lights
PED_WIN = (21.30, 22.40)
STYL = (23.30, 23.70)
PIL_B, PIL_CAP = 23.70, (33.80, 35.00)
WIN_O = (24.60, 31.80)
LIGHTS = ((24.60, 26.85), (27.35, 29.40), (29.90, 31.80))   # three lights, bronze spandrels between
ANTH = (33.85, 34.55)            # anthemion band between the capitals
ARCH, FRIEZE = 36.60, 39.40      # architrave top, frieze top; bed moulding + dentils 39.4-40.6 under the crown
PP = 0.45                        # pilaster projection from the measured order line
SILL = {"SE": 9.55, "SW": 9.67, "NE": 9.60}   # Fifth: 4 risers over the terrace (8.86); Lytton / Tennyson: lidar landings


def side_frames(lines):
    """frames for the four faces of a rectangle given its measured lines (sw, ne, se, nw)"""
    sw, ne, se, nw = lines
    return {
        "SE": (Fr((sw, se + WT), (1.0, 0.0), (0.0, -1.0)), ne - sw, 0.0),
        "NW": (Fr((sw, nw - WT), (1.0, 0.0), (0.0, 1.0)), ne - sw, 0.0),
        "SW": (Fr((sw + WT, se), (0.0, 1.0), (-1.0, 0.0)), nw - se, WT),
        "NE": (Fr((ne - WT, se), (0.0, 1.0), (1.0, 0.0)), nw - se, WT),
    }


BASE_L = (-502.25, -441.85, 518.85, 554.85)
ORD_L = (-501.05, -442.90, 519.95, 553.75)
FB, FO = side_frames(BASE_L), side_frames(ORD_L)
OFF = {"SE": ORD_L[0] - BASE_L[0], "NW": ORD_L[0] - BASE_L[0], "SW": ORD_L[2] - BASE_L[2], "NE": ORD_L[2] - BASE_L[2]}
NPIL = {"SE": 12, "NW": 12, "SW": 8, "NE": 8}
PITCH = {"SE": P_SE, "NW": P_SE, "SW": P_END, "NE": P_END}
# windowed order bays (others are blind panels): Fifth 2-10, ends 2-6, rear 3-9 (Google 3D from the NW)
WINDOWED = {"SE": range(1, 10), "SW": range(1, 6), "NE": range(1, 6), "NW": range(2, 9)}
DOOR_BAY = {"SE": 5, "SW": 1, "NE": 1}           # Fifth: centre; Lytton / Tennyson: 2nd bay from Fifth


def pil(side):
    return [PW / 2 + k * PITCH[side] for k in range(NPIL[side])]


def bays(side):
    p = pil(side)
    return [(p[k] + p[k + 1]) / 2 for k in range(len(p) - 1)]


def gmin_along(fr, s0, s1, w=WT + 0.3):
    return min(grade(*fr.uv(s, w)) for s in np.linspace(s0, s1, 40))


# Tennyson (export pass, review defect 1): the old 9.60 landing lay under the 9.64-9.70 DEM. The door sill and the
# landing top are now the max DEM over the landing (half width TEN_HW, out to WT + 2.5) + 0.03.
TEN_HW = 3.40                    # stair half width: about 7 m between the flanking windows (SV Sep 2022)
_dc_ne = bays("NE")[DOOR_BAY["NE"]] + OFF["NE"]
SILL["NE"] = round(max(grade(*FB["NE"][0].uv(_dc_ne + t, w)) for t in np.linspace(-TEN_HW, TEN_HW, 15)
                       for w in np.linspace(WT, WT + 2.5, 11)) + 0.03, 3)


# ---------------------------------------------------------------- openings and ornament
def sash(fr, sc, wd, z0, z1, mbg, transom=True, mullion=True):
    a = wd / 2
    ext(mbg, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], 0.0, 0.03, GLASS)
    box(WD, fr, sc - a, sc - a + 0.08, 0.03, 0.1, z0, z1, BRONZE)
    box(WD, fr, sc + a - 0.08, sc + a, 0.03, 0.1, z0, z1, BRONZE)
    box(WD, fr, sc - a, sc + a, 0.03, 0.1, z0, z0 + 0.08, BRONZE)
    box(WD, fr, sc - a, sc + a, 0.03, 0.1, z1 - 0.08, z1, BRONZE)
    if mullion:
        box(WD, fr, sc - 0.035, sc + 0.035, 0.03, 0.09, z0, z1, BRONZE)
    if transom:
        zt = z0 + 0.62 * (z1 - z0)
        box(WD, fr, sc - a, sc + a, 0.03, 0.09, zt - 0.035, zt + 0.035, BRONZE)


def surround(fr, sc, wd, z0, z1, fw=0.2, proj=0.1, hood=True):
    """stone architrave round an opening, with a small cornice hood"""
    a = wd / 2
    box(TD, fr, sc - a - fw, sc - a, WT, WT + proj, z0 - 0.02, z1, STONE)
    box(TD, fr, sc + a, sc + a + fw, WT, WT + proj, z0 - 0.02, z1, STONE)
    box(TD, fr, sc - a - fw, sc + a + fw, WT, WT + proj, z1, z1 + fw, STONE)
    box(TD, fr, sc - a - fw, sc + a + fw, WT, WT + proj + 0.06, z0 - 0.16, z0, STONE)       # sill
    if hood:
        box(TD, fr, sc - a - fw - 0.12, sc + a + fw + 0.12, WT, WT + proj + 0.2, z1 + fw, z1 + fw + 0.22, STONE)


def rosette(fr, sc, zc, r, w0):
    disc(TD, fr, sc, zc, r, w0, w0 + 0.08, STONE, 12)
    ring(TD, fr, sc, r * 0.55, r * 0.8, zc, w0 + 0.08, w0 + 0.16, STONE, 8, 0.0, 2 * math.pi)
    disc(TD, fr, sc, zc, r * 0.3, w0 + 0.08, w0 + 0.2, STONE, 8)


def tall_window(fr, mb, bc, rear=False):
    """giant-order window: three lights (two on the rear) with bronze spandrels, stone architrave and sill"""
    wd = 1.5
    a = wd / 2
    lights = LIGHTS if not rear else ((25.30, 27.90), (29.00, 31.40))
    for z0, z1 in lights:
        sash(fr, bc, wd, z0, z1, mb)
    zz = [WIN_O[0]] + [z for l in lights for z in l] + [WIN_O[1]]
    for k in range(1, len(zz) - 1, 2):                       # spandrels (and the rear's plain head / sill panels)
        if zz[k + 1] - zz[k] > 0.05:
            box(WD, fr, bc - a, bc + a, 0.0, 0.06, zz[k], zz[k + 1], BRONZE)
    if rear:
        box(WD, fr, bc - a, bc + a, 0.0, 0.06, WIN_O[0], lights[0][0], BRONZE)
        box(WD, fr, bc - a, bc + a, 0.0, 0.06, lights[-1][1], WIN_O[1], BRONZE)
    surround(fr, bc, wd, *WIN_O, fw=0.22, proj=0.1)
    box(TD, fr, bc - 0.85, bc + 0.85, WT, WT + 0.07, WIN_O[0] - 0.75, WIN_O[0] - 0.2, STONE)     # apron panel


def blind_panel(fr, bc, half):
    """recessed blind bay at the ends of each front: a moulded frame on the wall"""
    z0, z1 = WIN_O[0] - 0.2, WIN_O[1] + 0.4
    for s0, s1, za, zb in ((bc - half, bc - half + 0.16, z0, z1), (bc + half - 0.16, bc + half, z0, z1),
                           (bc - half, bc + half, z0, z0 + 0.16), (bc - half, bc + half, z1 - 0.16, z1)):
        box(TD, fr, s0, s1, WT, WT + 0.08, za, zb, STONE)


def ionic(fr, sc, w_face, z0, z1, wd):
    """Ionic pilaster capital: necking, echinus band, volute block with abacus"""
    box(TD, fr, sc - wd / 2 - 0.05, sc + wd / 2 + 0.05, w_face, w_face + 0.06, z0, z0 + 0.2, STONE)
    box(TD, fr, sc - wd / 2 - 0.1, sc + wd / 2 + 0.1, w_face, w_face + 0.12, z0 + 0.2, z0 + 0.55, STONE)
    for sg in (-1, 1):                                                    # volutes
        disc(TD, fr, sc + sg * (wd / 2 - 0.05), z0 + 0.62, 0.3, w_face, w_face + 0.16, STONE, 10)
    box(TD, fr, sc - wd / 2 - 0.28, sc + wd / 2 + 0.28, w_face, w_face + 0.14, z0 + 0.92, z1, STONE)   # abacus


def lamp(fr, s_, w_, z0, ht=2.3):
    """iron lantern stand on the stair cheek blocks (2018 photosphere): plinth, three-legged frame, caged globe"""
    box(TD, fr, s_ - 0.32, s_ + 0.32, w_ - 0.32, w_ + 0.32, z0, z0 + 0.22, BRONZE)
    for a in (0.0, 2.1, 4.2):
        p0 = fr.P(s_ + 0.26 * math.cos(a), w_ + 0.26 * math.sin(a), z0 + 0.22)
        p1 = fr.P(s_ + 0.14 * math.cos(a), w_ + 0.14 * math.sin(a), z0 + ht - 0.7)
        beam(TD, p0, p1, 0.06, 0.06, BRONZE)
    box(TD, fr, s_ - 0.2, s_ + 0.2, w_ - 0.2, w_ + 0.2, z0 + 0.9, z0 + 0.96, BRONZE)
    box(TD, fr, s_ - 0.24, s_ + 0.24, w_ - 0.24, w_ + 0.24, z0 + ht - 0.72, z0 + ht - 0.64, BRONZE)
    gl = Fr(fr.uv(s_, w_), fr.d, fr.n)
    disc(TD, gl, 0.0, z0 + ht - 0.32, 0.34, -0.3, 0.3, WHITE, 10)
    box(TD, fr, s_ - 0.1, s_ + 0.1, w_ - 0.1, w_ + 0.1, z0 + ht - 0.02, z0 + ht + 0.14, BRONZE)


# ================================================================ the four elevations
door_at = {}
for side in ("SE", "SW", "NE", "NW"):
    mb = B[f"FACADE_{side}"]
    frb, Lb, s0b = FB[side]
    fro, Lo, s0o = FO[side]
    ext_end = side in ("SE", "NW")                 # long faces wrap the corners
    off = OFF[side]
    g_face = gmin_along(frb, 0.0, Lb)
    BC = bays(side)
    P = pil(side)
    win_bays = WINDOWED[side]
    dbay = DOOR_BAY.get(side)
    rear = side == "NW"

    # ------------------------------------------------------------ base storey
    holes = []
    base_bays = range(len(BC)) if not rear else (0, len(BC) - 1)   # the rear annex covers the middle of the base
    for k in base_bays:
        bc = BC[k] + off
        if k == dbay:
            continue
        holes.append(H(bc - 0.7, bc + 0.7, *WIN_B))
        sash(frb, bc, 1.4, *WIN_B, mb)
        surround(frb, bc, 1.4, *WIN_B, fw=0.18, proj=0.08, hood=False)
        if not rear:
            rosette(frb, bc, ROS_Z, ROS_R, WT)
        else:                                       # the rear corners carry a second small window over the annex
            holes.append(H(bc - 0.6, bc + 0.6, 15.7, 17.3))
            sash(frb, bc, 1.2, 15.7, 17.3, mb, transom=False)
            surround(frb, bc, 1.2, 15.7, 17.3, fw=0.15, proj=0.06, hood=False)
    if dbay is not None:
        dc = BC[dbay] + off
        sill = SILL[side]
        if side == "SE":
            # Fifth Ave portal: the opening runs through the 1.6 m notch cut in M_Base; lintel block over it
            zt = 16.80
            holes.append(H(dc - DOOR_HW, dc + DOOR_HW, sill - 0.6, zt))
            box(mb, frb, dc - DOOR_HW, dc + DOOR_HW, WT - D_PORTAL - 0.02, WT, zt, Z_BT, STONE)          # lintel fill
            box(mb, frb, dc - DOOR_HW, dc + DOOR_HW, WT - D_PORTAL - 0.02, WT, g_face - 1.0, sill, STONE)  # floor
            wb = WT - D_PORTAL                                          # vestibule back wall (w)
            # inner door (2018 photosphere): wood frame, glazed single door + sidelights, stone panel, grille window
            box(mb, frb, dc - 1.05, dc + 1.05, wb, wb + 0.12, sill, sill + 3.3, BRONZE)
            box(mb, frb, dc - 0.55, dc + 0.55, wb + 0.12, wb + 0.14, sill + 0.15, sill + 2.75, GLASS)
            box(WD, frb, dc - 0.06, dc + 0.06, wb + 0.12, wb + 0.18, sill + 0.15, sill + 2.75, BRONZE)
            box(mb, frb, dc - 0.85, dc + 0.85, wb, wb + 0.05, sill + 4.2, sill + 5.9, GLASS)            # grille light
            for k in range(7):
                t = dc - 0.85 + k * 1.7 / 6
                box(WD, frb, t - 0.025, t + 0.025, wb + 0.05, wb + 0.1, sill + 4.2, sill + 5.9, BRONZE)
            for k in range(6):
                zz_ = sill + 4.2 + k * 1.7 / 5
                box(WD, frb, dc - 0.85, dc + 0.85, wb + 0.05, wb + 0.1, zz_ - 0.025, zz_ + 0.025, BRONZE)
            box(TD, frb, dc - 0.95, dc + 0.95, wb, wb + 0.1, sill + 4.1, sill + 4.2, STONE)
            # the tall outer leaves stand open, folded flat against the vestibule sides
            for sg in (-1, 1):
                box(mb, frb, *sorted((dc + sg * DOOR_HW, dc + sg * (DOOR_HW - 0.1))), wb + 0.15, wb + 1.4,
                    sill, zt - 0.3, BRONZE)
            # pendant lantern
            box(TD, frb, dc - 0.02, dc + 0.02, wb + 0.75, wb + 0.79, sill + 4.3, zt, BRONZE)
            box(TD, frb, dc - 0.18, dc + 0.18, wb + 0.59, wb + 0.95, sill + 3.6, sill + 4.3, WHITE)
            # portal: wide eared architrave, frieze, cornice on two consoles (2018 photosphere / SV Oct 2024)
            fa = 0.75
            box(mb, frb, dc - DOOR_HW - fa, dc - DOOR_HW, WT - 0.02, WT + 0.35, sill, zt + fa, STONE)
            box(mb, frb, dc + DOOR_HW, dc + DOOR_HW + fa, WT - 0.02, WT + 0.35, sill, zt + fa, STONE)
            box(mb, frb, dc - DOOR_HW, dc + DOOR_HW, WT - 0.02, WT + 0.35, zt, zt + fa, STONE)
            for sg in (-1, 1):                                        # inner fillet of the architrave
                box(TD, frb, *sorted((dc + sg * DOOR_HW, dc + sg * (DOOR_HW + 0.18))), WT + 0.35, WT + 0.45,
                    sill, zt + 0.18, STONE)
                box(TD, frb, *sorted((dc + sg * (DOOR_HW + fa), dc + sg * (DOOR_HW + fa + 0.25))), WT, WT + 0.55,
                    zt + 0.1, zt + fa + 0.6, STONE)                     # consoles
            box(TD, frb, dc - DOOR_HW - 0.18, dc + DOOR_HW + 0.18, WT + 0.35, WT + 0.45, zt + 0.08, zt + 0.18, STONE)
            box(mb, frb, dc - DOOR_HW - fa - 0.1, dc + DOOR_HW + fa + 0.1, WT - 0.02, WT + 0.4, zt + fa,
                zt + fa + 0.6, STONE)                                   # frieze
            box(mb, frb, dc - DOOR_HW - fa - 0.4, dc + DOOR_HW + fa + 0.4, WT - 0.02, WT + 0.8, zt + fa + 0.6,
                zt + fa + 1.15, STONE)                                  # cornice
            box(TD, frb, dc - DOOR_HW - fa - 0.3, dc + DOOR_HW + fa + 0.3, WT, WT + 0.7, zt + fa + 0.48,
                zt + fa + 0.6, STONE)                                   # bed moulding
            # address plaque right of the portal (photosphere): bronze, raised letters
            sb = MB()
            box(sb, frb, dc + 2.5, dc + 3.6, WT, WT + 0.04, 12.35, 12.85, BRONZE)
            sb.mesh("SIGN_1", COLLS["TRIM_DETAIL"], {"text": "4227\nFIFTH AVE", "cm_collide": 0})
            door_at[side] = (dc, sill, frb)
        else:
            # Lytton / Tennyson doors: 2.0 m opening, grille transom, wood double door, eared surround, cornice
            zt, ztr = sill + 5.80, sill + 3.30          # SV: transom top ~15.5, cornice top ~16.7
            holes.append(H(dc - 1.0, dc + 1.0, sill - 0.5, zt))
            box(mb, frb, dc - 1.0, dc + 1.0, -0.4, WT, sill - 0.5, sill, STONE)                   # threshold
            for s0_, s1_ in ((dc - 1.0, dc - 0.01), (dc + 0.01, dc + 1.0)):
                box(mb, frb, s0_, s1_, -0.02, 0.04, sill, ztr, BRONZE)
                box(WD, frb, s0_ + 0.18, s1_ - 0.18, 0.04, 0.08, sill + 0.25, sill + 1.0, BRONZE)
                box(WD, frb, s0_ + 0.18, s1_ - 0.18, 0.04, 0.08, sill + 1.25, ztr - 0.3, BRONZE)
            box(mb, frb, dc - 1.0, dc + 1.0, -0.02, 0.06, ztr, ztr + 0.15, BRONZE)                 # transom bar
            box(mb, frb, dc - 1.0, dc + 1.0, -0.02, 0.0, ztr + 0.15, zt, GLASS)
            for k in range(6):
                t = dc - 1.0 + k * 2.0 / 5
                box(WD, frb, t - 0.025, t + 0.025, 0.0, 0.06, ztr + 0.15, zt, BRONZE)
            for k in range(4):
                zz_ = ztr + 0.15 + k * (zt - ztr - 0.15) / 3
                box(WD, frb, dc - 1.0, dc + 1.0, 0.0, 0.06, zz_ - 0.025, zz_ + 0.025, BRONZE)
            surround(frb, dc, 2.0, sill, zt, fw=0.35, proj=0.15, hood=False)
            box(TD, frb, dc - 1.4, dc + 1.4, WT, WT + 0.12, zt + 0.35, zt + 0.85, STONE)            # frieze
            box(TD, frb, dc - 1.65, dc + 1.65, WT, WT + 0.5, zt + 0.85, zt + 1.25, STONE)           # cornice
            for sg in (-1, 1):
                box(TD, frb, dc + sg * 1.45 - 0.12, dc + sg * 1.45 + 0.12, WT, WT + 0.4, zt, zt + 0.85, STONE)
                if side == "NE":           # Tennyson has globe posts on the stair cheeks instead (review defect 4)
                    continue
                box(TD, frb, dc + sg * 1.5 - 0.08, dc + sg * 1.5 + 0.08, WT, WT + 0.3, sill + 2.3, sill + 2.75, BRONZE)
                box(TD, frb, dc + sg * 1.5 - 0.14, dc + sg * 1.5 + 0.14, WT + 0.2, WT + 0.48, sill + 2.0, sill + 2.45,
                    WHITE)                                              # wall lanterns
            door_at[side] = (dc, sill, frb)
    z_lo = g_face - 1.0
    skin(frb, [(s0b, z_lo), (Lb - s0b, z_lo), (Lb - s0b, Z_BT), (s0b, Z_BT)], holes, WT, STONE, mb)

    def run(fr, L, z0, z1, w1, mbx=mb, gaps=(), m=STONE):
        a = -(w1 - WT) if ext_end else 0.0
        b = L + ((w1 - WT) if ext_end else 0.0)
        for g0, g1 in sorted(gaps):
            box(mbx, fr, a, g0, WT - 0.02, w1, z0, z1, m)
            a = g1
        box(mbx, fr, a, b, WT - 0.02, w1, z0, z1, m)

    dgap = ()
    if side in door_at:
        dc = door_at[side][0]
        dgap = ((dc - DOOR_HW - 0.8, dc + DOOR_HW + 0.8),) if side == "SE" else ((dc - 1.38, dc + 1.38),)
    if not rear:
        run(frb, Lb, z_lo, PLINTH, WT + 0.1, gaps=dgap)                    # plinth
        run(frb, Lb, PLINTH, PLINTH + 0.2, WT + 0.16, gaps=dgap)           # base moulding
        run(frb, Lb, *HEAD, WT + 0.1, gaps=dgap)
        run(frb, Lb, WIN_B[0] - 0.18, WIN_B[0] - 0.02, WT + 0.08, gaps=dgap)   # sill course
    else:
        for s_a, s_b in ((0.0, NS["ANX_W"][0] - BASE_L[0]), (NS["ANX_E"][1] - BASE_L[0], Lb)):
            ext_a = -0.1 if s_a == 0.0 else 0.0
            ext_b = 0.1 if s_b == Lb else 0.0
            box(mb, frb, s_a + ext_a, s_b + ext_b, WT - 0.02, WT + 0.1, z_lo, PLINTH, STONE)
            box(mb, frb, s_a + ext_a, s_b + ext_b, WT - 0.02, WT + 0.1, *HEAD, STONE)
    run(frb, Lb, BCOR, BCOR + 0.3, WT + 0.35)                             # base cornice: bed
    run(frb, Lb, BCOR + 0.3, Z_BT, WT + 0.75)                             # crown (lidar: z 20-21 out ~0.8 m)

    # ------------------------------------------------------------ giant order
    holes = []
    for k, bc in enumerate(BC):
        if k in win_bays:
            holes.append(H(bc - 0.75, bc + 0.75, *WIN_O))
            tall_window(fro, mb, bc, rear=rear)
            holes.append(H(bc - 0.5, bc + 0.5, *PED_WIN))
            sash(fro, bc, 1.0, *PED_WIN, mb, transom=False)
            surround(fro, bc, 1.0, *PED_WIN, fw=0.14, proj=0.06, hood=False)
        else:
            blind_panel(fro, bc, (PITCH[side] - PW) / 2 - 0.35)
        # frieze panel with rosette over every bay
        box(TD, fro, bc - 0.85, bc + 0.85, WT + PP, WT + PP + 0.06, ARCH + 0.55, FRIEZE - 0.55, STONE)
        rosette(fro, bc, (ARCH + FRIEZE) / 2, 0.55, WT + PP + 0.06)
        # anthemion band between the capitals
        box(TD, fro, bc - (PITCH[side] - PW) / 2, bc + (PITCH[side] - PW) / 2, WT, WT + 0.12, *ANTH, STONE)
    skin(fro, [(s0o, Z_BT - 0.3), (Lo - s0o, Z_BT - 0.3), (Lo - s0o, Z_CB), (s0o, Z_CB)], holes, WT, STONE, mb)
    # pilasters: pedestal, base, shaft, Ionic capital; the long faces' corner pilasters wrap the corner
    for k, pc in enumerate(P):
        a, b = pc - PW / 2, pc + PW / 2
        if ext_end and k == 0:
            a -= PP
        if ext_end and k == len(P) - 1:
            b += PP
        box(mb, fro, a, b, WT - 0.02, WT + PP + 0.1, Z_BT, STYL[0], STONE)             # pedestal
        box(mb, fro, a, b, WT - 0.02, WT + PP, PIL_B + 0.35, PIL_CAP[0], STONE)          # shaft
        box(TD, fro, a - 0.08, b + 0.08, WT, WT + PP + 0.12, PIL_B, PIL_B + 0.35, STONE)  # attic base
        ionic(fro, pc, WT + PP, *PIL_CAP, PW)
    run(fro, Lo, *STYL, WT + PP + 0.18)                                                   # stylobate cap
    run(fro, Lo, PIL_CAP[1], ARCH, WT + PP + 0.05)                                        # architrave
    run(fro, Lo, PIL_CAP[1] + 0.55, PIL_CAP[1] + 0.7, WT + PP + 0.12, mbx=TD)            # architrave fascia
    run(fro, Lo, ARCH, FRIEZE, WT + PP)                                                   # frieze
    run(fro, Lo, FRIEZE, FRIEZE + 0.35, WT + PP + 0.35)                                   # bed moulding
    run(fro, Lo, FRIEZE + 0.35, Z_CB, WT + PP + 0.55)                                     # dentil course backing
    # dentils and modillions under the crown slab (crown soffit 40.6 reaches the eave line, 1.85 m out)
    n_d = int((Lo + 2 * PP) / 0.36)
    for k in range(n_d):
        s_ = -PP + 0.06 + k * 0.36 if ext_end else 0.12 + k * 0.36
        if s_ + 0.2 > Lo + (PP if ext_end else 0):
            break
        box(TD, fro, s_, s_ + 0.2, WT + PP + 0.55, WT + PP + 0.75, FRIEZE + 0.4, Z_CB - 0.02, STONE)
    n_m = int((Lo + 2 * PP) / 0.9)
    for k in range(n_m):
        s_ = -PP + 0.3 + k * 0.9 if ext_end else 0.4 + k * 0.9
        if s_ + 0.24 > Lo + (PP if ext_end else 0):
            break
        box(TD, fro, s_, s_ + 0.24, WT + PP + 0.75, WT + 1.75, Z_CB - 0.22, Z_CB, STONE)
    print(f"{side}: base L {Lb:.2f} order L {Lo:.2f} pitch {PITCH[side]:.3f} bays {len(BC)} "
          f"windowed {list(win_bays)} grade min {g_face:.2f} door {door_at.get(side, (None,))[0]}")


# ================================================================ entrance approaches
# --- Fifth Ave: 4 risers from the terrace walk (DEM 8.86; the landscape layer owns the 10-riser flight from the
# sidewalk and the walk up to the face) to a 1.4 m platform; cheek blocks carrying the two lantern stands
dc, sill, fse = door_at["SE"]
SE_ = B["FACADE_SE"]
G_TER = min(grade(*fse.uv(dc + t, WT + 2.6)) for t in (-3.5, -1.5, 0.0, 1.5, 3.5))
N_R = 4
RISE = (sill - G_TER) / N_R
TREAD, PLAT, HWST = 0.35, 1.40, 3.20
for k in range(N_R):
    box(SE_, fse, dc - HWST, dc + HWST, WT - 0.02, WT + PLAT + k * TREAD, G_TER - 0.4, sill - k * RISE, STONE)
W_FOOT = WT + PLAT + (N_R - 1) * TREAD
for sg in (-1, 1):
    a, b = sorted((dc + sg * HWST, dc + sg * (HWST + 1.1)))
    box(SE_, fse, a, b, WT - 0.02, W_FOOT, G_TER - 0.4, sill + 0.35, STONE)
    box(TD, fse, a - 0.05, b + 0.05, WT, W_FOOT + 0.05, sill + 0.35, sill + 0.45, STONE)
    lamp(fse, dc + sg * (HWST + 0.55), W_FOOT - 0.6, sill + 0.45)
# centre handrail on the steps (photosphere: a pair of iron rails down the middle)
for ds in (-0.08, 0.08):
    beam(TD, fse.P(dc + ds, WT + PLAT - 0.1, sill + 0.9), fse.P(dc + ds, W_FOOT - 0.1, G_TER + RISE + 0.9),
         0.05, 0.05, BRONZE)
    for w_, zt in ((WT + PLAT - 0.1, sill), (W_FOOT - 0.1, G_TER + RISE)):
        box(TD, fse, dc + ds - 0.025, dc + ds + 0.025, w_ - 0.025, w_ + 0.025, zt, zt + 0.9, BRONZE)


def side_landing(side, half, depth, n_r, wall_h=0.3, tread=0.3):
    """landing at the side door (lidar plateau) and a perpendicular stair down to the sidewalk between two
    cheek walls; iron handrails on the cheek walls"""
    dc, sill, fr = door_at[side]
    mb = B[f"FACADE_{side}"]
    g_foot = min(grade(*fr.uv(dc + t, WT + depth + (n_r - 1) * tread + 0.3)) for t in (-half + 0.5, 0.0, half - 0.5))
    rise = (sill - g_foot) / n_r
    gl = min(grade(*fr.uv(dc + t, WT + w)) for t in (-half, 0, half) for w in (0.3, depth))
    box(mb, fr, dc - half, dc + half, WT - 0.02, WT + depth, gl - 0.5, sill, STONE)               # landing
    for k in range(1, n_r):
        box(mb, fr, dc - half + 0.3, dc + half - 0.3, WT + depth - 0.02, WT + depth + k * tread, g_foot - 0.4,
            sill - k * rise, STONE)
    w_end = WT + depth + (n_r - 1) * tread
    for sg in (-1, 1):
        s_a, s_b = sorted((dc + sg * half, dc + sg * (half - 0.3)))
        # cheek wall: flat over the landing, sloping down the stair (convex pieces in (w, z) extruded along s)
        frc = Fr(fr.uv(s_a, 0.0), fr.n, fr.d)                     # s' = w, w' = s - s_a
        ext(mb, frc, [(WT - 0.02, gl - 0.5), (WT + depth, gl - 0.5), (WT + depth, sill + wall_h),
                      (WT - 0.02, sill + wall_h)], 0.0, s_b - s_a, STONE)
        ext(mb, frc, [(WT + depth, gl - 0.5), (w_end + 0.3, g_foot - 0.4), (w_end + 0.3, g_foot + 0.2),
                      (WT + depth, sill + wall_h)], 0.0, s_b - s_a, STONE)
        s_r = dc + sg * (half - 0.15)
        beam(TD, fr.P(s_r, WT + 0.2, sill + wall_h + 0.75), fr.P(s_r, WT + depth, sill + wall_h + 0.75), 0.05, 0.05,
             BRONZE)
        beam(TD, fr.P(s_r, WT + depth, sill + wall_h + 0.75), fr.P(s_r, w_end + 0.15, g_foot + 0.2 + 0.85), 0.05,
             0.05, BRONZE)
        for w_, zt in ((WT + 0.2, sill + wall_h), (WT + depth, sill + wall_h), (w_end + 0.15, g_foot + 0.2)):
            box(TD, fr, s_r - 0.025, s_r + 0.025, w_ - 0.025, w_ + 0.025, zt, zt + 0.85, BRONZE)
    return dict(g_foot=round(g_foot, 2), rise=round(rise, 3), landing_grade=round(gl, 2),
                foot_w=round(w_end + 0.3 - WT, 2))


def globe_post(u, v, z0, z_top, base=0.3):
    """iron lamp post with a white globe (cm_collide 0: TRIM_DETAIL)"""
    f = Fr((u, v), (1.0, 0.0), (0.0, 1.0))
    box(TD, f, -base / 2, base / 2, -base / 2, base / 2, z0, z0 + 0.35, BRONZE)
    box(TD, f, -0.06, 0.06, -0.06, 0.06, z0 + 0.35, z_top - 0.55, BRONZE)
    box(TD, f, -0.12, 0.12, -0.12, 0.12, z_top - 0.62, z_top - 0.52, BRONZE)
    disc(TD, f, 0.0, z_top - 0.27, 0.25, -0.22, 0.22, WHITE, 10)
    box(TD, f, -0.05, 0.05, -0.05, 0.05, z_top - 0.03, z_top, BRONZE)


# Lytton: lidar plateau 9.55-9.72 over u -505.0..-502.5, v 524.2..531.2, cheek walls 10.2-10.3 (0.55-0.6 m over the
# landing; export pass, review defect 5) sloping out to the stair foot
LYT = side_landing("SW", half=3.5, depth=2.6, n_r=10, wall_h=0.55)
# the two lamp standards at the Lytton stair foot: isolated lidar returns 11.7-11.9 (review defect 5)
for _v in (523.8, 531.2):
    globe_post(-507.8, _v, grade(-507.8, _v) - 0.1, 11.8, base=0.4)


def tennyson_stair(half=TEN_HW, n_r=9, mid_at=4, u_foot=-434.5, wall_h=0.45):
    """Tennyson (export pass, review defects 1 and 4): landing at SILL['NE'], two flights (mid_at risers, a 1.2 m
    mid-landing, the rest) down to the sidewalk at u_foot. Each tread edge is pushed out until the max DEM across the
    stair width + 0.02 is under the next tread, so every tread top stays over the terrain. Plain boxes, cheek walls."""
    dc, sill, fr = door_at["NE"]
    mb = B["FACADE_NE"]
    ts = np.linspace(-half + 0.3, half - 0.3, 13)

    def gmax(w):
        return max(grade(*fr.uv(dc + t, w)) for t in ts)

    w_foot = u_foot - fr.o[0]                       # NE frame: w = u - (ne - WT)
    g_foot = grade(*fr.uv(dc, w_foot))
    rise = (sill - g_foot) / n_r
    zs = [sill - k * rise for k in range(n_r)]      # z_0 landing .. z_{n-1} last tread; the ground after
    edges, w = [], WT
    for k in range(n_r):
        min_len = 1.5 if k == 0 else 1.2 if k == mid_at else 0.30
        w_e = w + min_len
        if k < n_r - 1:
            while gmax(w_e) + 0.02 > zs[k + 1] and w_e < w_foot + 2.0:
                w_e += 0.05
        else:
            w_e = max(w_e, w_foot)
        edges.append(w_e)
        w = w_e
    g_bot = min(grade(*fr.uv(dc + t, w_)) for t in (-half, 0.0, half) for w_ in np.linspace(WT, edges[-1] + 0.3, 12)) - 0.5
    prof = []
    w_prev = WT - 0.02
    for k in range(n_r):
        a, b_ = (dc - half, dc + half) if k == 0 else (dc - half + 0.3, dc + half - 0.3)
        box(mb, fr, a, b_, w_prev if k else WT - 0.02, edges[k], g_bot, zs[k], STONE)
        lo = min(grade(*fr.uv(dc + t, w_)) for t in ts for w_ in np.linspace(w_prev if k else WT, edges[k], 4))
        hi = max(grade(*fr.uv(dc + t, w_)) for t in ts for w_ in np.linspace(w_prev if k else WT, edges[k], 4))
        prof.append((round(edges[k], 2), round(zs[k], 3), round(zs[k] - hi, 3), round(zs[k] - lo, 3)))
        w_prev = edges[k] - 0.02
    # cheek walls (s' = w, w' = s - s_a): flat on the landing, a nosing-line slope per flight, the mid-landing between
    e = edges
    tops = [(WT - 0.02, sill + wall_h), (e[0], sill + wall_h), (e[mid_at - 1], zs[mid_at - 1] + wall_h),
            (e[mid_at], zs[mid_at] + wall_h), (e[-1] + 0.3, zs[-1] + 0.5 * wall_h)]
    for sg in (-1, 1):
        s_a, s_b = sorted((dc + sg * half, dc + sg * (half - 0.3)))
        frc = Fr(fr.uv(s_a, 0.0), fr.n, fr.d)
        for (wa, za), (wb, zb) in zip(tops[:-1], tops[1:]):
            ext(mb, frc, [(wa, g_bot), (wb, g_bot), (wb, zb), (wa, za)], 0.0, s_b - s_a, STONE)
        s_r = dc + sg * (half - 0.15)
        for (wa, za), (wb, zb) in zip(tops[:-1], tops[1:]):          # iron rail on the cheek top
            beam(TD, fr.P(s_r, wa + 0.1, za + 0.75), fr.P(s_r, wb - 0.1, zb + 0.75), 0.05, 0.05, BRONZE)
        for wa, za in tops[1:-1] + [(tops[-1][0] - 0.15, tops[-1][1])]:
            box(TD, fr, s_r - 0.025, s_r + 0.025, wa - 0.025, wa + 0.025, za, za + 0.75, BRONZE)
    # globe posts: one on the Fifth-side cheek by the door, one on the NW cheek at the head of the stair (SV Sep 2022)
    globe_post(*fr.uv(dc - half + 0.15, WT + 0.45), sill + wall_h, sill + wall_h + 3.0)
    globe_post(*fr.uv(dc + half - 0.15, e[0] - 0.2), sill + wall_h, sill + wall_h + 3.0)
    return dict(sill=round(sill, 3), rise=round(rise, 3), g_foot=round(g_foot, 2), foot_u=round(fr.o[0] + e[-1], 2),
                treads_edge_z_overDEMmin_overDEMmax=prof)


TEN = tennyson_stair()

# ================================================================ rear annex: dock, doors, windows, copings
fan = Fr((NS["ANX_M"][0], NS["ANX_M"][3]), (1.0, 0.0), (0.0, 1.0))       # middle block back face, s = u - u0
NW_ = B["FACADE_NW"]
Z_DOCK = 10.10                     # lidar: platform points 10.1-10.4 at v 563-566
ac = (NS["ANX_M"][1] - NS["ANX_M"][0]) / 2                               # door centre (Street View Nov 2020)
# Export pass (review defect 2, re-checked on the Nov 2020 pano at headings 105 / 136 / 175): the dock face is solid in
# front of the wood door; the stair drops straight out of the dock just SW of the wood door, between it and the SW white
# door (centre rail, rails both sides); the dock ends ~1.4 m NE of the NE white door, where a narrow ramp with an iron
# rail runs down along the wall toward the NE, past the E block corner. The dock front edge is open (loading dock);
# short rails stand on the dock beside the stair head (both kept as thin collidable boxes in FACADE_NW).
DOCK_A, DOCK_B, DOCK_D = ac - 10.0, ac + 6.0, 6.2            # dock along s (lidar: dock returns to u -481.5), depth
ST_A, ST_B, N_RD, TR_D = ac - 4.0, ac - 1.2, 9, 0.30          # stair between the SW white door and the wood door
W_N = DOCK_D - (N_RD - 1) * TR_D                              # notch depth: the head of the stair
g_dock = min(grade(*fan.uv(s_, w)) for s_ in (DOCK_A, ac, DOCK_B) for w in (1, DOCK_D)) - 0.4
g_st = min(grade(*fan.uv(s_, DOCK_D + 0.3)) for s_ in (ST_A + 0.2, (ST_A + ST_B) / 2, ST_B - 0.2))
box(NW_, fan, DOCK_A, ST_A, -0.02, DOCK_D, g_dock, Z_DOCK, STONE)
box(NW_, fan, ST_B, DOCK_B, -0.02, DOCK_D, g_dock, Z_DOCK, STONE)
box(NW_, fan, ST_A, ST_B, -0.02, W_N, g_dock, Z_DOCK, STONE)
r_d = (Z_DOCK - g_st) / N_RD
for k in range(1, N_RD):
    box(NW_, fan, ST_A, ST_B, W_N - 0.02, W_N + k * TR_D, g_dock, Z_DOCK - k * r_d, STONE)
for s_r in (ST_A + 0.06, ST_B - 0.06, (ST_A + ST_B) / 2):     # side rails and the centre rail (visual only)
    beam(TD, fan.P(s_r, W_N, Z_DOCK + 0.9), fan.P(s_r, DOCK_D - 0.1, g_st + r_d + 0.9), 0.05, 0.05, BRONZE)
    for w_, zt in ((W_N, Z_DOCK), (DOCK_D - 0.1, g_st + r_d)):
        box(TD, fan, s_r - 0.025, s_r + 0.025, w_ - 0.025, w_ + 0.025, zt, zt + 0.9, BRONZE)
# short dock-top rails either side of the stair head, along the notch edges (collidable top rail, visual pickets)
for s_r in (ST_A - 0.05, ST_B + 0.05):
    box(NW_, fan, s_r - 0.03, s_r + 0.03, W_N, DOCK_D - 0.1, Z_DOCK + 0.95, Z_DOCK + 1.0, BRONZE)
    for k in range(int((DOCK_D - 0.1 - W_N) / 0.6) + 1):
        w_ = W_N + k * 0.6
        box(TD, fan, s_r - 0.02, s_r + 0.02, w_ - 0.02, w_ + 0.02, Z_DOCK, Z_DOCK + 0.95, BRONZE)
# ramp along the wall from the dock's NE end down to the lot (Nov 2020 pano, heading 105), iron rail on its outer edge
RAMP_L, RAMP_W = 8.0, 1.30
s_r1 = DOCK_B + RAMP_L
g_r = grade(*fan.uv(s_r1, RAMP_W / 2)) + 0.03
ext(NW_, fan, [(DOCK_B - 0.02, g_dock), (s_r1, g_dock), (s_r1, g_r), (DOCK_B - 0.02, Z_DOCK)], -0.02, RAMP_W, STONE)
ext(NW_, fan, [(DOCK_B - 0.02, Z_DOCK), (s_r1, g_r), (s_r1, g_r + 0.1), (DOCK_B - 0.02, Z_DOCK + 0.1)], RAMP_W - 0.15,  # curb
    RAMP_W, STONE)
beam(NW_, fan.P(DOCK_B - 0.3, RAMP_W - 0.08, Z_DOCK + 1.0), fan.P(s_r1, RAMP_W - 0.08, g_r + 1.0), 0.05, 0.06, BRONZE)
for k in range(int(RAMP_L / 0.15) + 1):                     # pickets, every 0.15 m
    s_ = DOCK_B + k * 0.15
    z_ = Z_DOCK + (g_r - Z_DOCK) * (s_ - DOCK_B) / RAMP_L
    box(TD, fan, s_ - 0.012, s_ + 0.012, RAMP_W - 0.1, RAMP_W - 0.06, z_ + 0.1, z_ + 1.0, BRONZE)
n_r = N_RD
# central double wood door with transom lights, two white metal doors with transoms, three windows over them
box(NW_, fan, ac - 1.3, ac + 1.3, -0.02, 0.05, Z_DOCK, Z_DOCK + 2.9, BRONZE)
box(NW_, fan, ac - 1.3, ac + 1.3, -0.02, 0.03, Z_DOCK + 3.05, Z_DOCK + 3.9, GLASS)
box(WD, fan, ac - 1.45, ac + 1.45, 0.0, 0.1, Z_DOCK + 2.9, Z_DOCK + 3.05, BRONZE)
box(WD, fan, ac - 0.05, ac + 0.05, 0.0, 0.08, Z_DOCK + 3.05, Z_DOCK + 3.9, BRONZE)
for sg in (-1, 1):
    sc = ac + sg * 4.6
    box(NW_, fan, sc - 0.8, sc + 0.8, -0.02, 0.05, Z_DOCK, Z_DOCK + 2.5, WHITE)
    box(NW_, fan, sc - 0.8, sc + 0.8, -0.02, 0.03, Z_DOCK + 2.6, Z_DOCK + 3.4, GLASS)
    box(TD, fan, sc - 1.0, sc + 1.0, 0.0, 0.12, Z_DOCK + 3.4, Z_DOCK + 3.6, STONE)
for sc in (ac - 4.6, ac, ac + 4.6):
    box(NW_, fan, sc - 0.65, sc + 0.65, -0.02, 0.03, 15.0, 16.4, GLASS)
    box(TD, fan, sc - 0.75, sc + 0.75, 0.0, 0.1, 14.85, 15.0, STONE)
    box(TD, fan, sc - 0.75, sc + 0.75, 0.0, 0.08, 16.4, 16.55, STONE)
    box(TD, fan, sc - 0.16, sc + 0.16, 0.0, 0.35, 13.9, 14.15, BRONZE)        # flood lights over the doors
# flanking annex blocks: two rows of small windows on the back and the open ends (Street View Nov 2020)
for key in ("ANX_W", "ANX_E"):
    u0, u1, v0, v1, zt = NS[key]
    fb_ = Fr((u0, v1), (1.0, 0.0), (0.0, 1.0))
    for t in np.linspace(1.8, (u1 - u0) - 1.8, 3):
        for z0, z1 in ((11.0, 12.6), (15.4, 17.0)):
            box(NW_, fb_, t - 0.6, t + 0.6, -0.02, 0.03, z0, z1, GLASS)
            box(TD, fb_, t - 0.7, t + 0.7, 0.0, 0.1, z0 - 0.15, z0, STONE)
            box(TD, fb_, t - 0.7, t + 0.7, 0.0, 0.08, z1, z1 + 0.15, STONE)
    # parapet coping
    for (ua, va), (ub, vb) in (((u0, v0), (u0, v1)), ((u0, v1), (u1, v1)), ((u1, v1), (u1, v0))):
        beam(RD, P3(ua, va, zt + 0.08), P3(ub, vb, zt + 0.08), 0.42, 0.16, STONE)
u0, u1, v0, v1, zt = NS["ANX_M"]
beam(RD, P3(u0, v1, zt + 0.08), P3(u1, v1, zt + 0.08), 0.42, 0.16, STONE)

# ================================================================ roofs: pediments, raking cornices, ridge
for sg, ue in ((1, E_SW), (-1, E_NE)):
    fr_ = Fr((ue, E_SE), (0.0, 1.0), (-sg * 1.0, 0.0))     # w measured outward from the eave line (w < 0 inward)
    # horizontal cornice under the pediment, out to the measured eave line
    box(RF, fr_, 0.0, E_NW - E_SE, -REC - 0.02, 0.0, Z_CB, Z_CT, STONE)
    # raking cornices: 1.15 m deep bands along both slopes, their top 0.06 over the roof plane
    for (va, za), (vb, zb) in (((V_SSE, Z_SSE), (V_RIDGE, Z_RIDGE)), ((V_RIDGE, Z_RIDGE), (V_SNW, Z_SNW))):
        ext(RF, fr_, [(va - E_SE, za + 0.06), (vb - E_SE, zb + 0.06), (vb - E_SE, zb - 1.15),
                      (va - E_SE, za - 1.15)], -REC - 0.02, 0.0, STONE)
        ext(TD, fr_, [(va - E_SE, za - 1.15), (vb - E_SE, zb - 1.15), (vb - E_SE, zb - 1.35),
                      (va - E_SE, za - 1.35)], -REC + 0.15, -0.25, STONE)          # bed moulding under it
    ext(RF, fr_, [(0.0, Z_CT - 0.01), (V_SSE - E_SE, Z_CT - 0.01), (V_SSE - E_SE, Z_SSE + 0.06),
                  (0.0, Z_CT + 0.06)], -REC - 0.02, 0.0, STONE)
    ext(RF, fr_, [(V_SNW - E_SE, Z_CT - 0.01), (E_NW - E_SE, Z_CT - 0.01), (E_NW - E_SE, Z_CT + 0.06),
                  (V_SNW - E_SE, Z_SNW + 0.06)], -REC - 0.02, 0.0, STONE)
    # medallion in the tympanum (Google 3D: a round wreathed disc at both ends)
    zc = (Z_CT + Z_RIDGE - 1.15) / 2 + 0.2
    rosette(Fr((ue + sg * (REC + WT), E_SE), (0.0, 1.0), (-sg * 1.0, 0.0)), V_RIDGE - E_SE, zc, 1.35, WT)
    ring(TD, Fr((ue + sg * REC, E_SE), (0.0, 1.0), (-sg * 1.0, 0.0)), V_RIDGE - E_SE, 1.35, 1.6, zc, 0.0, 0.18,
         STONE, 16, 0.0, 2 * math.pi)
# ridge roll and the crown lip along the two long eaves
beam(RD, P3(E_SW + REC, V_RIDGE, Z_RIDGE + 0.06), P3(E_NE - REC, V_RIDGE, Z_RIDGE + 0.06), 0.36, 0.2, TILE)
for ve, sg in ((E_SE, 1), (E_NW, -1)):
    beam(RD, P3(E_SW + 0.1, ve + sg * 0.16, Z_CT + 0.07), P3(E_NE - 0.1, ve + sg * 0.16, Z_CT + 0.07), 0.3, 0.14,
         STONE)
# tile courses: low batten ribs down each slope every 0.9 m (a clay tile roof reads as ribbed from the street)
for (va, za), (vb, zb) in (((V_SSE, Z_SSE), (V_RIDGE - 0.2, Z_RIDGE - 0.08)),
                           ((V_SNW, Z_SNW), (V_RIDGE + 0.2, Z_RIDGE - 0.08))):
    n = int((E_NE - E_SW - 2 * REC) / 0.9)
    for k in range(1, n):
        u = E_SW + REC + k * (E_NE - E_SW - 2 * REC) / n
        beam(RD, P3(u, va, za + 0.04), P3(u, vb, zb + 0.04), 0.09, 0.06, TILE)
# copper ventilator: louvre bands
for k in range(3):
    z = 50.0 + k * 0.4
    beam(RD, P3(-445.95, 535.6, z), P3(-443.45, 535.6, z), 0.08, 0.1, CU)
    beam(RD, P3(-445.95, 538.5, z), P3(-443.45, 538.5, z), 0.08, 0.1, CU)

# ================================================================ build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "ROOF_DETAIL"}
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0
    for o in COLLS[k].objects:
        o["cm_collide"] = 0

# box UVs (1 unit = 1 m, world axes) on the massing volumes too: massing.py builds them without a UV layer
for o in bpy.data.collections[f"{PARENT}_MASSING"].all_objects:
    if o.type != "MESH":
        continue
    me, M = o.data, o.matrix_world
    uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    R = M.to_3x3()
    for p in me.polygons:
        n = R @ p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = M @ me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            me = o.data
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
print(f"FACADES: model triangles {tris}; portal u {DC_U:.2f} sill {SILL['SE']} over terrace {G_TER:.2f} "
      f"({N_R} risers of {RISE:.3f}); Lytton {LYT}; Tennyson {TEN}; dock {Z_DOCK} over {g_dock:.2f} "
      f"({n_r} risers of {r_d:.3f}); doors " + ", ".join(f"{k}: s {v[0]:.2f} sill {v[1]}" for k, v in door_at.items()))
bpy.ops.wm.save_mainfile()
