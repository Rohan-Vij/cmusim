"""The painted ground as rasters, and the centre lines of everything that is walked or driven on.

Shared by audit_walks.py (measures the ground under them) and condition_terrain.py (smooths it). Reads the built,
terrain-independent outputs: ground.json, streets.json, landscape.json, buildings.json, bridges.json, railway.json.
The final ground is composed as the renderer does (OSM ground cover in list order, landscape surfaces on top).

Fine raster: FINE m cells over the terrain grid, [j, i] with row 0 the southern edge; cell (0, 0) covers the FINE m
square whose lower left corner is the terrain's south-west node.
"""
import hashlib
import json
import math
import pickle

import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy import ndimage as ndi
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring

import rasters
from config import OUT, RAW_AOI, ROOT

FINE = 0.25
NXF, NYF = int((rasters.NX - 1) / FINE), int((rasters.NY - 1) / FINE)
AFFINE = Affine(FINE, 0, rasters.X0, 0, FINE, rasters.Y0)   # row 0 = south

# surface kinds of the fine raster
BASE, ROAD, PARKING, WALK, FIELD, WATER = 0, 1, 2, 3, 4, 5
KIND = {"road": ROAD, "parking": PARKING, "water": WATER, "sports": FIELD, "turf": FIELD, "track": FIELD, "rubber": FIELD,
        **{c: WALK for c in ("paved_area", "sidewalk", "path", "steps", "tactile", "crosswalk", "asphalt", "aggregate",
                             "pavers_light", "pavers_dark", "pavers_red", "brick_pavers", "granite", "stone", "cobble",
                             "gravel", "wood_deck", "concrete", "setts")}}
# "dirt" stays BASE: trails follow the ground as it is
CAMPUS_AREAS = {"engineering_quad", "forbes_corridor", "gates_purnell", "gesling_stadium", "greek_quad", "hamburg_smith",
                "margaret_morrison_st", "morewood", "mudge_courtyard", "soccer_field", "tennis_courts", "tepper_quad",
                "the_cut", "the_mall", "west_tcs_field"}
LANDING = 8.0
RACE_CLEAR = 2.2        # nodes within the course's half width + this keep their heights (m)


def load(name, data=OUT):
    return json.loads((data / name).read_text(encoding="utf-8"))


def burn(shapes, dtype="uint8", fill=0, all_touched=False):
    """[(geometry, value)] -> fine raster, later shapes on top."""
    shapes = [(g, v) for g, v in shapes if g is not None and not g.is_empty]
    if not shapes:
        return np.full((NYF, NXF), fill, dtype)
    return rasterize(shapes, out_shape=(NYF, NXF), transform=AFFINE, fill=fill, dtype=dtype, all_touched=all_touched)


def poly(rings):
    p = Polygon(rings[0], rings[1:])
    return p if p.is_valid else p.buffer(0)


def cell_of(x, y):
    i = np.clip(((np.asarray(x) - rasters.X0) / FINE).astype(int), 0, NXF - 1)
    j = np.clip(((np.asarray(y) - rasters.Y0) / FINE).astype(int), 0, NYF - 1)
    return j, i


