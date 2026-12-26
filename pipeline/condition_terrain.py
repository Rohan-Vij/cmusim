"""Even out the lidar terrain under everything that is walked or driven on (called by build_terrain.py).

The 1 m grid carries the lidar's noise (parked cars, hedges, people, interpolation under trees) and smears every kerb,
wall and building edge over a metre or two, so walks came out bumpy, tilted and twisted, and a sidewalk lay level with the
road or below it. The app draws, walks and drives on these heights, so they are corrected here, once, for everything.

One sparse least-squares problem over the grid nodes near paving; the unknown is the correction d = new - lidar:

  data      every paved node stays at the lidar height, robustly (Huber, HUBER m): what sticks out of a smooth surface
            (a car, a shrub, a smeared edge) loses its say, the hill does not
  along     the height along each centre line, at its middle and both edges, bends slowly (WAVE m: grades and crests stay)
  across    a walk keeps the side it drains to but not more than CROSS across (CROSS_WIDE when wide), and is straight from edge to edge
  kerbs     the ground rises RISE m from the gutter to the walk within the metre behind the kerb line, where the drawn
            kerb covers it; a 1:12 ramp at the drops. The road's edge follows the road, not the sidewalk's smear
  squares   wide paving, courts and lots bend slowly in both directions
  round it  the correction fades out over the unpaved ground beside the paving (about FADE m)

Held as they are: stairs (a flight's end heights where the spec gives them), ramps, bridge decks and
their landings, the railway, the buggy
course's roadway, the closed patches of data/terrain_patches.json, water, and the ground at building doors. No correction
is carried across a modelled wall, and none is tried where the lidar really drops (more than CLIFF per metre across).
A correction is at most MOVE m; more (MOVE_EDGE, on a narrow walk MOVE_BANK) only where a wall, a bank or a building edge
has bled into a walk, or where the paving itself is bent by noise.

Needs the terrain-independent outputs of build_ground.py and build_landscape.py (ground_model.py).
"""
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import shapely
from scipy import ndimage as ndi
from scipy.sparse.linalg import LinearOperator, cg
from shapely.geometry import LineString, Point, Polygon

import ground_model as gm
import rasters
from config import OUT, ROOT

NX, NY = rasters.NX, rasters.NY
HUBER = 0.03
BLEED = 6.0                         # m from a building over which the lidar surface can be the slope from inside it
FOOT = 0.06                         # m: a model whose foot is this close to the lidar ground stands on it
SILL = {"collider": 0.12, "door": 0.25}     # and up to here it belongs to that ground: the height is kept
WAVE = {"walk": 16.0, "road": 16.0, "square": 12.0}     # m: shorter waves are taken out
CROSS, CROSS_WIDE = 0.02, 0.05      # steepest cross slope left on a walk; on paving 7 m wide and more
RISE = 0.14                         # walk over gutter 1 m behind the kerb line
RAMP, RAMP_FROM = 1 / 12, 0.5       # slope behind the kerb line at a crosswalk or driveway drop, and where it starts: the grid
                                    # carries a rise up to a metre forward, and the crosswalk lies on the road, not on the ramp
FADE = 1.5
REACH = 5.0                         # nodes farther than this from paving never move (m)
CLIFF = 1.0
MOVE, MOVE_EDGE, MOVE_BANK = 0.15, 0.5, 1.0         # largest correction (m); MOVE_EDGE only with a reason: the lidar tilts a walk by more than
TILT, NOISE = 0.10, 0.12            # TILT (a wall, a bank or a building edge bleeds in), or the paving bends by more than NOISE m
                                    # over 2 m either way (a car, a shrub, a smeared edge)
ROUNDS = 15


