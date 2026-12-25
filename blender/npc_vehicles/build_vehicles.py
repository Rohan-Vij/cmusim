"""Build the traffic vehicles (generic, unbranded) in headless Blender and pack them for src/npc/cars/models.ts.

    blender -b --factory-startup --python blender/npc_vehicles/build_vehicles.py -- \
        [--only sedan,bus] [--out public/models/npc/vehicles.bin] [--render <dir>]

Sizes come from src/npc/cars/vehicles.json (the simulation's). Every vehicle has two levels of its own: 0 close (curved
body, cut wheel arches, panel gaps, glass over a simple interior and a driver, detailed wheels) and 1 (the same skin
coarser, with dark glass); beyond that all share the far shapes `far_car` / `far_box` (unit size, scaled per vehicle).
"""
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import *  # noqa: E402,F403

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


TYPES = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "src", "npc", "cars", "vehicles.json")))["types"]}
ONLY = set(filter(None, (arg("--only") or "").split(",")))

SLOTS = {
    "paint": ("#ffffff", PAINT), "glass": (GLASS_C, GLASS), "trim": (TRIM, PLAIN), "well": (BLACK, PLAIN), "under": ("#141517", PLAIN),
    "clad": ("#26282b", PLAIN), "paint2": ("#ffffff", PAINT2), "pillar": ("#111214", PLAIN),
}
NONE = lambda a, b: (None, None)

# ------------------------------------------------------------------------------------------------------ cars
# distances from the nose (m). nose / tail: (distance from that end, half width as a fraction, underside, edge height,
# middle height); cowl = end of the hood, ws = windscreen base, header = front edge of the roof, b = B pillar, c = rear
# edge of the roof, deck = base of the rear glass, rq = end of the side glass; roof / roofr = (half width fraction,
# edge height, middle height) at the front and the rear.
CARS = {
    "sedan": dict(belly=0.2, cowl=1.56, ws=1.66, header=2.52, b=(2.74, 2.82), c=3.50, deck=4.12, rq=3.66,
                  nose=[(0.0, .70, .36, .56, .60), (.05, .83, .27, .66, .69), (.24, .93, .22, .735, .775), (.62, .98, .2, .81, .865), (1.15, 1.0, .2, .875, .94)],
                  zcowl=(.925, .985), zdeck=(.955, 1.005), roof=(.70, 1.35, 1.44), roofr=(.67, 1.335, 1.415),
                  tail=[(.30, .985, .2, .945, .995), (.1, .93, .24, .915, .965), (.02, .82, .33, .84, .89)], hatch=False),
    "compact": dict(belly=0.19, cowl=1.18, ws=1.28, header=2.02, b=(2.28, 2.36), c=3.0, deck=3.56, rq=3.16,
                    nose=[(0.0, .68, .36, .57, .61), (.05, .82, .27, .67, .7), (.22, .93, .21, .755, .8), (.5, .98, .19, .83, .885), (.85, 1.0, .19, .885, .95)],
                    zcowl=(.935, 1.0), zdeck=(.975, 1.03), roof=(.72, 1.37, 1.46), roofr=(.69, 1.355, 1.44),
                    tail=[(.24, .98, .2, .965, 1.015), (.09, .92, .24, .93, .98), (.02, .8, .33, .85, .9)], hatch=False),
    "hatchback": dict(belly=0.19, cowl=1.2, ws=1.3, header=2.06, b=(2.3, 2.38), c=3.45, deck=4.08, rq=3.4,
                      nose=[(0.0, .70, .36, .57, .61), (.05, .83, .27, .67, .7), (.22, .93, .21, .76, .8), (.52, .98, .19, .84, .89), (.88, 1.0, .19, .895, .955)],
                      zcowl=(.945, 1.005), zdeck=(1.0, 1.03), roof=(.72, 1.38, 1.47), roofr=(.68, 1.36, 1.44),
                      tail=[(.12, .955, .22, .96, .99), (.05, .91, .26, .80, .83), (.0, .82, .33, .68, .7)], hatch=True),
    "suv": dict(belly=0.27, cowl=1.22, ws=1.32, header=2.0, b=(2.28, 2.37), c=3.85, deck=4.46, rq=3.95,
                nose=[(0.0, .74, .42, .72, .77), (.05, .86, .34, .86, .9), (.2, .95, .29, .955, .99), (.5, .985, .27, 1.01, 1.05), (.9, 1.0, .27, 1.045, 1.1)],
                zcowl=(1.075, 1.14), zdeck=(1.12, 1.15), roof=(.77, 1.6, 1.7), roofr=(.735, 1.575, 1.67),
                tail=[(.12, .965, .3, 1.07, 1.1), (.05, .925, .33, .9, .93), (.0, .84, .42, .76, .78)], hatch=True, clad=True, rails=True),
    "minivan": dict(belly=0.21, cowl=1.0, ws=1.12, header=2.02, b=(2.36, 2.44), c=4.3, deck=4.95, rq=4.42,
                    nose=[(0.0, .72, .37, .63, .68), (.05, .84, .28, .75, .79), (.2, .94, .23, .85, .9), (.45, .985, .21, .925, .98), (.72, 1.0, .21, .975, 1.04)],
                    zcowl=(1.02, 1.1), zdeck=(1.08, 1.11), roof=(.79, 1.655, 1.76), roofr=(.755, 1.63, 1.73),
                    tail=[(.12, .965, .24, 1.02, 1.05), (.05, .925, .28, .86, .89), (.0, .84, .36, .72, .74)], hatch=True),
    "van": dict(belly=0.26, cowl=.74, ws=.88, header=1.72, b=(2.05, 2.14), c=5.72, deck=5.84, rq=2.14,
                nose=[(0.0, .76, .42, .82, .88), (.05, .88, .33, .98, 1.02), (.18, .955, .28, 1.09, 1.14), (.36, .985, .27, 1.16, 1.22), (.56, 1.0, .26, 1.22, 1.29)],
                zcowl=(1.27, 1.36), zdeck=(1.4, 1.45), roof=(.86, 2.49, 2.62), roofr=(.86, 2.47, 2.59),
                tail=[(.09, .985, .3, 1.3, 1.34), (.04, .96, .34, .95, .99), (.0, .91, .42, .74, .76)], hatch=True, panel=True),
    "pickup": dict(belly=0.33, cowl=1.42, ws=1.52, header=2.16, b=(2.5, 2.58), c=3.42, deck=3.6, rq=3.42,
                   nose=[(0.0, .8, .48, .9, .95), (.05, .9, .4, 1.04, 1.07), (.2, .965, .35, 1.11, 1.135), (.6, .99, .33, 1.14, 1.18), (1.05, 1.0, .33, 1.165, 1.21)],
                   zcowl=(1.19, 1.25), zdeck=(1.2, 1.24), roof=(.8, 1.77, 1.88), roofr=(.775, 1.755, 1.85),
                   tail=[(.06, .985, .4, 1.13, 1.13), (.03, .965, .42, 1.1, 1.1), (.0, .93, .48, 1.04, 1.04)], hatch=True, clad=True),
    # the box truck's cab
    "boxtruck": dict(belly=0.42, cowl=.62, ws=.74, header=1.42, b=(1.66, 1.74), c=2.0, deck=2.12, rq=1.74,
                     nose=[(0.0, .8, .52, 1.0, 1.06), (.05, .9, .46, 1.13, 1.17), (.16, .96, .43, 1.23, 1.28), (.3, .985, .42, 1.3, 1.36), (.45, 1.0, .42, 1.35, 1.42)],
                     zcowl=(1.38, 1.47), zdeck=(1.42, 1.5), roof=(.86, 2.33, 2.46), roofr=(.86, 2.32, 2.44),
                     tail=[(.03, .99, .5, 1.36, 1.4), (.015, .97, .52, 1.2, 1.24), (.0, .94, .56, 1.0, 1.04)], hatch=True, panel=True),
}


