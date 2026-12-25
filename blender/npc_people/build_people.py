"""The campus crowd: bodies, clothes, hair, props and dogs of src/npc/people/render.ts, and their clips (clips.py).

    blender -b --factory-startup --python blender/npc_people/build_people.py -- <raw dir>
    node blender/npc_people/pack_people.mjs <raw dir> public/models/characters/npc_people.bin

The look is the player character's: this executes the geometry section of blender/characters/src/build_student.py (its
Builder, body proportions, hair, tops, bottoms, hats, glasses) and adds what a crowd needs: a sculpted head whose eyes,
brows and mouth the fragment shader paints, hands with fingers, coats, a hijab, bags, props, a wheelchair, dogs.

Everything is one vertex pool. A PART is a run of triangles; a person is a list of parts, so nothing hidden is drawn.
Levels: 0 as built, 1 the parts decimated, 2 and 3 their own simple figures (l2_*, l3_*). Per vertex: position, normal,
3 bones, colour slot * shade, KIND (how the shader treats it), ambient occlusion (ray cast here) and two shape deltas:
A the feminine / slight build (or a soft face), B the heavy build (or a broad face).

Clips and bodies made elsewhere join or replace these from a .blend file: library.py says how.
"""
import json
import math
import random
import struct
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clips  # noqa: E402
import library  # noqa: E402

OUT = Path(sys.argv[sys.argv.index("--") + 1])
OUT.mkdir(parents=True, exist_ok=True)

ns = {"math": math, "bmesh": bmesh, "bpy": bpy, "Matrix": Matrix, "Vector": Vector, "json": json, "Path": Path}
exec(clips.between(clips.SRC, "def lin(", "# ---------------------------------------------------------------------------------------------- build every part"), ns)
Builder0, TINTS, lin = ns["Builder"], ns["TINTS"], ns["lin"]
W, smooth, interp, wtable, wlerp = (ns[k] for k in ("W", "smooth", "interp", "wtable", "wlerp"))
TORSO, torso_w, hem_w, front_of, head_point, head_front = (ns[k] for k in ("TORSO", "torso_w", "hem_w", "front_of", "head_point", "head_front"))
ns["S_TARTAN"] = -1  # no kilts here: slot 11 is the scarf's
BONES = clips.NAMES
ns["BONE_NAMES"] = BONES + clips.DOG_NAMES
NB = len(BONES)

# ------------------------------------------------------------------------------------------------ colour slots, kinds
SLOTS = dict(fixed=0, skin=1, hair=2, top=3, accent=4, bottom=5, shoes=6, hat=7, hand=8, inner=9, bag=10, scarf=11, prop=12,
             dogA=13, dogB=14, sleeve=17, shin=18, farHair=19)
KIND = dict(cloth=0, face=1, skin=2, hair=3, metal=4, leash=5, glass=6, screen=7, denim=8, knit=9, shiny=10, leather=11, fur=12)
for k in ("hand", "inner", "bag", "scarf", "prop", "dogA", "dogB", "sleeve", "shin", "farHair"):
    ns["KEYS"][SLOTS[k]] = "#%02X%02X%02X" % (90 + SLOTS[k] * 5, 200 - SLOTS[k] * 7, 40 + SLOTS[k] * 9)


def T(slot, shade=1.0):
    return ns["tint"](SLOTS[slot], shade)


SKIN, HAIR, HAIR_D, TOP, SOLE, METAL = ns["SKIN"], ns["HAIR"], ns["HAIR_D"], ns["HOODIE"], ns["SOLE"], ns["METAL"]
DARK, WHITE, SCREEN, BREAD, LEAF, HAM, PAPER, RUBBER = (lin(h) for h in (
    "#1B1C20", "#F2F1EC", "#9FC4E8", "#C99A5B", "#6E9A3C", "#D98A7A", "#EFEBDD", "#202124"))

DENS = 1.25  # sides of the round forms, against the student's


class Builder(Builder0):
    dens = DENS

    def loft(self, rings, sides, *a, **k):
        return super().loft(rings, max(4, round(sides * self.dens)) if sides > 6 else sides, *a, **k)


PARTS = {}          # name -> {lod: mesh object data}
ORDER = []
META = {}


def part(name, fn, kind="cloth", kinds=None, ratio=0.27, dens=DENS, ao="self", lods=(0, 1)):
    """Build a part. kinds: slot -> kind overrides; ratio: triangles kept at level 1."""
    ns["PARTS"] = [name]
    b = Builder()
    b.dens = dens
    ns["B"] = globals()["B"] = b
    fn()
    me = b.finish(name)
    META[name] = dict(kind=KIND[kind], kinds={SLOTS[s]: KIND[v] for s, v in (kinds or {}).items()}, ratio=ratio, ao=ao, lods=lods)
    PARTS[name] = me
    ORDER.append(name)


def student(fn, *a, **k):
    """A part function of build_student.py under any name here (it begins its own part)."""
    def run():
        ns["B"].begin = lambda _n: None
        ns[fn](*a, **k)
    return run


# ------------------------------------------------------------------------------------------------ the head
def gauss(x, z, cx, cz, sx, sz):
    return math.exp(-((x - cx) / sx) ** 2 - ((z - cz) / sz) ** 2)


EYE_X, EYE_Z = 0.0315, 1.667


def head_surface(a, z):
    """a: angle from the front (+ to the person's left). The student's skull with a face modelled into the front."""
    rx, ry, yc = interp(ns["HEAD"], z)
    x, y = rx * math.sin(a), yc - ry * math.cos(a)
    f = max(0.0, math.cos(a))
    if f <= 0:
        return Vector((x, y, z))
    ax = abs(x)
    d = 0.0
    d += 0.0035 * gauss(ax, z, 0.026, 1.6885, 0.024, 0.009)      # brow
    d -= 0.0070 * gauss(ax, z, EYE_X, EYE_Z, 0.0165, 0.0105)     # eye socket
    d += 0.0028 * gauss(ax, z, EYE_X, EYE_Z - 0.0005, 0.0115, 0.0075)  # the eyeball in it
    d += 0.0035 * gauss(ax, z, 0.043, 1.638, 0.017, 0.013)       # cheek
    # nose: the bridge grows down to the tip, the wings beside it
    t = max(0.0, min(1.0, (1.682 - z) / (1.682 - 1.6205)))
    under = smooth(1.6085, 1.6185, z)
    nose = (0.0035 + 0.0160 * t ** 1.25) * under * smooth(1.694, 1.676, z)
    d += nose * math.exp(-(ax / (0.0062 + 0.0050 * t)) ** 2)
    d += 0.0068 * gauss(ax, z, 0.0125, 1.6165, 0.0055, 0.0060)
    # mouth: lips round the line at 1.5885, a furrow under them, the chin
    w = math.exp(-(ax / 0.023) ** 4)
    d += w * (0.0042 * math.exp(-((z - 1.5940) / 0.0042) ** 2) + 0.0050 * math.exp(-((z - 1.5825) / 0.0044) ** 2) - 0.0018 * math.exp(-((z - 1.5885) / 0.0018) ** 2))
    d -= 0.0030 * gauss(ax, z, 0, 1.5720, 0.020, 0.0045)
    d += 0.0065 * gauss(ax, z, 0, 1.5560, 0.021, 0.0110)
    d += 0.0022 * gauss(ax, z, 0.036, 1.560, 0.018, 0.012)       # jaw
    n = Vector((x / rx, (y - yc) / ry, 0)).normalized()
    return Vector((x + n.x * d * 0.35, y - d, z))


def part_head():
    hw = lambda co: W(head=1) if co.z > 1.575 or co.y < -0.035 else W(head=0.8, neck=0.2)  # noqa: E731
    cols = [0, 3, 6.5, 10, 14, 18.5, 23, 28, 34, 42, 53, 68, 88, 112, 140, 180]
    cols = [math.radians(c) for c in cols]
    cols = [-c for c in cols[:0:-1]][1:] + cols                     # -140 .. 180
    zs = [1.536, 1.545, 1.553, 1.561, 1.569, 1.575, 1.580, 1.584, 1.5885, 1.593, 1.598, 1.604, 1.609, 1.614, 1.619, 1.625, 1.633, 1.642,
          1.650, 1.658, 1.664, 1.670, 1.677, 1.684, 1.691, 1.700, 1.715, 1.733, 1.752, 1.768, 1.778]
    rows = [[B.vert(head_surface(a, z), SKIN, hw) for a in cols] for z in zs]
    B.grid(rows, True)
    top = B.vert((0, 0.010, 1.7815), SKIN, W(head=1))
    bot = B.vert((0, -0.028, 1.534), SKIN, W(head=1))
    n = len(cols)
    for k in range(n):
        B.face([rows[-1][k], rows[-1][(k + 1) % n], top])
        B.face([rows[0][(k + 1) % n], rows[0][k], bot])
    B.loft([((0, 0.012, 1.430), (0.054, 0, 0), (0, 0.052, 0), SKIN, W(chest=0.5, neck=0.5)),
            ((0, 0.012, 1.480), (0.049, 0, 0), (0, 0.050, 0), SKIN, W(neck=1)),
            ((0, 0.010, 1.530), (0.048, 0, 0), (0, 0.050, 0), SKIN, W(neck=0.7, head=0.3)),
            ((0, 0.008, 1.580), (0.050, 0, 0), (0, 0.052, 0), SKIN, W(neck=0.3, head=0.7))], 11, cap0=False, cap1=False)
    # ears: a rim, a hollow, the lobe
    for sx in (1, -1):
        c = Vector((sx * 0.0800, 0.016, 1.645))
        u, v = Vector((sx * 0.30, 0.94, 0.10)).normalized(), Vector((0, 0.16, 1)).normalized()
        out = Vector((sx, -0.25, 0)).normalized()
        rings = []
        for r, lift, sh in ((0.55, 0.000, 0.78), (0.80, 0.0075, 0.95), (1.0, 0.0105, 1.0), (1.06, 0.005, 1.0), (0.90, -0.004, 0.92)):
            ring = []
            for k in range(9):
                t = 2 * math.pi * k / 9
                e = 1.0 - 0.28 * max(0.0, -math.sin(t))  # narrower at the lobe
                p = c + u * (0.0165 * r * e * math.cos(t)) + v * (0.0300 * r * math.sin(t)) + out * (lift + 0.004 * math.cos(t))
                ring.append(B.vert(p, T("skin", sh), W(head=1)))
            rings.append(ring)
        B.grid(rings, True)
        B.face(rings[0] if sx > 0 else rings[0][::-1])


def part_hands():
    HAND = T("hand")
    for s, sx in (("L", 1), ("R", -1)):
        hd, fa, fi = f"hand_{s}", f"forearm_{s}", f"fingers_{s}"
        rings = []
        for z, hw, ht, dx, dy, w in ((0.920, 0.027, 0.023, 0, 0.001, W(**{fa: 1})), (0.888, 0.026, 0.020, 0, 0, W(**{fa: 0.5, hd: 0.5})),
                                     (0.862, 0.033, 0.019, 0, -0.001, W(**{hd: 1})), (0.835, 0.041, 0.018, -0.001, -0.003, W(**{hd: 1})),
                                     (0.805, 0.042, 0.0155, -0.002, -0.004, W(**{hd: 1})), (0.792, 0.040, 0.013, -0.003, -0.004, W(**{hd: 0.6, fi: 0.4}))):
            t = (0.900 - z) / 0.178
            rings.append(((sx * (0.255 + 0.006 * t + dx), 0.002 + dy, z), (sx * ht, 0, 0), (0, hw, 0), HAND, w))
        B.loft(rings, 8)
        for i, (y, ln, r) in enumerate(((-0.0315, 0.066, 0.0088), (-0.0110, 0.076, 0.0092), (0.0090, 0.070, 0.0088), (0.0275, 0.055, 0.0078))):
            x0, z0 = sx * 0.2565, 0.800
            pts = [(x0, y - 0.003, z0), (x0 - sx * 0.002, y - 0.004, z0 - ln * 0.45), (x0 - sx * 0.008, y - 0.005, z0 - ln * 0.82), (x0 - sx * 0.012, y - 0.005, z0 - ln)]
            B.tube(pts, [r, r * 0.97, r * 0.86, r * 0.5], 5, HAND, [W(**{hd: 0.5, fi: 0.5}), W(**{fi: 1}), W(**{fi: 1}), W(**{fi: 1})], ref=(1, 0, 0), cap0=False)
        B.tube([(sx * 0.2525, -0.018, 0.868), (sx * 0.247, -0.040, 0.838), (sx * 0.241, -0.053, 0.812), (sx * 0.236, -0.056, 0.790)],
               [0.013, 0.0125, 0.0100, 0.0055], 6, HAND, W(**{hd: 1}), ref=(1, 0, 0), cap0=False)