class System:
    """Rows of  sum(w_k * z[n_k]) = t  with a weight; solved for the correction of the free nodes."""

    def __init__(self):
        self.idx, self.val, self.rhs, self.wgt = [], [], [], []

    def add(self, points, coef, target, weight):
        """points: [(x, y)] arrays of the row's terms, coef: their factors."""
        if not len(points[0][0]):
            return
        idx, val = [], []
        for (x, y), c in zip(points, coef):
            i, w = gm.triangle(x, y)
            idx.append(i)
            val.append(w * np.broadcast_to(np.asarray(c, float), len(i))[:, None])
        n = len(idx[0])
        self._push(np.concatenate(idx, 1), np.concatenate(val, 1), np.broadcast_to(target, n), np.broadcast_to(weight, n))

    def _push(self, idx, val, rhs, wgt):
        keep = np.asarray(wgt) > 0
        self.idx.append(idx[keep]), self.val.append(val[keep])
        self.rhs.append(np.asarray(rhs, float)[keep]), self.wgt.append(np.asarray(wgt, float)[keep])

    def matrix(self):
        n = [len(r) for r in self.rhs]
        start = np.r_[0, np.cumsum(n)]
        r = np.concatenate([np.repeat(np.arange(k) + s, i.shape[1]) for k, s, i in zip(n, start, self.idx)])
        A = sp.csr_matrix((np.concatenate([v.ravel() for v in self.val]), (r, np.concatenate([i.ravel() for i in self.idx]))),
                          shape=(start[-1], NX * NY))
        return A, np.concatenate(self.rhs), np.concatenate(self.wgt)


def lattice_wave(length, step):
    """Weight of a second difference over `step` that halves waves of `length` m against a data weight of 1."""
    return (length / (2 * np.pi * step)) ** 4


def hero_feet(raw):
    """[[x, y, z]]: the ground where the hand-built models end on it (posts, plinths) and at their door sills. A part within
    FOOT of the lidar ground stands on it: the ground goes to the part. Farther off (SILL) it keeps the lidar's height."""
    with tempfile.TemporaryDirectory() as t:
        b, j = Path(t) / "hero.bin", Path(t) / "hero.json"
        subprocess.run(["node", "scripts/npc-hero-mesh.mjs", str(b), str(j)], cwd=ROOT, check=True)
        v = np.fromfile(b, "<f4").astype(float)
        rows = json.loads(j.read_text(encoding="utf8"))
    out, most = [], []
    for r in rows:
        if r["kind"] not in SILL:
            continue
        q = v[r["start"]:r["start"] + r["count"]].reshape(-1, 3)
        _, i = np.unique(np.floor(q[:, :2] / 2).astype(int), axis=0, return_inverse=True)
        o = np.lexsort((q[:, 2], i.ravel()))
        out.append(q[o][np.r_[True, np.diff(i.ravel()[o]) > 0]])      # the lowest vertex of every 2 m cell
        most.append(np.full(len(out[-1]), SILL[r["kind"]]))
    out, most = np.concatenate(out), np.concatenate(most)
    x0, y0 = rasters.X0 + 3, rasters.Y0 + 3
    ok = (out[:, 0] > x0) & (out[:, 0] < x0 + NX - 6) & (out[:, 1] > y0) & (out[:, 1] < y0 + NY - 6)
    out, most = out[ok], most[ok]
    g = gm.height(raw, out[:, 0], out[:, 1])
    gap = np.abs(out[:, 2] - g)
    out[:, 2] = np.where(gap < FOOT, out[:, 2], g)
    return out[gap < most]


def door_points():
    """Ground in front of the doors people use (npc_nav.json `door` spots)."""
    try:
        spots = gm.load("npc_nav.json")["spots"]
    except (FileNotFoundError, KeyError):
        return np.zeros((0, 2))
    return np.array([s["at"][:2] for s in spots if s["kind"] == "door"], float).reshape(-1, 2)