def lerp(a, b, t):
    return a + (b - a) * t


def car_body(t, P):
    """the cage of a passenger car (or panel van): 12 rows from the belly to the roof's middle"""
    L, W = t["length"], t["width"]
    hw = W / 2
    y0 = t["fo"] + t["wb"] / 2
    belly = P["belly"]
    st, tags = [], []

    def lower(w, zb, belt, hb):
        h = belt - zb
        return [(0, zb), (.76 * w, zb), (.95 * w, zb + .055), (w, zb + .27 * h), (.995 * w, zb + .62 * h), (lerp(w, hb, .55), belt - .075 * min(1, h / .5)), (hb, belt)]

    def hood(d, f, zb, ze, zc, tag, sp=(.94, .8, .58, .3)):
        w = hw * f
        hb = w * (.955 if f > .9 else .97)
        rows = lower(w, zb, ze - .012, hb)
        rows += [(hb * s, zc - (zc - ze) * (s ** 2.6)) for s in sp] + [(0, zc)]
        st.append((y0 - d, rows)); tags.append(tag)

    def cab(d, belt, hwr, zr, zc, tag):
        r = hw * hwr
        rows = lower(hw, belly, belt, hw * .945)
        rows += [(hw * .925, belt + .035), (r + .045, zr - .075), (r - .02, zr), (r * .55, zc - (zc - zr) * .2), (0, zc)]
        st.append((y0 - d, rows)); tags.append(tag)

    def mid(d, belt, k, foot, top, tag):
        """between the foot (cowl or deck) and the roof edge, k of the way up: the raked glass and its pillar"""
        hb = hw * .945
        rows = lower(hw, belly, belt, hb)
        fx, fz = [hb * .985, hb * .955, hb * .9, hb * .5, 0], [belt + .02, belt + .04, belt + .05, foot, foot + .01]
        r = hw * top[0]
        tx, tz = [hw * .925, r + .045, r - .02, r * .55, 0], [belt + .035, top[1] - .075, top[1], top[2] - (top[2] - top[1]) * .2, top[2]]
        rows += [(lerp(fx[i], tx[i], k), lerp(fz[i], tz[i], k)) for i in range(5)]
        st.append((y0 - d, rows)); tags.append(tag)

    for i, n in enumerate(P["nose"]):
        hood(*n, "nose" if i < 2 else "hood")
    be, bc = P["zcowl"]
    hood(P["cowl"], 1.0, belly, be, bc, "cowl")
    ws, hd, dk = P["ws"], P["header"], P["deck"]
    r0, r1 = P["roof"], P["roofr"]
    de, dc = P["zdeck"]
    belt_at = lambda d: lerp(be, de, max(0, min(1, (d - ws) / (dk - ws))))
    mid(ws, belt_at(ws), .03, bc, r0, "ws")
    mid(lerp(ws, hd, .5), belt_at(lerp(ws, hd, .5)), .57, bc, r0, "ws")
    cab(hd, belt_at(hd), r0[0], r0[1] - .01, r0[2] - .015, "head")
    cab(hd + .14, belt_at(hd + .14), r0[0] + .005, r0[1] + .01, r0[2], "cab")
    b0, b1 = P["b"]
    cab(b0, belt_at(b0), r0[0] + .005, r0[1] + .012, r0[2] + .005, "b0")
    cab(b1, belt_at(b1), r0[0] + .005, r0[1] + .012, r0[2] + .005, "b1")
    c = P["c"]
    if c - b1 > .9:
        m = lerp(b1, c, .5)
        cab(m, belt_at(m), lerp(r0[0], r1[0], .4), lerp(r0[1], r1[1], .4) + .01, lerp(r0[2], r1[2], .4) + .004, "cab")
    cab(c, belt_at(c), *r1, "roofr")
    mid(lerp(c, dk, .5), belt_at(dk), .54, dc, r1, "rw")
    mid(dk, belt_at(dk), .035, dc, r1, "deck")
    for (e, *n) in P["tail"]:
        hood(L - e, *n, "tail")
    van, last = P.get("panel"), len(tags) - 1

    def cell(i, j):
        if j == 0:
            return "under"
        if i < 0 or i >= last:
            return "paint"
        a, b = tags[i], tags[i + 1]
        if j == 1 and a != "nose" or j == 2 and P.get("clad"):
            return "clad"
        if j == 7:
            if (a, b) == ("b0", "b1"):
                return "paint" if van else "pillar"
            if van and i >= tags.index("b1"):
                return "paint"
            if (a, b) == ("roofr", "rw"):
                return "glass" if P["hatch"] else "paint"
            if a in ("ws", "head", "cab", "b1") and b in ("ws", "head", "cab", "b0", "roofr"):
                return "glass"
        if j in (9, 10) and ((a, b) in (("ws", "ws"), ("ws", "head")) or not van and (a, b) in (("roofr", "rw"), ("rw", "deck"))):
            return "glass"
        return "paint"
    return Body(st, cell, (L, W, t["height"], y0, belly), SLOTS)