class GroundModel:
    def __init__(self, data=OUT):
        self.G, self.S, self.L = load("ground.json", data), load("streets.json", data), load("landscape.json", data)
        feats = [(poly(f["rings"]), f["cls"], None) for f in self.G["features"]]
        feats += [(poly(s["rings"]), s["type"], s["id"]) for s in self.L["surfaces"]]
        self.feats = feats
        # one entry per feature; 0 = nothing painted
        self.fid = burn([(g, k + 1) for k, (g, _, _) in enumerate(feats)], "int32")
        lut = np.array([BASE] + [KIND.get(c, BASE) for _, c, _ in feats], "uint8")
        self.kind = lut[self.fid]
        self.stairs = [Polygon(s["bottom"] + s["top"][::-1]).buffer(0) for s in self.L["steps"]]
        self.stairs = [g if g.area > 0.01 else Polygon(s["bottom"] + s["top"]).buffer(0)
                       for g, s in zip(self.stairs, self.L["steps"])]
        self.ramps = [Polygon(s["bottom"] + s["top"][::-1]).buffer(0) for s in self.L["ramps"]]
        self.walls = [l for l in self.L["lines"] if l["type"] in ("retaining_wall", "wall", "seat_wall", "planter_edge")]
        foot = []
        for b in load("buildings.json", data)["buildings"]:
            for p in b.get("parts", []):
                foot.append(poly([p["outer"], *p.get("holes", [])]))
        self.buildings = foot
        self.decks = []
        self.landings = []      # the ground a deck comes down on: LANDING m past each end that meets the ground
        for b in load("bridges.json", data)["bridges"]:
            ln = LineString([q[:2] for q in b["path"]])
            self.decks.append(ln.buffer(b["width"] / 2 + 0.5, cap_style="flat"))
            pts = list(ln.coords)
            for end, (e, q) in zip(b.get("ends", []), ((pts[0], pts[1]), (pts[-1], pts[-2]))):
                if end["kind"] == "ground":
                    k = LANDING / math.dist(e, q)
                    out = (e[0] + (e[0] - q[0]) * k, e[1] + (e[1] - q[1]) * k)
                    self.landings.append(LineString([e, out]).buffer(b["width"] / 2 + 1.5, cap_style="flat"))
        rail = load("railway.json", data)
        self.rails = []
        for t in rail.get("tracks", []):
            ln = LineString([p[:2] for p in t["pts"]])
            if t.get("tunnel"):   # the line under the hill does not touch the ground above it
                ln = substring(ln, t["tunnel"] - 3.0, ln.length)
            self.rails.append(ln)
        course = json.loads((ROOT / "data" / "race" / "course.json").read_text(encoding="utf-8"))
        P = np.array(course["points"])[:, :2]
        W = np.array(course["width"], float)
        self.course = shapely.union_all([LineString(P[k:k + 2]).buffer(max(W[k], W[k + 1]) / 2 + RACE_CLEAR)
                                         for k in range(len(P) - 1)])
        self.areas = {a["area"]: Polygon(a["boundary"]).buffer(0) for a in self.L["areas"] if len(a.get("boundary") or []) > 2}
        self.campus = shapely.union_all([g for k, g in self.areas.items() if k in CAMPUS_AREAS]).buffer(25).buffer(-10)
        shapely.prepare(self.campus)
        self.roads = [r for r in self.S["roads"]]
        self.road_lines = [LineString(r["path"]) for r in self.roads]
        self.road_tree = shapely.STRtree(self.road_lines)

    def region(self, x, y):
        a = self.areas.get("tepper_quad")
        if a is not None and a.buffer(8).contains(Point(x, y)):
            return "tepper"
        return "campus" if self.campus.contains(Point(x, y)) else "streets"

    def street(self, x, y):
        k = [k for k in self.road_tree.query(Point(x, y).buffer(60)) if self.roads[k]["name"]]
        return self.roads[min(k, key=lambda q: self.road_lines[q].distance(Point(x, y)))]["name"] if k else ""


# ------------------------------------------------------------------------------------------ centre lines
def _thin(mask):
    """Zhang-Suen thinning, on the list of set cells (numpy only)."""
    h, w = mask.shape
    m = np.zeros((h + 2, w + 2), np.uint8)
    m[1:-1, 1:-1] = mask
    f = m.ravel()
    W = w + 2
    off = np.array([W, W + 1, 1, -W + 1, -W, -W - 1, -1, W - 1])   # N NE E SE S SW W NW
    idx = np.flatnonzero(f)
    while True:
        gone = 0
        for step in (0, 1):
            # only cells with a clear neighbour can go
            P = f[idx[:, None] + off]
            B = P.sum(1)
            A = ((P == 0) & (np.roll(P, -1, 1) == 1)).sum(1)
            N, E, S_, W_ = P[:, 0], P[:, 2], P[:, 4], P[:, 6]
            c = (N * E * S_ == 0) & (E * S_ * W_ == 0) if step == 0 else (N * E * W_ == 0) & (N * S_ * W_ == 0)
            kill = (B >= 2) & (B <= 6) & (A == 1) & c
            f[idx[kill]] = 0
            gone += int(kill.sum())
            idx = idx[~kill]
        if not gone:
            break
    return m[1:-1, 1:-1].astype(bool)