# ------------------------------------------------------------------------------------------------ shoes
def foot_w(s, y):
    k = smooth(-0.07, -0.12, y)
    return W(**{f"foot_{s}": 1 - k, f"toe_{s}": k}) if k > 0 else W(**{f"foot_{s}": 1})


def part_shoes(style):
    SH, SH_D = T("shoes"), T("shoes", 0.72)
    top = {"sneaker": (0.078, 0.066, 0.030), "boot": (0.078, 0.068, 0.034), "dress": (0.074, 0.062, 0.024)}[style]
    for s, sx in (("L", 1), ("R", -1)):
        xc = sx * 0.100
        toe = 0.80 if style == "dress" else 1.0
        rings = [(top[0], 0.046, 0.030, 0.030), (top[1], 0.058, 0.044, 0.050), (0.035, 0.064, 0.049, 0.058), (0.0, 0.061, 0.050, 0.055),
                 (-0.045, 0.052, 0.050, 0.046), (-0.090, 0.043, 0.050 * (0.5 + toe / 2), 0.037), (-0.130, 0.037, 0.046 * toe, 0.031),
                 (-0.160, 0.033, 0.037 * toe, 0.026), (-0.180, 0.030, 0.021 * toe, 0.017)]
        B.loft([((xc, y, zc), (hw, 0, 0), (0, 0, hh), SH, foot_w(s, y)) for y, zc, hw, hh in rings], 11, start_angle=0.0)
        so = SOLE if style != "sneaker" else WHITE
        for (y0, y1, zt) in ((0.084, -0.186, 0.026 if style == "sneaker" else 0.018),):
            pts = [(0.084, 0.026), (0.066, 0.046), (0.0, 0.0545), (-0.060, 0.0555), (-0.130, 0.050 * toe), (-0.168, 0.036 * toe), (-0.187, 0.017 * toe)]
            lo = [[B.vert((xc + side * hw, y, z), so, foot_w(s, y)) for y, hw in pts for side in (1,)] + [B.vert((xc - hw, y, z), so, foot_w(s, y)) for y, hw in pts[::-1]] for z in (0.0, zt)]
            B.grid(lo, True, True)
            for lp, rev in ((lo[0], True), (lo[1], False)):
                f = B.face(lp[::-1] if rev else lp, False)
                if f:
                    B.flat_faces.append(f)
        if style == "sneaker":
            for i, y in enumerate((-0.012, -0.034, -0.056, -0.078)):
                B.box((xc, y, 0.114 - 0.0125 * i), (0.021, 0.0045, 0.0035), WHITE, foot_w(s, y), rot=Matrix.Rotation(math.radians(24), 3, "X"))
            B.box((xc, 0.080, 0.090), (0.011, 0.005, 0.020), T("accent"), foot_w(s, 0.08), rot=Matrix.Rotation(math.radians(-12), 3, "X"))
        elif style == "boot":
            sh = f"shin_{s}"
            rows = [(0.085, 0.062, 0.068, SH, W(**{f"foot_{s}": 0.7, sh: 0.3})), (0.130, 0.063, 0.068, SH, W(**{sh: 0.8, f"foot_{s}": 0.2})), (0.215, 0.066, 0.071, SH, W(**{sh: 1})),
                    (0.216, 0.070, 0.075, SH_D, W(**{sh: 1})), (0.240, 0.071, 0.076, SH_D, W(**{sh: 1})), (0.241, 0.062, 0.067, SH_D, W(**{sh: 1}))]
            B.loft([((xc, 0.010, z), (rx, 0, 0), (0, ry, 0), c, w) for z, rx, ry, c, w in rows], 11)
            for i in range(4):
                B.box((xc, -0.052 - 0.006 * (3 - i), 0.110 + 0.028 * i), (0.020, 0.004, 0.0035), DARK, W(**{sh: 1}))


# ------------------------------------------------------------------------------------------------ hair
def curtain(z_bot, n=20, thick=0.016, flare=0.05, col=HAIR, a_open=0.78, wave=0.0):
    a0, a1 = -math.pi / 2 + a_open, 1.5 * math.pi - a_open
    hw = lambda z: wtable([(1.40, W(chest=0.55, neck=0.45)), (1.50, W(head=0.5, neck=0.5)), (1.58, W(head=1))], z)  # noqa: E731
    loops = []
    for j in range(8):
        s = j / 7
        lo, li = [], []
        for k in range(n):
            a = a0 + (a1 - a0) * k / (n - 1)
            zb = z_bot(a)
            z = 1.70 + (zb - 1.70) * s
            p = head_point(a, max(z, 1.60), 1.07, 0.012 + 0.004 * s)
            out = Vector((math.cos(a), math.sin(a), 0))
            fl = flare * smooth(1.60, 1.38, z) + 0.022 * max(0.0, math.sin(a)) * smooth(1.62, 1.40, z)
            fl += wave * math.sin(s * 11 + a * 2) * s + 0.0035 * math.sin(a * 17) * s
            po = Vector((p.x, p.y, z)) + out * fl
            lo.append(B.vert(po, HAIR if k % 3 else T("hair", 0.86), hw(z)))
            li.append(B.vert(po - out * thick, HAIR_D, hw(z)))
        loops.append(lo + li[::-1])
    B.grid(loops, True)
    f = B.face(loops[-1][::-1])
    if f:
        B.flat_faces.append(f)


def hair_long():
    ns["hair_shell"](1.802, 1.07, lambda t: 0.008 + 0.016 * (1 - t) ** 2, ns["hairline_short"], sides=22)
    curtain(lambda a: 1.44 - 0.085 * max(0.0, math.sin(a)) ** 0.7, wave=0.004)


def hair_bob():
    ns["hair_shell"](1.803, 1.075, lambda t: 0.009 + 0.016 * (1 - t) ** 2, ns["hairline_short"], sides=22)
    curtain(lambda a: 1.560 - 0.020 * max(0.0, math.sin(a)), flare=0.018, a_open=0.70)


def hair_side():
    """a side parting: the hair swept over to the left, short at the sides"""
    def line(a):
        s, c = math.sin(a), math.cos(a)
        return 1.662 + 0.062 * max(0.0, -s) ** 1.1 - 0.080 * max(0.0, s) ** 1.1 - 0.012 * max(0.0, c) * max(0.0, -s)
    ns["hair_shell"](1.812, 1.045, lambda t: 0.005 + 0.020 * (1 - t) ** 1.3, line, sides=24, tousle=0.006)
    pts = []
    for i in range(7):  # the quiff's roll along the front
        u = i / 6
        x = -0.052 + 0.112 * u
        pts.append((x, head_front(x, 1.735) + 0.006 - 0.014 * math.sin(math.pi * u), 1.752 + 0.020 * math.sin(math.pi * u * 0.9)))
    B.tube(pts, [0.008, 0.016, 0.021, 0.023, 0.021, 0.016, 0.007], 8, HAIR, W(head=1), ref=(0, 0, 1))


def hair_locs():
    ns["hair_shell"](1.800, 1.05, lambda t: 0.007 + 0.010 * (1 - t) ** 2, ns["hairline_tight"], sides=20, tousle=0.003)
    rnd = random.Random(3)
    n = 30
    for i in range(n):
        a = -math.pi / 2 + 0.72 + (2 * math.pi - 1.44) * i / (n - 1)
        back = max(0.0, math.sin(a))
        z1 = 1.50 - 0.09 * back + rnd.uniform(-0.03, 0.02)
        out = Vector((math.cos(a), math.sin(a), 0))
        z0 = 1.715 - 0.02 * (i % 3)
        path, ws = [], []
        for j in range(5):
            t = j / 4
            z = z0 + (z1 - z0) * t
            p = head_point(a + 0.03 * math.sin(i * 2.1 + 3 * t), max(z, 1.60), 1.03, 0.012 + 0.016 * math.sin(t * 2.2))
            path.append(Vector((p.x, p.y, z)) + out * (0.030 * smooth(1.60, 1.42, z)))
            ws.append(wtable([(1.42, W(chest=0.4, neck=0.6)), (1.50, W(head=0.5, neck=0.5)), (1.58, W(head=1))], z))
        B.tube(path, [0.0100, 0.0108, 0.0100, 0.0092, 0.0060], 5, HAIR if i % 2 else HAIR_D, ws, ref=(out.y, -out.x, 0))


def hair_ring():
    """a bald crown: hair round the sides and back"""
    n = 26
    a0, a1 = -math.pi / 2 + 1.10, 1.5 * math.pi - 1.10
    rows = []
    for zt, g in ((0.0, 0.001), (0.05, 0.007), (0.5, 0.0095), (0.92, 0.006), (1.0, 0.000)):
        row = []
        for k in range(n):
            a = a0 + (a1 - a0) * k / (n - 1)
            e = smooth(0, 0.12, min(k, n - 1 - k) / (n - 1))
            lo = ns["hairline_short"](a) + 0.012
            hi = 1.700 + 0.018 * max(0.0, math.sin(a))
            row.append(B.vert(head_point(a, lo + (hi - lo) * zt, 1.0, 0.0005 + g * (0.25 + 0.75 * e)), HAIR, W(head=1)))
        rows.append(row)
    B.grid(rows, False)


def beard():
    n, rows = 23, []
    for j, (t, g) in enumerate(((0.0, 0.0005), (0.12, 0.006), (0.45, 0.010), (0.78, 0.012), (1.0, 0.002))):
        row = []
        for k in range(n):
            a = math.radians(-88 + 176 * k / (n - 1))
            f = max(0.0, math.cos(a))
            top = 1.648 - 0.072 * smooth(0.10, 0.86, f)
            zb = 1.560 - 0.018 * f
            z = top + (zb - top) * t
            p = head_surface(a, max(z, 1.5455))
            out = Vector((math.sin(a), -math.cos(a), -0.25 * t)).normalized()
            row.append(B.vert(p + out * g + Vector((0, 0, min(0.0, z - 1.5455))), HAIR_D if j in (0, 4) else HAIR, W(head=1)))
        rows.append(row)
    B.grid(rows, False)
    for sx in (1, -1):  # moustache
        B.tube([(sx * 0.001, head_surface(0, 1.6035).y - 0.004, 1.6035), (sx * 0.013, head_surface(0.16, 1.6005).y - 0.004, 1.6015), (sx * 0.027, head_surface(0.36, 1.590).y - 0.002, 1.590)],
               [(0.0050, 0.0042), (0.0052, 0.0044), (0.0020, 0.0020)], 6, HAIR, W(head=1), ref=(0, 1, 0))