def car(t, lod, wheels=True):
    id_ = t["id"]
    P = CARS[id_]
    L, W, H = t["length"], t["width"], t["height"]
    hw = W / 2
    y0 = t["fo"] + t["wb"] / 2
    yf, yr = t["wb"] / 2, -t["wb"] / 2
    R = t["wheelR"]
    van, hatch, fine = P.get("panel"), P["hatch"], lod == 0
    Y = lambda d: y0 - d
    out, glass = Mesh(), Mesh()
    bd = car_body(t, P)
    tw = .22 if van else .2
    cut = []
    for y in ((yf, yr) if wheels else (yf,)):
        for s in (1, -1):
            cut.append(((s * (hw - tw - .1), y, R + .01), (s * (hw + .3), y, R + .01), R * 1.17, 28 if fine else 14))
    me = bd.build(1 if fine else 0, cut)
    bd.emit(me, out, but=("glass",) if fine else ())
    if fine:
        bd.emit(me, glass, only=("glass",))
    if wheels:
        for y, mo in ((yf, WHEEL_F), (yr, WHEEL_R)):
            for s in (1, -1):
                wheel(out, s * (hw - .035), y, R, tw, s, mo, lod)
    # rays: straight at the front / rear, and slanted ones that wrap a lamp round the corner
    front = lambda s: (lambda a, b: bd.cast((s * a, y0 + 4, b), (0, -1, 0)))
    corner = lambda s: (lambda a, b: bd.cast((s * (a + 1.2), y0 + 2.4, b), (-s * .45, -.9, 0)))
    rear = lambda s: (lambda a, b: bd.cast((s * a, y0 - L - 4, b), (0, 1, 0)))
    rcorner = lambda s: (lambda a, b: bd.cast((s * (a + 1.2), y0 - L - 2.4, b), (-s * .45, .9, 0)))
    one = lambda C, side: (lambda s: C(s) if s == side else NONE)
    N, T = P["nose"], P["tail"]
    zh, zl = N[1][3], N[1][2]
    # ---- headlamps
    hz0, hz1 = zh - (.3 if van else .17), zh + (.03 if van else -.015)
    a = hw * .52
    if fine:
        bd.patch(out, [(a - .02, hz0 - .015), (hw * .98, hz0 + .02), (hw * .98, hz1 + .02), (a - .02, hz1 + .005)], BLACK, nu=8, nv=4, lift=.004, cast=corner, round_=.15)
        bd.patch(out, [(a + .02, hz0 + .015), (hw * .82, hz0 + .035), (hw * .82, hz1 - .015), (a + .02, hz1 - .02)], LENS, HEAD, nu=5, nv=3, lift=.009, cast=corner, round_=.2)
    else:
        bd.patch(out, [(a, hz0), (hw * .86, hz0 + .02), (hw * .86, hz1), (a, hz1)], LENS, HEAD, nu=1, nv=1, lift=.025, cast=corner)
    for part, sg in ((TURN_L, -1), (TURN_R, 1)):
        bd.patch(out, [(hw * .86, hz0 + .035), (hw * .96, hz0 + .045), (hw * .96, hz1 - .005), (hw * .86, hz1 - .01)], AMBER, part, nu=2 if fine else 1, nv=2 if fine else 1,
                 lift=.009 if fine else .025, cast=one(corner, sg))
    # ---- tail lamps
    if hatch:
        tz0, tz1 = T[1][3] + .02, T[0][3] + (.3 if van else .12)
        ta0, ta1 = hw * (.84 if van else .68), hw * .985
    else:
        tz0, tz1 = T[1][3] - .20, T[1][3] - .035
        ta0, ta1 = hw * .5, hw * .985
    if id_ == "pickup":
        tz0, tz1, ta0 = .74, 1.08, hw * .82
    nu, nv, lf = (7, 4, .005) if fine else (1, 1, .025)
    if wheels:
        bd.patch(out, [(ta0, tz0), (ta1, tz0), (ta1, tz1), (ta0, tz1)], RED, TAIL, nu=nu, nv=nv, lift=lf, cast=rcorner, round_=.12)
        z0, z1, x0, x1 = lerp(tz0, tz1, .08), lerp(tz0, tz1, .34), lerp(ta0, ta1, .12), lerp(ta0, ta1, .74)
        for part, sg in ((TURN_L, -1), (TURN_R, 1)):
            bd.patch(out, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], AMBER, part, nu=max(1, nu - 3), nv=1, lift=lf + (.004 if fine else .01), cast=one(rcorner, sg))
    # ---- grille, intake, plates
    gz0, gz1, gw = zl + (.3 if van else .17), zh - .05, hw * .47
    bd.patch(out, [(0, gz0), (gw, gz0), (gw * 1.05, gz1), (0, gz1)], BLACK, nu=4 if fine else 1, nv=3 if fine else 1, lift=.004 if fine else .02, cast=front)
    bd.patch(out, [(0, zl + .02), (hw * .62, zl + .02), (hw * .56, zl + .12), (0, zl + .12)], "#101113", nu=5 if fine else 1, nv=1, lift=.004 if fine else .02, cast=front)
    if fine:
        for k in range(4):
            z = lerp(gz0, gz1, (k + .5) / 4)
            bd.ribbon(out, [(-gw * .98, z), (gw * .98, z)], .014, "#5c6065", CHROME, lift=.012, cast=front(1), both=False, step=.1)
        h, _ = bd.cast((0, y0 + 4, zl + .1), (0, -1, 0))
        if h:
            out.box(-.16, .16, h.y - .02, h.y + .015, zl + .05, zl + .2, PLATE, skip="b")
    if wheels:
        pz = tz0 - .06 if not hatch else T[1][3] - .1
        h, _ = bd.cast((0, y0 - L - 4, pz - .08), (0, 1, 0))
        if h:
            out.box(-.16, .16, h.y - .02, h.y + .02, pz - .15, pz, PLATE, skip="f")
    # ---- mirrors
    be = P["zcowl"][0]
    my, big = Y(P["ws"] + .36), 1.5 if van else 1
    for s in (1, -1):
        h, _ = bd.side(my, be + .07, s)
        x = abs(h.x) if h else hw * .93
        if fine:
            out.tube([(s * (x - .03), my, be + .06), (s * (x + .08), my - .01, be + .09)], .022, BLACK, seg=5)
            out.rbox((s * (x + .13), my - .01, be + .1 * big + .03), (.17, .1, .13 * big), "#ffffff", PAINT, k=.6)
            out.face([(s * (x + .065), my - .062, be + .05 * big + .03), (s * (x + .195), my - .062, be + .05 * big + .03), (s * (x + .195), my - .062, be + .145 * big + .03), (s * (x + .065), my - .062, be + .145 * big + .03)],
                     "#6d7780", CHROME, away=(s * x, my, be + .1))
        else:
            out.box(min(s * x, s * (x + .2)), max(s * x, s * (x + .2)), my - .05, my + .04, be + .04, be + .04 + .13 * big, "#ffffff", PAINT, skip="u")
    top = lambda a, b: bd.cast((a, Y(b), 6), (0, 0, -1))
    # the third brake lamp and the roof rails
    if fine and not van:
        h, _ = top(0, P["c"] + .07 if hatch else P["deck"] - .06)
        if h:
            out.box(-.13, .13, h.y - .015, h.y + .03, h.z - .012, h.z + .014, RED, STOP, skip="u")
    if P.get("rails"):
        n = 5 if fine else 2
        for s in (1, -1):
            pts = []
            for k in range(n + 1):
                d = lerp(P["header"] + .2, P["c"] - .05, k / n)
                h, _ = top(s * hw * .72, d)
                pts.append((s * hw * .72, Y(d), (h.z if h else H) + (.035 if 0 < k < n else 0)))
            out.tube(pts, .016, "#3a3d41", CHROME, seg=5 if fine else 3)
    if not fine:
        return out, glass

    # ---- panel gaps, seals, handles
    (b0, b1), ds, dk = P["b"], P["ws"], P["deck"]
    zs = P["belly"] + .13 + (.1 if P.get("clad") else 0)
    belt = lambda d: lerp(be, P["zdeck"][0], (d - ds) / (dk - ds))
    gap = dict(w=.009, colour="#08090a", step=.1)
    dA = max(t["fo"] + R * 1.17 + .06, ds - .05)
    bd.ribbon(out, [(Y(dA + .12), belt(dA)), (Y(dA + .02), belt(dA) - .15), (Y(dA), zs + .1), (Y(dA + .06), zs), (Y(b1 - .1), zs), (Y(b1 - .04), zs + .06), (Y(b1 - .04), belt(b1) + .01)], **gap)
    if not van:
        wr = t["fo"] + t["wb"] - R * 1.17 - .05
        e = min(P["c"] + .1, wr + .3)
        bd.ribbon(out, [(Y(b1 - .04), zs), (Y(wr - .05), zs), (Y(wr), zs + .12), (Y(min(e, wr + .16)), R * 2.35), (Y(e), belt(e))], **gap)
    elif wheels:  # the sliding door, its rail, the rub strip
        bd.ribbon(out, [(Y(b1 + .02), zs), (Y(b1 + 1.15), zs), (Y(b1 + 1.15), 2.3), (Y(b1 + .02), 2.3), (Y(b1 + .02), zs)], **gap)
        bd.ribbon(out, [(Y(b1 + 1.15), 1.28), (Y(L - .5), 1.28)], .03, "#1b1c1f", step=.3)
        bd.ribbon(out, [(Y(t["fo"] + .7), .62), (Y(t["fo"] + t["wb"] - .6), .62)], .09, "#26282b", lift=.012, step=.3)
    for s in (1, -1):
        bd.ribbon(out, [(s * hw * .80, .3), (s * hw * .86, P["cowl"] - .02)], .009, "#08090a", cast=top, both=False, step=.1)
        if not hatch:
            bd.ribbon(out, [(s * hw * .84, dk + .06), (s * hw * .84, L - .16)], .009, "#08090a", cast=top, both=False, step=.1)
    bd.ribbon(out, [(-hw * .80, .3), (0, .24), (hw * .80, .3)], .009, "#08090a", cast=top, both=False, step=.1)
    if hatch and wheels:
        zt, zd = T[1][3] - .12, P["zdeck"][0] + (.1 if id_ != "pickup" else -.1)
        bd.ribbon(out, [(-hw * .66, zd), (-hw * .66, zt), (hw * .66, zt), (hw * .66, zd)], .009, "#08090a", cast=rear(1), both=False, step=.1)
        if van:
            bd.ribbon(out, [(0, zt), (0, 2.45)], .012, "#08090a", cast=rear(1), both=False, step=.15)
    e = b0 if van else P["rq"] if hatch else P["c"] + .2
    bd.ribbon(out, [(Y(ds + .1), belt(ds) + .018), (Y(e), belt(e) + .018)], .022, "#17181a", lift=.004, step=.15)
    for d in [b1 - .2] + ([b1 + .22] if van and wheels else [] if van else [min(P["c"], b1 + .95)]):
        for s in (1, -1):
            h, _ = bd.side(Y(d), belt(d) - .13, s)
            if h:
                out.rbox((h.x + s * .018, Y(d), belt(d) - .13), (.03, .17, .028), "#ffffff", PAINT, k=.6)
    for x0, x1 in ((-.05, -.62), (.5, -.02)):  # wipers
        bd.ribbon(out, [(x0, ds + .05), (x1, ds + .16)], .018, BLACK, lift=.012, cast=top, both=False, step=.12)

    # ---- inside: lining, floor, seats, dash, driver
    lo, hi = Y(b1 + .1 if van else P["rq"] + .3 if hatch and id_ != "pickup" else P["c"] + .15), Y(ds)
    lo = max(lo, y0 - L + .1)
    bd.emit(me, out, but=("glass", "well", "under"), push=.03, flip=True, keep=lambda c: lo < c.y < hi and c.z > be - .22, colour=DARK, part=PLAIN)
    fz = min(be - .24, H - (.99 if not van else .5))  # the driver's head stays under the roof
    out.face([(-hw * .93, lo, fz), (hw * .93, lo, fz), (hw * .93, hi, fz), (-hw * .93, hi, fz)], "#1d1f22", away=(0, 0, 0))
    zq = fz + .04
    yd = Y(ds + (.98 if van else 1.06))
    lx = -hw * .42
    for x in (lx, -lx):
        seat(out, x, yd, zq)
    if van:
        out.face([(-hw * .95, lo + .02, fz), (hw * .95, lo + .02, fz), (hw * .85, lo + .02, H - .12), (-hw * .85, lo + .02, H - .12)], "#3b3e42", away=(0, lo - 1, 1))
    else:
        for x in (-hw * .46, 0, hw * .46):
            seat(out, x, yd - .8, zq, w=hw * .44, head=x != 0)
        if id_ == "minivan":
            for x in (-hw * .4, hw * .4):
                seat(out, x, yd - 1.65, zq, w=hw * .5)
    dy = Y(ds + .3)
    out.rbox((0, dy + .02, be - .02), (hw * 1.8, .42, .16), "#202226", k=.6)
    out.rbox((lx, dy - .12, be + .05), (.36, .2, .08), "#1a1b1d", k=.6)
    out.box(-.12, .12, dy - .21, dy - .19, be - .02, be + .1, "#22303c", CABIN)
    steering(out, lx, dy - .3, be + .01)
    person(out, lx, yd, zq, 0, dy - .3)
    return out, glass