def _trace(skel):
    """Skeleton cells -> polylines of (j, i) between junctions / ends."""
    pts = np.argwhere(skel)
    index = {(int(j), int(i)): k for k, (j, i) in enumerate(pts)}
    nb = []
    for j, i in index:
        n4 = [(j + a, i + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (j + a, i + b) in index]
        n8 = [(j + a, i + b) for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1))
              if (j + a, i + b) in index and (j + a, i) not in index and (j, i + b) not in index]
        nb.append([index[q] for q in n4 + n8])
    done, out = set(), []
    for k in range(len(pts)):
        if len(nb[k]) == 2:
            continue
        for q in nb[k]:
            if (k, q) in done:
                continue
            line, a, b = [k, q], k, q
            done.add((k, q))
            while len(nb[b]) == 2:
                c = nb[b][0] if nb[b][0] != a else nb[b][1]
                a, b = b, c
                line.append(b)
            done.add((line[-1], line[-2]))
            out.append(pts[line])
    seen = np.zeros(len(pts), bool)
    index_arr = {tuple(p): k for k, p in enumerate(map(tuple, pts))}
    for l in out:
        for p in l:
            seen[index_arr[tuple(p)]] = True
    for k in np.flatnonzero(~seen):   # closed rings
        if seen[k] or len(nb[k]) != 2:
            continue
        line, a, b = [k], k, nb[k][0]
        while b != k and not seen[b]:
            seen[b] = True
            line.append(b)
            n = nb[b]
            a, b = b, (n[0] if n[0] != a else n[1]) if len(n) == 2 else k
        seen[k] = True
        out.append(pts[line + [k]])
    return out


def centrelines(mask, *args, **kw):
    """_centrelines(), kept on disk between runs (the thinning takes half a minute)."""
    key = hashlib.sha1(np.packbits(mask).tobytes() + repr((args, sorted(kw.items()))).encode()).hexdigest()[:16]
    path = RAW_AOI / f"centrelines_{key}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    out = _centrelines(mask, *args, **kw)
    for old in RAW_AOI.glob("centrelines_*.pkl"):
        old.unlink()
    path.write_bytes(pickle.dumps(out))
    return out


def _centrelines(mask, max_half=4.5, min_len=4.0, step=0.5):
    """Centre lines of the strips of a fine-raster mask: [(points [n, 2] every `step` m, half width [n])]. Wider places
    (squares) than 2 * max_half give no line."""
    mask = ndi.binary_closing(mask, iterations=1) | mask
    D = ndi.distance_transform_edt(mask) * FINE
    sk = _thin(mask & (D <= max_half + 3 * FINE))
    sk &= D <= max_half
    out = []
    for l in _trace(sk):
        if (len(l) - 1) * FINE < min_len * 0.6:
            continue
        p = np.column_stack([rasters.X0 + (l[:, 1] + 0.5) * FINE, rasters.Y0 + (l[:, 0] + 0.5) * FINE])
        hw = D[l[:, 0], l[:, 1]]
        closed = np.allclose(p[0], p[-1])
        s = 1.2 / FINE   # smooth the staircase
        q = np.column_stack([ndi.gaussian_filter1d(p[:, a], s, mode="wrap" if closed else "nearest") for a in (0, 1)])
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        # a branch that is no longer than the strip is wide is the spur into a corner, not a walk
        if d[-1] < min_len or d[-1] < 1.6 * float(np.median(hw)):
            continue
        n = max(int(round(d[-1] / step)), 2)
        t = np.linspace(0, d[-1], n + 1)
        out.append((np.column_stack([np.interp(t, d, q[:, 0]), np.interp(t, d, q[:, 1])]), np.interp(t, d, hw)))
    return out