# ------------------------------------------------------------------------------------------------ head coverings
def hood_up(slot="top"):
    """a raised hood: arches over the head from the face opening to the back, a neck gusset into the collar"""
    C, D = T(slot), T(slot, 0.60)
    n = 15
    secs = [(-0.098, 0.090, 0.118, 1.672, 104), (-0.080, 0.104, 0.134, 1.672, 108), (-0.030, 0.112, 0.143, 1.668, 116), (0.030, 0.112, 0.141, 1.660, 124),
            (0.085, 0.098, 0.120, 1.648, 138), (0.125, 0.066, 0.084, 1.630, 156), (0.142, 0.022, 0.030, 1.615, 170)]
    outer, inner = [], []
    for y, rx, rz, zc, span in secs:
        ro, ri = [], []
        for k in range(n):
            t = math.radians(-span + 2 * span * k / (n - 1))
            p = Vector((rx * math.sin(t), y + 0.03 * (1 - math.cos(t)) * (y < 0), zc + rz * math.cos(t)))
            ro.append(B.vert(p, C, W(head=1) if p.z > 1.56 else W(head=0.6, neck=0.4)))
            q = Vector((p.x * 0.90, p.y + 0.004, zc + (p.z - zc) * 0.91))
            ri.append(B.vert(q, D, W(head=1) if q.z > 1.56 else W(head=0.6, neck=0.4)))
        outer.append(ro)
        inner.append(ri)
    B.grid(outer, False)
    B.grid(inner[:5][::-1], False)
    B.grid([inner[0], outer[0]], False)
    B.loft([((0, 0.020, 1.590), (0.094, 0, 0), (0, 0.098, 0), C, W(head=0.6, neck=0.4)), ((0, 0.016, 1.530), (0.080, 0, 0), (0, 0.084, 0), C, W(neck=0.8, chest=0.2)),
            ((0, 0.013, 1.450), (0.104, 0, 0), (0, 0.090, 0), C, W(chest=0.8, neck=0.2))], 16, cap0=False, cap1=False)


def hijab():
    C, D = T("hat"), T("hat", 0.72)
    c = Vector((0, 0.014, 1.655))
    n, rows = 26, []
    for j, (phi, g) in enumerate(((40, -0.002), (43, 0.005), (58, 0.006), (80, 0.007), (104, 0.008), (128, 0.009), (150, 0.008), (168, 0.006))):
        ph = math.radians(phi)
        row = []
        for k in range(n):
            t = 2 * math.pi * k / n
            fold = 0.0022 * math.sin(t * 5 + phi * 0.09)
            d = Vector((math.sin(ph) * math.cos(t), -math.cos(ph), math.sin(ph) * math.sin(t)))
            k_ = 1.08 if math.sin(t) < -0.3 else 1.0
            p = c + Vector((d.x * (0.088 + g + fold), d.y * (0.107 + g + fold), d.z * (0.131 + g + fold) * k_))
            row.append(B.vert(p, D if j == 0 else (C if (k + j) % 4 else T("hat", 0.90)), W(head=1)))
        rows.append(row)
    B.grid(rows, True)
    B.face(rows[-1])
    rings = []
    for i, (z, rx, ry, yc) in enumerate(((1.606, 0.070, 0.086, 0.010), (1.560, 0.070, 0.080, 0.008), (1.505, 0.078, 0.080, 0.008), (1.462, 0.112, 0.093, 0.008), (1.420, 0.150, 0.113, 0.006), (1.375, 0.172, 0.127, 0.002), (1.355, 0.172, 0.126, 0.002))):
        w = W(head=0.8, neck=0.2) if z > 1.58 else W(neck=0.7, head=0.3) if z > 1.53 else W(neck=0.5, chest=0.5) if z > 1.48 else W(chest=1)
        r = (lambda a, i=i: 1 + 0.018 * math.sin(a * 6 + i * 1.3))
        rings.append(((0, yc, z), (rx, 0, 0), (0, ry, 0), D if i == 6 else C, w, r))
    B.loft(rings, 20, cap0=False, cap1=False)


# ------------------------------------------------------------------------------------------------ coats
def coat_w(co):
    if co.z > 0.94:
        return torso_w(co.z)
    return ns["flare_w"](co, 1.03, 0.5, 0.86)


def coat(rows, gap, colours, inner=True, lapel=0.0, collar=0.0, sleeve_grow=0.012, cuff=None, n=26, quilt=None, thick=0.007):
    """An open coat: a shell from rows (z, rx, ry, yc) with a front gap(z) (m either side of the middle), its lining, the
    inner layer showing between the edges, lapels, collar, sleeves."""
    lin_, loops_o, loops_i = T("top", 0.55), [], []
    for (z, rx, ry, yc), col in zip(rows, colours):
        g = gap(z)
        half = math.asin(min(0.95, max(0.02, g) / rx))
        lo, li = [], []
        for k in range(n + 1):
            a = -math.pi / 2 + half + (2 * math.pi - 2 * half) * k / n
            q = 1 + (quilt(z, a) if quilt else 0.0)
            lo.append(B.vert((rx * q * math.cos(a), yc + ry * q * math.sin(a), z), col, coat_w))
            li.append(B.vert(((rx - thick) * math.cos(a), yc + (ry - thick) * math.sin(a), z), lin_, coat_w))
        loops_o.append(lo)
        loops_i.append(li)
    B.grid(loops_o, False)
    B.grid([l[::-1] for l in loops_i], False)
    B.grid([loops_i[0], loops_o[0]], False)
    for e in (0, n):  # the front edges
        a = [l[e] for l in loops_o]
        b = [l[e] for l in loops_i]
        B.grid([a, b] if e == 0 else [b, a], False)
    if inner:
        body = [r for r in ns["TEE_BODY"]]
        lo = []
        for z, rx, ry, yc in [(0.90, 0.176, 0.117, 0.006)] + body + [(1.462, 0.080, 0.070, 0.013)]:
            lo.append([B.vert(((rx + 0.002) * math.cos(a), yc + (ry + 0.002) * math.sin(a), z), T("inner"), torso_w(z)) for a in (-math.pi / 2 + (k / 10 - 0.5) * 2.3 for k in range(11))])
        B.grid(lo, False)
        ns["collar_ring"](1.466, 0.074, 0.067, 0.013, T("inner", 0.9), tube=0.009)
    if lapel:
        for sx in (1, -1):
            pts = [(0.012, 1.10), (0.055 + lapel, 1.335), (0.044 + lapel, 1.350), (0.078 + lapel * 0.8, 1.385), (0.070, 1.470), (0.050, 1.462)]
            rr = [(z, rx, ry, yc) for z, rx, ry, yc in rows]
            poly = [(sx * x, front_of(rr, x, z, 0.004), z) for x, z in pts]
            ns["slab"](poly, (0, -0.004, 0), T("top", 0.90), W(chest=1))
    if collar:
        z1 = 1.455 + collar
        B.loft([((0, 0.018, 1.440), (0.112, 0, 0), (0, 0.092, 0), T("top", 0.92), W(chest=0.9, neck=0.1)),
                ((0, 0.020, z1), (0.090, 0, 0), (0, 0.082, 0), T("top", 0.92), W(chest=0.5, neck=0.5)),
                ((0, 0.020, z1), (0.080, 0, 0), (0, 0.072, 0), T("top", 0.7), W(chest=0.5, neck=0.5)),
                ((0, 0.018, 1.450), (0.074, 0, 0), (0, 0.068, 0), T("top", 0.6), W(chest=0.7, neck=0.3))], 16, cap0=False, cap1=False)
    for s, sx in (("L", 1), ("R", -1)):
        if quilt:
            ts = [i * 0.42 for i in range(22)]
            ns["sleeve"](s, sx, ts, lambda t: 1.0 + 0.10 * abs(math.sin(math.pi * t / 0.84)), [TOP] * 22, grow=sleeve_grow)
        else:
            ns["sleeve"](s, sx, range(10), 1.0, [TOP] * 8 + [cuff or TOP] * 2, grow=sleeve_grow)


def rows_to(z_hem, grow, flare=0.0):
    rows = [(z, rx + grow, ry + grow, yc) for z, rx, ry, yc in TORSO if z > 0.93]
    low = [z for z in (0.94, 0.86, 0.76, 0.66, 0.56, 0.46) if z > z_hem + 0.03] + [z_hem]
    out = []
    for z in low[::-1]:
        t = (0.94 - z) / 0.5
        out.append((z, 0.180 + grow + flare * t, 0.121 + grow + flare * t * 1.15, 0.006 - 0.004 * t))
    return out + rows[:-1] + [(1.470, 0.092, 0.080, 0.014)]


def buttons(rows, zs, x=0.0, colour=DARK):
    for z in zs:
        B.box((x, front_of(rows, abs(x), z, 0.004), z), (0.008, 0.003, 0.008), colour, coat_w)


def pocket_flaps(rows, z, w=0.040, col=None):
    for sx in (1, -1):
        x = sx * 0.108
        B.box((x, front_of(rows, abs(x), z, 0.003), z), (w, 0.004, 0.012), col or T("top", 0.86), coat_w, rot=Matrix.Rotation(math.radians(sx * 38), 3, "Z"))


def top_coat():
    rows = rows_to(0.60, 0.022, 0.030)
    coat(rows, lambda z: 0.012 + 0.052 * smooth(1.10, 1.44, z), [T("top", 0.92)] + [TOP] * (len(rows) - 1), lapel=0.020, collar=0.045, sleeve_grow=0.014)
    buttons(rows, (1.07, 0.96, 0.85), 0.030)
    pocket_flaps(rows, 0.93)


def top_blazer():
    rows = rows_to(0.80, 0.013, 0.012)
    coat(rows, lambda z: 0.030 - 0.026 * smooth(0.90, 1.05, z) + 0.052 * smooth(1.08, 1.42, z), [TOP] * len(rows), lapel=0.012, collar=0.022, sleeve_grow=0.006)
    buttons(rows, (1.06, 0.98), 0.012)
    pocket_flaps(rows, 0.96)
    # shirt collar and tie
    for sx in (1, -1):
        ns["slab"]([(sx * 0.004, front_of(ns["SHIRT"], 0.004, 1.462, 0.010), 1.470), (sx * 0.045, front_of(ns["SHIRT"], 0.045, 1.425, 0.006), 1.428), (sx * 0.058, front_of(ns["SHIRT"], 0.058, 1.455, 0.004), 1.466)], (0, -0.003, 0), T("inner", 0.95), W(chest=0.8, neck=0.2))
    B.tube([(0, front_of(ns["SHIRT"], 0, z, o), z) for z, o in ((1.458, 0.010), (1.432, 0.010), (1.428, 0.007), (1.300, 0.008), (1.140, 0.009), (1.105, 0.008))],
           [(0.016, 0.006), (0.010, 0.006), (0.010, 0.004), (0.020, 0.004), (0.028, 0.004), (0.004, 0.003)], 6, T("accent"), [W(chest=1)] * 4 + [W(chest=0.4, spine=0.6)] * 2, ref=(0, 1, 0))


def top_labcoat():
    rows = rows_to(0.52, 0.018, 0.024)
    coat(rows, lambda z: 0.055 + 0.012 * smooth(1.0, 1.42, z), [TOP] * len(rows), lapel=0.010, collar=0.024, sleeve_grow=0.009)
    pocket_flaps(rows, 0.92, 0.052, T("top", 0.93))
    B.box((0.088, front_of(rows, 0.088, 1.29, 0.003), 1.29), (0.030, 0.003, 0.036), T("top", 0.94), W(chest=1))
    for i, c in enumerate((lin("#2C56B8"), DARK)):
        B.box((0.078 + 0.014 * i, front_of(rows, 0.085, 1.33, 0.006), 1.332), (0.003, 0.003, 0.018), c, W(chest=1))


def top_puffer():
    rows = []
    zs = [0.800 + 0.0275 * i for i in range(25)]
    for z in zs:
        rx, ry, yc = interp(TORSO, max(z, 0.92))
        rows.append((z, rx + 0.030, ry + 0.032, yc))
    rows = [r for r in rows if r[0] < 1.40] + [(1.425, 0.150, 0.118, 0.012), (1.455, 0.112, 0.096, 0.014)]
    q = lambda z, a: 0.045 * abs(math.sin(math.pi * (z - 0.80) / 0.0825)) - 0.030  # noqa: E731
    coat(rows, lambda z: 0.006, [TOP] * len(rows), inner=False, collar=0.070, sleeve_grow=0.022, n=22, quilt=q)
    B.tube([(0, front_of(rows, 0.006, z, -0.004), z) for z in zs[::3] + [1.45]], [(0.009, 0.004)] * (len(zs[::3]) + 1), 4, T("top", 0.7), [coat_w(Vector((0, 0, z))) for z in zs[::3] + [1.45]], ref=(0, 1, 0))