def pickup(t, lod):
    out, glass = car(t, lod)
    # the bed under its cover: raised rails round a dark slatted top
    L, hw = t["length"], t["width"] / 2
    y0 = t["fo"] + t["wb"] / 2
    a, b, z, w = y0 - 3.72, y0 - L + .09, 1.19, hw * .955
    for s in (1, -1):
        out.box(min(s * w, s * (w - .09)), max(s * w, s * (w - .09)), b, a, z - .12, z + .035, "#ffffff", PAINT, skip="u")
    out.box(-w, w, b - .055, b, z - .12, z + .035, "#ffffff", PAINT, skip="u")
    out.box(-w, w, a - .02, a + .1, z - .12, z + .035, "#ffffff", PAINT, skip="u")
    out.box(-w + .09, w - .09, b, a, z - .1, z + .005, "#17181b", skip="u")
    if lod == 0:
        for k in range(1, 9):
            y = a + (b - a) * k / 9
            out.box(-w + .09, w - .09, y - .008, y + .008, z + .005, z + .011, "#2a2c30", skip="u")
        out.box(-hw * .92, hw * .92, y0 - L - .02, y0 - L + .08, .42, .6, "#8b8f94", CHROME)
        out.box(-hw * .84, hw * .84, y0 - .08, y0 + .02, .42, .58, "#8b8f94", CHROME)
    return out, glass


