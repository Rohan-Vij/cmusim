# Tepper massing geometry definitions (shared by plotting + Blender build).
# Frames: A = rotated 2.6 deg (Forbes grid), B = rotated 62.5 deg (diagonal grid), W = world.
import math

TH = {'A': 2.6, 'B': 62.5, 'W': 0.0}


def _cs(fr):
    t = math.radians(TH[fr])
    return math.cos(t), math.sin(t)


def W(fr, u, v):
    c, s = _cs(fr)
    return (u * c - v * s, u * s + v * c)


def L(fr, const, val):
    c, s = _cs(fr)
    if const == 'u':
        return W(fr, val, 0.0), (-s, c)
    return W(fr, 0.0, val), (c, s)


def isect(l1, l2):
    (px, py), (dx, dy) = l1
    (qx, qy), (ex, ey) = l2
    den = dx * ey - dy * ex
    t = ((qx - px) * ey - (qy - py) * ex) / den
    return (px + t * dx, py + t * dy)


def rect(fr, u0, u1, v0, v1):
    return [W(fr, u0, v0), W(fr, u1, v0), W(fr, u1, v1), W(fr, u0, v1)]


def pts(fr, seq):
    return [W(fr, u, v) for u, v in seq]


A = lambda c, v: L('A', c, v)
B = lambda c, v: L('B', c, v)
X = lambda v: L('W', 'u', v)

# ---- key lines (measured from USGS 2024 lidar point extremes) ------------------------
FW_W, FW_N, FW_S = A('u', -53.4), A('v', -2.7), A('v', -31.35)
FW_NE = A('v', -6.0)     # north face of Forbes wing east of high block (meets atrium vault)
V_NW, V_SE = B('v', 0.42), B('v', -31.2)
_p, _q = W('B', 49.5, -11.0), W('B', 55.5, -28.5)
V_NE = (_p, (_q[0] - _p[0], _q[1] - _p[1]))   # atrium NE end (skewed, meets north wing)
FE_NE, FE_SE = B('u', 28.7), B('v', -47.7)  # Forbes wing east end (diagonal grid)
TB_SW, TB_NE, TB_SE, TB_NW = B('u', 21.8), B('u', 47.55), B('v', -10.8), B('v', 10.72)
NW_N, NW_E, NW_S = A('v', 61.45), B('v', -42.95), A('v', 33.25)
POR_SE = B('v', -35.0)
POD_MID = B('v', 6.35)
DECK_OUT, DECK_N = B('v', 16.85), A('v', 2.0)
HB = dict(u0=-27.65, u1=11.9, v0=-17.7, v1=-3.0)
CT = dict(u0=-39.05, u1=-27.65, v0=-14.2)        # Forbes north roof terrace (18.6)

V = []


def add(name, p, top, base='ground', mat='MAT_Brick', **kw):
    d = dict(name=name, poly=[tuple(map(float, q)) for q in p], top=top, base=base, mat=mat)
    d.update(kw)
    V.append(d)


ROOF = 27.30
USE_MECH = True
COULTER = [(-14.3, -23.3), (-0.2, -23.3), (-0.2, -31.5), (-3.0, -33.2), (-6.0, -34.6), (-9.0, -35.9), (-12.0, -37.2),
           (-14.5, -36.3), (-16.5, -34.3), (-17.4, -32.3), (-17.2, -30.0)]
WT = dict(u0=-59.4, u1=-52.0, v0=-26.2, v1=-15.9)   # west stair tower (Forbes wing west end)