def held_nodes(m, raw):
    """Mask of nodes that keep their height."""
    X, Y = np.meshgrid(*rasters.grid_xy())
    hold = np.zeros((NY, NX), bool)

    def mark(geoms, grow=0.0):
        for g in geoms:
            g = g.buffer(grow) if grow else g
            if g.is_empty:
                continue
            x0, y0, x1, y1 = g.bounds
            i0, i1 = max(int(x0 - rasters.X0), 0), min(int(x1 - rasters.X0) + 2, NX)
            j0, j1 = max(int(y0 - rasters.Y0), 0), min(int(y1 - rasters.Y0) + 2, NY)
            if i0 < i1 and j0 < j1:
                hold[j0:j1, i0:i1] |= shapely.contains_xy(g, X[j0:j1, i0:i1], Y[j0:j1, i0:i1])

    mark(m.stairs + m.ramps, 0.2)
    mark(m.decks, 0.5)
    mark(m.landings)            # build_bridges fits a deck's end to this ground; a kerb's rise here would be a hump
    mark(m.rails, 4.0)
    spec = json.loads((ROOT / "data" / "terrain_patches.json").read_text(encoding="utf-8"))
    for p in spec["patches"]:
        if not p.get("blend"):
            mark([Polygon(p["polygon"])], float(p.get("hold", 1.0)))
    for p in spec["patches"]:       # an authored surface with a soft edge is held inside that edge
        if p.get("blend") and p["mode"] == "set":
            mark([Polygon(p["polygon"])], -float(p["blend"]))
    # the buggy course: all of its own width, and the roadway beside it (not the ground behind its kerbs)
    xs, ys = X.ravel(), Y.ravel()
    near = shapely.contains_xy(m.course, xs, ys)
    kind = m.kind[gm.cell_of(xs, ys)]
    hold |= (near & (kind == gm.ROAD)).reshape(NY, NX)
    hold |= shapely.contains_xy(m.course.buffer(1.5 - gm.RACE_CLEAR), xs, ys).reshape(NY, NX)
    hold |= (kind == gm.WATER).reshape(NY, NX)
    hold[[0, -1]] = hold[:, [0, -1]] = True
    return hold


def across(m, walks, kerbs):
    """Lateral extent of each station that is walk and not under the drawn kerb: (lo, hi) offsets along the left normal."""
    for w in walks:
        p, n, hw = w["p"], w["n"], w["hw"]
        lo, hi = -hw.copy(), hw.copy()
        for sign in (-1, 1):
            e = p + n * (sign * hw)[:, None]
            k, _, u = kerbs.locate(e[:, 0], e[:, 1], 1.3)
            cut = (k >= 0) & (u > -0.5) & (u < 1.0)
            back = np.where(cut, 1.0 - u, 0.0)
            back = np.minimum(back, np.maximum(2 * hw - 0.5, 0))
            if sign < 0:
                lo = lo + back
            else:
                hi = hi - back
        w["lo"], w["hi"] = lo, hi