# ------------------------------------------------------------------------------------------------------ bus
def bus_body(t, yf, yb, bays, front, back):
    """a coach body from yf back to yb; bays: glazed stretches (y0, y1) along both sides"""
    hw, H = t["width"] / 2, t["height"]
    z0, sill, top = .32, 1.08, 2.5
    R = lambda f, dz: [(0, z0), (.9 * hw * f, z0), (.985 * hw * f, z0 + .06), (hw * f, .62), (hw * f, sill - .04), (hw * f, sill), (hw * f * .985, top), (hw * f * .972, top + .08),
                       (hw * f * .93, H - .17), (hw * f * .74, H - .03 + dz), (0, H + dz)]
    st, tag = [], []
    if front:
        for d, f, dz in ((0, .87, -.12), (.05, .945, -.04), (.2, .99, -.01), (.42, 1, 0)):
            st.append((yf - d, R(f, dz))); tag.append("f")
    else:
        st.append((yf, R(1, 0))); tag.append("j")
    for y in sorted({round(y, 4) for b in bays for y in b}, reverse=True):
        st.append((y, R(1, 0))); tag.append("w")
    if back:
        for d, f, dz in ((.3, 1, 0), (.12, .99, -.01), (.03, .955, -.04), (0, .9, -.1)):
            st.append((yb + d, R(f, dz))); tag.append("b")
    else:
        st.append((yb, R(1, 0))); tag.append("j")

    def cell(i, j):
        if j == 0:
            return "under"
        if i == -1:
            return "well" if not front else "glass" if j == 5 else "trim" if j in (6, 7) else "clad" if j == 1 else "paint"
        if i >= len(st) - 1:
            return "well" if not back else "glass" if j == 5 else "clad" if j == 1 else "paint"
        y = (st[i][0] + st[i + 1][0]) / 2
        if j == 5:
            return "glass" if tag[i] == "f" or any(min(b) < y < max(b) for b in bays) else "pillar" if tag[i] == "w" else "paint"
        return {1: "clad", 2: "paint2", 4: "pillar"}.get(j, "paint")
    return Body(st, cell, (yf - yb, t["width"], H, yf, z0), SLOTS)


def bus(t, lod, part="a"):
    """the rigid bus, or a section of the articulated one: 'a' ahead of the joint, 'b' behind it (origin at the joint)"""
    out, glass = Mesh(), Mesh()
    hw, H, R = t["width"] / 2, t["height"], t["wheelR"]
    art, fine = "joint" in t, lod == 0
    if part == "a":
        y0 = t["fo"] + t["wb"] / 2
        y1 = y0 - (t["joint"] - .45 if art else t["length"])
        axles = [(t["wb"] / 2, WHEEL_F), (-t["wb"] / 2, WHEEL_R)]
        doors = [(y0 - .62, y0 - 1.86), (y0 - 5.7, y0 - 7.1)]
    else:
        y0, y1 = -.45, -(t["length"] - t["joint"])
        axles = [(-(t["axle3"] - t["joint"]), WHEEL_R)]
        doors = [(y0 - .8, y0 - 2.2)]
    front, back = part == "a", part == "b" or not art
    bays, mark, end = [], y0 - (.62 if front else .25), y1 + (.95 if back else .25)

    def windows(a, b):
        n = max(1, round((a - b) / 1.5))
        for k in range(n):
            bays.append((lerp(a, b, k / n) - .04, lerp(a, b, (k + 1) / n) + .04))
    for a, b in doors:
        if mark - a > .3:
            windows(mark, a)
        bays.append((a - .02, b + .02))
        mark = b
    windows(mark, end)
    bd = bus_body(t, y0, y1, bays, front, back)
    cut = [((s * (hw - .46), y, R + .02), (s * (hw + .3), y, R + .02), R * 1.16, 24 if fine else 12) for y, _ in axles for s in (1, -1)]
    me = bd.build(1 if fine else 0, cut)
    bd.emit(me, out, but=("glass",) if fine else ())
    if fine:
        bd.emit(me, glass, only=("glass",))
    for y, mo in axles:
        for s in (1, -1):
            wheel(out, s * (hw - .04), y, R, .3, s, mo, lod, truck=True)
    # doors (right side): a dark opening behind two leaves that slide apart
    z0, z1 = .38, 2.42
    for a, b in doors:
        x, m = hw + .004, (a + b) / 2
        out.face([(x, a, z0), (x, b, z0), (x, b, z1), (x, a, z1)], "#15171a", away=(0, m, 1))
        for p, q, d in ((a, m, 1), (m, b, -1)):
            kw = dict(motion=DOOR, pivot=(.09, d * abs(p - q) * .92, 0))
            lo, hi = min(p, q) + .015, max(p, q) - .015
            out.box(hw - .01, hw + .035, lo, hi, z0, z1, "#1a1c1f", skip="l", **kw)
            if fine:
                e = (lo if d > 0 else hi) + d * .06
                out.face([(hw + .037, lo + .07, z0 + .14), (hw + .037, hi - .07, z0 + .14), (hw + .037, hi - .07, z1 - .08), (hw + .037, lo + .07, z1 - .08)], "#2c353d", CHROME, away=(0, m, 1), **kw)
                out.tube([(hw + .06, e, 1.0), (hw + .06, e, 1.7)], .014, "#c8a634", seg=4, **kw)
    fr = lambda s: (lambda a, b: bd.cast((s * a, y0 + 6, b), (0, -1, 0)))
    rr = lambda s: (lambda a, b: bd.cast((s * a, y1 - 6, b), (0, 1, 0)))
    one = lambda C, side: (lambda s: C(s) if s == side else NONE)
    lf, n2 = (.006, 2) if fine else (.025, 1)
    sq = lambda x0, x1, a, b: [(x0, a), (x1, a), (x1, b), (x0, b)]
    if front:
        bd.patch(out, sq(hw * .5, hw * .84, .72, .9), BLACK, nu=n2, nv=1, lift=lf * .7, cast=fr)
        bd.patch(out, sq(hw * .52, hw * .72, .74, .88), LENS, HEAD, nu=n2, nv=1, lift=lf + .004, cast=fr)
        for p, sg in ((TURN_L, -1), (TURN_R, 1)):
            bd.patch(out, sq(hw * .74, hw * .82, .74, .88), AMBER, p, nu=1, nv=1, lift=lf + .004, cast=one(fr, sg))
        # the destination sign over the windscreen, blank
        bd.patch(out, sq(0, hw * .68, H - .42, H - .2), "#0b0b0c", nu=n2, nv=1, lift=lf, cast=fr)
        bd.patch(out, sq(0, hw * .58, H - .385, H - .235), "#5a3a10", SIGN, nu=n2, nv=1, lift=lf + .006, cast=fr)
        bd.patch(out, sq(0, hw * .8, .5, .66), "#1c1e21", nu=n2, nv=1, lift=lf, cast=fr)
        for s in (1, -1):
            out.tube([(s * hw * .9, y0 - .12, H - .35), (s * (hw + .1), y0 + .1, H - .42), (s * (hw + .17), y0 + .12, H - .75)], .02, BLACK, seg=5 if fine else 3)
            if fine:
                out.rbox((s * (hw + .17), y0 + .12, H - 1.02), (.21, .1, .48), BLACK, k=.5)
            else:
                out.box(s * (hw + .17) - .1, s * (hw + .17) + .1, y0 + .07, y0 + .17, H - 1.26, H - .78, BLACK)
        if fine:
            for x in (-.52, .4):
                out.tube([(x, y0 + .02, 1.06), (x + .1, y0 + .035, 1.5), (x + .28, y0 + .02, 1.86)], .012, BLACK, seg=4)
            out.box(-.17, .17, y0 - .02, y0 + .02, .5, .66, PLATE, skip="b")
    if back:
        for a, b in ((.86, 1.0), (1.62, 1.76)):
            bd.patch(out, sq(hw * .74, hw * .9, a, b), RED, TAIL, nu=1, nv=1, lift=lf + .004, cast=rr)
        for p, sg in ((TURN_L, -1), (TURN_R, 1)):
            bd.patch(out, sq(hw * .74, hw * .9, 1.03, 1.17), AMBER, p, nu=1, nv=1, lift=lf + .004, cast=one(rr, sg))
        bd.patch(out, sq(0, hw * .66, .62, 1.0), "#202327", nu=n2, nv=1, lift=lf, cast=rr)
        bd.patch(out, sq(0, .18, H - .32, H - .26), RED, STOP, nu=1, nv=1, lift=lf + .01, cast=rr)
        if fine:
            for k in range(5):
                bd.ribbon(out, [(-hw * .6, .68 + k * .07), (hw * .6, .68 + k * .07)], .02, "#33373c", lift=.012, cast=rr(1), both=False, step=.7)
            out.box(-.17, .17, y1 - .02, y1 + .02, .46, .58, PLATE, skip="f")
    a, b = (y0 - 2.6, y0 - 4.6) if part == "a" and art else (y1 + 3.3, y1 + 1.0) if part == "a" else (y1 + 2.8, y1 + 1.0)
    if fine:
        out.rbox((0, (a + b) / 2, H + .05), (hw * 1.35, a - b, .3), "#d5d8da", k=.35)
    else:
        out.box(-hw * .66, hw * .66, b, a, H - .05, H + .2, "#d5d8da", skip="u")
    if part == "b":  # the bellows
        n = 9 if fine else 3
        for k in range(n):
            y, e, h = lerp(.42, -.42, (k + .5) / n), 0 if k % 2 else .05, .42 / n
            out.box(-hw + .09 - e, hw - .09 + e, y - h, y + h, .45, H - .1 + e * .6, "#1b1c1f" if k % 2 else "#2a2b2f")
    if not fine:
        return out, glass
    # ---- inside: lining, floor, lamps, seats, poles, passengers, driver
    bd.emit(me, out, but=("glass", "well", "under"), push=.05, flip=True, keep=lambda c: c.z > .95, colour="#6d7278", part=PLAIN)
    ya, yb = y0 - .25, y1 + .25
    out.face([(-hw * .97, yb, .98), (hw * .97, yb, .98), (hw * .97, ya, .98), (-hw * .97, ya, .98)], "#33363a", away=(0, 0, 0))
    for s in (1, -1):
        out.box(s * .62 - .09, s * .62 + .09, yb + .3, ya - (1.4 if front else .1), H - .17, H - .13, "#e8edf0", CABIN)
    seed, k, y = 7 if part == "a" else 3, 0, y0 - (2.75 if front else .8)
    while y > y1 + 1.0:
        for s in (1, -1):
            if s > 0 and any(b - .5 < y < a + .35 for a, b in doors):
                continue
            for x in (s * .97, s * .55):
                seat(out, x, y, 1.36, w=.4, colour="#2d4a6b", head=False)
                seed = (seed * 1103515245 + 12345) & 0x7fffffff
                if (seed >> 8) % 100 < 26:
                    person(out, x, y + .02, 1.42, 1)
            if k % 2 == 0:
                out.tube([(s * .36, y - .2, .98), (s * .36, y - .2, H - .15)], .017, "#c8a634", seg=5, caps=False)
        y -= .84
        k += 1
    if front:
        seat(out, -hw * .52, y0 - 1.5, 1.3)
        out.rbox((0, y0 - .4, 1.12), (hw * 1.85, .5, .24), "#1f2124", k=.4)
        steering(out, -hw * .52, y0 - .8, 1.5, r=.23, tilt=1.0)
        person(out, -hw * .52, y0 - 1.48, 1.36, 0, y0 - .85)
        out.box(-hw * .95, -.12, y0 - 2.0, y0 - 1.95, 1.0, 2.1, "#3c4046")
    return out, glass