# ---------------- Forbes wing (south bar) ----------------
fw = [
    isect(FW_W, FW_N), W('A', CT['u0'], -2.7), W('A', CT['u0'], CT['v0']), W('A', CT['u1'], CT['v0']),
    W('A', CT['u1'], -2.7), W('A', 12.0, -2.7), W('A', 12.0, -6.0), isect(FW_NE, V_SE), isect(V_SE, FE_NE),
    isect(FE_NE, FE_SE), isect(FE_SE, FW_S), isect(FW_S, X(-0.2)), (-0.2, -23.3), (-14.3, -23.3), (-17.2, -30.0),
    isect(FW_S, A('u', -17.4)), isect(FW_S, FW_W), isect(FW_W, A('v', WT['v0'])), W('A', WT['u1'], WT['v0']),
    W('A', WT['u1'], WT['v1']), isect(A('v', WT['v1']), FW_W),
]
add('M_ForbesWing', fw, ROOF)
add('M_ForbesWing_NorthTerrace', rect('A', CT['u0'], CT['u1'], CT['v0'], -2.7), 18.64, roofmat='MAT_GreenRoof')
add('M_CoulterPavilion', COULTER, 18.65, roofmat='MAT_GreenRoof', mat='MAT_Glass')
add('M_ForbesBase_South', [isect(FW_S, FW_W), isect(FW_S, A('u', -17.4)), (-16.5, -34.3), (-14.0, -37.0), (-14.5, -38.6),
                           (-28.0, -37.8), (-40.0, -36.8), (-53.4, -36.0)], 9.35, mat='MAT_Glass')
add('M_WestStairTower', rect('A', WT['u0'], WT['u1'], WT['v0'], WT['v1']), 30.42)
add('M_ForbesHighBlock', pts('A', [(HB['u0'], HB['v1']), (HB['u1'], HB['v1']), (HB['u1'], HB['v0']), (-21.0, HB['v0']),
                                   (-21.0, -16.2), (HB['u0'], -16.2)]), 32.82, base=ROOF)
add('M_ForbesWing_RoofStep', pts('A', [(-52.0, -24.6), (-34, -24.6), (-34, -25.4), (-16.5, -25.4), (-16.5, -17.7),
                                       (-21.0, -17.7), (-21.0, -16.2), (-34, -16.2), (-34, -20.2), (-52.0, -20.2)]),
    28.72, base=ROOF, mat='MAT_MetalPanel')
add('M_Penthouse_ForbesW', rect('A', -48.05, -44.15, -14.8, -8.2), 31.96, base=ROOF, mat='MAT_MetalPanel')
lan = [W('A', 24.1, -26.6), W('A', 32.5, -26.6), W('A', 33.5, -23.9), isect(A('v', -23.9), FE_SE), isect(FE_SE, FW_S),
       isect(FW_S, A('u', 24.1))]
add('M_SECornerLantern', lan, 30.42, base=ROOF, mat='MAT_Glass')

# ---------------- Central tall element ----------------
tb = [isect(TB_SW, TB_SE), isect(TB_SE, TB_NE), isect(TB_NE, B('v', 5.96)), W('B', 42.8, 5.96), isect(B('u', 42.8), TB_NW),
      isect(TB_NW, TB_SW)]
add('M_CentralTower', tb, 32.82)
add('M_CentralTower_Clerestory', rect('B', 24.9, 38.1, -10.8, -7.1), 34.38, base=32.82, mat='MAT_MetalPanel')

# ---------------- West podium + field terraces ----------------
add('M_WestPodium_L3', [isect(FW_N, V_NW), isect(V_NW, TB_SW), isect(TB_SW, POD_MID), isect(POD_MID, FW_N)], 14.22)
add('M_WestPodium_L2', [isect(FW_N, POD_MID), isect(POD_MID, TB_SW), isect(TB_SW, TB_NW), isect(TB_NW, FW_N)], 9.35)
add('M_FieldTerrace_West', [isect(A('u', -17.5), FW_N), isect(FW_N, TB_NW), isect(TB_NW, B('u', 27.4)),
                            isect(B('u', 27.4), DECK_OUT), isect(DECK_OUT, DECK_N), isect(DECK_N, A('u', -17.5))],
    3.86, mat='MAT_Concrete')