def condition(raw, model=None, log=print, window=None, reasons=None):
    """The corrected copy of `raw` ([NY][NX], local heights); `window` (x0, y0, x1, y1): only there (for trials)."""
    raw = raw.astype(np.float64)
    m = model or gm.GroundModel()
    kerbs = gm.Kerbs(m.S["curbs"])
    hold = held_nodes(m, raw)
    H = lambda x, y: gm.height(raw, x, y)
    S = System()

    # ---- the paving, node by node
    X, Y = np.meshgrid(*rasters.grid_xy())
    kind = m.kind[gm.cell_of(X + 1e-6, Y + 1e-6)]
    paved = np.isin(kind, (gm.WALK, gm.ROAD, gm.PARKING, gm.FIELD))
    D = ndi.distance_transform_edt(~ndi.binary_dilation(m.kind[::2, ::2] > 0, iterations=1)) * 2 * gm.FINE
    far = D[np.minimum((np.arange(NY) * 2), D.shape[0] - 1)][:, np.minimum(np.arange(NX) * 2, D.shape[1] - 1)]
    free = ~hold & (far < REACH)
    inside = np.zeros((NY, NX), bool)     # in a building: no data, just carried along
    bmask = gm.burn([(g, 1) for g in m.buildings]).astype(bool)
    inside = bmask[gm.cell_of(X, Y)]
    wall = gm.burn([(LineString(l["path"]).buffer(max(l["width"] / 2, 0.3)), 1) for l in m.walls if len(l["path"]) > 1]).astype(bool)
    skip = gm.burn([(g.buffer(0.4), 1) for g in m.stairs + m.ramps] + [(g, 1) for g in m.decks]).astype(bool)

    # the bare-earth model is interpolated through every building, and that slope runs on into the paving beside it: the
    # nearer the wall, the less a height says (and the farther it may be corrected)
    jj, ii = gm.cell_of(X, Y)
    jj, ii = np.minimum(jj // 2, (gm.NYF - 1) // 2), np.minimum(ii // 2, (gm.NXF - 1) // 2)
    to_wall = ndi.distance_transform_edt(~bmask[::2, ::2])[jj, ii] * 2 * gm.FINE
    steep = ndi.maximum_filter(np.hypot(*np.gradient(ndi.uniform_filter(raw, 3))), 5) > 0.10
    bleed = (to_wall < BLEED) & steep & paved & (kind != gm.ROAD)
    trust = np.where(bleed, np.clip((to_wall - 0.5) / BLEED, 0.15, 1.0) ** 2, 1.0)
    # ---- along and across the walks
    near = lambda p, g=12.0: window is None or bool(((p[:, 0] > window[0] - g) & (p[:, 0] < window[2] + g)
                                                     & (p[:, 1] > window[1] - g) & (p[:, 1] < window[3] + g)).any())
    if window is not None:
        free &= (X > window[0]) & (X < window[2]) & (Y > window[1]) & (Y < window[3])
    walks = [{"p": p, "hw": np.maximum(h - 0.05, 0.3)} for p, h in gm.centrelines(m.kind == gm.WALK) if near(p)]
    for w in walks:
        w["n"] = gm.normals(w["p"])
    across(m, walks, kerbs)
    lam = lattice_wave(WAVE["walk"], 1.0)
    cliffs = 0
    bend = np.zeros((NY, NX), bool)
    for a in (0, 1):
        q = np.abs(np.roll(raw, 2, a) - 2 * raw + np.roll(raw, -2, a)) > NOISE
        same_ = paved & np.roll(paved, 2, a) & np.roll(paved, -2, a)
        bend |= q & same_
    bend = ndi.binary_dilation(bend, iterations=2) & paved
    limit = np.where(bend, MOVE_EDGE, MOVE)
    limit = np.where(bleed, MOVE_BANK, limit)
    # a road is measured well: only a spot that stands out of its own surroundings is noise
    on_road = (kind == gm.ROAD).astype(float)
    mean = ndi.gaussian_filter(raw * on_road, 4) / np.maximum(ndi.gaussian_filter(on_road, 4), 1e-3)
    mean += ndi.gaussian_filter((raw - mean) * on_road, 4) / np.maximum(ndi.gaussian_filter(on_road, 4), 1e-3)
    spike = ndi.binary_dilation((np.abs(raw - mean) > MOVE) & (kind == gm.ROAD), iterations=2)
    limit = np.where((kind == gm.ROAD) & ~spike, MOVE, limit).ravel()
    why = np.where(bleed, 1, np.where(kind == gm.ROAD, 2 * (spike & bend), 2 * bend)).ravel()
    for w in walks:
        p, n, lo, hi = w["p"], w["n"], w["lo"], w["hi"]
        at = lambda o: (p[:, 0] + n[:, 0] * o, p[:, 1] + n[:, 1] * o)
        mid = (lo + hi) / 2
        A, B, C = at(lo), at(hi), at(mid)
        width = np.maximum(hi - lo, 0.4)
        zl, zh, zc = H(*A), H(*B), H(*C)
        cr = (zh - zl) / width
        ok = ~(skip[gm.cell_of(*A)] | skip[gm.cell_of(*B)] | skip[gm.cell_of(*C)])
        steep = np.abs(cr) > CLIFF
        cliffs += int((steep & ok).sum())
        ok &= ~steep
        # the drainage side it has over a longer stretch, no more than CROSS
        v = ok.astype(float)
        c = ndi.gaussian_filter1d(np.clip(cr, -0.15, 0.15) * v, 8, mode="nearest") / np.maximum(ndi.gaussian_filter1d(v, 8, mode="nearest"), 1e-3)
        cap = np.interp(width, (3.5, 7.0), (CROSS, CROSS_WIDE))
        c = np.clip(c, -cap, cap)
        c = np.where(np.abs(c) < 0.01, np.where(c < 0, -0.01, 0.01) * (np.abs(c) > 0.002), c)
        c = ndi.gaussian_filter1d(c, 4, mode="nearest")
        tilt = ndi.binary_dilation(ok & (np.abs(cr) > TILT) & (width < 7), iterations=2) & ok
        bank = tilt & (width < 3.5) & (ndi.maximum_filter1d(np.abs(cr), 5) > 0.3)
        for P in (A, B, C):
            for sel, most in ((tilt, MOVE_EDGE), (bank, MOVE_BANK)):
                n_ = gm.triangle(P[0][sel], P[1][sel])[0].ravel()
                n_ = n_[kind.ravel()[n_] != gm.ROAD]
                limit[n_] = np.maximum(limit[n_], most)
                why[n_] = np.where(why[n_] == 0, 3 if most == MOVE_EDGE else 4, why[n_])
        S.add([B, A], [1, -1], c * width, 20.0 * ok * np.minimum(1.5 / width, 2))
        S.add([A, B, C], [1, 1, -2], 0.0, 6.0 * ok)
        for P, k in ((A, .5), (C, 1.0), (B, .5)):     # second differences over 1 m, every half metre
            if len(p) > 4:
                q = lambda s: (P[0][s], P[1][s])
                o = ok[:-4] & ok[2:-2] & ok[4:]
                S.add([q(slice(None, -4)), q(slice(2, -2)), q(slice(4, None))], [1, -2, 1], 0.0, lam * k * 0.5 * o)

    # ---- roads: along the centre and both edges, straight from the edge inward
    lam = lattice_wave(WAVE["road"], 1.0)
    for r, ln in zip(m.roads, m.road_lines):
        k = max(int(round(ln.length)), 4)
        p = shapely.get_coordinates(shapely.line_interpolate_point(ln, np.linspace(0, ln.length, k + 1)))
        if not near(p):
            continue
        n = gm.normals(p)
        half = r["width"] / 2 - 0.4
        for o in (-half, -half / 2, 0, half / 2, half):
            x, y = p[:, 0] + n[:, 0] * o, p[:, 1] + n[:, 1] * o
            ok = (m.kind[gm.cell_of(x, y)] == gm.ROAD) & ~skip[gm.cell_of(x, y)]
            ok = ok[:-2] & ok[1:-1] & ok[2:]
            S.add([(x[:-2], y[:-2]), (x[1:-1], y[1:-1]), (x[2:], y[2:])], [1, -2, 1], 0.0, lam * 0.5 * ok)

    # ---- kerbs: gutter follows the road, the walk stands over it
    for c, ln in enumerate(kerbs.lines):
        k = max(int(round(ln.length / 0.7)), 3)
        s = np.linspace(0, ln.length, k + 1)
        if not near(kerbs.at(c, s)):
            continue
        p, n, raise_, soft = kerbs.frame(np.full(len(s), c), s)
        at = lambda u: (p[:, 0] + n[:, 0] * u, p[:, 1] + n[:, 1] * u)
        road = (m.kind[gm.cell_of(*at(-0.6))] == gm.ROAD) & ~skip[gm.cell_of(*at(-0.6))]
        z0, z1 = H(*at(-0.6)), H(*at(1.0))
        back = at(1.0)
        q = gm.cell_of(*back)
        ok = road & ~skip[q] & ~bmask[q] & (np.abs(z1 - z0) < 0.7)
        walk = m.kind[q] == gm.WALK
        lo, hi = np.where(walk, RISE - 0.01, 0.05), np.where(walk, RISE + 0.03, 0.20)
        want = np.clip(z1 - z0, lo, hi) * raise_ + RAMP * (1 - RAMP_FROM) * (1 - raise_)
        S.add([back, at(-0.6)], [1, -1], want, np.where(walk, 12.0, 4.0) * ok)
        end = at(1.7)
        ramp = ok & (raise_ < 0.5) & (m.kind[gm.cell_of(*end)] == gm.WALK) & ~skip[gm.cell_of(*end)]
        S.add([end, at(-0.6)], [1, -1], (1.7 - RAMP_FROM) * RAMP, 8.0 * ramp)
        S.add([at(0.0), at(-0.6)], [1, -1], 0.01 * raise_, np.where(raise_ < 0.5, 12.0, 6.0) * ok)
        S.add([at(-0.3), at(-1.3), at(-2.3)], [1, -2, 1], 0.0, 6.0 * road)
        if k > 6:
            e = [at(-0.4), at(1.0)]
            for x, y in e:
                o = road[:-2] & road[1:-1] & road[2:]
                S.add([(x[:-2], y[:-2]), (x[1:-1], y[1:-1]), (x[2:], y[2:])], [1, -2, 1], 0.0, lam * 0.3 * o)

    # ---- doors and stair ends stay where the models meet the ground
    door = door_points()
    if len(door):
        # only where the ground in front is level: else the height at the door is the building's slope, not a threshold
        ring = [H(door[:, 0] + 3 * np.cos(t), door[:, 1] + 3 * np.sin(t)) for t in np.arange(0, 6.28, 0.785)]
        out = np.stack([np.where(bmask[gm.cell_of(door[:, 0] + 3 * np.cos(t), door[:, 1] + 3 * np.sin(t))], np.nan, z)
                        for t, z in zip(np.arange(0, 6.28, 0.785), ring)])
        z = H(*door.T)
        level = np.nanmax(np.abs(np.where(np.isnan(out), z, out) - z), 0) < 0.3
        S.add([door.T], [1], z, 15.0 * level)
    feet = hero_feet(raw)
    S.add([feet[:, :2].T], [1], feet[:, 2], 60.0)
    for st in m.L["steps"] + m.L["ramps"]:
        for edge, z in ((st["bottom"], st.get("zBottom")), (st["top"], st.get("zTop"))):
            other = st["top"] if edge is st["bottom"] else st["bottom"]
            e, o = np.array(edge, float), np.array(other, float).mean(0)
            out = e.mean(0) - o
            out /= max(np.hypot(*out), 1e-6)
            pts = np.array([e[0] + (e[1] - e[0]) * t + out * 0.5 for t in (0.1, 0.5, 0.9)])
            g = H(*pts.T)
            t = np.full(3, float(np.median(g)) if z is None or abs(z - np.median(g)) > 0.35 else z - 0.01)
            S.add([pts.T], [1], t, 15.0)

    # ---- grid terms: squares bend slowly; the correction fades out over the lawn, and not through walls
    node = np.arange(NX * NY).reshape(NY, NX)
    big = np.isin(m.kind, (gm.WALK, gm.FIELD, gm.PARKING, gm.ROAD))
    lam = lattice_wave(WAVE["square"], 1.0)
    wallnode = wall[gm.cell_of(X, Y)]
    same = np.where(paved & ~inside & ~hold, np.where(kind == gm.ROAD, 1, np.where(kind == gm.WALK, 2, 3)), 0)
    wide = ndi.distance_transform_edt(big[::2, ::2])[jj, ii] * 2 * gm.FINE > 1.5
    rows = []
    for a in ((0, 1), (1, 0)):
        c0 = node[a[0]:NY - a[0], a[1]:NX - a[1]].ravel()
        off = a[0] * NX + a[1]
        n0, n2 = c0 - off, c0 + off
        s = same.ravel()
        rel = np.abs(raw.ravel()[n2] - raw.ravel()[n0]) < 1.0
        ok = (s[c0] > 0) & (s[n0] == s[c0]) & (s[n2] == s[c0]) & wide.ravel()[c0] & rel & ~wallnode.ravel()[c0]
        rows.append((np.column_stack([n0, c0, n2])[ok], [1.0, -2.0, 1.0], np.where(s[c0][ok] == 1, 0.35, 1.0) * lam))
    for idx, v, w in rows:
        S._push(idx, np.broadcast_to(v, idx.shape), np.zeros(len(idx)), w)
    A, t, w = S.matrix()

    links, lw = [], []
    for off, sl0, sl1, hor in ((1, np.s_[:, :-1], np.s_[:, 1:], True), (NX, np.s_[:-1], np.s_[1:], False)):
        n0, n1 = node[sl0].ravel(), node[sl1].ravel()
        mx, my = X.ravel()[n0] + (0.5 if hor else 0), Y.ravel()[n0] + (0 if hor else 0.5)
        cut = wall[gm.cell_of(mx, my)] | wallnode.ravel()[n0] | wallnode.ravel()[n1]
        links.append(np.column_stack([n0, n1]))
        lw.append(np.where(cut, 0.01, 1.0))
    links, lw = np.concatenate(links), np.concatenate(lw)
    MU = 0.6
    L = sp.csr_matrix((np.tile([1.0, -1.0], len(links)), (np.repeat(np.arange(len(links)), 2), links.ravel())), shape=(len(links), NX * NY))
    L = sp.diags(np.sqrt(MU * lw)) @ L

    f = np.flatnonzero(free.ravel())
    r0 = raw.ravel()
    A, L = A.tocsc()[:, f], L.tocsc()[:, f]
    use = np.diff(A.tocsr().indptr) > 0
    b = t - (S_dot(S, r0))
    A, b, w = A.tocsr()[use], b[use], w[use]
    data = np.where(paved & ~inside, trust, MU / FADE ** 2).ravel()[f]
    data = np.where(inside.ravel()[f], 0.02, data)
    on = (paved & ~inside).ravel()[f]
    K = (A.T @ sp.diags(w) @ A + L.T @ L).tocsr()
    g = A.T @ (w * b)
    d = np.zeros(len(f))
    lim = limit[f]
    log(f"  conditioning: {len(f)} nodes, {len(b)} equations, {len(walks)} walks; {cliffs / 2:.0f} m of walk on a real drop left alone")
    for it in range(ROUNDS):
        h = np.where(on, np.minimum(1.0, HUBER / np.maximum(np.abs(d), 1e-6)), 1.0)
        h = np.maximum(h, 0.08)
        over = np.where(np.abs(d) > lim, 30.0, 0.0)     # past its limit a node is pulled back to the limit
        M = K + sp.diags(data * h + over)
        di = 1 / M.diagonal()
        d0 = d
        d, info = cg(M, g + over * np.sign(d) * lim, x0=d, rtol=1e-5, maxiter=1500, M=LinearOperator(M.shape, lambda v: di * v))
        if it > 3 and np.percentile(np.abs(d - d0), 99.95) < 0.004:
            break
        log(f"    round {it + 1}: change p99.95 {np.percentile(np.abs(d - d0), 99.95) * 100:.1f} cm, over the limit {np.mean(np.abs(d) > lim + 0.01) * 100:.2f} %")
    log(f"  {it + 1} rounds, last change p99.95 {np.percentile(np.abs(d - d0), 99.95) * 100:.1f} cm")
    d = np.clip(d, -lim, lim)
    out = raw.copy().ravel()
    out[f] += d
    log(f"  moved: {np.mean(np.abs(d[on]) > 0.15) * 100:.1f} % of the paved nodes by more than 0.15 m, median {np.median(np.abs(d[on])) * 100:.1f} cm, "
        f"p95 {np.percentile(np.abs(d[on]), 95) * 100:.1f} cm")
    big = on & (np.abs(d) > MOVE + 0.01)
    log("  why more than 0.15 m: " + ", ".join(f"{t} {int((big & (why[f] == k)).sum())}" for k, t in enumerate(
        ("no reason", "slope running out of a building", "bent by noise", "walk tilted by an edge", "walk on a bank"))))
    if reasons is not None:
        reasons[:] = [why.reshape(NY, NX)]
    return out.reshape(NY, NX)


def S_dot(S, z):
    """Row values of the system on heights z."""
    return np.concatenate([(z[i] * v).sum(1) for i, v in zip(S.idx, S.val)])


if __name__ == "__main__":
    import sys

    import build_terrain
    from config import ELEV_OFFSET
    h = rasters.load()["dem"] - ELEV_OFFSET
    build_terrain.apply_patches(h)
    win = [float(v) for v in sys.argv[2:6]] or None
    why = []
    condition(h, window=win, reasons=why).astype("<f4").tofile(sys.argv[1])
    why[0].astype("u1").tofile(sys.argv[1] + ".why")