# ------------------------------------------------------------------------------------------------------ box truck
def boxtruck(t, lod):
    """a cab with a cargo box behind it"""
    fine = lod == 0
    out, glass = car(dict(t, length=2.16, width=2.06, height=2.46), lod, wheels=False)
    y0 = t["fo"] + t["wb"] / 2
    hw, H, R = t["width"] / 2, t["height"], t["wheelR"]
    a, b, z0 = y0 - 2.3, y0 - t["length"] + .03, .98
    out.box(-hw + .02, hw - .02, b + .02, a - .02, z0, H - .02, "#ffffff", PAINT2)
    if fine:
        rail = lambda p, q: out.tube([p, q], .035, "#b9bdc1", CHROME, seg=6)
        for s in (1, -1):
            x = s * (hw - .035)
            for z in (z0, H - .035):
                rail((x, a, z), (x, b, z))
            for y in (a, b):
                rail((x, y, z0), (x, y, H - .035))
            for k in range(1, 9):
                y = lerp(a, b, k / 9)
                out.box(min(s * (hw - .021), s * (hw - .012)), max(s * (hw - .021), s * (hw - .012)), y - .012, y + .012, z0, H - .05, "#ffffff", PAINT2)
        for y in (a, b):
            rail((-hw + .03, y, H - .035), (hw - .03, y, H - .035))
        out.box(-hw * .9, hw * .9, b, b + .021, z0 + .05, H - .12, "#e9ebec", skip="f")
        for k in range(1, 8):
            z = lerp(z0 + .05, H - .12, k / 8)
            out.box(-hw * .9, hw * .9, b - .004, b + .01, z - .008, z + .008, "#8f9398", skip="f")
    out.box(-.42, .42, b + .1, y0 - 1.6, .62, .8, "#1d1f22")
    out.box(-hw * .98, hw * .98, b, b + .12, z0 - .16, z0, "#2a2c2f")
    for s in (1, -1):
        x = s * hw * .86
        out.box(x - .1, x + .1, b - .015, b + .02, z0 - .14, z0 - .02, RED, TAIL, skip="f")
        x = s * hw * .66
        out.box(x - .07, x + .07, b - .015, b + .02, z0 - .14, z0 - .02, AMBER, TURN_R if s > 0 else TURN_L, skip="f")
        wheel(out, s * (hw - .06), -t["wb"] / 2, R, .28, s, WHEEL_R, lod, truck=True)
        wheel(out, s * (1.03 - .035), t["wb"] / 2, R, .22, s, WHEEL_F, lod, truck=True)
        if fine:
            out.box(min(s * (hw - .04), s * (hw - .34)), max(s * (hw - .04), s * (hw - .34)), -t["wb"] / 2 - .62, -t["wb"] / 2 - .59, .3, z0, BLACK)
            out.box(s * .7 - .25, s * .7 + .25, .1, .9, .45, .9, "#3a3d41")
    out.box(-.16, .16, b - .02, b + .02, z0 - .15, z0 - .01, PLATE, skip="f")
    return out, glass