add('M_FieldTerrace_North', rect('A', -45.0, -17.5, -2.7, 2.0), 3.08, mat='MAT_Concrete')
# ramp descending west from the north deck to field grade (lidar: z 3.0 at u=-45 -> 0.0 at u=-52.5)
add('M_FieldTerrace_Ramp', rect('A', -52.5, -45.0, -2.7, 2.0), 3.0, kind='ramp', mat='MAT_Concrete',
    ramp=dict(fr='A', u0=-52.5, z0=0.0, u1=-45.0, z1=3.0))

# ---------------- Atrium (Forum) barrel-vault ----------------
vault = [isect(FW_N, V_NW), isect(V_NW, TB_SW), isect(TB_SW, TB_SE), isect(TB_SE, V_NE), isect(V_NE, V_SE),
         isect(V_SE, FW_NE), W('A', 12.0, -6.0), W('A', 12.0, -2.7)]
add('M_Atrium', vault, None, kind='vault', mat='MAT_Glass', vault=dict(fr='B', vc=-15.5, zc=32.40, k=0.0096))
add('M_AtriumEastPorch', [isect(V_SE, FE_NE), isect(FE_NE, POR_SE), isect(POR_SE, NW_S), isect(NW_S, V_SE)], 14.14,
    mat='MAT_Glass')

# ---------------- North wing ----------------
NC = dict(u0=34.55, u1=48.0, vstep=53.65, vcourt=57.2)   # north-wing roof court + step
nw = [W('B', 42.8, 10.72), isect(TB_NW, NW_N), W('A', NC['u0'], 61.45), W('A', NC['u0'], NC['vstep']),
      W('A', NC['u1'], NC['vstep']), W('A', NC['u1'], 61.45), isect(NW_N, NW_E), isect(NW_E, NW_S), isect(NW_S, V_SE),
      isect(V_SE, V_NE), isect(V_NE, TB_SE), isect(TB_SE, TB_NE), isect(TB_NE, B('v', 5.96)), W('B', 42.8, 5.96)]
add('M_NorthWing', nw, ROOF)
add('M_NorthWing_Court', rect('A', NC['u0'], NC['u1'], NC['vcourt'], 61.45), 18.65, roofmat='MAT_GreenRoof')
add('M_NorthWing_CourtStep', rect('A', NC['u0'], NC['u1'], NC['vstep'], NC['vcourt']), 22.68)
add('M_Penthouse_NorthWing', rect('A', 48.0, 56.9, 48.2, 61.45), 31.04, base=ROOF, mat='MAT_MetalPanel')
add('M_NorthWing_NEUpper', [W('A', 71.0, 61.45), W('A', 71.0, 50.5), isect(A('v', 50.5), NW_E), isect(NW_E, NW_N)], 30.32,
    base=ROOF)
add('M_NorthWing_RoofStep_E', rect('A', 63.5, 71.0, 47.0, 58.3), 28.82, base=ROOF, mat='MAT_MetalPanel')
add('M_NorthWing_MechSpine', rect('A', 17.0, 67.5, 43.6, 46.6), 29.57, base=ROOF, mat='MAT_MetalPanel')

# ---------------- rooftop mechanical / penthouse boxes (auto-extracted from lidar, see mech.py) ----------------
import json as _json, os as _os
_mf = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'mech.json')
MECH = _json.load(open(_mf)) if _os.path.exists(_mf) and USE_MECH else []
_SPECIAL = {9: ('M_AtriumNE_EaveStrip', 'MAT_MetalPanel'), 20: ('M_AtriumNE_VaultEnd', 'MAT_Glass')}
_k = 0
for _i, _b in enumerate(MECH):
    if _i + 1 in _SPECIAL:
        _n, _m = _SPECIAL[_i + 1]
    else:
        _k += 1
        _n, _m = 'M_RoofMech_%02d' % _k, 'MAT_MetalPanel'
    add(_n, rect(_b['fr'], _b['u0'], _b['u1'], _b['v0'], _b['v1']), _b['top'], base=_b['base'], mat=_m)