def normals(p):
    """Unit left normals along a polyline (smoothed over ~1.5 m of 0.5 m stations)."""
    t = np.gradient(p, axis=0)
    t = ndi.uniform_filter1d(t, 3, axis=0, mode="nearest")
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]
    return np.column_stack([-t[:, 1], t[:, 0]])


def height(h, x, y):
    """Terrain height on the app's triangles (src/heightGrid.ts)."""
    fx = np.clip((np.asarray(x, float) - rasters.X0) / rasters.CELL, 0, rasters.NX - 1.001)
    fy = np.clip((np.asarray(y, float) - rasters.Y0) / rasters.CELL, 0, rasters.NY - 1.001)
    i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - i, fy - j
    a, b, c, e = h[j, i], h[j, i + 1], h[j + 1, i], h[j + 1, i + 1]
    return np.where(tx >= ty, a + (b - a) * tx + (e - b) * ty, a + (e - c) * tx + (c - a) * ty)


def triangle(x, y):
    """The three grid nodes (flat indices) under each point and their weights, as height() interpolates."""
    fx = np.clip((np.asarray(x, float) - rasters.X0) / rasters.CELL, 0, rasters.NX - 1.001)
    fy = np.clip((np.asarray(y, float) - rasters.Y0) / rasters.CELL, 0, rasters.NY - 1.001)
    i, j = np.floor(fx).astype(np.int64), np.floor(fy).astype(np.int64)
    tx, ty = fx - i, fy - j
    a = j * rasters.NX + i
    lower = tx >= ty
    n1 = np.where(lower, a + 1, a + rasters.NX)
    idx = np.stack([a, n1, a + rasters.NX + 1], -1)
    big, small = np.where(lower, tx, ty), np.where(lower, ty, tx)
    return idx, np.stack([1 - big, big - small, small], -1)


# ------------------------------------------------------------------------------------------ kerbs
FLARE, TAPER, SOFT_RAMP = 1.2, 0.9, 0.5    # src/landscape/streets.ts


def _smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _away(s, ivs, r):
    k = np.ones(len(s))
    for a, b in ivs:
        k = np.minimum(k, np.where((s >= a) & (s <= b), 0, _smooth(np.where(s < a, a - s, s - b) / r)))
    return k