# ------------------------------------------------------------------------------------------------------ scooter
def scooter(t, lod):
    out, glass = Mesh(), Mesh()
    f, R = lod == 0, t["wheelR"]
    yf, yr = t["wb"] / 2, -t["wb"] / 2
    for y, mo in ((yf, WHEEL_F), (yr, WHEEL_R)):
        kw = dict(motion=mo, pivot=(0, y, R))
        w = .1
        for s in (1, -1):
            out.lathe([(R * .62, w * .32), (R * .92, w * .42), (R, w * .1), (R, 0)], (0, y, R), RUBBER, seg=20 if f else 10, side=s, **kw)
            out.lathe([(R * .64, w * .3), (R * .2, w * .22), (0, w * .3)], (0, y, R), RIM, CHROME, seg=12 if f else 8, side=s, **kw)
            for k in range(5 if f else 2):
                a = 2 * math.pi * k / 5
                yy, zz = y + math.cos(a) * R * .4, R + math.sin(a) * R * .4
                out.box(s * w * .34 - .004, s * w * .34 + .004, yy - .025, yy + .025, zz - .025, zz + .025, "#2b2d30", **kw)
    fk = dict(motion=FORK, pivot=(0, yf - .06, 0))
    E = out.ellipsoid
    out.rbox((0, yr + .12, .58), (.34, .92, .3), "#ffffff", PAINT, k=.75)
    out.rbox((0, yr + .2, .77), (.29, .74, .12), "#1b1c1f", k=.7)
    out.rbox((0, .1, .3), (.32, .66, .1), "#2a2c2f", k=.5)
    out.rbox((0, .43, .62), (.4, .12, .68), "#ffffff", PAINT, k=.6, rot=("X", .28))
    out.rbox((0, yf, R * 2.05), (.16, .5, .1), "#ffffff", PAINT, k=.7, **fk)
    for s in (1, -1):
        out.tube([(s * .07, yf, R), (s * .06, yf - .17, .78)], .022, "#7d8287", CHROME, seg=6 if f else 3, **fk)
    out.rbox((0, yf - .2, .98), (.3, .2, .2), "#ffffff", PAINT, k=.7, **fk)
    out.tube([(-.34, yf - .34, 1.02), (-.12, yf - .22, 1.03), (.12, yf - .22, 1.03), (.34, yf - .34, 1.02)], .017, "#1b1c1f", seg=6 if f else 3, **fk)
    E((0, yf - .1, .99), (.075, .04, .06), LENS, HEAD, u=10 if f else 5, v=6 if f else 3, **fk)
    out.box(-.1, .1, yr - .37, yr - .33, .6, .68, RED, TAIL)
    for s, p in ((-1, TURN_L), (1, TURN_R)):
        out.box(s * .17 - .03, s * .17 + .03, yr - .35, yr - .31, .58, .63, AMBER, p)
        out.box(s * .19 - .03, s * .19 + .03, yf - .13, yf - .1, .9, .94, AMBER, p, **fk)
    if f:
        for s in (1, -1):
            out.tube([(s * .3, yf - .32, 1.03), (s * .34, yf - .28, 1.18)], .008, BLACK, seg=4, **fk)
            out.rbox((s * .36, yf - .28, 1.22), (.12, .03, .08), BLACK, k=.6, **fk)
        out.box(-.1, .1, yr - .39, yr - .37, .44, .56, PLATE)
        out.tube([(.17, yr + .1, .3), (.17, yr - .3, .36)], .045, "#6d7176", CHROME, seg=8)
    # the rider
    s0 = .84
    u, v = (12, 8) if f else (6, 4)
    E((0, yr + .3, s0 + .1), (.17, .15, .14), "#262b38", u=u, v=v)
    E((0, yr + .33, s0 + .36), (.19, .13, .3), "#ffffff", SHIRT, u=u, v=v, rot=("X", -.12))
    E((0, yr + .36, s0 + .54), (.22, .1, .11), "#ffffff", SHIRT, u=u, v=v)
    E((0, yr + .4, s0 + .76), (.082, .098, .118), "#ffffff", SKIN, u=u, v=v)
    E((0, yr + .385, s0 + .79), (.125, .15, .135), "#ffffff", HAIR, u=u + 2, v=v)
    if f:
        E((0, yr + .47, s0 + .765), (.09, .07, .055), "#20262c", CHROME, u=10, v=6)
    for s in (1, -1):
        sg = 7 if f else 4
        out.tube([(s * .2, yr + .36, s0 + .53), (s * .3, yr + .55, s0 + .32), (s * .31, yf - .33, 1.04)], [.055, .045, .034], "#ffffff", SHIRT, seg=sg)
        out.tube([(s * .1, yr + .32, s0 + .08), (s * .15, yr + .78, s0 + .02)], [.085, .066], "#262b38", seg=sg)
        out.tube([(s * .15, yr + .78, s0 + .02), (s * .12, yr + .72, .42)], [.064, .046], "#262b38", seg=sg)
        out.rbox((s * .12, yr + .8, .38), (.09, .26, .09), "#e4e4e0", k=.6)
    return out, glass