def top_raincoat():
    rows = rows_to(0.74, 0.024, 0.030)
    coat(rows, lambda z: 0.005, [T("top", 0.9)] + [TOP] * (len(rows) - 1), inner=False, collar=0.030, sleeve_grow=0.016, cuff=T("top", 0.86))
    B.tube([(0.012, front_of(rows, 0.012, z, 0.003), z) for z in (0.76, 0.90, 1.05, 1.20, 1.35, 1.45)], [(0.020, 0.003)] * 6, 4, T("top", 0.9), [coat_w(Vector((0, 0, z))) for z in (0.76, 0.90, 1.05, 1.20, 1.35, 1.45)], ref=(0, 1, 0))
    buttons(rows, (0.84, 1.00, 1.16, 1.32), 0.012, METAL)
    pocket_flaps(rows, 0.94, 0.048)


def top_hoodie_plain():
    keep = ns["wordmark"]
    ns["wordmark"] = lambda *a, **k: None
    student("part_hoodie")()
    ns["wordmark"] = keep


def top_sweater():
    ns["torso_loft"](TORSO, [ns["RIB"], ns["RIB"], TOP] + [TOP] * 8)
    ns["collar_ring"](1.466, 0.080, 0.070, 0.014, ns["RIB"], tube=0.013)
    for s, sx in (("L", 1), ("R", -1)):
        ns["sleeve"](s, sx, range(10), 1.0, [TOP] * 8 + [ns["RIB"], ns["RIB"]])


def top_tank():
    """a running singlet: bare shoulders and arms"""
    rows = ns["TEE"][:-4] + [(1.385, 0.128, 0.092, 0.010), (1.430, 0.092, 0.076, 0.012), (1.452, 0.070, 0.064, 0.013)]
    rows = [r for r in rows if r[0] < 1.36 or r[0] >= 1.385]
    ns["torso_loft"](rows, [ns["RIB"], ns["RIB"]] + [TOP] * (len(rows) - 2))
    for s, sx in (("L", 1), ("R", -1)):
        ts = [0.0, 0.6, 1.2, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0]
        ns["sleeve"](s, sx, ts, lambda t: 0.84 - 0.04 * (t / 9), [SKIN] * len(ts), sides=11)


def leg_part(rk, z_bot=None, colours=None, hip=1.0):
    ns["pelvis"](ns["DENIM"], hip)
    for s, sx in (("L", 1), ("R", -1)):
        zs = [0.950, 0.880, 0.800, 0.720, 0.640, 0.565, 0.505, 0.450, 0.380, 0.300, 0.220, 0.150, 0.118, 0.112, 0.080]
        zs = [z for z in zs if z_bot is None or z >= z_bot]
        ns["leg_tube"](s, sx, zs, rk, [ns["DENIM"] if z > 0.115 else ns["DENIM_D"] for z in zs])


def skirt(z_hem, rows, legs):
    w = lambda co: ns["flare_w"](co, 1.0, z_hem)  # noqa: E731
    pl = lambda a: 1 + 0.030 * math.sin(a * 9)  # noqa: E731
    n = len(rows)
    rings = [((0, yc, z), (rx, 0, 0), (0, ry, 0), ns["DENIM"] if i > 0 else ns["DENIM_D"], w, (lambda a, k=1 - i / n: 1 + 0.045 * k * math.sin(a * 9))) for i, (z, rx, ry, yc) in enumerate(rows)]
    rings.insert(0, ((0, rows[0][3], rows[0][0] + 0.004), (rows[0][1] - 0.010, 0, 0), (0, rows[0][2] - 0.010, 0), ns["DENIM_D"], w))
    B.loft(rings, 26, cap0=False, cap1=True)
    legs()


def long_skirt():
    def legs():
        for s, sx in (("L", 1), ("R", -1)):
            ns["bare_leg"](s, sx, 0.42)
    skirt(0.27, [(0.270, 0.262, 0.236, -0.004), (0.42, 0.246, 0.212, -0.004), (0.56, 0.228, 0.182, -0.002), (0.70, 0.206, 0.152, 0.0), (0.82, 0.182, 0.126, 0.003), (0.93, 0.162, 0.104, 0.006), (1.0, 0.142, 0.094, 0.006)], legs)


# ------------------------------------------------------------------------------------------------ things worn
def headphones():
    B.tube([(0.101 * math.cos(t), 0.014 + 0.012 * math.sin(t), 1.668 + 0.150 * math.sin(t)) for t in (math.radians(12 + 156 * i / 12) for i in range(13))], [(0.006, 0.011)] * 13, 6, T("bag"), W(head=1), ref=(0, 1, 0))
    for sx in (1, -1):
        r = Matrix.Rotation(math.radians(90), 3, "Y")
        B.loft([((sx * x, 0.014, 1.650), (0, 0.030 * k, 0), (0, 0, 0.037 * k), c, W(head=1)) for x, k, c in ((0.080, 0.80, DARK), (0.086, 1.0, DARK), (0.096, 1.0, T("bag")), (0.107, 0.92, T("bag")), (0.111, 0.6, T("bag", 0.85)))], 12)
        del r