class Kerbs:
    """The kerb runs of streets.json as src/landscape/streets.ts buildCurb() draws them."""

    def __init__(self, runs):
        self.runs = runs
        self.lines = [LineString(c["path"]) for c in runs]
        # the nearest-kerb search runs on short pieces: the runs are hundreds of metres long
        cuts = [(c, seg) for c, ln in enumerate(self.lines) for seg in shapely.get_parts(
            shapely.linestrings(np.stack([np.array(ln.coords)[:-1], np.array(ln.coords)[1:]], 1)))]
        self.owner = np.array([c for c, _ in cuts])
        self.tree = shapely.STRtree([g for _, g in cuts])
        self.xy = [np.array(c["path"], float) for c in runs]
        self.cum = [np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))] for p in self.xy]

    def at(self, c, s):
        """Points at arc lengths s of run c."""
        return np.column_stack([np.interp(s, self.cum[c], self.xy[c][:, a]) for a in (0, 1)])

    def locate(self, x, y, reach=2.5):
        """(kerb index or -1, arc length, signed distance: + = behind the kerb, - = on the road) of each point."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        pts = shapely.points(x.ravel(), y.ravel())
        k = np.full(pts.size, -1)
        s, u = np.zeros(pts.size), np.full(pts.size, np.inf)
        (q, hit), d = self.tree.query_nearest(pts, max_distance=reach, return_distance=True, all_matches=False)
        hit = self.owner[hit]
        k[q] = hit
        for c in np.unique(hit):
            w = q[hit == c]
            ln = self.lines[c]
            shapely.prepare(ln)
            sc = shapely.line_locate_point(ln, pts[w])
            a, b = self.at(c, np.maximum(sc - 0.1, 0)), self.at(c, np.minimum(sc + 0.1, ln.length))
            m, t = (a + b) / 2, b - a
            side = t[:, 0] * (y.ravel()[w] - m[:, 1]) - t[:, 1] * (x.ravel()[w] - m[:, 0])   # > 0 left = the road
            s[w] = sc
            u[w] = np.where(side > 0, -1, 1) * d[hit == c]
        return k.reshape(x.shape), s.reshape(x.shape), u.reshape(x.shape)

    def frame(self, k, s):
        """Kerb point, right normal (toward the walk), raise (1 = full kerb, 0 = dropped), soft (1 = lawn behind)."""
        p, n, raise_, soft = np.zeros((len(k), 2)), np.zeros((len(k), 2)), np.zeros(len(k)), np.zeros(len(k))
        for c in np.unique(k):
            w = np.flatnonzero(k == c)
            ln, run = self.lines[c], self.runs[c]
            p[w] = self.at(c, s[w])
            a, b = self.at(c, np.maximum(s[w] - 0.4, 0)), self.at(c, np.minimum(s[w] + 0.4, ln.length))
            t = b - a
            t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
            n[w] = np.column_stack([t[:, 1], -t[:, 0]])
            r = _away(s[w], [d[:2] for d in run.get("drops", [])], FLARE)
            if not run.get("closed"):
                r = np.minimum(r, np.minimum(_smooth(s[w] / TAPER), _smooth((ln.length - s[w]) / TAPER)))
            raise_[w] = r
            soft[w] = 1 - _away(s[w], run.get("soft", []), SOFT_RAMP)
        return p, n, raise_, soft

    def top(self, h, frame, u, level=False):
        """Height of the drawn kerb over terrain `h` at `u` m behind (+) / in front of (-) the kerb line, nan off it.
        `level`: the profile with its back carried level to the walk (the change proposed for buildCurb)."""
        p, n, r, g = frame
        G = lambda o: height(h, p[:, 0] + n[:, 0] * o, p[:, 1] + n[:, 1] * o)
        back = (0.3 + 0.55 * r) * (1 - g) + (0.2 + 0.1 * r) * g
        t, f = 0.016 + 0.154 * r, 0.014 + 0.136 * r
        Zt, Zf, Zb = G(0.16) + t, G(0.0) + f, G(back) - 0.02 + 0.032 * r
        Zt2 = G(0.03) + t
        if level:
            back = (0.3 + 0.7 * r) * (1 - g) + (0.2 + 0.1 * r) * g
            Zb = G(back) - 0.02 + 0.032 * r
            flat = np.maximum(Zb + 0.006, G(0.0) + 0.016 + 0.09 * r)
            Zt = Zt * g + flat * (1 - g)
            Zt2 = np.where(g > 0.5, Zt2, Zt)
            Zf = Zf * g + (Zt - 0.02 * r) * (1 - g)
        X = np.stack([np.full(len(r), -0.42), np.full(len(r), -0.02), np.zeros(len(r)), np.full(len(r), 0.03), np.full(len(r), 0.16), back])
        Z = np.stack([G(-0.42) + 0.006, G(-0.02) + 0.012, Zf, Zt2, Zt, Zb])
        out = np.full(len(r), np.nan)
        for a in range(5):
            w = (u >= X[a]) & (u <= X[a + 1])
            v = (u - X[a]) / np.maximum(X[a + 1] - X[a], 1e-9)
            out = np.where(w, Z[a] + (Z[a + 1] - Z[a]) * v, out)
        return out