# ------------------------------------------------------------------------------------------------------ far shapes
def far(kind):
    """unit shapes (length 1 along y centred on 0, width 1, height 1), scaled to each vehicle"""
    o, c = Mesh(), (0, 0, .4)
    if kind == "car":
        S = [(.5, .2, .46, .44), (.47, .15, .55, .48), (.2, .14, .66, .5), (-.42, .14, .68, .5), (-.5, .17, .6, .46)]
        for (y, b, tp, w), (y2, b2, t2, w2) in zip(S, S[1:]):
            m = (0, (y + y2) / 2, .4)
            o.face([(-w, y, tp), (w, y, tp), (w2, y2, t2), (-w2, y2, t2)], "#ffffff", PAINT, away=m)
            for s in (1, -1):
                o.face([(s * w, y, b), (s * w, y, tp), (s * w2, y2, t2), (s * w2, y2, b2)], "#ffffff", PAINT, away=m)
        o.face([(-.44, .5, .2), (.44, .5, .2), (.44, .5, .46), (-.44, .5, .46)], "#2a2c30", away=c)
        o.face([(-.46, -.5, .17), (.46, -.5, .17), (.46, -.5, .6), (-.46, -.5, .6)], "#ffffff", PAINT, away=c)
        A = [(-.46, .19, .655), (.46, .19, .655), (.46, -.36, .67), (-.46, -.36, .67)]
        B = [(-.36, .02, .97), (.36, .02, .97), (.35, -.23, .97), (-.35, -.23, .97)]
        for i in range(4):
            j = (i + 1) % 4
            o.face([A[i], A[j], B[j], B[i]], "#222a31", CHROME, away=(0, -.1, .7))
        o.face(B, "#ffffff", PAINT, away=(0, -.1, .5))
        zl, zt, ax, hh = (.36, .47), (.44, .57), (.305, -.285, .07), .36
    else:
        o.box(-.5, .5, -.5, .5, .12, 1.0, "#ffffff", PAINT, skip="u")
        for s in (1, -1):
            o.face([(s * .503, .46, .42), (s * .503, -.44, .42), (s * .503, -.44, .8), (s * .503, .46, .8)], "#20272d", CHROME, away=c)
        o.face([(-.46, .503, .36), (.46, .503, .36), (.46, .503, .82), (-.46, .503, .82)], "#20272d", CHROME, away=c)
        o.face([(-.4, .0, 1.003), (.4, .0, 1.003), (.4, -.3, 1.003), (-.4, -.3, 1.003)], "#c9ccce", away=c)
        zl, zt, ax, hh = (.22, .29), (.24, .33), (.27, -.25, .04), .3
    for s in (1, -1):
        for y in ax[:2]:
            o.face([(s * .504, y - ax[2], 0), (s * .504, y + ax[2], 0), (s * .504, y + ax[2], hh), (s * .504, y - ax[2], hh)], "#101113", away=(0, y, .2))
        p = TURN_R if s > 0 else TURN_L
        for x0, x1, y, z, col, k in ((.26, .43, .506, zl, LENS, HEAD), (.28, .45, -.506, zt, RED, TAIL), (.45, .5, -.506, zt, AMBER, p), (.43, .49, .506, zl, AMBER, p)):
            o.face([(s * x0, y, z[0]), (s * x1, y, z[0]), (s * x1, y, z[1]), (s * x0, y, z[1])], col, k, away=c)
    return o


# ------------------------------------------------------------------------------------------------------ pack
SCALE = 3500.0
ROUGH = {PAINT: .3, PAINT2: .45, CHROME: .28, GLASS: .06, HEAD: .12, TAIL: .18, TURN_L: .18, TURN_R: .18, STOP: .2, SHIRT: .9, SKIN: .7, HAIR: .75, CABIN: .5, SIGN: .4}


def pack(m):
    """index + vertices of 24 bytes (put() stores the four attributes one after the other): i16 position x 3 + motion, i8 normal x 3 + part, u8 sqrt(linear colour) x 3 + roughness,
    i16 pivot x 3 + 0 (three.js axes: x right, y up, -z forward)"""
    p, n, c, o = (np.array(a, dtype=np.float64).reshape(-1, 3) for a in (m.p, m.n, m.c, m.o))
    ax = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    i16 = lambda a: np.ascontiguousarray(np.round(a).clip(-32767, 32767).astype("<i2")).view(np.uint8).reshape(len(p), -1)
    v = np.zeros((len(p), 24), np.uint8)
    v[:, 0:6] = i16(ax(p) * SCALE)
    v[:, 6:8] = i16(np.array(m.m, float).reshape(-1, 1))
    v[:, 8:11] = np.round(ax(n) * 127).astype(np.int8).view(np.uint8)
    v[:, 11] = m.k
    v[:, 12:15] = np.round(np.sqrt(c.clip(0, 1)) * 255)
    v[:, 15] = [round(ROUGH.get(q, .72) * 255) for q in m.k]
    v[:, 16:22] = i16(ax(o) * SCALE)
    u, idx = np.unique(v, axis=0, return_inverse=True)
    idx = idx.reshape(-1)
    # first-use order (kinder to the vertex cache than the sorted one)
    first = np.full(len(u), len(idx))
    np.minimum.at(first, idx, np.arange(len(idx)))
    order = np.argsort(first)
    rank = np.empty(len(u), int)
    rank[order] = np.arange(len(u))
    tri = rank[idx].reshape(-1, 3)
    # triangles collapsed by the rounding go
    q = u[order][:, :6]
    a, b, d = q[tri[:, 0]], q[tri[:, 1]], q[tri[:, 2]]
    bad = (a == b).all(1) | (b == d).all(1) | (a == d).all(1)
    return u[order], tri[~bad]


def main():
    models = {}
    for id_, t in TYPES.items():
        if ONLY and id_ not in ONLY:
            continue
        if id_ == "articbus":
            for part in "ab":
                models[f"articbus_{part}"] = [bus(t, 0, part), bus(t, 1, part)]
        else:
            fn = {"pickup": pickup, "bus": bus, "boxtruck": boxtruck, "scooter": scooter}.get(id_, car)
            models[id_] = [fn(t, 0), fn(t, 1)]
        print("built", id_, flush=True)
    blob, head = bytearray(), {"scale": SCALE, "stride": 24, "models": {}}

    def put(m):
        if not m.tri:
            return None
        v, i = pack(m)
        assert len(v) < 65536
        a = len(blob)
        for x0, x1 in ((0, 8), (8, 12), (12, 16), (16, 24)):  # planar: each attribute is a typed-array view at runtime
            blob.extend(v[:, x0:x1].tobytes())
        b = len(blob); blob.extend(i.astype("<u2").tobytes())
        while len(blob) % 4:
            blob.append(0)
        return [a, len(v), b, int(i.size)]
    for id_, (l0, l1) in models.items():
        r = {"lod0": put(l0[0]), "glass": put(l0[1]), "lod1": put(l1[0])}
        head["models"][id_] = r
        print(f"CMUSIM_RESULT {id_}: lod0 {r['lod0'][3] // 3} + glass {(r['glass'] or [0] * 4)[3] // 3}, lod1 {r['lod1'][3] // 3} triangles, {r['lod0'][1]} vertices")
    for k in ("car", "box"):
        r = head["models"][f"far_{k}"] = {"lod0": put(far(k)), "glass": None, "lod1": None}
        print(f"CMUSIM_RESULT far_{k}: {r['lod0'][3] // 3} triangles")
    if arg("--render"):
        from render import sheet
        sheet(models, arg("--render"), TYPES)
    if not ONLY:
        out = os.path.join(ROOT, arg("--out", "public/models/npc/vehicles.bin"))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        j = json.dumps(head, separators=(",", ":")).encode()
        j += b" " * (-(len(j) + 8) % 4)
        with open(out, "wb") as f:
            f.write(b"NPCV" + struct.pack("<I", len(j)) + j + blob)
        print("CMUSIM_RESULT wrote", out, os.path.getsize(out))


if __name__ == "__main__":
    main()