def scarf():
    S = T("scarf")
    B.loft([((0, 0.008, z), (rx, 0, 0), (0, ry, 0), c, W(chest=0.35, neck=0.65), (lambda a, i=i: 1 + 0.035 * math.sin(a * 5 + i * 2.2))) for i, (z, rx, ry, c) in enumerate((
        (1.452, 0.088, 0.082, T("scarf", 0.7)), (1.462, 0.106, 0.100, S), (1.488, 0.112, 0.104, S), (1.512, 0.104, 0.098, T("scarf", 0.85)), (1.532, 0.100, 0.094, S), (1.556, 0.086, 0.082, S), (1.552, 0.070, 0.068, T("scarf", 0.6))))], 18, cap0=False, cap1=False)
    for x0, x1, z1 in ((0.045, 0.060, 1.13), (0.020, 0.012, 1.20)):
        pts = [(x0 + (x1 - x0) * t, front_of(TORSO, x0, max(1.0, 1.47 + (z1 - 1.47) * t), 0.024), 1.47 + (z1 - 1.47) * t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        B.tube(pts, [(0.026, 0.009), (0.034, 0.010), (0.036, 0.009), (0.037, 0.008), (0.036, 0.007)], 6, [S, S, S, T("scarf", 0.8), S], [torso_w(p[2]) for p in pts], ref=(0, 1, 0))


def straps(col, x=0.095, grow=0.016, w=0.017):
    for sx in (1, -1):
        pts, ws = [], []
        for z, xx in ((1.05, x + 0.045), (1.12, x + 0.020), (1.22, x), (1.32, x - 0.004), (1.40, x - 0.012)):
            pts.append((sx * xx, front_of(TORSO, xx, z, grow), z))
            ws.append(torso_w(z))
        pts += [(sx * (x - 0.012), -0.020, 1.462), (sx * (x - 0.008), 0.055, 1.460), (sx * (x - 0.004), 0.118, 1.405)]
        ws += [W(chest=1)] * 3
        B.tube(pts, [(w, 0.0045)] * len(pts), 6, col, ws, ref=(0, 1, 0.35))


def backpack():
    C, D = T("bag"), T("bag", 0.78)
    w = W(chest=0.85, spine=0.15)
    secs = [(0.965, 0.125, 0.045), (0.985, 0.146, 0.068), (1.10, 0.152, 0.080), (1.26, 0.146, 0.076), (1.375, 0.126, 0.062), (1.430, 0.090, 0.040), (1.442, 0.040, 0.018)]
    se = lambda e: (lambda a: 1 / (abs(math.cos(a)) ** e + abs(math.sin(a)) ** e) ** (1 / e))  # noqa: E731
    B.loft([((0, 0.120 + d, z), (hw, 0, 0), (0, d + 0.012, 0), C, w, se(3.6)) for z, hw, d in secs], 16)
    B.loft([((0, 0.262 + d, z), (hw, 0, 0), (0, d + 0.012, 0), D if i in (0, 4) else C, w, se(3.4)) for i, (z, hw, d) in enumerate(((1.000, 0.098, 0.004), (1.012, 0.110, 0.016), (1.10, 0.112, 0.021), (1.180, 0.108, 0.016), (1.195, 0.092, 0.002)))], 14)
    B.tube([(x, 0.252 + 0.016 * math.cos(x * 9), 1.272 + 0.030 * math.cos(x * 12)) for x in (-0.12, -0.08, -0.04, 0, 0.04, 0.08, 0.12)], [0.004] * 7, 4, D, w, ref=(0, 1, 0))
    B.tube([(-0.030, 0.150, 1.436), (-0.022, 0.158, 1.474), (0.022, 0.158, 1.474), (0.030, 0.150, 1.436)], [0.006] * 4, 5, D, w, ref=(0, 1, 0))
    for sx in (1, -1):  # bottle pocket
        B.loft([((sx * 0.160, 0.195, z), (0.028, 0, 0), (0, 0.040, 0), D, w) for z in (0.985, 1.085)], 8)
    B.tube([(0.163, 0.195, 1.05), (0.163, 0.195, 1.150), (0.163, 0.195, 1.165), (0.163, 0.195, 1.190)], [0.026, 0.026, 0.014, 0.014], 8, T("accent"), w, ref=(0, 1, 0))
    straps(D)


def tote():
    """a canvas bag from the left shoulder"""
    C, D = T("bag"), T("bag", 0.85)
    w = W(hips=0.5, spine=0.5)
    B.loft([((0.262, 0.030, z), (0.030 * k, 0, 0), (0, 0.155 * (0.92 + 0.08 * k), 0), c, w, (lambda a: 1 / (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** 0.25)) for z, k, c in ((0.720, 0.7, D), (0.728, 1.0, D), (0.86, 1.25, C), (1.02, 1.05, C), (1.045, 0.8, D))], 14)
    for y in (-0.045, 0.100):
        B.tube([(0.262, y, 1.035), (0.225, y * 0.8, 1.20), (0.186, y * 0.55, 1.36), (0.150, y * 0.25 + 0.01, 1.468), (0.110, 0.012, 1.476)], [(0.011, 0.0035)] * 5, 4, D, [w, W(chest=0.6, spine=0.4), W(chest=1), W(chest=1), W(chest=1)], ref=(1, 0, 0.3))


def lanyard():
    for sx in (1, -1):
        pts = [(sx * 0.072, 0.020, 1.476), (sx * 0.062, front_of(TORSO, 0.062, 1.42, 0.010), 1.42), (sx * 0.030, front_of(TORSO, 0.030, 1.27, 0.010), 1.27), (sx * 0.004, front_of(TORSO, 0.004, 1.16, 0.012), 1.16)]
        B.tube(pts, [(0.006, 0.002)] * 4, 4, T("accent"), [W(chest=0.8, neck=0.2), W(chest=1), W(chest=1), W(chest=0.4, spine=0.6)], ref=(0, 1, 0))
    y = front_of(TORSO, 0, 1.11, 0.014)
    B.box((0, y, 1.110), (0.028, 0.0025, 0.042), WHITE, W(spine=1))
    B.box((0, y - 0.003, 1.122), (0.016, 0.001, 0.017), T("accent"), W(spine=1))


# ------------------------------------------------------------------------------------------------ things held (in the hand's rest pose: "up" is -Y)
HR = W(hand_R=1)
PALM = Vector((-0.222, -0.010, 0.795))  # the right palm: what it holds goes through here


def cup():
    c = PALM + Vector((0.012, 0, 0))
    B.loft([((c.x, y, c.z), (r, 0, 0), (0, 0, -r), col, HR) for y, r, col in ((0.052, 0.027, WHITE), (0.020, 0.030, WHITE), (0.018, 0.0335, T("prop")), (-0.032, 0.037, T("prop")), (-0.034, 0.0345, WHITE), (-0.056, 0.036, WHITE), (-0.057, 0.039, DARK), (-0.066, 0.038, DARK), (-0.070, 0.031, DARK))], 12)


def phone():
    c = Vector((-0.2255, -0.010, 0.752))
    B.box(c, (0.0042, 0.036, 0.075), DARK, HR)
    B.box(c + Vector((0.0046, 0, 0)), (0.0004, 0.0335, 0.071), SCREEN, HR)


def sandwich():
    c = Vector((-0.212, -0.020, 0.748))
    for x, col, k in ((-0.016, BREAD, 1.0), (-0.004, LEAF, 1.06), (0.003, HAM, 1.02), (0.015, BREAD, 1.0)):
        B.loft([((c.x + x + dx, c.y, c.z), (0, 0.040 * k * kk, 0), (0, 0, 0.052 * k * kk), col, HR) for dx, kk in ((-0.0065, 0.9), (-0.003, 1.0), (0.003, 1.0), (0.0065, 0.9))], 9)


def umbrella():
    x, z = PALM.x - 0.004, PALM.z
    B.tube([(x, 0.095, z), (x, 0.060, z), (x, 0.058, z), (x, -0.86, z)], [0.012, 0.012, 0.0055, 0.005], 6, [DARK, DARK, METAL, METAL], HR, ref=(1, 0, 0))
    n, R = 24, 0.56
    for side in (0, 1):
        rows = []
        for r, y in ((0.02, -0.850), (0.20, -0.828), (0.38, -0.762), (0.50, -0.680), (R, -0.612)):
            row = []
            for k in range(n):
                a = 2 * math.pi * k / n
                rib = (k % 3 == 0)
                rr = r * (1.0 if rib else 0.955 if r > 0.3 else 1.0)
                row.append(B.vert((x + rr * math.cos(a), y + (0.0 if rib else -0.012 * r / R) + 0.004 * side, z + rr * math.sin(a)), T("prop", (1.0 if not side else 0.55) * (1.0 if (k // 3) % 2 else 0.94)), HR))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for k in range(n):
                k2 = (k + 1) % n
                q = [a[k], a[k2], b[k2], b[k]]
                B.face(q if side else q[::-1])
    B.tube([(x, -0.845, z), (x, -0.900, z)], [0.007, 0.003], 5, METAL, HR, ref=(1, 0, 0))


def book():
    c = Vector((0.2300, -0.006, 0.770))
    w = W(hand_L=1)
    B.box(c, (0.0150, 0.085, 0.118), PAPER, w)
    for sx in (1, -1):
        B.box(c + Vector((sx * 0.0165, -0.002, 0)), (0.0016, 0.090, 0.122), T("prop"), w)
    B.box(c + Vector((-0.030, 0.010, 0.006)), (0.0100, 0.078, 0.105), T("prop", 0.6), w)


PA, PBW = W(prop_a=1), W(prop_b=1)


def laptop():
    B.box((0, 0, 0.009), (0.155, 0.108, 0.008), METAL, PA)
    B.box((0, 0.020, 0.0175), (0.135, 0.048, 0.0008), DARK, PA)
    B.box((0, -0.062, 0.0175), (0.045, 0.027, 0.0006), lin("#8E9196"), PA)
    r = Matrix.Rotation(math.radians(20), 3, "X")
    c = Vector((0, -0.108, 0.016)) + r @ Vector((0, 0, 0.105))
    B.box(c, (0.155, 0.0035, 0.105), METAL, PA, rot=r)
    B.box(c + r @ Vector((0, 0.0042, 0.002)), (0.146, 0.0004, 0.095), SCREEN, PA, rot=r)


def laptop_flip():
    """the screen faces the person: keys toward them (the person faces -Y)"""
    laptop()


def book_open():
    for sx in (1, -1):
        r = Matrix.Rotation(math.radians(-sx * 9), 3, "Y")
        B.box(Vector((sx * 0.078, 0, 0.014)), (0.076, 0.108, 0.007), PAPER, PA, rot=r)
        B.box(Vector((sx * 0.080, 0, 0.003)), (0.082, 0.114, 0.002), T("prop"), PA, rot=r)


def disc():
    B.loft([((0, 0, z), (r, 0, 0), (0, r, 0), c, PBW) for z, r, c in ((-0.014, 0.128, T("prop", 0.8)), (-0.012, 0.136, T("prop")), (0.004, 0.134, T("prop")), (0.012, 0.118, T("prop")), (0.0135, 0.075, T("prop")), (0.014, 0.074, T("accent")), (0.0145, 0.040, T("accent")))], 18)


def cane():
    B.tube([(0, 0, 0.0), (0, 0, 0.03), (0, 0, 0.031), (0, 0, 0.76)], [0.012, 0.012, 0.0085, 0.0100], 7, [RUBBER, RUBBER, T("prop"), T("prop")], PA, ref=(0, 1, 0))
    B.tube([(0, 0, 0.755), (0, 0.004, 0.785), (0, -0.030, 0.800), (0, -0.075, 0.796)], [0.0105, 0.0125, 0.0125, 0.0095], 7, T("prop"), PA, ref=(1, 0, 0))


def wheelchair():
    F = T("prop")
    seat = clips.CHAIR
    B.box((0, -0.010, seat - 0.018), (0.215, 0.215, 0.018), DARK, PA)
    B.box((0, 0.205, seat + 0.215), (0.205, 0.012, 0.190), DARK, PA, rot=Matrix.Rotation(math.radians(8), 3, "X"))
    for sx in (1, -1):
        x = sx * 0.228
        B.tube([(x, -0.215, seat - 0.02), (x, 0.200, seat - 0.02), (x, 0.235, seat + 0.42), (x, 0.330, seat + 0.440)], [0.0115] * 4, 6, [F, F, F, RUBBER], PA, ref=(1, 0, 0))
        B.tube([(x, -0.215, seat - 0.02), (x * 0.90, -0.360, 0.330), (x * 0.62, -0.470, 0.130), (x * 0.60, -0.560, 0.118)], [0.0110] * 4, 6, F, PA, ref=(1, 0, 0))
        B.tube([(x, 0.02, clips.WHEEL_R), (x, 0.02, seat - 0.02)], [0.011] * 2, 6, F, PA, ref=(1, 0, 0))
        B.tube([(x, -0.215, seat - 0.02), (x, -0.255, 0.155)], [0.011] * 2, 6, F, PA, ref=(1, 0, 0))
        # caster
        B.loft([((x + dx, -0.275, 0.070), (0, 0.069 * k, 0), (0, 0, 0.069 * k), c, PA) for dx, k, c in ((-0.014, 0.8, RUBBER), (-0.012, 1, RUBBER), (0.012, 1, RUBBER), (0.014, 0.8, RUBBER))], 11)
        B.box((x, 0.0, seat + 0.095), (0.012, 0.135, 0.012), DARK, PA)
        B.tube([(x, 0.10, seat - 0.02), (x, 0.10, seat + 0.09)], [0.009] * 2, 5, F, PA, ref=(1, 0, 0))
    B.box((0, -0.530, 0.122), (0.135, 0.062, 0.008), DARK, PA, rot=Matrix.Rotation(math.radians(-10), 3, "X"))
    # wheels: on the free bone at the axle (its rest is the origin), turned by the runtime
    for sx in (1, -1):
        for r, t, dx, c in ((clips.WHEEL_R - 0.012, 0.0125, 0.0, RUBBER), (clips.WHEEL_R - 0.035, 0.0070, 0.026, METAL)):
            loops = []
            for i in range(24):
                a = 2 * math.pi * i / 24
                rad = Vector((0, math.cos(a), math.sin(a)))
                loops.append([B.vert(Vector((sx * (0.268 + dx), 0, 0)) + rad * (r + t * math.cos(b)) + Vector((t * math.sin(b), 0, 0)), c, PBW) for b in (math.radians(45 + 72 * k) for k in range(5))])
            loops.append(loops[0])
            B.grid(loops, True)
        for i in range(12):
            a = math.pi * i / 12 * 2
            d = Vector((0, math.cos(a), math.sin(a)))
            B.tube([Vector((sx * 0.274, 0, 0)) + d * 0.022, Vector((sx * 0.268, 0, 0)) + d * (clips.WHEEL_R - 0.018)], [0.0022, 0.0022], 3, METAL, PBW, ref=(1, 0, 0), cap0=False, cap1=False)
        B.loft([((sx * (0.268 + dx), 0, 0), (0, 0.028, 0), (0, 0, 0.028), METAL, PBW) for dx in (-0.022, 0.022)], 9)


def leash():
    """a strip in a space of its own: x = side of the strap, z = 0 at the hand .. 1 at the collar (the vertex shader hangs it)"""
    rows = []
    for i in range(15):
        z = i / 14
        rows.append([B.vert((0.004 * math.cos(b), 0.004 * math.sin(b), z), T("scarf"), W(hand_L=1)) for b in (math.radians(90 * k) for k in range(4))])
    B.grid(rows, True)


# ------------------------------------------------------------------------------------------------ dogs
def dog(ears, tail, chunky=1.0, coat_len=0.0, muzzle=1.0):
    A, Bc = T("dogA"), T("dogB")
    g = coat_len
    body = [(0.335, 0.515, 0.045, 0.055), (0.300, 0.500, 0.085, 0.095), (0.220, 0.490, 0.103, 0.112), (0.100, 0.490, 0.098, 0.108), (-0.020, 0.478, 0.108, 0.126), (-0.130, 0.478, 0.112, 0.138), (-0.210, 0.505, 0.095, 0.120), (-0.262, 0.545, 0.070, 0.088)]

    def bw(y):
        t = smooth(0.20, -0.02, y)
        return W(d_hips=1 - t, d_chest=t) if y > -0.20 else W(d_chest=0.75, d_neck=0.25)
    under = lambda a: 1.0  # noqa: E731
    rings = []
    for y, z, rx, rz in body:
        rings.append(((0, y, z), ((rx + g) * chunky, 0, 0), (0, 0, (rz + g)), A, bw(y), under))
    loops = B.loft(rings, 11, start_angle=0.0)
    for lp in loops:  # the belly and chest in the second colour
        c = sum((v.co.z for v in lp), 0) / len(lp)
        for v in lp:
            if v.co.z < c - 0.055:
                slot, shade = SLOTS["dogB"], 1.0
                v[B.l_slot], v[B.l_shade] = slot, shade
    B.tube([(0, -0.215, 0.525), (0, -0.290, 0.600), (0, -0.345, 0.680)], [((0.082 + g) * chunky, 0.092 + g), ((0.068 + g) * chunky, 0.076 + g), (0.058 + g, 0.064 + g)], 9, A, [W(d_chest=0.5, d_neck=0.5), W(d_neck=1), W(d_neck=0.5, d_head=0.5)], ref=(0, 1, 0))
    hd = W(d_head=1)
    m = muzzle
    B.loft([((0, y, z), (rx, 0, 0), (0, 0, rz), c, hd) for y, z, rx, rz, c in (
        (-0.300, 0.715, 0.040, 0.045, A), (-0.325, 0.722, 0.064 + g, 0.064 + g, A), (-0.375, 0.728, 0.069 + g, 0.066 + g, A), (-0.420, 0.720, 0.056, 0.055, A), (-0.445, 0.704, 0.036, 0.039, Bc),
        (-0.445 - 0.045 * m, 0.694, 0.031, 0.032, Bc), (-0.445 - 0.085 * m, 0.692, 0.025, 0.026, Bc), (-0.445 - 0.100 * m, 0.694, 0.013, 0.015, Bc))], 11, start_angle=0.0)
    ty = -0.445 - 0.098 * m
    B.ellipsoid((0, ty, 0.708), (0.014, 0.010, 0.010), DARK, hd, rings=4, sides=6)
    for sx in (1, -1):
        B.ellipsoid((sx * 0.037, -0.425, 0.741), (0.0085, 0.0070, 0.0095), DARK, hd, rings=4, sides=6)
        ew = W(d_ear=0.8, d_head=0.2)
        if ears == "up":
            B.tube([(sx * 0.044, -0.345, 0.770), (sx * 0.052, -0.345, 0.815), (sx * 0.057, -0.350, 0.858)], [(0.028, 0.011), (0.020, 0.008), (0.003, 0.003)], 6, [A, A, T("dogA", 0.7)], ew, ref=(0, 1, 0))
        else:
            B.tube([(sx * 0.050, -0.345, 0.775), (sx * 0.080, -0.350, 0.760), (sx * 0.092, -0.358, 0.705), (sx * 0.088, -0.365, 0.655)], [(0.022, 0.008), (0.030, 0.009), (0.034, 0.008), (0.012, 0.006)], 6, T("dogA", 0.72), ew, ref=(0, 1, 0))
    # collar
    B.loft([((0, -0.300 - 0.012 * k, 0.622 + 0.014 * k), ((0.071 + g), 0, 0), (0, 0.060, 0.050), T("scarf"), W(d_neck=1)) for k in (-1, 1)], 11, cap0=False, cap1=False)
    # legs
    for s, sx in (("L", 1), ("R", -1)):
        x = sx * 0.075 * chunky
        f1, f2, f3 = (W(**{f"d_fore{i}_{s}": 1}) for i in (1, 2, 3))
        B.tube([(x, -0.180, 0.505), (x, -0.190, 0.420), (x, -0.158, 0.270), (x, -0.168, 0.150), (x, -0.176, 0.060)], [(0.040 + g, 0.058 + g), (0.036 + g, 0.046 + g), 0.028 + g, 0.021 + g * 0.6, 0.021], 7,
               [A, A, A, Bc, Bc], [W(**{f"d_fore1_{s}": 0.6, "d_chest": 0.4}), f1, W(**{f"d_fore1_{s}": 0.5, f"d_fore2_{s}": 0.5}), f2, W(**{f"d_fore2_{s}": 0.4, f"d_fore3_{s}": 0.6})], ref=(0, 1, 0))
        B.ellipsoid((x, -0.196, 0.026), (0.028, 0.042, 0.026), Bc, f3, rings=4, sides=7)
        h1, h2, h3, h4 = W(**{f"d_hind1_{s}": 1}), W(**{f"d_hind2_{s}": 1}), W(**{f"d_hind3_{s}": 1}), W(**{f"d_paw_{s}": 1})
        B.tube([(x, 0.245, 0.520), (x, 0.235, 0.430), (x, 0.205, 0.285), (x, 0.262, 0.200), (x, 0.300, 0.142), (x, 0.280, 0.050)], [(0.044 + g, 0.075 + g), (0.044 + g, 0.066 + g), (0.032 + g, 0.040 + g), 0.024 + g * 0.6, 0.021, 0.020], 7,
               [A, A, A, A, Bc, Bc], [W(**{f"d_hind1_{s}": 0.6, "d_hips": 0.4}), h1, W(**{f"d_hind1_{s}": 0.5, f"d_hind2_{s}": 0.5}), h2, W(**{f"d_hind2_{s}": 0.5, f"d_hind3_{s}": 0.5}), W(**{f"d_hind3_{s}": 0.4, f"d_paw_{s}": 0.6})], ref=(0, 1, 0))
        B.ellipsoid((x, 0.252, 0.026), (0.027, 0.042, 0.026), Bc, h4, rings=4, sides=7)
    r = {"thin": (0.020, 0.015, 0.012, 0.005), "bushy": (0.028, 0.048, 0.050, 0.010)}[tail]
    B.tube([(0, 0.315, 0.530), (0, 0.385, 0.545), (0, 0.470, 0.570), (0, 0.565, 0.625)], list(r), 7, [A, A, A, Bc], [W(d_tail1=0.7, d_hips=0.3), W(d_tail1=1), W(d_tail1=0.4, d_tail2=0.6), W(d_tail2=1)], ref=(1, 0, 0))


# ------------------------------------------------------------------------------------------------ far figures
def simple(level, what):
    """Levels 2 and 3: a whole person of ~220 / ~50 triangles on the same bones and colour slots."""
    n = 5 if level == 2 else 3
    if what == "base":
        rows = [(0.86, 0.176, 0.118, "top"), (1.10, 0.160, 0.107, "top"), (1.30, 0.173, 0.116, "top"), (1.40, 0.150, 0.100, "top"), (1.475, 0.060, 0.056, "top")]
        if level == 3:
            rows = [(0.86, 0.180, 0.125, "top"), (1.36, 0.185, 0.125, "top"), (1.47, 0.06, 0.06, "top")]
        B.loft([((0, 0.007, z), (rx, 0, 0), (0, ry, 0), T(c), hem_w(Vector((0, 0, z)))) for z, rx, ry, c in rows], 7 if level == 2 else 4, start_angle=-math.pi / 2 + (0 if level == 2 else math.pi / 4))
        for s, sx in (("L", 1), ("R", -1)):
            ua, fa, hd = W(**{f"upper_arm_{s}": 1}), W(**{f"forearm_{s}": 1}), W(**{f"hand_{s}": 1})
            el = W(**{f"upper_arm_{s}": 0.5, f"forearm_{s}": 0.5})
            if level == 2:
                B.tube([(sx * 0.165, 0.010, 1.420), (sx * 0.200, 0.011, 1.330), (sx * 0.233, 0.016, 1.130)], [0.040, 0.058, 0.049], n, T("top"), [W(chest=0.5, **{f"upper_arm_{s}": 0.5}), ua, el], cap1=False)
                B.tube([(sx * 0.233, 0.016, 1.130), (sx * 0.252, 0.004, 0.900)], [0.048, 0.040], n, T("sleeve"), [el, fa], cap0=False)
                B.tube([(sx * 0.254, 0.002, 0.905), (sx * 0.257, -0.004, 0.810), (sx * 0.256, -0.006, 0.725)], [(0.024, 0.030), (0.020, 0.042), (0.012, 0.030)], 5, T("hand"), [hd, hd, W(**{f"fingers_{s}": 1})], cap0=False)
            else:
                B.tube([(sx * 0.180, 0.010, 1.42), (sx * 0.233, 0.016, 1.130), (sx * 0.252, 0.004, 0.90)], [0.060, 0.056, 0.048], n, [T("top"), T("sleeve"), T("sleeve")], [ua, el, fa], cap0=False, cap1=False)
                B.tube([(sx * 0.252, 0.004, 0.90), (sx * 0.257, -0.004, 0.73)], [0.040, 0.030], n, T("hand"), [hd, hd], cap0=False)
            th, sh, ft = f"thigh_{s}", f"shin_{s}", f"foot_{s}"
            kn = W(**{th: 0.5, sh: 0.5})
            if level == 2:
                B.tube([(sx * 0.088, 0.006, 0.900), (sx * 0.094, 0.0, 0.740), (sx * 0.096, -0.008, 0.505)], [(0.080, 0.088), (0.078, 0.085), (0.061, 0.067)], n, T("bottom"), [W(hips=0.4, **{th: 0.6}), W(**{th: 1}), kn], cap1=False, cap0=False)
                B.tube([(sx * 0.096, -0.008, 0.505), (sx * 0.100, 0.010, 0.090)], [(0.060, 0.066), (0.053, 0.057)], n, T("shin"), [kn, W(**{sh: 1})], cap0=False)
                B.loft([((sx * 0.1, y, z), (hw, 0, 0), (0, 0, hh), T("shoes"), foot_w(s, y)) for y, z, hw, hh in ((0.080, 0.042, 0.040, 0.042), (0.0, 0.055, 0.050, 0.055), (-0.100, 0.036, 0.052, 0.036), (-0.182, 0.024, 0.030, 0.022))], n, start_angle=0.0)
            else:
                B.tube([(sx * 0.090, 0.004, 0.900), (sx * 0.096, -0.008, 0.505)], [0.088, 0.072], n, T("bottom"), [W(hips=0.4, **{th: 0.6}), kn], cap0=False, cap1=False)
                B.tube([(sx * 0.096, -0.008, 0.505), (sx * 0.100, 0.010, 0.060)], [0.072, 0.062], n, T("shin"), [kn, W(**{sh: 1})], cap0=False, cap1=False)
                B.tube([(sx * 0.1, 0.080, 0.040), (sx * 0.1, -0.180, 0.030)], [0.052, 0.040], n, T("shoes"), W(**{ft: 1}), ref=(0, 0, 1), cap0=False)
        if level == 2:
            B.loft([((0, 0.010, 1.44), (0.052, 0, 0), (0, 0.052, 0), SKIN, W(neck=1)), ((0, -0.008, 1.552), (0.046, 0, 0), (0, 0.050, 0), SKIN, W(neck=0.4, head=0.6)), ((0, -0.002, 1.610), (0.076, 0, 0), (0, 0.092, 0), SKIN, W(head=1)),
                    ((0, 0.005, 1.690), (0.080, 0, 0), (0, 0.100, 0), SKIN, W(head=1)), ((0, 0.010, 1.765), (0.050, 0, 0), (0, 0.066, 0), SKIN, W(head=1))], 8)
        else:
            B.loft([((0, 0.0, 1.46), (0.05, 0, 0), (0, 0.05, 0), SKIN, W(head=1)), ((0, -0.002, 1.600), (0.082, 0, 0), (0, 0.098, 0), SKIN, W(head=1)), ((0, 0.006, 1.740), (0.074, 0, 0), (0, 0.092, 0), SKIN, W(head=1))], 4, cap0=False)
    elif what == "hair":
        if level == 2:
            ns["hair_shell"](1.803, 1.08, lambda t: 0.010 + 0.012 * (1 - t), ns["hairline_short"], ts=(0.35, 0.7, 1.0), sides=8, colour=T("farHair"), tousle=0.0)
        else:
            B.loft([((0, 0.045, 1.60), (0.080, 0, 0), (0, 0.070, 0), T("farHair"), W(head=1)), ((0, 0.018, 1.700), (0.096, 0, 0), (0, 0.112, 0), T("farHair"), W(head=1)), ((0, 0.012, 1.795), (0.055, 0, 0), (0, 0.070, 0), T("farHair"), W(head=1))], 4, cap0=False)
    elif what == "hair_long":
        B.loft([((0, y, z), (rx, 0, 0), (0, ry, 0), T("farHair", 0.92), w) for z, rx, ry, y, w in ((1.40, 0.105, 0.040, 0.105, W(chest=0.5, neck=0.5)), (1.53, 0.105, 0.055, 0.070, W(neck=0.5, head=0.5)), (1.70, 0.094, 0.065, 0.055, W(head=1)))], 7 if level == 2 else 4)
    elif what == "skirt":
        B.loft([((0, 0.0, z), (rx, 0, 0), (0, ry, 0), T("bottom"), (lambda co: ns["flare_w"](co, 1.0, 0.5))) for z, rx, ry in ((0.50, 0.222, 0.178), (0.72, 0.196, 0.144), (0.92, 0.182, 0.122))], 9 if level == 2 else 5)
    elif what == "coat":
        B.loft([((0, 0.0, z), (rx, 0, 0), (0, ry, 0), T("top"), coat_w) for z, rx, ry in ((0.60, 0.222, 0.166), (0.78, 0.208, 0.148), (0.96, 0.190, 0.130))], 9 if level == 2 else 5)
    elif what == "pack":
        B.loft([((0, 0.195, z), (hw, 0, 0), (0, d, 0), T("bag"), W(chest=0.9, spine=0.1), (lambda a: 1 / (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** 0.25)) for z, hw, d in ((0.97, 0.13, 0.070), (1.10, 0.15, 0.095), (1.36, 0.13, 0.070), (1.44, 0.05, 0.03))], 8 if level == 2 else 4)
    elif what == "umbrella":
        x, z = PALM.x, PALM.z
        nn = 8 if level == 2 else 5
        for side in (0, 1):
            top = B.vert((x, -0.86, z), T("prop", 0.55 if side else 1), HR)
            rows = [[B.vert((x + r * math.cos(2 * math.pi * k / nn), y, z + r * math.sin(2 * math.pi * k / nn)), T("prop", 0.55 if side else 1), HR) for k in range(nn)] for r, y in ((0.33, -0.79), (0.56, -0.612))]
            for k in range(nn):
                k2 = (k + 1) % nn
                f = [top, rows[0][k], rows[0][k2]]
                B.face(f if side else f[::-1])
                q = [rows[0][k], rows[1][k], rows[1][k2], rows[0][k2]]
                B.face(q if side else q[::-1])
        B.tube([(x, 0.05, z), (x, -0.85, z)], [0.008, 0.007], 3, METAL, HR, ref=(1, 0, 0), cap0=False, cap1=False)
    elif what == "chair":
        B.box((0, -0.01, clips.CHAIR - 0.018), (0.215, 0.215, 0.02), DARK, PA)
        B.box((0, 0.21, clips.CHAIR + 0.215), (0.205, 0.014, 0.19), DARK, PA)
        for sx in (1, -1):
            loops = [[B.vert((sx * 0.268 + dx, r * math.cos(a), r * math.sin(a)), RUBBER, PBW) for dx, r in ((-0.014, 0.265), (-0.014, 0.30), (0.014, 0.30), (0.014, 0.265))] for a in (2 * math.pi * i / 12 for i in range(12))]
            B.grid(loops + [loops[0]], True)
    elif what == "dog":
        A, Bc = T("dogA"), T("dogB")
        k = 6 if level == 2 else 4
        B.loft([((0, y, z), (rx, 0, 0), (0, 0, rz), A, W(d_hips=1) if y > 0.1 else W(d_chest=1)) for y, z, rx, rz in ((0.33, 0.51, 0.06, 0.07), (0.12, 0.49, 0.10, 0.11), (-0.14, 0.48, 0.112, 0.138), (-0.26, 0.55, 0.07, 0.09))], k, start_angle=0.0)
        B.tube([(0, -0.22, 0.54), (0, -0.345, 0.70)], [0.080, 0.060], k, A, [W(d_chest=0.5, d_neck=0.5), W(d_neck=0.5, d_head=0.5)], ref=(0, 1, 0), cap0=False)
        B.loft([((0, y, z), (r, 0, 0), (0, 0, r), c, W(d_head=1)) for y, z, r, c in ((-0.31, 0.72, 0.055, A), (-0.39, 0.725, 0.068, A), (-0.45, 0.70, 0.035, Bc), (-0.54, 0.693, 0.020, Bc))], k, start_angle=0.0)
        for s, sx in (("L", 1), ("R", -1)):
            for pts, ws in ((((sx * 0.075, -0.185, 0.46), (sx * 0.075, -0.155, 0.26), (sx * 0.075, -0.19, 0.0)), ("fore1", "fore2", "fore3")), (((sx * 0.075, 0.24, 0.46), (sx * 0.075, 0.21, 0.27), (sx * 0.075, 0.29, 0.14), (sx * 0.075, 0.26, 0.0)), ("hind1", "hind2", "hind3", "paw"))):
                B.tube(pts, [0.045, 0.030, 0.022, 0.026][:len(pts)], 4 if level == 2 else 3, [A] + [Bc] * (len(pts) - 1), [W(**{(f"d_{w}_{s}" if w == "paw" else f"d_{w}_{s}"): 1}) for w in ws], ref=(1, 0, 0), cap0=False)
        B.tube([(0, 0.315, 0.53), (0, 0.44, 0.56), (0, 0.56, 0.62)], [0.022, 0.026, 0.006], 3, A, [W(d_tail1=1), W(d_tail1=0.4, d_tail2=0.6), W(d_tail2=1)], ref=(1, 0, 0), cap0=False)


# ------------------------------------------------------------------------------------------------ build them all
SK = dict(skin="skin", hand="skin")
part("head", part_head, "face", dict(skin="face"), ratio=0.17)
part("hands", part_hands, "skin", ratio=0.24, dens=1.0)
part("shoes_sneaker", lambda: part_shoes("sneaker"), "leather", ratio=0.22, dens=1.0)
part("shoes_boot", lambda: part_shoes("boot"), "leather", ratio=0.24, dens=1.0)
part("shoes_dress", lambda: part_shoes("dress"), "leather", ratio=0.30, dens=1.0)
for n_, f_ in (("hair_short", student("part_hair_short")), ("hair_buzz", student("part_hair_buzz")), ("hair_side", hair_side), ("hair_long", hair_long), ("hair_bob", hair_bob),
               ("hair_ponytail", student("part_hair_ponytail")), ("hair_curly", student("part_hair_curly")), ("hair_bun", student("part_hair_bun")), ("hair_locs", hair_locs),
               ("hair_ring", hair_ring), ("hair_pagh", student("part_hair_pagh")), ("beard", beard)):
    part(n_, f_, "hair", ratio=0.28)
part("hat_beanie", student("part_beanie", "hat_beanie"), "knit", ratio=0.3)
part("hat_beanie_big", student("part_beanie", "hat_beanie_big", big=True), "knit", ratio=0.3)
part("hat_cap", student("part_cap", "hat_cap"), ratio=0.3)
part("hat_pagh", student("part_pagh", "hat_pagh", "pagh"), ratio=0.3)
part("hat_dumalla", student("part_pagh", "hat_dumalla", "dumalla"), ratio=0.3)
part("hijab", hijab, ratio=0.24)
part("hood", hood_up, ratio=0.26)
TOPK = dict(skin="skin")
part("top_hoodie", student("part_hoodie"), "knit", TOPK, ratio=0.30)
part("top_hoodie_plain", top_hoodie_plain, "knit", TOPK, ratio=0.25)
part("top_tee", student("part_tee"), kinds=TOPK, ratio=0.27)
part("top_tank", top_tank, kinds=TOPK, ratio=0.27)
part("top_crewneck", student("part_crewneck"), "knit", TOPK, ratio=0.27)
part("top_sweater", top_sweater, "knit", TOPK, ratio=0.27)
part("top_shirt", student("part_button_up"), kinds=TOPK, ratio=0.25)
part("top_jacket", student("part_jacket"), "shiny", TOPK, ratio=0.27)
part("top_coat", top_coat, ratio=0.20)
part("top_blazer", top_blazer, ratio=0.20)
part("top_labcoat", top_labcoat, ratio=0.20)
part("top_puffer", top_puffer, "shiny", ratio=0.16)
part("top_raincoat", top_raincoat, "shiny", ratio=0.20)
part("bottom_jeans", lambda: leg_part(1.0), "denim", ratio=0.27)
part("bottom_chinos", lambda: leg_part(lambda z: 0.97 if z > 0.6 else 0.94, hip=0.98), ratio=0.27)
part("bottom_leggings", lambda: leg_part(lambda z: 0.93 if z > 0.6 else 0.84), "shiny", ratio=0.27)
part("bottom_joggers", lambda: leg_part(lambda z: 1.03 if z > 0.17 else 0.84), "knit", ratio=0.27)
part("bottom_shorts", student("part_shorts"), kinds=dict(skin="skin"), ratio=0.30, dens=1.0)
part("bottom_skirt", student("part_skirt"), kinds=dict(skin="skin"), ratio=0.30)
part("bottom_long_skirt", long_skirt, kinds=dict(skin="skin"), ratio=0.27)
for g_ in ("round", "square", "shades"):
    part(f"glasses_{g_}", student("part_glasses", f"glasses_{g_}", g_), "metal", ratio=0.30, ao=None)
part("headphones", headphones, "shiny", ratio=0.3)
part("scarf", scarf, "knit", ratio=0.25)
part("backpack", backpack, ratio=0.20)
part("tote", tote, ratio=0.30)
part("lanyard", lanyard, ratio=0.45, ao=None)
part("cup", cup, "shiny", ratio=0.35, ao=None, dens=1.0)
part("phone", phone, "metal", ratio=1.0, ao=None)
part("sandwich", sandwich, ratio=0.25, ao=None, dens=1.0)
part("umbrella", umbrella, "shiny", ratio=0.30, ao=None)
part("book", book, ratio=1.0, ao=None)
part("laptop", laptop_flip, "metal", ratio=1.0, ao=None)
part("book_open", book_open, ratio=1.0, ao=None)
part("disc", disc, "shiny", ratio=0.40, ao=None)
part("cane", cane, "leather", ratio=0.5, ao=None)
part("wheelchair", wheelchair, "metal", ratio=0.30, ao=None, dens=1.0)
part("leash", leash, "leash", ratio=1.0, ao=None)
part("dog_a", lambda: dog("floppy", "bushy", 1.0, 0.004), "fur", ratio=0.28)
part("dog_b", lambda: dog("up", "bushy", 0.96, 0.002, 1.05), "fur", ratio=0.28)
part("dog_c", lambda: dog("floppy", "thin", 1.10, 0.010, 0.62), "fur", ratio=0.28)
for lv in (2, 3):
    for w_ in ("base", "hair", "hair_long", "skirt", "coat", "pack", "umbrella", "chair", "dog"):
        part(f"l{lv}_{w_}", (lambda lv=lv, w_=w_: simple(lv, w_)), "cloth", dict(skin="skin", hand="skin", farHair="hair", dogA="fur", dogB="fur"), ao=None, lods=(lv,), dens=1.0)


# ------------------------------------------------------------------------------------------------ from a file
LIBRARY = Path(sys.argv[sys.argv.index("--library") + 1]) if "--library" in sys.argv else HERE / "library.blend"
if LIBRARY.exists():
    rig_, acts_, obs_ = library.load(LIBRARY)
    print("LIBRARY clips", library.take_clips(rig_, acts_, clips))
    for o_ in obs_:
        nm = o_.name
        if nm not in PARTS:
            ORDER.append(nm)
        PARTS[nm] = library.part_mesh(o_, ns["BONE_NAMES"], SLOTS)
        kd_ = str(o_.get("kind", "face" if nm.startswith("head") else "cloth"))
        META[nm] = dict(kind=KIND["cloth" if kd_ == "face" else kd_], kinds={SLOTS["skin"]: KIND["face" if kd_ == "face" else "skin"], SLOTS["hand"]: KIND["skin"], SLOTS["hair"]: KIND["hair"]},
                        ratio=float(o_.get("ratio", 0.25)), ao="self", lods=(0, 1))
        print("LIBRARY part", nm, len(PARTS[nm].vertices))


# ------------------------------------------------------------------------------------------------ vertices
def shape(p, ws, name):
    """The two shape deltas at a rest position: (A, B). The same function for skin and every garment, so they move together."""
    x, y, z = p
    dom = max(ws, key=ws.get)
    A, Bv = Vector(), Vector()
    if name.startswith("dog") or name in ("leash",) or dom.startswith("prop") or dom.startswith("d_"):
        return A, Bv
    side = 1 if x > 0 else -1
    hw = ws.get("head", 0) + 0.5 * ws.get("neck", 0)
    if hw >= 0.5:
        # A: a softer face (narrower jaw, smaller nose and brow); B: a broad one
        low = smooth(1.640, 1.560, z)
        front = smooth(0.02, -0.06, y)
        nose = math.exp(-(x / 0.017) ** 2) * math.exp(-((z - 1.622) / 0.020) ** 2) * smooth(-0.075, -0.098, y)
        A += Vector((-x * 0.13 * low, 0.004 * low * front, 0.004 * low * front))
        A += Vector((-x * 0.25 * nose, 0.0055 * nose, 0.0030 * nose))
        A += Vector((0, 0.0022 * math.exp(-((z - 1.689) / 0.009) ** 2) * front, 0))
        cheek = math.exp(-((z - 1.610) / 0.035) ** 2)
        Bv += Vector((x * (0.05 + 0.13 * cheek), -0.0035 * cheek * front, -0.004 * low * front))
        Bv += Vector((x * 0.42 * nose, -0.0015 * nose, -0.0015 * nose))
        if ws.get("head", 0) < 0.5:
            A += Vector((-x * 0.10, 0, 0))
            Bv += Vector((x * 0.16, y * 0.08, 0))
        return A, Bv
    arm_ = [b for b in ws if b.startswith(("upper_arm", "forearm", "hand", "fingers"))]
    legd = 0.0
    if z < 0.93:
        lx, ly, rx, ry = ns["leg_at"](max(z, 0.08))
        legd = math.hypot((abs(x) - lx) / rx, (y - ly) / ry)
    aw = sum(ws[b] for b in arm_)
    if aw > 0:
        pts = ns["ARM"]
        t = min(range(len(pts)), key=lambda i: abs(pts[i][2] - z) + (0.3 if i < 2 else 0))
        c = Vector((side * pts[t][0], pts[t][1], z))
        r = Vector((x, y, z)) - c
        A += r * (-0.13) * aw
        Bv += r * (0.20 if z > 1.0 else 0.10) * aw
    tw = 1 - aw
    if tw > 0:
        if z < 0.90 and legd < 1.5 and not name.startswith(("top_coat", "top_lab", "l2_coat", "l3_coat", "l2_skirt", "l3_skirt", "bottom_skirt", "bottom_long")):
            r = Vector((x - side * lx, y - ly, 0))
            th = smooth(0.42, 0.80, z)
            A += r * (0.05 * th - 0.07 * (1 - th)) * tw
            Bv += (r * (0.09 + 0.15 * th) + Vector((side * 0.010 * th, 0, 0))) * tw
        else:
            sx = -0.065 * math.exp(-((z - 1.42) / 0.09) ** 2) - 0.150 * math.exp(-((z - 1.12) / 0.10) ** 2) + 0.055 * math.exp(-((z - 0.90) / 0.10) ** 2) - 0.02
            sy = -0.10 * math.exp(-((z - 1.12) / 0.10) ** 2) - 0.02
            bust = 0.026 * math.exp(-((z - 1.285) / 0.050) ** 2) * math.exp(-((abs(x) - 0.068) / 0.052) ** 2) * smooth(-0.02, -0.08, y)
            seat = 0.012 * math.exp(-((z - 0.90) / 0.07) ** 2) * smooth(0.03, 0.09, y)
            A += Vector((x * sx, y * sy - bust + seat, 0)) * tw
            bx = 0.10 + 0.17 * math.exp(-((z - 1.06) / 0.15) ** 2) - 0.06 * smooth(1.32, 1.46, z)
            belly = 0.060 * math.exp(-((z - 1.07) / 0.13) ** 2) * smooth(0.03, -0.07, y)
            Bv += Vector((x * bx, y * (0.09 + 0.10 * math.exp(-((z - 1.0) / 0.2) ** 2)) - belly, 0)) * tw
    return A, Bv


def oct8(n):
    s = abs(n.x) + abs(n.y) + abs(n.z)
    u, v = n.x / s, n.y / s
    if n.z < 0:
        u, v = (1 - abs(v)) * (1 if u >= 0 else -1), (1 - abs(u)) * (1 if v >= 0 else -1)
    return round((u * 0.5 + 0.5) * 255), round((v * 0.5 + 0.5) * 255)


def conv(v):
    return Vector((v.x, v.z, -v.y))


def srgb8(c):
    f = lambda x: 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055  # noqa: E731
    return [max(0, min(255, round(f(x) * 255))) for x in c]


HEMI = []
_r = random.Random(1)
while len(HEMI) < 40:
    v = Vector((_r.gauss(0, 1), _r.gauss(0, 1), _r.gauss(0, 1))).normalized()
    HEMI.append(v)

AO_BASE = {"top": "top_sweater", "bottom": "bottom_jeans", "hair": "hair_short", "head": "head", "shoes": "shoes_sneaker"}


def tris_of(me):
    me.calc_loop_triangles()
    return [tuple(t.vertices) for t in me.loop_triangles]


def ao_tree(name):
    use = dict(AO_BASE)
    cat = name.split("_")[0]
    if cat in use:
        use[cat] = name
    parts = set(use.values()) | {name}
    if name.startswith(("hat", "hijab", "hood")):
        parts.discard("hair_short")
    if name.startswith("dog"):
        parts = {name}
    vs, fs = [], []
    for p in parts:
        o = len(vs)
        me = PARTS[p]
        vs += [v.co.copy() for v in me.vertices]
        fs += [tuple(i + o for i in t) for t in tris_of(me)]
    return BVHTree.FromPolygons(vs, fs)


def occlusion(tree, p, n, reach=0.16):
    hit = tot = 0.0
    o = p + n * 0.004
    for h in HEMI:
        d = h if h.dot(n) > 0 else -h
        w = d.dot(n)
        tot += w
        r = tree.ray_cast(o, d, reach)
        if r[0] is not None:
            hit += w * (1 - (r[3] / reach) ** 2)
    return 1 - 0.75 * hit / tot


def decimated(me, ratio):
    ob = bpy.data.objects.new("d", me)
    bpy.context.scene.collection.objects.link(ob)
    w = ob.modifiers.new("w", "WELD")
    w.merge_threshold = 0.0002
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = ratio
    m.use_collapse_triangulate = True
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    out.set_sharp_from_angle(angle=math.radians(55))
    return out


VERTS, INDEX, TABLE = [], [], {}
GN = ns["BONE_NAMES"]


def emit(name, lod, me, source=None):
    """Append a mesh's triangles (vertices split where normals differ). source: the level-0 mesh the attributes come from."""
    meta = META[name]
    src = source or me
    dl = src.vertices
    slot, shade, col = src.attributes["_CMSLOT"].data, src.attributes["_CMSHADE"].data, src.attributes["Col"].data
    kd = None
    if source:
        kd = KDTree(len(src.vertices))
        for v in src.vertices:
            kd.insert(v.co, v.index)
        kd.balance()
    tree = ao_tree(name) if meta["ao"] else None
    norms = me.corner_normals
    seen, cache = {}, {}
    start = len(INDEX)
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        tri = []
        for li, vi in zip(t.loops, t.vertices):
            n = norms[li].vector
            key = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
            if key not in seen:
                co = me.vertices[vi].co
                si = kd.find(co)[1] if kd else vi
                if si not in cache:
                    ws = {GN[g.group]: g.weight for g in dl[si].groups if g.weight > 1e-3}
                    top3 = sorted(ws.items(), key=lambda kv: -kv[1])[:3]
                    tot = sum(w for _, w in top3)
                    cache[si] = {b: w / tot for b, w in top3}
                ws = cache[si]
                sl = int(round(slot[si].value))
                kind = meta["kinds"].get(sl, meta["kind"])
                c = col[si].color
                if sl == 0:
                    lum = max(c[:3])
                    if tuple(round(x, 3) for x in c[:3]) == tuple(round(x, 3) for x in SCREEN):
                        kind = KIND["screen"]
                    elif tuple(round(x, 3) for x in c[:3]) == tuple(round(x, 3) for x in ns["LENS"]):
                        kind = KIND["glass"]
                    elif kind in (KIND["denim"], KIND["knit"], KIND["skin"], KIND["face"]) and lum < 1:
                        kind = KIND["cloth"]
                a, b = shape(co, ws, name)
                ao = occlusion(tree, co, n) if tree else 1.0
                seen[key] = len(VERTS)
                VERTS.append((conv(co), conv(n), [(GN.index(k) % NB, w) for k, w in ws.items()], sl, shade[si].value, kind, conv(a), conv(b), srgb8(c[:3]) if sl == 0 else [0, 0, 0], ao, lod))
            tri.append(seen[key])
        if len(set(tri)) == 3:
            INDEX.extend(tri)
    TABLE.setdefault(name, {})[lod] = [start, len(INDEX) - start]


for name in ORDER:
    me = PARTS[name]
    if 0 in META[name]["lods"]:
        emit(name, 0, me)
        emit(name, 1, decimated(me, META[name]["ratio"]) if META[name]["ratio"] < 1 else me, me)
    else:
        emit(name, META[name]["lods"][0], me)

# ------------------------------------------------------------------------------------------------ write
# two uint32x4 per vertex, see VERTEX in src/npc/people/shaders.ts
RANGE = 1.8


def i8(v):
    return max(-127, min(127, round(v * 1000))) & 255


buf = bytearray()
for p, n, ws, sl, sh, kind, a, b, rgb, ao, lod in VERTS:
    q = [max(0, min(65535, round((c + r) / (2 * RANGE) * 65535))) for c, r in zip(p, (RANGE, 0.6, RANGE))]
    ou, ov = oct8(n)
    ws = ws + [(0, 0.0)] * (3 - len(ws))
    w0, w1 = round(ws[0][1] * 127), round(ws[1][1] * 127)
    if w0 + w1 > 127:
        w1 = 127 - w0
    buf += struct.pack("<8I", q[0] | q[1] << 16, q[2] | ou << 16 | ov << 24,
                       ws[0][0] | ws[1][0] << 6 | ws[2][0] << 12 | w0 << 18 | w1 << 25,
                       sl | min(255, round(sh * 200)) << 5 | kind << 13 | lod << 17 | (1 if ws[0][0] in (3, 4) and ws[0][1] >= 0.5 else 0) << 19 | round(ao * 255) << 20,
                       i8(a.x) | i8(a.y) << 8 | i8(a.z) << 16, i8(b.x) | i8(b.y) << 8 | i8(b.z) << 16, rgb[0] | rgb[1] << 8 | rgb[2] << 16, 0)
(OUT / "verts.bin").write_bytes(buf)
(OUT / "index.bin").write_bytes(struct.pack(f"<{len(INDEX)}I", *INDEX))


def quat(q):  # (w, x, y, z) in Blender axes -> int16 x, y, z, w in three.js axes
    q = q.normalized()
    return [max(-32767, min(32767, round(c * 32767))) for c in (q.x, q.z, -q.y, q.w)]


COLS = NB + 3  # a row: a quaternion per bone, then the hips' offset, prop a, prop b (0.1 mm)
rows, table = bytearray(), []
for clip in clips.CLIPS:
    first = len(rows) // (COLS * 8)
    for qs, h, pa, pbv in clips.sample(clip):
        for q in qs:
            rows += struct.pack("<4h", *quat(q))
        for v in (h, pa, pbv):
            v = conv(v)
            rows += struct.pack("<4h", *(max(-32767, min(32767, round(c * 10000))) for c in v), 0)
    row = dict(name=clip[0], row=first, frames=clip[1], seconds=clip[2], loop=clip[3], kind=clip[4], mask=clip[5], stride=0)
    if clip[4] == "gait":
        row.update(stride=round(clips.speed_of(clip) * clip[2], 4), contacts=clips.contacts_of(clip))
    table.append(row)
(OUT / "clips.bin").write_bytes(rows)


def skeleton(bones):
    names = [b[0] for b in bones]
    par = {b[0]: b[-1] for b in bones}
    head = {b[0]: Vector(b[1]) for b in bones}
    return dict(names=names, parent=[names.index(par[n]) if par[n] else -1 for n in names], head=[[round(c, 5) for c in conv(head[n])] for n in names])


tris = {n: {lod: r[1] // 3 for lod, r in t.items()} for n, t in TABLE.items()}
(OUT / "meta.json").write_text(json.dumps(dict(version=1, range=RANGE, verts=len(VERTS), cols=COLS, bones=skeleton([(b[0], b[1], b[3]) for b in clips.BONES]), dog=skeleton(clips.DOG), parts=TABLE,
                                               clips=table, seat=clips.SEAT, chair=clips.CHAIR, wheel=clips.WHEEL_R, disc=dict(at=clips.DISC_AT, release=clips.RELEASE), slots=SLOTS, kinds=KIND)))
print("RESULT verts", len(VERTS), "tris", len(INDEX) // 3, "clip rows", len(rows) // (COLS * 8))
print("TRIS", json.dumps(tris))
